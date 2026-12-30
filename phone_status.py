"""Phone, status: the texts of /status and /pipeline.
Cut out of telegram_inbox.py (Y3-L-11); nothing here talks to Telegram."""
import datetime
from zoneinfo import ZoneInfo

import guardrails
from phone_base import owner_card


def pipeline_text(db_path=None):
    """Format today's daily pipeline plan vs done per stage, backlog, and stuck items."""
    import workforce
    import doctor
    import product_builder

    # Run doctor check to detect and hand off any stuck items
    try:
        doctor_res = doctor.run_doctor_checks(db_path=db_path)
    except Exception:
        doctor_res = {"stuck_found": 0, "handled": 0}

    stuck_items = doctor.detect_stuck_tasks(db_path=db_path)

    plan_info = workforce.get_daily_pipeline_plan(db_path=db_path)
    total_quotas = plan_info["total_quotas"]

    # Calculate done today per stage
    today_str = guardrails.today()
    conn = workforce.connect(db_path)
    done_rows = conn.execute(
        "SELECT kind, COUNT(*) FROM tasks WHERE status = 'done' AND finished_ts LIKE ? GROUP BY kind",
        (today_str + "%",)
    ).fetchall()
    done_by_kind = dict(done_rows)

    # Queue backlog counts
    queued_rows = conn.execute(
        "SELECT kind, COUNT(*) FROM tasks WHERE status = 'queued' GROUP BY kind"
    ).fetchall()
    queued_by_kind = dict(queued_rows)
    conn.close()

    pending_approvals = len(guardrails.pending(db_path))
    built_products = len([b for b in product_builder.builds(db_path) if b["status"] == "built"])

    lines = [f"📊 *Product Pipeline Status* ({today_str})\n"]
    lines.append(f"AI Calls Today: {plan_info['calls_today']} / {plan_info['cap']}")
    lines.append(f"Health Scaling: {int(plan_info['health_mult'] * 100)}%\n")

    lines.append("*Today's Plan vs Done:*")
    lines.append(f"• Research: {done_by_kind.get('research', 0)} / {total_quotas.get('research', 0)} planned")
    lines.append(f"• Drafts: {done_by_kind.get('draft', 0)} / {total_quotas.get('drafts', 0)} planned")
    lines.append(f"• Reviews: {done_by_kind.get('review', 0)} / {total_quotas.get('review', 0)} planned")
    lines.append(f"• Builds: {built_products} / {total_quotas.get('product_builds', 0)} planned\n")

    lines.append("*Current Backlog:*")
    lines.append(f"• Queued Tasks: {sum(queued_by_kind.values())} (Research {queued_by_kind.get('research', 0)}, Drafts {queued_by_kind.get('draft', 0)})")
    lines.append(f"• Pending Approvals: {pending_approvals}")
    lines.append(f"• Built Products: {built_products}\n")

    if stuck_items:
        lines.append(f"⚠️ *Stuck Items:* {len(stuck_items)} (handed to Doctor)")
        for s in stuck_items[:3]:
            lines.append(f"  - Task #{s['task_id']} ({s['agent']}, {s['step']})")
    else:
        lines.append("✅ *Stuck Items:* 0")

    return "\n".join(lines)


def _format_ist_time(ts_str):
    """Convert ISO timestamp to IST string or return 'unknown'."""
    if not ts_str:
        return "unknown"
    try:
        ist_zone = ZoneInfo("Asia/Kolkata")
        clean = ts_str.replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        ist_dt = dt.astimezone(ist_zone)
        return ist_dt.strftime("%Y-%m-%d %H:%M:%S IST")
    except Exception:
        return "unknown"


