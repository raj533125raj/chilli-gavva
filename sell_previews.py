"""CVC-1: five previews that sell — every claim true, every page real.

  1 inside.png    WHAT'S INSIDE   a grid of the pack's real pages (rendered from its own files)
  2 how.png       HOW IT WORKS    3 steps that match the file type (print / open / type)
  3 who.png       WHO IT'S FOR    the listing's own buyer line + the pack's real section names
  4 formats.png   SIZES & FORMATS every file the buyer gets, with its real paper size / page / sheet count
  5 example.png   EXAMPLE         one real page with sample handwriting on its own ruled lines, marked
                                  "EXAMPLE - your copy comes blank" (sheets / documents: a real page with
                                  the file's own sample rows, marked EXAMPLE)

Facts come from truth_check (the files are the only source). Written as candidates into
<pack>/premium/previews/ next to the premium covers (CVB-1); nothing live changes before the owner
approves (/pics, PATH-VD). 1280x720 each, Inter font (SIL OFL), no stock photos, no brands, no reviews.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mockups
import premium_covers as pc

SIZE = (1280, 720)
NAMES = ["1-inside.png", "2-how.png", "3-who.png", "4-formats.png", "5-example.png"]
SAMPLE_WORDS = ["Call the dentist", "Pay the phone bill", "Walk 20 minutes", "Reply to emails",
                "Plan Sunday meals", "Book the car service", "Read 10 pages", "Water the plants",
                "Pick up the parcel", "Tidy the desk"]


# ------------------------------------------------------------------ true words

def steps(facts):
    """3 short 'how it works' steps for this file type (nothing the files cannot do)."""
    kind = facts.get("kind")
    if kind == "pdf":
        sizes = [s for s in facts.get("sizes") or [] if s in ("A4", "Letter")]
        size = " or ".join("US Letter" if s == "Letter" else s for s in sizes) or "PDF"
        digital = facts.get("_digital")
        return [("Download", f"Get the {size} file right after checkout." if sizes else "Get the PDF right after checkout."),
                ("Print or open", "Print at 100% at home, or open it in a PDF note app." if digital
                 else "Print at 100% at home - as many copies as you need for yourself."),
                ("Fill it in", "Tap the tabs to move around and write on the pages." if digital
                 else "Write on the pages by hand, one page at a time.")]
    if kind == "sheets":
        third = ("Type your numbers: the built-in formulas add up for you." if facts.get("formulas")
                 else "Type your own rows over the sample rows.")
        return [("Download", "Get the .xlsx file right after checkout."),
                ("Open", "Open it in any spreadsheet app that reads .xlsx files."), ("Fill it in", third)]
    if kind == "resume":
        return [("Download", "Get the editable .docx files right after checkout."),
                ("Open", "Open them in any word processor that reads .docx."),
                ("Make it yours", "Replace the [placeholders] with your own details.")]
    if kind == "notion":
        return [("Download", "Get the import .zip and the guide right after checkout."),
                ("Import", "Follow the printed import guide, step by step."),
                ("Use it", "Replace the sample rows with your own.")]
    return [("Download", "Get the files right after checkout."), ("Open", "Open them on your computer."),
            ("Use them", "Replace the sample text with your own.")]


def section_names(src, limit=5):
    """The pack's own page / sheet names (real titles), de-duplicated."""
    names, seen = [], set()
    for page in src["all_pages"]:
        title = mockups.no_brands(mockups.plain(str(page.get("title") or ""))).strip()
        title = re.sub(r"\s*\(cont\.\)$", "", title)
        key = title.lower()
        if title and key not in seen and key != "how to use":
            seen.add(key)
            names.append(title)
        if len(names) >= limit:
            break
    return names


