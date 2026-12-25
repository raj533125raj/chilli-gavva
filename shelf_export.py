"""shelf_export.py - one button: our finished packs as upload folders for other shops (V3-B).

export(place, products_dir, out_dir) writes <out>/<place>/<nn>-<name>/ with
  files/      the download in the form this shop takes
  pictures/   the exact sizes, drawn from the pack's real pages
  UPLOAD.html every box of the shop's form in its order, each with a copy button
  fields.json the same texts for the checker
check_folder(folder) reads all of it again. Nothing is uploaded and no shop is contacted. No price and no shop address in any
text or picture; prices belong in the owner's private chat.
"""
import html
import io
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import shelf_export_words

READ = "2026-12-24"
AI_LINE = "How it was made: the words and the program that draws the pages were written with the help of an AI tool (Claude). No picture generator was used."
PLACES = {
    "itch": {
        "name": "itch.io", "start": "https://itch.io/game/new", "rules": "https://itch.io/docs/creators/quality-guidelines",
        "cover": (630, 500), "shots": (1280, 960), "shot_count": 4, "tags": 6, "nested": True, "licence": True, "kinds": ("sheets", "planner", "resume"), "most": 20,
        "first": ["focus sheets", "custom order forms", "craft fair", "time block", "inventory and order", "invoice follow-up", "meeting and project", "resume and job application",
                  "energy based", "semester assignment", "subscription and renewal", "irregular income", "fee and profit", "raised bed", "2027 habit tracker", "new home binder",
                  "job application tracker", "reading challenge", "cleaning and home", "goals and monthly routine", "small business bookkeeping", "monthly business",
                  "exam and assignment", "expense and receipt", "vehicle binder", "payment set-aside", "wedding budget", "monthly budget and bills"],
        "slow": "Two packs a week, by hand. itch.io does not allow pages made in masses by a machine."},
    "creative_fabrica": {
        "name": "Creative Fabrica", "start": "https://www.creativefabrica.com/", "rules": "https://help.creativefabrica.com/hc/en-us/articles/25796577543196",
        "cover": (1200, 800), "shots": (1200, 800), "shot_count": 4, "tags": 6, "nested": False, "licence": False, "kinds": ("planner", "resume"), "least_pages": 24, "most": 20,
        "first": ["focus sheets", "custom order forms", "time block", "craft fair", "raised bed", "reading challenge", "new home binder", "meeting and project", "cleaning and home",
                  "semester assignment", "energy based", "vehicle binder", "resume and job application"],
        "slow": "First you apply for a shop there. Upload only after they said yes."},
    "payhip": {
        "name": "Payhip", "start": "https://payhip.com/", "rules": "https://payhip.com/terms",
        "cover": (1280, 720), "shots": (1280, 960), "shot_count": 4, "tags": 6, "nested": True, "licence": True, "kinds": ("sheets", "planner", "resume"), "most": 20,
        "not": ("debt", "card"),
        "first": ["inventory and order", "custom order forms", "invoice follow-up", "resume and job application", "fee and profit", "craft fair", "focus sheets", "subscription and renewal",
                  "irregular income", "time block", "small business bookkeeping", "meeting and project", "wedding budget", "semester assignment", "job application tracker",
                  "cleaning and home", "raised bed", "new home binder", "expense and receipt", "energy based", "monthly budget and bills"],
        "slow": "Its marketplace opens only after your first sales. Until then only people with your link see the page."},
}
FORBIDDEN = [(r"[$\u20b9\u20ac\u00a3]\s*\d|\b(?:usd|inr|rs\.?)\s*\d|\d\s*(?:usd|inr|dollars?|rupees)\b", "price"), (r"https?://|www\.|\b[\w-]+\.(?:com|io|shop)\b", "web address"),
             (r"gumroad|telegram|whats\s?app|\S+@\S+\.\w+", "our shop or a contact"),
             (r"\b(?:best.?sell\w*|guarantee\w*|discount\w*|number one|#1|limited time|act now|must.have|life.chang\w*)\b", "loud word"),
             (r"\b(?:canva|etsy|amazon|disney|goodnotes|notion|microsoft|google|excel)\b", "brand")]


class ShelfProblem(ValueError):
    pass


# ---- the pack ---------------------------------------------------------------------------------------------

