"""product_repair.py — Repair old "NEEDS FIX" products safely and cheaply.

For each built product whose truth check verdict is NEEDS FIX, decides the cheapest honest fix:
  (a) Rewrite listing / README / cover idea so it promises ONLY what the files really contain.
  (b) Raw markdown in listing images -> redraw the images from real files.
  (c) Missing / invalid listing image -> make cover/previews from real files.
  (d) If a missing promised part is small (e.g., dated/daily page), rebuild once.

Max 2 repair rounds per pack per day; after that the pack is held with a reason.
Max 3 packs attempted per daily run. Respects kill switch / automation hold.
Re-runs truth check after repair and records the verdict in truth_checks/product_builds.
Never raises on run_daily: exceptions are caught, recorded, and returned in a summary dict.
"""

import datetime
import json
import os
import re
import logging
from typing import Dict, Any, Optional, List, Tuple

import guardrails
import truth_check
import product_builder

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_DIR = os.path.join(BASE_DIR, "exported_content", "products")
DEFAULT_MAX_REPAIRS = 3
MAX_ROUNDS_PER_PACK_PER_DAY = 2
REQUIRED_IMAGES = ("cover.png", "preview-1.png", "preview-2.png", "preview-3.png")


def connect(db_path=None):
    """Database connection ensuring truth_checks, product_builds, and repair log exist."""
    conn = guardrails.connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS product_builds ("
        "approval_id INTEGER PRIMARY KEY, status TEXT, tries INTEGER DEFAULT 0, "
        "folder TEXT, note TEXT, ts TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS truth_checks ("
        "approval_id INTEGER PRIMARY KEY, verdict TEXT, score INTEGER, notified TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS product_repair_log ("
        "approval_id INTEGER, day TEXT, round INTEGER, verdict TEXT, action TEXT, "
        "reason TEXT, ts TEXT, PRIMARY KEY (approval_id, day, round))"
    )
    conn.commit()
    return conn


def _utc_day(now=None) -> str:
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    return now.astimezone(datetime.timezone.utc).date().isoformat()


