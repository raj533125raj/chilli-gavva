"""voice_command.py — owner voice note -> Media Inbox -> text -> normal command router (P4-A-1, Jarvis L2).

voice_notes.py (CUB-1) already turns a voice note into text with Groq / Cloudflare Whisper. This file adds
the two missing pieces and is what telegram_inbox calls for an owner voice / audio message:

  1. AI router fallback: when no Whisper key is set, or every Whisper provider failed, the SAME audio is
     sent to the free Gemini audio model through llm_router.chat_audio ("words only" prompt). Still
     free, still honest: no provider -> one honest Tenglish line, nothing guessed.
  2. Media Inbox: every heard voice note is saved as a media_items row (kind "voice") so the owner can
     look it up later; the saved text is scrubbed (secrets / money) like every Media Inbox item.

Then the text is handled exactly like the same typed message (owner-only: the inbox drops other chats
before this point), and the first reply line is "Nenu vinnadi: <text>".
"""
from __future__ import annotations

import re

ROUTER_PROMPT = (
    "Transcribe this short voice note exactly. It may be English, Telugu, or Telugu-English mix (Tenglish). "
    "Write Telugu words in English letters. Reply with ONLY the spoken words: no notes, no quotes, no summary."
)
_PROBLEM_DOWN = "Speech-to-text ippudu down undi; voice vinalekapoyanu.\nNext: text lo pampandi leda konchem tarvata malli."
_PROBLEM_NOKEY = ("Voice vinadaniki speech-to-text key ledu (GROQ_API_KEY, CF_API_TOKEN + CF_ACCOUNT_ID or GEMINI_API_KEY).\n"
                  "Next: ippatiki text lo pampandi.")


