"""Telegram plugin: tg_paper.py — the PAPER trading desk switch and status (CUH-1). Virtual money only.

  /paper status | on | off
"""
from __future__ import annotations

import os
import re

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/paper", "words": ["paper status", "paper on", "paper off"],
     "help_en": "Paper trading desk (virtual only, no broker): /paper status | on | off",
     "help_te": "Paper trading (virtual matrame, broker ledu): /paper status | on | off"},
]
_RE = re.compile(r"^\s*/?paper(?:@\w+)?(?:\s+(status|on|off))?\s*$", re.IGNORECASE)


@owner_reply
def handle(text, ctx):
    raw = str(text or "").strip()
    m = _RE.match(raw)
    if not m or (not raw.startswith("/") and not m.group(1)):
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    import paper_desk
    db = ctx.get("db_path")
    action = (m.group(1) or "status").lower()
    if action in ("on", "off"):
        paper_desk.set_on(action == "on", db)
    return {"text": paper_desk.status_text(db, ctx.get("now"))}
