"""Telegram plugin: tg_voice.py — on/off switch and status for owner voice notes (CUB-1).

  /voice status   ON/OFF, notes heard today / daily limit, which speech-to-text key exists
  /voice on|off   switch voice notes on or off (on by default)
"""
from __future__ import annotations

import re

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/voice", "words": ["voice status", "voice on", "voice off"],
     "help_en": "Voice notes: /voice status | on | off",
     "help_te": "Voice notes switch: /voice status | on | off"},
]

_RE = re.compile(r"^\s*/?voice(?:@\w+)?(?:\s+(status|on|off))?\s*$", re.IGNORECASE)


@owner_reply
def handle(text, ctx):
    raw = str(text or "").strip()
    m = _RE.match(raw)
    if not m or (not raw.startswith("/") and not m.group(1)):
        return None
    import voice_notes
    db = ctx.get("db_path")
    action = (m.group(1) or "status").lower()
    if action == "on":
        voice_notes.set_on(True, db)
    elif action == "off":
        voice_notes.set_on(False, db)
    return {"text": voice_notes.status_text(db, ctx.get("now"))}
