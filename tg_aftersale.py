"""Telegram plugin: tg_aftersale.py — after-sale care (P4-F-1). Logic: aftersale_drafts.py.

  /support N <buyer words>   a reply DRAFT for a buyer question about pack N (owner copies it; robot never emails)
  /support                   how to use it + why the robot cannot read buyer messages itself (BLOCKED)
"""
from __future__ import annotations

import os
import re

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/support", "words": [], "help_en": "Buyer question -> reply draft: /support N <buyer text>",
     "help_te": "Buyer question ki reply draft: /support N <buyer maata>"},
]
_SUPPORT = re.compile(r"^\s*/support(?:@\w+)?(?:\s+#?(\d+)\s+(.+))?\s*$", re.IGNORECASE | re.DOTALL)


@owner_reply
def handle(text, ctx):
    m = _SUPPORT.match(str(text or ""))
    if not m:
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    import aftersale_drafts
    if not m.group(1):
        return {"text": aftersale_drafts.SUPPORT_BLOCKED + "\nNext: /support N <buyer maata>"}
    try:
        draft = aftersale_drafts.support_draft(int(m.group(1)), m.group(2), ctx.get("db_path"), ctx.get("now"))
    except ValueError:
        return {"text": "Ee question ki safe draft raayalekapoyanu.\nNext: buyer maata malli pampandi."}
    return {"text": f"Support reply draft #{draft} ready (robot buyer ki pampadu).\n"
                    f"Next: /view {draft} chusi meere copy cheyandi."}
