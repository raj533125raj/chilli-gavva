"""Telegram plugin: tg_reviews.py — buyer feedback themes -> improvement tasks (CUK-1). Logic: review_miner.py.

  /reviews [status]          open improvement tasks (one per pack + theme)
  /reviews done N            task N is fixed
  /reviews on | off          the miner on/off
  /reviews start             U5-I: 20 free copies for honest first ratings (review_start.py)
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
     "help_te": "Buyer feedback themes + improvement tasks: /reviews | start | done N | on | off"},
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


_START = re.compile(r"^\s*/reviews(?:@\w+)?\s+(start|sent|answer)\b\s*(.*)$", re.IGNORECASE | re.DOTALL)


def _start(m, ctx):
    """U5-I: free copies for people who really try a pack: start N <free link> | sent N 10 <place> | answer N <words>."""
    import review_start
    word, rest, db = m.group(1).lower(), m.group(2).strip(), ctx.get("db_path")
    if not rest:
        return {"text": review_start.card_text(db)}
    parts = re.match(r"#?(\d+)\s+(.+)$", rest, re.DOTALL)
    if word == "start" and parts:
        found = review_start.invite(int(parts[1]), parts[2].strip(), db)
        if not found:
            return {"text": "Pack store lo undali, link Gumroad free link ayi undali (20 copies ayipothe inka vaddu).\nNext: /reviews start"}
        for text in found:
            ctx["send_text"](text)
        return {"text": "Modati message: group leda partner ki pampandi. Rendo message: oka vaaram tarvata pampandi.\n" + review_start.RULES
                + f"\nNext: pampaka /reviews sent {parts[1]} 10 <ekkada>"}
    if word == "sent" and parts and (many := re.match(r"(\d+)\s+(.+)$", parts[2])):
        count = review_start.sent(int(parts[1]), int(many[1]), many[2], db, ctx.get("now"))
        return {"text": (f"{count} copies note chesanu ✅ Motham {len(review_start.rows(db))}/{review_start.GOAL}." if count else
                         "Note cheyyaledu: rojuki 10, motham 20 matrame; pack store lo undali.") + f"\nNext: answer vaste /reviews answer {parts[1]} <maata>"}
    if word == "answer" and parts:
        themes = review_start.answered(int(parts[1]), parts[2], db, ctx.get("now"))
        if themes is None:
            return {"text": "Ee pack ki answer kosam wait chestunna copy ledu.\nNext: /reviews start"}
        ctx["send_text"](review_start.THANKS)
        return {"text": "Answer save chesanu" + (f" (marchalsindi: {', '.join(themes)})" if themes else "") + ". Paina thank-you copy chesi pampandi.\nNext: /reviews"}
    return {"text": f"Ila pampandi: /reviews {word} <Pack number> " + {"start": "<free link>", "sent": "10 <ekkada>", "answer": "<vaalla maata>"}[word] + "\nNext: /reviews start"}


def handle(text, ctx):
    """Q4-E-1: /support N gets the plain sender, so the buyer reply message is exactly what the owner copies
    (no added Next line); its owner line is still rendered by owner_reply. Everything else: _handle."""
    begin = _START.match(str(text or ""))
    if begin:
        owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        return _start(begin, ctx) if owner and str((ctx or {}).get("chat_id", "")) == owner else None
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
