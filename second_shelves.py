"""second_shelves.py - what stands where: our eBooks and packs in other shops (V3-G).

One task at a time: a place, one title, its finished folder. The owner uploads by hand and says what happened; that is written
to the private database only. Nothing here talks to a shop. Sales go into the private sales notes, so /money shows them.
Top-level imports stay free of Pillow: the public site asks book_links().
"""
import datetime as dt
import re
import sqlite3
import zipfile
from pathlib import Path

import guardrails

# Order = docs/V3-SHELVES.md. week: how many new titles a week (Amazon's limit; itch.io: our own, it forbids pages made in masses).
PLACES = {
    "google": {"name": "Google Play Books", "kind": "book", "shop": "google-play", "week": None, "check": "1 roju", "site": "play.google.com/books/publish",
               "say": r"google|play\s*books?", "link": r"https://play\.google\.com/store/books/details(?:/[^?#\s]*)?\?(?:[^#\s]*&)?id=([\w-]{6,40})(?:[&#]\S*)?", "clean": "https://play.google.com/store/books/details?id={}"},
    "kindle": {"name": "Amazon Kindle", "kind": "book", "shop": "kindle", "week": 2, "check": "1-3 rojulu", "site": "kdp.amazon.com", "say": r"kindle|amazon|kdp", "link": None, "clean": None},
    "itch": {"name": "itch.io", "kind": "pack", "shop": "itch", "week": 2, "check": "konni rojulu", "site": "itch.io", "say": r"itch(?:\.io)?",
             "link": r"https://([a-z0-9-]{1,60}\.itch\.io/[a-z0-9-]{1,90})/?(?:[?#]\S*)?", "clean": "https://{}"},
    "pothi": {"name": "Pothi.com", "kind": "book", "shop": "pothi", "week": None, "check": "1-2 rojulu", "site": "pothi.com", "say": r"pothi(?:\.com)?",
              "link": r"https://((?:store\.|www\.)?pothi\.com/[\w./-]{3,160}?)/?(?:[?#]\S*)?", "clean": "https://{}"},
}
STATES = ("ready", "uploaded", "live")


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS shelf_tasks (place TEXT, item TEXT, uploaded_at TEXT, live_at TEXT, url TEXT, PRIMARY KEY(place, item))")
    conn.execute("CREATE TABLE IF NOT EXISTS shelf_notes (name TEXT PRIMARY KEY, value TEXT)")
    return conn


