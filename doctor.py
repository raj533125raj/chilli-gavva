"""doctor.py — DOCTOR agent for automated failure diagnosis, safe remedies, and auto-fix.

When any robot agent hits an error, a repeat loop (3+ times), or a stuck task (2 cycles),
doctor.py:
1. Collects safe facts (agent, step, scrubbed error class & message, last 5 actions).
2. Matches against a playbook of known problems:
   - Rate limits / 429
   - Quota exceeded
   - Timeouts
   - Empty AI answer
   - JSON parse errors
   - DB locked
   - Missing file
   - Telegram API errors
   - GitHub API errors
   - Code-related errors
3. Applies ONLY safe automatic remedies for non-code issues:
   - Backoff and retry later
   - Switch to next AI provider via llm_router
   - Skip item for 24h
   - Mark task 'needs owner'
4. For code-related issues:
   - Does NOT change code directly.
   - Writes short diagnosis and triggers existing auto-fix flow (run_failure/autofix)
     and/or sends a Telegram card with buttons 'Retry now' / 'Skip' / 'Send to auto-fix'.
5. Keeps a doctor log in the database (doctor_cases table); /doctor shows last 10 cases.
6. Prevents self-loops: max 3 actions per case per day.
"""
from __future__ import annotations

import datetime
import json
import os
import pathlib
import re
import sqlite3
import sys
import time

import autofix
import cubes
import guardrails
import llm_router
import notify
import rest_window
import secret_guard

MAX_DOCTOR_ACTIONS_PER_DAY = 3

try:
    import zoneinfo
    IST = zoneinfo.ZoneInfo("Asia/Kolkata")
except Exception:
    IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

PLAYBOOK = {
    "rate_limit": "Rate limit (429)",
    "quota": "Quota exceeded",
    "timeout": "Timeout",
    "empty_ai": "Empty AI answer",
    "json_parse": "JSON parse error",
    "db_locked": "Database locked",
    "missing_file": "Missing file",
        "telegram_api": "Telegram API error",
        "github_api": "GitHub API error",
        "code_error": "Code-related error",
    "unknown": "New kind of problem",
        "doctor_heal": "Doctor Heal Stuck Work",
        "weekly_summary": "Weekly Doctor Summary",
        "selltest_missing": "Selltest missing link/data",
        "listing_blocked": "Listing blocked",
        "backup_stale": "Backup stale",
        "hook_low_ctr": "Hook low CTR",
        "price_anomaly": "Price anomaly",
        "channel_dead": "Channel dead"
}


def is_paused(db_path=None):
    if guardrails.is_killed() or rest_window.in_rest_window():
        return True
    return not cubes.is_kind_enabled("code_proposal", db_path=db_path)


