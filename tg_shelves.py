"""Telegram plugin: tg_shelves.py - our eBooks and packs in other shops (V3-G). The robot makes the files, the owner uploads.

  /shelves                     every place: ready, uploaded, live
  /shelves go                  one task: cover, ZIP and copy page
  /shelves done [link]         uploaded; with the link of its page: live
  /shelves google|kindle|itch|pothi   work on this place now
  /shelves skip                no account there yet: next place
  /shelves price [book]        our price advice (private)
  /shelves sale itch 2         new sales; or paste the text of the shop's sales page
  /shelves back                forget a wrong 'done'
  /shelves later | on          be quiet | remind again
"""
from __future__ import annotations

import os
import re
import tempfile

from tg_menu import owner_reply

PRIORITY = 12
COMMANDS = [
    {"cmd": "/shelves", "words": ["shelves", "vere shops"], "category": "Sell",
     "help_en": "Other shops: /shelves | /shelves go | /shelves done <link> | /shelves skip | /shelves sale itch 2",
     "help_te": "Vere shops: /shelves, /shelves go (files), /shelves done <link>, /shelves skip, /shelves sale itch 2"},
]
_RE = re.compile(r"^\s*(?:/shelves(?:@\w+)?|shelves|vere\s+shops)(?:\s+(.*?))?\s*$", re.I | re.S)


def _left(place, db, now):
    import second_shelves as s
    n = s.left_this_week(place, db, now)
    return "" if n is None else f" Ee vaaram inka {n} pettochu."


def overview(db, now):
    import second_shelves as s
    counts, aside = s.counts(db), s.note("aside", db_path=db).split()
    lines = ["Vere shops: ready / check lo / live"]
    for kind, what in (("book", "eBooks"), ("pack", "Packs")):
        lines.append(f"{what}: " + ", ".join(f"{v['name']} {counts[p]['ready']}/{counts[p]['uploaded']}/{counts[p]['live']}" + (" (tarvata)" if p in aside else "")
                                               for p, v in s.PLACES.items() if v["kind"] == kind))
    lines.append(f"Sales: {s.sold(db)}")
    job = s.task(db, now)
    if job:
        return "\n".join(lines + [f"Next: /shelves go pampandi; {s.PLACES[job['place']]['name']} kosam {job['title']} files vastayi."])
    if aside:
        return "\n".join(lines + [f"Next: account ready ayyaka /shelves {aside[0]} pampandi."])
    return "\n".join(lines + ["Next: ee vaaram pani ayipoyindi, Sunday tarvata /shelves pampandi."])


def _go(ctx, db, now):
    import second_shelves as s
    job = s.task(db, now)
    if not job:
        return overview(db, now)
    if not callable(ctx.get("send_document")):
        return "Files ikkada pampadam kudaradu.\nNext: Telegram lo /shelves go pampandi."
    place = s.PLACES[job["place"]]
    with tempfile.TemporaryDirectory(prefix="shelves-") as tmp:
        cover, pack, page = s.files(job["place"], job["item"], tmp)
        if callable(ctx.get("send_photo")):
            ctx["send_photo"](str(cover), f"{job['title']} - {place['name']}\nNext: kinda files teravandi.")
        sent = ctx["send_document"](str(pack), "Upload files.\nNext: computer lo ZIP teravandi.")
        if sent is not False:
            ctx["send_document"](str(page), "Copy page: prathi box ki text undi.\nNext: browser lo teravandi.")
    if sent is False:
        return "ZIP vellaledu, internet problem undochu.\nNext: /shelves go malli pampandi."
    return (f"{place['name']}: {job['title']}. Files check OK.\n"
            f"{place['site']} lo meere sign in avvandi; copy page lo unna order lo pettandi.\n"
            f"Publish nokkedi meere. Account inka ledu ante /shelves skip.{_left(job['place'], db, now)}\n"
            "Next: upload ayyaka /shelves done pampandi.")


def _done(link, db, now):
    import second_shelves as s
    if link:
        place = s.place_of_link(link)
        if not place:
            return "Adi mana 4 shops lo page link la ledu. Mee book leda pack page teravandi, address copy cheyandi.\nNext: /shelves done <link> pampandi."
        waiting = [r for r in s.shelf(place, db) if r["state"] == "uploaded"]
        current = s.note("task", db_path=db).partition("|")
        last = s.note("last", db_path=db).partition("|")
        item = last[2] if last[0] == place and any(r["item"] == last[2] for r in waiting) else current[2] if current[0] == place else waiting[0]["item"] if len(waiting) == 1 else ""
        if not item:
            return f"{s.PLACES[place]['name']} lo ee link ki title teliyadu.\nNext: /shelves go pampandi; files vastayi."
        s.mark(place, item, "live", db, now, s.clean_link(place, link))
        return f"{s.titles(s.PLACES[place]['kind']).get(item, item)}: {s.PLACES[place]['name']} lo live. Link save chesanu.\nNext: tarvatadi kosam /shelves go pampandi."
    place, _, item = s.note("task", db_path=db).partition("|")
    if not item:
        return "Ippudu open pani ledu.\nNext: /shelves go pampandi; files vastayi."
    s.mark(place, item, "uploaded", db, now)
    return (f"{s.titles(s.PLACES[place]['kind']).get(item, item)}: {s.PLACES[place]['name']} check lo undi, {s.PLACES[place]['check']} pattachu.{_left(place, db, now)}\n"
            "Live ayyaka: /shelves done <page link>\nNext: tarvatadi kosam /shelves go pampandi.")


