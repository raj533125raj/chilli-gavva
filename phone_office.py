"""Phone, wishes: which spoken wishes are safe, which need a yes first, and the queue of requests for the office.
Cut out of telegram_inbox.py (Y3-L-11); nothing here talks to Telegram."""
import datetime
import json
import time

import guardrails

OFFICE_INTENTS = {
    "rename_agent",
    "rename_room",
    "move_room",
    "resize_room",
    "theme",
    "language",
    "focus_room",
    "mute",
    "unmute",
    "undo_last_ui_change",
}

SAFE_OWNER_INTENTS = {
    "list_drafts",
    "show_status",
    "daily_report",
    "list_packs",
    "show_pack",
    "help",
    "what_happened_today",
    "post_today",
    "post_done",
}

RISKY_OWNER_INTENTS = {
    "approve_draft",
    "reject_draft",
    "pause_all",
    "resume_all",
    "run_now",
}

CONFIRM_EXPIRY_SECONDS = 10 * 60  # 10 minutes


def _ensure_office_requests_table(conn):
    cur = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='office_requests'").fetchone()
    if not cur:
        conn.execute("""CREATE TABLE IF NOT EXISTS office_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intent TEXT,
            args TEXT,
            ts TEXT
        )""")
    else:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(office_requests)").fetchall()}
        for col in ("intent", "args", "ts"):
            if col not in cols:
                conn.execute(f"ALTER TABLE office_requests ADD COLUMN {col} TEXT")


def store_office_request(intent, args, db_path=None):
    """Store an office UI request in the office_requests queue table.

    Three modules create this table with different columns (this file, office_requests.py and
    control_inbox.py). The row is therefore built from the columns that really exist, every
    NOT NULL column gets a value, and the connection is always closed (a failed insert used to
    crash the whole inbox and leave the database locked).
    """
    import uuid
    conn = guardrails.connect(db_path)
    try:
        _ensure_office_requests_table(conn)
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        args_json = json.dumps(args or {})
        columns = {row[1]: row for row in conn.execute("PRAGMA table_info(office_requests)").fetchall()}
        values = {"intent": intent, "args": args_json, "ts": ts}
        known = {
            "nonce": uuid.uuid4().hex,
            "digest": "local_office_ui",
            "receipt": json.dumps({"at": ts, "state": "held", "type": intent, "reason": "Office UI request queued"}),
            "kind": "undo" if intent == "undo_last_ui_change" else str(intent),
            "status": "queued",
            "target": str((args or {}).get("room") or (args or {}).get("agent") or (args or {}).get("target") or ""),
            "value": args_json,
            "label_te": _format_office_action_desc(intent, args or {}),
        }
        for name, row in columns.items():
            column_type, not_null, default, is_key = str(row[2] or "").upper(), row[3], row[4], row[5]
            if name in values:
                continue
            if name == "id":
                if "INT" not in column_type:          # text ids need a value; integer ids count by themselves
                    values["id"] = f"req_{uuid.uuid4().hex[:12]}"
            elif name in known:
                values[name] = known[name]
            elif not_null and default is None and not is_key:
                values[name] = ""
        names = list(values)
        conn.execute(f"INSERT INTO office_requests ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})",
                     [values[name] for name in names])
        conn.commit()
    finally:
        conn.close()


def _format_office_action_desc(intent, args):
    args = args or {}
    if intent == "rename_agent":
        return f"rename agent {args.get('old', '')} to {args.get('new', '')}".strip()
    if intent == "rename_room":
        return f"rename room {args.get('old', '')} to {args.get('new', '')}".strip()
    if intent == "move_room":
        return f"move room {args.get('name', '')} near {args.get('near', '')}".strip()
    if intent == "resize_room":
        return f"{args.get('name', '')} room {args.get('size', '')}".strip()
    if intent == "theme":
        return f"theme {args.get('theme', '')}".strip()
    if intent == "language":
        return f"language {args.get('language', '')}".strip()
    if intent == "focus_room":
        return f"focus room {args.get('name', '')}".strip()
    if intent == "mute":
        return "mute"
    if intent == "unmute":
        return "unmute"
    if intent == "undo_last_ui_change":
        return "undo last UI change"
    return intent