def connect(db_path=None):
    import workforce
    workforce.connect(db_path)
    conn = guardrails.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctor_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            agent TEXT NOT NULL,
            step TEXT NOT NULL,
            error_class TEXT NOT NULL,
            error_message TEXT NOT NULL,
            last_5_actions TEXT NOT NULL,
            category TEXT NOT NULL,
            diagnosis TEXT NOT NULL,
            remedy TEXT NOT NULL,
            status TEXT NOT NULL,
            actions_count INTEGER DEFAULT 1,
            task_id INTEGER
        )
    """)
    conn.commit()
    return conn


def scrub_text(text: str) -> str:
    """Use the shared storage/diagnostic scrubber."""
    return secret_guard.scrub_text(text, replacement="[REDACTED]")


def get_last_5_actions(agent: str, task_id: int = None, db_path=None) -> list[str]:
    """Retrieve last 5 task action descriptions for an agent or task from DB."""
    try:
        conn = connect(db_path)
        if task_id:
            rows = conn.execute(
                "SELECT id, kind, status, error FROM tasks WHERE id <= ? ORDER BY id DESC LIMIT 5",
                (task_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, kind, status, error FROM tasks WHERE agent = ? ORDER BY id DESC LIMIT 5",
                (agent,)
            ).fetchall()
        conn.close()
        return [f"task#{r['id']} ({r['kind']}, status={r['status']})" for r in rows]
    except Exception:
        return []


def collect_facts(agent: str, step: str, error: Exception | str, last_5_actions: list = None,
                  task_id: int = None, db_path=None) -> dict:
    """Collect safe facts with all secrets scrubbed."""
    if isinstance(error, Exception):
        err_cls = type(error).__name__
        err_msg = str(error)
    else:
        err_msg = str(error or "Unknown error")
        if ":" in err_msg:
            parts = err_msg.split(":", 1)
            cls_candidate = parts[0].strip()
            if cls_candidate.endswith("Error") or cls_candidate in ("Exception", "ApiError", "AIUnavailable"):
                err_cls = cls_candidate
                err_msg = parts[1].strip()
            else:
                err_cls = "AgentExecutionError"
        else:
            err_cls = "AgentExecutionError"

    scrubbed_msg = scrub_text(err_msg)
    scrubbed_agent = scrub_text(agent or "Unknown Agent")
    scrubbed_step = scrub_text(step or "unknown_step")

    actions = last_5_actions
    if not actions:
        actions = get_last_5_actions(scrubbed_agent, task_id=task_id, db_path=db_path)

    scrubbed_actions = [scrub_text(str(a)) for a in actions[:5]]

    return {
        "agent": scrubbed_agent,
        "step": scrubbed_step,
        "error_class": err_cls,
        "error_message": scrubbed_msg,
        "last_5_actions": scrubbed_actions,
        "task_id": task_id
    }


def match_playbook(facts: dict) -> tuple[str, str]:
    """Match facts against playbook. Returns (category_key, diagnosis)."""
    err_cls = facts.get("error_class", "")
    err_msg = facts.get("error_message", "").lower()
    step = facts.get("step", "").lower()

    # 1. Quota
    if "quota" in err_msg or "daily limit" in err_msg or "429 daily" in err_msg or "rpd" in err_msg or "tpd" in err_msg:
        return "quota", "LLM provider daily quota or call cap reached."

    # 2. Rate limits / 429
    if "429" in err_msg or "rate limit" in err_msg or "too many requests" in err_msg or "rpm" in err_msg or "tpm" in err_msg:
        return "rate_limit", "LLM/API rate limit (429 per minute) exceeded."

    # 3. Timeouts
    if err_cls in ("TimeoutError", "socket.timeout") or any(t in err_msg for t in ("timeout", "timed out", "504", "gateway timeout", "read timeout", "connect timeout")):
        return "timeout", "Network or service request timed out."

    # 4. Empty AI answer
    if "empty answer" in err_msg or "ai response was empty" in err_msg or "no answer from any ai" in err_msg or "aiunavailable" in err_msg:
        return "empty_ai", "AI provider returned an empty answer."

    # 5. JSON parse errors
    if err_cls in ("JSONDecodeError", "ValueError") and "json" in err_msg or ("json" in err_msg and ("parse" in err_msg or "decode" in err_msg or "expecting value" in err_msg)):
        return "json_parse", "JSON response could not be parsed."

    # 6. DB locked
    if "database is locked" in err_msg or "db locked" in err_msg or (err_cls == "OperationalError" and "locked" in err_msg):
        return "db_locked", "SQLite database file is locked by another write."

    # 7. Missing file
    if err_cls in ("FileNotFoundError", "ModuleNotFoundError") or "no such file or directory" in err_msg or "missing file" in err_msg:
        return "missing_file", "Required system file or module missing."

    # 8. Telegram API errors
    if "telegram" in err_msg or "bot token" in err_msg or "getupdates" in err_msg or "sendmessage" in err_msg or "409 (another program" in err_msg:
        return "telegram_api", "Telegram API communication or token error."

    # 9. GitHub API errors
    if err_cls == "ApiError" or "github" in err_msg or "autofix" in err_msg or "workflow dispatch" in err_msg:
        return "github_api", "GitHub API or workflow dispatch failed."

    # 10. A service that does not answer is no mistake in the code (URLError and ConnectionError are OSErrors)
    if err_cls in ("URLError", "ConnectionError", "ConnectionResetError", "ConnectionRefusedError", "ConnectionAbortedError", "RemoteDisconnected", "SSLError") \
            or any(t in err_msg for t in ("connection reset", "connection refused", "name resolution", "network is unreachable", "no route to host", "bad gateway", "service unavailable")):
        return "timeout", "A service on the internet did not answer."

    # 11. Code errors
    code_err_classes = ("SyntaxError", "NameError", "AttributeError", "TypeError", "IndexError", "KeyError",
                        "AssertionError", "ImportError", "UnboundLocalError", "IndentationError")
    if err_cls in code_err_classes or "code_proposal" in step or "traceback" in err_msg or "exception" in err_msg:
        return "code_error", f"Code error detected ({err_cls})."

    # 12. Any other error class of Python (RuntimeError, OSError ...). Until Y5 this line gave one word instead of
    # a pair, so the Doctor itself crashed on them.
    return ("code_error" if err_cls.endswith("Error") else "unknown"), f"Error: {err_cls}"


def get_actions_today(agent: str, step: str, db_path=None) -> int:
    """Return count of doctor actions taken today for given agent and step/case."""
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    conn = connect(db_path)
    row = conn.execute(
        "SELECT COUNT(*) FROM doctor_cases WHERE agent = ? AND step = ? AND ts LIKE ?",
        (agent, step, f"{today}%")
    ).fetchone()
    conn.close()
    return row[0] if row else 0


def detect_repeat_loop(agent: str, step: str, error_msg: str = "", db_path=None) -> bool:
    """True if same agent and step hit failures 3+ times."""
    try:
        conn = connect(db_path)
        rows = conn.execute(
            "SELECT status, attempts, error FROM tasks WHERE agent = ? AND kind = ? ORDER BY id DESC LIMIT 3",
            (agent, step)
        ).fetchall()
        conn.close()
        if len(rows) >= 3 and all(r["status"] == "failed" or r["attempts"] >= 3 for r in rows):
            return True
        if len(rows) >= 1 and rows[0]["attempts"] >= 3:
            return True
        return False
    except Exception:
        return False


# A task that failed a moment ago and is back in the queue waits for its next try; it is not stuck. Healing it set its tries
# to 0, so a hopeless task could go round for days (lead 30 Dec: hidden before, because the Doctor stopped at the first error).
WAITS_ITS_TURN = " AND NOT (status = 'queued' AND finished_ts IS NOT NULL AND julianday(finished_ts) > julianday(?))"


def _three_hours_ago():
    """Python's clock, not the database's own: every other time in the tasks table is written with it."""
    return ((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3)).isoformat(),)


def detect_stuck_tasks(db_path=None) -> list[dict]:
    """Return tasks that have made no progress for 2+ cycles (attempts >= 2 and running/queued)."""
    stuck = []
    try:
        conn = connect(db_path)
        rows = conn.execute(
            "SELECT id, agent, kind, attempts, status, ts, started_ts FROM tasks "
            "WHERE status IN ('running', 'queued') AND attempts >= 2" + WAITS_ITS_TURN, _three_hours_ago()
        ).fetchall()
        conn.close()
        for r in rows:
            stuck.append({
                "task_id": r["id"],
                "agent": r["agent"] or "Unknown Agent",
                "step": r["kind"],
                "attempts": r["attempts"],
                "status": r["status"]
            })
    except Exception:
        pass
    return stuck


# What the owner reads. PLAYBOOK stays the name inside the robot.
PLAIN = {
    "rate_limit": "AI konchem sepu aagamani cheppindi", "quota": "AI free limit ee roju aipoyindi", "timeout": "internet service answer ivvaledu",
    "empty_ai": "AI khaali answer ichindi", "json_parse": "AI answer sariga ledu", "db_locked": "database busy ga undi", "missing_file": "oka file dorakaledu",
    "telegram_api": "Telegram answer sariga raaledu", "github_api": "GitHub answer sariga raaledu", "code_error": "code lo tappu undi",
    "unknown": "kotha rakam problem", "doctor_heal": "aagina pani ni malli modalu pettanu", "weekly_summary": "vaaram lekka",
    "selltest_missing": "sell test ki link ledu", "listing_blocked": "listing aagindi", "backup_stale": "backup paathadi",
    "hook_low_ctr": "post ni takkuva mandi nokkaru", "price_anomaly": "price vinthaga undi", "channel_dead": "channel lo posts levu"}
DONE = {"resolved": "robot sari chesindi", "needs_owner": "robot okkate sari cheyaledu", "skipped": "repu malli chestanu", "skipped_24h": "repu malli chestanu",
        "retry_requested": "malli chestunnanu", "autofix_dispatched": "robot code sari chestondi"}


def doctor_buttons(case_id: int):
    """Inline buttons for Doctor Telegram card."""
    return [
        [("🔄 Malli cheyyi", f"doc:retry:{case_id}"),
         ("⏭ Repu cheyyi", f"doc:skip:{case_id}"),
         ("🛠 Code sari cheyyi", f"doc:autofix:{case_id}")]
    ]


def send_doctor_card(case_id: int, facts: dict, category: str, diagnosis: str, db_path=None):
    """Send Doctor Telegram card with diagnosis and action buttons."""
    msg = (f"🩺 Doctor: {facts['agent']} pani aagindi ({facts['step']}).\n"
           f"Enduku: {PLAIN.get(category, PLAIN['unknown'])}.\n"
           f"Migatha panulu nadustunnayi.\n"
           f"Next: kinda oka button nokkandi; teliyakapothe 🔄")
    configured, token, chat_id = notify._telegram_configured()
    if configured:
        import message_diet
        import telegram_inbox
        # CNE-1: Doctor cards went straight to Telegram, outside the 6-a-day message budget. A code error that
        # triggered an auto-fix is urgent (with its buttons, max 4 urgent/day); other cases wait for the card.
        message_diet.dispatch(msg, lambda text: telegram_inbox.send_text(token, chat_id, text, doctor_buttons(case_id)),
                              db_path, kind='urgent' if category == 'code_error' else None)


def apply_remedy(category: str, facts: dict, db_path=None) -> tuple[str, str]:
    """Apply safe automatic remedy. Returns (remedy_name, status)."""
    task_id = facts.get("task_id")

    if category == "rate_limit":
        # Cool down current provider in llm_router and backoff task
        llm_router.set_cooldown("Groq", minutes=30, db_path=db_path)
        llm_router.set_cooldown("Gemini", minutes=15, db_path=db_path)
        if task_id:
            _backoff_task(task_id, db_path=db_path)
        return "Switched AI provider via llm_router & backed off retry", "resolved"

    if category == "quota":
        # Switch provider and defer item
        llm_router.set_cooldown("Groq", minutes=120, db_path=db_path)
        if task_id:
            _defer_task_24h(task_id, db_path=db_path)
        return "Switched provider & skipped item for 24h", "skipped"

    if category in ("timeout", "db_locked", "empty_ai"):
        # Backoff and retry later
        if task_id:
            _backoff_task(task_id, db_path=db_path)
        return "Backoff and retry scheduled", "resolved"

    if category in ("missing_file", "telegram_api", "github_api"):
        # Mark task needs owner or backoff
        if task_id:
            _mark_needs_owner(task_id, db_path=db_path)
        return "Marked task 'needs owner'", "needs_owner"

    if category == "json_parse":
        if task_id:
            _backoff_task(task_id, db_path=db_path)
        return "Backoff and retry task", "resolved"

    # Default / code_error. While tries are left the task keeps them (workforce.MAX_ATTEMPTS): one unlucky error must not
    # park an idea for ever (lead 30 Dec: since the Doctor also reads RuntimeError it gave every task up at the first one).
    if task_id and not _tries_left(task_id, db_path):
        _mark_needs_owner(task_id, db_path=db_path)
    return "Marked task 'needs owner'", "needs_owner"


def _tries_left(task_id, db_path=None):
    conn = connect(db_path)
    try:
        row = conn.execute("SELECT status FROM tasks WHERE id = ?", (task_id,)).fetchone()
    except Exception:
        row = None
    finally:
        conn.close()
    return bool(row and row[0] in ("queued", "failed"))


def _backoff_task(task_id: int, db_path=None):
    try:
        import workforce
        conn = connect(db_path)
        row = conn.execute("SELECT attempts FROM tasks WHERE id = ?", (task_id,)).fetchone()
        attempts = row[0] if row else 0
        if attempts < workforce.MAX_ATTEMPTS:
            conn.execute("UPDATE tasks SET status = 'queued', error = 'Doctor: backoff retry' WHERE id = ?", (task_id,))
            conn.commit()
        conn.close()
    except Exception as exc:
        print(f"Doctor: task {task_id} not back to the queue ({type(exc).__name__})")


def _defer_task_24h(task_id: int, db_path=None):
    try:
        conn = connect(db_path)
        conn.execute("UPDATE tasks SET status = 'deferred', error = 'Doctor: deferred 24h', finished_ts = ? WHERE id = ?",
                     (datetime.datetime.now(datetime.timezone.utc).isoformat(), task_id))
        conn.commit()
        conn.close()
    except Exception as exc:
        print(f"Doctor: task {task_id} not deferred ({type(exc).__name__})")


def wake_deferred(db_path=None, now_dt=None, most: int = 5) -> int:
    """Y5: "24 hours later" never came: nothing looked at waiting tasks again. Now they go back into the queue."""
    now_dt = now_dt or datetime.datetime.now(datetime.timezone.utc)
    day, old = ((now_dt - datetime.timedelta(days=days)).isoformat() for days in (1, 14))
    conn = connect(db_path)
    try:
        return conn.execute(
            "UPDATE tasks SET status = 'queued', attempts = 0, error = 'Doctor: 24h later' WHERE id IN (SELECT id FROM tasks WHERE status = 'deferred' "
            "AND kind != 'plan' AND ts > ? AND COALESCE(finished_ts, started_ts, ts) <= ? ORDER BY id LIMIT ?)", (old, day, most)).rowcount
    except sqlite3.Error:
        return 0
    finally:
        conn.commit()
        conn.close()


def _mark_needs_owner(task_id: int, db_path=None):
    try:
        conn = connect(db_path)
        conn.execute("UPDATE tasks SET status = 'needs_owner', error = 'Doctor: marked needs owner' WHERE id = ?", (task_id,))
        conn.commit()
        conn.close()
    except Exception as exc:
        print(f"Doctor: task {task_id} not marked for the owner ({type(exc).__name__})")


def diagnose_and_remedy(agent: str, step: str, error: Exception | str,
                         last_5_actions: list = None, task_id: int = None,
                         db_path=None) -> dict:
    """Main entrypoint: collects facts, matches playbook, checks limits, applies remedies."""
    if is_paused(db_path):
        return {"case_id": None, "category": "paused", "status": "skipped",
                "diagnosis": "Doctor paused", "remedy": "Skipped due to kill switch, rest window, or cube off"}
    facts = collect_facts(agent, step, error, last_5_actions=last_5_actions, task_id=task_id, db_path=db_path)
    try:
        # W6-J: the same failure twice within 24h -> one /todo proposal with fix notes; never applies anything.
        import doctor_proposals
        doctor_proposals.note_failure(facts, db_path)
    except Exception:
        pass

    # Check loop limit for Doctor itself (max 3 actions per case per day)
    actions_today = get_actions_today(facts["agent"], facts["step"], db_path=db_path)
    if actions_today >= MAX_DOCTOR_ACTIONS_PER_DAY:
        case_id = record_case(facts, "loop_limit", "Doctor loop prevention (max 3 actions/day reached)",
                              "Doctor limit reached; task set to needs_owner", "needs_owner",
                              actions_count=actions_today + 1, db_path=db_path)
        if task_id and not _tries_left(task_id, db_path):
            _mark_needs_owner(task_id, db_path=db_path)
        return {"case_id": case_id, "category": "loop_limit", "status": "needs_owner",
                "diagnosis": "Doctor limit reached", "remedy": "Task marked needs owner"}

    category, diagnosis = match_playbook(facts)

    if category == "code_error":
        remedy_desc = "Triggered auto-fix & sent Telegram card"
        status = "autofix_triggered"
        case_id = record_case(facts, category, diagnosis, remedy_desc, status,
                              actions_count=actions_today + 1, db_path=db_path)

        # Write failure summary and trigger auto-fix flow
        summary = f"Step: {facts['step']}\nProblem: {facts['error_class']}: {facts['error_message']}"
        try:
            autofix.dispatch_fix(summary)
        except Exception:
            pass

        # Send Telegram card with action buttons
        send_doctor_card(case_id, facts, category, diagnosis, db_path=db_path)

        return {"case_id": case_id, "category": category, "diagnosis": diagnosis,
                "remedy": remedy_desc, "status": status}

    # Non-code errors: apply safe remedy
    remedy_desc, status = apply_remedy(category, facts, db_path=db_path)
    try:
        # CUJ-1: 1-2 recipes from doctor_recipes/ for this error class; only their safe automatic part runs.
        import doctor_recipes
        doctor_recipes.apply(dict(facts, task_handled=True), db_path)
    except Exception:
        pass
    case_id = record_case(facts, category, diagnosis, remedy_desc, status,
                          actions_count=actions_today + 1, db_path=db_path)

    # Send card if required
    send_doctor_card(case_id, facts, category, diagnosis, db_path=db_path)

    return {"case_id": case_id, "category": category, "diagnosis": diagnosis,
            "remedy": remedy_desc, "status": status}


def record_case(facts: dict, category: str, diagnosis: str, remedy: str, status: str,
                actions_count: int = 1, db_path=None, ts: str = None) -> int:
    """Store case in doctor_cases SQLite table."""
    facts = secret_guard.scrub_data(facts)
    category, diagnosis, remedy, status = (scrub_text(v) for v in (category, diagnosis, remedy, status))
    conn = connect(db_path)
    if not ts:
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    cur = conn.execute(
        """INSERT INTO doctor_cases
           (ts, agent, step, error_class, error_message, last_5_actions, category, diagnosis, remedy, status, actions_count, task_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (ts, facts["agent"], facts["step"], facts["error_class"], facts["error_message"],
         json.dumps(facts["last_5_actions"]), category, diagnosis, remedy, status, actions_count, facts.get("task_id"))
    )
    conn.commit()
    case_id = cur.lastrowid
    conn.close()
    return case_id