def file_rows(folder, facts):
    """[(file name, what it is)] for every buyer file, from the files themselves."""
    import truth_check
    rows = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path) or name.startswith(".") or name.endswith(".png") or name in (
                "build-format.json", "cover_image_idea.txt", "listing.md", "listing.txt"):
            continue
        if name.endswith(".pdf"):
            try:
                n = len(truth_check._pdf_pages(path))
            except Exception:
                n = 0
            size = name.rsplit("-", 1)[-1][:-4]
            paper = {"A4": "A4 paper", "Letter": "US Letter paper"}.get(size, "PDF")
            rows.append((name, f"{paper} · {n} pages" if n else paper))
        elif name.endswith(".xlsx"):
            rows.append((name, f"Spreadsheet · {facts.get('sheet_count') or 0} sheets"))
        elif name.endswith(".docx"):
            rows.append((name, "Editable document (.docx)"))
        elif name.endswith(".zip"):
            rows.append((name, "Import files (.zip)"))
        elif name.endswith(".md") or name.endswith(".txt"):
            rows.append((name, "Read-me / licence text"))
    return rows


def source(folder):
    src = pc.source(folder)
    info = mockups.product_info(str(folder))
    src["all_pages"] = info["pages"]
    src["facts"]["_digital"] = pc.is_digital(str(folder), src["facts"])
    src["folder"] = str(folder)
    return src


# ------------------------------------------------------------------ drawing

def _canvas(src):
    return pc._background(SIZE, src["theme"])


def _heading(d, src, label, title, x=80, y=70, max_w=520):
    theme = src["theme"]
    lab_f = mockups.font("semibold", 20)
    mockups.draw_text(d, (x, y), label, lab_f, theme["accent"], 4)
    y += 44
    lines, f = mockups.fit(title, "bold", 50, 30, max_w, 3)
    for line in lines:
        mockups.draw_text(d, (x, y), line, f, theme["ink"])
        y += mockups._line_h(f)
    return y


