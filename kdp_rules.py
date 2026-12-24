"""kdp_rules.py - Amazon KDP's public paperback rules as numbers, and checks that read the finished files back (U1-B).

Every number names the KDP help page it was read from and the day (SOURCES). Prices and printing costs are plain numbers of
Amazon.com, without a currency sign. check_cover(pdf, trim, pages) and check_book(folder) return a list of problems in
simple words; an empty list means that every rule listed here passed. Only KDP itself accepts or refuses a book.
"""
import json
import re
import zlib
from pathlib import Path

import kdp_interior

HELP = "https://kdp.amazon.com/en_US/help/topic/"
SOURCES = {   # topic: (what was read there, day)
    "low_content": (HELP + "GGE5T76TWKA85DJM", "2026-12-23"), "cover": (HELP + "G201953020", "2026-12-23"),
    "submission": (HELP + "G201857950", "2026-12-23"), "inside": (HELP + "GVBQ3CMEQW3W2VL6", "2026-12-16"),
    "royalty": (HELP + "G201834330", "2026-12-23"), "printing": (HELP + "G201834340", "2026-12-23"),
    "words": (HELP + "G201097560", "2026-12-23"), "ai": (HELP + "G200672390", "2026-12-23"),
    "limits": (HELP + "G202172740", "2026-12-23"), "timelines": (HELP + "G202173620", "2026-12-23"),
    "categories": (HELP + "G200652170", "2026-12-23"), "setup": (HELP + "G73MVSZ5P69VVCN6", "2026-12-23"),
}
TRIMS = kdp_interior.TRIMS
BLEED_IN = 0.125
SPINE_PER_PAGE_IN = {"white": 0.002252, "cream": 0.0025}
COVER_SAFE_IN = 0.125            # text inside the trim line
COVER_KEEP_IN = 0.25             # submission page: what must not be cut stays this far inside
SPINE_TEXT_MIN_PAGES = 80        # "more than 79 pages"
SPINE_SIDE_IN = 0.0625
MIN_DPI, MIN_FONT_PT, MAX_COVER_MB = 300, 7.0, 40
BARCODE_IN = (2.0, 1.2)          # white box Amazon prints, lower right corner of the back cover
BARCODE_GAP_IN = 0.25            # our allowance: the box is not printed exactly on the corner
TITLE_MAX = 199                  # title and subtitle together: fewer than 200
WEEKLY_NEW_TITLES = 2            # per format, creation and submission; starts again on Sunday 00:00 UTC
REVIEW_DAYS = (21, 28)           # low-content books "might take 3-4 weeks"
CATEGORY_COUNT, KEYWORD_COUNT, KEYWORD_MAX = 3, 7, 50
GENERIC = ("notebook", "journal", "gift", "gifts", "book", "books", "log", "logbook", "planner", "diary")
BANNED = (r"best.?sell\w*", r"\bfree\b", r"\bsale\b", r"\bdiscount\w*", r"\bnew release\b", r"#\s?1\b", r"\bnumber one\b",
          r"\bguarantee\w*", r"\bamazon\b", r"\bkindle\b", r"\betsy\b", r"\bipad\b", r"\bgoodnotes\b", r"\binstagram\b",
          r"\btiktok\b", r"\bairbnb\b", r"\bpinterest\b", r"\bfacebook\b", r"\byoutube\b", r"\blego\b", r"\bdisney\b",
          r"\btax advice\b", r"\bcure\w*\b", r"\btherap(y|eutic)\b", r"\bget rich\b", r"\bmake money\b")
# printing on Amazon.com, black ink on white or cream: (fixed up to 110 pages), then fixed + per page
PRINTING = {"regular": (2.30, 1.00, 0.012), "large": (2.84, 1.00, 0.017)}
PRINT_FLAT_PAGES = 110
RATE_LINE, RATE_HIGH, RATE_LOW, PRICE_MAX = 9.99, 0.60, 0.50, 250.0
PT = 72.0


def spine_in(pages, paper="white"):
    return pages * SPINE_PER_PAGE_IN[paper]


def cover_in(trim, pages, paper="white"):
    """(width, height) in inches of the whole cover file."""
    w, h = TRIMS[trim]
    return 2 * BLEED_IN + 2 * w + spine_in(pages, paper), h + 2 * BLEED_IN