# The causes of safety_book.py in the owner's words. What is not here is told as a new kind of failure.
OWNER_CAUSES = {
    "key_missing": "database key ledu", "key_wrong": "database key tho open avvaledu", "save_guard": "save lo key laantidi kanipinchindi, save aapanu",
    "save_pack": "listing pani madhyalo aagindi, save aapanu", "save_moved": "rendu saves okesari vachayi", "save_push": "GitHub save teesukoledu",
    "save_backup": "kotha save check lo open avvaledu", "save_compare": "paatha, kotha save compare avvaledu", "pack_missing": "Pack files download avvaledu",
    "disk_full": "machine lo place aipoyindi", "test_limit": "kotha code tests time lo avvaledu", "test_red": "kotha code lo oka test fail ayyindi",
    "selfcheck": "oka command ki sariga answer raaledu", "telegram_other_reader": "vere program kuda ee bot ni chaduvutondi", "telegram_key": "Telegram bot key panicheyatledu",
    "telegram_down": "Telegram answer ivvaledu", "module_missing": "kotha code lo oka bhagam ledu", "file_missing": "oka file dorakaledu", "machine_setup": "GitHub machine ready avvaledu",
    "db_locked": "database busy ga undi", "db_problem": "database pani avvaledu", "service_limit": "free service inka chaalu annadi", "service_down": "oka website answer ivvaledu",
    "answer_strange": "oka website chadavaleni answer ichindi", "time_limit": "time aipoyindi", "code_error": "code lo tappu undi", "code_load": "GitHub code ivvaledu",
    "old_code_switch": "paatha code ki maaradam avvaledu"}


