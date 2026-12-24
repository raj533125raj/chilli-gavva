"""Telegram plugin: tg_books.py - the Amazon paperbacks (U1-G-1). The robot makes the files, the owner uploads.

  /books                      the shelf: ready, uploaded, live, sold, and what to upload next
  /books N                    front picture + one ZIP (inside.pdf, cover.pdf, UPLOAD.txt)
  /books N price [9.99]       what one sale leaves at three prices (private)
  /books N done [Amazon link] uploaded; with the link: live
  /books N sale [undo]        one more sale (or one less)
  /books N back               forget a wrong 'done'
  /books later | on           no Amazon account yet: be quiet | remind again
"""
from __future__ import annotations

import os
import re
import tempfile
import zipfile
from pathlib import Path

from tg_menu import owner_reply

PRIORITY = 12
COMMANDS = [
    {"cmd": "/books", "words": ["amazon books", "kdp books"], "category": "Sell",
     "help_en": "Amazon paperbacks: /books | /books N | /books N price | /books N done <link> | /books N sale",
     "help_te": "Amazon books: /books, /books N (files), /books N price, /books N done <link>, /books N sale"},
]
_RE = re.compile(r"^\s*(?:/books(?:@\w+)?|(?:amazon|kdp)\s+books)(?:\s+(.*?))?\s*$", re.I | re.S)
STATE = {"ready": "ready", "uploaded": "Amazon check lo", "live": "live"}


def _short(rows):
    return ", ".join(f"{r['n']} {r['title']}" for r in rows)


def overview(db, now):
    import kdp_desk
    shelf = [r for r in kdp_desk.shelf(db, now) if r["listed"]]
    by = {s: [r for r in shelf if r["state"] == s] for s in STATE}
    todo, left = kdp_desk.book_calendar(db, now), kdp_desk.left_this_week(db, now)
    sold = sum(r["sold"] for r in shelf)
    lines = [f"Amazon books {len(shelf)}: ready {len(by['ready'])}, Amazon check lo {len(by['uploaded'])}, live {len(by['live'])}, sales {sold}"]
    if by["uploaded"] or by["live"]:
        lines.append(" | ".join(f"{STATE[s]}: {_short(by[s])}" for s in ("live", "uploaded") if by[s]))
    if todo:
        more = f"; inka {len(todo) - 8} books tarvata" if len(todo) > 8 else ""
        lines.append("Upload order: " + _short(todo[:8]) + more)
    if todo and left:
        why = f" ({todo[0]['why']})" if todo[0]["why"] else ""
        lines.append(f"Ee vaaram inka {left} upload cheyochu, Amazon rule: vaaraniki 2 kotha books. Check ki 3-4 vaaralu padutundi.")
        lines.append(f"Next: /books {todo[0]['n']} pampandi{why}; files vastayi.")
    elif todo:
        lines.append("Ee vaaram 2 books ayipoyayi. Amazon malli Sunday nunchi teesukuntundi.")
        lines.append("Next: Sunday tarvata /books pampandi.")
    else:
        lines.append("Next: sale vaste /books N sale pampandi.")
    return "\n".join(lines)


def _price(n, value, now):
    import kdp_books
    import kdp_desk
    import kdp_rules
    from owner_private import OwnerPrivateText
    item, count = kdp_desk.shelf_item(n, now), kdp_desk.pages(n)
    best = kdp_desk.suggest(item["trim"], count)
    if value is None:
        table = kdp_desk.price_table(item["trim"], count)
    else:
        table = [(value, kdp_rules.royalty(value, item["trim"], count), value >= kdp_rules.RATE_LINE),
                 (best, kdp_rules.royalty(best, item["trim"], count), True)]
    lines = [f"{item['title']}, {count} pages. Amazon.com price -> oka sale ki meeku (tax mundu, dollars):",
             ", ".join(f"{p:.2f} -> {r:.2f}{'' if high else ' (takkuva rate)'}" for p, r, high in table)]
    if any(not high for _, _, high in table):
        lines.append(f"Jagratha: {kdp_rules.RATE_LINE:.2f} kanna takkuva pedithe Amazon 60 % badulu 50 % matrame istundi.")
    lines.append(f"Naa salaha: {best:.2f}. Sales entha vastayo cheppalenu.")
    lines.append(f"Next: /books {n} pampandi; files vastayi.")
    return OwnerPrivateText("\n".join(lines))


def make_zip(n, out_dir, now=None):
    """(front picture, zip) of one book; the ZIP goes only to the owner's chat, so the suggested price is inside."""
    import json
    import kdp_books
    import kdp_desk
    import kdp_listing
    item = kdp_desk.shelf_item(n, now)
    folder = kdp_books.build(n, out_dir, item.get("year"))
    data = json.loads((folder / "listing.json").read_text(encoding="utf-8"))
    best = kdp_desk.suggest(data["trim"], data["pages"])
    text = kdp_listing.upload_text(data, f"{best:.2f} USD (Amazon.com; the other countries fill in by themselves)")
    target = Path(out_dir) / f"amazon-book-{int(n):02d}-{item['key'].replace('_', '-')}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(folder / "interior.pdf", "inside.pdf")
        z.write(folder / "cover.pdf", "cover.pdf")
        z.writestr("UPLOAD.txt", text)
    return folder / "front.png", target, data