def router_ready():
    """True when the AI router has a free audio model key (Gemini)."""
    import os
    return any(os.environ.get(k, "").strip() and not os.environ.get(k, "").startswith("YOUR_")
               for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2"))


def _clean_router_text(raw):
    text = " ".join(str(raw or "").split()).strip().strip('"').strip()
    for lead in ("Transcript:", "Transcription:"):
        if text.lower().startswith(lead.lower()):
            text = text[len(lead):].strip()
    return text.strip('"').strip()


def router_transcribe(audio, mime="audio/ogg", db_path=None, chat_audio=None):
    """Words from the AI router (Gemini audio), or "" when it is not set up / failed / blocked."""
    if chat_audio is None:
        import llm_router
        chat_audio = llm_router.chat_audio
    try:
        raw = chat_audio(audio, mime, prompt=ROUTER_PROMPT, db_path=db_path)
    except Exception:
        return ""
    if not raw or "blocked_by_guard" in str(raw):
        return ""
    return _clean_router_text(raw)


class _OnceDownload:
    """Downloads the Telegram file at most once (Whisper try + router fallback share the bytes)."""

    def __init__(self, download):
        self.download, self.result = download, None

    def __call__(self, token, file_id, max_bytes=None):
        if self.result is None:
            self.result = self.download(token, file_id, max_bytes=max_bytes)
        return self.result

    @property
    def audio(self):
        return (self.result or (None, None))[0]


def _precheck(item, db_path, now):
    """voice_notes' own switch / limit / size / pause checks; an owner line when the note cannot be heard."""
    import voice_notes
    if not voice_notes.is_on(db_path):
        return "Voice notes OFF lo unnayi; text lo pampandi.\nNext: /voice on pampandi."
    if voice_notes.used_today(db_path, now) >= voice_notes.MAX_PER_DAY:
        return (f"Ee roju {voice_notes.MAX_PER_DAY} voice notes vinnanu (limit).\n"
                "Next: text lo pampandi; repu malli voice ok.")
    if int((item or {}).get("file_size") or 0) > voice_notes.MAX_BYTES:
        return "Voice note 5 MB kanna pedda; chinna voice note (1-2 min) pampandi.\nNext: malli pampandi."
    import guardrails
    if guardrails.is_killed() or guardrails.is_paused(db_path):
        return "Robot pause lo undi; voice notes ippudu vinanu.\nNext: /status chudandi."
    return None


def to_text(token, item, db_path=None, now=None, download=None, opener=None, chat_audio=None):
    """(transcript or None, honest owner line or None, provider name)."""
    import voice_notes
    if download is None:
        import media_brain
        download = media_brain.download_telegram_file
    once = _OnceDownload(download)
    if voice_notes.providers():
        text, problem = voice_notes.to_text(token, item, db_path=db_path, now=now, download=once, opener=opener)
        if text:
            return text, None, "whisper"
        # Only a Whisper outage (audio downloaded fine) falls through to the router.
        if "down undi" not in str(problem or ""):
            return None, problem, ""
        if not once.audio or not router_ready():
            return None, problem, ""
        audio = once.audio
    else:
        problem = _precheck(item, db_path, now)
        if problem:
            return None, problem, ""
        if not router_ready():
            return None, _PROBLEM_NOKEY, ""
        audio, err = once(token, (item or {}).get("file_id"), max_bytes=voice_notes.MAX_BYTES)
        if err or not audio:
            if err and "size cap" in str(err):
                return None, "Voice note 5 MB kanna pedda; chinna voice note pampandi.\nNext: malli pampandi.", ""
            return None, "Voice note download avvaledu (Telegram).\nNext: malli pampandi leda text lo pampandi.", ""
    text = router_transcribe(audio, (item or {}).get("mime_type") or "audio/ogg", db_path=db_path, chat_audio=chat_audio)
    if not text:
        return None, _PROBLEM_DOWN, ""
    voice_notes._count(db_path, now)
    return text, None, "router"


def save_to_media_inbox(text, provider, item=None, db_path=None):
    """One media_items row (kind 'voice') for the heard note; returns its id or None."""
    try:
        import media_brain
        secs = int((item or {}).get("duration") or 0)
        summary = f"Owner voice note ({secs}s) vinnanu: " + " ".join(str(text).split())[:250]
        points = ["1. Owner voice note text ga marindi.", f"2. Speech-to-text: {provider}.",
                  "3. Normal command laaga run chesanu."]
        _reply, _buttons, item_id = media_brain._format_and_save(
            "voice", summary, points, "Owner direct voice command.", raw_text=text, db_path=db_path)
        return item_id
    except Exception:
        return None


# Q4-G-1: voice round 2 — 5 spoken phrase groups map to EXISTING commands (spoken Tenglish or English).
VOICE_COMMANDS = (
    ("/status", ("status", "robot ela undi", "robot ela unnadi", "status chupinchu", "status enti")),
    ("/todo", ("todo", "naa pani", "naa pani enti", "naa kosam emi undi", "emi waiting")),
    ("/pics", ("pics", "photos chupinchu", "pics chupinchu", "pictures chupinchu", "bommalu chupinchu")),
    ("/sales", ("sales", "sales enni", "ammakalu enni", "sales chupinchu", "emaina ammindha")),
    ("/help", ("help", "help kavali", "emi cheyyagalavu", "commands chupinchu", "commands enti")),
)
UNKNOWN_LINE = ("Vinnanu: \"{heard}\" — idi command ga ardham kaaledu.\n"
                "Next: 'status', 'todo', 'pics', 'sales' leda 'help' ani cheppandi.")


def voice_to_command(text):
    """The command a short spoken phrase means, or '' (then the words go to the normal router as typed)."""
    words = re.sub(r"[^a-z0-9 ]+", " ", str(text or "").lower())
    words = " ".join(w for w in words.split() if w not in ("please", "plz", "robot", "chilli", "gavva", "ok", "okay"))
    full = " ".join(re.sub(r"[^a-z0-9 ]+", " ", str(text or "").lower()).split())
    for command, phrases in VOICE_COMMANDS:
        if words in phrases or full in phrases:
            return command
    return ""


def handle(token, owner_chat_id, update, msg, db_path=None, stats=None, send=None, process=None, now=None,
           download=None, opener=None, chat_audio=None):
    """Owner voice note -> text -> Media Inbox row -> the normal inbox router, like a typed message."""
    import telegram_inbox
    import voice_notes
    send = send or telegram_inbox.send_text
    item = msg.get("voice") or msg.get("audio") or {}
    text, problem, provider = to_text(token, item, db_path=db_path, now=now, download=download,
                                      opener=opener, chat_audio=chat_audio)
    if problem:
        send(token, owner_chat_id, problem)
        return 1
    caption = str(msg.get("caption") or "").strip()
    if caption:
        text = f"{caption} {text}"
    save_to_media_inbox(text, provider, item, db_path=db_path)
    heard = text
    text = voice_to_command(text) or text
    box = {"line": voice_notes.heard_line(heard), "used": False}
    reset = voice_notes.HEARD.set(box)
    try:
        process = process or telegram_inbox.process_updates
        handled = process(token, owner_chat_id, db_path, stats,
                          _worker_update=voice_notes.as_text_update(update, msg, text))
    finally:
        voice_notes.HEARD.reset(reset)
    if not box["used"]:
        # Q4-G-1: nothing answered these words: ONE clear line with the 5 phrases that work
        one = " ".join(str(heard).split())
        send(token, owner_chat_id, box["line"] if handled else
             UNKNOWN_LINE.format(heard=one if len(one) <= 80 else one[:77].rstrip() + "..."))
    return handled or 1
