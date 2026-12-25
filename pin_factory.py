"""Pins for Pinterest without a token (job U3): ready pictures and texts, six boards, a feed for each board that grows every day.

  words      pin_words.entries(): three pins for each free page (calendars, printables, tools, topics, guides).
  pictures   draw(entry) makes 1000 x 1500 pictures. tools/make_u3_assets.py commits them in site_assets/pins with pins.json;
             pins of the shop's packs are drawn in the robot's own run (pack_pins), because only the robot has the packs.
  days       release(): PER_DAY new pins a day (less when the stock gets small, never none while there is stock), season first
             until 15 January, every board in turn. A pin is released once and only when its page is online.
  feeds      build(): site/boards/<board>.xml, RSS 2.0 with enclosure, oldest first. Pinterest reads it after the owner has
             connected it; the robot posts nothing.
"""
import datetime as dt
import hashlib
import html
import json
import logging
import re
from email.utils import format_datetime
from pathlib import Path

import pin_words as words

LOG = logging.getLogger("pin_factory")
ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "site_assets" / "pins"
INDEX = ASSETS / "pins.json"
FOLDER = "boards"
STATE_KEY, TOLD_KEY, PAGES_KEY = "pin_factory_released", "pin_factory_told", "pin_factory_pages"
W, H = 1000, 1500
PER_DAY, SLOW_BELOW = 10, 150
FEED_MAX = 200               # newest items that stay in one feed
SEASON_END = "2027-01-15"
MIN_WORDS_PX = 44
UTM = "utm_source=pinterest&utm_medium=social&utm_campaign="
# (background, strong colour, ink) for each board; the pin number chooses one.
COLORS = {
    "calendars-2027": (("#e7f1f3", "#1b6272"), ("#fdf0e6", "#9c4312"), ("#eef2e4", "#4b6321"), ("#f3ecf6", "#59397c"), ("#fbe9e7", "#a13a22")),
    "budget": (("#e6f0ea", "#175749"), ("#fbf1dc", "#7a5410"), ("#e8eef7", "#2a4379")),
    "debt-savings": (("#fbe9e3", "#8a3a26"), ("#e9f3ef", "#1d6b57"), ("#f5eefa", "#6a3d8a")),
    "job-search": (("#e8edf7", "#2a4379"), ("#fdf1e5", "#9a4a17"), ("#e8f2f1", "#1d5f63")),
    "small-business": (("#f7efdf", "#6a4a14"), ("#e6eff0", "#21525e"), ("#f8e8ea", "#8c2f45")),
    "study-habits": (("#f1eaf7", "#59397c"), ("#e8f3ea", "#2c6636"), ("#fdeee6", "#984012")),
}
INK = "#1d2b2a"
# Every month calendar has its own colour, January to December: the twelve pages look alike, the pins must not.
MONTH_COLORS = (("#e4eff8", "#1f5a8a"), ("#fae8f0", "#97305f"), ("#e6f4e8", "#256b3a"), ("#eee9fa", "#5a3da0"), ("#fdeae4", "#ab3a1e"), ("#e2f4f2", "#0f6661"),
                ("#fdf0d8", "#865200"), ("#f0f4dc", "#54640f"), ("#f3e9e2", "#74452b"), ("#fde9d8", "#a5470b"), ("#eaecf0", "#3f4a60"), ("#fbe5e5", "#9b1f2c"))


