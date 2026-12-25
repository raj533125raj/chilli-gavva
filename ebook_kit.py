"""ebook_kit.py - whole books from one plain text file: EPUB 3 for eBook shops, a print PDF, and a checker that reads the EPUB back (V3-C-1).

A book is ebook_texts/<key>.md:

  title: ...                 the first lines are "name: value", then a line ---
  # Chapter title            a chapter (new page, line in the contents)
  ## Question or step        a section
  plain text with **bold**   a paragraph; an empty line ends it
  - point / 1. step / [ ] box to tick
  | Head | Head |            a table; the first row is the head, a row that starts with Total is bold
  > Title of the box         a box; its first line is the title
  {pic monthly-budget: words under the picture}      page 1 of one of our own free printables
  {notes 8: What I will try}                         lines to write on (print), a question for the notebook (EPUB)

Nothing here needs the network. Same text, same bytes.
"""
import functools
import hashlib
import html
import io
import re
import shutil
import subprocess
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import kdp_interior
import kdp_pdf
from kdp_pdf import Canvas, width

ROOT = Path(__file__).resolve().parent
TEXTS = ROOT / "ebook_texts"
PRINTABLES = ROOT / "site_assets" / "printables"
STAMP = "2026-12-24T00:00:00Z"          # fixed: the same text gives the same file
INK, GREY, LINE, SOFT = "#111111", "#555555", "#9a9a9a", "#ededed"


class BookProblem(ValueError):
    pass


# ---- reading the text ------------------------------------------------------------------------------------

def _row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


CELL = re.compile(r"(?<![\w;&])(?:&#36;[A-Z]{1,2}(?:&#36;)?\d+|[A-Z]{1,2}&#36;\d+)(?!\w|\.\d)")   # the nail of a cell address; no other use of the sign is turned back


def parse(text):
    """{'meta': {...}, 'chapters': [{'title', 'blocks': [(kind, ...)]}]}; an unknown line form raises."""
    text = CELL.sub(lambda m: m.group().replace("&#36;", "$"), text)
    head, _, body = text.partition("\n---\n")
    meta = {}
    for line in head.strip().splitlines():
        name, colon, value = line.partition(":")
        if not colon:
            raise BookProblem(f"head line without a colon: {line!r}")
        meta[name.strip()] = value.strip()
    chapters, blocks, para = [], None, []

    def close():
        if para:
            blocks.append(("p", " ".join(para)))
            para.clear()

    def add(kind, item):
        close()
        if blocks and blocks[-1][0] == kind and not fresh:
            blocks[-1][1].append(item)
        else:
            blocks.append((kind, [item]))
    fresh = True
    for number, raw in enumerate(body.splitlines(), 1):
        line = raw.strip()
        if line.startswith("# "):
            if blocks is not None:
                close()
            blocks = []
            chapters.append({"title": line[2:].strip(), "blocks": blocks})
            fresh = True
            continue
        if not line:
            if blocks is not None:
                close()
            fresh = True
            continue
        if blocks is None:
            raise BookProblem(f"line {number}: text before the first chapter")
        special = re.match(r"^\{(pic|notes) ([^:}]+): ([^}]+)\}$", line)
        if special:
            close()
            kind, value, words = special.groups()
            blocks.append((kind, value.strip(), words.strip()))
        elif line.startswith("{"):
            raise BookProblem(f"line {number}: not understood: {line[:50]!r}")
        elif line.startswith("## "):
            close()
            blocks.append(("h", line[3:].strip()))
        elif line.startswith("- "):
            add("ul", line[2:].strip())
        elif re.match(r"^\d+\. ", line):
            add("ol", line.split(". ", 1)[1].strip())
        elif re.match(r"^\[ ?\] ", line):
            add("check", line.split("] ", 1)[1].strip())
        elif line.startswith("|"):
            if not re.fullmatch(r"[|\s:-]+", line):
                add("table", _row(line))
        elif line.startswith(">"):
            words = line[1:].strip()
            if words:
                add("box", words)
        else:
            para.append(line)
        fresh = False
    if blocks:
        close()
    for chapter in chapters:
        for block in chapter["blocks"]:
            if block[0] == "table" and (len(block[1]) < 2 or len({len(r) for r in block[1]}) != 1):
                raise BookProblem(f"{chapter['title']}: a table has rows of different length: {block[1][0]}")
    return {"meta": meta, "chapters": chapters}


def load(key):
    path = TEXTS / f"{key}.md"
    book = parse(path.read_text(encoding="utf-8"))
    book["key"] = key
    return book


def keys():
    return sorted(p.stem for p in TEXTS.glob("*.md"))


