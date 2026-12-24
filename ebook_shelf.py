"""ebook_shelf.py - finished folders of our how-to books for the book shops (V3-D).

build(key, out_dir) writes <out>/<key>/
  kindle/       book.epub, cover.jpg, UPLOAD.html          Amazon Kindle
  google-play/  book.epub, cover.jpg, UPLOAD.html          Google Play Books
  pothi/        book.pdf (page 1 is the cover), book.epub  Pothi.com
  our-shop/     product.zip (EPUB and PDF), cover pictures, sample chapter, listing.txt
paper(key, out_dir) writes the paperback edition (interior.pdf, cover.pdf) and checks it with kdp_rules.
Everything is read back; a broken rule stops the book. Nothing is uploaded. Prices are plain numbers for the owner's private
chat (price_advice) and stand in no file.
"""
import html
import io
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

import ebook_covers
import ebook_kit
import ebook_reader
import ebook_words
import kdp_interior
import kdp_listing
import kdp_pdf
import kdp_rules
import shelf_export

READ = "2026-12-24"
HOW_MADE = "How it was made: the text and the program that draws the pages were written with the help of an AI tool (Claude). No picture generator was used. The people in the examples are invented."
SHOPS = {
    "kindle": {"name": "Amazon Kindle", "start": "https://kdp.amazon.com/", "rules": "https://kdp.amazon.com/en_US/help/topic/G202172740",
               "slow": "Two new eBooks a week, that is Amazon's limit. Do not tick KDP Select: it would forbid the same book on Google Play and Pothi."},
    "google-play": {"name": "Google Play Books", "start": "https://play.google.com/books/publish/", "rules": "https://support.google.com/books/partner/answer/1067634?hl=en",
                    "slow": "eBooks only. The first time Google asks for your name, bank and tax papers: only you fill those in."},
    "pothi": {"name": "Pothi.com", "start": "https://pothi.com/", "rules": "https://pothi.com/ebook-publishing-details",
              "slow": "The PDF goes first. Price and texts come after their check (one or two working days)."},
}


class BookProblem(ValueError):
    pass


def words_of(key):
    """The hand-written shop texts of a book."""
    data = dict(ebook_words.BOOKS[key])
    book = ebook_kit.load(key)
    data.update(key=key, title=book["meta"]["title"], subtitle=book["meta"]["subtitle"], author=book["meta"].get("author", "Chilli Gavva"),
                chapters=[c["title"] for c in book["chapters"]])
    data["description"] = "\n\n".join([data["about"], "In this book:\n" + "\n".join("- " + p for p in data["points"]), data["honest"], HOW_MADE])
    return data


def check_words(data):
    """Rules of all three shops for the words, the strictest one counts."""
    bad = kdp_rules.check_words(data["title"], data["subtitle"], data["keywords"], data["description"])
    if len(data["keywords"]) != 7:
        bad.append(f"{len(data['keywords'])} search phrases, 7 are possible")
    if len(data["categories"]) != 2:
        bad.append("two categories are needed")
    if len(data["description"]) > 3900:
        bad.append(f"description has {len(data['description'])} letters")
    both = set(re.findall(r"[a-z]+", (data["title"] + " " + data["subtitle"]).lower()))
    for phrase in data["keywords"]:
        if set(phrase.lower().split()) <= both:
            bad.append(f"search phrase says only what the title says: {phrase!r}")
    text = " ".join([data["description"]] + list(data["keywords"]))
    for pattern, label in shelf_export.FORBIDDEN:
        hit = re.search(pattern, text, re.I)
        if hit:
            bad.append(f"{label}: {hit[0]!r}")
    for pattern in ebook_reader.PROMISE + ebook_reader.FILLER:
        hit = re.search(pattern, text, re.I)
        if hit:
            bad.append(f"promise or empty word: {hit[0]!r}")
    return bad


