"""daily_report.py — one short Telegram health report a day, plus a weekly letter on Sundays.

Sent by the Telegram step of the cloud run (telegram_inbox.run) to the owner chat only:
  - once a day, on the first run after 03:30 UTC
  - plain text, short: AI providers OK/FAIL, drafts made / waiting / approved, products built,
    GitHub minutes used this month, errors
  - on Sundays a weekly letter is added: made, approved, rejected (top reasons), real earnings only

Nothing here is sent to an AI model.
"""
import datetime
import os
import pathlib
import re
import sqlite3
from zoneinfo import ZoneInfo

import guardrails
import daily_receipts
import product_counts

SEND_AFTER = datetime.time(3, 30)   # UTC
IST = ZoneInfo("Asia/Kolkata")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _q(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except sqlite3.Error:
        return []   # table not created yet on a fresh database


def _count(conn, sql, args=()):
    rows = _q(conn, sql, args)
    return int(rows[0][0] or 0) if rows else 0


def _providers(conn, since_day):
    rows = _q(conn, "SELECT provider, SUM(ok), SUM(fail) FROM provider_log WHERE day >= ? GROUP BY provider "
                    "ORDER BY provider", (since_day,))
    import llm_provider_state
    cf_rest=llm_provider_state.cloudflare_long_failure(conn)
    rows=[r for r in rows if not (cf_rest and r[0]=="Cloudflare")]
    parts = [f"{p} {'OK' if ok else 'FAIL'} ({ok} ok, {fail} failed)" for p, ok, fail in rows]
    import llm_router
    header = "AI: " + "; ".join(parts) if parts else "AI: not used in the last day"
    reasons = llm_router.provider_reason_lines(conn)
    reasons = [line for line in reasons if not optional_missing(line)
               and not (cf_rest and line.startswith("Cloudflare:"))]
    return header + "\n" + "\n".join(reasons)


def optional_missing(line):
    return (line.split(':', 1)[0] in {'OpenRouter', 'FreeLLMAPI', 'GitHubModels'}
            and ('key ledu' in line or ': OFF' in line))


def _clock_status(status_fn=None):
    try:
        if status_fn is None:
            import always_on
            status_fn = always_on.status
        return status_fn() or {}
    except Exception:
        return {}


def door_bell_line(reply):
    if not reply:
        return 'Door bell: unknown'
    from deploy_worker import source_version
    line = ('Door bell: latest ✅' if reply.get('code_hash') == source_version()
            else 'Door bell: old ⚠️; update inka kaaledu')
    if reply.get('telegram_token_ok') == 'no':
        line += '; Worker does NOT accept Telegram token — lead check kavali'
    return line


def last_run_line(reply, db_path=None, now=None, state_path=None):
    import json
    import math
    minutes = reply.get('minutes_since_last_success')
    if type(minutes) in (int, float) and math.isfinite(minutes) and minutes >= 0:
        return f'Last good run: {round(minutes)} min ago'
    if state_path is None and os.environ.get('RUNNER_TEMP'):
        state_path = pathlib.Path(os.environ['RUNNER_TEMP']) / 'robot-failure-state.json'
    if state_path:
        try:
            value = json.loads(pathlib.Path(state_path).read_text()).get('last_successful_run')
            stamp = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=datetime.timezone.utc)
            current = now or _now()
            if current.tzinfo is None:
                current = current.replace(tzinfo=datetime.timezone.utc)
            minutes = (current - stamp).total_seconds() / 60
            if minutes >= 0:
                return f'Last good run: {round(minutes)} min ago (saved run state)'
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    import run_facts
    fact=run_facts.latest(db_path, now or _now())
    if fact:
        current=now or _now()
        if current.tzinfo is None:current=current.replace(tzinfo=datetime.timezone.utc)
        return f'Last robot run: {round((current-fact[0]).total_seconds()/60)} min ago ({fact[1]})'
    return 'Last good run: record ledu (alarm/cache lo successful run timestamp ledu)'