def strings(chapter):
    """Every piece of text a reader sees in a chapter: (kind, text)."""
    yield "title", chapter["title"]
    for block in chapter["blocks"]:
        if block[0] in ("h", "p"):
            yield block
        elif block[0] in ("pic", "notes"):
            yield block[0], block[2]
        elif block[0] == "table":
            for row in block[1]:
                for cell in row:
                    yield "cell", cell
        else:
            for item in block[1]:
                yield block[0], item


def word_count(book):
    return sum(len(re.findall(r"[A-Za-z0-9][\w'.,-]*", text)) for c in book["chapters"] for _k, text in strings(c))


def plain(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def formula_parts(word):
    """A formula may go on in the next line after a comma; every other word stays whole."""
    return re.split(r"(?<=,)(?=.)", word) if word.startswith("=") else [word]


# ---- pictures --------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=48)          # one layout asks for the same picture many times; nobody changes it
def sheet_picture(name, wide):
    """Page 1 of one of our own printables in grey, `wide` pixels; its white border is cut off."""
    from PIL import Image, ImageOps
    source = PRINTABLES / f"{name}-Letter.pdf"
    if not source.is_file():
        raise BookProblem(f"no printable called {name!r}")
    if not shutil.which("pdftoppm"):
        raise BookProblem("Poppler (pdftoppm) is missing")
    raw = subprocess.run(["pdftoppm", "-r", "300", "-f", "1", "-l", "1", "-gray", str(source)], check=True, capture_output=True).stdout
    image = Image.open(io.BytesIO(raw)).convert("L")
    box = ImageOps.invert(image).point(lambda v: 255 if v > 12 else 0).getbbox()
    if box:
        pad = 24
        image = image.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(image.width, box[2] + pad), min(image.height, box[3] + pad)))
    high = round(image.height * wide / image.width)
    return image.resize((wide, high), Image.LANCZOS)


# ---- EPUB ------------------------------------------------------------------------------------------------

CSS = """body{font-family:serif;line-height:1.5;margin:0 4%}
h1{font-size:1.6em;line-height:1.2;margin:1.6em 0 .9em}h2{font-size:1.18em;line-height:1.3;margin:1.6em 0 .4em}
h1,h2,th,.box-title,.num{font-family:sans-serif}h1,h2{page-break-after:avoid;break-after:avoid}
p{margin:0 0 .8em}ul,ol{margin:0 0 1em;padding-left:1.5em}li{margin:0 0 .35em}ul.check{list-style:none;padding-left:.2em}
table{border-collapse:collapse;width:100%;margin:.6em 0 1.2em;font-size:.86em}th,td{border:1px solid #888;padding:.35em .45em;text-align:left;vertical-align:top}
th{background:#e8e8e8;color:#111}tr.total td{font-weight:bold}
.box{border:1px solid #777;border-left-width:.35em;padding:.7em .9em .1em;margin:1em 0 1.3em}.box-title{font-weight:bold}
figure{margin:1em 0;text-align:center}figure img{max-width:88%;height:auto;border:1px solid #999}figcaption{font-size:.85em;margin-top:.4em}
.note{border-top:1px solid #777;border-bottom:1px solid #777;padding:.6em 0;margin:1em 0}.num{font-size:.85em;letter-spacing:.08em;margin:2.2em 0 0}
h1.after{margin-top:.2em}.cover{text-align:center;margin:0}.cover img{max-width:100%;max-height:100%}
.title-page{text-align:center;margin-top:22%}.title-page h1{font-size:2em}
"""


def curly(text):
    """Printed quotation marks for sentences. A formula keeps the straight ones, or it would not work when copied."""
    parts = re.split(r"(^=.*$|=[A-Z]+\((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*\))", text)
    return "".join(p if n % 2 else _curly(p) for n, p in enumerate(parts))


def _curly(text):
    text = re.sub(r"(^|[\s(\[*])\"", "\\1\u201c", text)
    text = text.replace('"', "\u201d")
    text = re.sub(r"(^|[\s(\[\u201c*])'", "\\1\u2018", text)
    return text.replace("'", "\u2019")


def _x(text):
    """Escaped XHTML of one piece of text, **bold** kept."""
    out = html.escape(curly(text), quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)


def _page(title, body, kind="", cls=""):
    attr = f' epub:type="{kind}"' if kind else ""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">\n<head><meta charset="UTF-8"/><title>' + html.escape(curly(title), quote=False)
            + '</title><link rel="stylesheet" type="text/css" href="style.css"/></head>\n<body><section' + attr
            + (f' class="{cls}"' if cls else "") + '>\n' + body + "\n</section></body>\n</html>\n")


