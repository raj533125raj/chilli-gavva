"""CVB-1: premium cover family — one source, three sizes, three styles, TRUE facts only.

A buyer decides in two seconds from the cover. The new covers show the REAL pages of the pack (never an
invented page), a clear title of at most 6 words, one buyer line and one fact chip such as
"A4 + Letter · 25 pages · printable" where every word is proven by the files (truth_check.image_facts).

Styles (picked by what the pack is):
  stack   printable PDFs: three real pages as a paper stack with soft shadows
  tablet  digital planners (landscape / hyperlinked PDFs) and Notion packs: a real page inside a tablet
          frame drawn by our own code (no device photo, no brand)
  spread  spreadsheets and documents: the real sheets / pages fanned out like a desk spread

One source -> three files (same pages, title, buyer line and chip):
  cover-premium.png      1280x720   Gumroad cover
  thumb-premium.png      600x600    Gumroad thumbnail
  pin-premium.png        1000x1500  Pinterest pin

The files are written into a separate folder (default <pack>/premium/) as CANDIDATES: the live cover.png
is never replaced here. The owner sees before/after pictures and approves first (PATH-VD, /pics).
Fonts: Inter (fonts/, SIL OFL). No stock photos, no brand logos, no reviews. Needs Pillow + poppler.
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

COVER = (1280, 720)
THUMB = (600, 600)
PIN = (1000, 1500)
FILES = {"cover": "cover-premium.png", "thumb": "thumb-premium.png", "pin": "pin-premium.png"}
SIZES = {"cover": COVER, "thumb": THUMB, "pin": PIN}
MAX_TITLE_WORDS = 6
STYLES = ("stack", "tablet", "spread")

_FILLER = {"the", "a", "an", "your", "my", "our", "printable", "template", "templates", "pdf", "kit",
           "bundle", "pack", "digital", "files", "file", "simple", "complete", "ultimate"}
_DANGLING = {"for", "and", "with", "to", "of", "in", "on", "&", "-", "+", "or", "your", "the", "a", "an"}


# ------------------------------------------------------------------ words (all true)

def short_title(name, limit=MAX_TITLE_WORDS):
    """The product name in at most `limit` words: brands removed, the part before ':' / ' - ' / '(',
    then filler words dropped only while it is still too long. Never ends on 'for' / 'and' ..."""
    text = mockups.no_brands(mockups.plain(str(name or ""))) or "Digital template"
    text = re.split(r"\s*[:(|]\s*|\s+[-–—]\s+", text)[0].strip() or text
    words = text.split()
    i = len(words) - 1
    while len(words) > limit and i >= 0:
        if words[i].lower() in _FILLER and len(words) > 1:
            words.pop(i)
        i -= 1
    words = words[:limit]
    while len(words) > 1 and words[-1].lower() in _DANGLING:
        words.pop()
    return " ".join(words)


def buyer_line(folder):
    """'Made for busy adults' from the pack's own listing ('Buyer: ...'); '' when it names no buyer."""
    for name in ("listing.md", "listing.txt"):
        path = Path(folder) / name
        if path.is_file():
            m = re.search(r"^\**\s*Buyer:?\**:?\s*(.+?)\s*$", path.read_text(encoding="utf-8", errors="replace"),
                          re.IGNORECASE | re.MULTILINE)
            if m:
                who = mockups.no_brands(mockups.plain(m.group(1))).strip(" .*")
                if who:
                    return f"Made for {who[:60]}"
    return ""


def fact_chip(facts, folder=None):
    """'A4 + Letter · 25 pages · printable' — every part proven by the files."""
    parts = []
    kind = facts.get("kind")
    if kind == "pdf":
        sizes = [s for s in facts.get("sizes") or [] if s in ("A4", "Letter")]   # proven paper sizes only
        if sizes:
            parts.append(" + ".join(sizes))
        if facts.get("pages"):
            parts.append(f"{facts['pages']} pages")
        parts.append("digital + printable" if is_digital(folder, facts) else "printable")
    elif kind == "sheets":
        if facts.get("sheet_count"):
            parts.append(f"{facts['sheet_count']} sheets")
        parts.append(".xlsx")
        parts.append("digital")
    elif kind == "resume":
        n = len(facts.get("docx") or [])
        parts.append(f"{n} editable .docx" if n else "editable .docx")
        if facts.get("xlsx"):
            parts.append("tracker sheet")
        parts.append("digital")
    elif kind == "notion":
        parts.append("import files")
        parts.append("digital")
    else:
        parts.append("digital files")
    return " · ".join(parts)


def is_digital(folder, facts):
    """A hyperlinked or landscape (tablet) PDF: proven from the PDF itself."""
    path = facts.get("pdf_path")
    if not path or not os.path.isfile(path):
        return False
    try:
        import truth_check
        with open(path, "rb") as fh:
            links = truth_check.pdf_link_facts(fh.read())
    except Exception:
        return False
    return bool(links.get("landscape")) or links.get("min_links", 0) >= truth_check.LINK_TABS_MIN