def _minutes(status_fn=None, reply=None):
    reply = reply if reply is not None else _clock_status(status_fn)
    runs = reply.get('month_runs')
    if type(runs) is not int or runs < 0:
        return "GitHub runs: unknown this month (alarm clock not reachable)"
    return f"GitHub runs: {runs} this month (public repo — free)"


def _count_ready_upload_packs(products_dir=None):
    """Count folders under products_dir/upload/ containing product.zip and listing.txt."""
    if products_dir is None:
        try:
            import product_builder
            products_dir = product_builder.PRODUCTS_DIR
        except Exception:
            products_dir = "exported_content/products"
    upload_dir = pathlib.Path(products_dir) / "upload"
    if not upload_dir.is_dir():
        return 0
    count = 0
    try:
        entries = sorted(upload_dir.iterdir())
    except OSError:
        return 0
    for entry in entries:
        try:
            if entry.is_dir() and (entry / "product.zip").is_file() and (entry / "listing.txt").is_file():
                count += 1
        except OSError:
            continue
    return count


def owner_numbers(db_path=None, products_dir=None, now=None):
    """Shared measured facts for reports and read-only owner talk."""
    import product_builder
    import tg_listed
    products = products_dir or product_builder.PRODUCTS_DIR
    import phone_ready
    counts = phone_ready.view(db_path, products, now=now)
    path = product_path(db_path, now)
    return {'ready_packs': counts['upload_ready'] if counts is not None else _count_ready_upload_packs(products),
            'listed': len(tg_listed.listed_ids(db_path)), 'drafts': path['drafts_waiting'],
            'proposals': path['proposals_waiting'], 'needs_fix': path['needs_fix']}


def upload_packs_line(products_dir=None, db_path=None, now=None):
    """One safe status line showing count of ready upload packs."""
    import product_builder
    import product_counts
    counts = product_counts.snapshot(db_path, products_dir or product_builder.PRODUCTS_DIR, now=now)
    n = counts["upload_ready"] if counts is not None else _count_ready_upload_packs(products_dir)
    if n > 0:
        return f"Upload packs ready: {n} (send /packs to see them)"
    return "Upload packs ready: 0"


PRODUCT = "kind = 'public_draft'"   # product drafts; every other kind is a proposal (CCG-4)
_STUCK_PREFIX = re.compile(r"^(?:Product #\d+:\s*)?(?:needs fix:\s*)?")