def inside_image(src):
    from PIL import ImageDraw
    im = _canvas(src)
    d = ImageDraw.Draw(im)
    facts = src["facts"]
    if facts.get("kind") == "pdf" and facts.get("pdf_path") and facts.get("pages"):
        pdf = facts["pdf_path"]
        pages = [{"number": n, "title": "", "picture": (lambda h, n=n: mockups.render_pdf_page(pdf, n, h))}
                 for n in range(1, min(6, facts["pages"]) + 1)]
        title = f"{facts['pages']} real pages, ready to use"
    else:
        pages = src["all_pages"][:6] or src["pages"]
        title = f"{len(pages)} real {'page' if len(pages) == 1 else 'pages'} from the files"
    y = _heading(d, src, "WHAT'S INSIDE", title)
    mockups.draw_text(d, (80, y + 18), src["chip"], mockups.font("semibold", 22), src["theme"]["body"])
    n = len(pages)
    cols = 3 if n > 4 else (2 if n > 1 else 1)
    rows = (n + cols - 1) // cols
    box_x, box_y, box_w, box_h = 640, 50, 590, 620
    cell_w, cell_h = box_w / cols, box_h / rows
    for i, page in enumerate(pages):
        pic = pc._fit_box(pc._render(page, cell_h * 0.95), cell_w * 0.86, cell_h * 0.86)
        cx = box_x + (i % cols) * cell_w + (cell_w - pic.width) / 2
        cy = box_y + (i // cols) * cell_h + (cell_h - pic.height) / 2
        pc._shadowed(im, pic, (cx, cy), 0, blur=8, alpha=0.22, offset=(4, 8))
    return im.convert("RGB")


def how_image(src):
    from PIL import ImageDraw
    im = _canvas(src)
    d = ImageDraw.Draw(im)
    theme = src["theme"]
    _heading(d, src, "HOW IT WORKS", "Three simple steps", max_w=1100)
    x0, top, card_w, gap = 80, 260, 350, 35
    for i, (head, body) in enumerate(steps(src["facts"]), 1):
        x = x0 + (i - 1) * (card_w + gap)
        d.rounded_rectangle([x, top, x + card_w, top + 330], radius=26, fill=(255, 255, 255))
        d.ellipse([x + 30, top + 30, x + 100, top + 100], fill=theme["accent"])
        num_f = mockups.font("bold", 36)
        mockups.draw_text(d, (x + 65 - mockups.text_w(str(i), num_f) / 2, top + 42), str(i), num_f, (255, 255, 255))
        h_lines, h_f = mockups.fit(head, "bold", 34, 24, card_w - 60, 1)
        mockups.draw_text(d, (x + 30, top + 128), h_lines[0], h_f, theme["ink"])
        b_lines, b_f = mockups.fit(body, "regular", 24, 18, card_w - 60, 4)
        yy = top + 186
        for line in b_lines:
            mockups.draw_text(d, (x + 30, yy), line, b_f, theme["body"])
            yy += mockups._line_h(b_f)
    return im.convert("RGB")


def who_image(src):
    from PIL import ImageDraw
    im = _canvas(src)
    d = ImageDraw.Draw(im)
    theme = src["theme"]
    who = src["buyer"] or "Made for anyone who likes things written down"
    y = _heading(d, src, "WHO IT'S FOR", who, max_w=560)
    names = section_names(src)
    if names:
        f = mockups.font("semibold", 24)
        mockups.draw_text(d, (80, y + 30), "Use it for:", f, theme["accent"])
        yy = y + 74
        b_f = mockups.font("regular", 26)
        for name in names:
            lines, lf = mockups.fit(name, "regular", 26, 18, 500, 1)
            d.ellipse([84, yy + 11, 96, yy + 23], fill=theme["accent"])
            mockups.draw_text(d, (112, yy), lines[0], lf, theme["ink"])
            yy += 44
            if yy > SIZE[1] - 60:
                break
        del b_f
    pc.draw_collage(im, dict(src, style="stack" if src["style"] == "spread" else src["style"]), (680, 50, 560, 620))
    return im.convert("RGB")


def formats_image(src):
    from PIL import ImageDraw
    im = _canvas(src)
    d = ImageDraw.Draw(im)
    theme = src["theme"]
    y = _heading(d, src, "SIZES & FORMATS", "Everything you download", max_w=1100)
    rows = file_rows(src["folder"], src["facts"])
    top = y + 24
    row_h = min(64, (SIZE[1] - 50 - top) / max(1, len(rows)))
    name_f = mockups.font("semibold", 22 if row_h >= 50 else 18)
    what_f = mockups.font("regular", 22 if row_h >= 50 else 18)
    for i, (name, what) in enumerate(rows):
        yy = top + i * row_h
        d.rounded_rectangle([80, yy, 1200, yy + row_h - 10], radius=14, fill=(255, 255, 255))
        n_lines, nf = mockups.fit(name, "semibold", name_f.size, 14, 600, 1)
        mockups.draw_text(d, (104, yy + (row_h - 10 - mockups._line_h(nf)) / 2), n_lines[0], nf, theme["ink"])
        w_lines, wf = mockups.fit(what, "regular", what_f.size, 14, 440, 1)
        mockups.draw_text(d, (1176 - mockups.text_w(w_lines[0], wf), yy + (row_h - 10 - mockups._line_h(wf)) / 2),
                          w_lines[0], wf, theme["accent"])
    return im.convert("RGB")


def _ruled_lines(pdf, number):
    """Horizontal ruled lines of a page of our builder's PDF: [(x1, x2, y)] in PDF points."""
    import truth_check
    with open(pdf, "rb") as fh:
        streams = truth_check._content_streams(fh.read().decode("latin-1"))
    if number - 1 >= len(streams):
        return [], 842.0
    out = []
    for m in re.finditer(r"([\d.]+) ([\d.]+) m ([\d.]+) ([\d.]+) l S", streams[number - 1]):
        x1, y1, x2, y2 = map(float, m.groups())
        if abs(y1 - y2) < 0.5 and abs(x2 - x1) >= 120 and y1 > 60:
            out.append((min(x1, x2), max(x1, x2), y1))
    with open(pdf, "rb") as fh:
        box = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+[\d.]+\s+([\d.]+)\s*\]", fh.read())
    return sorted(out, key=lambda t: -t[2]), float(box.group(1)) if box else 842.0