# ---- sheets: the real page, large ------------------------------------------------------------------------
class Sheet:
    """A white page with the page's own words, drawn with the shop's fonts."""

    def __init__(self, width=900, height=1120):
        from PIL import Image, ImageDraw
        self.image = Image.new("RGB", (width, height), "#ffffff")
        self.draw, self.w, self.h, self.y = ImageDraw.Draw(self.image), width, height, 48

    def text(self, value, size=38, weight="regular", color=INK, x=52, gap=14, width=None, mark=""):
        """A paragraph; False (and nothing drawn) when it does not fit any more."""
        import mockups
        import pin_ready
        fnt = mockups.font(weight, size)
        room = (width or self.w - 52) - x - (54 if mark else 0)
        lines = pin_ready.wrap(mockups.plain(value), fnt, room)
        step = round(size * 1.28)
        if self.y + step * len(lines) > self.h - 40:
            return False
        if mark == "box":
            self.draw.rectangle((x, self.y + 6, x + 32, self.y + 38), outline="#175749", width=3)
        elif mark:
            self.draw.text((x, self.y), mark, font=mockups.font("bold", size), fill="#a13a22")
        for n, line in enumerate(lines):
            self.draw.text((x + (54 if mark else 0), self.y + n * step), line, font=fnt, fill=color)
        self.y += step * len(lines) + gap
        return True

    def pair(self, head, body, size=36, head_size=40, gap=22, **more):
        """A heading with its text: both, or none of them."""
        start = self.y
        if self.text(head, head_size, "bold", gap=6) and self.text(body, size, gap=gap, **more):
            return True
        self.draw.rectangle((0, start, self.w, self.h), fill="#ffffff")
        self.y = start
        return False

    def rule(self):
        self.draw.line((52, self.y, self.w - 52, self.y), fill="#cfd8d2", width=3)
        self.y += 22

    def table(self, head, rows, size=36):
        import mockups
        import pin_ready
        cols, room = len(head), self.w - 104
        if cols >= 6:
            head = [str(h)[:3] if str(h).endswith("day") else h for h in head]
        first = {1: 1.0, 2: 0.58, 3: 0.46}.get(cols, 1 / cols)
        widths = [room * first] + [room * (1 - first) / max(1, cols - 1)] * (cols - 1)
        size = size if cols <= 3 else 30
        # Smaller letters rather than a word cut in two.
        while size > 18 and any(mockups.font("bold" if n == 0 else "regular", size).getlength(word) > w - 16
                                for n, row in enumerate([head] + list(rows)) for c, w in zip(row, widths) for word in mockups.plain(str(c)).split()):
            size -= 1
        for n, row in enumerate([head] + list(rows)):
            fnt = mockups.font("bold" if n == 0 else "regular", size)
            cells = [pin_ready.wrap(mockups.plain(str(c)), fnt, int(w - 16)) for c, w in zip(row, widths)]
            height = max(len(c) for c in cells) * round(size * 1.28) + 26
            if self.y + height > self.h - 40:
                return
            x = 52
            for cell, w in zip(cells, widths):
                for k, line in enumerate(cell):
                    self.draw.text((x + 4, self.y + 12 + k * round(size * 1.28)), line, font=fnt, fill=INK)
                x += w
            self.y += height
            self.draw.line((52, self.y, self.w - 52, self.y), fill="#cfd8d2", width=2)

    def done(self):
        """The page ends below its last line."""
        return self.image.crop((0, 0, self.w, max(500, min(self.h, self.y + 34))))


def _article(slug):
    import site_articles
    return next(a for a in site_articles.load() if a["slug"] == slug)


def _list_sheet(title, rows, mark="box", lead=""):
    page = Sheet()
    page.text(title, 50, "bold", "#175749", gap=20)
    page.rule()
    if lead:
        page.text(lead, 36, gap=22)
    for n, row in enumerate(rows, 1):
        if not page.text(row, 38, mark=mark if mark == "box" else f"{n}.", gap=18):
            break
    return page.done()