def _chapter_html(chapter, number, sections):
    out = [f'<p class="num">CHAPTER {number}</p><h1 class="after">{_x(chapter["title"])}</h1>']
    count = 0
    for block in chapter["blocks"]:
        kind = block[0]
        if kind == "h":
            count += 1
            anchor = f"s{number}-{count}"
            sections.append((block[1], anchor))
            out.append(f'<h2 id="{anchor}">{_x(block[1])}</h2>')
        elif kind == "p":
            out.append(f"<p>{_x(block[1])}</p>")
        elif kind in ("ul", "ol"):
            out.append(f"<{kind}>" + "".join(f"<li>{_x(i)}</li>" for i in block[1]) + f"</{kind}>")
        elif kind == "check":
            out.append('<ul class="check">' + "".join(f"<li>\u2610 {_x(i)}</li>" for i in block[1]) + "</ul>")
        elif kind == "table":
            head, *rows = block[1]
            out.append("<table><thead><tr>" + "".join(f'<th scope="col">{_x(c)}</th>' for c in head) + "</tr></thead><tbody>" + "".join(
                f'<tr{" class=" + chr(34) + "total" + chr(34) if r[0].lower().startswith("total") else ""}>' + "".join(f"<td>{_x(c).replace(',', ',<wbr/>') if c.startswith('=') else _x(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")
        elif kind == "box":
            out.append(f'<aside class="box"><p class="box-title">{_x(block[1][0])}</p>' + "".join(f"<p>{_x(i)}</p>" for i in block[1][1:]) + "</aside>")
        elif kind == "pic":
            out.append(f'<figure><img src="{block[1]}.jpg" alt="{html.escape(curly(plain(block[2])))}"/><figcaption>{_x(block[2])}</figcaption></figure>')
        else:
            out.append(f'<p class="note"><strong>For your notebook:</strong> {_x(block[2])}</p>')
    return "\n".join(out)


def about_words(meta):
    """The honest page at the end of every book."""
    return ["This book was written with the help of an AI tool (Claude) and checked with programs of our own: they look for sentences that stand twice, for sums that do not add up and for promises.",
            "All people in the examples are invented. The amounts have no currency sign: read them in your own currency.",
            "It explains how to plan and keep records. It is not advice on law, tax, health or investments."]


def epub(book, target, cover_jpg):
    """Write the EPUB 3 file. cover_jpg: bytes of the front cover."""
    meta, chapters = book["meta"], book["chapters"]
    uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "chilli-gavva-book:" + book["key"]))
    files, spine, nav, pics = {}, [], [], []
    files["cover.xhtml"] = _page("Cover", f'<p class="cover"><img src="cover.jpg" alt="Cover of {html.escape(curly(meta["title"]))}"/></p>', "cover")
    files["title.xhtml"] = _page(meta["title"], f'<h1>{_x(meta["title"])}</h1><p>{_x(meta["subtitle"])}</p>', "titlepage", "title-page")
    spine += ["cover.xhtml", "title.xhtml", "nav.xhtml"]
    for number, chapter in enumerate(chapters, 1):
        name, sections = f"chapter-{number:02d}.xhtml", []
        files[name] = _page(chapter["title"], _chapter_html(chapter, number, sections), "chapter")
        spine.append(name)
        nav.append((f"{number}. {chapter['title']}", name, sections))
        pics += [b[1] for b in chapter["blocks"] if b[0] == "pic" and b[1] not in pics]
    files["about.xhtml"] = _page("About this book", "<h1>About this book</h1>" + "".join(f"<p>{_x(t)}</p>" for t in about_words(meta)), "colophon")
    spine.append("about.xhtml")
    nav.append(("About this book", "about.xhtml", []))
    files["nav.xhtml"] = _page("Contents", '<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>' + "".join(
        f'<li><a href="{n}">{_x(t)}</a>' + ("<ol>" + "".join(f'<li><a href="{n}#{a}">{_x(s)}</a></li>' for s, a in secs) + "</ol>" if secs else "") + "</li>"
        for t, n, secs in nav) + '</ol></nav><nav epub:type="landmarks" hidden="hidden"><h2>Parts</h2><ol><li><a epub:type="toc" href="nav.xhtml">Contents</a></li>'
        '<li><a epub:type="bodymatter" href="chapter-01.xhtml">Start</a></li></ol></nav>')
    points, order = [], 0
    for t, n, secs in nav:
        order += 1
        points.append(f'<navPoint id="n{order}" playOrder="{order}"><navLabel><text>{html.escape(curly(plain(t)), quote=False)}</text></navLabel><content src="{n}"/></navPoint>')
    files["toc.ncx"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head>'
                        f'<meta name="dtb:uid" content="{uid}"/><meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head>'
                        f'<docTitle><text>{html.escape(meta["title"])}</text></docTitle><navMap>{"".join(points)}</navMap></ncx>\n')
    files["style.css"] = CSS
    binary = {"cover.jpg": cover_jpg}
    for name in pics:
        buffer = io.BytesIO()
        sheet_picture(name, 1000).save(buffer, "JPEG", quality=80, optimize=True)
        binary[name + ".jpg"] = buffer.getvalue()
    kinds = {".xhtml": "application/xhtml+xml", ".ncx": "application/x-dtbncx+xml", ".css": "text/css", ".jpg": "image/jpeg"}
    items = []
    for name in sorted(list(files) + list(binary)):
        extra = ' properties="nav"' if name == "nav.xhtml" else ' properties="cover-image"' if name == "cover.jpg" else ""
        items.append(f'<item id="{re.sub(r"[^a-z0-9]", "-", name)}" href="{name}" media-type="{kinds[Path(name).suffix]}"{extra}/>')
    features = "".join(f'<meta property="schema:{n}">{v}</meta>' for n, v in (
        ("accessMode", "textual"), ("accessMode", "visual"), ("accessModeSufficient", "textual"), ("accessibilityFeature", "tableOfContents"),
        ("accessibilityFeature", "readingOrder"), ("accessibilityFeature", "alternativeText"), ("accessibilityHazard", "none")))
    files["content.opf"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="en" prefix="schema: http://schema.org/">\n'
        f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">{uid}</dc:identifier><dc:title>{html.escape(curly(meta["title"]), quote=False)}</dc:title>'
        f'<dc:language>en</dc:language><dc:creator>{html.escape(meta.get("author", "Chilli Gavva"))}</dc:creator><dc:description>{html.escape(curly(meta["subtitle"]), quote=False)}</dc:description>'
        f'<meta property="dcterms:modified">{STAMP}</meta><meta name="cover" content="cover-jpg"/>{features}</metadata>\n<manifest>{"".join(items)}</manifest>\n'
        '<spine toc="toc-ncx">' + "".join(f'<itemref idref="{re.sub(r"[^a-z0-9]", "-", n)}"/>' for n in spine) + "</spine>\n</package>\n")
    container = ('<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                 '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>\n')
    target = Path(target)
    with zipfile.ZipFile(target, "w") as z:
        def put(name, data, how=zipfile.ZIP_DEFLATED):
            info = zipfile.ZipInfo(name, (2026, 12, 24, 0, 0, 0))
            info.compress_type, info.external_attr = how, 0o644 << 16
            z.writestr(info, data)
        put("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        put("META-INF/container.xml", container)
        for name in sorted(files):
            put("OEBPS/" + name, files[name])
        for name in sorted(binary):
            put("OEBPS/" + name, binary[name], zipfile.ZIP_STORED)
    return target


OPF, DC, XH, OPS = "{http://www.idpf.org/2007/opf}", "{http://purl.org/dc/elements/1.1/}", "{http://www.w3.org/1999/xhtml}", "{http://www.idpf.org/2007/ops}"


def check_epub(path):
    """Read an EPUB back and list what breaks the EPUB 3 rules we know. It is our own check, not the official EPUBCheck."""
    bad = []
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        if not infos or names[0] != "mimetype" or infos[0].compress_type != zipfile.ZIP_STORED or infos[0].extra or z.read("mimetype") != b"application/epub+zip":
            bad.append("mimetype must be the first file, not compressed")
        if len(names) != len(set(names)):
            bad.append("a file is in the EPUB twice")
        trees = {}
        for name in names:
            if name.endswith((".xhtml", ".opf", ".ncx", ".xml")):
                try:
                    trees[name] = ET.fromstring(z.read(name))
                except ET.ParseError as exc:
                    bad.append(f"{name} is not well-formed: {exc}")
        box = trees.get("META-INF/container.xml")
        root = box.find(".//{urn:oasis:names:tc:opendocument:xmlns:container}rootfile") if box is not None else None
        opf_name = root.get("full-path") if root is not None else ""
        opf = trees.get(opf_name)
        if opf is None:
            return bad + ["no package file"]
        folder = opf_name.rpartition("/")[0] + "/"
        if opf.get("version") != "3.0":
            bad.append("package is not version 3.0")
        for tag in ("identifier", "title", "language"):
            node = opf.find(f".//{DC}{tag}")
            if node is None or not (node.text or "").strip():
                bad.append(f"dc:{tag} missing")
        uid = opf.find(f".//{DC}identifier[@id='{opf.get('unique-identifier')}']")
        if uid is None:
            bad.append("unique-identifier points nowhere")
        times = [m.text or "" for m in opf.iter(OPF + "meta") if m.get("property") == "dcterms:modified"]
        if len(times) != 1 or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", times[0]):
            bad.append("dcterms:modified missing or in a wrong form")
        items = {i.get("id"): i for i in opf.iter(OPF + "item")}
        if len(items) != len(list(opf.iter(OPF + "item"))):
            bad.append("two manifest items share an id")
        listed = {folder + i.get("href") for i in items.values()}
        real = {n for n in names if n not in ("mimetype", "META-INF/container.xml", opf_name)}
        bad += [f"in the manifest but missing: {n}" for n in sorted(listed - real)] + [f"not in the manifest: {n}" for n in sorted(real - listed)]
        if sum("cover-image" in (i.get("properties") or "") for i in items.values()) != 1:
            bad.append("no cover picture named")
        navs = [folder + i.get("href") for i in items.values() if "nav" in (i.get("properties") or "").split()]
        spine = [r.get("idref") for r in opf.iter(OPF + "itemref")]
        bad += [f"spine names an unknown item: {s}" for s in spine if s not in items]
        if len(spine) != len(set(spine)):
            bad.append("a page is in the spine twice")
        pages = {folder + items[s].get("href") for s in spine if s in items}
        ids = {}
        for name, tree in trees.items():
            if name.endswith(".xhtml"):
                found = [n.get("id") for n in tree.iter() if n.get("id")]
                ids[name] = set(found)
                if len(found) != len(set(found)):
                    bad.append(f"{name}: an id is used twice")
                if name not in pages:
                    bad.append(f"{name} is not in the reading order")
                title = tree.find(f".//{XH}title")
                if title is None or not (title.text or "").strip():
                    bad.append(f"{name}: no title")
        for name, tree in trees.items():
            if not name.endswith(".xhtml"):
                continue
            for node in tree.iter():
                link = node.get("href") or node.get("src")
                if node.tag == XH + "img" and not (node.get("alt") or "").strip():
                    bad.append(f"{name}: picture without a description")
                if not link:
                    continue
                if re.match(r"[a-z]+:", link):
                    bad.append(f"{name}: link that leaves the book: {link}")
                    continue
                page, _, mark = link.partition("#")
                goal = folder + page if page else name
                if goal not in real:
                    bad.append(f"{name}: dead link {link}")
                elif mark and mark not in ids.get(goal, ()):
                    bad.append(f"{name}: link to a missing place {link}")
        if len(navs) != 1:
            bad.append("there must be one contents page")
        else:
            toc = next((n for n in trees[navs[0]].iter(XH + "nav") if n.get(OPS + "type") == "toc"), None)
            linked = {folder + a.get("href").partition("#")[0] for a in toc.iter(XH + "a")} if toc is not None else set()
            missing = [n for n in sorted(pages) if n.rpartition("/")[2].startswith("chapter") and n not in linked]
            if toc is None or missing:
                bad.append(f"contents page is incomplete: {missing[:3]}")
        for name in names:
            if name.endswith(".jpg") and z.read(name)[:2] != b"\xff\xd8":
                bad.append(f"{name} is not a JPEG")
    return bad


# ---- print PDF -------------------------------------------------------------------------------------------

class Setter:
    """Sets the text on pages of a fixed size. One pass to count, one pass with the right margins and page numbers."""

    def __init__(self, book, trim, pages, contents, size=None, tight=()):
        self.book, self.trim, self.contents = book, trim, contents
        self.w, self.h = (v * 72 for v in kdp_interior.TRIMS[trim])
        self.m = {**kdp_interior.margins(max(kdp_interior.MIN_PAGES, pages)), "outside": 0.6, "top": 0.62, "bottom": 0.6}
        self.s = size or (10.3 if trim == "6x9" else 11.5)
        self.lines = 1.47
        self.lead = self.s * self.lines
        self.tight, self.short = tight, set()               # chapters set a little closer; chapters that end with a few lines
        self.sheets, self.entries, self.head, self.held = [], [], "", None

    # -- pages
    def new(self, running=True):
        c = Canvas(self.w, self.h)
        self.sheets.append(c)
        n = len(self.sheets)
        self.c = c
        self.x0, self.y0, self.x1, self.y1 = kdp_interior.safe_box(n, self.trim, self.m)
        self.floor = self.y0 + 22
        self.y = self.y1
        if running and n > 2:
            words = self.book["meta"]["title"] if n % 2 == 0 else self.head
            size = 7.8
            while width(words, size) > self.x1 - self.x0:
                size -= 0.2
            (c.text if n % 2 == 0 else c.right)(self.x0 if n % 2 == 0 else self.x1, self.y1 - 6, words, max(7, size), False, GREY)
            self.y = self.y1 - 26
        if n > 1:
            (c.text if n % 2 == 0 else c.right)(self.x0 if n % 2 == 0 else self.x1, self.y0 + 2, str(n), 8.5, True, GREY)
        self.top = self.y

    def need(self, high):
        if self.y - high < self.floor:
            self.new()
            return True
        return False

    # -- words
    def pieces(self, text, size, room, bold=False):
        """Lines of [(word, bold)]; **bold** may cover several words."""
        words, on, open_end = [], bold, False
        for part in re.split(r"(\*\*)", text):
            if part == "**":
                on = not on
                continue
            if not part:
                continue
            glue = bool(words) and open_end and not part[0].isspace()
            open_end = not part[-1].isspace()
            for i, w in enumerate(part.split()):
                if i == 0 and glue:
                    words[-1].append((w, on))
                else:
                    words.append([(w, on)])
        lines, line, used = [], [], 0.0
        space = width(" ", size)
        for word in words:
            for k, chunk in enumerate([[(w, word[0][1])] for w in formula_parts(word[0][0])] if len(word) == 1 else [word]):
                wide = sum(width(w, size, b) for w, b in chunk)
                gap = 0 if k or not line else space
                if line and used + gap + wide > room:
                    lines.append(line)
                    line, used, gap = [], 0.0, 0
                used += gap + wide
                if k and line:
                    line[-1] = line[-1] + chunk
                else:
                    line.append(chunk)
        if line:
            lines.append(line)
        return lines

    def put(self, x, y, line, size, color=INK):
        """One line; runs of the same weight are one piece of text."""
        run, on, start = "", None, x
        space = width(" ", size)
        for i, word in enumerate(line):
            for j, (w, b) in enumerate(word):
                gap = " " if i and j == 0 else ""
                if on is None or b == on:
                    run, on = run + gap + w, b
                else:
                    self.c.text(start, y, run, size, on, color)
                    start += width(run, size, on) + (space if gap else 0)
                    run, on = w, b
        if run:
            self.c.text(start, y, run, size, on, color)

    def para(self, text, x=0.0, mark="", after=None, bold=False, size=None):
        size = size or self.s
        lead = size * self.lines
        lines = self.pieces(text, size, self.x1 - self.x0 - x, bold)
        for i, line in enumerate(lines):
            left = len(lines) - i
            self.need(lead * (2 if i == 0 and len(lines) > 1 or left == 2 else 1))       # never one line alone on a page
            self.y -= lead
            if i == 0 and mark:
                if mark == "box":
                    self.c.rect(self.x0 + x - 15, self.y - 1, 8.6, 8.6, INK, 0.8)
                elif mark == "dot":
                    self.c.disc(self.x0 + x - 9, self.y + size * 0.3, 1.7, INK)
                else:
                    self.c.right(self.x0 + x - 5, self.y, mark, size, True)
            self.put(self.x0 + x, self.y, line, size)
        self.y -= self.lead * 0.42 if after is None else after

    def heading(self, text):
        size = self.s * 1.24
        lines = kdp_pdf.wrap(text, size, self.x1 - self.x0, True)
        high = len(lines) * size * 1.25
        if self.y < self.top:
            self.y -= self.s * 0.8
        self.need(high + self.lead * 3.2)
        for line in lines:
            self.y -= size * 1.25
            self.c.text(self.x0, self.y, line, size, True)
        self.y -= self.s * 0.25

    def chapter(self, number, title):
        self.head = title
        self.new(running=False)
        self.entries.append((f"{number}" if number else "", title, len(self.sheets)))
        size = 23 if self.trim == "6x9" else 28
        self.y -= 58
        if number:
            self.c.text(self.x0, self.y, f"CHAPTER {number}", 9, True, GREY)
            self.y -= 8
        for line in kdp_pdf.wrap(title, size, self.x1 - self.x0, True):
            self.y -= size * 1.16
            self.c.text(self.x0, self.y, line, size, True)
        self.y -= 15
        self.c.fill(self.x0, self.y, 46, 3.4, INK)
        self.y -= 14

    def table(self, rows):
        size = max(7.6, self.s - 1.8)
        lead, pad, room = size * 1.32, 4.0, self.x1 - self.x0
        count = len(rows[0])
        least = [max(max(width(w, size, True) for v in (plain(r[i]).split() or [""]) for w in formula_parts(v)) for r in rows) + 2 * pad for i in range(count)]
        wish = [max(width(plain(r[i]), size, True) for r in rows) + 2 * pad + 1 for i in range(count)]
        while sum(least) > room and size > 7.0:
            size -= 0.2
            lead = size * 1.32
            least = [max(max(width(w, size, True) for v in (plain(r[i]).split() or [""]) for w in formula_parts(v)) for r in rows) + 2 * pad for i in range(count)]
            wish = [max(width(plain(r[i]), size, True) for r in rows) + 2 * pad + 1 for i in range(count)]
        if sum(least) > room + 0.5:
            raise BookProblem(f"table too wide for the page: {rows[0]}")
        if sum(wish) <= room:
            wide = [w + (room - sum(wish)) * w / sum(wish) for w in wish]
        else:
            extra = room - sum(least)
            want = [max(0.0, w - l) for w, l in zip(wish, least)]
            wide = [l + extra * v / (sum(want) or 1) for l, v in zip(least, want)]

        def row(cells, head=False):
            bold = head or cells[0].lower().startswith("total")
            made = [self.pieces(c, size, w - 2 * pad + 0.01, bold) for c, w in zip(cells, wide)]
            return made, max(1, max(len(m) for m in made)) * lead + 2 * pad - 1

        def draw(cells, head=False):
            made, high = row(cells, head)
            if head:
                self.c.fill(self.x0, self.y - high, room, high, SOFT)
            x = self.x0
            for lines, w in zip(made, wide):
                for i, line in enumerate(lines):
                    self.put(x + pad, self.y - pad - lead * i - size * 0.86, line, size)
                self.c.rect(x, self.y - high, w, high, LINE, 0.5)
                x += w
            self.y -= high
        heads = row(rows[0], True)[1]
        whole = heads + sum(row(r)[1] for r in rows[1:])
        if whole < (self.top - self.floor) * 0.45:
            self.need(whole + 4)
        self.need(heads + row(rows[1])[1] + 4)
        self.y -= 3
        draw(rows[0], True)
        for i, r in enumerate(rows[1:]):
            more = row(rows[i + 2])[1] if i == len(rows) - 3 else 0                     # the last two rows stay together
            if self.need(row(r)[1] + more + 1):
                draw(rows[0], True)
            draw(r)
        self.y -= self.lead * 0.85

    def box(self, items):
        size, pad = self.s - 0.3, 10.0
        lead, room = size * 1.42, self.x1 - self.x0 - 2 * pad - 5
        parts = [self.pieces(t, size, room, i == 0) for i, t in enumerate(items)]
        lines = [(line, n and k == 0) for n, part in enumerate(parts) for k, line in enumerate(part)]
        high = len(lines) * lead + pad * 1.5 + 3.5 * (len(items) - 1)
        left = self.y - self.floor
        if high + 6 > left and not (left > (self.top - self.floor) * 0.22 and left > lead * 5 + pad * 3 and len(lines) > 7):
            self.new()                                                  # a small rest of the page: the box starts on the next one
        self.y -= 6
        while lines:
            fits = max(2, int((self.y - self.floor - pad * 1.5) / (lead + 1.2)))
            if 0 < len(lines) - fits < 3:
                fits = len(lines) - 3                                   # never one or two lines alone on the next page
            now, lines = lines[:fits], lines[fits:]
            part_high = pad * 1.5 + sum(lead + (3.5 if gap else 0) for _l, gap in now)
            self.c.fill(self.x0, self.y - part_high, self.x1 - self.x0, part_high, "#f3f3f3")
            self.c.fill(self.x0, self.y - part_high, 3.5, part_high, INK)
            y = self.y - pad * 0.7
            for line, gap in now:
                y -= lead + (3.5 if gap else 0)
                self.put(self.x0 + pad + 5, y + lead * 0.26, line, size)
            self.y -= part_high
            if lines:
                self.new()
        self.y -= self.lead * 0.85

    def pic(self, name, words, last=False):
        room = self.x1 - self.x0
        probe = sheet_picture(name, 300)
        ratio = probe.height / probe.width
        high = min(room * 0.86 * ratio, (self.top - self.floor) * 0.62)
        wide = high / ratio
        lines = kdp_pdf.wrap(words, 8.6, room * 0.9)
        if self.y < self.top:
            self.y -= 7
        below = 12 * len(lines) + 22
        left = self.y - self.floor - below
        if left < high and left >= high * 0.72:
            high, wide = left, left / ratio                             # a little smaller, and it stays with its text
        elif left < high and not last and self.y - self.floor > (self.top - self.floor) * 0.18:
            self.held = (name, words)                                   # the text goes on, the picture opens the next page
            return
        self.need(high + below)
        self.y -= high + 6
        x = self.x0 + (room - wide) / 2
        self.c.image(x, self.y, wide, high, sheet_picture(name, int(wide / 72 * 304) + 1))
        self.c.rect(x, self.y, wide, high, GREY, 0.6)
        self.y -= 4
        for line in lines:
            self.y -= 11.6
            self.c.center((self.x0 + self.x1) / 2, self.y, line, 8.6, False, GREY)
        self.y -= self.lead

    def notes(self, count, words):
        step = 21.0
        head = kdp_pdf.wrap(words, self.s, self.x1 - self.x0, True)
        self.need(len(head) * self.lead + step * 3 + 6)
        for line in head:
            self.y -= self.lead
            self.c.text(self.x0, self.y, line, self.s, True)
        for _ in range(int(count)):
            if self.y - step < self.floor:
                break
            self.y -= step
            self.c.line(self.x0, self.y, self.x1, self.y, LINE, 0.6)
        self.y -= self.lead

    def note_page(self, words):
        self.head = "Notes"
        self.new()
        self.y -= 12
        self.c.text(self.x0, self.y, words, self.s * 1.24, True)
        self.y -= 8
        while self.y - 21 > self.floor:
            self.y -= 21
            self.c.line(self.x0, self.y, self.x1, self.y, LINE, 0.6)

    # -- the whole book
    def run(self):
        meta = self.book["meta"]
        self.new(running=False)
        size = 27 if self.trim == "6x9" else 34
        self.y -= self.h * 0.2
        for line in kdp_pdf.wrap(meta["title"], size, self.x1 - self.x0, True):
            self.y -= size * 1.18
            self.c.text(self.x0, self.y, line, size, True)
        self.y -= 16
        self.c.fill(self.x0, self.y, 60, 4, INK)
        self.y -= 12
        for line in kdp_pdf.wrap(meta["subtitle"], 12.5, self.x1 - self.x0):
            self.y -= 18
            self.c.text(self.x0, self.y, line, 12.5, False, GREY)
        self.new(running=False)
        self.y -= 26
        self.c.text(self.x0, self.y, "About this book", self.s * 1.24, True)
        self.y -= 6
        for text in about_words(meta):
            self.para(text)
        self.new(running=False)
        self.y -= 30
        self.c.text(self.x0, self.y, "Contents", 20, True)
        self.y -= 14
        for number, title, page in self.contents:
            lines = kdp_pdf.wrap(title, self.s, self.x1 - self.x0 - 56)
            self.need(self.lead * len(lines) + 4)
            self.y -= 4
            for i, line in enumerate(lines):
                self.y -= self.lead
                if i == 0:
                    self.c.text(self.x0, self.y, number, self.s, True)
                self.c.text(self.x0 + 22, self.y, line, self.s)
            x = self.x0 + 22 + width(lines[-1], self.s) + 7
            while x < self.x1 - 26:
                self.c.fill(x, self.y, 1.1, 1.1, LINE)
                x += 6
            self.c.right(self.x1, self.y, str(page), self.s, True)
        for number, chapter in enumerate(self.book["chapters"], 1):
            self.lines = 1.42 if number in self.tight else 1.47
            self.lead = self.s * self.lines
            self.chapter(number, chapter["title"])
            for block in chapter["blocks"]:
                kind = block[0]
                if self.held:
                    held, self.held = self.held, None
                    self.pic(*held)
                if kind == "h":
                    self.heading(block[1])
                elif kind == "p":
                    self.para(block[1])
                elif kind in ("ul", "ol", "check"):
                    for i, item in enumerate(block[1], 1):
                        self.para(item, 20, {"ul": "dot", "check": "box"}.get(kind, f"{i}."), after=self.lead * 0.16)
                    self.y -= self.lead * 0.3
                elif kind == "table":
                    self.table(block[1])
                elif kind == "box":
                    self.box(block[1])
                elif kind == "pic":
                    self.pic(block[1], block[2])
                else:
                    self.notes(block[1], block[2])
            if self.held:
                held, self.held = self.held, None
                self.pic(*held, last=True)
            if self.top - self.y < self.lead * 7:
                self.short.add(number)
        for words in ("What I will do first", "What worked for me", "Dates to remember"):
            self.note_page(words)
        if len(self.sheets) % 2:
            self.note_page("Ideas for next time")
        return self


def pages_of(book, trim="6x9"):
    """The finished inside as canvases (margins and page numbers belong to the final page count)."""
    count, contents = 160, [(str(i), c["title"], 100) for i, c in enumerate(book["chapters"], 1)]
    tight, tried = set(), False
    for _ in range(9):
        made = Setter(book, trim, count, contents, tight=tight).run()
        if len(made.sheets) == count and made.entries == contents:
            if tried or not made.short:
                return made.sheets, made.entries
            tight, tried = set(made.short), True
        count, contents = len(made.sheets), made.entries
    raise BookProblem("the page count does not settle")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
