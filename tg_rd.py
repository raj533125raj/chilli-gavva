"""Telegram plugin: tg_rd.py — the weekly R&D scout's ideas (CUF-1). Logic lives in rd_scout.py.

  /rd list            the latest ideas (what, why, licence, effort)
  /rd approve N       idea N goes to docs/RD-QUEUE.md (the lead's worklist); nothing is installed
  /rd reject N        idea N is dropped
  /rd on | off        weekly scout on/off
"""
from __future__ import annotations

import os
import re

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/rd", "words": ["rd list", "rd ideas"],
     "help_en": "Weekly R&D scout ideas: /rd list | approve N | reject N | on | off",
     "help_te": "Vaaraniki okasari R&D ideas: /rd list | approve N | reject N | on | off"},
]
_RE = re.compile(r"^\s*/?rd(?:@\w+)?(?:\s+(list|ideas|status|on|off|approve\s+\d+|reject\s+\d+))?\s*$", re.IGNORECASE)


@owner_reply
def handle(text, ctx):
    m = _RE.match(str(text or ""))
    if not m:
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    import rd_scout
    db = ctx.get("db_path")
    action = " ".join((m.group(1) or "list").lower().split())
    if action in ("on", "off"):
        rd_scout.set_on(action == "on", db)
        return {"text": f"R&D scout {action.upper()}.\nNext: /rd list"}
    if action.startswith(("approve", "reject")):
        verb, num = action.split()
        item = rd_scout.decide(int(num), verb == "approve", db)
        if item is None:
            return {"text": f"Idea #{num} dorakaledu leda already decide chesaru.\nNext: /rd list"}
        if verb == "approve":
            return {"text": f"#{num} approve chesaru: docs/RD-QUEUE.md lo lead kosam pettanu. Robot emi install cheyadu.\n"
                            "Next: /rd list"}
        return {"text": f"#{num} reject chesanu.\nNext: /rd list"}
    items = rd_scout.proposals(db, "proposed")[:3]
    state = "ON" if rd_scout.is_on(db) else "OFF"
    if not items:
        return {"text": f"R&D scout {state}: kotha ideas levu (vaaraniki okasari tool release notes chustundi).\n"
                        "Next: /rd off tho aapochu."}
    lines = [f"#{i['id']} {i['what']}: {i['why'][:90]} ({i['licence']}; {i['effort'].split(' (')[0]})" for i in items]
    return {"text": "\n".join([f"R&D scout {state}: {len(items)} idea(s)"] + lines
                              + [f"Next: /rd approve {items[0]['id']} leda /rd reject {items[0]['id']}"])}