def sheet_picture(name):
    """The picture of the real page behind a pin (see pin_words)."""
    kind, _, rest = name.partition(":")
    if kind.startswith("v2-"):
        import pin_words_templates
        return pin_words_templates.picture(name)
    if kind == "list" and rest == "kit":
        import january_kit
        import free_printables
        short = {p["slug"]: p["short"] for p in free_printables.PRINTABLES}
        return _list_sheet("January kit", [short[s] + ": " + line for s, _f, line in january_kit.PAGES])
    if kind == "list":
        import holidays_2027 as hol
        page = Sheet(900, 1180)
        page.text(f"{hol.COUNTRIES[rest]} 2027", 50, "bold", "#175749", gap=16)
        page.rule()
        rows = hol.holidays(rest)
        size = 40 if len(rows) <= 12 else 32 if len(rows) <= 18 else 27
        for h in rows:
            y = page.y
            page.text(f"{h.day:%a} {h.day.day} {h.day:%b}", size, "bold", "#a13a22", gap=8)
            page.y = y
            page.text(hol.label(h), size, x=52 + round(size * 7.1), gap=8)
        return page.done()
    if kind == "steps":
        import free_printables
        import free_tools
        what, slug = rest.split("/")
        item = next(i for i in (free_printables.PRINTABLES if what == "printable" else free_tools.TOOLS) if i["slug"] == slug)
        return _list_sheet("How to use it", item["use"] if what == "printable" else item["steps"], "1", item["short"] + ": " + item["line"])
    if kind == "faq":
        import free_tools
        item = next(i for i in free_tools.TOOLS if i["slug"] == rest.split("/")[1])
        page = Sheet()
        page.text("Questions", 50, "bold", "#175749", gap=20)
        page.rule()
        for q, a in item["faq"]:
            if not page.pair(q, a, gap=26):
                break
        return page.done()
    if kind == "text":
        import topic_pages
        slug, n = rest.split("/")
        part = topic_pages.PAGES[slug]["parts"][int(n)]
        page = Sheet()
        page.text(part[0], 50, "bold", "#175749", gap=20)
        page.rule()
        for text in part[1:]:
            for s in words.sentences(text):
                if not page.text(s, 38, gap=12):
                    return page.done()
        return page.done()
    if kind.startswith("guide"):
        slug, _, n = rest.partition("/")
        article = _article(slug)
        lead, parts = words.guide_parts(article)
        if kind == "guide-steps":
            steps = [p for p in parts if re.match(r"(?:Step|Part|Rule|Week|Way) \d", p[0])]
            return _list_sheet(article["title"].split(":")[0], [x[:1].upper() + x[1:] for x in (words.plain_head(p[0]) for p in (steps if len(steps) >= 3 else words.list_parts(parts)))])
        page = Sheet()
        if kind == "guide":
            page.text(article["title"].split(":")[0], 52, "bold", "#175749", gap=20)
            page.rule()
            rows = [(lead, None)] + [(p[0], " ".join(p[1][:2]) or "; ".join(p[2][:2])) for p in parts]
            page.text(rows[0][0], 36, gap=22)
            for a, b in rows[1:]:
                if not page.pair(a, b, 34):
                    break
            return page.done()
        heading, plain, bullets = parts[int(n)]
        page.text(heading, 50, "bold", "#175749", gap=20)
        page.rule()
        for s in plain:
            if not page.text(s, 38, gap=12):
                break
        for b in bullets:
            if not page.text(b, 38, mark="–", gap=14):
                break
        if page.y < 560:   # a short part: the next one follows on the page, as it does in the guide
            for other in parts[int(n) + 1:] or parts[:1]:
                if not page.pair(other[0], " ".join(other[1][:2] or other[2][:2])):
                    break
        return page.done()
    raise ValueError("unknown sheet " + name)


# ---- the three designs -------------------------------------------------------------------------------------
def _rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def month_color(pin):
    import calendar_pages
    found = re.fullmatch(r"cal-([a-z]+)-\d", pin)
    return MONTH_COLORS[calendar_pages.SLUGS.index(found[1])] if found and found[1] in calendar_pages.SLUGS else None


