"""voice_notes.py — the owner's voice notes become typed messages (CUB-1, "Jarvis level 2").

An owner voice / audio message is turned into text with a FREE speech-to-text service, whichever key
exists (keys only from environment variables):
  1. Groq Whisper            GROQ_API_KEY                   (whisper-large-v3: Telugu + English)
  2. Cloudflare Workers AI   CF_API_TOKEN + CF_ACCOUNT_ID   (@cf/openai/whisper-large-v3-turbo)
The text is then handled exactly like the same typed message (commands and talk). The first reply
line is "Nenu vinnadi: <text>". No key, provider down, too big (> 5 MB), switch off or daily limit
reached -> one honest line; nothing is guessed. Owner chat only (the inbox drops other chats first).

Switch: /voice on | off | status (on by default). Daily limit: MAX_PER_DAY voice notes.
"""
from __future__ import annotations

import base64
import contextvars
import datetime as dt
import json
import os
import urllib.error
import urllib.request
import uuid

MAX_BYTES = 5 * 1024 * 1024
MAX_PER_DAY = 40
TIMEOUT = 60
SWITCH_KEY = "voice_notes_off"
COUNT_KEY = "voice_notes_day"
GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_MODEL = "whisper-large-v3"
CF_MODEL = "@cf/openai/whisper-large-v3-turbo"

# "Nenu vinnadi: ..." waiting to be put in front of the first reply of a voice note.
HEARD = contextvars.ContextVar("voice_heard", default=None)


class NoProvider(Exception):
    """No speech-to-text key is set."""


def _key(name):
    value = os.environ.get(name, "").strip()
    return "" if not value or value.startswith("YOUR_") else value


def providers():
    """Configured providers in the order they are tried."""
    out = []
    if _key("GROQ_API_KEY"):
        out.append("groq")
    if _key("CF_API_TOKEN") and _key("CF_ACCOUNT_ID"):
        out.append("cloudflare")
    return out


def _multipart(fields, file_field, filename, data, mime):
    boundary = "----chilli" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
                  f"Content-Type: {mime}\r\n\r\n").encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _open(req, opener):
    opener = opener or urllib.request.urlopen
    with opener(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _groq(audio, filename, mime, opener=None):
    body, ctype = _multipart({"model": GROQ_MODEL, "response_format": "json", "temperature": "0"},
                             "file", filename, audio, mime)
    req = urllib.request.Request(GROQ_URL, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {_key('GROQ_API_KEY')}", "Content-Type": ctype,
                                          "User-Agent": "ChilliGavvaBot/1.0"})
    return str(_open(req, opener).get("text") or "").strip()


def _cloudflare(audio, filename, mime, opener=None):
    url = f"https://api.cloudflare.com/client/v4/accounts/{_key('CF_ACCOUNT_ID')}/ai/run/{CF_MODEL}"
    body = json.dumps({"audio": base64.b64encode(audio).decode("ascii")}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {_key('CF_API_TOKEN')}",
                                          "Content-Type": "application/json", "User-Agent": "ChilliGavvaBot/1.0"})
    data = _open(req, opener)
    result = data.get("result") if isinstance(data, dict) else None
    return str((result or {}).get("text") or "").strip()


CALLS = {"groq": _groq, "cloudflare": _cloudflare}


def transcribe(audio, filename="voice.ogg", mime="audio/ogg", opener=None):
    """(text, provider). Raises NoProvider without keys, RuntimeError when every provider failed."""
    names = providers()
    if not names:
        raise NoProvider()
    errors = []
    for name in names:
        try:
            text = CALLS[name](audio, filename, mime, opener=opener)
        except (urllib.error.URLError, OSError, ValueError, TimeoutError) as exc:
            errors.append(f"{name}: {type(exc).__name__}")
            continue
        if text:
            return text, name
        errors.append(f"{name}: empty")
    raise RuntimeError("; ".join(errors))


# ---- switch and daily limit ------------------------------------------------------------------
def _state(db_path):
    import telegram_inbox
    return (lambda k, d=None: telegram_inbox.get_state(k, d, db_path=db_path),
            lambda k, v: telegram_inbox.set_state(k, v, db_path=db_path))


def is_on(db_path=None):
    get, _ = _state(db_path)
    return str(get(SWITCH_KEY, "0")) != "1"


def set_on(on, db_path=None):
    _, put = _state(db_path)
    put(SWITCH_KEY, "0" if on else "1")


def used_today(db_path=None, now=None):
    get, _ = _state(db_path)
    day = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    saved = _json(get(COUNT_KEY, None))
    return int(saved.get("n", 0)) if saved.get("day") == day else 0


def _json(raw):
    """The saved state values are text (telegram_state); a missing or broken value is {}."""
    if isinstance(raw, dict):
        return raw
    try:
        value = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _count(db_path=None, now=None):
    _, put = _state(db_path)
    day = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    put(COUNT_KEY, json.dumps({"day": day, "n": used_today(db_path, now) + 1}))


