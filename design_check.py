"""CVA-1: a design score (0-100) for every page of every ready / live pack.

A buyer judges a pack in two seconds by its pages. This module looks at the REAL files the way a buyer
sees them and scores the layout:

  * margins        content too close to the paper edge, or left / right margins not balanced
  * alignment      headings that start a few points apart (looks sloppy)
  * empty space    more than 40% of a page is blank paper
  * text overflow  text that runs off the page or past the margin
  * font sizes     text smaller than 7 pt, or too many different sizes on one page
  * contrast       ink too light against the paper (WCAG ratio under 4.5)
  * header/footer  pages without the shared footer, or without a page title
  * page count     the listing promises more pages than the PDF has

PDF text checks read our builder's own PDF text (truth_check._pdf_pages, no extra tools). Pixel checks
(margins, empty space, contrast) render each page with the same free tools as the listing images
(Pillow + poppler's pdftoppm); without them only the text checks run and the result says so.

Result per pack: {"aid", "name", "score", "pages", "problems": [top 3 short lines], "checked": "full"|"text"}.
`daily()` scores every live + ready pack once a day and keeps the scores in the robot's database;
`evening_line()` gives one short line for the evening card. Read-only for the pack files, no network,
no AI.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RENDER_HEIGHT = 600          # pixels: enough for margins / blank space / contrast, fast in the cloud
MAX_PAGES = 40               # pages scored per pack (a 400-page planner needs no 400 renders)
MAX_PACKS = 30               # packs scored per day
EMPTY_LIMIT = 0.40           # more blank paper than this on a page is a problem
MIN_MARGIN = 0.025           # content closer than 3% of the page to an edge is cramped
RAIL_MARGIN = 0.012          # next to a side tab rail
MARGIN_BALANCE = 0.035       # left vs right margin difference (share of the page width)
MIN_FONT = 7.0               # points
MAX_SIZES = 7                # different text sizes on one page
MIN_CONTRAST = 4.5           # WCAG AA for normal text
EDGE = 18.0                  # points: text must stay this far inside the paper

# penalty per page with the problem, and the most one kind of problem can cost
WEIGHTS = {
    "promise": (25, 25), "overflow": (8, 30), "contrast": (10, 20), "empty": (6, 24), "margin": (5, 15),
    "tiny": (4, 12), "align": (2, 10), "footer": (3, 12), "title": (3, 9), "sizes": (2, 8),
}
WORDS = {   # short owner words (Tenglish) for each problem
    "promise": "listing lo {detail} ani undi, PDF lo {pages} pages matrame",
    "overflow": "text page bayataki veltondi ({pages})",
    "contrast": "text chala light ga undi, chadavadam kastam ({pages})",
    "empty": "page lo 40% kanna ekkuva khali ({pages})",
    "margin": "margins sariga levu ({pages})",
    "tiny": "7pt kanna chinna text ({pages})",
    "align": "headings oke line lo levu ({pages})",
    "footer": "footer ledu ({pages})",
    "title": "page title ledu ({pages})",
    "sizes": "oka page lo chala font sizes ({pages})",
}

# Average Helvetica glyph width as a share of the font size (upper / lower case, digits, space).
_WIDE = 0.667
_NARROW = 0.278


def _char_w(ch):
    if ch == " ":
        return _NARROW
    if ch in "il.,:;'|!" or ch == "I":
        return 0.25
    if ch in "mwMW":
        return 0.85
    if ch.isupper():
        return _WIDE
    if ch.isdigit():
        return 0.556
    return 0.52


def text_width(text, size):
    """Estimated width in points of `text` set in Helvetica at `size`."""
    return sum(_char_w(c) for c in str(text)) * float(size)


# ------------------------------------------------------------------ PDF text checks

def _pdf_box(path):
    with open(path, "rb") as fh:
        data = fh.read()
    m = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", data)
    return (float(m.group(1)), float(m.group(2))) if m else (595.0, 842.0)


def text_problems(items, width, height, number, first=False):
    """{kind: detail} for one PDF page from its text items [(font, size, x, y, text)]."""
    out = {}
    if not items:
        return out
    body = [it for it in items if it[3] >= 50]          # the footer lives under y = 50
    over = [t for f, s, x, y, t in items
            if x < EDGE - 0.5 or x + text_width(t, s) > width - EDGE + 0.5 or y < 8 or y > height - 8]
    if over:
        out["overflow"] = over[0][:30]
    tiny = sorted({s for f, s, x, y, t in items if s < MIN_FONT and t.strip()})
    if tiny:
        out["tiny"] = f"{tiny[0]:g}pt"
    sizes = {round(s, 1) for f, s, x, y, t in body if t.strip()}
    if len(sizes) > MAX_SIZES:
        out["sizes"] = f"{len(sizes)} sizes"
    heads = sorted({round(x, 1) for f, s, x, y, t in body if f == "F2" and s >= 10.5 and t.strip()})
    near = [(a, b) for a, b in zip(heads, heads[1:]) if 0.6 <= b - a <= 4.0]
    if near:
        out["align"] = f"x {near[0][0]:g} vs {near[0][1]:g}"
    if not any(y < 50 and t.strip() for f, s, x, y, t in items) and not first:
        out["footer"] = "no footer"
    if not first and not any(f == "F2" and s >= 14 for f, s, x, y, t in body):
        out["title"] = "no title"
    return out


_NUM = r"(-?[\d.]+)"
_RG = re.compile(rf"{_NUM} {_NUM} {_NUM} rg\b")
_G = re.compile(r"(?:^|\s)(-?[\d.]+) g\b")
_TEXT = re.compile(r"BT /(F1|F2) ([\d.]+) Tf ([\d.]+) ([\d.]+) Td \((.*)\) Tj ET$")
_PATH_PT = re.compile(rf"{_NUM} {_NUM} (?:m|l)\b")
_RECT = re.compile(rf"{_NUM} {_NUM} {_NUM} {_NUM} re\b")


def text_contrast(pdf):
    """[[(size, text, ratio)] per page]: every text item of our builder's PDF with the contrast between
    its colour and the filled shape painted under it (the paper when nothing is under it)."""
    import truth_check
    with open(pdf, "rb") as fh:
        streams = truth_check._content_streams(fh.read().decode("latin-1"))
    pages = []
    for stream in streams:
        fill = (0.0, 0.0, 0.0)
        shapes = []                      # [(x0, y0, x1, y1, colour)] filled, in paint order
        out = []
        for line in stream.splitlines():
            for m in re.finditer(rf"{_NUM} {_NUM} {_NUM} rg\b|(?:^|\s)(-?[\d.]+) g\b", line):
                if m.group(1) is not None:
                    fill = (float(m.group(1)), float(m.group(2)), float(m.group(3)))
                    rest = line[m.end():]
                else:
                    v = float(m.group(4))
                    fill = (v, v, v)
                    rest = line[m.end():]
                if re.search(r"\b(?:f|f\*|B)\s*(?:\d|$|0 g)", rest + " "):
                    xs, ys = [], []
                    for r in _RECT.finditer(rest):
                        x, y, w, h = map(float, r.groups())
                        xs += [x, x + w]
                        ys += [y, y + h]
                    for pt in _PATH_PT.finditer(rest):
                        xs.append(float(pt.group(1)))
                        ys.append(float(pt.group(2)))
                    if xs and ys:
                        shapes.append((min(xs), min(ys), max(xs), max(ys), fill))
            t = _TEXT.search(line)
            if t:
                size, x, y = float(t.group(2)), float(t.group(3)), float(t.group(4))
                under = (1.0, 1.0, 1.0)
                for x0, y0, x1, y1, colour in shapes:
                    if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
                        under = colour
                ratio = contrast(tuple(c * 255 for c in fill), tuple(c * 255 for c in under))
                out.append((size, t.group(5), ratio))
        pages.append(out)
    return pages


def contrast_problem(items):
    """The weakest text on a page that fails WCAG AA (4.5, or 3.0 for text of 14pt and up)."""
    # faded day numbers of the next / last month in a calendar grid are inactive on purpose (WCAG
    # exempts inactive parts); every word must still be readable
    bad = [(r, s, t) for s, t, r in items if t.strip() and not re.fullmatch(r"\d{1,2}", t.strip())
           and r < (3.0 if s >= 14 else MIN_CONTRAST)]
    if not bad:
        return None
    r, s, t = min(bad)
    return f"ratio {r:.1f} '{t[:20]}'"


# ------------------------------------------------------------------ pixel checks

def _luminance(rgb):
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a, b):
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def pixel_facts(image):
    """{"margins": (l, t, r, b) shares, "empty": share of blank paper, "contrast": ink vs paper} for one
    page picture. Full-bleed colour bands (a header band across the whole width, a side strip down the
    whole height) are design, not content: they do not count for the margins. Writing space (empty
    calendar cells, ruled lines, boxes) is not blank paper: only stretches of the page with NOTHING
    across the content width count as empty."""
    im = image.convert("RGB")
    small = im.resize((max(1, im.width * 120 // im.height), 120)) if im.height > 120 else im
    colors = small.getcolors(small.width * small.height) or []
    paper = max(colors, key=lambda c: c[0])[1] if colors else (255, 255, 255)
    gray = im.convert("L")
    paper_l = sum(paper) / 3.0
    w, h = gray.size
    mask = gray.point(lambda v: 255 if abs(v - paper_l) > 8 else 0)
    data = mask.load()
    row_fill = [sum(1 for x in range(w) if data[x, y]) for y in range(h)]
    col_fill = [sum(1 for y in range(h) if data[x, y]) for x in range(w)]
    # a band touches both paper edges (white text on the band does not break it)
    band_rows = {y for y in range(h) if row_fill[y] >= 0.98 * w or
                 (w > 8 and data[2, y] and data[w - 3, y] and row_fill[y] >= 0.5 * w)}
    band_cols = {x for x in range(w) if col_fill[x] >= 0.98 * h or
                 (h > 8 and data[x, 2] and data[x, h - 3] and col_fill[x] >= 0.5 * h) or
                 # a side rail of tabs (digital planners) runs down most of the height at a paper edge
                 (col_fill[x] >= 0.85 * h and (x < 0.12 * w or x > 0.88 * w))}
    # a side rail is the paper's working edge: margins are measured from its inner side
    rail_r = w
    while rail_r - 1 in band_cols and rail_r - 1 > 0.85 * w:     # band columns joined to the right edge
        rail_r -= 1
    rail_l = 0
    while rail_l in band_cols and rail_l < 0.15 * w:             # ... and to the left edge
        rail_l += 1
    rail_r = w if rail_r == w - 1 else rail_r                    # a 1-pixel edge line is no rail
    rail_l = 0 if rail_l == 1 else rail_l
    rows = [y for y in range(h) if y not in band_rows and
            sum(1 for x in range(rail_l, rail_r) if data[x, y] and x not in band_cols) > 0]
    cols = [x for x in range(rail_l, rail_r) if x not in band_cols and
            sum(1 for y in range(h) if data[x, y] and y not in band_rows) > 0]
    if rows and cols:
        margins = ((cols[0] - rail_l) / w, rows[0] / h, (rail_r - 1 - cols[-1]) / w, (h - 1 - rows[-1]) / h)
    else:
        margins = (0.5, 0.5, 0.5, 0.5)
    # blank stretches: runs of rows with nothing on them, inside the content box, longer than 4% of
    # the height (the gaps between ruled lines or table rows are shorter and are not blank paper)
    blank = 0
    if rows:
        filled = set(rows) | band_rows
        run = 0
        for y in range(rows[0], rows[-1] + 1):
            if y in filled:
                if run >= 0.04 * h:
                    blank += run
                run = 0
            else:
                run += 1
        if run >= 0.04 * h:
            blank += run
    top_bottom = (rows[0] + (h - 1 - rows[-1])) if rows else h
    edge_blank = max(0, top_bottom - int(0.16 * h))      # more than ~8% top + bottom margin is blank too
    empty = min(1.0, (blank + edge_blank) / h)
    # ink: the darkest pixels (0.1% of the page) against the paper
    hist = gray.histogram()
    need = max(1, w * h // 1000)
    seen, ink = 0, paper_l
    order = range(256) if paper_l > 128 else range(255, -1, -1)
    for v in order:
        seen += hist[v]
        if seen >= need:
            ink = v
            break
    ratio = contrast((ink, ink, ink), (paper_l, paper_l, paper_l))
    return {"margins": margins, "empty": empty, "contrast": ratio, "rails": (rail_l > 0, rail_r < w)}


def pixel_problems(facts, balance=False, ink=True):
    """Problems seen on the picture. `balance`: left and right margins should match (PDF pages; a
    document's ragged right edge is normal). `ink`: judge contrast from the pixels (only when the PDF
    text colours could not be read)."""
    out = {}
    l, t, r, b = facts["margins"]
    rails = facts.get("rails", (False, False))
    # next to a tab rail (digital planners) the content may sit closer: the rail is the frame
    edges = [(l, rails[0]), (t, False), (r, rails[1]), (b, False)]
    tight = [m for m, rail in edges if m < (RAIL_MARGIN if rail else MIN_MARGIN)]
    if tight:
        out["margin"] = f"edge {min(tight) * 100:.0f}%"
    elif balance and not any(rails) and abs(l - r) > MARGIN_BALANCE:
        out["margin"] = f"left {l * 100:.0f}% / right {r * 100:.0f}%"
    if facts["empty"] > EMPTY_LIMIT:
        out["empty"] = f"{facts['empty'] * 100:.0f}% empty"
    if ink and facts["contrast"] < MIN_CONTRAST:
        out["contrast"] = f"ratio {facts['contrast']:.1f}"
    return out


# ------------------------------------------------------------------ one pack

def promised_pages(folder):
    """The biggest "N pages" the listing text promises (None when it names no page count)."""
    best = None
    for name in ("listing.txt", "listing.md"):
        path = Path(folder) / name
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"\b(\d{1,4})\s*(?:\+\s*)?(?:printable\s+|undated\s+|dated\s+|planner\s+)?pages?\b",
                                 text, re.IGNORECASE):
                n = int(m.group(1))
                best = n if best is None else max(best, n)
    return best


def _pages_label(pages):
    pages = sorted(set(pages))
    if len(pages) > 3:
        return f"pages {pages[0]}, {pages[1]}, {pages[2]} +{len(pages) - 3}"
    return "page " + ", ".join(map(str, pages)) if len(pages) == 1 else "pages " + ", ".join(map(str, pages))


def score_problems(found, page_count, promise=None):
    """(score, [top 3 owner lines]) from {kind: {page: detail}}."""
    lost = []
    for kind, pages in found.items():
        if not pages:
            continue
        each, cap = WEIGHTS[kind]
        lost.append((min(cap, each * len(pages)), kind, pages))
    lost.sort(key=lambda x: (-x[0], x[1]))
    score = max(0, 100 - sum(x[0] for x in lost))
    lines = []
    for cost, kind, pages in lost[:3]:
        if kind == "promise":
            lines.append(WORDS[kind].format(detail=f"{promise} pages", pages=page_count))
        else:
            lines.append(WORDS[kind].format(pages=_pages_label(pages)))
    return score, lines


def _renderer():
    try:
        import mockups
        return mockups if mockups.available() else None
    except Exception:
        return None


def check_folder(folder, max_pages=MAX_PAGES):
    """Score one product folder. Never changes a file."""
    import truth_check
    folder = str(folder)
    facts = truth_check.facts(folder)
    found = {k: {} for k in WEIGHTS}
    tools = _renderer()
    pages = 0
    pdfs = [n for n in facts["files"] if n.endswith(".pdf")]
    promise = None
    if pdfs:
        pdf = os.path.join(folder, next((n for n in pdfs if n.endswith("-A4.pdf")), pdfs[0]))
        width, height = _pdf_box(pdf)
        items = facts["page_items"]
        pages = len(items)
        try:
            colours = text_contrast(pdf)
        except Exception:
            colours = []
        for n, page in enumerate(items[:max_pages], 1):
            for kind, detail in text_problems(page["items"], width, height, n, first=(n == 1)).items():
                found[kind][n] = detail
            weak = contrast_problem(colours[n - 1]) if n - 1 < len(colours) else None
            if weak:
                found["contrast"][n] = weak
            if tools is not None:
                try:
                    picture = tools.render_pdf_page(pdf, n, RENDER_HEIGHT)
                except Exception:
                    tools = None
                    continue
                for kind, detail in pixel_problems(pixel_facts(picture), balance=True,
                                                   ink=not page["items"]).items():
                    found[kind][n] = detail
        promise = promised_pages(folder) if facts["kind"] == "pdf" else None
        if promise and pages and promise > pages:
            found["promise"][0] = f"{promise} > {pages}"
    if facts["kind"] != "pdf":         # sheets, documents, Notion pages: the pictures of the real files
        if tools is not None:
            try:
                info_pages = tools.product_pages(folder, truth_check.image_facts(folder))
            except Exception:
                info_pages = []
            for n, page in enumerate(info_pages[:max_pages], pages + 1):
                pages += 1
                try:
                    picture = page["picture"](RENDER_HEIGHT * 2)
                except Exception:
                    continue
                for kind, detail in pixel_problems(pixel_facts(picture)).items():
                    found[kind][n] = detail
    score, lines = score_problems({k: sorted(v) for k, v in found.items()}, pages, promise)
    return {"score": score, "pages": pages, "problems": lines, "kind": facts["kind"],
            "checked": "full" if tools is not None else "text",
            "details": {k: v for k, v in found.items() if v}}


# ------------------------------------------------------------------ every ready / live pack

def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS design_scores (day TEXT, aid INTEGER, name TEXT, score INTEGER, "
                 "pages INTEGER, problems TEXT, checked TEXT, PRIMARY KEY (day, aid))")
    return conn


def _day(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.date().isoformat()


def pack_ids(db_path=None, products_dir=None):
    """Live packs first, then the ready (not yet listed) packs."""
    import sell_ready
    import tg_listed
    live = list(tg_listed.listed_ids(db_path))
    try:
        ready = [aid for aid, _t, _p in sell_ready.find_all_ready_packs(products_dir) if aid is not None]
    except OSError:
        ready = []
    return live + [aid for aid in sorted(set(ready)) if aid not in live], set(live)


def check_all(db_path=None, products_dir=None, now=None, limit=MAX_PACKS):
    """Score every live + ready pack; saves the scores; returns the results (worst first)."""
    import product_builder
    import tg_pictures
    base = products_dir or os.environ.get("CHILLI_PRODUCTS_DIR") or product_builder.PRODUCTS_DIR
    ids, live = pack_ids(db_path, base)
    results = []
    for aid in ids[:limit]:
        tmp = tempfile.mkdtemp(prefix="chilli-design-")
        try:
            folder = tg_pictures.find_product(aid, {"products_dir": str(base)}, tmp)
            if folder is None:
                continue
            try:
                result = check_folder(folder)
            except Exception as exc:     # one broken pack never stops the others
                print(f"Design check: pack #{aid} skipped ({type(exc).__name__})")
                continue
            try:
                import product_builder as pb
                name = pb.spec_from_folder(str(folder)).get("name") or folder.name
            except Exception:
                name = Path(folder).name
            result.update(aid=aid, name=str(name)[:80], live=aid in live)
            results.append(result)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    day = _day(now)
    with connect(db_path) as conn:
        for r in results:
            conn.execute("INSERT OR REPLACE INTO design_scores VALUES (?,?,?,?,?,?,?)",
                         (day, r["aid"], r["name"], r["score"], r["pages"], json.dumps(r["problems"]), r["checked"]))
    results.sort(key=lambda r: (r["score"], r["aid"]))
    return results


def daily(db_path=None, products_dir=None, now=None):
    """Once a day (the product builder run calls it): score the packs unless today is already scored."""
    with connect(db_path) as conn:
        done = conn.execute("SELECT COUNT(*) FROM design_scores WHERE day=?", (_day(now),)).fetchone()[0]
    if done:
        return None
    return check_all(db_path, products_dir, now)


def latest(db_path=None, now=None, days=2):
    """The newest saved scores (worst first), from the last `days` days."""
    since = ((now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=days)).date().isoformat()
    try:
        with connect(db_path) as conn:
            day = conn.execute("SELECT MAX(day) FROM design_scores WHERE day>=?", (since,)).fetchone()[0]
            if not day:
                return []
            rows = conn.execute("SELECT aid, name, score, pages, problems, checked FROM design_scores WHERE day=? "
                                "ORDER BY score, aid", (day,)).fetchall()
    except sqlite3.Error:
        return []
    return [{"aid": r[0], "name": r[1], "score": r[2], "pages": r[3], "problems": json.loads(r[4] or "[]"),
             "checked": r[5]} for r in rows]


def evening_line(db_path=None, now=None):
    """'Design: 9 packs avg 78/100; worst #7 61 (page lo 40% kanna ekkuva khali ...)' or ''."""
    rows = latest(db_path, now)
    if not rows:
        return ""
    avg = round(sum(r["score"] for r in rows) / len(rows))
    worst = rows[0]
    why = worst["problems"][0].split(" (")[0] if worst["problems"] else "ok"
    return f"Design: {len(rows)} packs avg {avg}/100; worst #{worst['aid']} {worst['score']} ({why})"


def report_text(results):
    lines = []
    for r in results:
        lines.append(f"#{r['aid']} {r['score']}/100 {r['name'][:40]} ({r['pages']} pages, {r['checked']})")
        lines += [f"   - {p}" for p in r["problems"]]
    return "\n".join(lines) or "No ready or live packs found."


def main(argv=None):
    parser = argparse.ArgumentParser(description="Design score for ready / live packs (CVA-1)")
    parser.add_argument("folders", nargs="*", help="score these product folders instead of the ready / live packs")
    parser.add_argument("--db", default=None)
    parser.add_argument("--products", default=None)
    args = parser.parse_args(argv)
    if args.folders:
        for folder in args.folders:
            r = check_folder(folder)
            print(f"{folder}: {r['score']}/100 ({r['pages']} pages, {r['checked']})")
            for p in r["problems"]:
                print(f"   - {p}")
            for kind, pages in r["details"].items():
                print(f"     {kind}: {pages}")
        return 0
    print(report_text(check_all(args.db, args.products)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