def check_claims(data, book):
    """Every number in the shop text must be true for the book: 'forty steps', '12 chapters', 'four letters' are written with <n:what>."""
    bad, m = [], ebook_reader.measure(book)
    for number, what in re.findall(r"\b(\d+)[ -](chapters?|tables?|pictures?|words)\b", data["description"]):
        real = m[what.rstrip("s") + "s"]
        if int(number) != real:
            bad.append(f"the text says {number} {what}, the book has {real}")
    everything = " ".join(t for c in book["chapters"] for _k, t in ebook_kit.strings(c)).lower()
    for proof in data["proof"]:
        if proof.lower() not in everything:
            bad.append(f"the shop text is based on {proof!r}, but the book does not say it")
    return bad


# ---- PDF for reading ---------------------------------------------------------------------------------------

def reading_pdf(book, target, only=None):
    """The inside with the front cover as page 1. only: a chapter number, for the sample."""
    pages, entries = ebook_kit.pages_of(book)
    if only:
        first = entries[only - 1][2]
        last = entries[only][2] - 1 if only < len(entries) else len(pages)
        pages = [pages[0], pages[1], pages[2]] + pages[first - 1:last]
    front = ebook_covers._canvas(book)
    small = kdp_pdf.Canvas(432, 691.2)
    small.ops = front.ops
    kdp_pdf.write(target, [small] + pages, colour=True)
    return len(pages) + 1


def wide_cover(book, size=(1280, 720)):
    """Shop picture: the book on a quiet ground, title readable."""
    from PIL import Image, ImageDraw, ImageFilter
    import mockups
    ground, dark_ink = ebook_covers.ART[book["key"]][:2]
    dark = sum(shelf_export._rgb(ground)) < 420
    im = Image.new("RGB", size, shelf_export._light(ground, .86) if dark else (250, 247, 242))
    w, h = size
    square = w == h
    high = round(h * (.8 if square else .86))
    face = ebook_covers.front(book, 800).resize((round(high / 1.6), high), Image.LANCZOS)
    x, y = ((w - face.width) // 2, (h - high) // 2) if square else (round(w * .07), (h - high) // 2)
    shade = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shade).rectangle((x + 10, y + 12, x + face.width + 10, y + high + 12), fill=110)
    im.paste((35, 40, 45), (0, 0), shade.filter(ImageFilter.GaussianBlur(12)))
    im.paste(face, (x, y))
    if square:
        return im
    d, left = ImageDraw.Draw(im), x + face.width + round(w * .06)
    room = w - left - round(w * .05)
    data = ebook_words.BOOKS[book["key"]]
    m = ebook_reader.measure(book)
    lines, font = mockups.fit(data["line"], "bold", 50, 32, room, 4)
    top = round(h * .24)
    for line in lines:
        mockups.draw_text(d, (left, top), line, font, (28, 34, 40))
        top += mockups._line_h(font)
    top += 24
    for text in (f"{m['chapters']} chapters with filled examples", f"{m['tables'] + m['boxes']} tables and example boxes", "EPUB for phones and readers, PDF to print"):
        wrapped, f = mockups.fit(text, "regular", 28, 20, room - 34, 2)
        d.ellipse((left, top + 11, left + 13, top + 24), fill=shelf_export._rgb(ground if dark else dark_ink))
        for line in wrapped:
            mockups.draw_text(d, (left + 32, top), line, f, (60, 68, 75))
            top += mockups._line_h(f)
        top += 9
    return im


# ---- the copy pages ----------------------------------------------------------------------------------------