def cover_parts(trim, pages, paper="white"):
    """Boxes in points: back, spine and front (trimmed size) and the barcode area that stays empty."""
    w, h = TRIMS[trim]
    b, s = BLEED_IN * PT, spine_in(pages, paper) * PT
    back = (b, b, b + w * PT, b + h * PT)
    spine = (back[2], b, back[2] + s, back[3])
    front = (spine[2], b, spine[2] + w * PT, back[3])
    keep = BARCODE_GAP_IN * PT
    barcode = (back[2] - BARCODE_IN[0] * PT - 2 * keep, b, back[2], b + BARCODE_IN[1] * PT + 2 * keep)
    return {"back": back, "spine": spine, "front": front, "barcode": barcode}


def printing_cost(trim, pages):
    w, h = TRIMS[trim]
    flat, fixed, each = PRINTING["regular" if w <= 6.12 and h <= 9 else "large"]
    return flat if pages <= PRINT_FLAT_PAGES else round(fixed + each * pages, 2)


def royalty(price, trim, pages):
    """What one sale on Amazon.com leaves, before any tax, by KDP's public formula."""
    rate = RATE_HIGH if price >= RATE_LINE else RATE_LOW
    return round(rate * price - printing_cost(trim, pages) + 1e-9, 2)


# ---- reading a PDF back -----------------------------------------------------------------------------

_TOKEN = re.compile(rb"\((?:\\.|[^\\()])*\)|/[^\s/()<>\[\]]+|[-+]?\d*\.?\d+|[A-Za-z'\"*]+")
_PAINT = {b"f", b"S"}


def _objects(data):
    """{number: (dictionary bytes, stream bytes or None)}; streams are cut out by their real length."""
    found = {}
    for m in re.finditer(rb"(?:^|\n)(\d+) 0 obj\s", data):
        end = data.find(b"endobj", m.end())
        stream = data.find(b"stream", m.end(), end if end > 0 else None)
        head = data[m.end(): stream if stream > 0 else end]
        body = None
        length = re.search(rb"/Length (\d+)", head)
        if stream > 0 and length:
            start = stream + 6 + (2 if data[stream + 6:stream + 8] == b"\r\n" else 1)
            body = data[start:start + int(length.group(1))]
        found.setdefault(int(m.group(1)), (head, body))
    return found