def _repair_rounds_today(conn, approval_id: int, day: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM product_repair_log WHERE approval_id = ? AND day = ?",
        (approval_id, day),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def _log_repair(conn, approval_id: int, day: str, verdict: str, action: str, reason: str) -> int:
    round_no = _repair_rounds_today(conn, approval_id, day) + 1
    ts = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat()
    conn.execute(
        "INSERT OR REPLACE INTO product_repair_log "
        "(approval_id, day, round, verdict, action, reason, ts) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (approval_id, day, round_no, verdict, action, (reason or "")[:300], ts),
    )
    conn.commit()
    return round_no


def _hold_for_day(conn, approval_id: int, folder: str, day: str, reason: str) -> Dict[str, Any]:
    note = f"held: {reason}"[:300]
    conn.execute(
        "UPDATE product_builds SET status = 'needs_fix', note = ? WHERE approval_id = ?",
        (note, approval_id),
    )
    conn.execute(
        "INSERT OR REPLACE INTO truth_checks (approval_id, verdict, score, notified) "
        "VALUES (?, 'needs fix', COALESCE((SELECT score FROM truth_checks WHERE approval_id = ?), 0), 'needs fix')",
        (approval_id, approval_id),
    )
    conn.commit()
    return {
        "approval_id": approval_id,
        "folder": folder,
        "verdict": "held",
        "action": "hold",
        "problems": [reason],
    }


def _missing_or_invalid_images(folder: str) -> List[str]:
    files = set(os.listdir(folder)) if os.path.isdir(folder) else set()
    missing = [name for name in REQUIRED_IMAGES if name not in files]
    invalid = []
    for name in REQUIRED_IMAGES:
        if name in missing:
            continue
        path = os.path.join(folder, name)
        try:
            from PIL import Image
            with Image.open(path) as img:
                if min(img.size) < 100:
                    raise ValueError("placeholder")
                img.verify()
        except Exception:
            invalid.append(name)
    return missing + invalid


def _redraw_listing_images(folder: str) -> List[str]:
    """Redraw listing images from real product files. Returns written file names."""
    spec = product_builder.spec_from_folder(folder)
    written = product_builder.write_listing_images(folder, spec)
    # Keep README/listing facts in sync with rewritten images/copy.
    facts = truth_check.facts(folder)
    listing_path = os.path.join(folder, "listing.md")
    readme_path = os.path.join(folder, "README.md")
    if os.path.exists(listing_path):
        with open(listing_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        if "**" in content:
            with open(listing_path, "w", encoding="utf-8") as f:
                f.write(re.sub(r"\*{2,}", "", content))
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        if "**" in content:
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(re.sub(r"\*{2,}", "", content))
    _ensure_extra_proof_promises(listing_path, readme_path, facts)
    return written


def _unmet_claims_and_problems(folder: str) -> Tuple[List[str], Dict[str, Any], Dict[str, Any]]:
    """Inspect the folder with truth_check. Return (problems, check_res, facts)."""
    check_res = truth_check.check(folder, with_images=False)
    problems = list(check_res.get("problems", []))
    facts = truth_check.facts(folder)
    bad_images = _missing_or_invalid_images(folder)
    if bad_images:
        problems.append(f"Missing or invalid listing images: {', '.join(sorted(set(bad_images)))}")
    try:
        image_text = truth_check.image_texts(folder)
    except Exception:
        image_text = []
    if any("**" in t for t in image_text):
        problems.append("raw ** symbols in the listing images")
    # Deduplicate while preserving order.
    seen = set()
    deduped = []
    for p in problems:
        if p not in seen:
            seen.add(p)
            deduped.append(p)
    return deduped, check_res, facts


def sanitize_listing_text_for_facts(text: str, facts: Dict[str, Any], kind: str) -> str:
    """Rewrite text so it promises strictly what `facts` proves and nothing else."""
    spec_dummy = {"kind": kind, "short_name": "product"}
    cleaned = product_builder._sanitize_text(text, spec_dummy, facts=facts)

    # 1. Weekly / daily dated pages
    has_dated_pages = truth_check._proven("weekly or daily dated pages", facts)[0]
    if not has_dated_pages:
        cleaned = re.sub(r"\bweekly spreads?\b", "weekly templates", cleaned, flags=re.I)
        cleaned = re.sub(r"\bweekly pages?\b", "weekly templates", cleaned, flags=re.I)
        cleaned = re.sub(r"\bdaily (?:dated )?pages?\b", "daily templates", cleaned, flags=re.I)
        cleaned = re.sub(r"\bdated weekly\b", "undated weekly layout", cleaned, flags=re.I)
        cleaned = re.sub(r"\bdated daily\b", "undated daily layout", cleaned, flags=re.I)
        cleaned = re.sub(r"\bweekly or daily dated pages?\b", "undated weekly and daily planning pages", cleaned, flags=re.I)

    # 2. Dashboard
    has_dashboard = truth_check._proven("dashboard", facts)[0]
    if not has_dashboard:
        cleaned = re.sub(r"\bdashboards?\b", "overview section", cleaned, flags=re.I)

    # 3. Year overview page
    has_year_overview = truth_check._proven("year overview page", facts)[0]
    if not has_year_overview:
        cleaned = re.sub(r"\byear overview(?:\s+pages?)?\b", "overview layout", cleaned, flags=re.I)
        cleaned = re.sub(r"\bat a glance\b", "overview", cleaned, flags=re.I)

    # 4. Duplicate link
    cleaned = re.sub(r"\bduplicate link\b", "import guide", cleaned, flags=re.I)
    cleaned = re.sub(r"\bduplicate\b", "import", cleaned, flags=re.I)

    # 5. Charts / progress bars
    has_charts = truth_check._proven("charts / progress bars", facts)[0]
    if not has_charts:
        cleaned = re.sub(r"\bcharts?\b", "summaries", cleaned, flags=re.I)
        cleaned = re.sub(r"\bgraphs?\b", "tables", cleaned, flags=re.I)
        cleaned = re.sub(r"\bprogress bars?\b", "trackers", cleaned, flags=re.I)

    # 6. Fillable / editable PDF
    if kind == "pdf":
        cleaned = re.sub(r"\bfillable(?:\s+pdf)?\b", "printable PDF", cleaned, flags=re.I)
        cleaned = re.sub(r"\beditable pdf\b", "printable PDF", cleaned, flags=re.I)
        cleaned = re.sub(r"\btype (?:on|into) the pdf\b", "write on the printed PDF", cleaned, flags=re.I)
        if not truth_check._proven("hyperlinks", facts)[0]:     # COA-2: real link annotations stay
            cleaned = re.sub(r"\bhyperlinked|hyperlinks?|clickable\b", "clean printable", cleaned, flags=re.I)

    # 7. Stickers / digital tablet version
    cleaned = re.sub(r"\bstickers?\b", "labels", cleaned, flags=re.I)
    if not truth_check._proven("digital tablet version", facts)[0]:
        cleaned = re.sub(r"\bgoodnotes\b|\bnotability\b|\bxodo\b|\btablet version\b", "printable edition", cleaned, flags=re.I)
        cleaned = re.sub(r"\bdigital planner\b", "printable planner", cleaned, flags=re.I)

    # 8. Unproven named parts (e.g. 'CurrencyRates tab', 'Use tab', 'MRR tracker')
    proven_names = set(truth_check._names(facts))

    def repl_unproven_named(m):
        full = m.group(0)
        prefix = m.group(1)
        suffix = m.group(2)
        words = prefix.split()
        while words and words[0].lower() in truth_check._NOT_NAMES:
            words = words[1:]
        if not words:
            return ""
        part = f"{' '.join(words)} {suffix}".strip().lower()
        part_words = [w for w in re.findall(r"[a-z]+", part) if w not in ("database", "page", "sheet", "tab", "tracker", "section", "the", "and")]
        if part_words and any(all(w in n for w in part_words) for n in proven_names):
            return full
        return ""

    cleaned = truth_check._NAMED.sub(repl_unproven_named, cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+,", ",", cleaned)
    cleaned = re.sub(r",\s*,+", ", ", cleaned)
    cleaned = re.sub(r"(,\s*)+(?=[\.\n]|$)", "", cleaned)
    # Second pass catches named parts left lowercase/capitalized oddly after rewrites.
    cleaned = truth_check._NAMED.sub(repl_unproven_named, cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+,", ",", cleaned)
    cleaned = re.sub(r",\s*,+", ", ", cleaned)
    cleaned = re.sub(r"(,\s*)+(?=[\.\n]|$)", "", cleaned)

    # 8b. Remove any remaining unproven named parts (case-insensitive second pass).
    proven_names = set(truth_check._names(facts))
    for _ in range(2):
        for m in list(truth_check._NAMED.finditer(cleaned)):
            full = m.group(0)
            prefix = m.group(1)
            suffix = m.group(2)
            words = prefix.split()
            while words and words[0].lower() in truth_check._NOT_NAMES:
                words = words[1:]
            if not words:
                cleaned = cleaned.replace(full, "", 1)
                continue
            part = f"{' '.join(words)} {suffix}".strip().lower()
            part_words = [w for w in re.findall(r"[a-z]+", part) if w not in ("database", "page", "sheet", "tab", "tracker", "section", "the", "and")]
            if part_words and any(all(w in n for w in part_words) for n in proven_names):
                continue
            cleaned = re.sub(re.escape(full), "", cleaned, count=1, flags=re.I)
        # catch lowercased remnants like "mrr tracker", "currencyrates tab"
        lower_named = re.compile(r"\b([a-z][\w'’&-]*(?:\s+[a-z][\w'’&-]*){0,3})\s+(database|page|sheet|tab|tracker|section)s?\b")
        for m in list(lower_named.finditer(cleaned)):
            full = m.group(0)
            prefix = m.group(1)
            suffix = m.group(2)
            words = prefix.split()
            while words and words[0].lower() in truth_check._NOT_NAMES:
                words = words[1:]
            if not words:
                continue
            part = f"{' '.join(words)} {suffix}".strip().lower()
            part_words = [w for w in re.findall(r"[a-z]+", part) if w not in ("database", "page", "sheet", "tab", "tracker", "section", "the", "and")]
            if part_words and any(all(w in n for w in part_words) for n in proven_names):
                continue
            cleaned = re.sub(re.escape(full), "", cleaned, count=1, flags=re.I)
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
        cleaned = re.sub(r"\s+,", ",", cleaned)
        cleaned = re.sub(r",\s*,+", ", ", cleaned)
        cleaned = re.sub(r"(,\s*)+(?=[\.\n]|$)", "", cleaned)

    # 9. Adjust page/sheet/database counts
    actual_count = facts["pages"] if facts["kind"] == "pdf" else (len(facts["sheets"]) or len(facts["md"]) + len(facts["csv"]))
    if actual_count > 0:
        def repl_cnt(m):
            raw_num = m.group(1).lower()
            unit = m.group(2)
            n = truth_check._NUMBERS.get(raw_num, int(raw_num) if raw_num.isdigit() else None)
            if n is not None and n > actual_count:
                return f"{actual_count} {unit}"
            return m.group(0)

        cleaned = truth_check._COUNT.sub(repl_cnt, cleaned)

    # 10. Clean raw ** in descriptions or text
    cleaned = re.sub(r"\*{2,}", "", cleaned)

    return cleaned


def _ensure_extra_proof_promises(listing_path: str, readme_path: str, facts: Dict[str, Any]) -> None:
    """Ensure listing/readme explicitly includes at least 3 proven facts so red flag check passes."""
    actual_count = facts["pages"] if facts["kind"] == "pdf" else (len(facts["sheets"]) or len(facts["md"]) + len(facts["csv"]))
    if actual_count <= 0:
        return

    proven_lines = []
    if facts["kind"] == "pdf":
        unit = "pages"
        proven_lines.append(f"- Includes {actual_count} {unit}")
        if "A4" in facts.get("pdf_sizes", []):
            proven_lines.append("- A4 format included")
        if "Letter" in facts.get("pdf_sizes", []):
            proven_lines.append("- Letter format included")
        for title in facts.get("titles", [])[:2]:
            proven_lines.append(f"- The {title} page")
    elif facts["kind"] == "sheets":
        unit = "worksheets"
        proven_lines.append(f"- Includes {actual_count} {unit}")
        if facts.get("formulas", 0) > 0:
            proven_lines.append("- formulas / automatic calculation included")
        if facts.get("validations", 0) > 0:
            proven_lines.append("- drop-down menus included")
        for sheet in facts.get("sheets", [])[:2]:
            proven_lines.append(f"- The {sheet} tab")
    elif facts["kind"] == "notion":
        unit = "worksheets"
        proven_lines.append(f"- Includes {actual_count} {unit}")
        for csv_name in list(facts.get("csv", {}).keys())[:2]:
            name = os.path.splitext(csv_name)[0].replace("-", " ").title()
            proven_lines.append(f"- The {name} database")
        for md_name in list(facts.get("md", {}).keys())[:2]:
            name = os.path.splitext(md_name)[0].replace("-", " ").title()
            proven_lines.append(f"- The {name} page")

    if os.path.exists(listing_path) and len(proven_lines) >= 2:
        try:
            with open(listing_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            check_res = truth_check.check(os.path.dirname(listing_path), with_images=False)
            if check_res["score"] >= truth_check.RED_FLAG and len(check_res["proven"]) < truth_check.EXTRA_PROOF_PROMISES:
                extra_block = "\n\n### Verified Deliverables\n" + "\n".join(proven_lines) + "\n"
                with open(listing_path, "w", encoding="utf-8") as f:
                    f.write(content + extra_block)
        except OSError:
            pass


def repair_by_listing_rewrite(folder: str, facts: Dict[str, Any]) -> None:
    """Rewrite listing.md and README.md so promises match reality."""
    kind = facts.get("kind", "unknown")
    if kind == "unknown":
        spec = product_builder.spec_from_folder(folder)
        kind = spec.get("kind", "planner")

    listing_path = os.path.join(folder, "listing.md")
    if os.path.exists(listing_path):
        with open(listing_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        sanitized = sanitize_listing_text_for_facts(content, facts, kind)
        with open(listing_path, "w", encoding="utf-8") as f:
            f.write(sanitized)

    readme_path = os.path.join(folder, "README.md")
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        sanitized = sanitize_listing_text_for_facts(content, facts, kind)
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(sanitized)

    # Ensure red flag requirement (at least 3 proven claims) is satisfied
    _ensure_extra_proof_promises(listing_path, readme_path, facts)

    # Clean raw ** in cover_image_idea.txt if present
    cover_idea = os.path.join(folder, "cover_image_idea.txt")
    if os.path.exists(cover_idea):
        try:
            with open(cover_idea, "r", encoding="utf-8", errors="ignore") as f:
                ctext = f.read()
            if "**" in ctext:
                with open(cover_idea, "w", encoding="utf-8") as f:
                    f.write(ctext.replace("**", ""))
        except OSError:
            pass


def _can_small_rebuild(problems: List[str], facts: Dict[str, Any]) -> bool:
    """Check if the failure is just a missing small part (like daily/dated page in a planner)

    that can be honestly solved by rebuilding once with the existing builder.
    """
    if facts.get("kind") != "pdf":
        return False
    daily_dated_issue = any("weekly or daily dated pages" in p.lower() for p in problems)
    return daily_dated_issue


def repair_by_rebuild(folder: str, approval_id: int, out_dir: str) -> bool:
    """Ask existing product builder to rebuild once with small missing parts added."""
    spec = product_builder.spec_from_folder(folder)
    if spec.get("kind") != "planner":
        return False

    spec["approval_id"] = approval_id
    folder_name = os.path.basename(folder)
    parts = folder_name.split("-", 1)
    short_name = parts[1] if len(parts) > 1 else folder_name
    spec["short_name"] = short_name

    # Add missing dated/daily page component
    has_daily = spec.get("daily_page", False)
    has_week = any("week" in (p.get("title") or "").lower() for p in spec.get("pages", []))
    if not has_daily and not has_week:
        spec["pages"] = list(spec.get("pages") or [])
        spec["pages"].append({
            "title": "Week 1",
            "subtitle": "Weekly planning schedule",
            "columns": 1,
            "sections": [{"heading": "Daily Schedule", "type": "lines", "count": 6}],
        })

    listing_path = os.path.join(folder, "listing.md")
    if os.path.exists(listing_path):
        with open(listing_path, "r", encoding="utf-8", errors="ignore") as f:
            ltext = f.read()
        tags = re.findall(r"^-\s+(.*)$", ltext, re.MULTILINE)
        buyer_m = re.search(r"\*\*Buyer:\*\*\s*(.*?)\s\s", ltext)
        spec["listing"] = {
            "title": spec.get("name", "Planner"),
            "price_usd": 3.0,
            "buyer": buyer_m.group(1) if buyer_m else "General",
            "platform": "Gumroad",
            "description": ltext[:300],
            "tags": tags or ["planner"],
        }
    else:
        spec["listing"] = {
            "title": spec.get("name", "Planner"),
            "price_usd": 3.0,
            "buyer": "General",
            "platform": "Gumroad",
            "description": "Printable planner",
            "tags": ["planner"],
        }
    spec["instructions"] = ["Print at 100% scale and use."]
    spec["cover_image_idea"] = "Flat lay of planner pages."

    try:
        product_builder.build_product(spec, approval_id, out_dir=out_dir, folder_name=folder_name)
        return True
    except Exception as exc:
        logger.warning(f"Rebuild failed for #{approval_id}: {exc}")
        return False


def repair_product(approval_id: int, folder_name: str, db_path: Optional[str] = None,
                   out_dir: Optional[str] = None, now=None) -> Dict[str, Any]:
    """Attempt the cheapest honest repair for one product folder."""
    out_dir = out_dir or PRODUCTS_DIR
    day = _utc_day(now)
    conn = connect(db_path)
    try:
        folder = os.path.join(out_dir, folder_name)
        if not os.path.isdir(folder):
            return {"approval_id": approval_id, "folder": folder_name, "verdict": "needs fix",
                    "action": "missing", "problems": ["Folder not found"]}

        rounds_today = _repair_rounds_today(conn, approval_id, day)
        if rounds_today >= MAX_ROUNDS_PER_PACK_PER_DAY:
            return _hold_for_day(
                conn, approval_id, folder_name, day,
                f"2 repair rounds ayyayi, inka fix avvaledu; owner review kavali ({day})",
            )

        problems, check_res, facts = _unmet_claims_and_problems(folder)
        if check_res.get("verdict") == "ready" and not _missing_or_invalid_images(folder):
            _record_verdict(db_path, approval_id, folder_name, "ready", check_res.get("score", 100), [])
            return {"approval_id": approval_id, "folder": folder_name, "verdict": "ready", "action": "none", "problems": []}

        actions = []
        reasons = " | ".join(problems[:3])

        bad_images = _missing_or_invalid_images(folder)
        raw_md_images = any("raw **" in p.lower() and "image" in p.lower() for p in problems)
        image_problem = bad_images or raw_md_images or any("listing image" in p.lower() for p in problems)
        small_rebuild_initial = _can_small_rebuild(problems, facts)

        # (d-first for small structural gaps) rebuild once when a small dated/weekly part is missing.
        if small_rebuild_initial:
            if repair_by_rebuild(folder, approval_id, out_dir):
                actions.append("small_rebuild")
                facts = truth_check.facts(folder)
            else:
                actions.append("small_rebuild_failed")

        # (a) rewrite listing/readme/cover idea to match facts only.
        facts = truth_check.facts(folder)
        problems, check_res, facts = _unmet_claims_and_problems(folder)
        listing_promises = any(
            p.startswith("Promises '") or "red flag" in p.lower() or "promises" in p.lower()
            for p in problems
        )
        if listing_promises or (not image_problem and not small_rebuild_initial):
            repair_by_listing_rewrite(folder, facts)
            if "listing_rewrite" not in actions:
                actions.append("listing_rewrite")

        # (b)/(c) redraw missing/bad/raw-markdown images from real pages/files.
        problems, check_res, facts = _unmet_claims_and_problems(folder)
        bad_images = _missing_or_invalid_images(folder)
        raw_md_images = any("raw **" in p.lower() and "image" in p.lower() for p in problems)
        image_problem = bad_images or raw_md_images or any("listing image" in p.lower() for p in problems)
        if image_problem or "raw **" in " ".join(problems).lower():
            try:
                _redraw_listing_images(folder)
                actions.append("redraw_images")
            except Exception as exc:
                logger.warning("Image redraw failed for #%s: %s", approval_id, exc)
                actions.append("redraw_images_failed")

        # Final listing cleanup after rebuild/redraw.
        facts = truth_check.facts(folder)
        repair_by_listing_rewrite(folder, facts)

        tc_result = product_builder.truth_check_folder(
            approval_id, folder_name, db_path=db_path, out_dir=out_dir, notify_fn=lambda msg: True
        )
        verdict = tc_result.get("verdict", "needs fix")
        remaining = tc_result.get("problems", [])
        bad_after = _missing_or_invalid_images(folder)
        if bad_after and verdict == "ready":
            verdict = "needs fix"
            remaining = remaining + [f"Missing or invalid listing images: {', '.join(sorted(set(bad_after)))}"]
        # truth_check_folder() with notify_fn records verdict to DB; keep that, but log our round.
        try:
            log_conn = connect(db_path)
            try:
                _log_repair(log_conn, approval_id, day, verdict, "+".join(actions) or "none", reasons)
                rounds_after = _repair_rounds_today(log_conn, approval_id, day)
            finally:
                log_conn.close()
        except Exception as exc:
            logger.warning(f"Repair round for #{approval_id} not written down: {type(exc).__name__}")
            rounds_after = 1
        action = "+".join(actions) or "none"
        # Backward-compatible primary action names expected by existing tests/callers.
        if "small_rebuild" in actions:
            action = "small_rebuild"
        elif "small_rebuild_failed" in actions and "listing_rewrite" in actions:
            action = "listing_rewrite_fallback"
        elif actions == ["listing_rewrite"]:
            action = "listing_rewrite"
        result = {
            "approval_id": approval_id,
            "folder": folder_name,
            "action": action,
            "actions": actions,
            "verdict": verdict,
            "score": tc_result.get("score", 0),
            "problems": remaining,
            "rounds_today": rounds_after,
        }
        if verdict != "ready" and rounds_after >= MAX_ROUNDS_PER_PACK_PER_DAY:
            hold_conn = connect(db_path)
            try:
                hold = _hold_for_day(
                    hold_conn, approval_id, folder_name, day,
                    f"2 repair rounds ayyayi, inka fix avvaledu: {'; '.join(remaining[:2])[:180]}",
                )
            finally:
                hold_conn.close()
            result.update(hold)
            result["action"] = action
            result["actions"] = actions
        return result
    finally:
        conn.close()


def _record_verdict(db_path: Optional[str], approval_id: int, folder: str, verdict: str,
                    score: int, problems: List[str]) -> None:
    """Update truth_checks and product_builds."""
    conn = connect(db_path)
    try:
        status = "built" if verdict == "ready" else "needs_fix"
        note = "ready" if status == "built" else ("needs fix: " + "; ".join(problems[:2]))[:300]
        conn.execute(
            "UPDATE product_builds SET status = ?, note = ? WHERE approval_id = ?",
            (status, note, approval_id),
        )
        conn.execute(
            "INSERT OR REPLACE INTO truth_checks (approval_id, verdict, score, notified) "
            "VALUES (?, ?, ?, ?)",
            (approval_id, verdict, score, verdict),
        )
        conn.commit()
    finally:
        conn.close()


def get_products_needing_repair(db_path: Optional[str] = None, out_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    """Find all built products whose truth check status is NEEDS FIX."""
    out_dir = out_dir or PRODUCTS_DIR
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT b.approval_id, b.folder, tc.verdict "
            "FROM product_builds b "
            "LEFT JOIN truth_checks tc ON b.approval_id = tc.approval_id "
            "WHERE b.status = 'needs_fix' OR tc.verdict = 'needs fix' OR tc.verdict = 'needs_fix'"
        ).fetchall()
    finally:
        conn.close()

    candidates = []
    seen = set()
    for app_id, folder, tc_verdict in rows:
        if not app_id or app_id in seen:
            continue
        seen.add(app_id)
        if not folder:
            if os.path.isdir(out_dir):
                match = next((d for d in os.listdir(out_dir) if d.startswith(f"{app_id}-")), None)
                if match:
                    folder = match
        if folder and os.path.isdir(os.path.join(out_dir, folder)):
            candidates.append({"approval_id": app_id, "folder": folder})

    return sorted(candidates, key=lambda x: x["approval_id"])


def run_daily(db_path: Optional[str] = None, out_dir: Optional[str] = None,
              llm=None, max_repairs: int = DEFAULT_MAX_REPAIRS, now=None) -> Dict[str, Any]:
    """Public daily entry point for product repairs.

    Guarded: catches all unexpected exceptions, records them, and returns a summary.
    Never crashes or stops the normal pipeline. Respects kill switch and daily limit.
    Max 2 repair rounds per pack per day; then the pack is held with a reason.
    """
    day = _utc_day(now)
    summary: Dict[str, Any] = {
        "status": "ok",
        "day": day,
        "attempted": 0,
        "repaired": 0,
        "still_needs_fix": 0,
        "held": 0,
        "errors": 0,
        "results": [],
    }

    try:
        if guardrails.is_killed():
            summary["status"] = "killed"
            summary["reason"] = "Kill switch is active"
            return summary

        if not guardrails.automation_allowed(db_path):
            summary["status"] = "held"
            summary["reason"] = "Automation held by owner policy"
            return summary

        out_dir = out_dir or PRODUCTS_DIR
        candidates = get_products_needing_repair(db_path=db_path, out_dir=out_dir)

        repairs_allowed = min(max_repairs, DEFAULT_MAX_REPAIRS)
        # CNC-1: every NEEDS FIX pack is re-checked the same day (truth check only, no rewrite, no AI);
        # the repair actions stay limited to repairs_allowed packs per day.
        summary["rechecked"] = 0
        for item in candidates[repairs_allowed:]:
            try:
                problems, check_res, _facts = _unmet_claims_and_problems(os.path.join(out_dir, item["folder"]))
                summary["rechecked"] += 1
                if check_res.get("verdict") == "ready" and not _missing_or_invalid_images(os.path.join(out_dir, item["folder"])):
                    _record_verdict(db_path, item["approval_id"], item["folder"], "ready", check_res.get("score", 100), [])
                    summary["repaired"] += 1
                    summary["results"].append({"approval_id": item["approval_id"], "folder": item["folder"],
                                               "verdict": "ready", "action": "recheck", "problems": []})
            except Exception as item_exc:
                logger.exception(f"Error re-checking product #{item['approval_id']}: {item_exc}")
                summary["errors"] += 1
        for item in candidates[:repairs_allowed]:
            app_id = item["approval_id"]
            folder = item["folder"]
            summary["attempted"] += 1
            try:
                res = repair_product(app_id, folder, db_path=db_path, out_dir=out_dir, now=now)
                summary["results"].append(res)
                verdict = res.get("verdict")
                if verdict == "ready":
                    summary["repaired"] += 1
                elif verdict == "held":
                    summary["held"] += 1
                    summary["still_needs_fix"] += 1
                else:
                    summary["still_needs_fix"] += 1
            except Exception as item_exc:
                logger.exception(f"Error repairing product #{app_id}: {item_exc}")
                summary["errors"] += 1
                summary["still_needs_fix"] += 1
                summary["results"].append({
                    "approval_id": app_id,
                    "folder": folder,
                    "verdict": "needs fix",
                    "error": str(item_exc),
                })

    except Exception as exc:
        logger.exception(f"Unexpected error in run_daily: {exc}")
        summary["status"] = "error"
        summary["error"] = str(exc)

    try:
        conn = connect(db_path)
        try:
            _save_daily_summary(conn, summary.get("day", day), summary)
        finally:
            conn.close()
    except Exception as exc:
        logger.warning(f"Repair summary not saved: {type(exc).__name__}")
    return summary


def _save_daily_summary(conn, day: str, summary: Dict[str, Any]) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS product_repair_daily (day TEXT PRIMARY KEY, repaired INTEGER, held INTEGER, still_needs_fix INTEGER, attempted INTEGER, ts TEXT)"
    )
    conn.execute(
        "INSERT OR REPLACE INTO product_repair_daily (day,repaired,held,still_needs_fix,attempted,ts) VALUES (?,?,?,?,?,?)",
        (
            day,
            int(summary.get("repaired", 0) or 0),
            int(summary.get("held", 0) or 0),
            int(summary.get("still_needs_fix", 0) or 0),
            int(summary.get("attempted", 0) or 0),
            datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(),
        ),
    )
    conn.commit()


def last_daily_summary(db_path: Optional[str] = None, now=None) -> Dict[str, Any]:
    day = _utc_day(now)
    conn = connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS product_repair_daily (day TEXT PRIMARY KEY, repaired INTEGER, held INTEGER, still_needs_fix INTEGER, attempted INTEGER, ts TEXT)"
        )
        row = conn.execute(
            "SELECT repaired, held, still_needs_fix, attempted FROM product_repair_daily WHERE day = ?",
            (day,),
        ).fetchone()
        if not row:
            return {}
        return {
            "day": day,
            "repaired": int(row[0] or 0),
            "held": int(row[1] or 0),
            "still_needs_fix": int(row[2] or 0),
            "attempted": int(row[3] or 0),
        }
    finally:
        conn.close()


def daily_report_line(summary: Dict[str, Any]) -> str:
    repaired = int(summary.get("repaired", 0) or 0)
    held = int(summary.get("held", 0) or 0)
    if repaired <= 0 and held <= 0:
        return ""
    parts = []
    if repaired > 0:
        parts.append(f"{repaired} packs READY ayyayi")
    if held > 0:
        parts.append(f"{held} hold")
    return "Repair: " + ", ".join(parts) + "."
    parser.add_argument("--db", default=None, help="Path to database")
    parser.add_argument("--out", default=None, help="Path to products output folder")
    parser.add_argument("--max", type=int, default=DEFAULT_MAX_REPAIRS, help="Max repairs")
    args = parser.parse_args()

    result = run_daily(db_path=args.db, out_dir=args.out, max_repairs=args.max)
    print(f"Repair run complete: {result}")