def form(shop, data):
    ai = kdp_listing.ai_answer({})
    keys = "\n".join(data["keywords"])
    if shop == "kindle":
        return [("Create", "Kindle eBook", False, "Bookshelf, then Create."), ("Language", "English", False, ""), ("Book Title", data["title"], True, ""), ("Subtitle", data["subtitle"], True, ""),
                ("Author", data["author"], False, "Or your own name or pen name. Use the same one for every book."), ("Description", data["description"], True, ""),
                ("Publishing Rights", "I own the copyright and I hold necessary publishing rights", False, ""), ("Sexually explicit images or title", "No", False, ""),
                ("Categories", "\n".join(data["categories"]), False, "Look for the nearest names in the list. Leave the third one empty."), ("Keywords", keys, False, "One line in each of the seven boxes."),
                *[(f"Keyword box {n}", k, True, "") for n, k in enumerate(data["keywords"], 1)],
                ("Digital Rights Management", "No", False, "Your choice. It cannot be changed later."), ("Manuscript", "book.epub", False, ""), ("Kindle eBook Cover", "Upload a cover you already have: cover.jpg", False, ""),
                ("AI-generated content", f"{ai['answer']}. Texts: {ai['texts']}. Images: {ai['images']}. Translations: {ai['translations']}. Tool: {ai['tool']}", False, "This is the true answer. If you rewrite the text yourself, choose the answer about editing that is then true."),
                ("Kindle eBook Preview", "Open it and turn a few pages. Tap a line in the contents.", False, "Wrong letters or empty pages: stop and send us a photo."), ("ISBN", "Leave it empty", False, ""),
                ("KDP Select", "Do not tick it", False, "It allows this eBook only at Amazon."), ("Territories", "All territories (worldwide rights)", False, ""),
                ("Price", "Your decision", False, "The robot tells our advice only in your own chat."), ("Publish", "Publish Your Kindle eBook. This is your decision.", False, "Amazon needs one to three days, the first time up to five.")]
    if shop == "google-play":
        return [("Book Catalog, then Add Book", "Sell ebook on Google Play", False, "eBook only, no audiobook."), ("Book ID", "Get a Google book ID (GGKEY)", False, "No ISBN needed. Then Save & Continue."),
                ("Title", data["title"], True, ""), ("Subtitle", data["subtitle"], True, ""), ("Description", data["description"], True, ""), ("Language", "English", False, ""),
                ("Genre", "\n".join(data["categories"]), False, "Look for the nearest names."), ("Contributors", f"{data['author']}, role: Author", False, "Or your own name or pen name. Use the same one for every book."),
                ("Settings: Preview limit", "20 %", False, "One chapter is free on our own site. Do not take 100 %."), ("Settings: DRM", "Your choice", False, "When it is on, buyers cannot download the file."),
                ("Content: book file", "book.epub", False, "Wait until File processing status is finished."), ("Content: cover", "cover.jpg", False, ""),
                ("Pricing", "Your decision", False, "The robot tells our advice only in your own chat. Use the same price as at Amazon: Amazon may follow a lower one. Google may round a price by up to 5 %; you can switch that off in the Payment Center."),
                ("Review, then Publish", "Look at everything once more. Publishing is your decision.", False, "It is there within a day.")]
    return [("Book file (first)", "book.pdf", False, "Page 1 is the cover, as they ask."), ("EPUB (optional)", "book.epub", False, ""), ("Title", data["title"], True, ""), ("Subtitle", data["subtitle"], True, ""), ("Author", data["author"], False, "Or your own name or pen name."),
            ("Language", "English", False, ""), ("Category", "\n".join(data["categories"]), False, "The nearest name in their list."), ("Preview pages", "4 to 13", False, "Ten pages in a row."), ("Description", data["description"], True, ""),
            ("Price", "Your decision", False, "The robot tells our advice only in your own chat.")]


def upload_page(shop, data):
    p, e = SHOPS[shop], html.escape
    rows = form(shop, data)
    out = [f"<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>{e(data['title'])} - {e(p['name'])}</title><style>{shelf_export.CSS}</style></head><body><main>",
           f"<h1>{e(data['title'])}</h1><p class=\"sub\">For {e(p['name'])}. Go from 1 to {len(rows)}. The names of the boxes were read on the shop's help pages on {READ}; inside an account they can differ a little.</p>",
           f'<div class="row warn"><h2>First</h2><p class="hint">Open <a href="{p["start"]}" rel="noopener">{e(p["name"])}</a> and sign in yourself. {e(p["slow"])} Rules: <a href="{p["rules"]}" rel="noopener">their page</a>.</p></div>']
    for n, (label, value, copy, hint) in enumerate(rows, 1):
        out.append(f'<div class="row"><h2><span class="no">{n}</span>{e(label)}</h2><pre>{e(value)}</pre>' + ("<button type=\"button\">Copy</button>" if copy else "") + (f'<p class="hint">{e(hint)}</p>' if hint else "") + "</div>")
    return "\n".join(out + [f"<script>{shelf_export.JS}</script></main></body></html>\n"])