def read_pdf(path):
    """[{size, items, problems}] of every page. items: ('text', box, size, words) / ('shape', box) / ('image', box, dpi, colours)."""
    objects = _objects(Path(path).read_bytes())
    pages = []
    root = next((h for h, _ in objects.values() if b"/Type /Pages" in h), b"")
    for number in re.findall(rb"(\d+) 0 R", root[root.find(b"/Kids"):root.find(b"]", root.find(b"/Kids"))]):
        head = objects[int(number)][0]
        size = tuple(float(v) for v in re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", head).groups())
        content = objects[int(re.search(rb"/Contents (\d+)", head).group(1))][1]
        names = {k: int(v) for k, v in re.findall(rb"/(Im\d+) (\d+) 0 R", head)}
        pages.append({"size": size, "notes": b"/Annots" in head, **_walk(zlib.decompress(content), names, objects)})
    return pages


def _walk(content, names, objects):
    import kdp_pdf
    items, colours, unknown = [], set(), set()
    stack, points, matrix, font, size, place, turned = [], [], None, "F1", 0.0, (0.0, 0.0), False
    for token in _TOKEN.findall(content):
        if token[:1] in b"(/" or re.fullmatch(rb"[-+]?\d*\.?\d+", token):
            stack.append(token)
            continue
        nums = [float(v) for v in stack if v[:1] not in b"(/"]
        if token in (b"m", b"l"):
            points.append(tuple(nums[-2:]))
        elif token == b"re":
            x, y, w, h = nums[-4:]
            points += [(x, y), (x + w, y + h)]
        elif token in _PAINT and points:
            xs, ys = [p[0] for p in points], [p[1] for p in points]
            items.append(("shape", (min(xs), min(ys), max(xs), max(ys))))
            points = []
        elif token in (b"g", b"G", b"k", b"K", b"rg", b"RG"):
            colours.add(token.decode().lower())
        elif token == b"cm":
            matrix = nums[-6:]
        elif token == b"Q":
            matrix = None
        elif token == b"Do":
            head = objects[names[stack[-1][1:]]][0]
            wide, high = (int(re.search(rb"/" + k + rb" (\d+)", head).group(1)) for k in (b"Width", b"Height"))
            w, _, _, h, x, y = matrix
            space = re.search(rb"/ColorSpace /(\w+)", head).group(1).decode()
            items.append(("image", (x, y, x + w, y + h), min(wide / (w / PT), high / (h / PT)), space))
        elif token == b"Tf":
            font, size = stack[-2][1:].decode(), nums[-1]
        elif token == b"Td":
            place, turned = tuple(nums[-2:]), False
        elif token == b"Tm":
            place, turned = tuple(nums[-2:]), nums[-6] == 0
        elif token == b"Tj":
            words = re.sub(rb"\\(.)", rb"\1", stack[-1][1:-1]).decode("latin-1")
            box = kdp_pdf.op_box(("text", place[0], place[1], words, size, font, "", -90 if turned else 0))
            items.append(("text", box, size, words))
        elif token not in (b"BT", b"ET", b"q", b"h", b"w"):
            unknown.add(token.decode("latin-1"))
        stack = []
    return {"items": items, "colours": colours, "unknown": sorted(unknown)}


def _fonts_inside(path):
    data = Path(path).read_bytes()
    return data.count(b"/Type /Font ") > 0 and data.count(b"/Type /Font ") == data.count(b"/FontFile2") and b"/Subtype /Type1" not in data


def _in(box, room, slack=0.3):
    return box[0] >= room[0] - slack and box[1] >= room[1] - slack and box[2] <= room[2] + slack and box[3] <= room[3] + slack


def _meet(a, b):
    return a[0] < b[2] - 0.05 and a[2] > b[0] + 0.05 and a[1] < b[3] - 0.05 and a[3] > b[1] + 0.05


def _shrink(box, x, y=None):
    y = x if y is None else y
    return box[0] + x * PT, box[1] + y * PT, box[2] - x * PT, box[3] - y * PT


def check_cover(path, trim, pages, paper="white"):
    """Read cover.pdf back and list every cover rule it breaks."""
    path, bad = Path(path), []
    if path.stat().st_size > MAX_COVER_MB * 1024 * 1024:
        bad.append(f"cover file is over {MAX_COVER_MB} MB")
    if not _fonts_inside(path):
        bad.append("cover fonts are not inside the file")
    sheets = read_pdf(path)
    if len(sheets) != 1:
        return bad + ["the cover must be one single page"]
    sheet = sheets[0]
    want = [v * PT for v in cover_in(trim, pages, paper)]
    if any(abs(a - b) > 0.5 for a, b in zip(sheet["size"], want)):
        bad.append(f"cover size is {sheet['size'][0] / PT:.3f} x {sheet['size'][1] / PT:.3f} in, needs {want[0] / PT:.3f} x "
                   f"{want[1] / PT:.3f} in for {pages} pages (spine {spine_in(pages, paper):.3f} in)")
        return bad
    if sheet["notes"]:
        bad.append("cover has links or notes")
    if sheet["unknown"]:
        bad.append(f"cover has drawing commands this check cannot read: {sheet['unknown'][:3]}")
    if sheet["colours"] & {"rg"}:
        bad.append("cover colours are RGB, not CMYK")
    part = cover_parts(trim, pages, paper)
    whole = (0, 0, want[0], want[1])
    shapes = [i for i in sheet["items"] if i[0] == "shape"]
    if not any(_in(whole, i[1], 0.6) for i in shapes) and not all(
            any(_in(room, i[1], 0.6) for i in shapes) for room in
            ((0, 0, part["back"][2], want[1]), part["spine"], (part["front"][0], 0, want[0], want[1]))):
        bad.append("the cover background does not reach the bleed edge")
    for item in sheet["items"]:
        kind, box = item[:2]
        label = repr(item[3][:24]) if kind == "text" else kind
        if kind == "text":
            if item[2] < MIN_FONT_PT - 0.01:
                bad.append(f"cover letters under {MIN_FONT_PT:g} pt: {label}")
            middle = (box[0] + box[2]) / 2
            if part["spine"][0] <= middle <= part["spine"][2]:
                if pages < SPINE_TEXT_MIN_PAGES:
                    bad.append(f"spine text needs {SPINE_TEXT_MIN_PAGES} pages, the book has {pages}")
                elif not _in(box, _shrink(part["spine"], SPINE_SIDE_IN, COVER_SAFE_IN)):
                    bad.append(f"spine text is too close to the edge: {label}")
            elif not _in(box, _shrink(part["back" if middle < part["spine"][0] else "front"], COVER_SAFE_IN)):
                bad.append(f"cover text outside the safe area: {label}")
        if kind == "image":
            if item[2] < MIN_DPI - 0.5:
                bad.append(f"cover picture has {item[2]:.0f} DPI, needs {MIN_DPI}")
            if item[3] not in ("DeviceCMYK", "DeviceGray"):
                bad.append(f"cover picture is {item[3]}, not CMYK")
        if _meet(box, part["barcode"]) and not (kind == "shape" and _in(part["barcode"], box)):
            bad.append(f"something is in the barcode area: {label}")
    return bad


def check_inside(path, trim):
    """Every rule for interior.pdf: size, page count, fonts, letter size, live area, no links, no unreadable parts."""
    path = Path(path)
    bad = list(kdp_interior.check(path, trim))
    if not _fonts_inside(path):
        bad.append("inside fonts are not in the file")
    sheets = read_pdf(path)
    if len(sheets) % 2:
        bad.append("odd number of pages")
    if not kdp_interior.MIN_PAGES <= len(sheets) <= kdp_interior.MAX_PAGES[trim]:
        return bad
    least = {"gutter": kdp_interior.gutter_min(len(sheets)), "outside": kdp_interior.OUTER_MIN_IN,
             "top": kdp_interior.OUTER_MIN_IN, "bottom": kdp_interior.OUTER_MIN_IN}
    for number, sheet in enumerate(sheets, 1):
        room = kdp_interior.safe_box(number, trim, least)
        if not sheet["items"]:
            bad.append(f"page {number} is blank")
        if sheet["notes"]:
            bad.append(f"page {number} has links or notes")
        if sheet["unknown"]:
            bad.append(f"page {number} cannot be read: {sheet['unknown'][:3]}")
        if sheet["colours"] - {"g"}:
            bad.append(f"page {number} is not plain black ink")
        for item in sheet["items"]:
            if not _in(item[1], room):
                bad.append(f"page {number}: {item[0]} outside the safe area")
                break
            if item[0] == "text" and item[2] < MIN_FONT_PT - 0.01:
                bad.append(f"page {number}: letters under {MIN_FONT_PT:g} pt")
                break
            if item[0] == "image" and item[2] < MIN_DPI - 0.5:
                bad.append(f"page {number}: picture under {MIN_DPI} DPI")
    return bad


def check_words(title, subtitle="", keywords=(), description=""):
    """KDP's rules for the words of a listing."""
    bad, both = [], f"{title} {subtitle}"
    if not title.strip():
        bad.append("no title")
    if len(title) + len(subtitle) > TITLE_MAX:
        bad.append(f"title and subtitle have {len(title) + len(subtitle)} characters, at most {TITLE_MAX}")
    words = re.findall(r"[a-z]+", both.lower())
    for word in GENERIC:
        if words.count(word) > 1:
            bad.append(f"the word {word!r} is repeated in title and subtitle")
    if re.search(r"<[^>]+>|&\w+;", both + " ".join(keywords)):
        bad.append("HTML in title or keywords")
    for text, where in ((both, "title"), (" ".join(keywords), "keywords"), (description, "description")):
        for pattern in BANNED:
            hit = re.search(pattern, text, re.I)
            if hit:
                bad.append(f"word not allowed in the {where}: {hit.group(0)!r}")
    if re.search(r"https?://|www\.|\S+@\S+\.\w+|\+?\d[\d ()-]{8,}\d", description):
        bad.append("address, e-mail or phone number in the description")
    if len(keywords) > KEYWORD_COUNT:
        bad.append(f"more than {KEYWORD_COUNT} search phrases")
    bad += [f"search phrase too long: {k!r}" for k in keywords if len(k) > KEYWORD_MAX]
    return bad


def check_book(folder):
    """A finished book folder (interior.pdf, cover.pdf, listing.json): the files are read, nothing is taken on trust."""
    folder = Path(folder)
    missing = [n for n in ("interior.pdf", "cover.pdf", "listing.json") if not (folder / n).is_file()]
    if missing:
        return [f"file missing: {n}" for n in missing]
    listing = json.loads((folder / "listing.json").read_text(encoding="utf-8"))
    trim = listing["trim"]
    bad = check_inside(folder / "interior.pdf", trim)
    pages = len(read_pdf(folder / "interior.pdf"))
    if listing["pages"] != pages:
        bad.append(f"the listing says {listing['pages']} pages, the file has {pages}")
    bad += check_cover(folder / "cover.pdf", trim, pages, listing.get("paper", "white"))
    bad += check_words(listing["title"], listing.get("subtitle", ""), listing.get("keywords", ()), listing.get("description", ""))
    sheet = read_pdf(folder / "cover.pdf")
    if len(sheet) == 1:
        front = cover_parts(trim, pages, listing.get("paper", "white"))["front"]
        texts = [i for i in sheet[0]["items"] if i[0] == "text" and i[1][0] >= front[0]]
        squash = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).split()
        said = " ".join(i[3] for i in texts)      # a title may stand on the cover in pieces ("20" and "27")
        if "".join(squash(listing["title"])) not in "".join(squash(said)):
            bad.append("the title on the front cover is not the title of the listing")
    if listing.get("low_content") is not True:
        bad.append("the low-content box is not ticked in the listing")
    return bad