def _hours_since(ts, now):
    try:
        then = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    if then.tzinfo is not None:
        then = then.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return max(0, int((now - then).total_seconds() // 3600))


def product_path(db_path=None, now=None):
    """The product path in numbers for the last 24 hours (CCG-4): product drafts waiting (oldest hours), proposals
    waiting (Scout / Trend / code patch / tool / media + Self-Improvement Proposals), product drafts approved
    (owner / auto), products built, needs-fix with the top reason. Proposals are never counted as product drafts."""
    now = now or _now()
    if now.tzinfo is not None:
        now = now.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    since = (now - datetime.timedelta(days=1)).isoformat()
    conn = guardrails.connect(db_path)
    try:
        waiting_ts = [r[0] for r in _q(conn, f"SELECT ts FROM approvals WHERE status = 'pending' AND {PRODUCT}")]
        proposals = _count(conn, f"SELECT COUNT(*) FROM approvals WHERE status = 'pending' AND NOT ({PRODUCT})")
        rules = _count(conn, "SELECT COUNT(*) FROM learned_rules WHERE status = 'proposed'")
        auto = _count(conn, f"SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND {PRODUCT} "
                            "AND decided_ts >= ? AND reason = 'auto-approved'", (since,))
        approved = _count(conn, f"SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND {PRODUCT} "
                                "AND decided_ts >= ?", (since,))
        built = _count(conn, "SELECT COUNT(*) FROM product_builds WHERE status = 'built' AND ts >= ?", (since,))
        council_waiting = _count(conn, "SELECT COUNT(*) FROM product_deliveries WHERE status='waiting_ai'")
        council_improved = _count(conn, "SELECT COUNT(*) FROM council_approved_reviews WHERE candidate!='' AND ts>=?", (since,))
        council_rejected = _count(conn, "SELECT COUNT(*) FROM council_approved_reviews WHERE status='rejected' AND ts>=?", (since,))
        fix_rows = _q(conn, "SELECT approval_id, status, note FROM product_builds WHERE status IN "
                            "('needs_fix', 'retry', 'failed') AND ts >= ?", (since,))
        fix_notes = [r[2] or "" for r in fix_rows]
    finally:
        conn.close()
    ages = [h for h in (_hours_since(ts, now) for ts in waiting_ts) if h is not None]
    reasons = {}
    for note in fix_notes:
        reason = _STUCK_PREFIX.sub("", note).strip()[:80] or "reason not saved"
        reasons[reason] = reasons.get(reason, 0) + 1
    top = sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if reasons else ""
    import fix_reasons
    import product_builder
    sides = {side: 0 for side in fix_reasons.SIDES}
    for aid, status, note in fix_rows:
        sides[fix_reasons.classify(status, note, product_builder.is_held(aid, db_path))[0]] += 1
    return {"drafts_waiting": len(waiting_ts), "oldest_hours": max(ages) if ages else 0,
            "proposals_waiting": proposals, "rule_proposals": rules, "approved": approved,
            "approved_auto": auto, "approved_owner": approved - auto, "built": built,
            "needs_fix": len(fix_notes), "top_reason": top, "fix_robot": sides["robot"],
            "fix_owner": sides["owner"], "fix_wait": sides["wait"], "council_waiting": council_waiting,
            "council_improved": council_improved, "council_rejected": council_rejected}


def product_path_lines(db_path=None, now=None, include_built=True):
    """Owner lines (Tenglish, no amounts) for the daily report and /today. The daily report already has its
    'Products built' line, so it passes include_built=False."""
    p = product_path(db_path, now)
    lines = [f"Product drafts waiting: {p['drafts_waiting']}"
             + (f" (oldest {p['oldest_hours']}h; enduku: /autoapprove status)" if p["drafts_waiting"] else ""),
             (f"Proposals waiting: {p['proposals_waiting']} + {p['rule_proposals']} Self-Improvement "
              "(product drafts kaadu, meere decide)" if p['proposals_waiting'] or p['rule_proposals'] else 'Proposals waiting: 0'),
             f"Approved today: {p['approved']} (owner {p['approved_owner']}, auto {p['approved_auto']})"]
    import product_pipeline
    progress = product_pipeline.build_progress(db_path, now)
    lines.append(f"Built today: {progress['built_today']} / queue {progress['queue']} / why waiting: {progress['why']}")
    with guardrails.connect(db_path) as conn:
        rows = _q(conn, "SELECT value FROM control WHERE key='kit_backfill'")
    if rows:
        import json
        try:
            kits = json.loads(rows[0][0])
            lines.append(f"Upload kits: last pass completed {kits['completed']}; fix/check {kits['blocked'] + kits['unchecked']}")
        except (ValueError, KeyError, TypeError):
            pass
    queued = sum(product_pipeline.buildable(item['title'], item['payload'])
                 for item in product_pipeline.pending(db_path))
    if queued:
        lines.append(f"Approved build queue: {queued} (ee report tarvata ade run lo build; migilite next run; /packs)")
    if p['council_waiting'] or p['council_improved'] or p['council_rejected']:
        lines.append(f"Buyer checks: AI kosam waiting {p['council_waiting']} | improve chesinavi {p['council_improved']} | reject {p['council_rejected']}")
    split = ""
    if p["needs_fix"]:
        split = (f" — robot fix chestondi {p['fix_robot']}, owner decision kavali {p['fix_owner']}"
                 + (f", AI/limit wait {p['fix_wait']}" if p["fix_wait"] else ""))
    lines.append(f"Needs fix today: {p['needs_fix']}" + (f" (top: {p['top_reason']})" if p["needs_fix"] else "")
                 + split)
    return lines


def daily_text(db_path=None, now=None, status_fn=None, products_dir=None):
    now = now or _now()
    import selltest
    selltest.sync_ready(db_path, products_dir, now)
    since = (now - datetime.timedelta(days=1)).isoformat()
    conn = guardrails.connect(db_path)
    # CCG-4: "Drafts" are product drafts only; proposals have their own line (product_path_lines)
    made = _count(conn, f"SELECT COUNT(*) FROM approvals WHERE ts >= ? AND {PRODUCT}", (since,))
    waiting = _count(conn, f"SELECT COUNT(*) FROM approvals WHERE status = 'pending' AND {PRODUCT}")
    approved = _count(conn, f"SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND decided_ts >= ? "
                            f"AND {PRODUCT}", (since,))
    built = _count(conn, "SELECT COUNT(*) FROM product_builds WHERE status = 'built' AND ts >= ?", (since,))
    failed = _count(conn, "SELECT COUNT(*) FROM tasks WHERE status = 'failed' AND finished_ts >= ?", (since,))
    retries = _count(conn, "SELECT COUNT(*) FROM tasks WHERE status = 'queued' AND error IS NOT NULL")
    providers = _providers(conn, (now - datetime.timedelta(days=1)).date().isoformat())
    buttons = _count(conn, "SELECT COUNT(*) FROM button_log WHERE ts >= ?", (since,))
    auto_rejected = _count(conn, "SELECT COUNT(*) FROM approvals WHERE status = 'rejected' AND decided_ts >= ? "
                                 "AND (reason LIKE 'Low score (auto)%' OR reason IN ('checker problem', 'owner time ayipoyindi', 'Buyer details inka ready kaaledu; Draft improve cheyali', 'Idee lanti Pack already undi; kottha buyer use kavali', 'Daily approval limit aipoyindi; 24h Draft time complete'))", (since,))
    # Only the robot's own decisions: the owner's button approvals have no reason (CCG-1 cause 4)
    auto_approved = _count(conn, "SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND decided_ts >= ? "
                                 "AND reason = 'auto-approved'", (since,))
    built_rows = _q(conn, "SELECT pb.approval_id, pb.folder, a.title, a.status "
                          "FROM product_builds pb LEFT JOIN approvals a ON a.id = pb.approval_id "
                          "WHERE pb.status = 'built' AND pb.ts >= ? "
                          "ORDER BY pb.ts DESC, pb.approval_id DESC LIMIT 5", (since,))
    paused = guardrails.is_paused(db_path)
    conn.close()

    built_titles = []
    for aid, folder, title, status in built_rows:
        if status == "pending":
            label = f"Draft #{aid}" if aid is not None else "Draft"
        else:
            label = (title or folder or (f"Draft #{aid}" if aid is not None else "Product")).strip()
        from owner_titles import owner_title
        built_titles.append(owner_title({'title':label,'folder':folder if status!='pending' else None}))
    built_line = "Built products (last 24h): " + (", ".join(built_titles) if built_titles else "none")

    if waiting > 0:
        next_step = "Next step for owner: approve or reject drafts in /list"
    elif built > 0:
        next_step = "Next step for owner: check upload packs"
    else:
        next_step = "Next step for owner: nothing needed"

    clock = _clock_status(status_fn)
    errors = []
    if failed:
        errors.append(f"{failed} task(s) failed for good")
    if retries:
        errors.append(f"{retries} task(s) waiting to retry")

    import button_timing
    numbers = owner_numbers(db_path, products_dir, now)
    import gumroad_autolist
    robot_lists = gumroad_autolist.enabled(db_path)
    if not gumroad_autolist.configured_token():
        action = "/gumroad guide — Gumroad Settings → Advanced → Create application → Generate access token; GitHub Settings → Secrets and variables → Actions → New repository secret: GUMROAD_ACCESS_TOKEN."
        next_step = "Next step for owner: Gumroad setup okkasari cheyandi"
    elif robot_lists:
        action = '/autolist status — Robot listing counts chudandi.'
        next_step = 'Robot next run lo guarded Packs list chestundi'
    elif numbers['listed'] < numbers['ready_packs']:
        action = '/listnext — ready Pack ni Gumroad lo pettandi.'
        next_step = 'Next step for owner: check upload packs'
    elif waiting:
        action = '/list — Drafts chusi decide cheyandi.'
    elif numbers['needs_fix']:
        action = '/ready — Pack fixes chudandi.'
        next_step = 'Next step for owner: check pack fixes'
    else:
        action = '/today — ee roju pani chudandi.'
    flat = lambda value: '; '.join(str(value).splitlines())
    lines = ["Meeru cheyali: " + action,
             f"Chilli Gavva daily report ({now:%Y-%m-%d})",
             f"Drafts: {made} made, {waiting} waiting, {approved} approved (last 24h); "
             f"Auto-decided (last 24h): {auto_approved} approved, {auto_rejected} rejected",
             f"Products built: {built}; " + built_line,
             '; '.join(product_path_lines(db_path, now, include_built=False)) + '; '
             + __import__('council_learning').report_line(db_path, now),
             upload_packs_line(products_dir=products_dir, db_path=db_path, now=now) + f"; Listed: {numbers['listed']}",
             flat(product_counts.sell_test_line(db_path, products_dir, now)),
             '; '.join((_minutes(reply=clock), door_bell_line(clock), last_run_line(clock, db_path, now))),
             button_timing.line(db_path, now) + f"; Button presses received in the last 24h: {buttons}",
             "Errors: " + ("; ".join(errors) if errors else "none")
             + "; " + __import__("telegram_selfcheck").line(db_path)
             + ("; Status: PAUSED (send /resume to start again)" if paused else "")]
    if robot_lists:
        lines[0] = f'Robot list chesindi: {gumroad_autolist.listed_today(db_path,now)} (ee roju, max 2); '+action
    block = flat(selltest.report_block(db_path, now, products_dir))
    review = flat(selltest.review_block(db_path, now))
    if block or review:
        lines.append('; '.join(value for value in (block,review) if value))
    lines.append(next_step + '; Next: ' + action)
    provider_lines=providers.splitlines()
    if robot_lists and len(provider_lines)>2:
        lines.extend([provider_lines[0], '; '.join(provider_lines[1:])])
    else:
        lines.extend(provider_lines)
    import gumroad_samples
    funnel=gumroad_samples.report(db_path)
    if funnel:lines[5]+='; '+funnel.replace('\n','; ')
    return "\n".join(lines)


def weekly_text(db_path=None, now=None):
    now = now or _now()
    since = (now - datetime.timedelta(days=7)).isoformat()
    conn = guardrails.connect(db_path)
    made = _count(conn, "SELECT COUNT(*) FROM approvals WHERE ts >= ?", (since,))
    approved = _count(conn, "SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND decided_ts >= ?", (since,))
    rejected = _count(conn, "SELECT COUNT(*) FROM approvals WHERE status = 'rejected' AND decided_ts >= ?", (since,))
    reasons = _q(conn, "SELECT reason, COUNT(*) FROM approvals WHERE status = 'rejected' AND decided_ts >= ? "
                       "AND reason IS NOT NULL GROUP BY reason ORDER BY COUNT(*) DESC, reason LIMIT 3", (since,))
    built = _count(conn, "SELECT COUNT(*) FROM product_builds WHERE status = 'built' AND ts >= ?", (since,))
    real_week = _q(conn, "SELECT COALESCE(SUM(earnings), 0) FROM campaigns WHERE source = 'real' "
                         "AND status != 'VOIDED' AND timestamp >= ?", (since,))
    real_all = _q(conn, "SELECT COALESCE(SUM(earnings), 0) FROM campaigns WHERE source = 'real' AND status != 'VOIDED'")
    conn.close()
    week = float(real_week[0][0]) if real_week else 0.0
    total = float(real_all[0][0]) if real_all else 0.0
    top = ", ".join(f"{r} ({n})" for r, n in reasons) or "no reasons given"

    lines = [
        "Sunday letter (last 7 days)",
        f"Made: {made} drafts, {built} products built",
        f"Approved: {approved}. Rejected: {rejected} (top reasons: {top})",
        f"Real money: ${week:.2f} this week, ${total:.2f} in total (only payouts recorded with proof)"
    ]

    import llm_router
    missing = [line for line in llm_router.provider_reason_lines(db_path) if optional_missing(line)]
    if missing:
        lines.append('Optional AI setup (weekly): ' + '; '.join(missing))

    import llm_provider_state
    if llm_provider_state.cloudflare_long_failure(db_path):
        lines.append('Cloudflare weekly check: AI rest lo undi; vaaraniki okkasari check chestundi.')

    # Weekly security watch - private report, one owner line only if issue found.
    try:
        import security_watch
        sw = security_watch.maybe_run_weekly(db_path=db_path, now=now)
        line = (sw or {}).get("line") or ""
        if line:
            lines.append(line)
    except Exception:
        pass
    try:
        import backup_restore_check
        br = backup_restore_check.maybe_run_weekly(db_path=db_path, now=now)
        line = (br or {}).get("line") or ""
        if line:
            lines.append(line)
    except Exception:
        pass

    # Guarded weekly routine run (BINNY-V5B) — never delays or breaks daily report; skipped when CHILLI_TEST=1
    if os.environ.get("CHILLI_TEST") != "1":
        try:
            import weekly_routine
            summary = weekly_routine.run(now=now, db_path=db_path)
            if summary:
                lines.append(summary)
        except Exception:
            pass

    from owner_private import OwnerPrivateText
    return OwnerPrivateText("\n".join(lines))


def detailed_report_text(db_path=None, now=None, status_fn=None, products_dir=None):
    now = now or _now()
    text = daily_text(db_path, now, status_fn, products_dir=products_dir)
    local_now=(now.replace(tzinfo=datetime.timezone.utc) if now.tzinfo is None else now).astimezone(IST)
    if local_now.weekday() == 6:
        head, marker, health = text.partition("\nAI:")
        daily_lines=head.splitlines()
        if len(daily_lines)>1:daily_lines[:2]=['; '.join(daily_lines[:2])]
        weekly=weekly_text(db_path,now).splitlines()
        # Keep the private payout on its own identifiable line. The weekly
        # health details fit four readable lines within the existing card cap.
        payout=[line for line in weekly if line.startswith('Real money:')]
        summary='; '.join(line for line in weekly if not line.startswith('Real money:'))
        text='\n'.join(daily_lines+[summary]+payout+[__import__('robot_health').card(db_path,now,compact=True)])+marker+health
    from owner_private import OwnerPrivateText
    return OwnerPrivateText(text)


def report_text(db_path=None, now=None, status_fn=None, products_dir=None):
    import message_diet
    local=message_diet.notification_hours.local_now(now)
    return message_diet.card('morning' if local.hour*60+local.minute<1170 else 'evening',db_path,now)


def run_weekly_improver(send, get_state, set_state, db_path=None, now=None):
    """Run improver_loop weekly proposals on Sunday flow."""
    import improver_loop
    return improver_loop.maybe_run_weekly(send, get_state, set_state, db_path=db_path, now=now)


def due(last_sent_day, now=None):
    now = now or _now()
    utc = now.replace(tzinfo=datetime.timezone.utc) if now.tzinfo is None else now.astimezone(datetime.timezone.utc)
    local = utc.astimezone(IST)
    # Keep the 09:00 IST schedule when the IST date changes before UTC midnight.
    scheduled = datetime.datetime.combine(local.date(), SEND_AFTER, datetime.timezone.utc).astimezone(IST)
    return local.time() >= scheduled.time() and last_sent_day != local.date().isoformat()


def delivery_day(now=None):
    """One date key for the database and independent receipt, always an IST day."""
    now = now or _now()
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    return now.astimezone(IST).date().isoformat()


def maybe_send(send, get_state, set_state, db_path=None, now=None, status_fn=None, claim=None):
    """Use the common 08:30/19:30 IST budget for every scheduled report."""
    import message_diet
    return message_diet.scheduled(send,db_path,now)