SAMPLE_SETS = [
    (("chore",), ["Make the bed", "Feed the cat", "Set the table", "Tidy the toys", "Water the plants", "Pack the bag"]),
    (("countdown", "checklist"), ["Call the venue", "Order flowers", "Send invitations", "Book the music", "Taste the menu",
                                  "Confirm the times"]),
    (("student", "roster", "guest", "name", "contact", "client", "customer", "rsvp"),
     ["Alex Morgan", "Sam Rivera", "Priya Shah", "Jordan Lee", "Maya Chen", "Chris Novak"]),
    (("budget", "expense", "bill", "spend", "debt", "income", "fund", "saving"),
     ["Groceries", "Phone bill", "Bus pass", "Savings", "Gift for Mum", "Car insurance"]),
    (("meal", "food", "recipe", "grocery"), ["Soup and bread", "Pasta night", "Leftovers", "Salad bowls",
                                             "Tacos", "Eat out"]),
    (("habit", "workout", "fitness", "exercise"), ["Walk 20 minutes", "Stretch 10 min", "Drink water",
                                                   "Yoga class", "Rest day", "Bike ride"]),
    (("study", "chapter", "exam", "lesson", "homework"), ["Read chapter 3", "Practice set B", "Revise notes",
                                                          "Flashcards", "Past paper", "Ask the teacher"]),
]


def sample_words(text):
    """Sample entries that suit the page (its own title and headings decide); tasks otherwise."""
    low = str(text or "").lower()
    for keys, words in SAMPLE_SETS:
        if any(k in low for k in keys):
            return words
    return SAMPLE_WORDS


def written_page(pdf, number, height=1100):
    """(picture, True) of a real page with made-up handwriting on its ruled lines; (picture, False) when it has none."""
    from PIL import ImageDraw
    import truth_check
    lines, page_h = _ruled_lines(pdf, number)
    pic = mockups.render_pdf_page(pdf, number, height)
    if len(lines) < 4:
        return pic, False
    items = truth_check._pdf_pages(pdf)[number - 1]["items"]
    words = sample_words(" ".join(t for f_, size, _, _, t in items if f_ == "F2"))
    scale = pic.height / page_h
    d = ImageDraw.Draw(pic)
    ys = sorted({round(y) for _, _, y in lines}, reverse=True)
    gaps = [a - b for a, b in zip(ys, ys[1:]) if a - b > 4]
    spacing = min(max(min(gaps), 14), 26) if gaps else 20
    f = mockups.font("regular", max(14, int(spacing * 0.62 * scale)))
    used, k = [], 0
    for x1, x2, y in lines:
        if k >= 8:
            break
        if any(abs(y - u) < 1.6 * spacing and abs(x1 - v) < 40 for u, v in used):   # every other line, like real use
            continue
        text = words[k % len(words)]
        # never over printed words, and not in a small labelled field ("Date ____")
        if any(x1 - 80 < x < x2 and -4 < ty - y < spacing for _, _, x, ty, t in items if t.strip()) or y > page_h * 0.86 \
                or page_h - y > 0.74 * pic.width / scale:                 # only the part the picture shows
            continue
        if mockups.text_w(text, f) < (x2 - x1) * scale - 10:
            d.text((x1 * scale + 6, (page_h - y) * scale - mockups._line_h(f) - 1), text, font=f, fill=(34, 74, 140))
            used.append((y, x1))
            k += 1
    return pic, k >= 3