def style_for(facts, folder=None):
    kind = facts.get("kind")
    if kind == "notion" or (kind == "pdf" and is_digital(folder, facts)):
        return "tablet"
    if kind in ("sheets", "resume"):
        return "spread"
    return "stack"


def source(folder, style=None):
    """Everything the three images share, read from the pack's own files."""
    import truth_check
    folder = str(folder)
    facts = truth_check.image_facts(folder)
    info = mockups.product_info(folder)
    pages = list(info["pages"])
    if facts["kind"] == "pdf" and facts.get("pdf_path") and len(pages) < 3:
        # a short PDF: its own other pages (cover page, How-to) complete the stack; never an invented page
        shown = {p.get("number") for p in pages}
        for n in range(1, (facts.get("pages") or 0) + 1):
            if n not in shown and len(pages) < 3:
                pages.append({"number": n, "title": "", "picture":
                              (lambda h, n=n, pdf=facts["pdf_path"]: mockups.render_pdf_page(pdf, n, h))})
    if not pages:
        raise ValueError("no real pages to show")
    chosen = style if style in STYLES else style_for(facts, folder)
    label = info["label"]
    if facts["kind"] == "pdf" and is_digital(folder, facts):
        label = label.replace("PRINTABLE PLANNER", "DIGITAL PLANNER").replace("PRINTABLE", "DIGITAL PLANNER")
    return {"title": short_title(info["name"]), "name": info["name"], "buyer": buyer_line(folder),
            "chip": fact_chip(facts, folder), "facts": facts, "theme": info["theme"],
            "style": chosen, "pages": pages[:3], "label": label}


# ------------------------------------------------------------------ drawing

def _mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def _background(size, theme):
    """A soft vertical gradient from the theme's paper colour with one large accent shape."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = size
    top = _mix(theme["bg"], (255, 255, 255), 0.55)
    bottom = theme["bg"]
    im = Image.new("RGBA", size, top + (255,))
    d = ImageDraw.Draw(im)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=_mix(top, bottom, y / max(1, h - 1)) + (255,))
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    r = int(min(w, h) * 0.46)
    cx, cy = int(w * (0.72 if w > h else 0.5)), int(h * (0.5 if w > h else 0.62))
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=_mix(theme["accent"], theme["bg"], 0.25) + (150,))
    glow = glow.filter(ImageFilter.GaussianBlur(max(12, r // 3)))
    im.alpha_composite(glow)
    return im


def _shadowed(canvas, page, xy, angle=0.0, blur=18, alpha=0.28, offset=(10, 18)):
    """Paste a page with a soft drop shadow (the paper stack look)."""
    from PIL import Image, ImageFilter
    page = page.convert("RGBA")
    if angle:
        page = page.rotate(angle, expand=True, resample=Image.BICUBIC)
    pad = blur * 3
    shadow = Image.new("RGBA", (page.width + 2 * pad, page.height + 2 * pad), (0, 0, 0, 0))
    mask = page.split()[3].point(lambda a: int(a * alpha))
    dark = Image.new("RGBA", page.size, (25, 30, 40, 255))
    dark.putalpha(mask)
    shadow.paste(dark, (pad, pad))
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    x, y = xy
    mockups._composite_clip(canvas, shadow, int(x - pad + offset[0]), int(y - pad + offset[1]))
    mockups._composite_clip(canvas, page, int(x), int(y))
    return page.size


def _with_border(pic):
    from PIL import ImageDraw
    pic = pic.convert("RGB")
    ImageDraw.Draw(pic).rectangle([0, 0, pic.width - 1, pic.height - 1], outline=(215, 220, 224), width=1)
    return pic


def _fit_box(pic, box_w, box_h):
    scale = min(box_w / pic.width, box_h / pic.height)
    return pic.resize((max(1, int(pic.width * scale)), max(1, int(pic.height * scale))))


def _render(page, h):
    return _with_border(page["picture"](max(80, int(h))))


def draw_collage(canvas, src, box):
    """The real pages in the style's arrangement inside box (x, y, w, h)."""
    x, y, w, h = box
    style, pages = src["style"], src["pages"]
    if style == "tablet":
        _tablet(canvas, pages[0], box, src["theme"])
        return
    if style == "spread":
        n = len(pages)
        pics = [_fit_box(_render(p, h * 0.9), w * (0.62 if n > 1 else 0.9), h * 0.86) for p in pages]
        offsets = [(-0.18, 4), (0.0, 0), (0.18, -4)] if n >= 3 else ([(-0.12, 3), (0.12, -3)] if n == 2 else [(0, 0)])
        order = [0, 2, 1] if n >= 3 else list(range(n))
        for i in order:
            dx, angle = offsets[i]
            pic = pics[i]
            px = x + w / 2 - pic.width / 2 + dx * w
            py = y + h / 2 - pic.height / 2 + (abs(dx) * h * 0.12)
            _shadowed(canvas, pic, (px, py), angle, blur=14)
        return
    # stack: back pages peek out up-right, the best page in front
    n = len(pages)
    front_h = h * (0.86 if n > 1 else 0.92)
    pics = [_fit_box(_render(p, front_h), w * 0.78, front_h) for p in pages]
    steps = [(0.0, 0.0)] + [(0.07 * k, -0.045 * k) for k in range(1, n)]
    front = pics[0]
    base_x = x + (w - front.width) / 2 - 0.035 * w * (n - 1)
    base_y = y + (h - front.height) / 2 + 0.022 * h * (n - 1)
    for k in range(n - 1, -1, -1):
        pic = pics[k] if pics[k].size == front.size else pics[k].resize(front.size)
        sx, sy = steps[k]
        _shadowed(canvas, pic, (base_x + sx * w, base_y + sy * h), 0, blur=16 if k == 0 else 10,
                  alpha=0.30 if k == 0 else 0.18)