def _price(rest, db, now):
    import ebook_shelf
    import second_shelves as s
    from owner_private import OwnerPrivateText
    books = s.titles("book")
    key = next((k for k, t in books.items() if rest and rest.lower() in (k, t.lower())), "")
    job = s.task(db, now)
    if not rest and job and s.PLACES[job["place"]]["kind"] == "pack":
        return "Pack price: mana shop lo unna price ye ikkada kuda pettandi.\nNext: /prices pampandi; list vastundi."
    if rest and not key:
        return "Aa peru tho book ledu.\nNext: /shelves price pampandi."
    ebook, paper = ebook_shelf.price_advice(key or None)
    name = books[key] if key else "Prathi eBook"
    return OwnerPrivateText(f"{name}: eBook {ebook:.2f}, paper book {paper:.2f} (US dollars). Idi naa salaha; sales entha vastayo cheppalenu.\n"
                            "Google, Amazon, Pothi: anni chotla okate price pettandi.\nNext: /shelves go pampandi; files vastayi.")


def _sale(rest, db, now):
    import second_shelves as s
    place, number, total = s.read_sale(rest)
    if not place or number is None:
        return "Shop peru, sales number kavali. Ila rayandi: /shelves sale itch 2\nNext: /shelves sale pakkana shop peru, number pettandi."
    new = s.note_sale(place, number, total, db, now)
    name = s.PLACES[place]["name"]
    if not new:
        return f"{name}: kotha sales levu; mottham {s.sold(db, place)} mundhe raasanu.\nNext: /money chudandi."
    return f"{name}: {new} kotha sales raasanu, mottham {s.sold(db, place)}. Idi private.\nNext: /money chudandi; tappu ayithe /sales undo pampandi."


@owner_reply
def handle(text, ctx):
    m = _RE.match(str(text or ""))
    if not m:
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    import second_shelves as s
    db, now, rest = ctx.get("db_path"), ctx.get("now"), (m.group(1) or "").strip()
    word, _, more = rest.partition(" ") if "\n" not in rest.split(" ")[0] else (rest.split("\n")[0], "", rest.partition("\n")[2])
    word, more = word.lower(), more.strip()
    if word in ("", "list", "status"):
        return {"text": overview(db, now)}
    if word == "go":
        return {"text": _go(ctx, db, now)}
    if word == "done":
        return {"text": _done(more, db, now)}
    if word == "price":
        return {"text": _price(more, db, now)}
    if word in ("sale", "sales"):
        return {"text": _sale(more, db, now)}
    if word in s.PLACES:
        s.go_to(word, db)
        return {"text": f"Sare, ippudu {s.PLACES[word]['name']}.{_left(word, db, now)}\nNext: /shelves go pampandi; files vastayi."}
    if word == "skip":
        job = s.task(db, now)
        if not job:
            return {"text": overview(db, now)}
        s.put_aside(job["place"], db)
        return {"text": f"{s.PLACES[job['place']]['name']} tarvata chuddam. Account ready ayyaka: /shelves {job['place']}\nNext: vere shop kosam /shelves go pampandi."}
    if word == "back":
        place, _, item = s.note("last", db_path=db).partition("|")
        if not item or (place, item) not in s.rows(db):
            return {"text": "Marchadaniki emi ledu.\nNext: /shelves pampandi; list vastundi."}
        s.mark(place, item, "back", db, now)
        return {"text": f"{s.titles(s.PLACES[place]['kind']).get(item, item)}: malli ready list lo pettanu.\nNext: /shelves go pampandi; files vastayi."}
    if word in ("later", "on"):
        s.note("quiet", "yes" if word == "later" else "no", db)
        return {"text": "Sare, vere shops gurinchi gurthu cheyanu. Files ikkade untayi.\nNext: kavalante /shelves on pampandi." if word == "later"
                else "Sare, edaina marithe evening lo chepthanu.\nNext: /shelves go pampandi; files vastayi."}
    return {"text": "Adi naaku ardham kaledu. Ee shops unnayi: google, kindle, itch, pothi.\nNext: /shelves pampandi; list vastundi."}