def last_failed_run(db_path=None) -> str:
    """'Chivari fail: save - GitHub save teesukoledu; ...' or '' when no failed run is known."""
    try:
        import run_failure
        import runtime_health
        import safety_book
        import safety_codes
        path = runtime_health.state_path(db_path)
        step, code = safety_codes.last_failure(path)
        if step == "none":
            return ""
        wait = safety_book.facts(code)["wait"]
        over = run_failure.read_count(path) == 0
        then = "tarvata run baagane nadichindi" if over else f"inko {wait} run chustanu, tarvata lead ki chepta" if wait else "mee help kavali"
        return f"Chivari fail: {step} step lo {OWNER_CAUSES.get(code, 'kotha rakam problem')}; {then}. (code {code})"
    except Exception:
        return ""


def format_last_cases(limit: int = 10, db_path=None) -> str:
    """The answer of /doctor: the last failed run in one line, then the last N cases."""
    first = last_failed_run(db_path)
    return (first + "\n" if first else "") + _last_cases(min(limit, 2 if first else 3), db_path)


def _last_cases(limit: int = 3, db_path=None) -> str:
    try:
        conn = connect(db_path)
        rows = conn.execute(
            "SELECT * FROM doctor_cases ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
    except Exception:
        rows = []

    if not rows:
        return "🩺 Doctor: problems emi levu ✅\nNext: /today chudandi."

    lines, waiting = ["🩺 Doctor, chivari problems:"], None
    for r in rows:                                         # five lines in all; older ones help nobody on a phone
        waiting = waiting or (r["id"] if r["status"] == "needs_owner" else None)
        lines.append(f"#{r['id']} {r['ts'][8:10]}-{r['ts'][5:7]} {r['agent']}: {PLAIN.get(r['category'], PLAIN['unknown'])} — {DONE.get(r['status'], 'chustunnanu')}")
    return "\n".join(lines) + "\nNext: " + (f"ee message lead ki pampandi (#{waiting})." if waiting else "emi cheyyakkarledu.")


def details(limit: int = 10, db_path=None) -> str:
    """The same cases with the exact words, for the lead: python3 -c 'import doctor; print(doctor.details())'"""
    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT * FROM doctor_cases ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    finally:
        conn.close()
    return "\n".join(f"#{r['id']} [{r['ts'][:16]}] {r['agent']} ({r['step']}): {PLAYBOOK.get(r['category'], r['category'])}. "
                     f"{r['diagnosis']} Action: {r['remedy']} [{r['status']}]" for r in rows)


def handle_callback(token: str, owner_chat_id: str, data: str, db_path=None) -> str | None:
    """Handle doc:retry:ID, doc:skip:ID, doc:autofix:ID callback button presses."""
    match = re.fullmatch(r"^doc:(retry|skip|autofix):(\d+)$", data or "")
    if not match:
        return None

    action, case_id = match.group(1), int(match.group(2))
    conn = connect(db_path)
    case = conn.execute("SELECT * FROM doctor_cases WHERE id = ?", (case_id,)).fetchone()
    if not case:
        conn.close()
        reply = f"Doctor #{case_id} dorakaledu.\nNext: /doctor"
        notify.send(reply)
        return reply

    task_id = case["task_id"]

    if action == "retry":
        if task_id:
            conn.execute("UPDATE tasks SET status = 'queued', attempts = 0 WHERE id = ?", (task_id,))
        conn.execute("UPDATE doctor_cases SET status = 'retry_requested' WHERE id = ?", (case_id,))
        conn.commit()
        conn.close()
        reply = f"Doctor #{case_id}: tarvata run lo malli chestanu. 🔄\nNext: emi cheyyakkarledu."

    elif action == "skip":
        if task_id:
            conn.execute("UPDATE tasks SET status = 'deferred', finished_ts = ? WHERE id = ?",
                         (datetime.datetime.now(datetime.timezone.utc).isoformat(), task_id))
        conn.execute("UPDATE doctor_cases SET status = 'skipped_24h' WHERE id = ?", (case_id,))
        conn.commit()
        conn.close()
        reply = f"Doctor #{case_id}: 24 gantala tarvata malli chestanu. ⏭\nNext: emi cheyyakkarledu."

    elif action == "autofix":
        conn.execute("UPDATE doctor_cases SET status = 'autofix_dispatched' WHERE id = ?", (case_id,))
        conn.commit()
        conn.close()
        summary = f"Step: {case['step']}\nProblem: {case['error_class']}: {case['error_message']}"
        try:
            autofix.dispatch_fix(summary)
            reply = f"Doctor #{case_id}: robot code sari cheyyadam modalu pettindi. 🛠\nNext: sari ayyaka cheptanu."
        except Exception:
            reply = f"Doctor #{case_id}: code sari cheyyadam modalavaledu.\nNext: konchem sepu tarvata 🛠 malli nokkandi."

    if token and owner_chat_id:
        import telegram_inbox
        telegram_inbox.send_text(token, owner_chat_id, reply)
    return reply


def is_healed_today(item_key: str, db_path=None, now_dt=None) -> bool:
    """Return True if item_key has already received an automatic heal remedy today (UTC)."""
    if now_dt is None:
        now_dt = datetime.datetime.now(datetime.timezone.utc)
    today_str = now_dt.strftime("%Y-%m-%d")
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*) FROM doctor_cases WHERE category = 'doctor_heal' AND step = ? AND ts LIKE ?",
            (item_key, f"{today_str}%")
        ).fetchone()
        return bool(row and row[0] > 0)
    finally:
        conn.close()


def owner_case_exists(item_key: str, db_path=None) -> bool:
    """True when this item was already handed to the owner (it is never reported again every day)."""
    conn = connect(db_path)
    try:
        row = conn.execute("SELECT 1 FROM doctor_cases WHERE category='doctor_heal' AND step=? AND status='needs_owner' "
                           "LIMIT 1", (item_key,)).fetchone()
        return bool(row)
    finally:
        conn.close()


def owner_line(cat_type, ident, reason, tries) -> str:
    """CNA-2: one simple Tenglish line with ONE button action for the owner."""
    short = scrub_text(str(reason or ""))[:90]
    if cat_type == "pipeline_stage":
        return (f"Pack #{ident}: robot {tries} auto-fixes try chesindi, build kaaledu ({short}). "
                f"Next: /view {ident} lo Reject button nokkandi")
    return f"Doctor: {tries} saarlu try chesanu, inka aagipoyi undi ({short}). Next: /doctor lo chudandi"


def get_heal_count(item_key: str, db_path=None) -> int:
    """Return total number of prior heal attempts for this item_key."""
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*) FROM doctor_cases WHERE category = 'doctor_heal' AND step = ?",
            (item_key,)
        ).fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def _backup_checkable(root) -> bool:
    """A backup key in this run and the single products archive that backup_check.verify reads."""
    from scripts import db_crypt
    try:
        db_crypt.require_key(os.environ)
    except db_crypt.CryptError:
        return False
    return os.path.isfile(os.path.join(root, "products.tar.gz.enc"))