def draw(entry, page, number):
    """(picture, text blocks). page = PIL picture of the real page. Design by the pin's place: band, panel or tilted page."""
    import pin_ready
    from PIL import Image, ImageFilter
    colors = COLORS[entry["board"]]
    bg, strong = (_rgb(c) for c in month_color(entry["id"]) or colors[number % len(colors)])
    white, ink = (255, 255, 255), _rgb(INK)
    cv = pin_ready.Canvas(W, H, bg)
    S = pin_ready.SAFE
    sizes = (92, 86, 80, 74, 68, 62, 56)
    design = entry.get("design", number % 3)

    def place(box, angle=0):
        x0, y0, x1, y1 = box
        scale = min((x1 - x0) / page.width, (y1 - y0) / page.height)
        sheet = page.resize((round(page.width * scale), round(page.height * scale)), Image.Resampling.LANCZOS).convert("RGBA")
        if angle:
            sheet = sheet.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        shade = Image.new("RGBA", (sheet.width + 60, sheet.height + 60), ink + (0,))
        shade.paste(Image.new("RGBA", sheet.size, ink + (90,)), (30, 38), sheet.getchannel("A").point(lambda a: 255 if a else 0))
        shade = shade.filter(ImageFilter.GaussianBlur(12))
        x, y = x0 + (x1 - x0 - sheet.width) // 2, y0 + (y1 - y0 - sheet.height) // 2
        cv.image.paste(shade, (x - 30, y - 30), shade)
        cv.image.paste(sheet, (x, y), sheet)

    def height(text, weight, width, lines, options):
        size, rows = pin_ready.fit_block(text, weight, width, lines, options)
        return pin_ready.line_height(size) * len(rows)
    S, inner = S + 6, W - 2 * S - 12          # a little inside the safe line: letters may lean out
    if design == 0:      # colour band on top, the page below
        tall = height(entry["headline"], "bold", inner, 4, sizes)
        band = S + 20 + tall + 26 + 60 + 34
        cv.rect((0, 0, W, band), strong)
        y = cv.text("title", entry["headline"], S, S + 14, inner, "bold", sizes, 4, white, strong)
        cv.text("note", entry["note"], S, y + 20, inner, "semibold", (48, 44), 1, white, strong)
        place((S, band + 40, W - S, H - 140))
        cv.text("footer", "Chilli Gavva", S, H - 118, inner, "bold", (44,), 1, strong, bg)
    elif design == 1:    # the page on top, a panel with the words below
        tall = height(entry["headline"], "bold", inner, 4, sizes)
        panel = H - (tall + 60 + 46 + 100 + 60)
        place((S, 56, W - S, panel - 44))
        cv.rect((0, panel, W, H), strong)
        y = cv.text("title", entry["headline"], S, panel + 40, inner, "bold", sizes, 4, white, strong)
        cv.text("note", entry["note"], S, y + 16, inner, "semibold", (46, 44), 1, white, strong)
        cv.text("footer", "Chilli Gavva", S, H - 118, inner, "bold", (44,), 1, white, strong)
    else:                # dark words on the light ground, a tilted page, a strip at the bottom
        y = cv.text("title", entry["headline"], S, S + 10, inner, "bold", sizes, 4, strong, bg)
        cv.rect((S, y + 14, S + 150, y + 24), strong)
        place((S + 10, y + 60, W - S - 10, H - 180), 3 if number % 2 else -3)
        cv.rect((0, H - 142, W, H), strong)
        cv.text("note", entry["note"], S, H - 124, inner, "semibold", (48, 44), 1, white, strong)
    return cv.image, cv.blocks


def save_jpeg(image, path, limit=90 * 1024):
    for quality in (76, 68, 60, 52, 44):
        image.save(path, "JPEG", quality=quality, optimize=True, progressive=True)
        if Path(path).stat().st_size <= limit:
            break