def example_page(src):
    """(picture, filled) — a real page; with sample handwriting on its ruled lines when it has some."""
    from PIL import ImageDraw
    facts = src["facts"]
    pdf = facts.get("pdf_path")
    if facts.get("kind") == "pdf" and pdf:
        best = None
        for page in src["all_pages"] or src["pages"]:
            n = page.get("number")
            if not n:
                continue
            lines, page_h = _ruled_lines(pdf, n)
            if len(lines) >= 4 and (best is None or len(lines) > len(best[1])):
                best = (page, lines, page_h)
        if best:
            page, lines, page_h = best
            import truth_check
            items = truth_check._pdf_pages(pdf)[page["number"] - 1]["items"]
            words = sample_words(" ".join(t for f_, size, _, _, t in items if f_ == "F2"))
            height = 900
            pic = pc._render(page, height)
            scale = pic.height / page_h
            d = ImageDraw.Draw(pic)
            ink = (34, 74, 140)
            ys = sorted({round(y) for _, _, y in lines}, reverse=True)
            gaps = [a - b for a, b in zip(ys, ys[1:]) if a - b > 4]
            spacing = min(gaps) if gaps else 20
            f = mockups.font("regular", max(14, int(spacing * 0.62 * scale)))
            used_y = []
            k = 0
            for x1, x2, y in lines:
                if any(abs(y - u) < 2.2 * spacing for u in used_y):   # every other line or so, like real use
                    continue
                if k >= 6:
                    break
                text = words[k % len(words)]
                px, py = x1 * scale + 6, (page_h - y) * scale - mockups._line_h(f) - 1
                if mockups.text_w(text, f) < (x2 - x1) * scale - 10:
                    d.text((px, py), text, font=f, fill=ink)
                    used_y.append(y)
                    k += 1
            if k:
                return pic, True
    page = (src["all_pages"] or src["pages"])[0]
    return pc._render(page, 900), False


def example_image(src):
    from PIL import ImageDraw
    im = _canvas(src)
    pic, filled = example_page(src)
    pic = pc._fit_box(pic, 520, 640)
    pc._shadowed(im, pic, (680 + (520 - pic.width) / 2, 40 + (640 - pic.height) / 2), 0, blur=14)
    d = ImageDraw.Draw(im)
    theme = src["theme"]
    y = _heading(d, src, "EXAMPLE", "See it filled in" if filled else "A real page from the file", max_w=520)
    note = ("Sample writing to show the idea. Your copy comes blank, ready for your own plans."
            if filled else "A real page, shown as it comes in the file. Replace any sample text with your own.")
    lines, f = mockups.fit(note, "regular", 26, 18, 520, 4)
    y += 24
    for line in lines:
        mockups.draw_text(d, (80, y), line, f, theme["body"])
        y += mockups._line_h(f)
    # a clear EXAMPLE stamp on the page itself
    stamp_f = mockups.font("bold", 26)
    label = "EXAMPLE"
    sx = 680 + (520 + pic.width) / 2 - mockups.text_w(label, stamp_f, 3) - 60
    sy = 40 + (640 + pic.height) / 2 - 80          # bottom corner: never over the page title
    d.rounded_rectangle([sx - 18, sy - 10, sx + mockups.text_w(label, stamp_f, 3) + 18, sy + 44], radius=10,
                        fill=theme["accent"])
    mockups.draw_text(d, (sx, sy), label, stamp_f, (255, 255, 255), 3)
    return im.convert("RGB"), filled


def make(folder):
    """{file name: image} — the five previews of one pack."""
    src = source(folder)
    example, _filled = example_image(src)
    return src, {NAMES[0]: inside_image(src), NAMES[1]: how_image(src), NAMES[2]: who_image(src),
                 NAMES[3]: formats_image(src), NAMES[4]: example}


def write(folder, out_dir=None):
    src, images = make(folder)
    out = Path(out_dir) if out_dir else Path(folder) / "premium" / "previews"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, im in images.items():
        im.save(out / name, optimize=True)
        paths.append(str(out / name))
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description="Five honest previews per pack (CVC-1)")
    parser.add_argument("folders", nargs="+")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    if not mockups.available():
        print("Previews need Pillow + poppler (pdftoppm).")
        return 1
    for folder in args.folders:
        out = os.path.join(args.out, Path(folder).name) if args.out else None
        for path in write(folder, out):
            print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