def _files(n, ctx):
    from owner_private import OwnerPrivateText
    if not callable(ctx.get("send_document")):
        return "Files ikkada pampadam kudaradu.\nNext: Telegram lo /books pampandi."
    with tempfile.TemporaryDirectory(prefix="kdp-books-") as tmp:
        front, pack, data = make_zip(n, tmp, ctx.get("now"))
        if callable(ctx.get("send_photo")):
            ctx["send_photo"](str(front), f"{data['title']}\nNext: kinda ZIP teravandi.")
        sent = ctx["send_document"](str(pack), f"Indulo 3 files unnayi: lopali pages, cover, UPLOAD.txt.\nNext: computer lo ZIP teravandi.")
    if sent is False:
        return f"ZIP vellaledu, internet problem undochu.\nNext: /books {n} malli pampandi."
    return OwnerPrivateText(f"{n}. {data['title']}: {data['pages']} pages, Amazon rules check OK.\n"
                            "Computer lo kdp.amazon.com teravandi. UPLOAD.txt lo prathi box ki emi rayalo varusaga undi.\n"
                            "Publish nokkedi meere. Robot Amazon lo emi cheyadu.\n"
                            f"Next: upload ayyaka /books {n} done pampandi.")


@owner_reply
def handle(text, ctx):
    m = _RE.match(str(text or ""))
    if not m:
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    import kdp_books
    import kdp_desk
    db, now, rest = ctx.get("db_path"), ctx.get("now"), (m.group(1) or "").strip()
    low = rest.lower()
    if low in ("", "list", "status"):
        return {"text": overview(db, now)}
    if low == "later":
        kdp_desk.note("quiet", "yes", db)
        return {"text": "Sare, Amazon books gurinchi gurthu cheyanu. Files ikkade untayi.\nNext: account ready ayyaka /books on pampandi."}
    if low == "on":
        kdp_desk.note("quiet", "no", db)
        return {"text": "Sare, vaaraniki okasari gurthu chestanu.\nNext: /books pampandi; list vastundi."}
    part = re.match(r"^(\d{1,3})(?:\s+(done|sale|price|back)(?:\s+(.*))?)?$", rest, re.I | re.S)
    if not part or not 1 <= int(part.group(1)) <= len(kdp_books.SHELF):
        return {"text": f"Aa book ledu. Books 1 nunchi {len(kdp_books.SHELF)} varaku unnayi.\nNext: /books pampandi; list vastundi."}
    n, action, more = int(part.group(1)), (part.group(2) or "").lower(), (part.group(3) or "").strip()
    title = kdp_desk.shelf_item(n, now)["title"]
    if not action:
        return {"text": _files(n, ctx)}
    if action == "price":
        value = re.fullmatch(r"\d{1,3}(?:\.\d{1,2})?", more)
        if more and (not value or not 0 < float(more) <= 250):
            return {"text": f"Price ila rayandi: /books {n} price 9.99\nNext: /books {n} price pampandi; naa salaha chudandi."}
        return {"text": _price(n, float(more) if more else None, now)}
    if action == "back":
        kdp_desk.mark(n, "back", db, now)
        return {"text": f"{title}: malli ready list lo pettanu.\nNext: /books pampandi; list vastundi."}
    if action == "sale":
        row = kdp_desk.rows(db).get(kdp_desk.shelf_item(n, now)["key"], {})
        if not row.get("uploaded_at"):
            return {"text": f"{title} inka upload ayinattu ledu.\nNext: mundu /books {n} done pampandi."}
        row = kdp_desk.mark(n, "sale", db, now, count=-1 if more.lower() == "undo" else 1)
        return {"text": f"{title}: mottham sales {row['sold']}.\nNext: tappu ayithe /books {n} sale undo pampandi."}
    if not more:
        kdp_desk.mark(n, "uploaded", db, now)
        return {"text": f"{title}: Amazon check lo undi, 3-4 vaaralu pattachu. Ee vaaram inka {kdp_desk.left_this_week(db, now)} book pampochu.\n"
                        f"Next: live ayyaka /books {n} done <Amazon link> pampandi."}
    link = kdp_desk.clean_link(more)
    if not link:
        return {"text": f"Adi Amazon book link la ledu. Book page teravandi, address copy cheyandi.\nNext: /books {n} done <Amazon link> pampandi."}
    kdp_desk.mark(n, "live", db, now, link)
    return {"text": f"{title}: live. Link save chesanu: {link}\nNext: sale vaste /books {n} sale pampandi."}
