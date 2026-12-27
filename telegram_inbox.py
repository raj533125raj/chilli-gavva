"""Telegram inbox: approve or reject drafts from your phone.

Each cloud run (GitHub Actions, once an hour) this module:
  1. Reads new Telegram messages sent to the Chilli Gavva bot (getUpdates).
  2. Accepts commands ONLY from the configured owner chat (TELEGRAM_CHAT_ID).
  3. Sends a short alert for every NEW draft that joined the approval queue
     (each draft is announced once, so there is no hourly spam).

Commands (send them to the bot):
  /list          show drafts waiting for approval
  /view 12       show the full text of draft #12
  /approve 12    approve draft #12   (several ids allowed: /approve 12 13)
  /reject 12     reject draft #12
  /pause         stop all AI work and new drafts (Telegram keeps answering)
  /resume        start work again
  /help          show this help

Buttons: every new-draft alert has Approve / Reject / View buttons. After Reject the bot asks why
(price, too generic, bad niche, poor quality, other) and saves the reason with the decision.
Buttons and commands are answered on the next cloud run (about every 30 minutes).

Safety:
  - Messages from any other chat are ignored.
  - Only numeric ids are accepted; message text is never executed.
  - Approving here only marks the draft "approved" in the queue. Nothing is
    published, posted or sold automatically.

Zero third-party deps (stdlib only). Uses the same bot token/chat id as notify.py.

CLI:
  python3 telegram_inbox.py          # process commands + send new-draft alerts
  python3 telegram_inbox.py status   # show config state (no network calls)
"""
from owner_titles import owner_title

import json
import contextvars

_BUTTON_RECEIPT = contextvars.ContextVar("button_receipt", default=None)
_AUTOMATIC_OUTPUT = contextvars.ContextVar("automatic_output", default=False)
import os
import base64
import binascii
import datetime
from zoneinfo import ZoneInfo
import re
import sys
import time
import urllib.error
import urllib.request

import guardrails
import notify
import telegram_diagnostics as diagnostics

API = "https://api.telegram.org/bot{token}/{method}"
MAX_MESSAGE = 3500          # Enforced maximum outgoing message limit
MAX_UPDATES = 50
_TIMEOUT = 15
WAITING_DRAFT_AGE_SECONDS = 12 * 60 * 60
WAITING_DRAFT_REMINDER_SECONDS = 12 * 60 * 60
WAITING_DRAFT_REMINDER_STATE = "last_waiting_draft_reminder"
UNKNOWN_TEXT_HINT = "Ardam kaaledu. 'help' ani type cheyandi or command malli cheppandi."

HELP = ("🌶️ Chilli Gavva approvals\n"
        "Drafts: /list · /view ID · /approve ID · /reject ID\n"
        "Packs: /packs · /pack ID · /marketing N\n"
        "Work: /pipeline · /cubes · /rules\n"
        "Posts: /today · /posted N\n"
        "Health: /status · /doctor · /errors\n"
        "Control: /pause · /resume · /buttontest\n"
        "Help: /help · /help <command>\n"
        "Draft chusi Approve / Reject / View button nokkandi; Reject tarvata reason enchukondi.\n"
        "Approve Draft ni maatrame marchutundi. Publish / post / sell anni meere chestaru.\n"
        "Button pani Robot next run lo chestundi; /buttontest tho chudandi.\n"
        "Next: /list pampandi; waiting Draft enchukondi.")


# The exported help value follows the same five-line contract as its transport.
from owner_words import card as _spoken_card
HELP = _spoken_card(HELP)

def owner_card(next_step):
    """Keep core owner cards readable using the same renderer as plugins."""
    import functools
    def decorate(function):
        @functools.wraps(function)
        def render(*args, **kwargs):
            from tg_menu import owner_reply_pages
            from owner_words import card
            return card("\n\n".join(owner_reply_pages(function(*args, **kwargs), next_step)))
        return render
    return decorate


REASON_LABELS = {
    "too generic": "Too generic",
    "duplicate": "Duplicate",
    "weak niche": "Weak niche",
    "promises too much": "Promises too much",
    "other": "Other",
}

# The one-tap reject labels live in guardrails.REJECT_REASONS (no runtime patching).