def status_text(db_path=None, now=None):
    names = providers()
    state = "ON" if is_on(db_path) else "OFF"
    via = ", ".join("Groq" if n == "groq" else "Cloudflare" for n in names) or "key ledu (GROQ_API_KEY or CF_API_TOKEN + CF_ACCOUNT_ID)"
    return (f"Voice notes: {state}; ee roju {used_today(db_path, now)}/{MAX_PER_DAY}.\nSpeech-to-text: {via}.\n"
            + ("Next: voice note pampandi; nenu text ga vini command chestanu." if state == "ON"
               else "Next: /voice on pampandi."))


# ---- one owner voice note --------------------------------------------------------------------
def heard_line(text):
    one = " ".join(str(text).split())
    return "Nenu vinnadi: " + (one if len(one) <= 300 else one[:297].rstrip() + "...")


def take_heard():
    """The pending 'Nenu vinnadi' line (once), or None."""
    box = HEARD.get()
    if not box or box.get("used"):
        return None
    box["used"] = True
    return box["line"]


def to_text(token, item, db_path=None, now=None, download=None, opener=None):
    """(transcript or None, honest owner line or None)."""
    if not is_on(db_path):
        return None, "Voice notes OFF lo unnayi; text lo pampandi.\nNext: /voice on pampandi."
    if not providers():
        return None, ("Voice vinadaniki speech-to-text key ledu (GROQ_API_KEY or CF_API_TOKEN + CF_ACCOUNT_ID).\n"
                      "Next: ippatiki text lo pampandi.")
    if used_today(db_path, now) >= MAX_PER_DAY:
        return None, f"Ee roju {MAX_PER_DAY} voice notes vinnanu (limit).\nNext: text lo pampandi; repu malli voice ok."
    size = int((item or {}).get("file_size") or 0)
    if size > MAX_BYTES:
        return None, "Voice note 5 MB kanna pedda; chinna voice note (1-2 min) pampandi.\nNext: malli pampandi."
    import guardrails
    if guardrails.is_killed() or guardrails.is_paused(db_path):
        return None, "Robot pause lo undi; voice notes ippudu vinanu.\nNext: /status chudandi."
    if download is None:
        import media_brain
        download = media_brain.download_telegram_file
    audio, err = download(token, (item or {}).get("file_id"), max_bytes=MAX_BYTES)
    if err or not audio:
        if err and "size cap" in str(err):
            return None, "Voice note 5 MB kanna pedda; chinna voice note pampandi.\nNext: malli pampandi."
        return None, "Voice note download avvaledu (Telegram).\nNext: malli pampandi leda text lo pampandi."
    mime = (item or {}).get("mime_type") or "audio/ogg"
    name = (item or {}).get("file_name") or ("voice.ogg" if "ogg" in mime else "audio" + _ext(mime))
    try:
        text, _provider = transcribe(audio, name, mime, opener=opener)
    except NoProvider:
        return None, "Voice vinadaniki speech-to-text key ledu.\nNext: ippatiki text lo pampandi."
    except RuntimeError:
        return None, "Speech-to-text ippudu down undi; voice vinalekapoyanu.\nNext: text lo pampandi leda konchem tarvata malli."
    _count(db_path, now)
    try:
        guardrails.record_call(db_path)
    except Exception:
        pass
    return text, None


def _ext(mime):
    return {"audio/mpeg": ".mp3", "audio/mp4": ".m4a", "audio/x-m4a": ".m4a", "audio/wav": ".wav",
            "audio/webm": ".webm"}.get(mime, ".ogg")


def as_text_update(update, msg, text):
    """The same update as if the owner had typed `text`."""
    typed = {k: v for k, v in msg.items() if k not in ("voice", "audio", "caption")}
    typed["text"] = text
    key = "edited_message" if "edited_message" in update else "message"
    return {"update_id": update.get("update_id"), key: typed}


def handle(token, owner_chat_id, update, msg, db_path=None, stats=None, send=None, process=None, now=None,
           download=None, opener=None):
    """Turn one owner voice note into a typed message and run it through the normal inbox."""
    import telegram_inbox
    send = send or telegram_inbox.send_text
    item = msg.get("voice") or msg.get("audio") or {}
    text, problem = to_text(token, item, db_path=db_path, now=now, download=download, opener=opener)
    if problem:
        send(token, owner_chat_id, problem)
        return 1
    caption = str(msg.get("caption") or "").strip()
    if caption:
        text = f"{caption} {text}"
    box = {"line": heard_line(text), "used": False}
    reset = HEARD.set(box)
    try:
        process = process or telegram_inbox.process_updates
        handled = process(token, owner_chat_id, db_path, stats, _worker_update=as_text_update(update, msg, text))
    finally:
        HEARD.reset(reset)
    if not box["used"]:         # the command answered with files only: say what was heard anyway
        send(token, owner_chat_id, box["line"])
    return handled or 1
