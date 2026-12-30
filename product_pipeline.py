"""Durable approved-product delivery. No publishing; all files remain private.

The scheduled builder prepares packs. The existing pack-products step confirms
encryption, and the next owner inbox sends any unsent readiness receipts. Local
runs with DB_KEY can finish all three stages together. No workflow changes needed.
"""
import datetime
import hashlib
import html
import json
import os
import re
import time

import checker
import cubes
import format_registry
import guardrails
import launch_pack
import product_builder
import product_council
import rest_window

DAILY_BUILDS = 2


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS product_deliveries (
        approval_id INTEGER PRIMARY KEY, status TEXT, reason TEXT DEFAULT '',
        folder TEXT DEFAULT '', files TEXT DEFAULT '[]', digest TEXT DEFAULT '',
        notified INTEGER DEFAULT 0, lease_until REAL DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS product_delivery_attempts (
        day TEXT, approval_id INTEGER, PRIMARY KEY (day, approval_id))""")
    # CNA-1: failed builds per draft. After STUCK_AFTER failures a draft moves to the back of the queue.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(product_deliveries)")}
    if "fails" not in columns:
        conn.execute("ALTER TABLE product_deliveries ADD COLUMN fails INTEGER DEFAULT 0")
    # CNA-2: the Doctor's second automatic fix asks the next build to use the deterministic spec.
    if "force_fallback" not in columns:
        conn.execute("ALTER TABLE product_deliveries ADD COLUMN force_fallback INTEGER DEFAULT 0")
    conn.commit()
    return conn


STUCK_AFTER = 2
# CNA-2: an approved Draft older than PARK_AFTER_DAYS with PARK_AFTER_FAILS failed builds is parked:
# no daily retries, no daily owner lines; it is tried once a week (Sunday UTC) at the back of the queue.
PARK_AFTER_FAILS = 7
PARK_AFTER_DAYS = 3
PARKED = "parked"


def park_old_stuck(db_path=None, now=None):
    """Park old, often-failed Drafts automatically. Returns the newly parked ids."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    cutoff = (now - datetime.timedelta(days=PARK_AFTER_DAYS)).astimezone(datetime.timezone.utc)
    parked = []
    with connect(db_path) as conn:
        rows = conn.execute("SELECT d.approval_id, COALESCE(a.decided_ts, a.ts), d.reason FROM product_deliveries d "
                            "JOIN approvals a ON a.id=d.approval_id WHERE a.status='approved' "
                            "AND COALESCE(d.fails,0) >= ? AND COALESCE(d.status,'') NOT IN ('ready','prepared',?)",
                            (PARK_AFTER_FAILS, PARKED)).fetchall()
        for aid, stamp, reason in rows:
            try:
                when = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
            except ValueError:
                continue
            if when.tzinfo is None:
                when = when.replace(tzinfo=datetime.timezone.utc)
            if when > cutoff:
                continue
            last = str(reason or "").replace("Parked: ", "")[:160]
            conn.execute("UPDATE product_deliveries SET status=?, reason=?, lease_until=0 WHERE approval_id=?",
                         (PARKED, f"Parked: {last}", aid))
            parked.append(aid)
    return parked


def parked_ids(db_path=None):
    with connect(db_path) as conn:
        return [r[0] for r in conn.execute("SELECT approval_id FROM product_deliveries WHERE status=? "
                                           "ORDER BY approval_id", (PARKED,))]


def forced_fallback(aid, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT COALESCE(force_fallback,0) FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()
    return bool(row and row[0])


def fail_count(aid, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT COALESCE(fails,0) FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()
    return row[0] if row else 0


def _allowed(db_path):
    return (not guardrails.is_killed() and not guardrails.is_paused(db_path)
            and guardrails.automation_allowed(db_path) and not rest_window.in_rest_window()
            and cubes.get_cube_state("product", db_path) == "on"
            and cubes.is_kind_enabled("review", db_path=db_path))


def _reserve(aid, day, db_path):
    """Reserve a daily slot atomically, shared by CLI and other entry points."""
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM product_delivery_attempts WHERE day = ? AND approval_id = ?", (day, aid)).fetchone():
            return False
        old = conn.execute("SELECT lease_until FROM product_deliveries WHERE approval_id = ?", (aid,)).fetchone()
        if old and old[0] > time.time():
            return False
        conn.execute("INSERT INTO product_delivery_attempts VALUES (?, ?)", (day, aid))
        conn.execute("INSERT INTO product_deliveries (approval_id, status, lease_until) VALUES (?, 'building', ?) "
                     "ON CONFLICT(approval_id) DO UPDATE SET status='building', lease_until=excluded.lease_until",
                     (aid, time.time() + 600))
        conn.commit()
        return True
    finally:
        conn.close()


def _stuck(aid, stage, reason, db_path, folder="", gate=True):
    """Store safe, concrete diagnostics for /doctor without exposing model text.

    CUE-1: the failure is also the stage gate's checker FAIL; the MAX_TRIES-th fail at one stage parks
    the Draft with this reason (weekly retry on Sunday), so it never blocks the queue."""
    import doctor
    import stage_gate
    gate_state = stage_gate.record(aid, stage, False, reason, db_path) if gate else None
    reason = f"Product #{aid}: {stage}: {reason}"
    with connect(db_path) as conn:
        old = conn.execute("SELECT reason FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()
        # Upsert: a draft stopped before a daily slot was reserved (CCG-2) still shows its reason in /doctor.
        conn.execute("INSERT INTO product_deliveries (approval_id, status, reason, folder, lease_until, fails) "
                     "VALUES (?, 'retry', ?, ?, 0, 1) ON CONFLICT(approval_id) DO UPDATE SET status='retry', "
                     "reason=excluded.reason, folder=excluded.folder, lease_until=0, "
                     "fails=COALESCE(product_deliveries.fails,0)+1", (aid, reason, folder))
    product_builder._record(db_path, aid, "needs_fix" if folder else "retry", folder, reason)
    if gate_state == "parked":
        with connect(db_path) as conn:
            conn.execute("UPDATE product_deliveries SET status=?, reason=?, lease_until=0 WHERE approval_id=?",
                         (PARKED, f"Parked: {stage_gate.MAX_TRIES} tries failed; {reason}"[:300], aid))
    if not old or old[0] != reason:
        facts = doctor.collect_facts("Product Builder", f"product_{aid}_{stage}", reason, db_path=db_path)
        doctor.record_case(facts, "product_pipeline", reason,
                           "Approval retained; retry on a later daily slot or ask owner to review",
                           "needs_owner", db_path=db_path)
    return {"id": aid, "status": PARKED if gate_state == "parked" else "retry", "reason": reason, "folder": folder}


def _inventory(folder):
    """Names plus a digest; no product contents are retained in delivery receipts."""
    from scripts.db_crypt import _file_digest
    if not os.path.isdir(folder) or os.path.islink(folder):
        raise ValueError("Product folder is missing or unsupported")
    names = []
    hashes = []
    for base, dirs, files in os.walk(folder):
        if any(os.path.islink(os.path.join(base, name)) for name in dirs + files):
            raise ValueError("Unsupported product file")
        for name in sorted(files):
            path = os.path.join(base, name)
            relative = os.path.relpath(path, folder)
            names.append(relative)
            hashes.append((relative, _file_digest(path)))
    digest = hashlib.sha256(json.dumps(sorted(hashes)).encode()).hexdigest()
    return sorted(names), digest


def mark_encrypted(db_path=None, out_dir=None, archive=None):
    """Called only AFTER pack_products succeeds, before the database is saved."""
    out_dir = out_dir or product_builder.PRODUCTS_DIR
    if not archive or not os.path.isfile(archive):
        raise ValueError("Encrypted product archive is missing")
    with open(archive, "rb") as stream:
        if stream.read(8) != b"Salted__":
            raise ValueError("Encrypted product archive is invalid")
    conn = connect(db_path)
    rows = conn.execute("SELECT approval_id, folder, digest FROM product_deliveries WHERE status='prepared'").fetchall()
    conn.close()
    for aid, folder, expected in rows:
        if not launch_pack.is_eligible(aid, db_path):
            continue
        names, digest = _inventory(os.path.join(out_dir, folder))
        if digest != expected or not names:
            _stuck(aid, "encryption", "Product files changed before encryption confirmation", db_path, folder)
            continue
        with connect(db_path) as conn:
            conn.execute("UPDATE product_deliveries SET status='ready', reason='' WHERE approval_id=?", (aid,))
        product_builder._record(db_path, aid, "built", folder, "READY; encrypted private pack")

    import selltest
    selltest.sync_ready(db_path, out_dir)


def _marketing_lines(db_path):
    """CC1-1 hook: private marketing files for READY packs (max 3 per run); never stops delivery."""
    try:
        import marketing_auto
        return marketing_auto.run_ready(db_path)
    except Exception:
        return {}


def notify_ready(db_path=None, send=None):
    """Hand checked readiness notices to the card queue, or an explicit sender.

    A successful queue acknowledgement handles the notice once; it never claims
    a separate Telegram message was sent. Explicit transport failures still retry.
    """
    import message_diet
    send = send or (lambda text: message_diet.enqueue(text,db_path))
    conn = connect(db_path)
    rows = conn.execute("SELECT d.approval_id, a.title, d.folder FROM product_deliveries d JOIN approvals a ON a.id=d.approval_id "
                        "WHERE d.status='ready' AND d.notified=0 AND a.status='approved' ORDER BY d.approval_id").fetchall()
    conn.close()
    marketing = _marketing_lines(db_path)   # also backfills older READY packs
    for aid, title, folder in rows:
        if product_builder.is_held(aid, db_path):
            continue
        from owner_titles import owner_title
        title = owner_title({'title':title,'folder':folder})
        try:
            sent = send(f"Product ready: #{aid} {title} — files ready to upload\n/pack {aid}"
                        + (f"\n{marketing[aid]}" if marketing.get(aid) else ""))
        except Exception:
            sent = False
        if sent:
            with connect(db_path) as conn:
                conn.execute("UPDATE product_deliveries SET notified=1, reason='' WHERE approval_id=?", (aid,))
        else:
            _delivery_problem(aid, "Telegram ready notification unavailable; encrypted pack retained", db_path)


def _delivery_problem(aid, reason, db_path):
    """A delivery outage retains the prepared/ready state, so retry needs no AI."""
    import doctor
    with connect(db_path) as conn:
        old = conn.execute("SELECT reason FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()
        conn.execute("UPDATE product_deliveries SET reason=? WHERE approval_id=?", (reason, aid))
    if not old or old[0] != reason:
        reason = f"Product #{aid}: {reason}"
        facts = doctor.collect_facts("Product Builder", f"product_{aid}_delivery", reason, db_path=db_path)
        doctor.record_case(facts, "product_pipeline", reason, "Retry private delivery; approval retained",
                           "needs_owner", db_path=db_path)


def encryption_failed(db_path=None):
    conn = connect(db_path)
    rows = conn.execute("SELECT approval_id FROM product_deliveries WHERE status='prepared'").fetchall()
    conn.close()
    for (aid,) in rows:
        _delivery_problem(aid, "Private encryption failed; prepared pack retained for retry", db_path)


def pack_text(aid, db_path=None):
    item = guardrails.get_approval(aid, db_path)
    if not item or item["status"] != "approved" or product_builder.is_held(aid, db_path):
        return "No approved upload pack for that ID."
    conn = connect(db_path)
    row = conn.execute("SELECT status, files FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()
    conn.close()
    if not row or row[0] != "ready":
        return f"Pack #{aid} is not ready yet. Use /doctor for blocked stages."
    # Only saved relative names; this command never opens product files.
    names = [name for name in json.loads(row[1]) if isinstance(name, str)
             and not os.path.isabs(name) and ".." not in name.split(os.sep)]
    return f"Pack #{aid} — files ready to upload:\n" + "\n".join(names)


DAMAGED_TEXT = ("Pack #{aid} lo file paadayyindi ({name}); upload cheyakandi. "
                "Robot malli build chesi cheptundi.")


def damaged_file(path):
    """Why a finished product file is unusable ('' when fine). Cheap structural checks only: a PDF must start
    with %PDF- and end with %%EOF, an Office file or zip must be a readable zip."""
    import zipfile
    name = path.lower()
    try:
        if name.endswith(".pdf"):
            with open(path, "rb") as stream:
                head = stream.read(5)
                stream.seek(0, os.SEEK_END)
                stream.seek(max(0, stream.tell() - 1024))
                tail = stream.read()
            return "" if head == b"%PDF-" and b"%%EOF" in tail else "broken PDF"
        if name.endswith((".xlsx", ".docx", ".zip")):
            if not zipfile.is_zipfile(path):
                return "broken file"
            with zipfile.ZipFile(path) as archive:
                return "" if archive.testzip() is None else "broken file"
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError):
        return "unreadable file"
    return ""


def check_ready_files(db_path=None, out_dir=None, send=None):
    """A READY pack whose PDF/xlsx/docx/zip got damaged (bad disk, half copy) is taken back: it is no longer
    offered as ready, the owner gets ONE line, and the pipeline builds every file again (normal build path).
    Returns [(approval id, file name)]."""
    out_dir = out_dir or product_builder.PRODUCTS_DIR
    conn = connect(db_path)
    rows = conn.execute("SELECT approval_id, folder, files FROM product_deliveries WHERE status='ready'").fetchall()
    conn.close()
    damaged = []
    for aid, folder, files in rows:
        try:
            names = [n for n in json.loads(files or "[]") if isinstance(n, str)]
        except ValueError:
            names = []
        base = os.path.join(out_dir, folder or "")
        if not folder or os.path.basename(folder) != folder or not os.path.isdir(base):
            continue
        bad = next((n for n in names if ".." not in n.split("/") and not os.path.isabs(n)
                    and os.path.isfile(os.path.join(base, n)) and damaged_file(os.path.join(base, n))), None)
        if not bad:
            continue
        reason = f"Product #{aid}: damaged file {bad}; rebuild"
        with connect(db_path) as conn:
            conn.execute("UPDATE product_deliveries SET status='retry', reason=?, notified=0, lease_until=0 "
                         "WHERE approval_id=?", (reason, aid))
        # 'retry' (not needs_fix): run_pending must NOT reuse this folder as is, it builds all files again.
        product_builder._record(db_path, aid, "retry", folder, reason)
        damaged.append((aid, bad))
        try:
            if send is None:
                import notify
                send = notify.send
            send(DAMAGED_TEXT.format(aid=aid, name=os.path.basename(bad)))
        except Exception as exc:
            print(f"Damaged pack message not sent ({type(exc).__name__}).")
    return damaged


BUILD_ROTATION = ('sheets', 'planner', 'resume', 'notion', 'digital_planner', 'business_workbook')


def queue_niche(title, payload=""):
    """Use the actual builder identity; separate business workbooks from budget sheets."""
    # CCC-1: the format the draft is really built as (a debt tracker is not "just sheets").
    kind = product_builder.draft_format(title, payload)
    if kind == 'biz_sheets' or 'business workbook' in (title+'\n'+payload).lower():
        return 'business_workbook'
    if kind == 'small_business_log':
        return 'sheets'
    return kind or 'other'


def rotate_queue(items, delivered=()):
    """Prefer underrepresented niches; retain existing owner/age order within each niche."""
    from collections import Counter, deque
    counts = Counter(queue_niche(title or '', payload or '') for title, payload in delivered)
    groups = {}
    for index, item in enumerate(items):
        groups.setdefault(queue_niche(item['title'] or '', item['payload'] or ''), deque()).append((index,item))
    result = []
    while groups:
        kind = min(groups, key=lambda k: (counts[k], groups[k][0][0],
                                          BUILD_ROTATION.index(k) if k in BUILD_ROTATION else len(BUILD_ROTATION)))
        result.append(groups[kind].popleft()[1])
        counts[kind] += 1
        if not groups[kind]: del groups[kind]
    return result


def _park_gate(aid, db_path=None):
    import stage_gate
    where = stage_gate.parked(aid, db_path)
    if not where:
        return
    with connect(db_path) as conn:
        conn.execute("UPDATE product_deliveries SET status=?, reason=?, lease_until=0 WHERE approval_id=?",
                     (PARKED, f"Parked: {where[0]} {stage_gate.MAX_TRIES} sarlu fail; {where[1]}"[:300], aid))


def pending(db_path=None, out_dir=None, include_parked=False):
    conn = connect(db_path)
    skip = "('ready','prepared')" if include_parked else "('ready','prepared','parked')"
    rows = conn.execute("SELECT a.id, a.title, a.payload, a.review FROM approvals a "
                        "LEFT JOIN product_deliveries d ON d.approval_id=a.id "
                        f"WHERE a.status='approved' AND a.kind='public_draft' AND COALESCE(d.status,'') NOT IN {skip} "
                        # CNA-1: a draft that failed STUCK_AFTER builds goes to the back, so it never blocks the rest.
                        # CCG-2: never tried first; then the owner's own approvals before auto-approved ones
                        f"ORDER BY COALESCE(d.fails,0) >= {STUCK_AFTER}, COALESCE((SELECT MAX(day) FROM product_delivery_attempts p WHERE p.approval_id=a.id),''), "
                        "COALESCE(a.reason,'') = 'auto-approved', a.id").fetchall()
    built = set(r[0] for r in conn.execute("SELECT approval_id FROM product_deliveries WHERE status IN ('ready','prepared')"))
    build_columns = {r[1] for r in conn.execute("PRAGMA table_info(product_builds)")}
    if {"approval_id", "status", "folder"} <= build_columns:
        from pathlib import Path
        import selltest_doctor
        products=Path(out_dir or product_builder.PRODUCTS_DIR)
        recorded=frozenset(built)   # ready already: opening and checking the whole kit again would change nothing
        # Legacy built rows predate product_deliveries. Once their actual kit
        # is complete, do not spend another council/spec/build cycle on them.
        built.update(aid for aid,folder in conn.execute("SELECT approval_id,folder FROM product_builds WHERE status='built'")
                     if aid not in recorded and folder and Path(folder).name==folder and selltest_doctor.kit_ok(products/'upload'/folder))
    delivered = [(title,payload) for aid,title,payload in conn.execute(
        "SELECT id,title,payload FROM approvals WHERE status='approved' AND kind='public_draft'") if aid in built]
    conn.close()
    items = [dict(zip(("id", "title", "payload", "review"), row)) for row in rows
             if row[0] not in built and not product_builder.is_held(row[0], db_path)]
    return rotate_queue(items, delivered)


def buildable(title, payload):
    """True when a builder can make this approved draft (niche agent kind, or a format found in the text)."""
    niche = product_builder.niche_of(title)
    if niche and niche in product_builder.NICHES:
        if format_registry.can_build({"kind": product_builder.NICHES[niche].get("kind")}):
            return True
    fmt = format_registry.classify(f"{title}\n{payload}")
    return bool(fmt and format_registry.can_build({"kind": fmt}))


def unsellable_name(payload, title=""):
    """Y6: the listing step refuses a money or medical word in a title. Such packs were built all the same, refused every day for ever and counted as stock.
    The same rules, asked before the build. '' = fine; cleaning may take a brand or hype word out, but without its medical word a name says nothing."""
    import keyword_bank
    import title_safety
    found = re.match(r"\s*PRODUCT NAME:\s*(.+)", str(payload or ""))
    if not found:
        return ""
    import resume_profiles
    import title_truth
    if title and product_builder.draft_format(title, payload) == "resume" and not title_truth.JOB_KIT.search(found[1]) \
            and not resume_profiles.for_spec({"name": found[1].strip()}).get("build"):      # the social-media toolkit has its own files
        return "Ee peru resume gurinchi kaadu, kani lopala resume kit tayaravutundi; buyer mosapotaru"
    clean, issues = title_safety.sanitize_title(found[1].strip())
    if any("medical" in issue for issue in issues) or title_safety.title_issues(clean):
        return "Title lo medical leda brand maata undi; store lo pettalemu"
    return "Title lo dabbu maata undi (sale, cost lantivi); store lo pettalemu" if keyword_bank.contains_brand_or_money(clean) else ""



def prepare_upload(folder, out_dir):
    """Rebuild an upload pack atomically so retries and revised listings cannot leave stale files."""
    import pathlib
    import tempfile
    import upload_pack
    import store_kits
    import gumroad_images
    root = pathlib.Path(out_dir).resolve()
    if not folder or pathlib.Path(folder).name != folder or folder in ('.', '..'):
        raise ValueError('Invalid product folder')
    if (root / folder).is_symlink() or (root / 'upload').is_symlink():
        raise ValueError('Product source/upload symlink refused')
    uploads = pathlib.Path(out_dir) / "upload"
    uploads.mkdir(parents=True, exist_ok=True)
    destination = uploads / folder
    if destination.is_symlink():
        raise ValueError("Upload destination must be a real directory")
    with tempfile.TemporaryDirectory(prefix=".prepare-", dir=uploads) as temp:
        staged = upload_pack.make(pathlib.Path(out_dir) / folder, temp)
        product_builder.complete_buyer_zip(pathlib.Path(out_dir) / folder, staged)
        store_kits.build(staged)
        if gumroad_images.available():
            gumroad_images.for_pack(staged)
        import gumroad_handoff
        gumroad_handoff.build(staged, source=pathlib.Path(out_dir)/folder)
        previous = pathlib.Path(temp) / "previous"
        if destination.exists():
            os.replace(destination, previous)
        try:
            os.replace(staged, destination)
        except OSError:
            if previous.exists():
                os.replace(previous, destination)
            raise
    return destination

def rules_checker_review(check):
    """P1-A-2: the saved review of an owner-approved Draft that the Checker's own rules passed while the AI was down.

    Only used after the rules council PASSED the same Draft. The words say it was a rules check, never an AI one."""
    score = max(0, min(100, int(check.get("score", 0))))
    review = f"score {score}/100 | Checker: {score}/100 | CHECKER: PASS (rules; AI down)"
    reasons = [str(r) for r in check.get("reasons") or [] if str(r).strip()]
    if reasons:
        review += " | top: " + "; ".join(reasons[:2])
    return review


def run_pending(db_path=None, out_dir=None, llm=None, max_builds=DAILY_BUILDS,
                notify_fn=None, day=None, max_time_seconds=600):
    """Drain niche-rotated approved work within a time budget, isolating each draft."""
    if not _allowed(db_path):
        return []
    import workforce
    out_dir = out_dir or product_builder.PRODUCTS_DIR
    llm = llm or workforce.default_llm(db_path)
    day = day or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    park_old_stuck(db_path)
    import ready_buffer
    ready_buffer.refill(db_path, out_dir)
    weekly_retry = datetime.date.fromisoformat(day).weekday() == 6   # parked Drafts: one try on Sunday
    started = time.monotonic()
    results = []
    # CNA-1: once the AI is down in this run (no council answer, no spec reply, daily cap used), every
    # later draft uses the no-AI council rules and the deterministic fallback spec straight away: no
    # time is lost waiting for dead providers, and approved drafts still become packs.
    ai_down = not guardrails.can_call_llm(db_path)
    # Keep max_builds for existing CLI callers; approvals have already passed
    # their own quota. A second build quota strands approved backlogs.
    budget_exhausted = False
    for item in pending(db_path, out_dir, include_parked=weekly_retry):
        aid, title, payload, review = (item[key] for key in ("id", "title", "payload", "review"))
        if time.monotonic() - started >= max_time_seconds or not _allowed(db_path):
            budget_exhausted = True
            break
        if product_builder.is_held(aid, db_path):
            continue
        import stage_gate
        if weekly_retry and stage_gate.parked(aid, db_path):
            stage_gate.unpark(aid, db_path)      # CUE-1: Sunday: one more try for a gate-parked Draft
        # BINNY-V4A: Feasibility check before build. If no builder can make the idea,
        # mark the draft 'needs_owner' with a Tenglish reason (never build a fake product).
        # CCG-2: checked BEFORE a daily slot is reserved (no AI, no files), so a draft that is not a
        # buildable product never takes one of the DAILY_BUILDS slots from a real product draft.
        try:
            can_make = buildable(title, payload)
        except Exception as error:
            if product_builder.disk_full(error):
                # Nothing reserved yet; the draft keeps its place and the next run tries again.
                with connect(db_path) as conn:
                    conn.execute("INSERT INTO product_deliveries (approval_id, status, reason, lease_until) "
                                 "VALUES (?, 'retry', ?, 0) ON CONFLICT(approval_id) DO UPDATE SET "
                                 "status='retry', reason=excluded.reason, lease_until=0",
                                 (aid, f"Product #{aid}: disk full; retry next run"))
                raise
            results.append(_stuck(aid, "feasibility", f"Stage failed ({type(error).__name__})", db_path))
            continue
        refused = unsellable_name(payload, title) if can_make else ""
        if not can_make or refused:
            tenglish_reason = refused or format_registry.get_tenglish_unbuildable_reason(payload)
            with guardrails.connect(db_path) as conn:
                conn.execute("UPDATE approvals SET status='rejected', reason=? WHERE id=?",
                             (tenglish_reason, aid))
            results.append(_stuck(aid, "feasibility", tenglish_reason, db_path))
            continue
        if not product_builder.niche_for_draft(title, payload):
            results.append(_stuck(aid, "niche", "Unsupported product niche", db_path))
            continue
        stage_gate.record(aid, "idea", True, db_path=db_path)
        # CNB-1: an approved Draft with a template title gets buyer + job + format before the council.
        import draft_titles
        fixed, changed, problems = draft_titles.fix_titles(payload, strict=False)
        if problems:
            results.append(_stuck(aid, "title", "Template title; buyer + pani + format ledu", db_path))
            continue
        if changed:
            with guardrails.connect(db_path) as conn:
                if conn.execute("UPDATE approvals SET payload=? WHERE id=? AND status='approved' AND payload=?",
                                (fixed, aid, payload)).rowcount:
                    payload = fixed
        if not _reserve(aid, day, db_path):
            continue
        stage = "council"
        try:
            summary = product_council.get_council_summary(aid, db_path)
            if (not summary or summary["verdict"] not in ("PASS", "APPROVED")) and not ai_down:
                summary = product_council.review_approved(aid, payload, title, ctx={"llm": llm}, db_path=db_path)
                if summary.get("verdict") not in ("PASS", "APPROVED") and summary.get("status") in ("waiting_ai", "skipped"):
                    ai_down = True
            if (not summary or summary.get("verdict") not in ("PASS", "APPROVED")) and ai_down:
                summary = product_council.rules_council(aid, payload, title, db_path=db_path)
                if summary["verdict"] != "PASS":
                    # Owner-approved text is kept (never rejected without the AI council); it waits for the
                    # AI and counts one failed try, so after STUCK_AFTER it moves behind the other drafts.
                    reason = "AI down; rules check: " + "; ".join(summary["reasons"][:2])
                    with connect(db_path) as conn:
                        conn.execute("UPDATE product_deliveries SET status='waiting_ai', reason=?, lease_until=0, "
                                     "fails=COALESCE(fails,0)+1 WHERE approval_id=?", (reason[:300], aid))
                        conn.execute("DELETE FROM product_delivery_attempts WHERE day=? AND approval_id=?", (day, aid))
                    product_builder._record(db_path, aid, "waiting_ai", note=reason)
                    results.append({"id": aid, "status": "waiting_ai", "reason": reason})
                    continue
            if summary.get("verdict") not in ("PASS", "APPROVED"):
                waiting = summary.get("status") != "rejected"
                status = "waiting_ai" if waiting else "council_rejected"
                if not waiting:
                    import stage_gate
                    stage_gate.record(aid, "draft", False, "council rejected", db_path)   # pass-rate only
                reason = ("AI kosam waiting; next run retry chestondi" if waiting else
                          product_council.buyer_reason(summary.get("reason")))
                with connect(db_path) as conn:
                    conn.execute("UPDATE product_deliveries SET status=?,reason=?,lease_until=0 WHERE approval_id=?",
                                 (status, reason, aid))
                    if waiting:
                        conn.execute("DELETE FROM product_delivery_attempts WHERE day=? AND approval_id=?", (day, aid))
                    else:
                        changed = conn.execute("UPDATE approvals SET status='rejected',reason=?,decided_ts=? WHERE id=? AND status='approved' AND payload=?",
                                     (reason, datetime.datetime.now(datetime.timezone.utc).isoformat(), aid, payload)).rowcount
                        if not changed:
                            conn.execute("UPDATE product_deliveries SET status='waiting_ai',reason='Owner Draft maarindi; next run recheck',lease_until=0 WHERE approval_id=?", (aid,))
                            conn.execute("DELETE FROM product_delivery_attempts WHERE day=? AND approval_id=?", (day,aid))
                            continue
                if not waiting:
                    import notify
                    try:
                        (notify_fn or (lambda text: notify.send(html.escape(text))))(
                            f"Pack #{aid}: {reason}\nNext: /doctor lo reason chudandi; /list lo vere Draft enchukondi.")
                    except Exception as exc:
                        print(f"Pack {aid}: the message about its rejection was not sent ({type(exc).__name__})")
                product_builder._record(db_path, aid, status, note=reason)
                results.append({"id": aid, "status": status, "reason": reason})
                continue
            saved = guardrails.get_approval(aid, db_path)
            if not saved or saved['status'] != 'approved':
                continue
            payload, review = saved['payload'], saved['review']
            stage = "checker"
            rules_checked = False
            if not checker.review_passes(review):
                check = checker.check_draft(payload, title, ctx={"llm": llm}, db_path=db_path)
                review = checker.format_review(check["score"], check["reasons"], check["verdict"], check.get("fallback", False))
                guardrails.set_review(aid, review, db_path)
                # P1-A-2: with the AI down the Checker answers from its own rules ("CHECKER: unavailable").
                # An owner-approved Draft whose rules council PASSED is built when the Checker's rules verdict is
                # also a pass (same >= 70 bar); before, every such Draft stopped here ("Packs 0 build"). The built
                # files still pass the truth check and the pack quality bar before anything is READY.
                rules_checked = bool(check.get("fallback") and summary.get("rules_only") and check.get("passed")
                                     and check.get("verdict") == "pass" and check.get("score", 0) >= 70)
                if rules_checked:   # honest label: the launch pack gate reads 'CHECKER: PASS'; '(rules; AI down)' says how
                    import brain_reader   # Y4: nobody else can read it now, so only sentences built from the contents list stay
                    payload, gone = brain_reader.clean_draft(payload, aid, db_path, ask=lambda *_: (None, 0, "no_answer"))
                    if gone:
                        with guardrails.connect(db_path) as conn:
                            conn.execute("UPDATE approvals SET payload=? WHERE id=?", (payload, aid))
                    review = rules_checker_review(check)
                    guardrails.set_review(aid, review, db_path)
            if (not (checker.review_passes(review) or rules_checked)
                    or any(n.startswith("risky") for n in workforce.review_text(payload)[1])):
                results.append(_stuck(aid, stage, "Checker did not pass the approved draft", db_path))
                continue
            stage_gate.record(aid, "draft", True, db_path=db_path)
            stage = "build"
            # Do not start a spec request when the free call allowance is exhausted.
            existing = next((build["folder"] for build in product_builder.builds(db_path)
                             if build["approval_id"] == aid and build["folder"]
                             and build["status"] in ("built", "needs_fix", "awaiting_encryption")
                             and os.path.isfile(os.path.join(out_dir, build["folder"], "listing.md"))), None)
            if not existing and not guardrails.can_call_llm(db_path):
                ai_down = True   # daily cap used: build from the deterministic spec, never stall
            niche = product_builder.niche_for_draft(title, payload)
            spec = None
            if (ai_down or forced_fallback(aid, db_path)) and not existing:
                spec, _why = product_builder.fallback_spec(niche, payload)
            result = launch_pack.build_launch_pack(aid, db_path=db_path, out_dir=out_dir,
                                                   llm=llm, existing_folder=existing, spec=spec)
            if result["status"] == "waiting_ai" and not existing:
                # No AI reply for the spec: the same draft is built now from the fallback spec.
                ai_down = True
                spec, _why = product_builder.fallback_spec(niche, payload)
                if spec is not None:
                    result = launch_pack.build_launch_pack(aid, db_path=db_path, out_dir=out_dir,
                                                           llm=llm, spec=spec)
            if result["status"] == "waiting_ai":
                # CCZ-1: no AI reply for the spec is not the draft's fault: give the daily slot back,
                # keep the draft, try again next run (no /doctor case, no needs-fix count).
                with connect(db_path) as conn:
                    conn.execute("UPDATE product_deliveries SET status='waiting_ai', reason=?, lease_until=0 "
                                 "WHERE approval_id=?", (result["reason"], aid))
                    conn.execute("DELETE FROM product_delivery_attempts WHERE day=? AND approval_id=?", (day, aid))
                product_builder._record(db_path, aid, "retry", note=product_builder.AI_DOWN)
                results.append({"id": aid, "status": "waiting_ai", "reason": result["reason"]})
                continue
            stage_gate.record(aid, "spec", True, db_path=db_path)     # a spec was made (AI or rules)
            if result["status"] != "ready":
                reason = ("; ".join(result.get("reasons", [])[:2])
                          or result.get("reason") or "Launch pack did not pass truth checks")
                if result.get("folder"):
                    stage_gate.record(aid, "build", True, db_path=db_path)   # files built; the truth check failed
                stage_gate.record(aid, "truth" if result.get("folder") else "build", False, reason, db_path)
                results.append(_stuck(aid, "truth_or_build", reason,
                                      db_path, result.get("folder", ""), gate=False))
                if stage_gate.parked(aid, db_path):
                    _park_gate(aid, db_path)
                    results[-1]["status"] = PARKED
                continue
            stage_gate.record(aid, "build", True, db_path=db_path)
            stage_gate.record(aid, "truth", True, db_path=db_path)
            folder = result["folder"]
            stage = "upload"
            # CUE-1 kit stage: maker prepare_upload, checker = its own checks (upload_pack, store_kits raise on
            # a bad kit); one fix = a clean rebuild of the kit; the third fail in total parks the Draft.
            deep, thin = stage_gate.deep_enough(os.path.join(out_dir, folder))   # T1-A-2: held BEFORE an upload kit exists
            if not deep:
                kit_state = stage_gate.record(aid, "kit", False, thin[0], db_path)
                results.append(_stuck(aid, stage, thin[0], db_path, folder, gate=False))
                if kit_state == "parked":
                    _park_gate(aid, db_path)
                    results[-1]["status"] = PARKED
                continue
            _kit, kit_state, kit_why = stage_gate.gate(
                aid, "kit", lambda: prepare_upload(folder, out_dir) or True, lambda made: (bool(made), []),
                fixer=lambda _prev, _why: prepare_upload(folder, out_dir) or True, db_path=db_path)
            if _kit is None:
                results.append(_stuck(aid, stage, "Upload kit: " + ("; ".join(kit_why) or "failed"),
                                      db_path, folder, gate=False))
                if kit_state == "parked":
                    _park_gate(aid, db_path)
                    results[-1]["status"] = PARKED
                continue
            names, digest = _inventory(os.path.join(out_dir, folder))
            with connect(db_path) as conn:
                conn.execute("UPDATE product_deliveries SET status='prepared', reason='', fails=0, force_fallback=0, folder=?, files=?, digest=?, lease_until=0 WHERE approval_id=?",
                             (folder, json.dumps(names), digest, aid))
            product_builder._record(db_path, aid, "awaiting_encryption", folder, "Truth check READY; awaiting private encryption")
            results.append({"id": aid, "status": "prepared", "folder": folder})
        except Exception as error:
            if product_builder.disk_full(error):
                # Not the draft's fault: give back today's slot so the next run builds it again, and stop
                # this run (nothing more can be written). product_builder.main tells the owner once.
                with connect(db_path) as conn:
                    conn.execute("DELETE FROM product_delivery_attempts WHERE day = ? AND approval_id = ?", (day, aid))
                    conn.execute("UPDATE product_deliveries SET status='retry', reason=?, lease_until=0 "
                                 "WHERE approval_id=?", (f"Product #{aid}: disk full; retry next run", aid))
                raise
            # CNA-1: a listing gate names its own fix (fixed Tenglish text); other errors keep only the type.
            why = (str(error)[:200] if isinstance(error, ValueError) and str(error).startswith("Listing gate:")
                   else f"Stage failed ({type(error).__name__})")
            results.append(_stuck(aid, stage, why, db_path))
    # R66-JB: repair up to 3 old NEEDS FIX products per day; CNC-1: every other NEEDS FIX pack is re-checked,
    # and a pack that is READY now gets its upload kit and joins the prepared packs of THIS run (encrypted,
    # announced, then listed by autolist), not a later day. Never stops the pipeline.
    try:
        import product_repair
        repair = product_repair.run_daily(db_path=db_path, out_dir=out_dir, llm=llm, max_repairs=3)
        for item in repair.get("results", []):
            if item.get("verdict") == "ready":
                deliver_repaired(item["approval_id"], item["folder"], db_path, out_dir)
    except Exception as error:
        if product_builder.disk_full(error):
            raise
    # Refresh restored live files privately; no workflow/API/listing changes.
    if not budget_exhausted and time.monotonic() - started < max_time_seconds:
        import live_rebuild
        live_rebuild.refresh_shelf(db_path, out_dir)
        live_rebuild.run_daily(db_path, out_dir)
    # CI supplies DB_KEY only in its separate pack-products step. Prepared packs
    # survive that boundary; encryption failures never become ready receipts.
    with connect(db_path) as conn:
        prepared = conn.execute("SELECT 1 FROM product_deliveries WHERE status='prepared' LIMIT 1").fetchone()
    if prepared and os.environ.get("DB_KEY"):
        try:
            archive = launch_pack.encrypt_handoff(out_dir)
            mark_encrypted(db_path, out_dir, archive)
        except Exception:
            encryption_failed(db_path)
    import gumroad_handoff
    gumroad_handoff.build_missing(out_dir, db_path)
    notify_ready(db_path, notify_fn)
    import promise_check
    promise_check.record_build_cycle(db_path)
    return results


def deliver_repaired(aid, folder, db_path=None, out_dir=None):
    """CNC-1: a repaired pack that is READY gets a fresh upload kit and is 'prepared' at once."""
    out_dir = out_dir or product_builder.PRODUCTS_DIR
    saved = guardrails.get_approval(aid, db_path)
    if not saved or saved["status"] != "approved" or product_builder.is_held(aid, db_path):
        return False
    with connect(db_path) as conn:
        row = conn.execute("SELECT status FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()
    if row and row[0] in ("ready", "prepared"):
        return False
    prepare_upload(folder, out_dir)
    return renewed(aid, folder, db_path, out_dir)


def renewed(aid, folder, db_path=None, out_dir=None):
    """The files of this pack are new and its kit is complete: a new receipt, so that it is encrypted and its pins are made again."""
    out_dir = out_dir or product_builder.PRODUCTS_DIR
    names, digest = _inventory(os.path.join(out_dir, folder))
    with connect(db_path) as conn:
        conn.execute("INSERT INTO product_deliveries (approval_id, status, folder, files, digest, lease_until, fails) "
                     "VALUES (?, 'prepared', ?, ?, ?, 0, 0) ON CONFLICT(approval_id) DO UPDATE SET status='prepared', "
                     "reason='', fails=0, force_fallback=0, folder=excluded.folder, files=excluded.files, "
                     "digest=excluded.digest, lease_until=0", (aid, folder, json.dumps(names), digest))
    product_builder._record(db_path, aid, "awaiting_encryption", folder, "Repaired; truth check READY; awaiting private encryption")
    return True


def build_progress(db_path=None, now=None):
    """Measured UTC-day completions and current queue reasons, with no AI calls."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    start = now.astimezone(datetime.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + datetime.timedelta(days=1)
    with guardrails.connect(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='product_builds'").fetchone()
        built = (conn.execute("SELECT COUNT(*) FROM product_builds WHERE status='built' AND ts>=? AND ts<?",
                              (start.replace(tzinfo=None).isoformat(), end.replace(tzinfo=None).isoformat())).fetchone()[0]
                 if exists else 0)
    items = pending(db_path)
    with connect(db_path) as conn:
        statuses = dict(conn.execute('SELECT approval_id,status FROM product_deliveries'))
    waiting_ai = sum(statuses.get(item['id']) == 'waiting_ai' for item in items)
    retry = sum(statuses.get(item['id']) == 'retry' for item in items)
    if not items:
        why = 'queue complete'
    elif guardrails.is_paused(db_path) or guardrails.is_killed():
        why = 'owner pause'
    elif waiting_ai:
        why = f'AI kosam waiting {waiting_ai}; migilinavi next build pass'
    elif retry:
        why = f'files/checks retry {retry}; migilinavi next build pass'
    else:
        why = 'next build pass; time and daily AI limits apply'
    return {'built_today': built, 'queue': len(items), 'why': why}


def complete_missing_kits(db_path=None, out_dir=None, max_time_seconds=120):
    """Repair old built packs using the same gated upload/handoff builders as /upload."""
    from pathlib import Path
    import selltest_doctor
    import selltest_listings
    products = Path(out_dir or product_builder.PRODUCTS_DIR)
    rows = [row for row in product_builder.builds(db_path)
            if row['status'] == 'built' and not product_builder.is_held(row['approval_id'], db_path)]
    started = time.monotonic()
    result = {'completed': 0, 'blocked': 0, 'unchecked': 0}
    for index, row in enumerate(rows):
        if time.monotonic() - started >= max_time_seconds:
            result['unchecked'] = len(rows) - index
            break
        aid, folder = row['approval_id'], row['folder']
        if not folder or Path(folder).name != folder or folder in ('.', '..'):
            result['blocked'] += 1
            continue
        pack = products / 'upload' / folder
        if selltest_doctor.kit_ok(pack):
            continue
        saved = guardrails.get_approval(aid, db_path)
        if not saved or saved['status'] != 'approved':
            result['blocked'] += 1
            continue
        try:
            # Full truth/listing/ZIP/image gates still apply. Never use an AI spec
            # or regenerate the source buyer files just to repair a missing kit.
            pack = prepare_upload(folder, str(products))
            selltest_listings.write(aid, pack, pack / 'gumroad-upload', db_path)
            if not selltest_doctor.kit_ok(pack):
                raise ValueError('Incomplete upload kit')
            result['completed'] += 1
        except Exception as error:
            if product_builder.disk_full(error):
                raise
            result['blocked'] += 1
    with connect(db_path) as conn:
        conn.execute("INSERT INTO control(key,value) VALUES('kit_backfill',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (json.dumps(result, sort_keys=True),))
    return result