# ---- small state store (kept in agent_data.db so it survives cloud runs) ----
def _state_conn(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS telegram_state (key TEXT PRIMARY KEY, value TEXT)")
    return conn


def get_state(key, default=None, db_path=None):
    conn = _state_conn(db_path)
    row = conn.execute("SELECT value FROM telegram_state WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row[0] if row else default


def set_state(key, value, db_path=None):
    conn = _state_conn(db_path)
    conn.execute("INSERT INTO telegram_state (key, value) VALUES (?, ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, str(value)))
    conn.commit()
    conn.close()


# ---- Telegram API ------------------------------------------------------------
def callback_receipt_expired(method, result):
    if method != "answerCallbackQuery" or not isinstance(result, dict):
        return False
    description = str(result.get("description") or "").casefold()
    return bool(re.search(r"query is too old|query id is invalid|query_id_invalid", description))


def _call(token, method, params, opener=None, sleep_fn=None):
    """Call Telegram with bounded retries; never expose the token in an error log."""
    url = API.format(token=token, method=method)
    data = json.dumps(params).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    open_request = opener or urllib.request.urlopen
    sleep = sleep_fn or time.sleep

    def safe_error(label, detail):
        print(f"Telegram API {label}: {detail}", file=sys.stderr)

    attempt = 0
    while True:
        try:
            with open_request(req, timeout=_TIMEOUT) as resp:
                status = getattr(resp, "status", 200)
                status = status if type(status) is int else 200
                result = json.loads(resp.read().decode("utf-8"))
            if callback_receipt_expired(method, result):
                diagnostics.record(method, status, terminal=False)
                return {"ok": False, "callback_too_old": True}
            ok = isinstance(result, dict) and result.get("ok") is True
            code = result.get("error_code") if isinstance(result, dict) else None
            code = code if type(code) is int else status
            diagnostics.record(method, status, None if ok else diagnostics.error_kind(code), ok)
            return result
        except urllib.error.HTTPError as exc:
            if method == "answerCallbackQuery" and exc.code == 400:
                try:
                    body = json.loads(exc.read().decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    body = {}
                if callback_receipt_expired(method, body):
                    diagnostics.record(method, exc.code, terminal=False)
                    return {"ok": False, "callback_too_old": True}
            if exc.code == 429 and attempt == 0:
                diagnostics.record(method, exc.code, "rate_limit", terminal=False)
                retry_after = None
                try:
                    retry_after = float((exc.headers or {}).get("Retry-After"))
                except (TypeError, ValueError):
                    try:
                        body = json.loads(exc.read().decode("utf-8"))
                        retry_after = float(body.get("parameters", {}).get("retry_after", 0))
                    except (AttributeError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
                        retry_after = 0
                sleep(max(0, min(retry_after or 0, 30)))
                attempt += 1
                continue
            # An outbound message may have been delivered before a 5xx response.
            # Retrying that non-idempotent request can send a duplicate.
            if 500 <= exc.code <= 599 and attempt == 0 and method != "sendMessage":
                diagnostics.record(method, exc.code, "server", terminal=False)
                sleep(2)
                attempt += 1
                continue
            safe_error("HTTP error", str(exc.code))
            diagnostics.record(method, exc.code, diagnostics.error_kind(exc.code))
            return None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            safe_error("network error", type(exc).__name__)
            diagnostics.record(method, kind="timeout" if isinstance(exc, TimeoutError) else "network")
            return None
        except (UnicodeDecodeError, json.JSONDecodeError):
            safe_error("response error", "invalid JSON")
            diagnostics.record(method, kind="invalid_response")
            return None


def _scrub_outgoing(text: str) -> str:
    """Scrub secrets, tokens, API keys, emails, and truncate to <= MAX_MESSAGE chars."""
    if not text:
        return ""
    import public_export
    from owner_private import OwnerPrivateText
    if isinstance(text, OwnerPrivateText):
        import secret_guard
        scrubbed = secret_guard.scrub_text(text)
        scrubbed = public_export.SECRET_PATTERN.sub("[redacted]", scrubbed)
        scrubbed = secret_guard.EMAIL.sub("[redacted]", scrubbed).strip()
    else:
        scrubbed = public_export.scrub_text(text)
    if len(scrubbed) > MAX_MESSAGE:
        cut_suffix = "\n\n...(cut, message length limit)"
        scrubbed = scrubbed[:MAX_MESSAGE - len(cut_suffix)] + cut_suffix
    from owner_words import clean
    scrubbed = clean(scrubbed, dedupe=False)
    return scrubbed


def _call_multipart(token, method, fields, files, opener=None, sleep_fn=None):
    """Call Telegram multipart upload with bounded retries; never expose the token."""
    import uuid
    import mimetypes
    boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
    body = bytearray()

    for name, value in fields.items():
        if value is None:
            continue
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        if isinstance(value, bytes):
            body.extend(value)
        else:
            body.extend(str(value).encode("utf-8"))
        body.extend(b"\r\n")

    for field_name, (filename, file_bytes) in files.items():
        ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode("utf-8"))
        body.extend(f'Content-Type: {ctype}\r\n\r\n'.encode("utf-8"))
        body.extend(file_bytes)
        body.extend(b"\r\n")

    body.extend(f"--{boundary}--\r\n".encode("utf-8"))

    url = API.format(token=token, method=method)
    req = urllib.request.Request(
        url,
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    open_request = opener or urllib.request.urlopen
    sleep = sleep_fn or time.sleep

    def safe_error(label, detail):
        print(f"Telegram API {label}: {detail}", file=sys.stderr)

    attempt = 0
    while True:
        try:
            with open_request(req, timeout=_TIMEOUT) as resp:
                status = getattr(resp, "status", 200)
                status = status if type(status) is int else 200
                result = json.loads(resp.read().decode("utf-8"))
            ok = isinstance(result, dict) and result.get("ok") is True
            code = result.get("error_code") if isinstance(result, dict) else None
            code = code if type(code) is int else status
            diagnostics.record(method, status, None if ok else diagnostics.error_kind(code), ok)
            return result
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt == 0:
                diagnostics.record(method, exc.code, "rate_limit", terminal=False)
                retry_after = None
                try:
                    retry_after = float((exc.headers or {}).get("Retry-After"))
                except (TypeError, ValueError):
                    try:
                        resp_body = json.loads(exc.read().decode("utf-8"))
                        retry_after = float(resp_body.get("parameters", {}).get("retry_after", 0))
                    except (AttributeError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
                        retry_after = 0
                sleep(max(0, min(retry_after or 0, 30)))
                attempt += 1
                continue
            safe_error("HTTP error", str(exc.code))
            diagnostics.record(method, exc.code, diagnostics.error_kind(exc.code))
            return None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            safe_error("network error", type(exc).__name__)
            diagnostics.record(method, kind="timeout" if isinstance(exc, TimeoutError) else "network")
            return None
        except (UnicodeDecodeError, json.JSONDecodeError):
            safe_error("response error", "invalid JSON")
            diagnostics.record(method, kind="invalid_response")
            return None


def send_text(token, chat_id, text, buttons=None, keyboard=None):
    """Send plain text (no HTML parsing, so draft content can never break formatting).

    buttons: optional rows of (label, callback_data) shown as inline buttons under the message.
    keyboard: optional custom reply keyboard.
      - list of rows of button texts e.g. [["✅ 91", "❌ 91"], ...] -> ReplyKeyboardMarkup with resize_keyboard=True
      - "remove" or {"remove_keyboard": True} -> ReplyKeyboardRemove
    """
    import voice_notes
    heard = voice_notes.take_heard()          # CUB-1: the first reply to a voice note says what was heard
    if heard:
        text = heard + "\n" + str(text or "")
    text = _scrub_outgoing(text)
    if not text:
        diagnostics.record("sendMessage", kind="empty_text")
        return False
    import message_diet
    if _AUTOMATIC_OUTPUT.get() and not message_diet.DELIVERING.get():
        return message_diet.dispatch(text, lambda value: send_text(token, chat_id, value, buttons, keyboard))
    import phone_easy
    params = {"chat_id": chat_id, "text": phone_easy.say(text)}
    if buttons:
        params["reply_markup"] = {"inline_keyboard": [[{"text": label, "callback_data": data} for label, data in row]
                                                      for row in buttons]}
    elif keyboard is not None:
        if keyboard == "remove" or (isinstance(keyboard, dict) and keyboard.get("remove_keyboard")):
            params["reply_markup"] = {"remove_keyboard": True}
        elif isinstance(keyboard, list):
            keyboard_rows = []
            for row in keyboard:
                if isinstance(row, list):
                    keyboard_rows.append([{"text": str(btn)} if not isinstance(btn, dict) else btn for btn in row])
                else:
                    keyboard_rows.append([{"text": str(row)}])
            params["reply_markup"] = {"keyboard": keyboard_rows, "resize_keyboard": True}
        elif isinstance(keyboard, dict):
            params["reply_markup"] = keyboard

    try:
        result = _call(token, "sendMessage", params)
        ok = isinstance(result, dict) and result.get("ok") is True
        receipt = _BUTTON_RECEIPT.get()
        if ok and receipt:
            import promise_check
            update_id, db_path, query_id, is_test = receipt
            changed = promise_check.button_answered(update_id, db_path)
            if changed and is_test:
                try:
                    import button_timing
                    button_timing.record(query_id, update_id, db_path)
                except Exception:
                    pass  # Reply delivery succeeded even if the clock is unavailable.
        if not ok and _BUTTON_RECEIPT.get():
            update_id, db_path, _, _ = _BUTTON_RECEIPT.get()
            import promise_check
            promise_check.button_failed(update_id, db_path)
        return ok
    except Exception:
        if _BUTTON_RECEIPT.get():
            import promise_check
            promise_check.button_failed(_BUTTON_RECEIPT.get()[0], _BUTTON_RECEIPT.get()[1])
        diagnostics.record("sendMessage", kind="unexpected")
        return False


def send_document(token, chat_id, path, caption=""):
    """Send a local document to chat_id using Telegram multipart upload."""
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return False
    filename = os.path.basename(path)
    fields = {"chat_id": str(chat_id)}
    if caption:
        scrubbed = _scrub_outgoing(caption)
        if scrubbed:
            fields["caption"] = scrubbed
    files = {"document": (filename, data)}
    try:
        res = _call_multipart(token, "sendDocument", fields, files)
        return isinstance(res, dict) and res.get("ok") is True
    except Exception:
        diagnostics.record("sendDocument", kind="unexpected")
        return False


def send_photo(token, chat_id, path, caption=""):
    """Send a local photo to chat_id using Telegram multipart upload."""
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return False
    filename = os.path.basename(path)
    fields = {"chat_id": str(chat_id)}
    if caption:
        scrubbed = _scrub_outgoing(caption)
        if scrubbed:
            fields["caption"] = scrubbed
    files = {"photo": (filename, data)}
    try:
        res = _call_multipart(token, "sendPhoto", fields, files)
        return isinstance(res, dict) and res.get("ok") is True
    except Exception:
        diagnostics.record("sendPhoto", kind="unexpected")
        return False


def send_media_group(token, chat_id, paths, caption=""):
    """Send a group of local photos/documents to chat_id using Telegram multipart upload."""
    valid_paths = [p for p in paths if os.path.isfile(p)]
    if not valid_paths or len(valid_paths) > 10:
        return False
    if len(valid_paths) == 1:
        # Telegram refuses an album of one ("wrong number of media in the album"): send the file on its own.
        # Happens when a plugin sends 11 pins as 10 + 1 (CCE-2, found by the day simulator).
        path = valid_paths[0]
        if os.path.splitext(path)[1].lower() in (".jpg", ".jpeg", ".png", ".webp"):
            return send_photo(token, chat_id, path, caption=caption)
        return send_document(token, chat_id, path, caption=caption)
    media = []
    files = {}
    for idx, path in enumerate(valid_paths):
        attach_name = f"attach_{idx}"
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            return False
        filename = os.path.basename(path)
        ext = os.path.splitext(filename)[1].lower()
        is_photo = ext in (".jpg", ".jpeg", ".png", ".webp")
        media_type = "photo" if is_photo else "document"
        item = {"type": media_type, "media": f"attach://{attach_name}"}
        if idx == 0 and caption:
            scrubbed = _scrub_outgoing(caption)
            if scrubbed:
                item["caption"] = scrubbed
        media.append(item)
        files[attach_name] = (filename, data)

    fields = {
        "chat_id": str(chat_id),
        "media": json.dumps(media)
    }
    try:
        res = _call_multipart(token, "sendMediaGroup", fields, files)
        return isinstance(res, dict) and res.get("ok") is True
    except Exception:
        diagnostics.record("sendMediaGroup", kind="unexpected")
        return False


def edit_text(token, chat_id, message_id, text, buttons=None):
    """Edit message plain text in place (e.g. 'Approved ✓' / 'Rejected: <reason>')."""
    text = _scrub_outgoing(text)
    if not text:
        return False
    params = {"chat_id": chat_id, "message_id": message_id, "text": text}
    if buttons:
        params["reply_markup"] = {"inline_keyboard": [[{"text": label, "callback_data": data} for label, data in row]
                                                      for row in buttons]}
    try:
        result = _call(token, "editMessageText", params)
        return isinstance(result, dict) and result.get("ok") is True
    except Exception:
        return False


def send_alert(token, chat_id, text, buttons=None, db_path=None, now=None):
    """Send a message the owner did not ask for (pipeline, auto-fix, plugin crash lines).

    The same error alert goes out at most once per UTC day; repeats are only counted for /errors.
    Replies to the owner's own commands never come here: those always get an answer."""
    import message_diet
    diagnostics.error_queued(text,db_path,now)
    return message_diet.dispatch(text, lambda value: send_text(token, chat_id, value, buttons), db_path, now)



def draft_buttons(approval_id):
    return [[("✅ Approve", f"a:{approval_id}"), ("❌ Reject", f"r:{approval_id}"), ("\U0001f441 View", f"v:{approval_id}")]]


def list_buttons(db_path=None):
    """One row of buttons for every waiting Draft (up to 10) under ONE list, not one message for each."""
    import auto_approve
    return [[(f"✅ #{it['id']}", f"a:{it['id']}"), (f"❌ #{it['id']}", f"r:{it['id']}"), (f"👁 #{it['id']}", f"v:{it['id']}")]
            for it in auto_approve.split_waiting(db_path)[0][:10]] or None


def reason_buttons(approval_id):
    items = [(label, f"y:{approval_id}:{key}") for key, label in REASON_LABELS.items()]
    return [items[:3], items[3:]]


ALLOWED_UPDATES = ["message", "edited_message", "callback_query", "my_chat_member"]   # text messages AND button presses
LAST_FETCH_ERROR = None   # short reason when Telegram could not be read (never contains the token)


def _error_reason(exc):
    code = getattr(exc, "code", None)
    if code == 401:
        return "401 (bot token not accepted)"
    if code == 409:
        return "409 (another program or a webhook is reading this bot)"
    return str(code) if code else type(exc).__name__


def fetch_updates(token, offset):
    """New updates. Always asks for text messages AND button presses: Telegram only stores the update
    types the bot last asked for, so a reader that asks for text only would make button presses vanish."""
    global LAST_FETCH_ERROR
    LAST_FETCH_ERROR = None
    params = {"timeout": 0, "limit": MAX_UPDATES, "allowed_updates": ALLOWED_UPDATES}
    if offset:
        params["offset"] = int(offset)
    try:
        data = _call(token, "getUpdates", params)
    except Exception as exc:
        LAST_FETCH_ERROR = _error_reason(exc)
        return []
    if not isinstance(data, dict):
        LAST_FETCH_ERROR = "API unavailable"
        return []
    if not data.get("ok"):
        code = data.get("error_code")
        LAST_FETCH_ERROR = str(code) if type(code) is int and 100 <= code <= 599 else "not ok"
        return []
    return data.get("result", [])


def acknowledge_update(token, update_id):
    """Confirm on Telegram before any reply or side effect; independent of the next git save.

    getUpdates also returns pending newer updates. Leave them unconfirmed for the normal poll.
    An uncertain acknowledgement suppresses processing; a crash can lose a reply, never replay it.
    """
    try:
        result = _call(token, "getUpdates", {"offset": update_id + 1, "timeout": 0,
                                           "limit": 1, "allowed_updates": ALLOWED_UPDATES})
        if isinstance(result, dict) and result.get("ok") is True:
            return
    except Exception:
        pass
    raise RuntimeError("Telegram acknowledgement failed; this update was not handled.")


def subscription_note(token):
    """Safe one-line note on what Telegram will deliver to this bot (no token, ids or text)."""
    try:
        info = _call(token, "getWebhookInfo", {}).get("result") or {}
    except Exception as exc:
        return f"subscription check failed: {_error_reason(exc)}"
    parts = ["webhook set: " + ("YES (blocks reading updates)" if info.get("url") else "no")]
    if info.get("allowed_updates") is not None:
        allowed = info.get("allowed_updates") or ["all"]
        parts.append("bot asks for: " + ", ".join(allowed))
        if "callback_query" not in allowed and allowed != ["all"]:
            parts.append("WARNING button presses are not delivered")
    return "; ".join(parts)


# ---- Office Requests Queue ---------------------------------------------------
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
    import uuid
    token = uuid.uuid4().hex[:12]
    now = time.time()
    record = {"intent": intent, "args": args, "ts": now}
    set_state(f"kd_confirm:{token}", json.dumps(record), db_path=db_path)
    action_desc = _format_risky_action_desc(intent, args)
    prompt_text = f"Confirm: {action_desc}? Yes/No"
    buttons = [[("Yes", f"kd:y:{token}"), ("No", f"kd:n:{token}")]]
    return prompt_text, buttons


def execute_confirmed_risky_action(intent, args, db_path=None):
    """Execute confirmed risky intent using the same code paths existing commands/buttons use."""
    args = args or {}
    if intent == "approve_draft":
        n = args.get("n")
        if n is None:
            return missing_number_text("approve", db_path)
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
            return missing_number_text("reject", db_path)
        reason = args.get("reason", "")
        reason_label = REASON_LABELS.get(reason.lower(), reason) if reason else ""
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


# ---- Plugin Loader -----------------------------------------------------------
_PLUGIN_IMPORT_ERRORS_LOGGED = set()


def discover_plugins(repo_root=None):
    """Discover tg_*.py plugin modules in repo root (sorted, errors logged once)."""
    import importlib
    import importlib.util
    import glob
    root = repo_root or os.path.dirname(os.path.abspath(__file__))
    pattern = os.path.join(root, "tg_*.py")
    plugin_files = sorted(glob.glob(pattern))
    plugins = []

    for ppath in plugin_files:
        mod_name = os.path.splitext(os.path.basename(ppath))[0]
        try:
            if root != os.path.dirname(os.path.abspath(__file__)):
                spec = importlib.util.spec_from_file_location(mod_name, ppath)
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                else:
                    raise ImportError(f"Cannot load spec from {ppath}")
            else:
                if mod_name in sys.modules:
                    mod = sys.modules[mod_name]
                else:
                    mod = importlib.import_module(mod_name)
            if hasattr(mod, "handle"):
                plugins.append(mod)
        except Exception as exc:
            if mod_name not in _PLUGIN_IMPORT_ERRORS_LOGGED:
                _PLUGIN_IMPORT_ERRORS_LOGGED.add(mod_name)
                print(f"Telegram plugin load error for {mod_name}: {type(exc).__name__}", file=sys.stderr)
            continue
    return plugins


def _reply(token, chat_id, text, buttons=None, keyboard=None):
    """An answer to the owner's own message: collected by phone_edge while one is open, sent at once otherwise."""
    import phone_edge
    if phone_edge.current() is not None:
        return phone_edge.current().text(text, buttons, keyboard)
    return _send_out(token, chat_id, text, buttons, keyboard)


def _send_or_keep(token, chat_id, text, buttons=None, keyboard=None, db_path=None):
    """Send an answer; what Telegram does not take waits for the next run (phone_outbox)."""
    if keyboard is not None:
        import phone_ask
        phone_ask.offer(keyboard, db_path)
    sent = _send_out(token, chat_id, text, buttons, keyboard)
    if sent is False:
        import phone_outbox
        phone_outbox.keep(text, buttons, db_path)
    return sent


def _send_out(token, chat_id, text, buttons=None, keyboard=None):
    if buttons:
        return _send_text_kw(token, chat_id, text, buttons)
    return _send_text_kw(token, chat_id, text, keyboard=keyboard)


def _office_just_changed(db_path=None, minutes=30):
    import sqlite3
    try:
        with guardrails.connect(db_path) as conn:
            row = conn.execute("SELECT MAX(ts) FROM office_requests").fetchone()
        then = datetime.datetime.fromisoformat(str(row[0]).replace("Z", "+00:00")) if row and row[0] else None
    except (sqlite3.Error, ValueError):
        return False
    if then is None:
        return False
    then = then if then.tzinfo else then.replace(tzinfo=datetime.timezone.utc)
    return datetime.datetime.now(datetime.timezone.utc) - then < datetime.timedelta(minutes=minutes)


def _sense(text, db_path=None):
    """What his own words mean: phone_ask.refer ("adi", "second di", "avunu"), then phone_reader."""
    import phone_ask
    import phone_reader
    try:
        found = phone_ask.refer(text, db_path)
        if found and found[0] == "do":
            return "ask", found[1]                    # the yes to a question that was already asked
        import phone_cannot
        other = None if found else phone_cannot.answer(text)
        if other:
            return "no", other                        # not his robot's business: said honestly, with who can
        return found or (None if phone_reader.theirs(text, db_path) else phone_reader.read(text))
    except Exception as exc:                          # a reader that breaks never costs him the answer of the older ones
        print(f"[telegram_inbox] phone reader skipped: {type(exc).__name__}")
        return None


def _answer_each(questions, token, chat_id, db_path=None):
    """One short line for each question; the commands are asked like he would ask them, their long answers stay away."""
    import phone_ask
    import phone_edge
    outer, lines = phone_edge.current(), []
    for number, (_words, command) in enumerate(questions, 1):
        kept = []
        phone_edge.begin(command, lambda text, buttons, keyboard: kept.append(text) or True, db_path)
        try:
            cmd, ids = parse_command(command)
            if cmd and cmd not in ("rules", "cubes", "buttontest"):
                kept.append(handle_command(cmd, ids, db_path))
            else:
                found, reply = call_plugins(command, token, chat_id, db_path=db_path)
                if found and isinstance(reply, dict) and reply.get("text"):
                    kept.append(reply["text"])
        finally:
            phone_edge.end()
            phone_edge._NOW.set(outer)
        lines.append(f"{number}. {phone_ask.short_line(kept)}")
    return "\n".join(lines + ["Next: " + questions[0][1]])


def _open_answer(words, token, chat_id, db_path=None, asked=None):
    """The answer to the message before is complete; collect the next one."""
    import phone_edge
    phone_edge.end()
    phone_edge.begin(words, lambda text, buttons, keyboard: _send_or_keep(token, chat_id, text, buttons, keyboard, db_path), db_path)
    phone_edge.current().asked = asked
    import phone_outbox
    phone_outbox.begin(asked[0] if asked else 0, words, db_path)


def _send_text_kw(token, chat_id, text, buttons=None, keyboard=None):
    """Helper that passes keyboard only if non-None, avoiding unexpected kwarg in mocked send_text."""
    if keyboard is not None:
        return send_text(token, chat_id, text, buttons=buttons, keyboard=keyboard)
    return send_text(token, chat_id, text, buttons=buttons)


def download_telegram_file_to_path(token: str, file_id: str, dest_path: str, max_bytes: int = 2 * 1024 * 1024) -> bool:
    """Download a file by file_id from Telegram Bot API and save it to dest_path.

    Returns True on success, False on error or if max_bytes exceeded.
    """
    try:
        import media_brain
        data, err = media_brain.download_telegram_file(token, file_id, max_bytes=max_bytes)
        if err or not data:
            return False
        if len(data) > max_bytes:
            return False
        dest_dir = os.path.dirname(dest_path)
        if dest_dir:
            os.makedirs(dest_dir, exist_ok=True)
        with open(dest_path, "wb") as f:
            f.write(data)
        return True
    except Exception:
        return False


def build_plugin_ctx(token, chat_id, db_path=None, now=None, message=None):
    """Build the standard plugin ctx dictionary."""
    if now is None:
        now_utc = datetime.datetime.now(datetime.timezone.utc)
    elif isinstance(now, datetime.datetime):
        now_utc = now if now.tzinfo is not None else now.replace(tzinfo=datetime.timezone.utc)
    else:
        now_utc = datetime.datetime.fromtimestamp(now, tz=datetime.timezone.utc)

    def _ctx_send_text(text, keyboard=None):
        return _reply(token, chat_id, text, keyboard=keyboard)

    def _ctx_download_file(file_id, dest_path, max_bytes=2 * 1024 * 1024):
        return download_telegram_file_to_path(token, file_id, dest_path, max_bytes=max_bytes)

    ctx = {
        "db_path": db_path,
        "chat_id": str(chat_id),
        "now": now_utc,
        "send_text": _ctx_send_text,
        "send_document": lambda path, caption="": send_document(token, chat_id, path, caption=caption),
        "send_photo": lambda path, caption="": send_photo(token, chat_id, path, caption=caption),
        "send_media_group": lambda paths, caption="": send_media_group(token, chat_id, paths, caption=caption),
        "download_file": _ctx_download_file,
        "state_get": lambda key, default=None: get_state(key, default=default, db_path=db_path),
        "state_set": lambda key, value: set_state(key, value, db_path=db_path),
    }
    # Every plugin must use the same configured product tree. In particular,
    # /ready must not fall through to real exported packs during an isolated run.
    import product_builder
    from pathlib import Path
    ctx['products_dir'] = os.environ.get('CHILLI_PRODUCTS_DIR') or str(product_builder.PRODUCTS_DIR)
    ctx['marketing_dir'] = os.environ.get('CHILLI_MARKETING_DIR') or str(Path(ctx['products_dir'])/'marketing')
    if message is not None:
        ctx["message"] = message
    return ctx


def _plugin_burst(text, note):
    """Keep the owner's final action last when a burst is answered once."""
    if not note: return text
    lines = text.splitlines()
    if len(lines)>1 and lines[-1].startswith('Next:'):
        lines[-2] += ' '+note.strip()
        value = '\n'.join(lines)
        from owner_private import OwnerPrivateText
        return OwnerPrivateText(value) if isinstance(text,OwnerPrivateText) else value
    return text+note


def call_plugins(text, token, chat_id, db_path=None, now=None, plugins=None, message=None):
    """Run loaded plugins on text in sorted order. Returns (handled: bool, reply_dict or None)."""
    import phone_edge
    full_registry = plugins is None
    if plugins is None:
        plugins = discover_plugins()
    if not plugins:
        return False, None

    # A plugin may set PRIORITY (default 0) to be asked before the others; the order is otherwise
    # unchanged. tg_launch uses it so "/launch N" shows the 7-day plan instead of the older
    # LAUNCH.md document of tg_files (still reachable as "launch checklist N").
    plugins = sorted(plugins, key=lambda plugin: -int(getattr(plugin, "PRIORITY", 0) or 0))

    ctx = build_plugin_ctx(token, chat_id, db_path=db_path, now=now, message=message)
    if os.environ.get('TELEGRAM_CHAT_ID', '').strip() == str(chat_id):
        import owner_talk
        import sales_question   # R1-C-1: "epati varaku enni sell chesavu" is a question, never /sell
        if sales_question.asks(text):
            return True, sales_question.reply(db_path, ctx['now'])
        import phone_ask
        hint = None if phone_ask.is_button(text, db_path) else owner_talk.action_hint(text)      # a button of the robot itself is no loose sentence
        if hint is not None:
            return True, hint
    # A "did not understand" suggestion (tg_menu) is only a fallback: a later plugin that really owns
    # the command (for example /ideas in tg_reports) must win.
    fallback = None
    crash_note = crash_side_note = None
    for plugin in plugins:
        try:
            phone_edge.by(getattr(plugin, '__name__', ''))
            res = plugin.handle(text, ctx)
        except (Exception, SystemExit) as exc:
            # One broken plugin must never stop the others or the inbox. The owner hears one short line,
            # the details go to the auto-fix log (plugin_crashes + doctor log), never to the chat.
            record_plugin_crash(plugin, text, exc, db_path=db_path)
            if crash_note is None:
                crash_note = plugin_crash_text(text, plugin)        # owner's own command
                crash_side_note = plugin_crash_text("", plugin)     # the crashed plugin's command
            continue
        if res is not None:
            if isinstance(res, str):
                res = {"text": res}
            elif not isinstance(res, dict):
                res = {"handled": True}
            reply_text = str(res.get("text", ""))
            # tg_menu's guesses ("ardam kaaledu ... try these", "Meeru '/ops' anukunnara?") are only a
            # fallback. Without the second check its typo guess for "Yes" hid the reply from tg_settings,
            # so a settings change could never be confirmed.
            if fallback is None and (reply_text.startswith("Meeru cheppindi ardam kaaledu")
                                     or (reply_text.startswith("Meeru '") and "anukunnara?" in reply_text)):
                fallback = res
                continue
            if crash_note:
                res = _with_crash_note(res, crash_side_note, ctx, token, chat_id, db_path)
            return True, res
    phone_edge.by('')              # nobody of them answered: what follows is the inbox itself or the AI
    if crash_note:     # the plugin that owned the text crashed: say so instead of a "did not understand" guess
        return True, {"text": crash_note}
    if str(text).strip().startswith('/'):
        import newer_code   # R1-G-1: a command added after this run started is not a typo
        if newer_code.has(text, db_path, ctx.get('now')):
            return True, {'text': newer_code.TEXT}
    if fallback is not None and 'anukunnara?' in str(fallback.get('text','')):
        return True, fallback  # A recognized command typo belongs to tg_menu.
    if full_registry and not str(text).strip().startswith("/") and not any(
            kind in (message or {}) for kind in ("photo", "document", "voice", "audio")):
        import owner_talk
        reply = owner_talk.answer(text, ctx)
        if reply is not None:
            from tg_menu import owner_reply_pages
            reply["text"] = "\n".join(owner_reply_pages(reply["text"])[0].splitlines()[:5])
            return True, reply
    if fallback is not None:
        return True, fallback
    return False, None


PLUGIN_CRASH_TABLE = "plugin_crashes"


def plugin_crash_text(text, plugin):
    """'/xyz lo problem vachindi, robot fix chestundi' with the owner's command (or the plugin's own command)."""
    first = str(text or "").strip().split(maxsplit=1)
    cmd = first[0].split("@")[0].lower() if first and first[0].startswith("/") else ""
    if not re.fullmatch(r"/[a-z0-9_]{1,32}", cmd):
        cmd = ""
        for entry in getattr(plugin, "COMMANDS", None) or []:
            if isinstance(entry, dict) and re.fullmatch(r"/[a-z0-9_]{1,32}", str(entry.get("cmd", ""))):
                cmd = entry["cmd"]
                break
    if not cmd:
        name = str(getattr(plugin, "__name__", "plugin")).split(".")[-1]
        cmd = "/" + (name[3:] if name.startswith("tg_") else name)
    return f"{cmd} lo problem vachindi, robot fix chestundi.\nNext: /status"


def _with_crash_note(res, note, ctx, token, chat_id, db_path):
    """Another plugin answered after a crash: its reply stays as it is; the crash line goes as its own short
    message, at most once a day (same-error rule)."""
    first_copy, _ = diagnostics.error_gate(note, db_path=db_path)
    if first_copy and ctx["send_text"](note):
        diagnostics.error_sent(note, db_path=db_path)
    return res


def record_plugin_crash(plugin, text, exc, db_path=None):
    """Write a plugin crash to the auto-fix log: table plugin_crashes (plugin, command, error type, scrubbed
    message, file:line) and the doctor log (/doctor -> 'Send to auto-fix'). Never raises."""
    import traceback
    name = str(getattr(plugin, "__name__", "unknown")).split(".")[-1][:60]
    words = str(text or "").strip().split(maxsplit=1)
    command = words[0][:40] if words and words[0].startswith("/") else "(text)"
    error_class = type(exc).__name__
    where = ""
    try:
        frames = traceback.extract_tb(exc.__traceback__)
        inside = [f for f in frames if os.path.basename(f.filename).startswith("tg_")] or frames
        if inside:
            where = f"{os.path.basename(inside[-1].filename)}:{inside[-1].lineno}"
    except Exception:
        pass
    try:
        import public_export
        import secret_guard
        message = secret_guard.scrub_text(str(exc))[:300]
    except Exception:
        message = "(hidden)"
    print(f"Plugin error in {name}: {message}", file=sys.stderr)
    print(f"Telegram plugin crash: {name}.handle ({error_class}) at {where or 'unknown'}", file=sys.stderr)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    try:
        conn = guardrails.connect(db_path)
        conn.execute(f"CREATE TABLE IF NOT EXISTS {PLUGIN_CRASH_TABLE} (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                     "ts TEXT, plugin TEXT, command TEXT, error_class TEXT, error_message TEXT, location TEXT, "
                     "status TEXT DEFAULT 'needs_autofix')")
        conn.execute(f"INSERT INTO {PLUGIN_CRASH_TABLE} (ts, plugin, command, error_class, error_message, location) "
                     "VALUES (?, ?, ?, ?, ?, ?)", (now, name, command, error_class, message, where))
        conn.execute(f"DELETE FROM {PLUGIN_CRASH_TABLE} WHERE id NOT IN "
                     f"(SELECT id FROM {PLUGIN_CRASH_TABLE} ORDER BY id DESC LIMIT 200)")
        conn.commit()
        conn.close()
    except Exception as err:
        print(f"Plugin crash not saved: {type(err).__name__}", file=sys.stderr)
    try:
        import doctor
        facts = doctor.collect_facts("telegram_plugin", f"{name}.handle {command}", f"{error_class}: {message}",
                                     last_5_actions=[f"owner sent {command}", f"crash at {where or 'unknown'}"],
                                     db_path=db_path)
        doctor.record_case(facts, "plugin_crash", f"{name} crashed on {command} at {where or 'unknown'}",
                           "send to auto-fix", "needs_autofix", db_path=db_path)
    except Exception as err:
        print(f"Plugin crash not in doctor log: {type(err).__name__}", file=sys.stderr)


def plugin_crashes(db_path=None, limit=20):
    """Last plugin crashes, newest first (for tests, /doctor helpers and the auto-fix prompt)."""
    try:
        conn = guardrails.connect(db_path)
        rows = conn.execute(f"SELECT ts, plugin, command, error_class, error_message, location, status "
                            f"FROM {PLUGIN_CRASH_TABLE} ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
        conn.close()
    except Exception:
        return []
    keys = ("ts", "plugin", "command", "error_class", "error_message", "location", "status")
    return [dict(zip(keys, row)) for row in rows]


def plugin_words(plugins=None):
    """Lower-case words and slash commands every loaded plugin declares in COMMANDS."""
    words = set()
    for plugin in (discover_plugins() if plugins is None else plugins):
        for entry in getattr(plugin, "COMMANDS", None) or []:
            if not isinstance(entry, dict):
                continue
            for word in [entry.get("cmd", "")] + list(entry.get("words") or []):
                word = " ".join(str(word).lower().split())
                if word:
                    words.add(word)
    return words


def plugin_can_answer(text, plugins=None):
    """True when the text looks like something a plugin answers (checked without running plugins)."""
    low = " ".join(str(text or "").lower().split()).rstrip("?.! ")
    if not low:
        return False
    if low.startswith("/"):
        return True
    try:
        for word in plugin_words(plugins):
            if low == word or low.startswith(word + " ") or low.endswith(" " + word):
                return True
        import talk_intents
        return talk_intents.detect(text) is not None
    except Exception:
        return False


# What the old owner_commands parser's safe intents run, as a command word (to compare with talk_intents).
_OWNER_INTENT_COMMAND = {"show_pack": "/pack", "list_drafts": "/list", "list_packs": "/packs",
                         "show_status": "/status", "what_happened_today": "daily", "daily_report": "daily",
                         "post_today": "/today", "post_done": "/posted"}
_MENU_FALLBACK = "Meeru cheppindi ardam kaaledu"


def plugins_first(text, owner_intent, plugins=None):
    """True when a plugin must see this plain text BEFORE the old owner_commands intent is used.

    owner_commands matches loosely ("pack 3 ..." is always show_pack, "... approve ..." is always
    approve_draft), so plugin sentences such as "pack 3 files pampu" or "auto approve status" never
    reached their plugin. Office wording (theme, rename room, undo ...) keeps its old meaning.
    """
    raw = str(text or "").strip()
    low = " ".join(raw.lower().split()).rstrip("?.! ")
    if not low or owner_intent == "unknown":
        return False                      # unknown text goes to the plugins anyway
    import sales_question
    if sales_question.asks(raw):
        return True                       # R1-C-1: answered with the real count in call_plugins
    if raw.startswith("/"):
        return True                       # a slash command that is not built in belongs to a plugin
    if owner_intent in OFFICE_INTENTS:
        # "quiet 22-8" / "quiet off" are robot settings (tg_settings), not the office "mute".
        try:
            import tg_settings
            return bool(tg_settings.parse_setting_request(raw))
        except Exception:
            return False
    try:
        # Exactly a word a plugin declares ("office status", "auto approve"). Today's-posts wording keeps
        # the built-in /today and /posted answers it always had.
        if low in plugin_words(plugins) and owner_intent not in ("post_today", "post_done"):
            return True
        import talk_intents
        found = talk_intents.detect(raw)
        if not found or not talk_intents.should_run(found) or found["confidence"] < 0.9:
            return False
        return found["command"].split()[0] != _OWNER_INTENT_COMMAND.get(owner_intent)
    except Exception:
        return False


# ---- command handling --------------------------------------------------------
_COMMANDS = "status|list|view|approve|reject|packs|pack|marketing|aftersale|pipeline|pause|resume|buttontest|rules|cubes|doctor|autofix_drill|help|start|today|posted|ab|week|errors"
# "/approve 4", "/approve" or "/approve@bot 4 5": anything after a real slash command is fine.
_SLASH_CMD = re.compile(rf"^/({_COMMANDS})(?:@\w+)?(?:\s+(.*))?$", re.IGNORECASE | re.DOTALL)
# Without a slash only the bare form counts: "approve 4", "approve 4, 5", "list". A normal sentence such as
# "Approve button edhuku work avadam ledhu?" is NOT a command.
_PLAIN_CMD = re.compile(rf"^({_COMMANDS})((?:[\s,#]+\d+)*)\s*$", re.IGNORECASE)


def parse_command(text):
    """Return (command, [ids]) or (None, []) for anything that is not a command."""
    text = (text or "").strip()
    m = _SLASH_CMD.match(text) or _PLAIN_CMD.match(text)
    if not m:
        return None, []
    cmd = m.group(1).lower()
    ids = [int(x) for x in re.findall(r"\d+", m.group(2) or "")][:20]
    return ("help" if cmd == "start" else cmd), ids


def parse_start_payload(text):
    """Decode an ``/start ap_<base64url-id>`` command, or return None if malformed.

    IDs remain text throughout encoding/decoding. Canonical unpadded base64url is
    required so alternate spellings cannot identify the same approval.
    """
    if not isinstance(text, str):
        return None
    match = re.fullmatch(r"/start(?:@\w+)?\s+([A-Za-z0-9_-]{1,64})", text.strip(), re.IGNORECASE)
    if not match:
        return None
    payload = match.group(1)
    if not payload.startswith("ap_") or len(payload) > 64:
        return None
    encoded = payload[3:]
    if not encoded or len(encoded) % 4 == 1:
        return None
    try:
        raw = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        approval_id = raw.decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return None
    if not approval_id or base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != encoded:
        return None
    return approval_id


@owner_card("/drafts pampandi; waiting Drafts chudandi.")
def draft_card(item, db_path=None):
    """Short alert text for one draft: title, Checker score, 3-line Council summary."""
    import checker
    import product_council

    lines = [f"#{item['id']} {owner_title(item)}"]

    # 3-line Product Council summary if available
    council_lines = product_council.get_council_card_lines(item["id"], db_path=db_path)
    if council_lines:
        lines.extend(council_lines)
    else:
        review = item.get("review") or ""
        score, reasons = checker.parse_review(review)
        if score is not None:
            lines.append(f"Checker: {score}/100")
            lines += [f"- {r[:60]}" for r in reasons[:2]]
        else:
            m = re.search(r"score (\d+)\s*/\s*100", review)
            if m:
                lines.append(f"Checker: {m.group(1)}/100")
                import qa_checklist
                reasons = qa_checklist.top_reasons_from_review(review)
                lines += [f"- {r[:60]}" for r in reasons[:2]]
            else:
                lines.append("Checker: not checked yet")
    return "\n".join(lines)


def _ensure_checked(items, db_path=None):
    import checker
    for it in items:
        rev = it.get("review") or ""
        if not rev:
            full_item = guardrails.get_approval(it["id"], db_path) or it
            if full_item.get("kind") == "scout_idea":
                continue
            payload = full_item.get("payload") or ""
            res = checker.check_draft(payload, it.get("title") or "", db_path=db_path)
            new_rev = checker.format_review(res["score"], res["reasons"], verdict=res.get("verdict", "pass"), fallback=res.get("fallback", False))
            guardrails.set_review(it["id"], new_rev, db_path)
            it["review"] = new_rev


def _score(review):
    m = re.search(r"(\d+)\s*/\s*100", review or "")
    return f" [{m.group(1)}/100]" if m else ""


def list_text(db_path=None):
    import auto_approve
    drafts, proposals = auto_approve.split_waiting(db_path)
    if not drafts and not proposals:
        return "No drafts waiting. ✅"
    lines = [f"{len(drafts)} draft(s) waiting:" if drafts else "No drafts waiting. ✅"]
    lines += [f"#{it['id']} {owner_title(it)}{_score(it.get('review'))}" for it in drafts[:15]]
    if len(drafts)>15: lines.append(f"Inka {len(drafts)-15} drafts: /drafts")
    if proposals:
        lines.append(f"Proposals waiting: {len(proposals)} (product drafts kaadu)")
        lines += [f"Proposal #{it['id']} {owner_title(it)}" for it in proposals[:5]]
    lines.append("Reply /view ID to read, /approve ID or /reject ID.")
    return '\n'.join(lines)


def view_text(approval_id, db_path=None):
    item = guardrails.get_approval(approval_id, db_path)
    if not item:
        return f"Draft #{approval_id} not found."
    review = item.get("review") or "no review yet"
    return (f"#{item['id']} [{item['status']}] {owner_title(item)}\nReview: {review}\n\n"
            f"{item.get('payload') or ''}")


def missing_number_text(cmd, db_path=None):
    """Shown when a command needs a draft number: list the REAL waiting drafts, not a made-up example."""
    items = guardrails.pending(db_path)
    if not items:
        return "No drafts are waiting right now."
    ids = [f"#{it['id']}" for it in items[:15]]
    more = f" and {len(items) - 15} more" if len(items) > 15 else ""
    return f"Waiting: {', '.join(ids)}{more}. Send /{cmd} {items[0]['id']}"


def decide_text(ids, approved, db_path=None):
    if not ids:
        return missing_number_text("approve" if approved else "reject", db_path)
    done, skipped = [], []
    for i in ids:
        (done if guardrails.decide(i, approved, db_path) else skipped).append(i)
    word = "Approved" if approved else "Rejected"
    out = []
    if done:
        out.append(f"{word}: " + ", ".join(f"#{i}" for i in done))
    if skipped:
        out.append("Not changed (not found or already decided): " + ", ".join(f"#{i}" for i in skipped))
    return "\n".join(out)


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
            state_ts = get_state("last_cloud_run_ts", None, db_path)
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


def _format_size(size_bytes: int) -> str:
    """Format file size into human readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def _find_ready_packs(products_dir=None):
    """Return all ready upload packs as sorted list of (num, title, path)."""
    import pathlib
    import product_builder
    base = pathlib.Path(products_dir or product_builder.PRODUCTS_DIR)
    packs = []
    if base.is_dir():
        search_dirs = []
        if (base / "upload").is_dir():
            search_dirs.append(base / "upload")
        search_dirs.append(base)
        seen = set()
        for sdir in search_dirs:
            try:
                entries = sorted(sdir.iterdir())
            except OSError:
                continue
            for p in entries:
                try:
                    if not p.is_dir() or p.name == "upload" or p.resolve() in seen:
                        continue
                    if (p / "product.zip").is_file() and (p / "listing.txt").is_file() and (p / "checklist.txt").is_file():
                        seen.add(p.resolve())
                        m = re.match(r"^(\d+)", p.name)
                        num = int(m.group(1)) if m else None
                        title = "Ready Pack"
                        try:
                            txt = (p / "listing.txt").read_text(encoding="utf-8", errors="replace")
                            m_title = re.search(r"^Title:\s*(.+)$", txt, re.MULTILINE)
                            if m_title:
                                title = m_title.group(1).strip()
                            else:
                                title = p.name
                        except Exception:
                            pass
                        packs.append((num, owner_title(p), p))
                except OSError:
                    continue
    packs.sort(key=lambda x: (x[0] if x[0] is not None else 999999, str(x[2])))
    return packs


def ready_packs_text(page=1, products_dir=None):
    """Format ready upload packs, 10 per page, with pagination hints."""
    import math
    packs = _find_ready_packs(products_dir=products_dir)
    if not packs:
        return "No ready upload packs found."

    total_packs = len(packs)
    page_size = 10
    total_pages = max(1, math.ceil(total_packs / page_size))

    try:
        page_num = int(page) if page is not None else 1
    except (ValueError, TypeError):
        page_num = 1
    if page_num < 1:
        page_num = 1
    if page_num > total_pages:
        page_num = total_pages

    start_idx = (page_num - 1) * page_size
    page_items = packs[start_idx:start_idx + page_size]

    lines = [f"Ready Upload Packs ({page_num}/{total_pages}):"]
    for num, title, _ in page_items:
        prefix = f"#{num}" if num is not None else "-"
        lines.append(f"{prefix} {title}")

    if page_num < total_pages:
        lines.append(f"\nSend /packs {page_num + 1} for next page.")
    return "\n".join(lines)


@owner_card("/post today pampandi; ready Posts techukondi.")
def today_posts_text(plan_path=None, products_dir=None, date=None):
    """Load or build the post plan and return today's post text <= 1200 chars."""
    import post_planner
    plan_file = plan_path or post_planner.PLAN_PATH
    prod_dir = products_dir or "exported_content/products"
    # CCH-4: the plan holds ready posts only (checked Pins / carousels); it is refreshed, never rebuilt from
    # plain pack images
    post_planner.refresh_ready_plan(prod_dir, plan_path=plan_file)
    plan = post_planner.load_plan(plan_file)
    return post_planner.today_text(plan, date=date)


@owner_card("/drafts pampandi; waiting Drafts chudandi.")
def today_product_text(db_path=None, now=None):
    """CCG-4: the product path under /today (last 24 h): drafts waiting, proposals, approved, built, needs fix."""
    try:
        import daily_report
        return "Product path (last 24h):\n" + "\n".join(daily_report.product_path_lines(db_path, now))
    except Exception as exc:   # the post plan must still show
        return f"Product path: chupinchalekapoyanu ({type(exc).__name__})"


@owner_card("/today pampandi; migilina Posts chudandi.")
def mark_post_done_text(n, plan_path=None, products_dir=None, date=None):
    """Mark post N as done, atomically save plan, and return confirmation + week summary."""
    import post_planner
    plan_file = plan_path or post_planner.PLAN_PATH
    plan = post_planner.load_plan(plan_file)      # CCH-4: never rebuilt here, so marks go to the real plan

    if n is None or n < 1:
        return "Please specify a valid post number: /posted <number> (e.g. /posted 1)"

    ok = post_planner.mark_posted(plan, date=date, n=n)
    if not ok:
        return f"Could not mark post {n} as done. Check /today for available posts."

    post_planner.save_plan(plan, plan_file)
    summary = post_planner.week_summary(plan, date=date)
    return f"Sare, post {n} done ✓\n{summary}"


def _find_pack_target(aid, products_dir=None):
    """Find the directory path of ready pack aid, or None."""
    import pathlib
    import product_builder
    base = pathlib.Path(products_dir or product_builder.PRODUCTS_DIR)
    if not base.is_dir():
        return None
    search_dirs = []
    if (base / "upload").is_dir():
        search_dirs.append(base / "upload")
    search_dirs.append(base)
    for sdir in search_dirs:
        try:
            entries = sorted(sdir.iterdir())
        except OSError:
            continue
        for p in entries:
            try:
                if not p.is_dir() or p.name == "upload":
                    continue
                if re.match(rf"^{aid}(?:-.*)?$", p.name):
                    if (p / "product.zip").is_file() and (p / "listing.txt").is_file() and (p / "checklist.txt").is_file():
                        return p
            except OSError:
                continue
    return None


def upload_pack_listing_text(aid, db_path=None, products_dir=None):
    target = _find_pack_target(aid, products_dir=products_dir)
    if target:
        try:
            raw = (target / "listing.txt").read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            return f"Could not read pack #{aid}: {exc}"
        try:
            import upload_pack
            upload_pack._check_money(raw, f"pack #{aid} listing")
        except ValueError:
            return f"Pack #{aid} contains a money amount; owner must set price."
        clean = []
        for line in raw.splitlines():
            if ".zip" in line.lower() or "/" in line or os.sep in line:
                continue
            clean.append(line)
        return _scrub_outgoing("\n".join(clean).strip())
    try:
        import product_pipeline
        return product_pipeline.pack_text(aid, db_path)
    except Exception:
        return f"No ready upload pack found for #{aid}."


def pack_detail_text(aid, db_path=None, products_dir=None, marketing_dir=None):
    """Return detailed pack information: files with sizes, deep QA verdict, marketing assets, and listing lint."""
    import pathlib
    target = _find_pack_target(aid, products_dir=products_dir)
    if not target:
        try:
            import product_pipeline
            pipe_text = product_pipeline.pack_text(aid, db_path)
            if "No approved upload pack" not in pipe_text and "not ready yet" not in pipe_text:
                return _scrub_outgoing(pipe_text)
        except Exception:
            pass
        return f"No ready upload pack found for #{aid}."

    # Validate no money amounts in listing.txt
    listing_path = target / "listing.txt"
    listing_raw = ""
    if listing_path.is_file():
        try:
            listing_raw = listing_path.read_text(encoding="utf-8", errors="replace")
            import upload_pack
            upload_pack._check_money(listing_raw, f"pack #{aid} listing")
        except ValueError:
            return f"Pack #{aid} contains a money amount; owner must set price."
        except Exception as exc:
            return f"Could not read pack #{aid}: {exc}"

    # Extract title
    title = f"Pack #{aid}"
    m_title = re.search(r"^Title:\s*(.+)$", listing_raw, re.MULTILINE)
    if m_title:
        title = m_title.group(1).strip()
    else:
        title = target.name

    lines = [f"Pack #{aid}: {owner_title(target)}\n"]

    # 1. Files (names + sizes)
    lines.append("Files:")
    file_items = []
    try:
        for f in sorted(target.iterdir()):
            if f.is_file():
                try:
                    size_str = _format_size(f.stat().st_size)
                    file_items.append(f"- {f.stem} ({f.suffix.lstrip('.') or 'file'}, {size_str})")
                except OSError:
                    file_items.append(f"- {f.stem} ({f.suffix.lstrip('.') or 'file'})")
    except OSError:
        pass
    if file_items:
        lines.extend(file_items)
    else:
        lines.append("- (no files found)")
    lines.append("")

    # 2. Deep QA verdict
    qa_verdict = "unknown"
    qa_score = None
    try:
        import product_qa_deep
        qa_res = product_qa_deep.check_folder(str(target))
        if isinstance(qa_res, dict):
            qa_verdict = qa_res.get("verdict", "unknown")
            qa_score = qa_res.get("score")
    except Exception:
        qa_verdict = "check skipped"

    if qa_score is not None:
        lines.append(f"Deep QA: {qa_verdict} (score: {qa_score})")
    else:
        lines.append(f"Deep QA: {qa_verdict}")

    # 3. Marketing files ready (carousel/pins/reel/blog yes-no)
    mkt_base = pathlib.Path(marketing_dir or "exported_content/marketing")
    pack_slug = target.name

    carousel_ready = False
    pins_ready = False
    reel_ready = False
    blog_ready = False

    candidate_mkt_dirs = []
    if mkt_base.is_dir():
        p_exact = mkt_base / pack_slug
        if p_exact.is_dir():
            candidate_mkt_dirs.append(p_exact)
        m_id = str(aid)
        for child in mkt_base.iterdir():
            if child.is_dir() and (child.name == m_id or child.name.startswith(f"{m_id}-")):
                if child not in candidate_mkt_dirs:
                    candidate_mkt_dirs.append(child)

    for cdir in candidate_mkt_dirs:
        car_dir = cdir / "carousel"
        if car_dir.is_dir() and any(car_dir.glob("*.png")):
            carousel_ready = True
        pins_dir = cdir / "pins"
        if pins_dir.is_dir() and (any(pins_dir.glob("*.png")) or (pins_dir / "pins.json").is_file()):
            pins_ready = True
        reel_dir = cdir / "reel"
        if reel_dir.is_dir() and (any(reel_dir.glob("*.png")) or (reel_dir / "reel.txt").is_file()):
            reel_ready = True
        if (cdir / "blog.md").is_file():
            blog_ready = True

    lines.append(
        f"Marketing: carousel={'yes' if carousel_ready else 'no'}, "
        f"pins={'yes' if pins_ready else 'no'}, "
        f"reel={'yes' if reel_ready else 'no'}, "
        f"blog={'yes' if blog_ready else 'no'}"
    )

    # 4. listing_lint result if listing_lint.py exists (import guarded)
    try:
        import listing_lint  # type: ignore
        lint_fn = getattr(listing_lint, "lint_listing", None)
        folder_fn = getattr(listing_lint, "lint_folder", None)
        if callable(lint_fn):
            lines.append(f"Listing lint: {lint_fn(str(target))}")
        elif callable(folder_fn):
            results, ok = folder_fn(str(target))
            fails = sum(1 for r in results if r[1] == "FAIL")
            warns = sum(1 for r in results if r[1] == "WARN")
            lines.append(f"Listing lint: {'pass' if ok else 'fail'} ({fails} fail, {warns} warn)")
        else:
            lines.append("Listing lint: available")
    except ImportError:
        pass
    except Exception as exc:
        lines.append(f"Listing lint: error ({type(exc).__name__})")

    details = "\n".join(lines).strip()
    # The owner copies the listing from here, so the full listing text always comes first.
    listing = upload_pack_listing_text(aid, db_path=db_path, products_dir=products_dir)
    room = 3500 - len(listing) - 2
    full_text = listing + ("\n\n" + details[:room] if room > 40 else "")
    return _scrub_outgoing(full_text[:3500])


def week_summary_text(db_path=None, plan_path=None, products_dir=None, date=None):
    """Format this week's counts in Tenglish style: drafts, packs ready, posts done, A/B leaders."""
    import datetime
    import post_planner
    import ab_results

    if date is None:
        ref_dt = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    elif isinstance(date, str):
        ref_dt = datetime.datetime.fromisoformat(date)
    elif isinstance(date, datetime.date) and not isinstance(date, datetime.datetime):
        ref_dt = datetime.datetime.combine(date, datetime.time.min)
    else:
        ref_dt = date

    start_of_week = (ref_dt - datetime.timedelta(days=ref_dt.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    since_iso = start_of_week.isoformat()

    conn = guardrails.connect(db_path)
    try:
        made = conn.execute("SELECT COUNT(*) FROM approvals WHERE ts >= ?", (since_iso,)).fetchone()[0]
        approved = conn.execute("SELECT COUNT(*) FROM approvals WHERE status = 'approved' AND decided_ts >= ?", (since_iso,)).fetchone()[0]
        rejected = conn.execute("SELECT COUNT(*) FROM approvals WHERE status = 'rejected' AND decided_ts >= ?", (since_iso,)).fetchone()[0]
    finally:
        conn.close()

    packs = _find_ready_packs(products_dir=products_dir)
    packs_count = len(packs)

    plan_file = plan_path or post_planner.PLAN_PATH
    prod_dir = products_dir or "exported_content/products"
    plan = post_planner.load_plan(plan_file, products_dir=prod_dir)
    posts_str = post_planner.week_summary(plan, date=(ref_dt.date() if isinstance(ref_dt, datetime.datetime) else ref_dt))

    leaders = ab_results.get_all_ab_leaders(db_path=db_path)
    if leaders:
        leader_lines = []
        for lead in leaders:
            leader_lines.append(f"  • Pack #{lead['pack']}: #{lead['title_num']} ({lead['title']}) — {lead['clicks']} clicks 👑")
        ab_section = "A/B Title Leaders:\n" + "\n".join(leader_lines)
    else:
        ab_section = "A/B Title Leaders: Inka clicks record avaledu."

    lines = [
        "🗓️ *Ee Vaaram Summary (This Week)*:\n",
        f"• *Drafts*: {made} made, {approved} approved, {rejected} rejected",
        f"• *Upload packs ready*: {packs_count} packs",
        f"• *Posts*: {posts_str}",
        f"\n{ab_section}\n",
        "Next steps kosam /packs or /today choodandi!",
    ]
    return _scrub_outgoing("\n".join(lines).strip())


# "/marketing 5", "pack 5 marketing" or Tenglish "marketing 5 chupinchu".
_MARKETING_PHRASE = re.compile(
    r"^\s*(?:/marketing\s+(\d{1,6})|pack\s+(\d{1,6})\s+marketing|marketing\s+(\d{1,6})\s+chupinchu)\s*[.!]?\s*$",
    re.IGNORECASE,
)


def parse_marketing_phrase(text):
    """Return the pack number for a /marketing request, or None if this is not one."""
    m = _MARKETING_PHRASE.match((text or "").strip())
    if not m:
        return None
    for group in m.groups():
        if group is not None:
            return int(group)
    return None


def _find_marketing_pack_dir(n, marketing_dir=None):
    """Marketing folder for pack n (exact or '<n>-' prefix names), or None."""
    import pathlib
    # Default: the shared marketing folder, then the private one marketing_auto fills for READY packs
    # (exported_content/products/marketing/<pack>/). Before, files made there were never found.
    bases = [marketing_dir] if marketing_dir else ["exported_content/marketing",
                                                   "exported_content/products/marketing"]
    for base in (pathlib.Path(item) for item in bases):
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            try:
                if child.is_dir() and (child.name == str(n) or child.name.startswith(f"{n}-")):
                    return child
            except OSError:
                continue
    return None


def _marketing_pin_titles(pack_dir):
    """The 5 A/B pin titles: pins.json first, then ab_titles.txt ('#'-lines skipped)."""
    titles = []
    pins_json = pack_dir / "pins" / "pins.json"
    if pins_json.is_file():
        try:
            data = json.loads(pins_json.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("title"):
                        t = str(item["title"]).strip()
                    elif isinstance(item, str) and item.strip():
                        t = item.strip()
                    else:
                        t = ""
                    if t and t not in titles:
                        titles.append(t)
        except (OSError, ValueError):
            pass
    if not titles:
        ab_file = pack_dir / "pins" / "ab_titles.txt"
        if ab_file.is_file():
            try:
                for line in ab_file.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.lstrip().startswith("#"):
                        continue
                    cleaned = re.sub(r"^\d+[\.\)]\s*", "", line).strip()
                    if cleaned and cleaned not in titles:
                        titles.append(cleaned)
            except OSError:
                pass
    return titles[:5]


def marketing_text(n=None, marketing_dir=None):
    """One message on what exists for pack n in exported_content/marketing/<pack>/ (owner only)."""
    if n is None:
        return "Send /marketing <pack number> (e.g. /marketing 5)."
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "Send /marketing <pack number> (e.g. /marketing 5)."

    pack_dir = _find_marketing_pack_dir(n, marketing_dir)
    if pack_dir is None:
        return f"Pack #{n} ki marketing files inka ledu. /pack {n} tho pack status chudandi."

    lines = [f"Marketing pack #{n}: {owner_title(pack_dir)}"]

    car_dir = pack_dir / "carousel"
    slides = list(car_dir.glob("slide-*.png")) if car_dir.is_dir() else []
    lines.append(f"Carousel: {len(slides)} slides")

    pins_dir = pack_dir / "pins"
    titles = _marketing_pin_titles(pack_dir)
    if pins_dir.is_dir() and (titles or list(pins_dir.glob("pin_*.png")) or (pins_dir / "pins.json").is_file()):
        if titles:
            count_line = f"Pins: {len(list(pins_dir.glob('pin_*.png'))) or len(titles)} (5 A/B titles):"
        else:
            count_line = f"Pins: {len(list(pins_dir.glob('pin_*.png')))}"
        lines.append(count_line)
        for i, t in enumerate(titles, 1):
            lines.append(f"  {i}. {owner_title(t)}")
    else:
        lines.append("Pins: 0")

    reel_dir = pack_dir / "reel"
    frames = list(reel_dir.glob("frame-*.png")) if reel_dir.is_dir() else []
    lines.append(f"Reel frames: {len(frames)}")

    blog_file = pack_dir / "blog.md"
    if blog_file.is_file():
        try:
            words = len(blog_file.read_text(encoding="utf-8", errors="replace").split())
        except OSError:
            words = 0
        lines.append(f"Blog: {words} words")
    else:
        lines.append("Blog: 0 words")

    lines.append(f"LAUNCH.md: {'yes' if (pack_dir / 'LAUNCH.md').is_file() else 'no'}")
    lines.append(f"seo_meta: {'yes' if (pack_dir / 'seo_meta.json').is_file() else 'no'}")
    lines.append(f"Mac lo folder: Marketing/{pack_dir.name}")

    return _scrub_outgoing("\n".join(lines))


@owner_card("/list pampandi; waiting Drafts chudandi.")
def handle_command(cmd, ids, db_path=None):
    if cmd == "status":
        return status_text(db_path)
    if cmd == "packs":
        page = ids[0] if ids else 1
        return ready_packs_text(page=page)
    if cmd == "pack":
        if not ids:
            return "Send /pack <number> to view pack details."
        import tg_listed
        return f"Pack #{ids[0]}: " + ("shop lo undi ✅" if tg_listed.get_listed(ids[0], db_path) else "inka shop lo ledu") + "\n" + pack_detail_text(ids[0], db_path)
    if cmd == "marketing":
        return marketing_text(ids[0] if ids else None)
    if cmd == "aftersale":
        import aftersale_drafts
        drafts = aftersale_drafts.list_drafts(db_path)
        if not drafts:
            return "After-sale drafts levu.\nNext: /status"
        lines = ["After-sale drafts (owner only, robot never emails buyers):"]
        for d in drafts[:10]:
            lines.append(f"#{d['id']} [{d['status']}] {d['title']}")
        lines.append(aftersale_drafts.weekly_summary(db_path))
        lines.append("Next: /view <id> or /approve <id>")
        return "\n".join(lines)
    if cmd == "list":
        return list_text(db_path)
    if cmd == "view":
        return view_text(ids[0], db_path) if ids else missing_number_text("view", db_path)
    if cmd == "approve":
        return decide_text(ids, True, db_path)
    if cmd == "reject":
        return decide_text(ids, False, db_path)
    if cmd == "pipeline":
        return pipeline_text(db_path)
    if cmd == "pause":
        guardrails.set_paused(True, db_path)
        import publisher; publisher.set_global_stop(True, db_path)
        return ("⏸ Paused. From the next run, no AI work and no new drafts. "
                "I will still answer here. Send /resume to start again.")
    if cmd == "resume":
        guardrails.set_paused(False, db_path)
        import publisher; publisher.set_global_stop(False, db_path)
        return "▶️ Resumed. Work starts again on the next run."
    if cmd == "buttontest":
        return "Button test:"
    if cmd == "rules":
        import improver_loop
        text, _ = improver_loop.format_rules_list(db_path)
        return text
    if cmd == "cubes":
        import robot_cubes
        return robot_cubes.pages(db_path)[0]
    if cmd == "doctor":
        import doctor
        import phone_trouble
        return phone_trouble.answer(doctor.format_last_cases(db_path=db_path), db_path)
    if cmd == "autofix_drill":
        import autofix
        res = autofix.run_drill()
        return f"Auto-fix drill: {res['verdict']}\n{res['summary']}"
    if cmd == "today":
        import selltest_today
        checklist = selltest_today.checklist(db_path)
        if checklist:
            return checklist
        return today_posts_text() + "\n\n" + today_product_text(db_path)
    if cmd == "posted":
        n = ids[0] if ids else None
        return mark_post_done_text(n)
    if cmd == "ab":
        import ab_results
        if len(ids) >= 3:
            return ab_results.parse_and_handle_ab(f"/ab {ids[0]} {ids[1]} {ids[2]}", db_path=db_path)
        elif len(ids) == 1:
            return ab_results.format_ab_table(str(ids[0]), db_path=db_path)
        else:
            return "A/B Title Tracking:\nUsage: /ab <pack> (to view) or /ab <pack> <title 1-5> <clicks> (to update)."
    if cmd == "week":
        return week_summary_text(db_path=db_path)
    if cmd == "errors":
        return diagnostics.errors_today_text(db_path)
    return HELP


_CALLBACK = re.compile(r"^(a|r|v):(\d{1,9})$|^y:(\d{1,9}):(.{1,30})$|^(t):ping$")
BUTTON_TEST_OK = "✅ Test button press robot ki vachindi. Edi marchaledu."
BUTTONTEST_PENDING = "buttontest_sent_at"
BUTTONTEST_PRESSED = "buttontest_pressed_at"


def handle_callback(token, owner_chat_id, data, db_path=None, message_id=None):
    """Handle one button press. Returns the reply text (already sent), or None if the data is unknown."""
    if data in ('Setup done bio', 'Setup done pins', 'Setup done bing', 'Setup done name', 'Setup skip name') or re.fullmatch(r'Setup rss \d{1,3}|Files done \d+ [a-f0-9]{12}', str(data or '')):
        handled, result = call_plugins(data, token, owner_chat_id, db_path=db_path)
        if handled and isinstance(result, dict) and result.get('text'):
            send_text(token, owner_chat_id, result['text'], keyboard=result.get('keyboard'))
            return result['text']
        return None
    if data == 'p:more':                      # phone_edge.PRESS: the rest of a long answer
        import phone_edge
        text, buttons = phone_edge.more(db_path) or ('Migilindi emi ledu; motham chupinchanu.\nNext: /today', None)
        send_text(token, owner_chat_id, text, buttons)
        return text
    if str(data or '').startswith('yes:'):    # phone_ask: his yes or no to a question that would change something
        import phone_ask
        if data == phone_ask.NO:
            phone_ask.forget_yes(db_path)
            text = 'Sari, emi marchaledu.\nNext: /today'
            send_text(token, owner_chat_id, text)
            return text
        wanted = phone_ask.take(data, db_path)
        if not wanted:
            text = 'Ee button time ayipoyindi; emi marchaledu. Malli adagandi.\nNext: /today'
            send_text(token, owner_chat_id, text)
            return text
        _process_updates(token, owner_chat_id, db_path, None, None, {'update_id': 0, 'message': {'chat': {'id': owner_chat_id}, 'text': wanted}})
        return wanted
    if str(data or '').startswith('pc:'):     # a page of an instant card that the alarm clock did not show itself
        import phone_card
        import phone_edge
        wanted = phone_card.pressed(data)
        if not wanted:
            return None
        found = phone_card._answer(wanted[0], db_path)
        text = found[0][min(wanted[1], len(found[0]) - 1)] if found else 'Ee card maarindi.\nNext: ' + wanted[0]
        send_text(token, owner_chat_id, text)
        return text
    if str(data or '').startswith('go:'):     # phone_family: a relative of the command he just read, like typing it
        import phone_family
        wanted = phone_family.pressed(data)
        if not wanted:
            return None
        _process_updates(token, owner_chat_id, db_path, None, None, {'update_id': 0, 'message': {'chat': {'id': owner_chat_id}, 'text': wanted}})
        return wanted
    if data == 'cb:diet:more':
        handled, result = call_plugins('/more',token,owner_chat_id,db_path=db_path)
        if isinstance(result,dict) and result.get('text'):
            send_text(token,owner_chat_id,result['text'],keyboard=result.get('keyboard'))
        return 'details pampanu.\nNext: /more chudandi.' if handled else None
    if data and (data.startswith("cb:cube:") or data.startswith("cube:")):
        # Old on/off buttons use the same guarded, logged command; deletion is retired.
        parts = data.removeprefix('cb:').split(':')
        if len(parts) == 3 and parts[1] in ('on', 'off'):
            handled, reply = call_plugins(f'/cube {parts[2]} {parts[1]}', token, owner_chat_id, db_path=db_path)
            if handled and isinstance(reply, dict) and reply.get('text'):
                send_text(token, owner_chat_id, reply['text'])
                return reply['text']
        return None
    if data and data.startswith("mb:"):
        import media_brain
        reply = media_brain.handle_callback(token, owner_chat_id, data, db_path)
        if reply is not None:
            return reply
    if data and (data.startswith("cb:tr:") or data.startswith("tr:")):
        import trend
        reply = trend.handle_callback(token, owner_chat_id, data, db_path)
        if reply is not None:
            return reply
    if data and data.startswith("mkt:"):
        import marketing_agency
        reply = marketing_agency.handle_callback(token, owner_chat_id, data, db_path)
        if reply is not None:
            return reply
    # chat_brain (AI) is imported only for its own "cb:" buttons: before, every button press imported it first,
    # so an AI-module import problem made Approve / Reject / View buttons crash and the press was lost.
    if data and data.startswith("cb:"):
        import chat_brain
        reply = chat_brain.handle_callback(token, owner_chat_id, data, db_path)
        if reply is not None:
            return reply
    if data and data.startswith("doc:"):
        import doctor
        reply = doctor.handle_callback(token, owner_chat_id, data, db_path)
        if reply is not None:
            return reply
    if data and data.startswith("af:"):
        import autofix
        if autofix.CALLBACK.fullmatch(data):
            reply = autofix.decide(data, get_state, set_state, db_path)
            send_text(token, owner_chat_id, autofix.run_failure.owner_text(reply))
            return reply
    if data and data.startswith("imp:"):
        import improver_loop
        match = re.fullmatch(r"imp:(a|r|off):(\d+)", data)
        if match:
            conn = improver_loop.connect(db_path)
            row = conn.execute("SELECT status, created_ts FROM learned_rules WHERE id=?", (int(match.group(2)),)).fetchone()
            conn.close()
            expected = "approved" if match.group(1) == "off" else "proposed"
            expired = False
            if row and match.group(1) != "off" and row[1]:
                try:
                    created = datetime.datetime.fromisoformat(str(row[1]).replace("Z", "+00:00"))
                    if created.tzinfo is None:
                        created = created.replace(tzinfo=datetime.timezone.utc)
                    expired = (datetime.datetime.now(datetime.timezone.utc) - created).total_seconds() >= 24 * 3600
                except (TypeError, ValueError):
                    pass
            if row is None or row[0] != expected or expired:
                send_text(token, owner_chat_id, UNKNOWN_BUTTON_TEXT)
                return UNKNOWN_BUTTON_TEXT
        imp_reply = improver_loop.handle_callback(data, db_path)
        if imp_reply is not None:
            send_text(token, owner_chat_id, imp_reply)
            return imp_reply
    if data and data.startswith("kd:"):
        parts = data.split(":", 2)
        if len(parts) == 3:
            choice, conf_token = parts[1], parts[2]
            state_key = f"kd_confirm:{conf_token}"
            raw_rec = get_state(state_key, None, db_path=db_path)
            if not raw_rec:
                reply = "Confirmation expired or not found."
                send_text(token, owner_chat_id, reply)
                return reply
            try:
                rec = json.loads(raw_rec)
            except Exception:
                rec = {}
            # Delete token to make it single-use
            set_state(state_key, "", db_path=db_path)
            now = time.time()
            created_ts = rec.get("ts", 0)
            if now - created_ts > CONFIRM_EXPIRY_SECONDS:
                reply = "Confirmation expired (exceeded 10 minutes)."
                send_text(token, owner_chat_id, reply)
                return reply
            if choice == "n":
                reply = f"Cancelled action '{rec.get('intent', 'action')}'."
                send_text(token, owner_chat_id, reply)
                return reply
            if choice == "y":
                reply = execute_confirmed_risky_action(rec.get("intent"), rec.get("args"), db_path=db_path)
                send_text(token, owner_chat_id, reply)
                return reply
    m = _CALLBACK.match(data or "")
    if not m:
        return None
    if m.group(5):   # the /buttontest button: only replies, changes nothing
        set_state(BUTTONTEST_PRESSED, datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                  db_path)
        send_text(token, owner_chat_id, BUTTON_TEST_OK)
        return BUTTON_TEST_OK
    if m.group(1):
        kind, approval_id = m.group(1), int(m.group(2))
        if not guardrails.get_approval(approval_id, db_path):
            send_text(token, owner_chat_id, UNKNOWN_BUTTON_TEXT)
            return UNKNOWN_BUTTON_TEXT
        if kind == "v":
            reply = view_text(approval_id, db_path)
            send_text(token, owner_chat_id, reply, draft_buttons(approval_id)
                      if (guardrails.get_approval(approval_id, db_path) or {}).get("status") == "pending" else None)
            return reply
        if kind == "a":
            appr = guardrails.get_approval(approval_id, db_path)
            if appr and appr.get("status") == "approved":
                reply = f"Approved ✓ #{approval_id} (mundee approve ayyindi)"
                send_text(token, owner_chat_id, reply)
                return reply
            changed = guardrails.decide(approval_id, True, db_path)
            if changed:
                reply = f"Approved ✓ #{approval_id}\nNext: /today pampandi; Pack build status chudandi."
                if message_id:
                    edit_text(token, owner_chat_id, message_id, reply)
                send_text(token, owner_chat_id, reply)
            else:
                reply = f"Not changed (not found or already decided): #{approval_id}"
                send_text(token, owner_chat_id, reply)
            return reply
        # Reject button pressed
        appr = guardrails.get_approval(approval_id, db_path)
        if appr and appr.get("status") == "rejected":
            reason = appr.get("reason")
            reply = (f"Rejected: {reason}" if reason else "Rejected") + f" #{approval_id} (mundee reject ayyindi)"
            send_text(token, owner_chat_id, reply)
            return reply
        changed = guardrails.decide(approval_id, False, db_path)
        if changed:
            reply = f"Rejected: #{approval_id}. Why? Pick a reason so the agents can learn:"
            if message_id:
                edit_text(token, owner_chat_id, message_id, reply, reason_buttons(approval_id))
            send_text(token, owner_chat_id, reply, reason_buttons(approval_id))
        else:
            reply = f"Not changed (not found or already decided): #{approval_id}"
            send_text(token, owner_chat_id, reply)
        return reply
    approval_id, raw_reason = int(m.group(3)), m.group(4).strip()
    reason_label = REASON_LABELS.get(raw_reason.lower(), raw_reason)
    # Check if reason is already set in DB
    conn = guardrails.connect(db_path)
    cur_reason_row = conn.execute("SELECT reason FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    conn.close()
    if cur_reason_row is None:
        send_text(token, owner_chat_id, UNKNOWN_BUTTON_TEXT)
        return UNKNOWN_BUTTON_TEXT
    if cur_reason_row[0]:
        reply = f"Rejected: {cur_reason_row[0]} #{approval_id} (reason mundee save ayyindi)"
        send_text(token, owner_chat_id, reply)
        return reply

    if guardrails.set_reason(approval_id, reason_label, db_path) or guardrails.set_reason(approval_id, raw_reason, db_path):
        reply = f"Rejected: {reason_label}"
        if message_id:
            edit_text(token, owner_chat_id, message_id, reply)
        send_text(token, owner_chat_id, reply)
    else:
        reply = f"Could not save that reason for #{approval_id}."
        send_text(token, owner_chat_id, reply)
    return reply


UNKNOWN_BUTTON_TEXT = "Ee button paatadi. Next: /drafts"


def callback_chat_id(cb):
    """Chat of a button press. Normally callback_query.message.chat.id; when Telegram leaves the message out
    (very old or inaccessible messages) the presser's id is used, which IS the chat id of a private chat."""
    chat = ((cb.get("message") or {}).get("chat") or {}).get("id")
    if chat is None or str(chat).strip() == "":
        chat = (cb.get("from") or {}).get("id")
    return "" if chat is None else str(chat).strip()


def button_failed_text(data):
    """Short Tenglish line when a button press crashed (no error details, only the draft number)."""
    m = re.match(r"^(a|r):(\d{1,9})$", data or "")
    if m:
        cmd = "/approve" if m.group(1) == "a" else "/reject"
        return f"Button pani cheyaledu, robot fix chestundi. Ippudu {cmd} {m.group(2)} ani type cheyandi."
    return "Button pani cheyaledu, robot fix chestundi. /approve N leda /reject N type cheyandi."


def check_bot_identity(me, db_path=None):
    """Forget the saved update offset when the bot itself changed (new bot made with BotFather).

    Update numbers belong to one bot. An offset saved for an older bot can be far above the new bot's numbers:
    getUpdates with that offset CONFIRMS (deletes) every waiting update, so all messages and button presses
    vanished without a trace. Only the numeric bot id is stored, never the token."""
    bot_id = (me or {}).get("id") if isinstance(me, dict) else None
    if type(bot_id) is not int:
        return False
    saved = get_state("bot_id", None, db_path)
    changed = bool(saved) and saved != str(bot_id)
    if changed:
        set_state("update_offset", "", db_path)
        set_state("worker_update_receipts", "[]", db_path)
        print("Telegram: the bot changed, so the old update offset was cleared.")
    if saved != str(bot_id):
        set_state("bot_id", str(bot_id), db_path)
    return changed


def _allowed_text(info):
    allowed = (info or {}).get("allowed_updates") if isinstance(info, dict) else None
    if allowed is None:
        return "default (anni types, buttons kuda)", True
    if not isinstance(allowed, list) or not allowed:
        return "default (anni types, buttons kuda)", True
    names = ", ".join(str(x) for x in allowed if isinstance(x, str))
    return names, "callback_query" in allowed


def buttontest_report(token, chat_id, info, stats, db_path=None, now=None):
    """On the run AFTER /buttontest, tell the owner in Tenglish exactly what happened. Returns the text or None."""
    sent_at = get_state(BUTTONTEST_PENDING, "", db_path)
    if not sent_at or stats.get("buttontest_sent"):
        return None                         # nothing asked, or asked in this very run: report next run
    pressed_at = get_state(BUTTONTEST_PRESSED, "", db_path)
    pressed = bool(pressed_at) and pressed_at >= sent_at
    webhook_set = bool((info or {}).get("url")) if isinstance(info, dict) else False
    allowed, buttons_allowed = _allowed_text(info)
    lines = ["\U0001f50e Button test report:",
             "• Button press: " + ("VACHINDI ✅ (robot ki cherindi)" if pressed
                                   else "RAALEDU ❌ (test button press robot ki cheraledu)"),
             "• Webhook: " + ("SET ayyi undi ❌ (polling ni block chestundi)" if webhook_set else "ledu ✅"),
             "• allowed_updates: " + allowed + (" ✅" if buttons_allowed else " ❌ callback_query ledu, buttons raavu"),
             f"• Ee run lo: updates={stats.get('received', 0)} buttons={stats.get('button', 0)}"]
    if not pressed:
        lines.append("Test button press chesara? Press chesi 1-2 min aagandi, taruvata /buttontest malli pampandi.")
        if webhook_set:
            lines.append("Webhook teeseyali (robot-fix-runbook lo deleteWebhook step).")
        elif not buttons_allowed:
            lines.append("Vere program ee bot token tho getUpdates chestondi (callback_query lekunda): adi aapandi.")
        else:
            lines.append("Press chesina buttons raakapothe: vere program (Mac / app) ee bot token vaadutondemo chudandi.")
    lines.append("Fallback eppudu pani chestundi: /approve N leda /reject N.")
    from owner_words import card
    text = card("\n".join(lines))
    if send_text(token, chat_id, text):
        set_state(BUTTONTEST_PENDING, "", db_path)
    return text


def log_button(db_path=None):
    """Remember WHEN a button press from the owner chat arrived (time only), for the daily report."""
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    conn = _state_conn(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS button_log (ts TEXT)")
    conn.execute("INSERT INTO button_log (ts) VALUES (?)", (now.isoformat(timespec="seconds"),))
    conn.execute("DELETE FROM button_log WHERE ts < ?", ((now - datetime.timedelta(days=30)).isoformat(),))
    conn.commit()
    conn.close()


def new_stats():
    return {"text": 0, "button": 0, "other": 0, "handled": 0, "received": 0, "commands": 0,
            "buttons_too_old": 0, "first_button_age_min": 0, "_first_button_seen": False,
            "skipped": {"not owner chat": 0, "not a command": 0, "unknown button": 0}}


def _help_page():
    """V5-F: ten everyday commands, each with one spoken sentence, and the topics; the old list if that part is missing."""
    try:
        import today_menu
        return today_menu.first_page()["text"]
    except Exception:
        return HELP


def _daily_card(db_path=None):
    """V5: once the shop sells, /today is the owner's own next step (tg_today); before that it stays the posts of the day."""
    try:
        import tg_today
        return tg_today.takes_today(db_path)
    except Exception:
        return False


def _link_belongs_to_command(message_text, db_path=None):
    """True when a message with a link is a slash command or a /listed sentence (handled by plugins)."""
    text = (message_text or "").strip()
    if text.startswith("/"):
        return True
    try:
        import tg_today
        if tg_today.waits_for_link(text, db_path):
            return True                       # V5: the open step of the daily card asked for this address
    except Exception:
        pass
    try:
        import channel_check
        if channel_check.parse_name(text):
            return True                       # T5-A-1: a t.me channel link alone connects the buyer channel
        import tg_listed
        return tg_listed.parse(text) is not None
    except Exception:
        return False


def _send_owner_media(token, chat_id, text, buttons=None):
    from tg_menu import owner_reply_pages
    pages = owner_reply_pages('Media vachindi; ee details chudandi.\n'+text,
                              '/today pampandi; ee roju pani chudandi.')
    for i,page in enumerate(pages):
        _reply(token,chat_id,page,buttons if i==len(pages)-1 else None)


def claim_owner_edit(message, db_path=None):
    """Deduplicate owner edits across runs without keeping their private text."""
    mid, stamp = message.get('message_id'), message.get('edit_date')
    if type(mid) is not int or type(stamp) is not int or stamp <= 0:
        return False
    with guardrails.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("SELECT value FROM control WHERE key='telegram_owner_edits'").fetchone()
        try:
            seen = json.loads(row[0]) if row else {}
        except (ValueError, TypeError):
            seen = {}
        if seen.get(str(mid), 0) >= stamp:
            return False
        seen[str(mid)] = stamp
        seen = dict(sorted(seen.items(), key=lambda item:item[1])[-256:])
        conn.execute("INSERT OR REPLACE INTO control(key,value) VALUES('telegram_owner_edits',?)", (json.dumps(seen),))
    return True


def process_updates(token, owner_chat_id, db_path=None, stats=None, worker_updates=None, _worker_update=None):
    """Handle new commands and button presses; every answer leaves as one short card (phone_edge)."""
    import phone_edge
    back = _RETURN_CARD.set([])
    if _worker_update is None:                    # the start of a run: what an earlier run could not finish comes first
        _finish_earlier(token, owner_chat_id, db_path)
    try:
        return _process_updates(token, owner_chat_id, db_path, stats, worker_updates, _worker_update)
    finally:
        phone_edge.end()
        for text in _RETURN_CARD.get()[:1]:       # he is back after silent days: first his answer, then the one card
            send_text(token, owner_chat_id, text)
        _RETURN_CARD.reset(back)


_RETURN_CARD = contextvars.ContextVar("return_card", default=None)


def _finish_earlier(token, owner_chat_id, db_path=None):
    import phone_outbox
    try:
        phone_outbox.flush(lambda text, buttons: _send_out(token, owner_chat_id, text, buttons), db_path)
        left = phone_outbox.broken(db_path)
        if left and left[0] == "tell" and not _send_text_kw(token, owner_chat_id, left[1]):
            phone_outbox.keep(left[1], None, db_path)
        elif left and left[0] == "ask":
            _process_updates(token, owner_chat_id, db_path, None, None, {"update_id": 0, "message": {"chat": {"id": owner_chat_id}, "text": left[1]}})
    except Exception as exc:                      # the messages of now are more important than those of before
        print(f"[telegram_inbox] earlier answers skipped: {type(exc).__name__}")


def _he_is_here(db_path=None):
    """A message or a button of the owner: the sign that he is there (away_mode)."""
    try:
        import away_mode
        text = away_mode.seen(db_path)
        if text and _RETURN_CARD.get() is not None:
            _RETURN_CARD.get().append(text)
    except Exception as exc:
        print(f"[telegram_inbox] away sign skipped: {type(exc).__name__}")


def _process_updates(token, owner_chat_id, db_path=None, stats=None, worker_updates=None, _worker_update=None):
    """Handle new commands and button presses from the owner chat. Returns number handled.

    stats (optional dict from new_stats()) is filled with counts only: never ids, tokens or text.
    """
    import auto_approve
    import phone_edge
    if worker_updates is not None:
        import webhook_inbox
        stats = stats if stats is not None else new_stats()
        saved = webhook_inbox.receipts(db_path)
        handled = 0
        for row in worker_updates:
            update = row['update']
            uid = update.get('update_id')
            if type(uid) is not int or uid in saved:
                continue
            # Cached replies can suppress only their read-only command, never an action.
            message = update.get('message') or {}
            if row.get('instant_answered') is True and type(row.get('instant_at')) in (int, float):
                import phone_times
                phone_times.record(uid, message.get('date'), db_path, row['instant_at'] / 1000, True)
            if not webhook_inbox.was_answered(row):
                handled += process_updates(token,owner_chat_id,db_path,stats,_worker_update=update)
            saved.append(uid)
            webhook_inbox.save_receipts(saved,db_path)
        stats['received'] = len(worker_updates)
        stats['handled'] = handled
        return handled
    global LAST_FETCH_ERROR
    stats = stats if stats is not None else new_stats()
    offset = get_state("update_offset", None, db_path) if _worker_update is None else None
    LAST_FETCH_ERROR = None
    updates = fetch_updates(token, offset) if _worker_update is None else [_worker_update]
    stats["received"] = len(updates)
    if LAST_FETCH_ERROR:
        raise RuntimeError("Telegram updates could not be read; inbox stopped before replies.")
    handled = 0
    valid = [upd for upd in updates if type(upd.get("update_id")) is int]
    next_offset = int(offset) if offset else None

    # Pre-count occurrences of each message key for owner messages in this batch
    def _message_key(m_text):
        import phone_ask
        import phone_words
        meant = None if phone_ask.is_button(m_text, db_path) else phone_words.route(m_text)
        m_text = meant if isinstance(meant, str) else m_text
        app_id = parse_start_payload(m_text)
        if app_id is not None:
            return ("start_payload", app_id)
        c, c_ids = parse_command(m_text)
        if not c:
            u = re.findall(r"https?://[^\s]+", m_text)
            if u:
                return ("url", u[0])
            if re.match(r"^\s*(?:ee\s*vaaram|eevaaram|this\s*week)\s*$", m_text or "", re.IGNORECASE):
                return ("week_cmd",)
            m_n = parse_marketing_phrase(m_text)
            if m_n is not None:
                return ("marketing_cmd", m_n)
            import ab_results
            if ab_results.parse_and_handle_ab(m_text, db_path=db_path) is not None:
                return ("ab_cmd", m_text.strip().lower())
            import owner_commands
            cmd_info = owner_commands.parse(m_text)
            intent = cmd_info.get("intent", "unknown")
            if intent != "unknown" and not plugins_first(m_text, intent):
                return ("owner_cmd", intent, json.dumps(cmd_info.get("args") or {}, sort_keys=True))
            # Text a plugin can answer is keyed by the text itself: with one shared key, two DIFFERENT
            # plugin commands sent close together ("/ideas" then "/keywords") counted as duplicates and
            # only the first was answered. Chatter nobody understands still shares one key (one hint).
            if plugin_can_answer(m_text):
                return ("text", " ".join((m_text or "").lower().split()))
            return ("unknown_text",)
        return ("command", c, tuple(c_ids))

    key_counts = {}
    for upd in sorted(valid, key=lambda item: item["update_id"]):
        u_id = upd["update_id"]
        if next_offset is not None and u_id < next_offset:
            continue
        msg_candidate = upd.get("edited_message") or upd.get("message")
        if not msg_candidate or "text" not in msg_candidate:
            continue
        if str((msg_candidate.get("chat") or {}).get("id", "")) != str(owner_chat_id):
            continue
        m_k = (("edit", msg_candidate.get("message_id"), msg_candidate.get("edit_date"))
               if "edited_message" in upd else _message_key(msg_candidate.get("text", "")))
        key_counts[m_k] = key_counts.get(m_k, 0) + 1

    seen_message_keys = set()

    for upd in sorted(valid, key=lambda item: item["update_id"]):
        update_id = upd["update_id"]
        if next_offset is not None and update_id < next_offset:
            continue
        phone_edge.end()          # the answer before is out; only then is the next message marked as read (a run may die here)
        if _worker_update is None:
            acknowledge_update(token, update_id)
            set_state("update_offset", update_id + 1, db_path)
        next_offset = update_id + 1
        if 'my_chat_member' in upd:
            import channel_connect
            note = channel_connect.receive(upd, owner_chat_id, db_path)
            if note:
                _reply(token, owner_chat_id, note)
                handled += 1
            continue
        cb = upd.get("callback_query")
        if cb:
            stats["button"] += 1
            # Same rule as typed commands: the press must come from the owner chat. (Before, the presser's
            # personal id also had to equal the chat id, which is never true in a group chat.)
            if callback_chat_id(cb) != str(owner_chat_id).strip():
                stats["skipped"]["not owner chat"] += 1
                continue
            if not stats.get("_first_button_seen"):
                sent_at = (cb.get("message") or {}).get("date")
                if type(sent_at) is int:
                    stats["first_button_age_min"] = max(0, int((time.time() - sent_at) // 60))
                stats["_first_button_seen"] = True
            log_button(db_path)
            _he_is_here(db_path)
            import promise_check
            promise_check.button_received(update_id, db_path)
            # Always answer the press (stops the spinning clock on the owner's button). Telegram refuses
            # answers older than a few minutes; that is harmless, the reply message below still goes out.
            try:
                receipt = _call(token, "answerCallbackQuery", {"callback_query_id": cb.get("id"),
                                                               "text": "Robot ki vachindi ✓"})
                if isinstance(receipt, dict) and receipt.get("callback_too_old"):
                    stats["buttons_too_old"] = stats.get("buttons_too_old", 0) + 1
            except Exception:
                pass
            msg_id = (cb.get("message") or {}).get("message_id")
            data = cb.get("data") if isinstance(cb.get("data"), str) else ""
            receipt_context = _BUTTON_RECEIPT.set((update_id, db_path, cb.get("id"), data == "t:ping"))
            try:
                _open_answer(data, token, owner_chat_id, db_path)
                reply = handle_callback(token, owner_chat_id, data, db_path, message_id=msg_id)
                phone_edge.end()
            except Exception as exc:
                # The update is already confirmed on Telegram: a crash here used to stop the whole inbox and
                # the press was lost without a word. Now the owner hears it and the other updates still run.
                print(f"Button handling failed: {type(exc).__name__}", file=sys.stderr)
                _reply(token, owner_chat_id, button_failed_text(data))
                handled += 1
                continue
            finally:
                _BUTTON_RECEIPT.reset(receipt_context)
            if reply is not None:
                handled += 1
            else:
                stats["skipped"]["unknown button"] += 1
                if _reply(token, owner_chat_id, UNKNOWN_BUTTON_TEXT):
                    promise_check.button_answered(update_id, db_path)
            continue
        msg = upd.get("edited_message") or upd.get("message")
        if not msg:
            stats["other"] += 1
            continue

        # T5-A-1: a channel post forwarded by the owner connects the buyer channel (channel_check asks Telegram).
        if ("edited_message" not in upd and (msg.get("forward_origin") or msg.get("forward_from_chat"))
                and str((msg.get("chat") or {}).get("id", "")) == str(owner_chat_id)):
            try:
                import channel_check
                note = channel_check.forwarded(msg, token, db_path)
            except Exception as exc:      # this extra never stops the other messages
                print(f"[telegram_inbox] forwarded channel post not checked: {type(exc).__name__}")
                note = ""
            if note:
                stats["text"] += 1
                _reply(token, owner_chat_id, note)
                handled += 1
                continue

        if "text" in msg or "photo" in msg or "voice" in msg or "audio" in msg or "document" in msg:
            stats["text"] += 1
        else:
            stats["other"] += 1
            continue

        chat_id = str((msg.get("chat") or {}).get("id", ""))
        if chat_id != str(owner_chat_id):
            stats["skipped"]["not owner chat"] += 1
            continue  # ignore everyone except the owner
        _he_is_here(db_path)

        if "edited_message" in upd and not claim_owner_edit(msg, db_path):
            stats["skipped"]["duplicate edit"] = stats["skipped"].get("duplicate edit", 0) + 1
            continue

        _open_answer(msg.get("text", ""), token, owner_chat_id, db_path, (update_id, msg.get("date")) if "message" in upd else None)
        if "text" in msg and phone_edge.ASK.fullmatch(msg["text"].strip()):
            waiting = phone_edge.more(db_path)
            if waiting:                       # the rest of the last long answer
                send_text(token, owner_chat_id, waiting[0], waiting[1])
                handled += 1
                continue

        import media_brain
        caption = msg.get("caption", "")

        if "photo" in msg:
            plugin_handled, plugin_res = call_plugins(caption, token, owner_chat_id, db_path=db_path, message=msg)
            if plugin_handled:
                if isinstance(plugin_res, dict) and plugin_res.get("text"):
                    _reply(token, owner_chat_id, plugin_res["text"], keyboard=plugin_res.get("keyboard"))
                handled += 1
                continue
            reply_text, buttons, _ = media_brain.process_photo(token, msg["photo"], caption=caption, db_path=db_path)
            _send_owner_media(token, owner_chat_id, reply_text, buttons)
            handled += 1
            continue

        if "voice" in msg or "audio" in msg:
            # CUB-1: a voice note is handled exactly like the same typed message ("Nenu vinnadi: ..." first).
            # P4-A-1: Whisper first, AI router (Gemini audio) fallback; the text is saved in the Media Inbox.
            import voice_command
            voice_command.handle(token, owner_chat_id, upd, msg, db_path=db_path, stats=stats)
            handled += 1
            continue

        if "document" in msg:
            plugin_handled, plugin_res = call_plugins(caption, token, owner_chat_id, db_path=db_path, message=msg)
            if plugin_handled:
                if isinstance(plugin_res, dict) and plugin_res.get("text"):
                    _reply(token, owner_chat_id, plugin_res["text"], keyboard=plugin_res.get("keyboard"))
                handled += 1
                continue
            reply_text, buttons, _ = media_brain.process_document(token, msg["document"], db_path=db_path)
            _send_owner_media(token, owner_chat_id, reply_text, buttons)
            handled += 1
            continue

        message_text = msg.get("text", "")
        import phone_words
        import phone_ask
        office = False
        owed = phone_ask.owed(message_text, db_path)
        if owed and owed[0] == "no":
            _reply(token, owner_chat_id, owed[1])
            handled += 1
            continue
        pressed = not owed and phone_ask.is_button(message_text, db_path)
        meant = owed[1] if owed else None if pressed else phone_words.route(message_text)      # a word from the help brings its own command, before any guess
        if isinstance(meant, str):
            message_text = meant
            phone_edge.current().words = meant
        elif isinstance(meant, dict) and meant["text"].endswith("/undo") and _office_just_changed(db_path):
            meant = None                             # "undo" right after an Office change means that change
            office = True
        m_key = (("edit", msg.get("message_id"), msg.get("edit_date"))
                 if "edited_message" in upd else _message_key(message_text))
        is_duplicate = m_key in seen_message_keys
        seen_message_keys.add(m_key)
        total_k_count = key_counts.get(m_key, 1)
        burst_note = f"\n\n(answered {total_k_count} messages)" if total_k_count > 1 else ""
        if is_duplicate:
            # Plugins can send files or pagination before returning. Skip the
            # second execution itself, rather than only suppressing its final text.
            handled += 1
            continue

        if meant is None and not office and not pressed and message_text == msg.get("text", "") and not parse_command(message_text)[0]:          # not a command and not a declared word: how he really writes
            import phone_ask
            questions = phone_ask.several(message_text)
            if questions:
                _reply(token, owner_chat_id, _plugin_burst(_answer_each(questions, token, owner_chat_id, db_path), burst_note))
                handled += 1
                continue
            sense = _sense(message_text, db_path)
            if sense and sense[0] == "no":
                _reply(token, owner_chat_id, _plugin_burst(sense[1], burst_note))
                handled += 1
                continue
            if sense and sense[0] == "do":            # it would change something: said back to him with a yes button
                asked = phone_ask.confirm(sense[1], db_path)
                if asked:
                    _send_or_keep(token, owner_chat_id, _plugin_burst(asked[0], burst_note), asked[1], db_path=db_path)
                    handled += 1
                    continue
            if sense:
                message_text = phone_edge.current().words = sense[1]
        import phone_ask
        phone_ask.forget_yes(db_path)                # a yes belongs to the question right before it
        if isinstance(meant, dict):                  # it would change something: he presses the command himself
            _send_or_keep(token, owner_chat_id, _plugin_burst(meant["text"], burst_note), db_path=db_path)
            handled += 1
            continue

        import owner_talk
        import owner_commands
        # Known Office controls keep their own explicit language. Robot talk
        # actions require a slash command or the existing decision buttons.
        hint = None if pressed else owner_talk.action_hint(message_text)
        if hint is not None and owner_commands.parse(message_text).get('intent') in OFFICE_INTENTS:
            hint = None
        if hint is not None:
            if not is_duplicate:
                _reply(token, owner_chat_id, _plugin_burst(hint['text'],burst_note))
            handled += 1
            continue

        approval_id = parse_start_payload(message_text)
        if approval_id is not None:
            if not is_duplicate:
                reply = view_text(approval_id, db_path) + burst_note
                _reply(token, owner_chat_id, reply, draft_buttons(approval_id))
            handled += 1
            continue

        cmd, ids = parse_command(message_text)
        if not cmd:
            # Check for URL link in message_text
            urls = re.findall(r"https?://[^\s]+", message_text)
            # A link inside a command ("/listed 3 https://...gumroad.com/l/x") is that command's
            # argument, not a link shared for the media brain: the media brain must not fetch it.
            if urls and _link_belongs_to_command(message_text, db_path):
                urls = []
            if urls:
                if not is_duplicate:
                    reply_text, buttons, _ = media_brain.process_url(urls[0], db_path=db_path)
                    _send_owner_media(token, owner_chat_id, reply_text + burst_note, buttons)
                handled += 1
                continue

            # Check for "ee vaaram" / "eevaaram" / "this week" trigger
            if re.match(r"^\s*(?:ee\s*vaaram|eevaaram|this\s*week)\s*$", message_text or "", re.IGNORECASE):
                if not is_duplicate:
                    reply = week_summary_text(db_path=db_path) + burst_note
                    _reply(token, owner_chat_id, reply)
                handled += 1
                continue

            # Check for A/B title tracking command / Tenglish message
            import ab_results
            ab_reply = ab_results.parse_and_handle_ab(message_text, db_path=db_path)
            if ab_reply is not None:
                if not is_duplicate:
                    _reply(token, owner_chat_id, ab_reply + burst_note)
                handled += 1
                continue

            # Check for /marketing pack files request (slash, "pack N marketing", "marketing N chupinchu")
            marketing_n = parse_marketing_phrase(message_text)
            if marketing_n is not None:
                if not is_duplicate:
                    reply = marketing_text(marketing_n) + burst_note
                    _reply(token, owner_chat_id, reply)
                handled += 1
                continue

            import owner_commands
            cmd_info = owner_commands.parse(message_text)
            c_intent = cmd_info.get("intent", "unknown")
            c_args = cmd_info.get("args") or {}

            # Plugin sentences first ("pack 3 files pampu", "auto approve status", "/undo"): see plugins_first.
            plugins_tried, early_res = False, None
            if plugins_first(message_text, c_intent):
                plugins_tried = True
                plugin_handled, early_res = call_plugins(message_text, token, owner_chat_id, db_path=db_path)
                is_menu_fallback = (isinstance(early_res, dict)
                                    and str(early_res.get("text", "")).startswith(_MENU_FALLBACK))
                if plugin_handled and not is_menu_fallback:
                    if not is_duplicate and isinstance(early_res, dict) and early_res.get("text"):
                        _reply(token, owner_chat_id, _plugin_burst(early_res["text"], burst_note),
                                      keyboard=early_res.get("keyboard"))
                    handled += 1
                    continue
                if not plugin_handled:
                    early_res = None      # no plugin wanted it: the old intent below answers

            if c_intent in SAFE_OWNER_INTENTS:
                if not is_duplicate:
                    if c_intent == "list_drafts":
                        reply = handle_command("list", [], db_path) + burst_note
                        _reply(token, owner_chat_id, reply, list_buttons(db_path))
                    elif c_intent == "show_status":
                        reply = status_text(db_path) + burst_note
                        _reply(token, owner_chat_id, reply)
                    elif c_intent in ("daily_report", "what_happened_today"):
                        import daily_report
                        reply = daily_report.report_text(db_path=db_path) + burst_note
                        _reply(token, owner_chat_id, reply)
                    elif c_intent == "list_packs":
                        page = c_args.get("page") or c_args.get("n") or 1
                        reply = ready_packs_text(page=page) + burst_note
                        _reply(token, owner_chat_id, reply)
                    elif c_intent == "show_pack":
                        n = c_args.get("n")
                        reply = (pack_detail_text(n, db_path=db_path) if n is not None
                                 else "Send /pack <number> to view pack details.") + burst_note
                        _reply(token, owner_chat_id, reply)
                    elif c_intent == "post_today":
                        reply = today_posts_text() + burst_note
                        _reply(token, owner_chat_id, reply)
                    elif c_intent == "post_done":
                        n = c_args.get("n")
                        reply = mark_post_done_text(n) + burst_note
                        _reply(token, owner_chat_id, reply)
                    elif c_intent == "help":
                        hint_msg = cmd_info.get("hint") or HELP
                        _reply(token, owner_chat_id, hint_msg + burst_note)
                handled += 1
                continue

            if c_intent in RISKY_OWNER_INTENTS:
                if not is_duplicate:
                    prompt_text, buttons = create_confirmation_prompt(c_intent, c_args, db_path=db_path)
                    _reply(token, owner_chat_id, prompt_text + burst_note, buttons)
                handled += 1
                continue

            if c_intent in OFFICE_INTENTS:
                if not is_duplicate:
                    action_desc = _format_office_action_desc(c_intent, c_args)
                    try:
                        store_office_request(c_intent, c_args, db_path=db_path)
                        reply = f"Office lo marchutha: {action_desc} (Binny Mills app lo apply avutundi)" + burst_note
                    except Exception as exc:    # a queue problem must never stop the other messages
                        print(f"Office request not saved: {type(exc).__name__}", file=sys.stderr)
                        reply = (f"Office request save kaaledu: {action_desc}. Malli try cheyandi leda /doctor chudandi."
                                 + burst_note)
                    _reply(token, owner_chat_id, reply)
                handled += 1
                continue

            # Call plugins for owner plain text before the old 'Ardam kaaledu' fallback
            if plugins_tried:             # already asked above: do not run the plugins twice
                plugin_handled, plugin_res = early_res is not None, early_res
            else:
                plugin_handled, plugin_res = call_plugins(message_text, token, owner_chat_id, db_path=db_path)
            if plugin_handled:
                if not is_duplicate and isinstance(plugin_res, dict) and plugin_res.get("text"):
                    _reply(token, owner_chat_id, _plugin_burst(plugin_res["text"], burst_note), keyboard=plugin_res.get("keyboard"))
                handled += 1
                continue

            # Fallback for unknown text: reply with parser's Tenglish help hint
            if not is_duplicate:
                hint_text = cmd_info.get("hint") or UNKNOWN_TEXT_HINT
                _reply(token, owner_chat_id, hint_text + burst_note)
            handled += 1
            continue

        stats["commands"] += 1
        if not is_duplicate:
            if cmd == "rules":
                import improver_loop
                text, buttons = improver_loop.format_rules_list(db_path)
                _reply(token, owner_chat_id, text + burst_note, buttons)
            elif cmd == "cubes":
                call_plugins('/cubes', token, owner_chat_id, db_path=db_path)
            else:
                plugin_handled = False
                # If command has arguments (like /help word) or is not in builtins, check plugins first:
                if (cmd == "help" and message_text.strip().lower().split("@")[0] not in ("/help", "help", "/start")) or \
                   (cmd == "today" and _daily_card(db_path)) or \
                   cmd not in ("status", "packs", "pack", "marketing", "list", "view", "approve", "reject",
                               "pipeline", "pause", "resume", "buttontest", "autofix_drill", "today", "posted", "ab", "week", "help", "start",
                               "errors", "aftersale",   # CNB-1: Kilo KLE built-in; tg_menu's fallback answered it
                               "doctor"):   # /doctor is built in: without it tg_menu's "ardam kaaledu" fallback answered
                    plugin_handled, plugin_res = call_plugins(message_text, token, owner_chat_id, db_path=db_path)
                    if plugin_handled:
                        if isinstance(plugin_res, dict) and plugin_res.get("text"):
                            _reply(token, owner_chat_id, _plugin_burst(plugin_res["text"], burst_note), keyboard=plugin_res.get("keyboard"))

                if not plugin_handled and cmd != "buttontest":
                    if cmd == "help":         # the one page that shows all everyday commands at once
                        send_text(token, owner_chat_id, _help_page() + burst_note)
                    else:
                        _reply(token, owner_chat_id, handle_command(cmd, ids, db_path) + burst_note, list_buttons(db_path) if cmd == "list" else None)
            if cmd == "buttontest":
                if _reply(token, owner_chat_id, "Ee Test button nokkandi. Reply next run lo vastundi (door bell unte 1-2 min).\n"
                             "Next: Test button nokkandi; reply chudandi." + burst_note, [[("Test button", "t:ping")]]):
                    # The next run reports what really happened (press received, webhook, allowed_updates).
                    set_state(BUTTONTEST_PENDING,
                              datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), db_path)
                    set_state(BUTTONTEST_PRESSED, "", db_path)
                    stats["buttontest_sent"] = True
        handled += 1
    stats["handled"] = handled
    return handled


def stats_line(stats, note=""):
    """One safe log line: counts and reasons only."""
    skipped = ", ".join(f"{n} {why}" for why, n in stats["skipped"].items() if n) or "none"
    line = (f"Telegram updates: {stats['text']} text, {stats['button']} button, {stats['other']} other; "
            f"handled {stats['handled']}; skipped: {skipped}; "
            f"buttons_too_old={stats.get('buttons_too_old', 0)} "
            f"first_button_age_min={stats.get('first_button_age_min', 0)}")
    if LAST_FETCH_ERROR:
        line += f"; READ FAILED: {LAST_FETCH_ERROR}"
    return line + (f"; {note}" if note else "") + "."


def alert_new_drafts(token, owner_chat_id, db_path=None):
    """Record new drafts for the next card; buttons are available in /list."""
    import auto_approve
    import message_diet
    items, _ = auto_approve.split_waiting(db_path)
    last_seen = int(get_state("last_alerted_id", 0, db_path) or 0)
    new = [item for item in items if item['id'] > last_seen]
    if not new:return 0
    _ensure_checked(new, db_path)
    for item in new:
        message_diet.enqueue(f"Draft #{item['id']}: {item['title']}",db_path,group='draft')
    set_state('last_alerted_id',max(item['id'] for item in new),db_path)
    return len(new)



def _approval_time(value):
    """Read an approval timestamp as UTC; malformed old rows are simply not reminders."""
    try:
        parsed = datetime.datetime.fromisoformat((value or "").replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        return parsed.timestamp()
    except (TypeError, ValueError):
        return None


def send_morning_post_plan(token, owner_chat_id, db_path=None, now=None, plan_path=None, products_dir=None):
    """Keep post details on demand; the shared card contains the post count."""
    import message_diet
    date = message_diet.day(now)
    import post_planner
    import selltest
    path = plan_path or post_planner.plan_path_for(selltest.products_root(products_dir))
    text = post_planner.today_text(post_planner.load_plan(path),date=date)
    if not text.startswith('No posts scheduled'):
        message_diet.enqueue(text,db_path,now,group='post')
    return False


MORNING_SELL_CARD_STATE = "last_morning_sell_card_date"


def send_morning_sell_card(token, owner_chat_id, db_path=None, now=None):
    """Compatibility entry point for the single 08:30 IST morning card."""
    import message_diet
    local = message_diet.notification_hours.local_now(now)
    if local.hour*60+local.minute >= 1170:return False
    sent = message_diet.scheduled(lambda text: send_text(token,owner_chat_id,text),db_path,now)
    if sent:   # P2-G-1: waiting designs as ONE album (once per design) + Approve all / per design; 7-day reminder once
        try:
            import design_review
            import golive   # push139: one card with one yes comes before the single design questions
            album = golive.morning_album(db_path, now) or design_review.morning_album(db_path, now)
            if album:
                ok = (not album["paths"] or send_media_group(token, owner_chat_id, album["paths"], "")) and \
                    send_text(token, owner_chat_id, album["caption"], keyboard=album["keyboard"])
                if ok:
                    (golive if album["kind"] == "golive" else design_review).mark_album_sent(album, db_path, now)
        except Exception as exc:   # the album never breaks the card
            print(f"pics album skipped: {type(exc).__name__}", file=sys.stderr)
    return sent


def remind_waiting_drafts(token, owner_chat_id, db_path=None, now=None, card_text=None):
    """Deliver waiting information only as part of the once-daily morning card."""
    if card_text is None:
        return False  # Standalone draft nudges were retired; an actual card is required.
    import notification_hours
    if notification_hours.quiet(now):
        return False
    day=notification_hours.local_now(now).date().isoformat()
    if get_state(WAITING_DRAFT_REMINDER_STATE,None,db_path)==day:
        return False
    from tg_menu import owner_reply_pages
    pages=owner_reply_pages(card_text+'\n'+daily_waiting_line(db_path,
        now.timestamp() if isinstance(now,datetime.datetime) else now))
    for page in pages:
        if not send_text(token,owner_chat_id,page):
            return False
    set_state(WAITING_DRAFT_REMINDER_STATE,day,db_path)
    return True


def daily_waiting_line(db_path=None, now=None):
    """The queue-age line appended to the owner-only daily Telegram report."""
    now = time.time() if now is None else now
    everything = guardrails.pending(db_path)
    # CCG-4: product drafts only; proposals (Scout / Trend / code patch ...) are counted on their own
    pending = [item for item in everything if item.get("kind") == "public_draft"]
    times = [stamp for stamp in (_approval_time(item.get("ts")) for item in pending)
             if stamp is not None]
    oldest_hours = max(0, int((now - min(times)) // 3600)) if times else 0
    line = f"Drafts waiting: {len(pending)} (oldest {oldest_hours}h)"
    if len(everything) > len(pending):
        line += f"; proposals waiting: {len(everything) - len(pending)}"
    return line


# Telegram itself busy or unreachable for a while: not a robot bug, so no red run and no traceback (CCE-3).
TRANSIENT_KINDS = frozenset({"rate_limit", "server", "network", "timeout"})
TELEGRAM_OUTAGE_STATE = "telegram_outage_runs"
_SKIPPABLE = ("Telegram setup check failed", "Telegram updates could not be read",
              "Telegram acknowledgement failed", "Telegram message delivery failed")
TELEGRAM_BACK_TEXT = ("Telegram konchem sepu busy ga undi (rate limit / server error), anduke robot {runs} run(s) "
                      "lo inbox skip chesindi. Ippudu malli pani chestondi: miss ayina buttons unte /list chudandi.")


def _only_transient(state):
    kinds = {kind for kind, count in state["errors"].items() if count}
    return bool(kinds) and kinds <= TRANSIENT_KINDS


def _telegram_busy(state, exc, db_path):
    """Skip this inbox run quietly when every Telegram error was transient; the next run retries.
    Updates were not confirmed (offset unchanged), so no owner command or button press is lost."""
    if not (str(exc).startswith(_SKIPPABLE) and _only_transient(state)):
        return False
    try:
        runs = int(get_state(TELEGRAM_OUTAGE_STATE, 0, db_path) or 0)
    except (TypeError, ValueError):
        runs = 0
    set_state(TELEGRAM_OUTAGE_STATE, runs + 1, db_path)
    kinds = ",".join(sorted(k for k, c in state["errors"].items() if c))
    print(f"Telegram busy ({kinds}): inbox skipped this run, nothing lost; the next run retries.")
    return True


def telegram_back_notice(token, chat_id, db_path=None):
    """Record the healthy transition once for the next card, with no separate send."""
    try:
        runs = int(get_state(TELEGRAM_OUTAGE_STATE, 0, db_path) or 0)
    except (TypeError, ValueError):
        runs = 1
    if runs <= 0:
        return False
    import message_diet
    queued = message_diet.enqueue(TELEGRAM_BACK_TEXT.format(runs=runs),db_path)
    if queued:
        set_state(TELEGRAM_OUTAGE_STATE, 0, db_path)
    return queued


def run(db_path=None, recovery=False):
    stats = new_stats()
    with diagnostics.session() as state:
        try:
            result = _run(db_path, recovery, stats)
            if state["send_failed"]:
                raise RuntimeError("Telegram message delivery failed; see safe diagnostics.")
            return result
        except RuntimeError as exc:
            if _telegram_busy(state, exc, db_path):
                return {"configured": True, "commands": 0, "alerts": 0, "telegram_busy": True,
                        "waiting_reminder": False, "daily_report": False}
            raise
        finally:
            diagnostics.print_summary(state, stats)


def _run(db_path=None, recovery=False, stats=None):
    configured, token, chat_id = notify._telegram_configured()
    diagnostics.configuration(configured)
    # Optional secrets with a wrong shape (for example a KV namespace ID that is not 32 hex characters):
    # names only, never values. The KV step is skipped quietly instead of failing on every run.
    secret_problems = diagnostics.secret_problems()
    for name, _message in secret_problems:
        print(f"Secret check: {name} has the wrong format (value not shown).")
    # The office is an independent signed inbox. Telegram setup/outages must not block it.
    if not recovery:
        if not diagnostics.kv_secrets_ok(secret_problems):
            print("Control inbox skipped: Cloudflare KV secret format is wrong (see the Telegram message).")
        else:
            try:
                import control_inbox
                control_inbox.run(db_path)
            except Exception as exc:
                print(f"Control inbox skipped: {type(exc).__name__}")
    if not configured:
        print("Telegram not configured: skipping inbox.")
        return {"configured": False, "commands": 0, "alerts": 0}
    # Verify credentials before consuming an update. A wrong destination previously
    # discarded owner commands and silently failed every outgoing reply.
    for method, params in (("getMe", {}), ("getChat", {"chat_id": chat_id})):
        result = _call(token, method, params)
        if not isinstance(result, dict) or result.get("ok") is not True:
            raise RuntimeError("Telegram setup check failed; see safe diagnostics.")
        if method == "getMe":
            check_bot_identity(result.get("result"), db_path)
    webhook_result = _call(token, "getWebhookInfo", {})
    info = webhook_result.get("result") if isinstance(webhook_result, dict) else None
    diagnostics.webhook(info)
    import webhook_inbox
    worker_webhook = bool(isinstance(info,dict) and info.get("url") and info["url"] == webhook_inbox.expected_url())
    if isinstance(info, dict) and info.get("url") and not worker_webhook:
        try:   # a waiting /buttontest still gets its answer: the webhook is exactly why buttons are lost
            buttontest_report(token, chat_id, info, stats if stats is not None else new_stats(), db_path)
        except Exception as exc:
            print(f"Button test report skipped: {type(exc).__name__}")
        raise RuntimeError("Telegram webhook blocks polling; see the robot-fix-runbook.")
    try:
        telegram_back_notice(token, chat_id, db_path)
    except Exception as exc:
        print(f"Telegram back notice skipped: {type(exc).__name__}")
    if secret_problems and not recovery:   # one message a day (same-error rule), never the values
        send_alert(token, chat_id, diagnostics.secret_problems_text(secret_problems), db_path=db_path)
    stats = stats if stats is not None else new_stats()
    queued = webhook_inbox.fetch(db_path,required=worker_webhook)
    commands = process_updates(token,chat_id,db_path,stats,worker_updates=queued) if queued else 0
    if not worker_webhook:
        commands += process_updates(token, chat_id, db_path, stats)
        stats['received'] += len(queued)
    stats['handled'] = commands
    try:
        buttontest_report(token, chat_id, info, stats, db_path)
    except Exception as exc:
        print(f"Button test report skipped: {type(exc).__name__}")
    import autofix

    # the auto-fix result, with its Tenglish line
    autofix_send = lambda text, buttons: send_alert(  # noqa: E731
        token, chat_id, autofix.run_failure.owner_text(text), buttons, db_path=db_path)

    if recovery:
        # While main is broken the cycle never reaches its own inbox step, and the run that follows
        # "Robot auto-fix checks" is a recovery run too: this is the ONLY place the owner can get the
        # "Auto-fix ready" message with its Merge / Close buttons. No other automatic message is sent.
        try:
            autofix_alerts = autofix.poll(get_state, set_state, autofix_send, db_path)
        except Exception as exc:
            print(f"Auto-fix status skipped: {type(exc).__name__}")
            autofix_alerts = 0
        print(stats_line(stats))
        return {"configured": True, "commands": commands, "alerts": autofix_alerts,
                "waiting_reminder": False, "daily_report": False}
    import message_diet
    database_token=message_diet.DATABASE.set(db_path)
    context_token=_AUTOMATIC_OUTPUT.set(True)
    try:
        return _automatic_run(token,chat_id,db_path,stats,commands,autofix_send)
    finally:
        _AUTOMATIC_OUTPUT.reset(context_token)
        message_diet.DATABASE.reset(database_token)


def _automatic_run(token,chat_id,db_path,stats,commands,autofix_send):
    import autofix
    if os.environ.get("CHILLI_TEST") != "1":
        try:
            import telegram_selfcheck
            telegram_selfcheck.run(db_path)
        except Exception as exc:
            print("Telegram self-check: " + type(exc).__name__)
    try:
        import trend
        trend.flush_pending_digest(db_path)
    except Exception as exc:
        print("Trend digest deferred: " + type(exc).__name__)
    import product_pipeline
    product_pipeline.notify_ready(db_path)
    autofix.poll(get_state, set_state, autofix_send, db_path)
    try:
        import auto_approve
        auto_approve.run_auto_decisions(db_path=db_path, token=token, owner_chat_id=chat_id)
    except Exception as exc:
        print(f"Auto-approve skipped: {type(exc).__name__}")
    print(stats_line(stats))
    alerts = alert_new_drafts(token, chat_id, db_path)
    waiting_reminder = False
    try:
        # Test runs (CHILLI_TEST=1) must not read the real post plan or send a morning message.
        if os.environ.get("CHILLI_TEST") == "1":
            morning_sent = False
        else:
            morning_sent = send_morning_post_plan(token, chat_id, db_path=db_path)
    except Exception as exc:
        print(f"Morning post plan skipped: {type(exc).__name__}")
        morning_sent = False
    sell_card_sent = False  # the single scheduler below owns both card slots
    daily = False
    try:
        import daily_report
        import message_diet
        import money_loop
        money_loop.maybe_send(lambda text: message_diet.enqueue(text,db_path),get_state,set_state,db_path)
        import improver_loop
        improver_loop.maybe_run_weekly(lambda text,buttons=None: message_diet.enqueue(text,db_path,group='proposal'),
                                      get_state,set_state,db_path)
    except Exception as exc:
        print(f"Daily details deferred: {type(exc).__name__}")
    if os.environ.get("CHILLI_TEST") != "1":
        try:
            import promise_check
            promise_check.send_daily(lambda text: message_diet.enqueue(text, db_path), db_path)
        except Exception as exc:
            print(f"Promise check failed: {type(exc).__name__}")
    try:
        # CUC-1: at most one of the owner's own memes to the owner's meme channel per run (limits inside).
        import meme_channel
        meme_channel.run(lambda target, path, text: send_photo(token, target, path, caption=text), db_path)
    except Exception as exc:
        print(f"Meme channel skipped: {type(exc).__name__}")
    if os.environ.get("CHILLI_TEST") != "1":
        try:
            # CUF-1: once a week, release notes of the tools we use -> max 3 ideas for the owner (no installs).
            import rd_scout
            rd_scout.weekly(lambda text: send_text(token, chat_id, text), db_path)
        except Exception as exc:
            print(f"R&D scout skipped: {type(exc).__name__}")
        try:
            # CUH-1: one PAPER trading day (virtual only, off until /paper on; skips honestly without prices).
            import paper_desk
            paper_desk.run_day(db_path)
        except Exception as exc:
            print(f"Paper desk skipped: {type(exc).__name__}")
        try:
            # CUK-1: once a day, our own reviews + buyer questions -> themes -> improvement tasks.
            import review_miner
            review_miner.daily(db_path)
        except Exception as exc:
            print(f"Review miner skipped: {type(exc).__name__}")
    import message_diet
    import daily_report
    daily = message_diet.scheduled(lambda text: send_text(token, chat_id, text,
        buttons=[[("details", "cb:diet:more")]]), db_path, daily_report._now())
    print(f"Telegram inbox: {commands} command(s) handled, {alerts} new draft(s) announced"
          + (", daily report sent." if daily else ".")
          + (" morning post plan sent." if morning_sent else "")
          + (" morning sell card sent." if sell_card_sent else ""))
    return {"configured": True, "commands": commands, "alerts": alerts,
            "waiting_reminder": waiting_reminder, "daily_report": daily,
            "morning_post_plan": morning_sent, "morning_sell_card": sell_card_sent}


def main(argv):
    if argv and argv[0] == "status":
        configured, _, _ = notify._telegram_configured()
        print(f"Telegram configured: {'yes' if configured else 'no'}")
        return
    result = run(recovery="--recovery" in argv)
    if (not result["configured"] and os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("CHILLI_DRY_RUN") != "1"):
        raise SystemExit("Telegram is not configured in this workflow job.")


from telegram_selfcheck import guard as _guard_owner_handler
handle_command = _guard_owner_handler(handle_command)
handle_callback = _guard_owner_handler(handle_callback)
call_plugins = _guard_owner_handler(call_plugins)

if __name__ == "__main__":
    main(sys.argv[1:])