def detect_all_stuck_items(db_path=None, now_ts=None) -> list[dict]:
    """Inspect stuck categories including selltest, listing, backup, hook/price/channel signals."""
    now_ts = time.time() if now_ts is None else now_ts
    items = []
    conn = connect(db_path)
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

        # 1. Pipeline stages (product_deliveries)
        if "product_deliveries" in tables:
            rows = conn.execute("SELECT approval_id, status, reason, lease_until FROM product_deliveries").fetchall()
            for r in rows:
                aid = r["approval_id"]
                st = r["status"] or ""
                reason = r["reason"] or ""
                lease_until = float(r["lease_until"] or 0)
                item_key = f"pipeline_stage:{aid}"

                if st == "ready":
                    continue
                if lease_until > 0 and lease_until < now_ts:
                    items.append({
                        "category_type": "pipeline_stage",
                        "item_key": item_key,
                        "ident": aid,
                        "kind": "stale_lease",
                        "reason": f"Product #{aid} delivery lease expired at {lease_until:.0f}",
                        "raw": dict(r)
                    })
                elif st in ("retry", "needs_fix"):
                    items.append({
                        "category_type": "pipeline_stage",
                        "item_key": item_key,
                        "ident": aid,
                        "kind": "retry",
                        "reason": reason or f"Product #{aid} stuck in {st}",
                        "raw": dict(r)
                    })

        # 2. Launch packs (launch_packs)
        if "launch_packs" in tables:
            rows = conn.execute("SELECT approval_id, status, reasons, quality_score FROM launch_packs").fetchall()
            for r in rows:
                aid = r["approval_id"]
                st = r["status"] or ""
                reasons = r["reasons"] or ""
                item_key = f"launch_pack:{aid}"
                if st in ("needs_fix", "failed"):
                    items.append({
                        "category_type": "launch_pack",
                        "item_key": item_key,
                        "ident": aid,
                        "kind": "retry",
                        "reason": reasons or f"Launch pack #{aid} status {st}",
                        "raw": dict(r)
                    })

        # 3. Office requests (office_requests)
        if "office_requests" in tables:
            rows = conn.execute("SELECT id, receipt FROM office_requests").fetchall()
            for r in rows:
                req_id = r["id"]
                receipt_raw = r["receipt"]
                item_key = f"office_request:{req_id}"
                try:
                    data = json.loads(receipt_raw) if receipt_raw else {}
                except Exception:
                    data = {}
                state = data.get("state")
                reason = data.get("reason", "")
                if state == "held":
                    items.append({
                        "category_type": "office_request",
                        "item_key": item_key,
                        "ident": req_id,
                        "kind": "retry",
                        "reason": reason or f"Office request {req_id} held",
                        "raw": dict(r)
                    })

        # 4. Scheduled missions (office_missions & tasks)
        if "office_missions" in tables:
            rows = conn.execute("SELECT id, title, next_run, status FROM office_missions").fetchall()
            for r in rows:
                m_id = r["id"]
                st = r["status"] or ""
                next_run = float(r["next_run"] or 0)
                item_key = f"scheduled_mission:{m_id}"
                if st == "active" and next_run < (now_ts - 3600):
                    t_rows = conn.execute("SELECT payload FROM tasks WHERE kind='office_task' AND status IN ('queued', 'running')").fetchall()
                    has_active_task = False
                    for tr in t_rows:
                        if not tr[0]:
                            continue
                        try:
                            payload_data = json.loads(tr[0])
                            if isinstance(payload_data, dict) and payload_data.get("mission_id") == m_id:
                                has_active_task = True
                                break
                        except Exception as e:
                            items.append({
                                "category_type": "scheduled_mission",
                                "item_key": f"bad_payload_mission:{m_id}",
                                "ident": m_id,
                                "kind": "skip",
                                "reason": f"Corrupt task payload JSON: {type(e).__name__}",
                                "raw": dict(r)
                            })
                    if not has_active_task:
                        items.append({
                            "category_type": "scheduled_mission",
                            "item_key": item_key,
                            "ident": m_id,
                            "kind": "retry",
                            "reason": f"Mission {m_id} overdue by >1 hour without active task",
                            "raw": dict(r)
                        })

        if "tasks" in tables:
            rows = conn.execute("SELECT id, agent, kind, attempts, status, error FROM tasks WHERE status IN ('running', 'queued') AND attempts >= 2" + WAITS_ITS_TURN, _three_hours_ago()).fetchall()
            for r in rows:
                tid = r["id"]
                item_key = f"task:{tid}"
                items.append({
                    "category_type": "scheduled_mission",
                    "item_key": item_key,
                    "ident": tid,
                    "kind": "retry",
                    "reason": f"Task #{tid} ({r['kind']}) stuck (attempts={r['attempts']})",
                    "raw": dict(r)
                })

        # 5. Selltest missing links/data
        try:
            import selltest
            run = selltest.active(db_path)
            if run:
                for pack in run.get("packs", []):
                    aid = pack["id"]
                    missing = []
                    if not pack.get("listed_url"):
                        missing.append("missing listed link")
                    if not pack.get("sample_url"):
                        missing.append("missing sample link")
                    if 1 <= selltest.day_number(run, datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc), pack) <= 14:
                        day = datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc).astimezone(IST).date().isoformat()
                        measured = {r["id"] for r in selltest.stats(db_path, now=datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc), refresh=False) if r.get("day") == day}
                        if aid not in measured:
                            missing.append("missing stats")
                    if missing:
                        items.append({
                            "category_type": "selltest",
                            "item_key": f"selltest:{aid}",
                            "ident": aid,
                            "kind": "owner",
                            "reason": f"Selltest #{aid}: " + ", ".join(missing),
                            "raw": {"aid": aid, "missing": missing},
                        })
        except Exception:
            pass

        # 6. Listing blocked
        for table in ("listing_blocked", "product_blocked", "listing_blocks"):
            if table in tables:
                try:
                    rows = conn.execute(f"SELECT * FROM {table} LIMIT 20").fetchall()
                    for r in rows:
                        rd = dict(r)
                        ident = rd.get("approval_id") or rd.get("id") or rd.get("pack_id") or "unknown"
                        reason = rd.get("reason") or rd.get("error") or rd.get("note") or "listing blocked"
                        items.append({
                            "category_type": "listing_blocked",
                            "item_key": f"listing_blocked:{table}:{ident}",
                            "ident": ident,
                            "kind": "owner",
                            "reason": f"Listing blocked #{ident}: {reason}",
                            "raw": rd,
                        })
                except Exception:
                    pass

        # 7. Backup stale
        # CNA-2: only where a backup can really be checked (key in this run, single products archive). Steps
        # without DB_KEY (and every test) made a false "Backup key ledu" owner item each run; the workflow's
        # own backup steps check the split products parts and alert the owner themselves.
        try:
            import backup_check
            root = os.path.dirname(os.path.abspath(__file__))
            if _backup_checkable(root):
                backup_check.verify(root, os.environ, compare_products=False)
        except Exception as exc:
            msg = str(exc) if "Backup" in str(exc) or "backup" in str(exc) else "Backup check fail ayindi"
            items.append({
                "category_type": "backup",
                "item_key": "backup:stale",
                "ident": "backup",
                "kind": "owner",
                "reason": scrub_text(msg)[:200],
                "raw": {"error": type(exc).__name__},
            })

        # 8. Hook CTR / 9. Price anomaly / 10. Channel dead - from reports if present
        for table, cat, key_prefix in (
            ("hook_metrics", "hook_ctr", "hook"),
            ("price_anomalies", "price_anomaly", "price"),
            ("channel_metrics", "channel_dead", "channel"),
        ):
            if table in tables:
                try:
                    rows = conn.execute(f"SELECT * FROM {table} LIMIT 20").fetchall()
                    for r in rows:
                        rd = dict(r)
                        ident = rd.get("id") or rd.get("channel") or rd.get("hook") or rd.get("approval_id") or "unknown"
                        reason = rd.get("reason") or rd.get("status") or rd.get("note") or cat
                        items.append({
                            "category_type": cat,
                            "item_key": f"{key_prefix}:{ident}",
                            "ident": ident,
                            "kind": "owner",
                            "reason": f"{cat.replace('_', ' ')}: {reason}",
                            "raw": rd,
                        })
                except Exception:
                    pass
    finally:
        conn.close()

    return items