@owner_card("/today pampandi; ee roju pani chudandi.")
def status_text(db_path=None):
    """Compact status: AI providers, GitHub minutes, drafts, products, pipeline, last run IST."""
    import telegram_inbox   # late: tests and the guard may put another one in its place
    import public_export

    # 1. AI providers ok/failing (names only)
    ok_providers = []
    fail_providers = []
    try:
        ai_health = public_export.get_public_ai_health(db_path)
        for item in ai_health:
            p_name = item.get("provider")
            state = item.get("state")
            if state == "up":
                ok_providers.append(p_name)
            elif state == "down":
                fail_providers.append(p_name)
    except Exception:
        pass

    ai_parts = []
    if ok_providers:
        ai_parts.append(f"ok: {', '.join(ok_providers)}")
    if fail_providers:
        ai_parts.append(f"failing: {', '.join(fail_providers)}")
    ai_line = f"AI providers: {'; '.join(ai_parts)}" if ai_parts else "AI providers: unknown"

    # 2. GitHub minutes used/limit or "unknown"
    try:
        minutes_info = public_export.get_public_minutes(db_path)
        used = minutes_info.get("used_this_month")
        limit = minutes_info.get("limit")
        if used is not None and limit is not None:
            min_str = f"{used}/{limit}"
        elif used is not None:
            min_str = str(used)
        else:
            min_str = "unknown"
    except Exception:
        min_str = "unknown"
    gh_line = f"GitHub minutes: {min_str}"

    # 3. Today's drafts made/waiting/approved & products built today
    try:
        rep = public_export.get_public_report(db_path)
        d_made = rep.get("drafts_made", 0)
        d_waiting = len(__import__("auto_approve").split_waiting(db_path)[0])      # the same Drafts as in /list
        d_approved = rep.get("drafts_approved", 0)
        built_today = rep.get("products_built", 0)
    except Exception:
        d_made, d_waiting, d_approved, built_today = 0, 0, 0, 0
    drafts_line = f"Drafts today: {d_made} made, {d_waiting} waiting, {d_approved} approved"
    built_line = f"Products built today: {built_today}"

    # 4. Products READY / NEEDS FIX counts
    try:
        products = public_export.get_public_products(db_path)
        ready_cnt = sum(1 for p in products if (p.get("truth_check") or {}).get("verdict") == "READY")
        needs_fix_cnt = sum(1 for p in products if (p.get("truth_check") or {}).get("verdict") == "NEEDS FIX")
    except Exception:
        ready_cnt, needs_fix_cnt = 0, 0
    prod_check_line = f"Product quality: {ready_cnt} READY, {needs_fix_cnt} NEEDS FIX"

    # 5. Pipeline plan vs done
    try:
        pipeline = public_export.get_public_pipeline(db_path)
        pipe_items = []
        for stage, data in pipeline.items():
            pipe_items.append(f"{stage} {data.get('done', 0)}/{data.get('plan', 0)}")
        pipe_line = f"Pipeline: {', '.join(pipe_items)}" if pipe_items else "Pipeline: unknown"
    except Exception:
        pipe_line = "Pipeline: unknown"

    # 6. Last run time IST
    last_run_ist = "record ledu (saved run timestamp ledu)"
    try:
        hb = public_export.get_public_cloud_heartbeat()
        end_ts = hb.get("last_run_end") or hb.get("last_run_start")
        if end_ts:
            last_run_ist = _format_ist_time(end_ts)
        else:
            state_ts = telegram_inbox.get_state("last_cloud_run_ts", None, db_path)
            if state_ts:
                last_run_ist = _format_ist_time(state_ts)
            else:
                import workforce
                conn = workforce.connect(db_path)
                row = conn.execute("SELECT ts FROM heartbeat WHERE name = 'worker'").fetchone()
                if not row:
                    row = conn.execute("SELECT MAX(finished_ts) FROM tasks WHERE status = 'done'").fetchone()
                conn.close()
                if row and row[0]:
                    last_run_ist = _format_ist_time(row[0])
    except Exception:
        pass
    import run_facts
    measured=run_facts.latest(db_path)
    if measured:
        last_run_ist=_format_ist_time(measured[0].isoformat())
    last_run_line = f"Last run: {last_run_ist}"
    try:   # B12-D: when the last morning / evening card reached the owner
        import message_diet
        last = message_diet.last_card(db_path)
        last_card_line = f"Last card: {last[0]}, {_format_ist_time(last[1])}" if last else "Last card: inka ledu"
    except Exception:
        last_card_line = ""

    # 7. Packs the owner already listed on Gumroad (/listed N <link>); no line when there are none
    listed_line = ""
    try:
        import tg_listed
        listed_line = tg_listed.status_line(db_path)
    except Exception:
        listed_line = ""

    return "\n".join([line for line in [
        "🤖 Chilli Gavva Status",
        listed_line,           # what he asks for comes first: shop, Drafts, is the robot working
        drafts_line,
        last_run_line,
        built_line,
        prod_check_line,
        pipe_line,
        last_card_line,
        ai_line,
        gh_line,
    ] if line])
