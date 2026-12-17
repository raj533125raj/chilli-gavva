"""Telegram plugin: tg_reviews.py — buyer feedback themes -> improvement tasks (CUK-1). Logic: review_miner.py.

  /reviews [status]          open improvement tasks (one per pack + theme)
  /reviews done N            task N is fixed
  /reviews on | off          the miner on/off
  /question N <buyer text>   keep a buyer question for pack N (it becomes a theme / task)
  /support N <buyer text>    P4-F-1: a reply DRAFT for that buyer question (aftersale_drafts; robot never emails)
  /support                   how to use it + why the robot cannot read buyer messages itself (BLOCKED)
"""
from __future__ import annotations

import os
import re

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/reviews", "words": ["reviews status", "buyer reviews"],
     "help_en": "Buyer feedback themes and improvement tasks: /reviews | done N | on | off",
     "help_te": "Buyer feedback themes + improvement tasks: /reviews | done N | on | off"},
    {"cmd": "/question", "words": [], "help_en": "Buyer question: /question N <text>; reply draft: /support N <text>",
     "help_te": "Buyer question save; /support N = reply draft"},
]
_REVIEWS = re.compile(r"^\s*(?:/reviews(?:@\w+)?|reviews|buyer\s+reviews)(?:\s+(status|on|off|done\s+\d+))?\s*$", re.IGNORECASE)
_QUESTION = re.compile(r"^\s*/question(?:@\w+)?(?:\s+#?(\d+)\s+(.+))?\s*$", re.IGNORECASE | re.DOTALL)


_SUPPORT = re.compile(r"^\s*/support(?:@\w+)?(?:\s+#?(\d+)\s+(.+))?\s*$", re.IGNORECASE | re.DOTALL)


def _support(m, ctx):
    import aftersale_drafts
    if not m.group(1):
        return {"text": aftersale_drafts.SUPPORT_BLOCKED + "\nNext: /support N <buyer maata>"}
    try:
        draft = aftersale_drafts.support_draft(int(m.group(1)), m.group(2), ctx.get("db_path"), ctx.get("now"))
    except ValueError:
        return {"text": "Ee question ki safe draft raayalekapoyanu.\nNext: buyer maata malli pampandi."}
    reply = aftersale_drafts.draft_reply(draft, ctx.get("db_path"))
    # Q4-E-1: Gumroad has no buyer-message API, so the owner sends the reply. It comes as its OWN message (one
    # long-press copies it whole), to the owner chat only; then one short Tenglish line says what to do.
    send = ctx.get("send_text")
    if callable(send) and reply and send(reply):
        return {"text": f"Support reply draft #{draft}: paina message copy chesi Gumroad lo buyer ki pampandi.\n"
                        "Next: copy chesi pampandi; robot buyer ki emi pampadu."}
    return {"text": f"Support reply draft #{draft} ready (robot buyer ki pampadu).\n"
                    f"Next: /view {draft} chusi meere copy cheyandi."}


def handle(text, ctx):
    """Q4-E-1: /support N gets the plain sender, so the buyer reply message is exactly what the owner copies
    (no added Next line); its owner line is still rendered by owner_reply. Everything else: _handle."""
    sm = _SUPPORT.match(str(text or ""))
    if sm and sm.group(1):
        owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if owner and str((ctx or {}).get("chat_id", "")) != owner:
            return None
        plain = dict(ctx or {})
        return owner_reply(lambda _text, view: _support(sm, dict(view, send_text=plain.get("send_text"))))(text, ctx)
    return _handle(text, ctx)


@owner_reply
def _handle(text, ctx):
    raw = str(text or "")
    sm = _SUPPORT.match(raw)
    if sm:
        owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if owner and str(ctx.get("chat_id", "")) != owner:
            return None
        return _support(sm, ctx)
    rm, qm = _REVIEWS.match(raw), _QUESTION.match(raw)
    if not rm and not qm:
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    import review_miner
    db = ctx.get("db_path")
    if qm:
        if not qm.group(1):
            return {"text": "Buyer question ela pampali: /question N <buyer maata>.\nNext: /reviews"}
        aid = int(qm.group(1))
        review_miner.add_item("owner_question", aid, qm.group(2), db_path=db, now=ctx.get("now"))
        review_miner.mine(db, ctx.get("now"))
        themes = review_miner.themes_of(qm.group(2))
        return {"text": f"Pack #{aid} buyer question save chesanu" + (f" (theme: {', '.join(themes)})." if themes else ".")
                        + "\nNext: /reviews lo tasks chudandi."}
    action = " ".join((rm.group(1) or "status").lower().split())
    if action in ("on", "off"):
        review_miner.set_on(action == "on", db)
    elif action.startswith("done"):
        n = int(action.split()[1])
        if not review_miner.close_task(n, db):
            return {"text": f"Task #{n} open lo ledu.\nNext: /reviews"}
    return {"text": review_miner.status_text(db)}