def heal_stuck_items(db_path=None, now_ts=None) -> dict:
    """Look at stuck items, applying ONE safe automatic remedy per item per day.

    Safe automatic remedies:
    1. Reset stale lease (e.g. expired lease_until in product_deliveries)
    2. Retry later (e.g. re-queue task, re-arm retry status)
    3. Mark "needs owner" with clear reason after 3 failed heals

    Safety guarantees:
    - Never deletes data
    - Never touches encrypted archives
    - Never calls AI more than once per item per day and never above daily cap
    """
    if is_paused(db_path):
        return {"healed": 0, "needs_owner": 0, "skipped": 0, "items_evaluated": 0, "status": "paused"}

    now_ts = time.time() if now_ts is None else now_ts
    stuck_items = detect_all_stuck_items(db_path=db_path, now_ts=now_ts)

    healed_count = 0
    needs_owner_count = 0
    skipped_count = 0

    conn = connect(db_path)
    try:
        for item in stuck_items:
            item_key = item["item_key"]
            cat_type = item["category_type"]
            ident = item["ident"]
            kind = item["kind"]
            reason = scrub_text(item["reason"])

            # 1. ONE safe remedy per item per day limit
            if is_healed_today(item_key, db_path=db_path):
                skipped_count += 1
                continue

            # Check daily AI cap if an AI call would be required (we never exceed daily cap)
            ai_calls_allowed = guardrails.can_call_llm(db_path)

            prior_heals = get_heal_count(item_key, db_path=db_path)

            # 2. Mark needs owner after 3 failed heals
            if prior_heals >= 3:
                # CNA-2: the owner hears about one item ONCE. The build queue keeps retrying it and parks it
                # after 7 fails / 3 days; the Doctor never re-marks it every day (live: "after 7 failed heals").
                if owner_case_exists(item_key, db_path):
                    skipped_count += 1
                    continue
                owner_reason = owner_line(cat_type, ident, reason, prior_heals)
                if cat_type == "pipeline_stage":
                    conn.execute("UPDATE product_deliveries SET status='needs_owner', reason=?, lease_until=0 WHERE approval_id=?",
                                 (owner_reason, ident))
                elif cat_type == "launch_pack":
                    conn.execute("UPDATE launch_packs SET status='needs_owner', reasons=? WHERE approval_id=?",
                                 (owner_reason, ident))
                elif cat_type == "office_request":
                    # Update receipt state to needs_owner
                    row = conn.execute("SELECT receipt FROM office_requests WHERE id=?", (ident,)).fetchone()
                    try:
                        rec = json.loads(row[0]) if row and row[0] else {}
                    except Exception:
                        rec = {}
                    rec["state"] = "needs_owner"
                    rec["reason"] = owner_reason
                    conn.execute("UPDATE office_requests SET receipt=? WHERE id=?", (json.dumps(rec), ident))
                elif cat_type == "scheduled_mission":
                    if isinstance(ident, int) or str(ident).isdigit():
                        conn.execute("UPDATE tasks SET status='needs_owner', error=? WHERE id=?", (owner_reason, int(ident)))
                    else:
                        conn.execute("UPDATE office_missions SET status='needs_owner' WHERE id=?", (str(ident),))

                conn.commit()

                facts = {
                    "agent": "Doctor",
                    "step": item_key,
                    "error_class": "StuckWorkError",
                    "error_message": owner_reason,
                    "last_5_actions": [f"Prior heal attempts: {prior_heals}"],
                    "task_id": ident if (cat_type == "scheduled_mission" and (isinstance(ident, int) or str(ident).isdigit())) else None
                }
                record_case(
                    facts=facts,
                    category="doctor_heal",
                    diagnosis=f"Stuck item {item_key} exceeded heal limit",
                    remedy=f"Marked 'needs owner': {owner_reason}",
                    status="needs_owner",
                    actions_count=prior_heals + 1,
                    db_path=db_path
                )
                needs_owner_count += 1
                continue

            # 3. Apply safe automatic remedy: reset stale lease or retry later
            if kind == "owner":
                # Owner action required: record case, no destructive auto-change.
                facts = {
                    "agent": "Doctor",
                    "step": item_key,
                    "error_class": "NeedsOwnerAttention",
                    "error_message": reason,
                    "last_5_actions": [],
                    "task_id": ident if (cat_type == "scheduled_mission" and (isinstance(ident, int) or str(ident).isdigit())) else None
                }
                record_case(
                    facts=facts,
                    category="doctor_heal",
                    diagnosis=f"Owner attention needed: {reason}",
                    remedy="No auto-change; reported to owner/log",
                    status="needs_owner",
                    actions_count=prior_heals + 1,
                    db_path=db_path
                )
                needs_owner_count += 1
                continue
            if kind == "stale_lease" and cat_type == "pipeline_stage":
                conn.execute("UPDATE product_deliveries SET lease_until=0 WHERE approval_id=?", (ident,))
                conn.commit()
                remedy_desc = f"Reset stale lease for product #{ident} (was expired)"
                heal_status = "lease_reset"
            elif cat_type == "pipeline_stage" and prior_heals == 1:
                # CNA-2 fix 2 of 3: next build uses the deterministic spec from the approved Draft (no AI JSON).
                import product_pipeline
                product_pipeline.connect(db_path).close()
                conn.execute("UPDATE product_deliveries SET status='retry', force_fallback=1, lease_until=0 "
                             "WHERE approval_id=?", (ident,))
                conn.commit()
                remedy_desc = f"Product #{ident}: next build uses the fallback spec from the approved Draft"
                heal_status = "fallback_spec"
            elif cat_type == "pipeline_stage" and prior_heals == 2:
                # CNA-2 fix 3 of 3: fresh build (a new spec and files) instead of re-checking the old folder.
                conn.execute("UPDATE product_deliveries SET status='retry', lease_until=0 WHERE approval_id=?", (ident,))
                has_builds = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='product_builds'").fetchone()
                if has_builds:
                    conn.execute("UPDATE product_builds SET status='retry' WHERE approval_id=? AND status IN "
                                 "('needs_fix','failed','built')", (ident,))
                conn.commit()
                remedy_desc = f"Product #{ident}: fresh build scheduled (old folder kept, not deleted)"
                heal_status = "fresh_build"
            elif cat_type == "pipeline_stage":
                conn.execute("UPDATE product_deliveries SET status='building', lease_until=? WHERE approval_id=?",
                             (now_ts + 600, ident))
                conn.commit()
                remedy_desc = f"Scheduled retry for product #{ident} build"
                heal_status = "retry_scheduled"
            elif cat_type == "launch_pack":
                conn.execute("UPDATE launch_packs SET status='ready_for_retry' WHERE approval_id=?", (ident,))
                conn.commit()
                remedy_desc = f"Scheduled retry for launch pack #{ident}"
                heal_status = "retry_scheduled"
            elif cat_type == "office_request":
                # Re-arm office request for retry without deleting any records
                row = conn.execute("SELECT receipt FROM office_requests WHERE id=?", (ident,)).fetchone()
                try:
                    rec = json.loads(row[0]) if row and row[0] else {}
                except Exception:
                    rec = {}
                rec["state"] = "retrying"
                conn.execute("UPDATE office_requests SET receipt=? WHERE id=?", (json.dumps(rec), ident))
                conn.commit()
                remedy_desc = f"Scheduled retry for office request {ident}"
                heal_status = "retry_scheduled"
            elif cat_type == "scheduled_mission":
                if isinstance(ident, int) or str(ident).isdigit():
                    task_row = conn.execute("SELECT status FROM tasks WHERE id=?", (int(ident),)).fetchone()
                    curr_st = task_row[0] if task_row else None
                    if curr_st == "running":
                        # Never re-queue a task that is currently running
                        remedy_desc = f"Task #{ident} is currently running; skipped re-queue"
                        heal_status = "skipped_running"
                    else:
                        conn.execute("UPDATE tasks SET status='queued', attempts=0, error='Doctor: retry scheduled' WHERE id=?", (int(ident),))
                        conn.commit()
                        remedy_desc = f"Re-queued stuck task #{ident}"
                        heal_status = "retry_scheduled"
                else:
                    conn.execute("UPDATE office_missions SET next_run=? WHERE id=?", (now_ts, str(ident)))
                    conn.commit()
                    remedy_desc = f"Re-armed scheduled mission {ident} for execution"
                    heal_status = "retry_scheduled"
            else:
                remedy_desc = f"Retry scheduled for {item_key}"
                heal_status = "retry_scheduled"

            facts = {
                "agent": "Doctor",
                "step": item_key,
                "error_class": "StuckWorkRemedy",
                "error_message": reason,
                "last_5_actions": [f"Prior heal attempts: {prior_heals}"],
                "task_id": ident if (cat_type == "scheduled_mission" and (isinstance(ident, int) or str(ident).isdigit())) else None
            }
            record_case(
                facts=facts,
                category="doctor_heal",
                diagnosis=f"Stuck item detected: {reason}",
                remedy=remedy_desc,
                status=heal_status,
                actions_count=prior_heals + 1,
                db_path=db_path
            )
            healed_count += 1

    finally:
        conn.close()

    return {
        "healed": healed_count,
        "needs_owner": needs_owner_count,
        "skipped": skipped_count,
        "items_evaluated": len(stuck_items)
    }