# ---- building ----------------------------------------------------------------------------------------------

def _zip(target, files):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            info = zipfile.ZipInfo(name, (2026, 12, 24, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)


def build(key, out_dir):
    """All four eBook folders of one book."""
    book, data = ebook_kit.load(key), words_of(key)
    others = [ebook_kit.load(k) for k in ebook_kit.keys() if k != key]
    bad = ebook_reader.problems(book, others) + check_words(data) + check_claims(data, book)
    if bad:
        raise BookProblem(f"{data['title']}: {bad[:5]}")
    out = Path(out_dir) / key
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    cover = ebook_covers.front_jpg(book)
    epub = ebook_kit.epub(book, out / "book.epub", cover)
    bad = ebook_kit.check_epub(epub)
    if bad:
        raise BookProblem(f"{data['title']}: {bad[:5]}")
    pages = reading_pdf(book, out / "book.pdf")
    for shop in SHOPS:
        folder = out / shop
        folder.mkdir()
        shutil.copy(out / "book.epub", folder / "book.epub")
        (folder / "cover.jpg").write_bytes(cover)
        if shop == "pothi":
            shutil.copy(out / "book.pdf", folder / "book.pdf")
        (folder / "UPLOAD.html").write_text(upload_page(shop, data), encoding="utf-8")
    shop = out / "our-shop"
    shop.mkdir()
    start = f"START HERE\n{data['title']}\n\n- {key}.epub: for phones, tablets and eBook readers. Open it with any reading app.\n- {key}.pdf: {pages} pages, to read on a computer or to print.\n\nFor your own use. Please do not share or resell the files.\n{HOW_MADE}\n"
    _zip(shop / "product.zip", [(f"{key}.epub", (out / "book.epub").read_bytes()), (f"{key}.pdf", (out / "book.pdf").read_bytes()), ("START-HERE.txt", start)])
    reading_pdf(book, shop / "sample-chapter.pdf", data["sample"])
    wide_cover(book).save(shop / "cover.png", optimize=True)
    wide_cover(book, (600, 600)).save(shop / "thumbnail.png", optimize=True)
    (shop / "listing.txt").write_text(f"Title: {data['title']}\n\nDescription:\n{data['description']}\n\nWhat you get:\n- EPUB file for phones, tablets and eBook readers\n- PDF file with {pages} pages\n\nTags: {', '.join(data['tags'])}\n", encoding="utf-8")
    (out / "book.json").write_text(json.dumps({**{k: data[k] for k in ("key", "title", "subtitle", "description", "keywords", "categories", "tags", "chapters")}, "pages": pages, **{k: v for k, v in ebook_reader.measure(book).items() if k != "title"}}, indent=1) + "\n", encoding="utf-8")
    (out / "book.epub").unlink()
    (out / "book.pdf").unlink()
    bad = check_folder(out)
    if bad:
        raise BookProblem(f"{data['title']}: {bad[:5]}")
    return out


def check_folder(out):
    """Read the four folders again."""
    from PIL import Image
    out, bad = Path(out), []
    data = json.loads((out / "book.json").read_text(encoding="utf-8"))
    for shop in SHOPS:
        folder = out / shop
        for name in ("book.epub", "cover.jpg", "UPLOAD.html") + (("book.pdf",) if shop == "pothi" else ()):
            if not (folder / name).is_file():
                bad.append(f"{shop}: {name} is missing")
        if bad:
            return bad
        bad += [f"{shop}: {b}" for b in ebook_kit.check_epub(folder / "book.epub")]
        with Image.open(folder / "cover.jpg") as im:
            if im.size != ebook_covers.EBOOK_PX or im.format != "JPEG" or im.mode != "RGB":
                bad.append(f"{shop}: cover is {im.size} {im.format} {im.mode}")
        page = (folder / "UPLOAD.html").read_text(encoding="utf-8")
        if html.escape(data["description"]) not in page or html.escape(data["title"]) not in page:
            bad.append(f"{shop}: the copy page has another text")
    with zipfile.ZipFile(out / "our-shop" / "product.zip") as z:
        names = sorted(z.namelist())
        if z.testzip() or names != sorted([f"{data['key']}.epub", f"{data['key']}.pdf", "START-HERE.txt"]):
            bad.append(f"our shop: files {names}")
        count = len(re.findall(rb"/Type /Page ", z.read(f"{data['key']}.pdf")))
        if count != data["pages"]:
            bad.append(f"our shop: the PDF has {count} pages, the text says {data['pages']}")
    if any(len(t) > 19 for t in data["tags"]) or not 4 <= len(data["tags"]) <= 10:
        bad.append("our shop: a search word is too long")
    return bad


# ---- paperback ---------------------------------------------------------------------------------------------

def _two_pages(book, pages, entries):
    """Two inside pages for the back cover: the start of a chapter and the fullest page with a table."""
    first = entries[min(2, len(entries) - 1)][2] - 1
    tables = [(sum(op[0] == "text" for op in c.ops), n) for n, c in enumerate(pages) if sum(op[0] == "line" for op in c.ops) > 60 and n > 4]
    return [pages[first], pages[max(tables)[1] if tables else first + 1]]


def paper(key, out_dir, trim="6x9"):
    """The paperback edition: interior.pdf, cover.pdf, front.png, UPLOAD.txt."""
    book, data = ebook_kit.load(key), words_of(key)
    pages, entries = ebook_kit.pages_of(book, trim)
    out = Path(out_dir) / key / "paperback"
    out.mkdir(parents=True, exist_ok=True)
    kdp_pdf.write(out / "interior.pdf", pages)
    points = list(data["points"][:4]) + [f"{len(pages)} pages, 6 x 9 in"]
    cover = ebook_covers.paper(book, len(pages), _two_pages(book, pages, entries), points, trim)
    kdp_pdf.write(out / "cover.pdf", [cover], colour=True)
    import kdp_covers
    kdp_covers.front_picture(cover, trim, len(pages), 900).save(out / "front.png", optimize=True)
    bad = kdp_rules.check_inside(out / "interior.pdf", trim) + kdp_rules.check_cover(out / "cover.pdf", trim, len(pages)) + check_words(data)
    if bad:
        raise BookProblem(f"{data['title']} (paper): {bad[:5]}")
    listing = {"title": data["title"], "subtitle": data["subtitle"], "description": data["description"], "keywords": data["keywords"], "categories": data["categories"], "trim": trim,
               "pages": len(pages), "language": "English", "isbn": "Publish without an ISBN", "ai": kdp_listing.ai_answer({})}
    text = kdp_listing.upload_text(listing, None).replace("Low-content book: tick the box", "Low-content book: do NOT tick the box (this is a book to read)").replace("Manuscript: upload inside.pdf", "Manuscript: upload interior.pdf")
    text = text.replace("ask the robot in your own chat (/books N)", f"ask the robot in your own chat (/shelves price {key})")
    (out / "UPLOAD.txt").write_text(text, encoding="utf-8")
    return out, len(pages)


def price_advice(key=None):
    """Plain numbers for the owner's own chat: (eBook, paperback). Our judgement from the length of the books, not a measured demand."""
    return 4.99, 11.99


def main(argv):
    out, keys = argv[0], argv[1:] or [k for k in ebook_kit.keys() if k in ebook_words.BOOKS]
    failed = 0
    for key in keys:
        try:
            print("ready", key, build(key, out))
        except (BookProblem, ebook_kit.BookProblem, ValueError) as exc:
            failed += 1
            print("STOPPED", key, exc)
    return 1 if failed else 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