def _format_risky_action_desc(intent, args):
    args = args or {}
    if intent == "approve_draft":
        n = args.get("n")
        return f"approve draft #{n}" if n is not None else "approve draft"
    if intent == "reject_draft":
        n = args.get("n")
        reason = args.get("reason")
        base = f"reject draft #{n}" if n is not None else "reject draft"
        return f"{base} ({reason})" if reason else base
    if intent == "pause_all":
        return "pause all"
    if intent == "resume_all":
        return "resume all"
    if intent == "run_now":
        return "run now"
    return intent


def create_confirmation_prompt(intent, args, db_path=None):
    """Create confirmation message and inline Yes/No buttons for a risky intent."""
    import telegram_inbox   # late: tests and the guard may put another one in its place
    import uuid
    token = uuid.uuid4().hex[:12]
    now = time.time()
    record = {"intent": intent, "args": args, "ts": now}
    telegram_inbox.set_state(f"kd_confirm:{token}", json.dumps(record), db_path=db_path)
    action_desc = _format_risky_action_desc(intent, args)
    prompt_text = f"Confirm: {action_desc}? Yes/No"
    buttons = [[("Yes", f"kd:y:{token}"), ("No", f"kd:n:{token}")]]
    return prompt_text, buttons


def execute_confirmed_risky_action(intent, args, db_path=None):
    """Execute confirmed risky intent using the same code paths existing commands/buttons use."""
    import telegram_inbox   # late: tests and the guard may put another one in its place
    args = args or {}
    if intent == "approve_draft":
        n = args.get("n")
        if n is None:
            return telegram_inbox.missing_number_text("approve", db_path)
        appr = guardrails.get_approval(n, db_path)
        if appr and appr.get("status") == "approved":
            return f"Approved ✓ #{n}"
        changed = guardrails.decide(n, True, db_path)
        if changed:
            return f"Approved ✓ #{n}"
        return f"Not changed (not found or already decided): #{n}"

    if intent == "reject_draft":
        n = args.get("n")
        if n is None:
            return telegram_inbox.missing_number_text("reject", db_path)
        reason = args.get("reason", "")
        reason_label = telegram_inbox.REASON_LABELS.get(reason.lower(), reason) if reason else ""
        appr = guardrails.get_approval(n, db_path)
        if appr and appr.get("status") == "rejected":
            r_exist = appr.get("reason")
            return f"Rejected: {r_exist}" if r_exist else f"Rejected: #{n}"
        changed = guardrails.decide(n, False, db_path)
        if changed:
            if reason_label:
                guardrails.set_reason(n, reason_label, db_path)
                return f"Rejected: {reason_label}"
            return f"Rejected: #{n}"
        return f"Not changed (not found or already decided): #{n}"

    if intent == "pause_all":
        guardrails.set_paused(True, db_path)
        import publisher
        publisher.set_global_stop(True, db_path)
        return ("⏸ Paused. From the next run, no AI work and no new drafts. "
                "I will still answer here. Send /resume to start again.")

    if intent == "resume_all":
        guardrails.set_paused(False, db_path)
        import publisher
        publisher.set_global_stop(False, db_path)
        return "▶️ Resumed. Work starts again on the next run."

    if intent == "run_now":
        try:
            import workforce
            res = workforce.run_once(max_tasks=3, db_path=db_path)
            return f"🚀 Engine run triggered!\nResult: {res['status']}, ran {res.get('ran', 0)} task(s)."
        except Exception as exc:
            return f"🚀 Engine run failed: {type(exc).__name__}"

    return "Unknown action."