def pack_facts(pack):
    """What the finished pack really holds."""
    import file_facts
    facts = file_facts.read(pack)
    kind = "resume" if "docx" in facts["formats"] else "sheets" if facts["sheets"] else "planner" if "pdf" in facts["formats"] else "other"
    pages = [n for n in facts["pages"].values() if n]
    return {"name": facts["product_name"], "kind": kind, "pages": max(pages) if pages else 0, "facts": facts,
            "tabs": max(facts["sheets"].values(), key=len) if facts["sheets"] else [], "rows": (facts.get("depth") or {}).get("rows", 0)}


def _pdf_titles(path):
    import truth_check
    out = []
    for page in truth_check._pdf_pages(path):
        big = [i for i in page["items"] if i[0] == "F2" and i[1] >= 18]
        out.append(" ".join(i[-1] for i in big).strip())
    return out


def real_pictures(pack, facts, want=6):
    """[(title, picture)] of real content. Spreadsheets: the filled pictures of the PDF guide. Planners: pages, own ones and filled examples first."""
    from PIL import Image
    import mockups
    out = []
    with tempfile.TemporaryDirectory(prefix="shelf-") as tmp:
        with zipfile.ZipFile(Path(pack) / "product.zip") as z:
            names = [n for n in z.namelist() if n.endswith(".pdf") and "ink-saving" not in n]
            name = next((n for n in names if "Letter" in n), names[0] if names else None)
            if not name:
                raise ShelfProblem(f"{facts['name']}: no PDF to take pictures from")
            pdf = Path(tmp) / "page.pdf"
            pdf.write_bytes(z.read(name))
        if facts["kind"] == "sheets":
            subprocess.run(["pdfimages", "-png", str(pdf), str(Path(tmp) / "s")], check=True, capture_output=True)
            shots = [p for p in sorted(Path(tmp).glob("s-*.png"))]
            tabs = [t for t in facts["tabs"] if t not in ("Start Here", "Settings", "Example", "Instructions", "Dashboard")]
            pictures = [Image.open(p).convert("RGB") for p in shots]
            pictures = [p for p in pictures if p.width > 400]
            names = ["Dashboard"] + tabs[:2] + ["Settings"] + tabs[2:]
            for title, picture in zip(names, pictures):
                if title != "Settings":
                    out.append((title, picture.copy()))
        else:
            titles = _pdf_titles(pdf)
            skip = re.compile(r"^(contents|how to use|start here|what is inside|)$", re.I)
            order = [n for n, t in enumerate(titles, 1) if n > 1 and not skip.match(t)]
            own = [n for n in order if ":" not in titles[n - 1] and not re.fullmatch(r"\w+ 20\d\d", titles[n - 1]) and "glance" not in titles[n - 1].lower()]
            filled = [n for n in order if "filled example" in titles[n - 1].lower() or titles[n - 1].lower().startswith("example")]
            dated = [n for n in order if "glance" in titles[n - 1].lower()][:1] + [n for n in order if re.fullmatch(r"\w+ 20\d\d", titles[n - 1])][:1]
            chosen = list(dict.fromkeys((dated + own[:3] if any(re.search("20", titles[n - 1]) for n in dated) else filled[:2] + own[:3] if facts["kind"] == "resume" else own[:3] + filled[:3]) + order))[:want]
            for n in chosen:
                out.append((titles[n - 1], mockups.render_pdf_page(str(pdf), n, 1500).convert("RGB")))
    if len(out) < 3:
        raise ShelfProblem(f"{facts['name']}: only {len(out)} real pictures")
    return out


# ---- pictures ---------------------------------------------------------------------------------------------

def _rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _light(colour, share=0.9):
    return tuple(round(v + (255 - v) * share) for v in _rgb(colour))


def _paste(canvas, picture, box, angle=0):
    """Put a page into the box (kept in shape), with a soft shadow."""
    from PIL import Image, ImageFilter
    x0, y0, x1, y1 = box
    k = min((x1 - x0) / picture.width, (y1 - y0) / picture.height)
    page = picture.resize((max(1, round(picture.width * k)), max(1, round(picture.height * k))), Image.LANCZOS).convert("RGBA")
    if angle:
        page = page.rotate(angle, expand=True, resample=Image.BICUBIC)
    x, y = round((x0 + x1 - page.width) / 2), round((y0 + y1 - page.height) / 2)
    pad = 24
    shade = Image.new("RGBA", (page.width + 2 * pad, page.height + 2 * pad), (0, 0, 0, 0))
    dark = Image.new("RGBA", page.size, (20, 25, 30, 0))
    dark.putalpha(page.split()[3].point(lambda a: int(a * 0.35)))
    shade.paste(dark, (pad, pad))
    shade = shade.filter(ImageFilter.GaussianBlur(9))
    import mockups
    mockups._composite_clip(canvas, shade, x - pad + 5, y - pad + 8)
    mockups._composite_clip(canvas, page, x, y)