def problems(entry, blocks):
    """Reasons a pin must not be used ([] = good)."""
    import pin_ready
    import selltest_site
    out = pin_ready.check_layout(blocks, W, H, entry["id"])
    out += [f"{entry['id']}: words smaller than {MIN_WORDS_PX}" for b in blocks if b["size"] < MIN_WORDS_PX]
    for key, limit in (("title", words.TITLE_MAX), ("description", words.TEXT_MAX), ("headline", 90), ("note", 50)):
        out += pin_ready.text_problems(entry[key], entry["id"] + " " + key, limit)
    try:
        selltest_site.public_check(entry["title"] + " " + entry["description"])
    except ValueError:
        out.append(entry["id"] + ": money or private data")
    return out


# ---- which pin on which day ----------------------------------------------------------------------------------
def pins():
    """The committed pins ([] when the file is missing)."""
    try:
        rows = json.loads(INDEX.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get("id") and r.get("board") in words.BOARDS]


def quota(left):
    """New pins today: PER_DAY; with a small stock a fifteenth of it, so that the feeds keep moving for weeks."""
    return min(PER_DAY, left) if left > SLOW_BELOW else min(left, max(1, -(-left // 15)))


def order(rows, released, day, boost=()):
    """Waiting pins in the order they go out: seasonal first until SEASON_END (boost = page beginnings that lead this month),
    every board in turn, and no page twice in a row."""
    counts = {}
    for row in released:
        counts[row["page"]] = counts.get(row["page"], 0) + 1
    month = dt.date.fromisoformat(day).month

    def rank(row):
        season = 0 if day <= SEASON_END and row.get("season") else 1
        lead = 0 if any(row["page"].startswith(b) for b in boost) else 1
        ahead = 0
        found = re.match(r"cal-(?:\w\w-m)?(\w+)", row["id"])
        if row["id"].startswith("cal-") and found:      # the next months first, the months of the year in turn
            import calendar_pages
            name = found[1]
            number = int(name) if name.isdigit() else calendar_pages.SLUGS.index(name) + 1 if name in calendar_pages.SLUGS else 0
            ahead = (number - 1 if day < "2027-01-01" else (number - month) % 12) if number else 0
        return (season, lead, counts.get(row["page"], 0), ahead)
    waiting = {}
    for row in sorted(rows, key=lambda r: rank(r) + (hashlib.sha256(r["id"].encode()).hexdigest(),)):
        waiting.setdefault((rank(row)[0], row["board"]), []).append(row)
    out, begun = [], {row["board"] for row in released}
    for key in sorted(waiting):      # a board without any pin comes first: the owner can only connect a feed with a pin
        if key[1] not in begun:
            begun.add(key[1])
            out.append(waiting[key].pop(0))
    for season in (0, 1):      # one pin of each board, then again
        lists = [waiting[k] for k in sorted(waiting) if k[0] == season]
        while any(lists):
            out += [rows_.pop(0) for rows_ in lists if rows_]
    return out


def boost_pages(day):
    try:
        import page_calendar
    except ModuleNotFoundError:
        return ()
    return tuple(page_calendar.pin_pages(dt.date.fromisoformat(day)))


def release(rows, db_path=None, now=None):
    """Release today's pins (one time a day). rows = pins whose page is online. Returns {id: day} of all released pins."""
    import gumroad_autolist as auto
    day = auto.local_day(now)
    state = {k: v for k, v in (auto.get(STATE_KEY, {}, db_path) or {}).items() if isinstance(v, str)}
    if day in state.values():
        return state
    known = {r["id"]: r for r in rows}
    waiting = [r for r in rows if r["id"] not in state]
    line = order(waiting, [known[i] for i in state if i in known], day, boost_pages(day))
    pages, first, again = set(), [], []
    for row in line:      # ten different pages on one day, as long as there are ten
        (again if row["page"] in pages else first).append(row)
        pages.add(row["page"])
    busy = day <= SEASON_END and any(r.get("season") for r in line)
    first = [r for n, r in enumerate(line) if r in first and n < 4 * PER_DAY and (r.get("season") or not busy or n < len(words.BOARDS))]
    for row in (first + [r for r in line if r not in first])[:quota(len(waiting))]:
        state[row["id"]] = day
    auto.put(STATE_KEY, state, db_path)
    return state


# ---- pins of the shop's packs ----------------------------------------------------------------------------------
def pack_pins(site, models, products):
    """Three pins for each pack that has a page: cover and real preview pages, the pack's own checked words. Drawn in the robot's
    own run (Pillow); the publishing job has no Pillow and uses the finished files."""
    import pin_ready
    import pinterest_rss
    import site_extras
    if not products:
        return []
    folder = Path(products) / "pin-factory"
    index = folder / "packs.json"
    try:
        old = {r["id"]: r for r in json.loads(index.read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError):
        old = {}
    try:
        from PIL import Image
    except ImportError:
        Image = None
    rows = []
    for n, model in enumerate(models):
        aid = model.get("pack_id")
        if aid is None or not model.get("url"):
            continue
        try:
            title, text = pinterest_rss.honest_text(model)
        except ValueError:
            continue
        shots = [p for p in [Path(site) / f"listed-{aid}" / name for name in ("preview-1.png", "preview-2.png", "cover.png")] if p.is_file()]
        parts = words.sentences(text)
        topic = site_extras.model_topic(model)
        for k, (note, tail) in enumerate((("See the real pages first", "Look at the real pages before you choose."), ("Digital download", "You print it or fill it in yourself."),
                                          ("Made to be used", "The page shows every file in the pack."))):
            if k >= len(shots):
                break
            head = [title, f"Inside: {title}", f"{title}: a closer look"][k]
            entry = dict(id=f"pack-{int(aid)}-{k + 1}", page=f"listed-{int(aid)}", board=words.board_of(topic, title), season="2027" in title, design=k,
                         headline=pin_ready.cut(head, 80), note=note, title=pin_ready.cut(head, words.TITLE_MAX),
                         description=words.join(f"{title}.", " ".join(parts[k:] + parts[:k]), tail))
            source = hashlib.sha256(shots[k].read_bytes() + json.dumps(entry, sort_keys=True).encode()).hexdigest()[:16]
            path = folder / (entry["id"] + ".jpg")
            row = old.get(entry["id"])
            if not (row and row.get("source") == source and path.is_file()):
                if Image is None:
                    continue
                try:
                    with Image.open(shots[k]) as opened:
                        image, blocks = draw(entry, opened.convert("RGB"), n + k)
                except (OSError, ValueError):      # an unreadable picture, or words that do not fit
                    continue
                if problems(entry, blocks):
                    continue
                folder.mkdir(parents=True, exist_ok=True)
                save_jpeg(image, path)
                data = path.read_bytes()
                row = dict({x: entry[x] for x in ("id", "page", "board", "season", "headline", "title", "description")}, source=source, bytes=len(data),
                           mark=hashlib.sha256(data).hexdigest()[:12])
            rows.append(row)
    if Image is not None and rows != list(old.values()):
        folder.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    return rows


# ---- feeds ---------------------------------------------------------------------------------------------------------
def feed_xml(board, base, items):
    """RSS 2.0 as Pinterest asks for it: picture as enclosure and media:content, link on the claimed address."""
    e = lambda v: html.escape(str(v), quote=True)
    name, about = words.BOARDS[board]
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">', "<channel>",
           f"<title>{e(name)}</title>", f"<link>{e(base)}/</link>", f"<description>{e(about)}</description>", "<language>en</language>"]
    for it in items:
        date = format_datetime(dt.datetime.fromisoformat(it["day"] + "T07:00:00+00:00") + dt.timedelta(minutes=it["minute"]))
        out += ["<item>", f"<title>{e(it['title'])}</title>", f"<link>{e(it['link'])}</link>", f"<description>{e(it['description'])}</description>",
                f'<guid isPermaLink="false">{e(it["id"])}</guid>', f"<pubDate>{date}</pubDate>",
                f'<enclosure url="{e(it["image"])}" length="{int(it["bytes"])}" type="image/jpeg"/>',
                f'<media:content url="{e(it["image"])}" medium="image" type="image/jpeg" width="{W}" height="{H}"/>', "</item>"]
    return "\n".join(out + ["</channel>", "</rss>", ""])


def build(site, models, base, db_path=None, now=None, products=None):
    """Write site/boards/ (feeds and pictures of the released pins). Returns [(board, feed address, number of items)]."""
    import gumroad_autolist as auto
    import selltest_site
    site, base = Path(site), base.rstrip("/")
    everything = pins() + pack_pins(site, models, products)
    online = [r for r in everything if (site / r["page"] / "index.html").is_file()]
    released = release(online, db_path, now)
    root = selltest_site.safe_path(site, FOLDER)
    keep, boards = set(), {}
    for n, row in enumerate(online):
        if row["id"] in released:
            boards.setdefault(row["board"], []).append((released[row["id"]], n, row))
    feeds = []
    for board in words.BOARDS:
        items = []
        for minute, (day, _n, row) in enumerate(sorted(boards.get(board, []), key=lambda r: r[:2])[-FEED_MAX:]):
            name = row["id"] + ".jpg"
            source = (Path(products) / "pin-factory" if row["id"].startswith("pack-") else ASSETS) / name
            if not source.is_file():
                continue
            root.mkdir(exist_ok=True)
            target = selltest_site.safe_path(root, name)
            data = source.read_bytes()
            if not target.is_file() or target.read_bytes() != data:
                target.write_bytes(data)
            keep.add(name)
            items.append(dict(row, day=day, minute=minute, bytes=len(data), image=f"{base}/{FOLDER}/{name}",
                              link=f"{base}/{row['page']}/?{UTM}{row['id']}"))
        if not items:
            continue
        text = feed_xml(board, base, items)
        selltest_site.public_check(text)
        selltest_site.safe_path(root, board + ".xml").write_text(text, encoding="utf-8")
        keep.add(board + ".xml")
        feeds.append((board, f"{base}/{FOLDER}/{board}.xml", len(items)))
    if root.is_dir():
        for path in root.iterdir():
            if path.name not in keep and path.is_file():
                path.unlink()
    waiting = sum(1 for r in online if r["id"] not in released)
    auto.put(PAGES_KEY, dict(day=auto.local_day(now), all=len(everything), online=len(online), waiting=waiting, released=len(online) - waiting,
                             feeds=[dict(board=b, name=words.BOARDS[b][0], url=u, items=n) for b, u, n in feeds]), db_path)
    return feeds


# ---- robot run and evening card -----------------------------------------------------------------------------------------
def status(db_path=None):
    import gumroad_autolist as auto
    return auto.get(PAGES_KEY, {}, db_path) or {}


def run(db_path=None, now=None):
    """Once per robot run. The pins of the day are released while the site is prepared (build), so nothing is posted here; this only
    asks for today's publish when the owner's /site auto switch is on."""
    import site_seo
    return site_seo.request(db_path, now) if status(db_path).get("released") else None


def evening_line(db_path=None, now=None):
    """'' or one line when new pins went into the feeds since the last card."""
    import gumroad_autolist as auto
    row = status(db_path)
    new = int(row.get("released") or 0) - int(auto.get(TOLD_KEY, 0, db_path) or 0)
    if new <= 0 or row.get("day") != auto.local_day(now):
        return ""
    return f"Pinterest feeds: {new} kotha pins ready; inka {row['waiting']} line lo unnayi."


def mark_reported(db_path=None, now=None):
    import gumroad_autolist as auto
    auto.put(TOLD_KEY, int(status(db_path).get("released") or 0), db_path)