def _tablet(canvas, page, box, theme):
    """A tablet frame drawn by code (rounded dark body, thin bezel, camera dot) holding one real page."""
    from PIL import Image, ImageDraw
    x, y, w, h = box
    pic = _render(page, h * 0.8)
    landscape = pic.width > pic.height
    body_w, body_h = (w * 0.96, w * 0.96 * 0.72) if landscape else (h * 0.74, h * 0.96)
    if body_h > h:
        body_w, body_h = body_w * h / body_h, h
    if body_w > w:
        body_w, body_h = w, body_h * w / body_w
    bezel = max(10, int(min(body_w, body_h) * 0.045))
    body = Image.new("RGBA", (int(body_w), int(body_h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    r = int(min(body_w, body_h) * 0.07)
    d.rounded_rectangle([0, 0, body.width - 1, body.height - 1], radius=r, fill=(34, 38, 44, 255))
    d.rounded_rectangle([3, 3, body.width - 4, body.height - 4], radius=max(1, r - 3), outline=(70, 76, 84, 255), width=2)
    screen_w, screen_h = body.width - 2 * bezel, body.height - 2 * bezel
    d.rectangle([bezel, bezel, bezel + screen_w, bezel + screen_h], fill=(250, 251, 252, 255))
    fitted = _fit_box(pic, screen_w, screen_h)
    body.paste(fitted.convert("RGBA"), (bezel + (screen_w - fitted.width) // 2, bezel + (screen_h - fitted.height) // 2))
    cam = max(3, bezel // 4)
    if landscape:
        d.ellipse([bezel // 2 - cam, body.height // 2 - cam, bezel // 2 + cam, body.height // 2 + cam], fill=(90, 96, 104, 255))
    else:
        d.ellipse([body.width // 2 - cam, bezel // 2 - cam, body.width // 2 + cam, bezel // 2 + cam], fill=(90, 96, 104, 255))
    _shadowed(canvas, body, (x + (w - body.width) / 2, y + (h - body.height) / 2), 0, blur=22, alpha=0.35,
              offset=(0, 22))


def _chip(d, x, y, text, theme, max_w, size=22):
    lines, f = mockups.fit(text, "semibold", size, 14, max_w - 36, 1)
    tw = mockups.text_w(lines[0], f)
    hh = int(f.size * 1.9)
    d.rounded_rectangle([x, y, x + tw + 36, y + hh], radius=hh // 2, fill=theme["accent"])
    mockups.draw_text(d, (x + 18, y + (hh - mockups._line_h(f)) / 2 + 1), lines[0], f, (255, 255, 255))
    return {"text": lines[0], "box": (x, y, x + tw + 36, y + hh)}


def _text_block(d, x, y, max_w, src, sizes, center=False, canvas_w=None):
    """Label, title (<= 6 words), buyer line, fact chip. Returns the drawn boxes (for the fit tests)."""
    theme = src["theme"]
    boxes = []
    label_f = mockups.font("semibold", sizes["label"])
    label = src["label"]
    lx = (canvas_w - mockups.text_w(label, label_f, 3)) / 2 if center else x
    mockups.draw_text(d, (lx, y), label, label_f, theme["accent"], 3)
    boxes.append(("label", (lx, y, lx + mockups.text_w(label, label_f, 3), y + mockups._line_h(label_f))))
    y += mockups._line_h(label_f) + sizes["gap"]
    t_lines, t_f = mockups.fit(src["title"], "bold", sizes["title"], sizes["title_min"], max_w, 3)
    for line in t_lines:
        tx = (canvas_w - mockups.text_w(line, t_f)) / 2 if center else x
        mockups.draw_text(d, (tx, y), line, t_f, theme["ink"])
        boxes.append(("title", (tx, y, tx + mockups.text_w(line, t_f), y + mockups._line_h(t_f))))
        y += mockups._line_h(t_f)
    if src["buyer"]:
        y += sizes["gap"]
        b_lines, b_f = mockups.fit(src["buyer"], "regular", sizes["buyer"], 14, max_w, 2)
        for line in b_lines:
            bx = (canvas_w - mockups.text_w(line, b_f)) / 2 if center else x
            mockups.draw_text(d, (bx, y), line, b_f, theme["body"])
            boxes.append(("buyer", (bx, y, bx + mockups.text_w(line, b_f), y + mockups._line_h(b_f))))
            y += mockups._line_h(b_f)
    y += sizes["gap"] + 6
    f = mockups.font("semibold", sizes["chip"])
    chip_w = min(max_w, mockups.text_w(src["chip"], f) + 36)
    cx = (canvas_w - chip_w) / 2 if center else x
    chip = _chip(d, cx, y, src["chip"], theme, max_w, sizes["chip"])
    boxes.append(("chip", chip["box"]))
    return y + (chip["box"][3] - chip["box"][1]), boxes


def _measure(src, max_w, sizes):
    """Height of the text block (drawn on a scratch canvas)."""
    from PIL import Image, ImageDraw
    scratch = Image.new("RGB", (max(10, int(max_w) + 400), 2000))
    bottom, _ = _text_block(ImageDraw.Draw(scratch), 0, 0, max_w, src, sizes, canvas_w=scratch.width)
    return bottom


def draw(src, kind):
    """One image of the family: kind = cover | thumb | pin. Returns (image, text boxes)."""
    from PIL import ImageDraw
    size = SIZES[kind]
    w, h = size
    im = _background(size, src["theme"])
    if kind == "cover":
        sizes = {"label": 18, "gap": 12, "title": 60, "title_min": 36, "buyer": 24, "chip": 21}
        text_w = 470
        collage = (600, 40, 650, 640)
        draw_collage(im, src, collage)
        d = ImageDraw.Draw(im)
        height = _measure(src, text_w, sizes)
        _, boxes = _text_block(d, 80, max(40, (h - height) / 2), text_w, src, sizes)
    elif kind == "thumb":
        sizes = {"label": 13, "gap": 8, "title": 40, "title_min": 24, "buyer": 18, "chip": 17}
        d = ImageDraw.Draw(im)
        text_bottom, boxes = _text_block(d, 40, 34, w - 80, src, sizes, center=True, canvas_w=w)
        draw_collage(im, src, (40, text_bottom + 18, w - 80, h - text_bottom - 40))
    else:
        sizes = {"label": 22, "gap": 14, "title": 76, "title_min": 44, "buyer": 30, "chip": 28}
        d = ImageDraw.Draw(im)
        text_bottom, boxes = _text_block(d, 70, 90, w - 140, src, sizes, center=True, canvas_w=w)
        draw_collage(im, src, (60, text_bottom + 50, w - 120, h - text_bottom - 120))
    return im.convert("RGB"), boxes


def make_set(folder, style=None):
    """{kind: (image, boxes)} for cover, thumbnail and pin from ONE source."""
    src = source(folder, style)
    return src, {kind: draw(src, kind) for kind in FILES}


def write_set(folder, out_dir=None, style=None):
    """Write the three candidate images (default <folder>/premium/). Returns {kind: path}."""
    src, images = make_set(folder, style)
    out = Path(out_dir) if out_dir else Path(folder) / "premium"
    out.mkdir(parents=True, exist_ok=True)
    paths = {}
    for kind, (im, _boxes) in images.items():
        path = out / FILES[kind]
        im.save(path, optimize=True)
        paths[kind] = str(path)
    (out / "FACTS.txt").write_text(
        f"Title: {src['title']}\nBuyer line: {src['buyer'] or '-'}\nChip: {src['chip']}\nStyle: {src['style']}\n"
        "Every fact above is read from the pack's files (truth_check). Candidate images only: the live "
        "cover changes after the owner approves (/pics).\n", encoding="utf-8")
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description="Premium cover family (CVB-1): cover, thumbnail, pin")
    parser.add_argument("folders", nargs="+")
    parser.add_argument("--out", default=None, help="output folder (default <pack>/premium)")
    parser.add_argument("--style", choices=STYLES, default=None)
    args = parser.parse_args(argv)
    if not mockups.available():
        print("Premium covers need Pillow + poppler (pdftoppm).")
        return 1
    for folder in args.folders:
        out = os.path.join(args.out, Path(folder).name) if args.out else None
        for kind, path in write_set(folder, out, args.style).items():
            print(f"{kind}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