def _now(now=None):
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    elif not isinstance(now, dt.datetime):
        now = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def note(name, value=None, db_path=None):
    with connect(db_path) as conn:
        if value is not None:
            conn.execute("INSERT INTO shelf_notes VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (name, str(value)))
        row = conn.execute("SELECT value FROM shelf_notes WHERE name=?", (name,)).fetchone()
    return row[0] if row else ""


# ---- what we have --------------------------------------------------------------------------------------------

def packs(products_dir=None):
    """{key: folder} of our finished packs that have a hand-written page, best first."""
    import sell_ready
    import selltest
    import shelf_export
    found = [p for _i, _t, p in sorted(sell_ready.find_all_ready_packs(str(selltest.products_root(products_dir))), key=lambda r: str(r[2]))]
    return dict(shelf_export.choose("itch", found))


def titles(kind):
    """{key: title} of everything that could go to a place of this kind."""
    if kind == "book":
        import ebook_kit
        import ebook_words
        return {k: ebook_kit.load(k)["meta"]["title"] for k in ebook_words.BOOKS}
    import shelf_export_words
    return {row[0]: row[1] for row in shelf_export_words.PACKS}


def rows(db_path=None):
    with connect(db_path) as conn:
        return {(r[0], r[1]): {"uploaded_at": r[2] or "", "live_at": r[3] or "", "url": r[4] or ""}
                for r in conn.execute("SELECT place, item, uploaded_at, live_at, url FROM shelf_tasks")}


def shelf(place, db_path=None, products_dir=None, have=None):
    """[{item, title, state, url}] for one place: what stands there already first, then what can go there now."""
    kind, done = PLACES[place]["kind"], rows(db_path)
    names = titles(kind)
    items = list(names) if kind == "book" else list(have if have is not None else packs(products_dir))
    items += [i for p, i in done if p == place and i not in items]
    out = []
    for item in items:
        row = done.get((place, item), {})
        out.append({"item": item, "title": names.get(item, item), "url": row.get("url", ""), "state": "live" if row.get("live_at") else "uploaded" if row.get("uploaded_at") else "ready"})
    return out


def counts(db_path=None, products_dir=None):
    """{place: {ready, uploaded, live}}"""
    have, out = packs(products_dir), {}
    for place in PLACES:
        states = [r["state"] for r in shelf(place, db_path, have=have)]
        out[place] = {s: states.count(s) for s in STATES}
    return out


# ---- one task at a time ----------------------------------------------------------------------------------------

def left_this_week(place, db_path=None, now=None):
    """How many titles may still go to this place this week; None = no limit."""
    most = PLACES[place]["week"]
    if most is None:
        return None
    day = _now(now)
    start = (day - dt.timedelta(days=(day.weekday() + 1) % 7)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")
    return max(0, most - sum(1 for (p, _i), r in rows(db_path).items() if p == place and r["uploaded_at"] >= start))


def task(db_path=None, now=None, products_dir=None):
    """The one thing to upload now: {place, item, title}, or None. It stays the same until it is done or its place is put aside."""
    have, aside = packs(products_dir), set(note("aside", db_path=db_path).split())
    current = note("task", db_path=db_path)
    first = current.partition("|")[0] or note("place", db_path=db_path)
    for place in sorted(PLACES, key=lambda p: p != first):                      # stay where the owner is signed in
        if place in aside or left_this_week(place, db_path, now) == 0:
            continue
        ready = [r for r in shelf(place, db_path, have=have) if r["state"] == "ready"]
        if ready:
            row = next((r for r in ready if f"{place}|{r['item']}" == current), ready[0])
            note("task", f"{place}|{row['item']}", db_path)
            return {"place": place, "item": row["item"], "title": row["title"]}
    note("task", "", db_path)
    return None


def go_to(place, db_path=None):
    """The owner wants to work on this place now."""
    aside = set(note("aside", db_path=db_path).split()) - {place}
    note("aside", " ".join(sorted(aside)), db_path)
    note("place", place, db_path)
    note("task", "", db_path)


def put_aside(place, db_path=None):
    aside = set(note("aside", db_path=db_path).split()) | {place}
    note("aside", " ".join(sorted(aside)), db_path)
    note("task", "", db_path)


def mark(place, item, what, db_path=None, now=None, link=""):
    """what: 'uploaded', 'live' (with link), 'back' (forget a mistake)."""
    stamp = _now(now).isoformat(timespec="seconds")
    with connect(db_path) as conn:
        if what == "back":
            conn.execute("DELETE FROM shelf_tasks WHERE place=? AND item=?", (place, item))
        elif what in ("uploaded", "live"):
            conn.execute("INSERT OR IGNORE INTO shelf_tasks(place, item) VALUES(?,?)", (place, item))
            conn.execute("UPDATE shelf_tasks SET uploaded_at=COALESCE(uploaded_at, ?) WHERE place=? AND item=?", (stamp, place, item))
            if what == "live":
                conn.execute("UPDATE shelf_tasks SET live_at=COALESCE(live_at, ?), url=? WHERE place=? AND item=?", (stamp, link, place, item))
        else:
            raise ValueError(what)
    note("place", place, db_path)
    if what != "back":
        note("last", f"{place}|{item}", db_path)
    if note("task", db_path=db_path) == f"{place}|{item}":
        note("task", "", db_path)


def clean_link(place, text):
    """The plain public address of a page in this shop (no tracking words), or ''."""
    text = str(text or "").strip()
    if place == "kindle":
        import kdp_desk
        return kdp_desk.clean_link(text)
    m = re.fullmatch(PLACES[place]["link"], text, re.I)
    return PLACES[place]["clean"].format(m[1]) if m else ""


def place_of_link(text):
    return next((p for p in PLACES if clean_link(p, text)), "")


def book_links(db_path=None):
    """{book key: {shop name: link}} of books the owner marked as live; the public book pages show these buttons."""
    out = {}
    try:
        for (place, item), row in rows(db_path).items():
            if PLACES.get(place, {}).get("kind") == "book" and row["live_at"] and clean_link(place, row["url"]):
                out.setdefault(item, {})[PLACES[place]["name"]] = clean_link(place, row["url"])
    except sqlite3.Error:
        return {}
    return out


# ---- files -------------------------------------------------------------------------------------------------------

def files(place, item, out_dir, products_dir=None):
    """(cover picture, ZIP of the folder, copy page) for one task, freshly built and checked."""
    out = Path(out_dir)
    if PLACES[place]["kind"] == "book":
        import ebook_shelf
        folder = ebook_shelf.build(item, out / "work") / PLACES[place]["shop"]
        cover = folder / "cover.jpg"
    else:
        import shelf_export
        folder = shelf_export.make(packs(products_dir)[item], PLACES[place]["shop"], out / "work" / item)
        cover = folder / "pictures" / "01-cover.png"
    name = f"{place}-{re.sub(r'[^a-z0-9]+', '-', item.lower()).strip('-')}"
    target = out / f"{name}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.name != "fields.json":                   # that file is only for our own checker
                z.write(path, f"{name}/{path.relative_to(folder)}")
    page = out / f"{name}-copy-page.html"                                      # alone on a phone: without the small pictures of the folder
    page.write_text(re.sub(r'<div class="pics">.*?</div>', "", (folder / "UPLOAD.html").read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    return cover, target, page


# ---- sales -------------------------------------------------------------------------------------------------------

def sold(db_path=None, place=None):
    """Sales the owner told us about, all places or one."""
    import sales_ledger
    names = {sales_ledger.normalize_store(PLACES[p]["name"]) for p in ([place] if place else PLACES)}
    conn = sales_ledger.get_db_connection(db_path)
    try:
        return sum(int(n or 0) for store, n in conn.execute("SELECT store, SUM(count) FROM sales GROUP BY store") if store in names)
    finally:
        conn.close()


def read_sale(text):
    """(place, number, is it the total?) from 'itch 2' or from the text of a shop's sales page. A part that is not clear is '' or None."""
    text = str(text or "")
    place = next((p for p, v in PLACES.items() if re.search(rf"\b(?:{v['say']})\b", text, re.I)), "")
    rest = text
    for v in PLACES.values():
        rest = re.sub(rf"\b(?:{v['say']})\b", " ", rest, flags=re.I)
    word = r"(?:units?(?:\s+sold)?|copies|sold|sales|purchases|orders|total)"
    found = [int(n) for n in re.findall(rf"\b{word}\b[ \t:=-]*\n?[ \t]*(\d{{1,5}})(?![\d.,/%])", rest, re.I)]
    found += [int(n) for n in re.findall(rf"(?<![\d.,/$\u20b9\u20ac\u00a3])(\d{{1,5}})[ \t]+{word}\b", rest, re.I)]
    if found:
        return place, found[0] if len(set(found)) == 1 else None, True
    plain = re.fullmatch(r"\s*(\d{1,3})\s*", rest)
    return place, int(plain[1]) if plain else None, False


def note_sale(place, number, total, db_path=None, now=None):
    """Writes new sales into the private sales notes. total=True: only what is more than we already had. Returns how many are new."""
    import sales_ledger
    new = number - sold(db_path, place) if total else number
    if new > 0:
        sales_ledger.record_sale("shelf-" + place, PLACES[place]["name"], new, _now(now), "", db_path=db_path)
    return max(0, new)


# ---- one quiet line --------------------------------------------------------------------------------------------------

def _news(db_path):
    done = rows(db_path).values()
    live = sum(1 for r in done if r["live_at"])
    return {"ready": int(note("ready", db_path=db_path) or 0), "upload": sum(1 for r in done if r["uploaded_at"]) - live, "live": live, "sales": sold(db_path)}


def run(db_path=None, now=None, products_dir=None):
    """Once per robot run: count what is ready. Sends nothing itself."""
    ready = len(packs(products_dir)) + len(titles("book"))
    note("ready", ready, db_path)
    return ready


def evening_line(db_path=None, now=None):
    if note("quiet", db_path=db_path) == "yes" or not note("ready", db_path=db_path):
        return ""
    news = _news(db_path)
    if repr(news) == note("told", db_path=db_path):
        return ""
    if not news["upload"] and not news["live"]:
        return f"Vere shops kosam {news['ready']} titles ready. Modatidi: /shelves go. Ippudu vaddu ante: /shelves later"
    return f"Vere shops: check lo {news['upload']}, live {news['live']}, sales {news['sales']}. Tarvatadi: /shelves go"


def mark_reported(db_path=None):
    note("told", repr(_news(db_path)), db_path)
