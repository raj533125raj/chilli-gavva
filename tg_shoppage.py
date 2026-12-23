"""Telegram plugin: tg_shoppage.py — /shoppage: the shop's own home page (T3-J-3).

/shoppage       two pictures (phone, computer) of the page; nothing changes on the store
/shoppage on    the owner's yes: the next robot run puts the page up (default OFF)
/shoppage off   the next robot run brings the old page back
"""
from __future__ import annotations

import os
import re
import tempfile

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/shoppage", "words": ["shop page", "shoppage on", "shoppage off"],
     "help_en": "Shop home page: two pictures; /shoppage on|off (OFF by default)",
     "help_te": "Shop home page: rendu pictures; /shoppage on|off (default OFF)"},
]
_RE = re.compile(r"^\s*(?:/shoppage(?:@\w+)?(?:\s+(on|off))?|shop\s*page(?:\s+(on|off))?)\s*$", re.IGNORECASE)


@owner_reply
def handle(raw, ctx):
    m = _RE.match(str(raw or ""))
    if not m:
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return {"text": "Shop page owner chat lo matrame."}
    import shop_page
    db, word = ctx.get("db_path"), (m.group(1) or m.group(2) or "").lower()
    info = shop_page.saved(db)
    if word:
        shop_page._save(db, wish=word, state="", told="", problem="", mark="")
        if word == "off" and not info.get("live"):
            return {"text": "Shop page: OFF. Store lo emi maradu.\nNext: picture kosam /shoppage pampandi."}
        if word == "off":
            return {"text": "Shop page: OFF. Next robot run lo paata home page malli vastundi.\nNext: evening card lo result chudandi."}
        return {"text": "Shop page: ON. Next robot run lo kotha home page pedtanu; products, price, links emi maaravu.\n"
                        "Next: evening card lo result chudandi (venakki kavalante /shoppage off)."}
    if not info.get("rows"):
        return {"text": "Shop page picture inka ledu; robot live products chusaka tayaru chestundi.\nNext: repu /shoppage pampandi."}
    with tempfile.TemporaryDirectory(prefix="shoppage-") as tmp:
        try:
            paths = shop_page.pictures(db, tmp, ctx.get("products_dir"))
        except (ImportError, OSError, ValueError):
            paths = []
        if not paths:
            return {"text": "Shop page picture ippudu geeyaleka poyanu.\nNext: konchem sepu tarvata /shoppage malli."}
        ctx["send_media_group"](paths, caption="Shop kotha home page: phone lo ila, computer lo ila")
    live = "ippudu live lo undi" if info.get("live") else "inka live lo ledu"
    ctx["send_text"](f"Shop home page ({len(info['rows'])} products) {live}.\nNext: nachithe /shoppage on, vaddu ante /shoppage off.",
                     keyboard=[["/shoppage on", "/shoppage off"]])
    return {"handled": True}