def record_weekly_summary_if_sunday(db_path=None, now_dt=None) -> dict | None:
    """Generate and store weekly doctor summary if today is Sunday in IST."""
    if now_dt is None:
        now_dt = datetime.datetime.now(IST)
    elif now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=IST)
    else:
        now_dt = now_dt.astimezone(IST)

    # Sunday is weekday 6
    if now_dt.weekday() != 6:
        return None

    date_ist = now_dt.date().isoformat()
    conn = connect(db_path)
    try:
        # Check if weekly summary was already written today
        exists = conn.execute(
            "SELECT 1 FROM doctor_cases WHERE category='weekly_summary' AND (step = ? OR ts LIKE ?)",
            (f"weekly_summary_{date_ist}", f"{date_ist}%")
        ).fetchone()
        if exists:
            return None

        # Gather weekly statistics (past 7 days)
        start_date = (now_dt - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
        heal_rows = conn.execute(
            "SELECT status, step, diagnosis, remedy FROM doctor_cases WHERE category='doctor_heal' AND ts >= ?",
            (start_date,)
        ).fetchall()

        healed_items = [r["step"] for r in heal_rows if r["status"] in ("lease_reset", "retry_scheduled")]
        stuck_items = [r["step"] for r in heal_rows if r["status"] == "needs_owner"]

        # Current remaining stuck items
        current_stuck = detect_all_stuck_items(db_path=db_path)
        for s in current_stuck:
            if s["item_key"] not in stuck_items:
                stuck_items.append(s["item_key"])

        summary_text = (
            f"Doctor Weekly Summary ({date_ist}):\n"
            f"• Items healed: {len(healed_items)}\n"
            f"• Items still stuck: {len(stuck_items)}\n"
        )
        if stuck_items:
            summary_text += "• Stuck details: " + ", ".join(scrub_text(k) for k in stuck_items[:5])
        try:
            import brain_trace   # Y4: which worker of the AI team fails most (diary of 7 days)
            worst = brain_trace.failing(db_path, now_dt)[:1]
            if worst:
                summary_text += "\n• Fails most: {} ({} of {}, {})".format(*worst[0])
        except Exception:
            pass

        facts = {
            "agent": "Doctor",
            "step": f"weekly_summary_{date_ist}",
            "error_class": "None",
            "error_message": "Clean routine report",
            "last_5_actions": [f"Healed: {len(healed_items)}", f"Stuck: {len(stuck_items)}"],
            "task_id": None
        }
        summary_ts = now_dt.astimezone(datetime.timezone.utc).isoformat(timespec="seconds")
        case_id = record_case(
            facts=facts,
            category="weekly_summary",
            diagnosis=f"Healed {len(healed_items)}, stuck {len(stuck_items)}",
            remedy=summary_text,
            status="completed",
            actions_count=1,
            db_path=db_path,
            ts=summary_ts
        )
        return {
            "case_id": case_id,
            "date_ist": date_ist,
            "healed_count": len(healed_items),
            "stuck_count": len(stuck_items),
            "summary": summary_text
        }
    finally:
        conn.close()


# ---- reliability & ops environment integrity checks ------------------------------

def check_upload_packs_folder(products_dir: str = None) -> dict:
    """Check that upload packs folder is readable."""
    base_dir = pathlib.Path(products_dir) if products_dir else pathlib.Path("exported_content") / "products"
    upload_dir = base_dir / "upload"
    if not upload_dir.exists():
        return {
            "status": "warn",
            "message": f"Upload packs folder not found: {upload_dir}",
            "fix": "Upload folder create cheyandi: mkdir -p exported_content/products/upload",
        }
    try:
        # Check readability
        list(upload_dir.iterdir())
        return {
            "status": "ok",
            "message": f"Upload packs folder readable: {upload_dir}",
            "fix": "Upload folder perfect ga readable ga undi, fix avasaram ledu",
        }
    except Exception as exc:
        return {
            "status": "fail",
            "message": f"Upload packs folder not readable: {exc}",
            "fix": "Permissions check chesi chmod 755 exported_content/products/upload ivvandi",
        }


def check_marketing_folders_per_ready_pack(products_dir: str = None, marketing_dir: str = None) -> dict:
    """Check that each ready upload pack has carousel and pins marketing folders."""
    base_prod = pathlib.Path(products_dir) if products_dir else pathlib.Path("exported_content") / "products"
    base_mkt = pathlib.Path(marketing_dir) if marketing_dir else pathlib.Path("exported_content") / "marketing"
    upload_dir = base_prod / "upload"

    if not upload_dir.is_dir():
        return {
            "status": "ok",
            "message": "Upload directory ledu, ready packs levu",
            "fix": "Ready packs unte marketing assets build avthayi",
        }

    missing_assets = []
    ready_packs_count = 0
    try:
        entries = sorted(upload_dir.iterdir())
    except OSError:
        entries = []

    for entry in entries:
        try:
            if entry.is_dir() and (entry / "product.zip").is_file() and (entry / "listing.txt").is_file():
                ready_packs_count += 1
                pack_name = entry.name
                pack_mkt = base_mkt / pack_name
                car_dir = pack_mkt / "carousel"
                pins_dir = pack_mkt / "pins"
                missing_for_pack = []
                if not car_dir.is_dir() or not any(car_dir.glob("*.png")):
                    missing_for_pack.append("carousel")
                if not pins_dir.is_dir() or not any(pins_dir.glob("*.png")):
                    missing_for_pack.append("pins")
                if missing_for_pack:
                    missing_assets.append(f"{pack_name} ({', '.join(missing_for_pack)})")
        except OSError:
            continue

    if ready_packs_count == 0:
        return {
            "status": "ok",
            "message": "Ready upload packs levu ippatiki",
            "fix": "Kotha upload packs build ainappudu marketing assets automatic ga create cheyandi",
        }

    if missing_assets:
        return {
            "status": "warn",
            "message": f"{len(missing_assets)} pack(s) missing marketing folders: {', '.join(missing_assets[:3])}",
            "fix": "Run cheyandi: python3 carousel_maker.py && python3 pin_variants.py",
        }

    return {
        "status": "ok",
        "message": f"All {ready_packs_count} ready pack(s) have carousel and pins marketing assets",
        "fix": "Marketing folders anni ready ga unnay, em cheyalsina avasaram ledu",
    }


def check_post_plan_valid_json(plan_path: str = None) -> dict:
    """Check post plan file exists and contains valid JSON."""
    import post_planner
    p_path = (pathlib.Path(plan_path) if plan_path else
              pathlib.Path(__file__).resolve().parent / post_planner.PLAN_PATH)
    if not p_path.exists():
        return {
            "status": "warn",
            "message": f"Post plan file ledu: {p_path}",
            "fix": "python3 post_planner.py run chesi post_plan.json generate cheyandi",
        }
    try:
        with open(p_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return {
                "status": "fail",
                "message": "post_plan.json root must be a JSON list",
                "fix": "post_plan.json corrupt aindi, post_planner.py re-run chesi overwrite cheyandi",
            }
        return {
            "status": "ok",
            "message": "post_plan.json valid JSON",
            "fix": "Post plan valid ga undi, fix avasaram ledu",
        }
    except Exception as exc:
        return {
            "status": "fail",
            "message": f"post_plan.json parse error: {exc}",
            "fix": "Corrupt post_plan.json remove chesi python3 post_planner.py toh re-create cheyandi",
        }


def check_keywords_json_valid_if_present(keywords_path: str = None) -> dict:
    """Check keywords.json is valid JSON if it exists."""
    k_path = pathlib.Path(keywords_path) if keywords_path else pathlib.Path("exported_content") / "marketing" / "keywords.json"
    if not k_path.exists():
        return {
            "status": "ok",
            "message": "keywords.json ledu (optional file)",
            "fix": "Keywords generate cheyalanukunte keyword_bank script run cheyandi",
        }
    try:
        with open(k_path, "r", encoding="utf-8") as f:
            json.load(f)
        return {
            "status": "ok",
            "message": "keywords.json valid JSON",
            "fix": "keywords.json clean ga undi, em marchalsina pani ledu",
        }
    except Exception as exc:
        return {
            "status": "fail",
            "message": f"keywords.json JSON decode error: {exc}",
            "fix": "Corrupt keywords.json delete chesi fresh ga generate cheyandi",
        }


def check_exported_content_disk_usage(exported_dir: str = None, limit_bytes: int = 2 * 1024 * 1024 * 1024) -> dict:
    """Check disk usage of exported_content directory is under limit (warn > 2 GB)."""
    e_dir = pathlib.Path(exported_dir) if exported_dir else pathlib.Path("exported_content")
    if not e_dir.exists():
        return {
            "status": "ok",
            "message": "exported_content folder inka create kaledu",
            "fix": "Disk usage zero, safe",
        }
    total_bytes = 0
    try:
        for f in e_dir.rglob("*"):
            if f.is_file():
                try:
                    total_bytes += f.stat().st_size
                except OSError:
                    pass
    except OSError as exc:
        return {
            "status": "fail",
            "message": f"exported_content scan error: {exc}",
            "fix": "Folder permissions sari cheyandi",
        }

    mb_used = total_bytes / (1024 * 1024)
    if total_bytes > limit_bytes:
        gb_used = total_bytes / (1024 * 1024 * 1024)
        return {
            "status": "warn",
            "message": f"exported_content disk usage {gb_used:.2f} GB exceeds 2 GB limit",
            "fix": "Pani leni old mockups and build cache delete chesi disk space free cheyandi",
        }

    return {
        "status": "ok",
        "message": f"exported_content disk usage safe ga undi ({mb_used:.1f} MB)",
        "fix": "Disk space under limit undi, em cheyalsina pani ledu",
    }


def check_stale_state_locks(locks_dir: str = None, max_age_seconds: float = 7200.0) -> dict:
    """Check for stale state lock files older than 2 hours in .scheduler_locks."""
    l_dir = pathlib.Path(locks_dir) if locks_dir else pathlib.Path(".scheduler_locks")
    if not l_dir.exists():
        return {
            "status": "ok",
            "message": ".scheduler_locks folder ledu, zero stale locks",
            "fix": "Lock files levu, anni normal",
        }

    now_ts = time.time()
    stale_locks = []
    try:
        for f in l_dir.glob("*.lock"):
            if f.is_file():
                try:
                    age = now_ts - f.stat().st_mtime
                    if age > max_age_seconds:
                        stale_locks.append(f.name)
                except OSError:
                    pass
    except OSError as exc:
        return {
            "status": "fail",
            "message": f"Locks scan error: {exc}",
            "fix": "Permissions check chesi locks directory access ivvandi",
        }

    if stale_locks:
        return {
            "status": "warn",
            "message": f"{len(stale_locks)} stale lock(s) > 2h old: {', '.join(stale_locks[:3])}",
            "fix": "Stale locks delete cheyandi: rm .scheduler_locks/*.lock",
        }

    return {
        "status": "ok",
        "message": ".scheduler_locks lo stale locks levu",
        "fix": "Locks anni clean ga unnayi",
    }


def run_environment_checks(
    products_dir: str = None,
    marketing_dir: str = None,
    plan_path: str = None,
    keywords_path: str = None,
    exported_dir: str = None,
    locks_dir: str = None,
) -> dict:
    """Run all 6 environment/system reliability checks and aggregate results."""
    checks = {
        "upload_packs_folder": check_upload_packs_folder(products_dir),
        "marketing_folders": check_marketing_folders_per_ready_pack(products_dir, marketing_dir),
        "post_plan": check_post_plan_valid_json(plan_path),
        "keywords_json": check_keywords_json_valid_if_present(keywords_path),
        "disk_usage": check_exported_content_disk_usage(exported_dir),
        "stale_locks": check_stale_state_locks(locks_dir),
    }
    has_fail = any(c["status"] == "fail" for c in checks.values())
    has_warn = any(c["status"] == "warn" for c in checks.values())
    overall = "fail" if has_fail else ("warn" if has_warn else "ok")

    return {
        "overall_status": overall,
        "checks": checks,
    }


def run_doctor_checks(db_path=None) -> dict:
    """Run routine scan for stuck tasks and repeat loops, and heal stuck work."""
    if is_paused(db_path):
        return {"stuck_found": 0, "handled": 0, "healed": 0, "status": "paused"}

    # 1. Standard task stuck check
    stuck = detect_stuck_tasks(db_path=db_path)
    handled_count = 0
    for s in stuck:
        diagnose_and_remedy(
            agent=s["agent"],
            step=s["step"],
            error=f"Task stuck for 2 cycles (attempts={s['attempts']})",
            task_id=s["task_id"],
            db_path=db_path
        )
        handled_count += 1

    # 2. Heal stuck work across pipeline stages, launch packs, office requests, scheduled missions
    wake_deferred(db_path)
    heal_res = heal_stuck_items(db_path=db_path)

    # 3. Weekly summary if Sunday IST
    record_weekly_summary_if_sunday(db_path=db_path)

    # 4. Environment checks
    env_checks = run_environment_checks()

    return {
        "stuck_found": len(stuck),
        "handled": handled_count,
        "healed": heal_res.get("healed", 0),
        "needs_owner": heal_res.get("needs_owner", 0),
        "skipped": heal_res.get("skipped", 0),
        "environment_checks": env_checks,
    }


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "status":
        print(format_last_cases())
    else:
        print(run_doctor_checks())