def cover_picture(size, page, pictures, kind):
    """The first picture: big words that can be read when it is small, and two real pages."""
    from PIL import Image, ImageDraw
    import mockups
    w, h = size
    im = Image.new("RGBA", size, _rgb(page["colour"]) + (255,))
    d = ImageDraw.Draw(im)
    label = {"sheets": "SPREADSHEET", "planner": "PRINTABLE PDF", "resume": "WORD TEMPLATES"}[kind]
    wide = w / h > 1.4
    second = next((p for p in pictures[1:] if "filled example" in p[0].lower()), pictures[1])
    if wide:
        room = round(w * 0.385)
        if kind == "sheets":
            _paste(im, pictures[1][1], (round(w * .52), round(h * .5), round(w * 1.04), round(h * .97)))
            _paste(im, pictures[0][1], (round(w * .47), round(h * .07), round(w * .97), round(h * .66)))
        else:
            _paste(im, second[1], (round(w * .7), round(h * .08), round(w * 1.06), round(h * 1.08)), -5)
            _paste(im, pictures[0][1], (round(w * .47), round(h * .05), round(w * .82), round(h * 1.02)), 3)
        lines, font = mockups.fit(page["title"], "bold", round(h * .105), round(h * .06), room, 5)
        small, f2 = mockups.fit(page["line"], "regular", round(h * .04), round(h * .03), room, 5)
        high = len(lines) * mockups._line_h(font) + round(h * .05) + len(small) * mockups._line_h(f2) + round(h * .09)
        x, y = round(w * .045), max(round(h * .06), (h - high) // 2)
    else:                                                          # itch.io: seen at half size in a list, so words first
        room = w - 2 * round(w * .055)
        if kind == "sheets":
            _paste(im, pictures[0][1], (round(w * .06), round(h * .47), round(w * .94), round(h * 1.17)))
        else:
            _paste(im, second[1], (round(w * .51), round(h * .46), round(w * .99), round(h * 1.32)), -3)
            _paste(im, pictures[0][1], (round(w * .02), round(h * .46), round(w * .5), round(h * 1.32)), 3)
        lines, font = mockups.fit(page["title"], "bold", round(h * .135), round(h * .08), room, 2)
        small, f2 = [], None
        x, y = round(w * .055), round(h * .05)
    d = ImageDraw.Draw(im)
    lab = mockups.font("semibold", round(h * (.028 if wide else .036)))
    mockups.draw_text(d, (x, y), label, lab, _light(page["colour"], .72), 3)
    y += round(h * (.06 if wide else .062))
    for line in lines:
        mockups.draw_text(d, (x, y), line, font, (255, 255, 255))
        y += mockups._line_h(font)
    y += round(h * .03)
    for line in small:
        mockups.draw_text(d, (x, y), line, f2, _light(page["colour"], .82))
        y += mockups._line_h(f2)
    return im.convert("RGB")


def shot_picture(size, page, parts, kind):
    """One inside picture: its name on top, one wide sheet or two pages below."""
    from PIL import Image, ImageDraw
    import mockups
    w, h = size
    im = Image.new("RGBA", size, _light(page["colour"], .88) + (255,))
    head = " + ".join(dict.fromkeys(t for t, _ in parts))
    lines, font = mockups.fit(head, "bold", round(h * .06), round(h * .03), w - 100, 1)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, round(h * .125)), fill=_rgb(page["colour"]))
    mockups.draw_text(d, (50, round(h * .062 - font.size * .62)), lines[0], font, (255, 255, 255))
    top, low = round(h * .16), round(h * .965)
    if len(parts) == 1:
        _paste(im, parts[0][1], (50, top, w - 50, low))
    else:
        _paste(im, parts[0][1], (40, top, w // 2 - 12, low))
        _paste(im, parts[1][1], (w // 2 + 12, top, w - 40, low))
    return im.convert("RGB"), head


def make_pictures(pack, facts, page, place, folder):
    """Writes the pictures; returns [(file, words on it)]."""
    p = PLACES[place]
    pictures = real_pictures(pack, facts)
    folder.mkdir(parents=True, exist_ok=True)
    out = [("01-cover.png", page["title"] + (" / " + page["line"] if p["cover"][0] / p["cover"][1] > 1.4 else ""))]
    cover_picture(p["cover"], page, pictures, facts["kind"]).save(folder / "01-cover.png", optimize=True)
    groups = [[x] for x in pictures[:p["shot_count"]]] if facts["kind"] == "sheets" else [pictures[i:i + 2] for i in range(0, len(pictures) - 1, 2)][:p["shot_count"]]
    for n, parts in enumerate(groups, 2):
        image, words = shot_picture(p["shots"], page, parts, facts["kind"])
        name = f"{n:02d}-inside.png"
        image.save(folder / name, optimize=True)
        out.append((name, words))
    return out


# ---- texts and files --------------------------------------------------------------------------------------

def inside_lines(facts):
    f = facts["facts"]
    if facts["kind"] == "planner":
        papers = " and ".join({"Letter": "US Letter"}.get(s, s) for s in f["pdf_sizes"])
        lines = [f"Printable PDF, {facts['pages']} pages, in {papers}" if papers else f"Printable PDF, {facts['pages']} pages"]
        if any("ink-saving" in n for n in f["buyer_files"]):
            lines.append("A second copy of the pages that uses less ink")
    elif facts["kind"] == "resume":
        lines = ["Resume layouts and a cover letter as Word files (.docx)", f"PDF help guide with {facts['pages']} pages", f"Job tracker as a spreadsheet (.xlsx) with {len(facts['tabs'])} tabs"]
    else:
        lines = [f"Spreadsheet (.xlsx) with {len(facts['tabs'])} tabs: " + ", ".join(facts["tabs"]), f"PDF guide with pictures of the tabs, {facts['pages']} pages", "The same tabs as CSV files"]
    return lines


def open_line(kind):
    return {"sheets": "You need a spreadsheet program that opens .xlsx files. On a phone you can read it, but typing is easier on a computer.",
            "planner": "You need a PDF reader and a printer, or an app that lets you write on PDFs.",
            "resume": "You need a word processor that opens .docx files, and a spreadsheet program for the job tracker."}[kind]


def texts(facts, page, place):
    fill = {"pages": facts["pages"], "tabs": len(facts["tabs"]), "rows": facts["rows"]}
    body = page["text"].format(**fill)
    inside = inside_lines(facts)
    text = "\n\n".join([page["line"] + ".", body, "What you get\n" + "\n".join("- " + i for i in inside), "Good to know\n- " + open_line(facts["kind"])
                        + "\n- For your own use. Names and numbers in the examples are invented.\n- " + AI_LINE])
    return {"title": page["title"], "line": page["line"], "text": text, "tags": list(page["tags"][:PLACES[place]["tags"]])}


def zip_name(page):
    return re.sub(r"[^a-z0-9]+", "-", page["title"].lower()).strip("-") + ".zip"


def write_zip(pack, place, target):
    """The buyer's download. Shops that do not take a ZIP inside a ZIP or an own licence get the files unpacked and without it."""
    p = PLACES[place]
    stamp = (2026, 12, 24, 0, 0, 0)
    with zipfile.ZipFile(Path(pack) / "product.zip") as z, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        def put(name, data):
            info = zipfile.ZipInfo(name, stamp)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            out.writestr(info, data)
        for name in sorted(z.namelist()):
            data, low = z.read(name), Path(name).name.lower()
            if name.endswith("/"):
                continue
            if not p["licence"] and (low.startswith(("license", "licence", "readme"))):
                continue
            if name.endswith(".zip") and not p["nested"]:
                folder = Path(name).stem
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    for part in sorted(inner.namelist()):
                        if not part.endswith("/") and not (not p["licence"] and Path(part).name.lower().startswith(("license", "licence", "readme"))):
                            put(f"{folder}/{part}", inner.read(part))
                continue
            put(name, data)
    return target


def form(place, words, facts, zipped, pictures):
    """[(box on the form, what goes in, copy it?, hint)] in the order of that shop's own page."""
    tags = ", ".join(words["tags"])
    shots = ", ".join(n for n, _ in pictures[1:])
    if place == "itch":
        return [("Title", words["title"], True, ""), ("Short description or tagline", words["line"], True, ""), ("Classification", "Everything else (type: template)", False, "Not Game."),
                ("Kind of project", "Downloadable", False, ""), ("Release status", "Released", False, ""), ("Pricing", "Your decision. Use the same price as in our own shop.", False, "The robot tells it only in your own chat."),
                ("Uploads", f"files/{zipped}", False, "Do not tick 'This file will be played in the browser'."), ("Description", words["text"], True, ""),
                ("Tags", tags, True, "Type them one by one and choose the word from the list when it is there."),
                ("Generative AI disclosure", "Yes. Then tick: Graphics, Text & Dialog, Code", False, "This is the true answer. A wrong one can hide the page."),
                ("Cover image", "pictures/01-cover.png (630 x 500)", False, ""), ("Screenshots", f"pictures/: {shots}", False, "In this order."),
                ("Community", "Comments", False, "People can ask you there."), ("Visibility", "Draft first. Look at the page, then Public.", False, "")]
    if place == "creative_fabrica":
        return [("Category", "AI-Generated", False, "Their rule: everything made in whole or in part with AI goes there. Ask them once if planners belong there too."),
                ("Name", words["title"], True, ""), ("Description", words["text"], True, ""), ("Tags", tags, True, ""),
                ("Product file", f"files/{zipped}", False, "One ZIP, no ZIP inside it, no licence file of our own."), ("Preview images", f"pictures/01-cover.png, {shots} (1200 x 800)", False, "The cover first."),
                ("Price", "Your decision.", False, "The robot tells our price only in your own chat.")]
    return [("Product file", f"files/{zipped}", False, ""), ("Title", words["title"], True, ""), ("Price", "Your decision. Use the same price as in our own shop.", False, "The robot tells it only in your own chat."),
            ("Images", f"pictures/01-cover.png, {shots}", False, "The first one is shown when somebody shares the page."), ("Description", words["text"], True, ""),
            ("Tags (tab Marketplace, later)", tags, True, ""), ("Visibility", "Look at the page as a visitor, then make it visible.", False, "")]


CSS = """*{box-sizing:border-box}body{font:17px/1.5 system-ui,sans-serif;margin:0;background:#f3f1ec;color:#1d2529}main{max-width:820px;margin:0 auto;padding:22px 16px 60px}
h1{font-size:27px;line-height:1.2;margin:0 0 6px}.sub{color:#56616a;margin:0 0 18px}.row{background:#fff;border:1px solid #d8d3c8;border-radius:10px;padding:13px 15px;margin:0 0 11px}
.row h2{font-size:16px;margin:0 0 7px;display:flex;gap:9px;align-items:center}.no{background:#1f4e5f;color:#fff;border-radius:50%;min-width:27px;height:27px;display:inline-flex;align-items:center;justify-content:center;font-size:14px}
pre{white-space:pre-wrap;font:inherit;background:#f7f6f2;border-radius:7px;padding:10px 12px;margin:0;overflow-wrap:anywhere}.hint{color:#56616a;font-size:15px;margin:7px 0 0}
button{font:600 16px system-ui,sans-serif;background:#1f4e5f;color:#fff;border:0;border-radius:8px;padding:10px 18px;margin-top:9px;min-height:44px;cursor:pointer}button.done{background:#2e7d4f}
.pics{display:flex;flex-wrap:wrap;gap:9px;margin:0 0 16px}.pics img{height:150px;max-width:100%;border:1px solid #ccc;border-radius:5px}.warn{border-left:5px solid #c2571a}a{color:#1f4e5f}"""
JS = """document.querySelectorAll('button').forEach(function(b){b.onclick=function(){var t=b.parentNode.querySelector('pre').textContent;function ok(){b.textContent='Copied';b.className='done'}
function old(){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()}
if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(ok,old)}else{old()}}})"""


def upload_page(place, words, rows, pictures):
    """The copy page: one card for each box, in the order of the form."""
    p, e = PLACES[place], html.escape
    out = [f"<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>{e(words['title'])} - {e(p['name'])}</title><style>{CSS}</style></head><body><main>",
           f"<h1>{e(words['title'])}</h1><p class=\"sub\">For {e(p['name'])}. Go from 1 to {len(rows)}. The names of the boxes were read on the shop's help pages on {READ}; inside an account they can differ a little.</p>",
           '<div class="pics">' + "".join(f'<img src="pictures/{n}" alt="{e(w)}">' for n, w in pictures) + "</div>",
           f'<div class="row warn"><h2>First</h2><p class="hint">Open <a href="{p["start"]}" rel="noopener">{e(p["name"])}</a> and sign in yourself. {e(p["slow"])} Rules: <a href="{p["rules"]}" rel="noopener">their page</a>.</p></div>']
    for n, (label, value, copy, hint) in enumerate(rows, 1):
        out.append(f'<div class="row"><h2><span class="no">{n}</span>{e(label)}</h2><pre>{e(value)}</pre>' + ("<button type=\"button\">Copy</button>" if copy else "") + (f'<p class="hint">{e(hint)}</p>' if hint else "") + "</div>")
    out.append(f"<script>{JS}</script></main></body></html>\n")
    return "\n".join(out)


def make(pack, place, target):
    """One finished upload folder; raises ShelfProblem when a rule is broken."""
    pack, target = Path(pack), Path(target)
    facts = pack_facts(pack)
    page = shelf_export_words.words_for(facts["name"])
    if not page:
        raise ShelfProblem(f"no hand-written page for {facts['name']!r}")
    words = texts(facts, page, place)
    if target.exists():
        shutil.rmtree(target)
    (target / "files").mkdir(parents=True)
    name = zip_name(page)
    write_zip(pack, place, target / "files" / name)
    pictures = make_pictures(pack, facts, page, place, target / "pictures")
    rows = form(place, words, facts, name, pictures)
    (target / "UPLOAD.html").write_text(upload_page(place, words, rows, pictures), encoding="utf-8")
    (target / "fields.json").write_text(json.dumps({"place": place, **words, "zip": name, "pictures": pictures, "rows": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    bad = check_folder(target)
    if bad:
        raise ShelfProblem(f"{words['title']}: {bad[:4]}")
    return target


# ---- choosing and checking --------------------------------------------------------------------------------

def choose(place, packs):
    """The packs for a place, best first: [(product name, folder)]."""
    p, rows = PLACES[place], []
    for folder in packs:
        facts = pack_facts(folder)
        page = shelf_export_words.words_for(facts["name"])
        if not page or facts["kind"] not in p["kinds"] or (facts["kind"] == "planner" and facts["pages"] < p.get("least_pages", 0)) \
                or any(w in facts["name"].lower() for w in p.get("not", ())):
            continue
        rows.append((p["first"].index(page["key"]) if page["key"] in p["first"] else 99, page["key"], str(folder)))
    out, seen = [], set()
    for rank, key, folder in sorted(rows):
        if key not in seen:
            seen.add(key)
            out.append((key, folder))
    return out[:p["most"]]


def check_folder(folder):
    """Reads a finished folder again; [] = every rule here holds."""
    from PIL import Image
    import file_facts
    folder, bad = Path(folder), []
    try:
        data = json.loads((folder / "fields.json").read_text(encoding="utf-8"))
        page = (folder / "UPLOAD.html").read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return [f"folder incomplete: {type(exc).__name__}"]
    place = data["place"]
    p = PLACES[place]
    shown = "\n".join([data["title"], data["line"], data["text"], " ".join(data["tags"])] + [w for _n, w in data["pictures"]])
    for pattern, label in FORBIDDEN:
        hit = re.search(pattern, shown, re.I)
        if hit:
            bad.append(f"{label}: {hit[0]!r}")
    if not 8 <= len(data["title"]) <= 60:
        bad.append(f"title has {len(data['title'])} letters")
    if len(data["line"]) > 110:
        bad.append("short line too long")
    if len(data["text"]) > 4000:
        bad.append("text over 4000 letters")
    if not 3 <= len(data["tags"]) <= p["tags"] or len(set(data["tags"])) != len(data["tags"]) or any(len(t) > 19 for t in data["tags"]):
        bad.append("search words: number, doubles or length")
    if AI_LINE not in data["text"]:
        bad.append("the line about AI is missing")
    if "{" in shown:
        bad.append("an open placeholder")
    for n, (name, _w) in enumerate(data["pictures"]):
        path = folder / "pictures" / name
        if not path.is_file():
            bad.append(f"picture missing: {name}")
            continue
        with Image.open(path) as im:
            if im.size != tuple(p["cover"] if n == 0 else p["shots"]) or im.format != "PNG":
                bad.append(f"{name} is {im.size}")
        if path.stat().st_size > 3_000_000:
            bad.append(f"{name} is too heavy")
    if len(data["pictures"]) < 4:
        bad.append("less than 4 pictures")
    target = folder / "files" / data["zip"]
    if not target.is_file():
        return bad + ["the download is missing"]
    with zipfile.ZipFile(target) as z:
        if z.testzip():
            bad.append("the download is damaged")
        names = z.namelist()
        if not p["nested"] and any(n.endswith(".zip") for n in names):
            bad.append("a ZIP inside the ZIP")
        if not p["licence"] and any(Path(n).name.lower().startswith(("license", "licence")) for n in names):
            bad.append("our own licence file")
        if any(re.search(r"(^|/)(\.|__MACOSX)", n) for n in names):
            bad.append("hidden files in the download")
    facts = file_facts.read(target)
    text = data["text"]
    pages = {n for n in facts["pages"].values() if n}
    for number in re.findall(r"(\d+)[ -]pages?\b", text + " " + data["line"]):
        if int(number) not in pages:
            bad.append(f"the text says {number} pages, the files have {sorted(pages)}")
    tabs = max(facts["sheets"].values(), key=len) if facts["sheets"] else []
    for number in re.findall(r"(\d+) tabs", text):
        if int(number) != len(tabs):
            bad.append(f"the text says {number} tabs, the file has {len(tabs)}")
    for number in re.findall(r"(\d+) ready rows", text):
        if int(number) != (facts.get("depth") or {}).get("rows"):
            bad.append(f"the text says {number} rows")
    if ".docx" in text and "docx" not in facts["formats"]:
        bad.append("the text names Word files that are not there")
    for name in set(re.findall(r"\b((?:[A-Z][\w-]+ ){1,3})(?:tab|page)\b", text)):
        if name.strip() and not _has_page(name.strip(), tabs, target):
            bad.append(f"no page or tab called {name.strip()!r}")
    for label, value, copy, _hint in data["rows"]:
        if html.escape(value) not in page:
            bad.append(f"box {label!r} on the copy page is not the checked text")
    if page.count('<button type="button">Copy</button>') != sum(1 for r in data["rows"] if r[2]):
        bad.append("a copy button is missing")
    return bad


def _has_page(name, tabs, archive):
    """Is `name` (or its end, 'The Payments Received' -> 'Payments Received') a real tab or a real page heading?"""
    words = name.split()
    options = {" ".join(words[i:]).lower() for i in range(len(words))}
    if options & {t.lower() for t in tabs}:
        return True
    if options <= {"pdf", "word"}:
        return True
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory(prefix="shelf-") as tmp:
        for n in z.namelist():
            if n.endswith(".pdf") and "ink-saving" not in n:
                path = Path(tmp) / "x.pdf"
                path.write_bytes(z.read(n))
                heads = {t.lower().partition(":")[0].replace(" (cont.)", "") for t in _pdf_titles(path)}
                return bool(options & heads)
    return False


def export(place, products_dir, out_dir, only=None):
    """([(title, folder)], [(name, why not)]) for the best packs of a place."""
    import sell_ready
    if place not in PLACES:
        raise ShelfProblem(f"unknown place {place!r}")
    packs = [path for _id, _t, path in sorted(sell_ready.find_all_ready_packs(str(products_dir)))]
    done, left = [], []
    for n, (key, pack) in enumerate(choose(place, packs), 1):
        if only and key not in only:
            continue
        target = Path(out_dir) / place / f"{n:02d}-{re.sub(r'[^a-z0-9]+', '-', key)}"
        try:
            make(pack, place, target)
            done.append((key, target))
        except (ShelfProblem, OSError, subprocess.CalledProcessError) as exc:
            shutil.rmtree(target, ignore_errors=True)
            left.append((key, str(exc)[:300]))
    return done, left


def main(argv):
    if len(argv) != 3:
        print("shelf_export.py <place> <products folder> <out folder>   places: " + ", ".join(PLACES))
        return 2
    done, left = export(*argv)
    for key, folder in done:
        print("ready", key, folder)
    for key, why in left:
        print("LEFT OUT", key, why)
    return 1 if left else 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
