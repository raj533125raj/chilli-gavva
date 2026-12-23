"""Telegram plugin: tg_pictures.py — pictures of the real products for the OWNER (CUA-1).

  /pictures N        4-6 pictures of pack N in one album: the cover + real pages of the product,
                     rendered from the pack's own PDF / sheet / document (mockups.product_pages).
  /pictures listed   one album per live (listed) product, at most 3 albums a day; the next call
                     continues where the last one stopped.

Owner chat only. Pictures are drawn into a temporary folder outside the repo and removed after
sending. Never an invented page: a short product sends fewer pictures. Needs Pillow (and poppler's
pdftoppm for PDF pages); without them the owner hears one honest line.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/pictures", "words": ["pictures", "photos", "pictures listed", "bommalu"],
     "help_en": "Pictures of pack N (cover + real pages); /pictures listed = live products",
     "help_te": "Pack N photos (cover + real pages) pampistundi; /pictures listed = live products"},
    {"cmd": "/pics", "words": ["pics", "kotha designs", "pics approve", "pics reject"],
     "help_en": "New designs of live pack N: before / after + Approve or Reject (CVD-1)",
     "help_te": "Kotha designs: before / after chusi Approve / Reject"},
]

MAX_PAGES = 5            # cover + 5 pages = 6 pictures at most
MAX_ALBUMS_PER_DAY = 3
PAGE_HEIGHT = 1100
DAY_KEY = "pictures_albums_day"
CURSOR_KEY = "pictures_listed_cursor"

_RE = re.compile(r"^\s*/?(?:pictures|photos|bommalu)(?:@\w+)?(?:\s+(.*))?$", re.IGNORECASE)
_RE_TE = re.compile(r"^\s*(?:pack\s+)?(\d+)\s+(?:pictures|photos|bommalu)(?:\s+(?:pampu|chupinchu))?\s*$",
                    re.IGNORECASE)


def parse(text):
    """('one', N) / ('listed', None) / ('help', None) or None when the text is not for this plugin."""
    raw = str(text or "").strip()
    m = _RE_TE.match(raw)
    if m:
        return "one", int(m.group(1))
    m = _RE.match(raw)
    if not m:
        return None
    arg = (m.group(1) or "").strip().lower()
    if not arg:
        return "help", None
    if arg in ("listed", "live", "all listed"):
        return "listed", None
    num = re.match(r"^#?(\d+)(?:\s+(?:pampu|chupinchu))?$", arg)
    if num:
        return "one", int(num.group(1))
    return ("help", None) if raw.startswith("/") else None


def _products_dir(ctx):
    import product_builder
    return Path(ctx.get("products_dir") or os.environ.get("CHILLI_PRODUCTS_DIR") or product_builder.PRODUCTS_DIR)


def _is_product_folder(path):
    return path.is_dir() and ((path / "build-format.json").is_file() or (path / "listing.md").is_file())


def find_product(aid, ctx, tmp):
    """The folder holding pack aid's real files: the built product folder, or the upload pack's
    product.zip unpacked into tmp. None when the pack has no files."""
    base = _products_dir(ctx)
    if not base.is_dir():
        return None
    pattern = re.compile(rf"^{int(aid)}(?:-.*)?$")
    for folder in sorted(base.iterdir()):
        if folder.name != "upload" and pattern.match(folder.name) and _is_product_folder(folder):
            return folder
    upload = base / "upload"
    for folder in (sorted(upload.iterdir()) if upload.is_dir() else []):
        archive = folder / "product.zip"
        if pattern.match(folder.name) and archive.is_file():
            out = Path(tmp) / f"pack-{int(aid)}"
            with zipfile.ZipFile(archive) as z:
                for member in z.infolist():
                    target = (out / member.filename).resolve()
                    if out.resolve() not in target.parents and target != out.resolve():
                        continue        # never write outside the temporary folder
                    z.extract(member, out)
            inner = [p for p in out.iterdir() if p.is_dir()] if out.is_dir() else []
            if len(inner) == 1 and not any(p.is_file() for p in out.iterdir()):
                out = inner[0]
            return out
    return None


def ready():
    try:
        import mockups
        return mockups.available()
    except Exception:
        return False


def _pdf_pages(folder, facts, max_pages):
    """Real PDF pages: the content pages first (as on the listing images), then the other pages
    (the PDF's own cover, How-to, continued pages) in page order, until max_pages."""
    import mockups
    import truth_check
    pdf = facts["pdf_path"]
    total = len(truth_check._pdf_pages(pdf))
    content = [p["number"] for p in mockups.product_pages(str(folder), facts) if p.get("number")]
    order = content + [n for n in range(1, total + 1) if n not in content]
    return [(lambda h, n=n: mockups.render_pdf_page(pdf, n, h)) for n in order[:max_pages]]


def render(folder, out_dir, max_pages=MAX_PAGES):
    """[png path]: the cover first, then up to max_pages real pages of the product."""
    import hashlib
    import mockups
    import truth_check
    info = mockups.product_info(str(folder))
    out = []
    cover = Path(folder) / "cover.png"
    cover_path = os.path.join(out_dir, "0-cover.png")
    if cover.is_file():
        shutil.copyfile(cover, cover_path)
    else:
        mockups.cover_image(info).save(cover_path)
    out.append(cover_path)
    if info["kind"] == "pdf":
        pictures = _pdf_pages(folder, truth_check.image_facts(str(folder)), max_pages)
    else:
        pictures = [page["picture"] for page in info["pages"][:max_pages]]
    seen = set()
    for i, picture in enumerate(pictures, 1):
        path = os.path.join(out_dir, f"{i}-page.png")
        picture(PAGE_HEIGHT).save(path)
        seen.add(hashlib.sha256(Path(path).read_bytes()).hexdigest())
        out.append(path)
    # A product with few pages (one sheet, one document): its listing previews show the same real
    # pages with their headings; add the different ones so the owner sees at least 4 pictures.
    for preview in sorted(Path(folder).glob("preview-*.png")):
        if len(out) >= 4:
            break
        digest = hashlib.sha256(preview.read_bytes()).hexdigest()
        if digest not in seen:
            seen.add(digest)
            path = os.path.join(out_dir, f"{len(out)}-{preview.name}")
            shutil.copyfile(preview, path)
            out.append(path)
    return out, info


def _albums_today(ctx):
    today = ctx["now"].date().isoformat()
    raw = ctx["state_get"](DAY_KEY, None)
    try:
        saved = raw if isinstance(raw, dict) else json.loads(raw or "{}")
    except (TypeError, ValueError):
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    return today, (int(saved.get("n", 0)) if saved.get("day") == today else 0)


def _count_album(ctx):
    today, n = _albums_today(ctx)
    ctx["state_set"](DAY_KEY, json.dumps({"day": today, "n": n + 1}))


def send_album(aid, ctx):
    """(ok, line) — renders and sends pack aid's album to the owner chat."""
    tmp = tempfile.mkdtemp(prefix="chilli-pictures-")
    try:
        folder = find_product(aid, ctx, tmp)
        if folder is None:
            return False, f"Pack #{aid} files dorakaledu."
        try:
            paths, info = render(folder, tmp)
        except Exception as exc:
            return False, f"Pack #{aid} pages draw cheyyalekapoyanu ({type(exc).__name__})."
        if len(paths) < 2:
            return False, f"Pack #{aid} lo chupinchadaniki real pages levu."
        name = str(info.get("name") or "")[:60]
        ctx["send_media_group"](paths, caption=f"Pack #{aid}: {name} — cover + {len(paths) - 1} real pages")
        return True, f"Pack #{aid}: {len(paths)} pictures"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _owner_chat(ctx):
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return not owner or str(ctx.get("chat_id", "")) == owner


def handle_one(aid, ctx):
    if not ready():
        return {"text": "Pictures ki Pillow / pdftoppm ee machine lo levu; cloud run lo try cheyandi.\n"
                        f"Next: /files {aid} tho files chudandi."}
    _, n = _albums_today(ctx)
    if n >= MAX_ALBUMS_PER_DAY:
        return {"text": f"Ee roju {MAX_ALBUMS_PER_DAY} albums pampanu (limit). Repu malli adagandi.\n"
                        f"Next: /files {aid} tho files chudandi."}
    ok, line = send_album(aid, ctx)
    if ok:
        _count_album(ctx)
        return {"text": f"{line} pampanu.\nNext: /pack {aid} lo details chudandi."}
    return {"text": f"{line}\nNext: /ready tho ready packs chudandi."}


def handle_listed(ctx):
    import tg_listed
    ids = tg_listed.listed_ids(ctx.get("db_path"))
    if not ids:
        return {"text": "Inka listed products levu.\nNext: /pictures N tho oka pack photos chudandi."}
    if not ready():
        return {"text": "Pictures ki Pillow / pdftoppm ee machine lo levu; cloud run lo try cheyandi.\n"
                        "Next: /listed tho live products chudandi."}
    _, used = _albums_today(ctx)
    room = MAX_ALBUMS_PER_DAY - used
    if room <= 0:
        return {"text": f"Ee roju {MAX_ALBUMS_PER_DAY} albums pampanu (limit). Repu migilinavi pampistanu.\n"
                        "Next: repu /pictures listed pampandi."}
    cursor = int(ctx["state_get"](CURSOR_KEY, 0) or 0)
    after = [i for i in ids if i > cursor] + [i for i in ids if i <= cursor]
    sent, missed, last = [], [], cursor
    for aid in after:
        if len(sent) >= room:
            break
        ok, line = send_album(aid, ctx)
        last = aid
        if ok:
            _count_album(ctx)
            sent.append(aid)
        else:
            missed.append(aid)
        if len(sent) + len(missed) >= len(ids):
            break
    ctx["state_set"](CURSOR_KEY, last)
    lines = [f"Live products photos: {len(sent)} albums pampanu" + (f" (#{', #'.join(map(str, sent))})" if sent else "") + "."]
    if missed:
        lines.append(f"Files dorakanivi: #{', #'.join(map(str, missed))}.")
    left = len(ids) - len(sent) - len(missed)
    lines.append(f"Inka {left} products migilayi; " + ("repu /pictures listed pampandi." if left > 0 else "anni ayyayi."))
    lines.append("Next: /listed tho live links chudandi.")
    return {"text": "\n".join(lines)}


# ---- CVD-1: /pics N — the owner sees new designs (before / after) and approves them first ----------------
_PICS = re.compile(r"^\s*/?pics(?:@\w+)?(?:\s+(.*))?$", re.IGNORECASE)
_DECIDE = re.compile(r"^\s*(?:[^\w/]+\s*)?/?pics\s+(approve|reject)\s+#?(\d+)\s*$", re.IGNORECASE)
_SHEET = re.compile(r"^\s*(?:[^\w/]+\s*)?/?pics(?:@\w+)?\s+sheet(?:\s+(approve|reject))?\s*$", re.IGNORECASE)
_ALL = re.compile(r"^\s*(?:[^\w/]+\s*)?/?pics\s+approve\s+all(?:\s+\d+)?\s*$", re.IGNORECASE)


def parse_pics(text):
    """('list', None, None) / ('show', N, 'both'|'before'|'after') / ('approve'|'reject', N, None) or None."""
    raw = str(text or "").strip()
    if _ALL.match(raw):
        return "approve_all", None, None
    m = _SHEET.match(raw)
    if m:
        return "sheet", None, (m.group(1) or "show").lower()
    m = _DECIDE.match(raw)
    if m:
        return m.group(1).lower(), int(m.group(2)), None
    if re.fullmatch(r"(?:show\s+)?kotha\s+designs?\??", raw, re.IGNORECASE):
        return "list", None, None
    m = _PICS.match(raw)
    if not m:
        return None
    arg = (m.group(1) or "").strip().lower()
    if not arg or arg in ("approve", "reject"):      # no pack number: the list, each with its own buttons
        return "list", None, None
    m = re.match(r"^#?(\d+)(?:\s+(before|after))?$", arg)
    if m:
        return "show", int(m.group(1)), m.group(2) or "both"
    return ("list", None, None) if raw.startswith("/") else None


SLOTS = ("cover", "preview 1", "preview 2", "preview 3", "preview 4", "preview 5", "thumbnail")
PANEL_HEIGHT = 540


def side_by_side(before, after, out_dir):
    """B11-G-1: one picture per slot, BEFORE (left) | AFTER (right), into out_dir. A slot without a live picture
    says so on the left (never an invented image). Returns the paths, in the buyer's order."""
    from PIL import Image, ImageDraw
    paths = []
    count = max(len(before), len(after))
    for i in range(min(count, len(SLOTS))):
        panels = []
        for side, items in (("BEFORE", before), ("AFTER", after)):
            if i < len(items):
                with Image.open(items[i]) as img:
                    img = img.convert("RGB")
                    width = max(1, int(img.width * PANEL_HEIGHT / max(1, img.height)))
                    panel = img.resize((width, PANEL_HEIGHT))
            else:
                panel = Image.new("RGB", (PANEL_HEIGHT, PANEL_HEIGHT), (235, 235, 235))
                ImageDraw.Draw(panel).text((20, PANEL_HEIGHT // 2), "ippudu ledu", fill=(90, 90, 90))
            panels.append((side, panel))
        gap, band = 16, 36
        canvas = Image.new("RGB", (sum(p.width for _, p in panels) + gap, PANEL_HEIGHT + band), "white")
        x = 0
        draw = ImageDraw.Draw(canvas)
        for side, panel in panels:
            canvas.paste(panel, (x, band))
            draw.text((x + 10, 10), f"{side} — {SLOTS[i]}", fill=(20, 20, 20))
            x += panel.width + gap
        path = Path(out_dir) / f"compare-{i + 1}.jpg"
        canvas.save(path, quality=85)
        paths.append(str(path))
    return paths


def _send_pictures(ctx, paths, caption):
    if len(paths) >= 2:
        ctx["send_media_group"](paths[:10], caption=caption)
    elif paths:
        ctx["send_photo"](paths[0], caption=caption)


def handle_sheet(what, ctx):
    """T3: ONE picture with every live product before | after; one Approve / Reject for the whole look."""
    import design_review
    db = ctx.get("db_path")
    if what in ("approve", "reject"):
        state = design_review.decide_style(what == "approve", db, ctx.get("now"))
        if state is None:
            return {"text": "Shop look sheet inka tayaru kaaledu.\nNext: repu /pics sheet pampandi."}
        if state == "approved":
            return {"text": f"Kotha look Approve ayyindi. Roju max {design_review.MAX_APPLY_PER_DAY} products ki photos matrame "
                            "marustayi; name, price, link, file same. Kotha packs ki kuda ide look.\n"
                            "Next: repu evening card lo result chudandi."}
        return {"text": "Kotha look Reject chesanu; ippati photos ne untayi. Malli adaganu.\n"
                        "Next: manasu marithe /pics sheet approve pampandi."}
    state = design_review.style_state(db)
    path, aids, missing = design_review.style_sheet(db, ctx.get("products_dir")) if state else (None, [], [])
    if not path:
        return {"text": "Shop look sheet inka tayaru kaaledu; robot live products chusaka chestundi.\nNext: repu /pics sheet pampandi."}
    ctx["send_photo"](str(path), caption="Left = ippudu Store lo, right = kotha (real pages)")
    text = design_review.style_caption(len(aids)) if state == "waiting" else (
        f"Ee look already {'Approve' if state == 'approved' else 'Reject'} ayyindi.\nNext: "
        + ("evening card lo roju result chudandi." if state == "approved" else "manasu marithe Approve nokkandi."))
    ctx["send_text"](text, keyboard=design_review.STYLE_BUTTONS)
    return {"handled": True}


def handle_pics(kind, aid, which, ctx):
    import design_review
    db = ctx.get("db_path")
    if kind == "sheet" or (kind == "list" and design_review.style_state(db) == "waiting"):
        return handle_sheet(which or "show", ctx)
    if kind == "list":
        items = design_review.pending(db)
        if not items:
            pin2 = __import__("pin_text").pics_line(db)   # Q3-F-1
            if pin2:
                return {"text": pin2 + "\nNext: /pics pin2 pampandi."}
            return {"text": "Ippudu kotha designs levu; robot roju live packs ki kotha designs tayaru chestundi.\n"
                            "Next: /pictures listed tho live products photos chudandi."}
        ids = ", ".join(f"#{i['aid']}" for i in items)
        pin2 = __import__("pin_text").pics_line(db)   # Q3-F-1: one line when text-first Pin mockups wait
        return {"text": f"{len(items)} kotha designs ready: {ids}." + ("\n" + pin2 if pin2 else "")
                        + f"\nNext: /pics {items[0]['aid']} pampandi."}
    if kind == "approve_all":   # B11-G-1: every waiting design at once; Gumroad still changes max 3 a day
        items = design_review.pending(db)
        done, changed = [], []
        for one in items:
            state = design_review.decide(one["aid"], True, db, ctx.get("now"))
            (done if state == "approved" else changed).append(f"#{one['aid']}")
        if not items:
            return {"text": "Waiting designs levu.\nNext: /pics"}
        text = f"{len(done)} Packs kotha designs Approve ayyayi: {', '.join(done) or '-'}."
        if changed:
            text += f" Marina designs (malli chudandi): {', '.join(changed)}."
        return {"text": text + f" Gumroad lo photos matrame marustayi (roju max {design_review.MAX_APPLY_PER_DAY}, "
                               "link same).\nNext: repu evening card lo result chudandi."}
    item = design_review.review(aid, db)
    if kind in ("approve", "reject"):
        state = design_review.decide(aid, kind == "approve", db, ctx.get("now"))
        if state == "approved":
            return {"text": f"Pack #{aid} kotha designs Approve ayyayi. Gumroad lo cover + previews matrame marustayi "
                            f"(roju max {design_review.MAX_APPLY_PER_DAY}, link same).\n"
                            "Next: repu evening card lo result chudandi."}
        if state == "rejected":
            return {"text": f"Pack #{aid} kotha designs Reject chesanu; Gumroad lo emi maradu.\n"
                            "Next: /pics tho migilina designs chudandi."}
        if state == "changed":
            return {"text": f"Pack #{aid} designs marayi; mundu kotha pictures chudandi.\nNext: /pics {aid} pampandi."}
        return {"text": f"Pack #{aid} ki waiting design ledu.\nNext: /pics tho list chudandi."}
    if not item:
        return {"text": f"Pack #{aid} ki kotha designs inka levu.\nNext: /pics tho list chudandi."}
    before = design_review.before_images(item["folder"])
    after = design_review.after_images(item["folder"])
    if which == "both":   # B11-G-1: ONE album, each picture BEFORE | AFTER side by side
        with tempfile.TemporaryDirectory(prefix="pics-") as tmp:
            try:
                pairs = side_by_side(before, after, tmp)
            except (ImportError, OSError, ValueError):
                pairs = []
            if pairs:
                _send_pictures(ctx, pairs, f"Pack #{aid} BEFORE | AFTER: left = ippudu Gumroad lo, right = kotha "
                                           "(real pages, true facts)")
            else:   # no Pillow / unreadable picture: the two plain albums, never nothing
                _send_pictures(ctx, before, f"Pack #{aid} BEFORE: ippudu Gumroad lo unna cover + previews")
                _send_pictures(ctx, after, f"Pack #{aid} AFTER: kotha cover + 5 previews + thumbnail")
    elif which == "before":
        _send_pictures(ctx, before, f"Pack #{aid} BEFORE: ippudu Gumroad lo unna cover + previews")
    else:
        _send_pictures(ctx, after, f"Pack #{aid} AFTER: kotha cover + 5 previews + thumbnail (real pages, true facts)")
    if item["state"] != "pending":
        return {"text": f"Pack #{aid} designs already {item['state']}.\nNext: /pics tho list chudandi."}
    keyboard = [[f"/pics approve {aid}", f"/pics reject {aid}"]]   # slash: an action is always a command
    waiting = len(design_review.pending(db))
    if waiting > 1:
        keyboard.append([f"/pics approve all {waiting}"])
    ctx["send_text"](f"Pack #{aid}: kotha designs Gumroad lo pettala?\nNext: Approve leda Reject nokkandi"
                     + (f" (leda Approve all {waiting})." if waiting > 1 else "."), keyboard=keyboard)
    return {"handled": True}


@owner_reply
def handle(text, ctx):
    import cover_styles     # Q1-H-1: "/pics styles" shows the 3 cover style mockups; "/pics style b" notes the pick
    styles = cover_styles.handle(text, ctx, owner=_owner_chat(ctx))
    if styles is not None:
        return styles
    pin2 = __import__("pin_text").handle(text, ctx) if _owner_chat(ctx) else None   # Q3-F-1: /pics pin2 ...
    if pin2 is not None:
        return pin2
    pics = parse_pics(text)
    if pics is not None:
        if not _owner_chat(ctx):
            return {"text": "Designs owner chat lo matrame."}
        return handle_pics(*pics, ctx)
    parsed = parse(text)
    if parsed is None:
        return None
    if not _owner_chat(ctx):
        return {"text": "Pictures owner chat lo matrame."}
    kind, aid = parsed
    if kind == "help":
        return {"text": "/pictures N = Pack N cover + real pages photos pampistundi.\n/pictures listed = live products photos "
                        f"(roju max {MAX_ALBUMS_PER_DAY} albums).\nNext: /ready tho pack number chudandi."}
    if kind == "listed":
        return handle_listed(ctx)
    return handle_one(aid, ctx)


def weekly_line(db_path=None):
    """Sunday card part: points the owner to the live products' pictures (empty when nothing is live)."""
    try:
        import tg_listed
        n = len(tg_listed.listed_ids(db_path))
    except Exception:
        return ""
    return f"Photos: /pictures listed ({n} live)" if n else ""
