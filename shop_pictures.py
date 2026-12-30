"""T3: every product on the shop page has a clear picture.

before_publish()  called by gumroad_autolist while the new product is still a Draft: the cover, the previews and the
                  square picture go up as files, then they are READ BACK. Not there -> APIError with a plain reason;
                  the product stays a Draft and the normal retry tries again.
run()             once per robot run: live products with no picture first, then those without a proper square one.
                  Shared ledger with every other store change (listing_repairs.used_products): 3 products a day.

Which pictures: the pack's own approved cover.png + preview files, and a square made from that cover that shows the
whole name. A NEW drawing style goes up only after the owner's yes (design_review.style_state).

Never touched: name, text, price, file, link, and the owner's own product (OWNER_PRODUCTS).
Every upload leaves a receipt (table shop_picture_files), so a retry after a crash or a timeout never uploads a
picture twice.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import tempfile
from pathlib import Path

import guardrails
from gumroad_api import APIError
import shop_plug

COVER = (1280, 720)
SQUARE = 1200
MIN_COVERS = 4            # cover + 3 previews at least, read back from the store
MAX_COVERS = 6            # cover + 5 previews
STORE_MAX = 8             # never more than this many on one product at a time (our own careful limit)
MAX_A_DAY = 3
OWNER_PRODUCTS = ("lbfcae",)     # the owner made this one by hand: never changed
MAX_BYTES = 500 * 1024


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS shop_picture_files (product_id TEXT NOT NULL, slot TEXT NOT NULL, "
                 "sha TEXT NOT NULL, state TEXT NOT NULL, before TEXT, cover_id TEXT, day TEXT, "
                 "PRIMARY KEY (product_id, slot, sha))")
    conn.execute("CREATE TABLE IF NOT EXISTS shop_picture_sets (product_id TEXT PRIMARY KEY, aid INTEGER, style TEXT, "
                 "digest TEXT, state TEXT, day TEXT, old TEXT, new TEXT, note TEXT, reported INTEGER DEFAULT 0)")
    return conn


def _day(now=None):
    import gumroad_autolist as auto
    return auto.local_day(now)


# ------------------------------------------------------------------ the pictures

def main_name(name):
    """The product's whole main name: the part before ' - ', ':' or '|' (never cut inside)."""
    import mockups
    text = mockups.plain(str(name or "")).strip()
    text = re.sub(r"(?i)^free sample:\s*", "", text)
    return re.split(r"\s*[:|]\s*|\s+-\s+", text)[0].strip() or text or "Digital template"


def _is_wide(path):
    from PIL import Image
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        return False
    try:
        with Image.open(path) as image:
            size = image.size
            image.verify()
        return size == COVER
    except (OSError, ValueError, SyntaxError):
        return False


def _unique(paths):
    seen, out = set(), []
    for path in paths:
        if _is_wide(path):
            digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
            if digest not in seen:
                seen.add(digest)
                out.append(Path(path))
    return out


def own_covers(folder, members=()):
    """The pack's own finished pictures, cover first: cover.png, then its previews. A bundle has only a cover, so
    the previews of its member packs follow in turn. Real files only; nothing is drawn here."""
    folder = Path(folder)
    found = [folder / "cover.png"] + sorted(folder.glob("preview-*.png"))
    rounds = [sorted(Path(m).glob("preview-*.png")) for m in members]
    for i in range(max([len(r) for r in rounds] + [0])):
        found += [r[i] for r in rounds if i < len(r)]
    return _unique(found)[:MAX_COVERS]


def unpacked(folder, tmp):
    """The folder with the buyer's real files: product.zip opened into tmp (safe names only), else the folder."""
    import zipfile
    folder, out = Path(folder), Path(tmp) / "files"
    archive = folder / "product.zip"
    if not archive.is_file():
        return folder
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            if out.resolve() in (out / member.filename).resolve().parents:
                z.extract(member, out)
    inner = [p for p in out.iterdir() if p.is_dir()]
    return inner[0] if len(inner) == 1 and not any(p.is_file() for p in out.iterdir()) else out


def _cover_colours(cover, theme):
    """The paper and circle colours of the pack's own cover, so the added pages match its other pictures."""
    from PIL import Image
    import mockups_v2
    with Image.open(cover) as image:
        image = image.convert("RGB")
        paper, accent = image.getpixel((6, 6)), image.getpixel((620, 380))
    light, dark = mockups_v2.luminance(paper), mockups_v2.luminance(accent)
    return dict(theme, bg=paper, accent=accent) if light > 0.6 and dark < 0.45 else theme


def more_real_pages(folder, out, need, tmp):
    """A short product has fewer than 3 different previews: its OTHER real pages (first page, How-to page) in the
    same preview look; a workbook with 1-2 tabs gets one picture with its tabs side by side. Never an invented page."""
    from PIL import Image
    import mockups
    folder = Path(folder)
    source = unpacked(folder, tmp)
    info = mockups.product_info(str(source))
    info["theme"] = _cover_colours(folder / "cover.png", info["theme"])
    made = []
    if info["kind"] == "pdf":
        import truth_check
        pdf = truth_check.image_facts(str(source))["pdf_path"]
        shown = {p.get("number") for p in info["pages"][:3]}
        for n, page in enumerate(truth_check._pdf_pages(pdf), 1):
            if n in shown or len(made) >= need:
                continue
            title = " ".join(t for f, size, _, _, t in page["items"] if f == "F2" and size >= 18) or f"Page {n}"
            made.append(mockups.preview_image(info, {"number": n, "title": title, "bullets": ["A real page from the file"],
                                                     "picture": (lambda h, n=n: mockups.render_pdf_page(pdf, n, h))}))
    elif info["pages"]:
        canvas = Image.new("RGB", COVER, info["theme"]["bg"])
        pages = [p["picture"](620) for p in info["pages"][:2]]
        gap = (COVER[0] - sum(p.width for p in pages)) // (len(pages) + 1)
        x = gap
        for page in pages:
            canvas.paste(page, (x, 50))
            x += page.width + gap
        made.append(canvas)
    paths = []
    for i, image in enumerate(made[:need], 1):
        paths.append(save(image.convert("RGB"), Path(out) / f"real-page-{i}.png"))
    return paths


def square_from_cover(cover, name, target):
    """A 1200x1200 picture from the pack's own cover: the whole name in large letters, the whole cover under it."""
    from PIL import Image, ImageDraw
    import mockups
    import pin_ready
    with Image.open(cover) as image:
        image = image.convert("RGB")
        paper = image.getpixel((6, 6))
        wide = image.resize((SQUARE, SQUARE * image.height // image.width), Image.LANCZOS)
    canvas = Image.new("RGB", (SQUARE, SQUARE), paper)
    top = SQUARE - wide.height
    canvas.paste(wide, (0, top))
    draw = ImageDraw.Draw(canvas)
    margin = 84
    ink = pin_ready._mv().contrast_text(paper)
    lines, font = mockups.fit(main_name(name), "bold", 150, 60, SQUARE - 2 * margin, 3)
    step = int(font.size * 1.1)
    while (len(lines) * step > top - margin - 20 or
           any(mockups.text_w(line, font) > SQUARE - 2 * margin for line in lines)) and font.size > 30:
        font = mockups.font("bold", font.size - 4)
        lines, step = mockups.wrap(main_name(name), font, SQUARE - 2 * margin), int(font.size * 1.1)
    y = margin + max(0, (top - margin - len(lines) * step) // 2)
    for line in lines:
        mockups.draw_text(draw, ((SQUARE - mockups.text_w(line, font)) / 2, y), line, font, ink)
        y += step
    return save(canvas, target)


def save(image, target):
    """PNG when it is small enough, else a clear JPG next to it: every picture stays under 500 KB. Returns the path."""
    target = Path(target)
    image.save(target, optimize=True)
    if target.stat().st_size <= MAX_BYTES:
        return target
    small = target.with_suffix(".jpg")
    for quality in (92, 88, 84, 78, 70):
        image.convert("RGB").save(small, "JPEG", quality=quality, optimize=True)
        if small.stat().st_size <= MAX_BYTES:
            break
    target.unlink()
    return small


def fitted(folder, out):
    """Y6-C-1: some packs draw their own finished pictures in another size (1600x1200, preview_1.png). Such a pack lost a listing day with
    'only 0 own pictures'. The whole picture is set into the shop's size on its own paper colour: nothing is cut, nothing is invented."""
    from PIL import Image
    folder, made = Path(folder), []
    for path in [folder / "cover.png"] + sorted(folder.glob("preview[-_]*.png")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            with Image.open(path) as image:
                image = image.convert("RGB")
        except (OSError, ValueError, SyntaxError):
            continue
        if min(image.size) < 600:                      # too small to be a finished shop picture
            continue
        canvas = Image.new("RGB", COVER, image.getpixel((6, 6)))
        image.thumbnail(COVER, Image.LANCZOS)
        canvas.paste(image, ((COVER[0] - image.width) // 2, (COVER[1] - image.height) // 2))
        made.append(save(canvas, Path(out) / f"own-{len(made)}.png"))
    return _unique(made)


def own_set(folder, name, out, members=()):
    """{'style': 'own', 'covers': [paths], 'thumb': path} from the pack's own approved pictures."""
    covers = own_covers(folder, members)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if len(covers) < MIN_COVERS:
        other = fitted(folder, out)
        covers = other[:MAX_COVERS] if len(other) >= MIN_COVERS else covers
    if covers and len(covers) < MIN_COVERS:
        covers = _unique(covers + more_real_pages(folder, out, MIN_COVERS - len(covers), out))
    if len(covers) < MIN_COVERS:
        raise ValueError(f"only {len(covers)} own pictures")
    return {"style": "own", "covers": covers, "thumb": square_from_cover(covers[0], name, out / "square.png")}


def picture_set(folder, name, out, db_path=None, products_dir=None, aid=None, members=()):
    """The set that may go up today; ValueError when it cannot be made (a damaged file, a missing tool ...)."""
    import cover_shop
    import design_review
    if design_review.style_state(db_path) == "approved":
        try:
            return cover_shop.write(folder, Path(out) / "new-look", name, members, is_sample(aid, name, db_path))
        except Exception as exc:     # this product keeps its own approved pictures; the others go on
            print(f"New look: pack #{aid} not drawn ({type(exc).__name__})")
    try:
        return own_set(folder, name, out, members)
    except Exception as exc:     # any drawing problem means "no pictures yet", never a stopped robot run
        raise ValueError(f"pictures not made ({type(exc).__name__}: {exc})"[:200]) from exc


def is_sample(aid, name, db_path=None):
    import gumroad_samples
    return bool(re.match(r"(?i)\s*free sample", str(name or ""))) or any(r["aid"] == aid for r in gumroad_samples.rows(db_path))


def keep_local(folder, files):
    """The pictures that are live now also stay in <pack>/premium/ (the site and the pins use them)."""
    import shutil
    if files["style"] != "own":
        shutil.copytree(Path(files["thumb"]).parent, Path(folder) / "premium", dirs_exist_ok=True)


def source_mark(folder):
    """Changes when the buyer's files change (then the pictures must show the new file too)."""
    import zipfile
    digest = hashlib.sha256()
    try:
        with zipfile.ZipFile(Path(folder) / "product.zip") as z:
            for item in sorted(z.infolist(), key=lambda i: i.filename):
                digest.update(f"{item.filename}:{item.CRC}:{item.file_size};".encode())
    except (OSError, zipfile.BadZipFile):
        return ""
    return digest.hexdigest()[:16]


def older_file(product, folder):
    """True when the store still sells an OLDER file than the one in our folder: new pictures would promise pages the
    buyer does not get yet. Unknown sizes never stop anything."""
    archive = Path(folder) / "product.zip"
    sizes = [f.get("size") for f in product.get("files") or [] if isinstance(f, dict)
             and str(f.get("filetype") or Path(str(f.get("name") or "")).suffix).lower().strip(".") == "zip"]
    return bool(archive.is_file() and len(sizes) == 1 and isinstance(sizes[0], int) and sizes[0] > 0
                and sizes[0] != archive.stat().st_size)


def set_digest(files):
    digest = hashlib.sha256()
    for path in list(files["covers"]) + [files["thumb"]]:
        digest.update(hashlib.sha256(Path(path).read_bytes()).digest())
    return digest.hexdigest()[:16]


# ------------------------------------------------------------------ the store, with receipts

def covers_of(product):
    """The product's still pictures in shop order: [(id, link)]."""
    out = []
    for item in (product or {}).get("covers") or []:
        if isinstance(item, dict) and item.get("type") in (None, "image", "unsplash"):
            link = str(item.get("original_url") or item.get("url") or "")
            key = str(item.get("id") or link)
            if key and key not in [k for k, _ in out]:
                out.append((key, link))
    return out


def _receipt(db_path, product_id, slot, sha):
    with connect(db_path) as conn:
        return conn.execute("SELECT state,before,cover_id FROM shop_picture_files WHERE product_id=? AND slot=? AND sha=?",
                            (product_id, slot, sha)).fetchone()


def _note(db_path, product_id, slot, sha, state, before, cover_id, day):
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO shop_picture_files VALUES (?,?,?,?,?,?,?)",
                     (product_id, slot, sha, state, json.dumps(before), cover_id, day))


def _put_cover(client, product_id, path, db_path, day):
    """One picture up at most once. Returns its cover id."""
    sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    ids = [k for k, _ in covers_of(client.get_product(product_id))]
    row = _receipt(db_path, product_id, "cover", sha)
    if row:
        state, before, cover_id = row[0], json.loads(row[1] or "[]"), row[2]
        if state == "done" and cover_id in ids:
            return cover_id
        if state == "sent":          # the last answer was lost: is the picture there now?
            with connect(db_path) as conn:
                known = {r[0] for r in conn.execute("SELECT cover_id FROM shop_picture_files WHERE product_id=? "
                                                    "AND state='done'", (product_id,))}
            new = [k for k in ids if k not in before and k not in known]
            if new:
                _note(db_path, product_id, "cover", sha, "done", before, new[0], day)
                return new[0]
    _note(db_path, product_id, "cover", sha, "sent", ids, None, day)
    client.upload_image(product_id, path)
    new = [k for k, _ in covers_of(client.get_product(product_id)) if k not in ids]
    if not new:
        raise APIError("Picture Store lo kanipinchaledu; malli try chestanu")
    _note(db_path, product_id, "cover", sha, "done", ids, new[0], day)
    return new[0]


def _put_square(client, product_id, path, db_path, day):
    sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    now = str(client.get_product(product_id).get("thumbnail_url") or "")
    row = _receipt(db_path, product_id, "square", sha)
    if row and now and (row[2] == now if row[0] == "done" else now != json.loads(row[1] or '""')):
        _note(db_path, product_id, "square", sha, "done", json.loads(row[1] or '""'), now, day)
        return now
    _note(db_path, product_id, "square", sha, "sent", now, None, day)
    client.upload_image(product_id, path, thumbnail=True)
    link = str(client.get_product(product_id).get("thumbnail_url") or "")
    if not link:
        raise APIError("Square picture Store lo kanipinchaledu; malli try chestanu")
    _note(db_path, product_id, "square", sha, "done", now, link, day)
    return link


def _all_ids(client, product_id):
    return [str(c.get("id")) for c in client.get_product(product_id).get("covers") or [] if isinstance(c, dict) and c.get("id")]


def _take_away(client, product_id, cover_id):
    shop_plug.do(client, "remove_picture", product_id, cover_id)


def make_room(client, product_id, old):
    """Before one more upload: when the product is full, its LAST old picture leaves (the old cover goes last)."""
    ids = _all_ids(client, product_id)
    left = [k for k in ids if k in old]
    if len(ids) >= STORE_MAX and left:
        _take_away(client, product_id, left[-1])


def new_first(client, product_id, old, check=lambda: None):
    """The new pictures to the front (read back), and only then the old ones leave. Videos and links stay."""
    ids = _all_ids(client, product_id)
    new = [k for k in ids if k not in old]
    stills = {k for k, _ in covers_of(client.get_product(product_id))}
    new = [k for k in new if k in stills]
    if len(new) < MIN_COVERS or not set(old) & set(ids):
        return new
    order = new + [k for k in ids if k not in new]
    if ids[:len(new)] != new:
        check()
        shop_plug.do(client, "order_pictures", product_id, order)
        if _all_ids(client, product_id)[:len(new)] != new:
            raise APIError("Kotha cover mundu raaledu; paata photos alage unchanu")
    for cover_id in [k for k in ids if k in old]:
        check()
        _take_away(client, product_id, cover_id)
    return new


def replace(client, product_id, files, db_path=None, now=None, check=lambda: None):
    """The whole new set takes the place of the old pictures. Safe to run again after a crash at any step."""
    day = _day(now)
    ours = {row[1]: row[0] for row in _done_files(db_path, product_id)}
    shas = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files["covers"]]
    there = [k for k, _ in covers_of(client.get_product(product_id))]
    old = [k for k in there if ours.get(k) not in shas]
    ids = []
    for path, sha in zip(files["covers"], shas):
        check()
        if not any(ours.get(k) == sha for k in there):
            make_room(client, product_id, [k for k in old if k not in ids])
        ids.append(_put_cover(client, product_id, path, db_path, day))
    check()
    square = _put_square(client, product_id, files["thumb"], db_path, day)
    if set(ids) - {k for k, _ in covers_of(client.get_product(product_id))}:
        raise APIError("Kotha pictures Store lo confirm kaaledu; paata photos alage unchanu")
    rest = [k for k in old if k not in ids]          # a picture whose answer was lost is ours, not old
    _in_order(client, product_id, ids)
    for cover_id in [k for k in _all_ids(client, product_id) if k in rest]:
        check()
        _take_away(client, product_id, cover_id)
    return ids, square


def _in_order(client, product_id, ids):
    now = _all_ids(client, product_id)
    if now[:len(ids)] != ids:
        shop_plug.do(client, "order_pictures", product_id, ids + [k for k in now if k not in ids])
        if _all_ids(client, product_id)[:len(ids)] != ids:
            raise APIError("Kotha cover mundu raaledu; paata photos alage unchanu")


def _done_files(db_path, product_id):
    with connect(db_path) as conn:
        return conn.execute("SELECT sha,cover_id FROM shop_picture_files WHERE product_id=? AND slot='cover' AND state='done'",
                            (str(product_id),)).fetchall()


def upload(client, product_id, files, db_path=None, now=None, check=lambda: None):
    """The whole set up, each picture once; returns (cover ids in order, square link)."""
    day = _day(now)
    ids = []
    for path in files["covers"]:
        check()
        ids.append(_put_cover(client, product_id, path, db_path, day))
    check()
    return ids, _put_square(client, product_id, files["thumb"], db_path, day)


def our_squares(db_path=None):
    """{(product id, link)} of every square this module made: asked once for a whole look at the shop (Y6-H-1)."""
    with connect(db_path) as conn:
        return set(conn.execute("SELECT product_id,cover_id FROM shop_picture_files WHERE slot='square' AND state='done'"))


def square_is_ours(product, db_path=None, squares=None):
    """True when the square picture on the store is one this module made (whole name, nothing cut)."""
    link = str((product or {}).get("thumbnail_url") or "")
    if not link:
        return False
    if squares is not None:
        return (str(product.get("id")), link) in squares
    import gumroad_autolist as auto
    return bool(auto.one("SELECT 1 FROM shop_picture_files WHERE product_id=? AND slot='square' AND state='done' "
                         "AND cover_id=?", (str(product.get("id")), link), db_path))


# ------------------------------------------------------------------ path A: before a Draft goes live

def _members(pack, products_dir):
    import selltest
    found = []
    for aid in getattr(pack, "bundle_members", ()) or ():
        found += sorted((selltest.products_root(products_dir) / "upload").glob(f"{int(aid)}-*"))[:1]
    return found


def before_publish(client, product_id, pack, db_path=None, products_dir=None, now=None):
    """Cover, previews and square are on the Draft and read back, or APIError: the product stays a Draft."""
    with tempfile.TemporaryDirectory(prefix="chilli-shop-pictures-") as tmp:
        try:
            files = picture_set(pack.pack, pack.name, tmp, db_path, products_dir, pack.aid,
                                _members(pack, products_dir))
        except ValueError:
            raise APIError("Product pictures tayaru kaaledu; Draft ga unchanu, malli try chestanu") from None
        # The normal cover link was added just before this: that cover is not sent a second time.
        linked = bool(getattr(pack, "cover_url", "")) and files["style"] == "own"
        with connect(db_path) as conn:
            ours = conn.execute("SELECT 1 FROM shop_picture_files WHERE product_id=? AND slot='cover'",
                                (product_id,)).fetchone()
        there = covers_of(client.get_product(product_id)) if linked and not ours else []
        if there:
            sha = hashlib.sha256(Path(files["covers"][0]).read_bytes()).hexdigest()
            _note(db_path, product_id, "cover", sha, "done", [], there[0][0], _day(now))
        if files["style"] == "own":
            upload(client, product_id, files, db_path, now)
        else:
            ids, square = replace(client, product_id, files, db_path, now)
            keep_local(pack.pack, files)
            _save_set(db_path, {"id": product_id}, pack.aid, files, "done", _day(now),
                      {"covers": [], "square": "", "files": source_mark(pack.pack)}, {"covers": ids, "square": square}, reported=1)
    seen = client.get_product(product_id)
    count = len(covers_of(seen))
    if count < MIN_COVERS or not seen.get("thumbnail_url"):
        raise APIError(f"Store lo pictures {count}/{MIN_COVERS}"
                       + ("" if seen.get("thumbnail_url") else ", square picture ledu")
                       + "; Draft ga unchanu, malli try chestanu")
    return count


# ------------------------------------------------------------------ path B: the live products

def _is_owner_product(product):
    links = " ".join(str(product.get(k) or "") for k in ("short_url", "url", "custom_permalink", "permalink"))
    return any(re.search(rf"(?:^|[/\s]){code}(?:$|[\s?])", links) for code in OWNER_PRODUCTS)


def home(aid, db_path=None, products_dir=None):
    """(folder, member folders) of a live product's own files: a pack in upload/, a bundle in bundles/, a free
    sample in lead-samples/ (kept there under the PARENT pack's number). (None, ()) when they are not here."""
    import gumroad_bundles
    import gumroad_samples
    import selltest
    root = selltest.products_root(products_dir)

    def one(parent, number):
        found = [p for p in sorted(parent.glob(f"{int(number)}-*")) if p.is_dir() and not p.is_symlink()]
        return found[0] if len(found) == 1 else None
    sample = next((r for r in gumroad_samples.rows(db_path) if r["aid"] == aid), None)
    if sample:
        return one(root / "lead-samples", sample["parent"]), ()
    bundle = next((r for r in gumroad_bundles.rows(db_path) if r["aid"] == aid), None)
    if bundle:
        members = [one(root / "upload", m) for m in bundle["members"]]
        return one(root / "bundles", aid), tuple(m for m in members if m)
    return one(root / "upload", aid), ()


def gap(product, db_path=None, squares=None):
    """0 no picture at all, 1 no square one, 2 too few pictures, 3 the square was cut from the wide cover, 4 the look
    the owner approved is not on it yet, 9 fine."""
    count = len(covers_of(product))
    if not count:
        return 0
    if not product.get("thumbnail_url"):
        return 1
    if count < MIN_COVERS:
        return 2
    if not square_is_ours(product, db_path, squares):
        return 3
    import design_review
    return 4 if design_review.style_state(db_path) == "approved" and not _wearing(product.get("id"), db_path) else 9


def _wearing(product_id, db_path=None):
    import cover_shop
    with connect(db_path) as conn:
        return bool(conn.execute("SELECT 1 FROM shop_picture_sets WHERE product_id=? AND style=? AND state='done'",
                                 (str(product_id), cover_shop.STYLE)).fetchone())


def wears(aid, db_path=None):
    """True when the live product of pack aid shows the look that is in the code now."""
    import cover_shop
    with connect(db_path) as conn:
        return bool(conn.execute("SELECT 1 FROM shop_picture_sets WHERE aid=? AND style=? AND state='done'",
                                 (int(aid), cover_shop.STYLE)).fetchone())


def _reserve(db_path, product, files, day, limit):
    """One place in the shared daily ledger (listing_repairs), or False when today's 3 products are used."""
    import listing_repairs
    pid = str(product["id"])
    expected = {"before": listing_repairs.invariant(product), "fields": {}, "covers": MIN_COVERS, "thumbnail": True}
    key = f"{pid}:pictures:{set_digest(files)}:{day}"
    with listing_repairs.connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        used = listing_repairs.used_products(conn, day)
        if pid not in used and len(used) >= limit:
            return ""
        conn.execute("INSERT OR IGNORE INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)",
                     (key, pid, day, "reserved", json.dumps(expected)))
    return key


def _settle(db_path, key, state):
    """'failed' is a known result (each picture has its own receipt), so it never blocks the other repairs."""
    import listing_repairs
    with listing_repairs.connect(db_path) as conn:
        conn.execute("UPDATE listing_repairs SET state=? WHERE key=?", (state, key))


def _save_set(db_path, product, aid, files, state, day, old, new, note="", reported=0):
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO shop_picture_sets VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (str(product["id"]), aid, files["style"], set_digest(files), state, day,
                      json.dumps(old), json.dumps(new), note, reported))


def refresh(client, product, aid, files, db_path=None, now=None, limit=MAX_A_DAY, mark=""):
    """One live product gets its set. Returns 'done', 'failed' or 'full' (today's ledger is used up)."""
    import listing_repairs
    day, pid = _day(now), str(product["id"])
    key = _reserve(db_path, product, files, day, limit)
    if not key:
        return "full"
    before = client.get_product(pid)
    old = {"covers": covers_of(before), "square": str(before.get("thumbnail_url") or ""), "files": mark}

    def check():
        if not listing_repairs.allowed(db_path):
            raise APIError("Autolist OFF leda robot pause ayyindi")
    try:
        ids, square = _apply(client, before, files, db_path, now, check)
        after = client.get_product(pid)
        if listing_repairs.invariant(after) != listing_repairs.invariant(before) or \
                any(after.get(k) != before.get(k) for k in ("name", "description")):
            raise APIError("Listing pictures kakunda inkedo maarindi; owner chudandi")
        if len(covers_of(after)) < MIN_COVERS or not after.get("thumbnail_url"):
            raise APIError("Pictures Store lo confirm kaaledu")
    except (APIError, OSError, ValueError, KeyError) as exc:
        _settle(db_path, key, "failed")
        _save_set(db_path, product, aid, files, "failed", day, old, {},
                  exc.reason if isinstance(exc, APIError) else type(exc).__name__)
        return "failed"
    _settle(db_path, key, "done")
    _save_set(db_path, product, aid, files, "done", day, old, {"covers": ids, "square": square})
    return "done"


def _apply(client, product, files, db_path, now, check):
    """The new look takes the place of the old pictures. The pack's own pictures only fill what is missing: a product
    that has enough covers gets just the square."""
    if files["style"] != "own":
        return replace(client, str(product["id"]), files, db_path, now, check)
    pid, have = str(product["id"]), covers_of(product)
    day = _day(now)
    ids = []
    paths = files["covers"] if not have else files["covers"][1:]      # its first picture is this same cover
    if len(have) < MIN_COVERS:
        for path in paths:
            if len(covers_of(client.get_product(pid))) >= len(files["covers"]):
                break
            check()
            ids.append(_put_cover(client, pid, path, db_path, day))
    check()
    return ids, _put_square(client, pid, files["thumb"], db_path, day)


def undo(client, product_id, db_path=None, now=None, products_dir=None):
    """Take back the last set of one product. The new look: the pack's own older pictures go up again first, then the
    new ones leave. Our own set: our pictures leave; a square that was there before cannot be sent back by the API, so
    then ours stays (the product never ends without one). True when the store shows the older covers."""
    with connect(db_path) as conn:
        row = conn.execute("SELECT aid,old,new,style FROM shop_picture_sets WHERE product_id=? AND state='done'",
                           (str(product_id),)).fetchone()
    if not row:
        return False
    old, new = json.loads(row[1]), json.loads(row[2])
    if row[3] != "own":
        folder, members = home(row[0], db_path, products_dir)
        if folder is None:
            return False
        name = str(client.get_product(str(product_id)).get("name") or "")
        with tempfile.TemporaryDirectory(prefix="chilli-shop-undo-") as tmp:
            ids, _square = replace(client, str(product_id), own_set(folder, name, tmp, members), db_path, now)
        with connect(db_path) as conn:
            conn.execute("UPDATE shop_picture_sets SET state='undone', reported=0 WHERE product_id=?", (str(product_id),))
        left = {k for k, _ in covers_of(client.get_product(str(product_id)))}
        return set(ids) <= left and not left & set(new.get("covers", []))
    for cover_id in new.get("covers", []):
        shop_plug.do(client, "remove_picture", product_id, cover_id)
    if new.get("square") and not old.get("square"):
        shop_plug.do(client, "remove_square", product_id)
    with connect(db_path) as conn:
        conn.execute("DELETE FROM shop_picture_files WHERE product_id=?", (str(product_id),))
        conn.execute("UPDATE shop_picture_sets SET state='undone', reported=0 WHERE product_id=?", (str(product_id),))
    left = {k for k, _ in covers_of(client.get_product(str(product_id)))}
    return not left & set(new.get("covers", []))


def todo(details, db_path=None, now=None, products_dir=None):
    """[(gap, product, aid)] of the live products that need pictures: today's ledger products first (text, pictures
    and file on one day), then no picture, no square, too few, cut square."""
    import gumroad_retitle
    import listing_repairs
    with listing_repairs.connect(db_path) as conn:
        used = listing_repairs.used_products(conn, _day(now))
    with connect(db_path) as conn:
        undone = {r[0] for r in conn.execute("SELECT product_id FROM shop_picture_sets WHERE state='undone'")}
        marks = {r[0]: json.loads(r[1] or "{}").get("files") for r in conn.execute(
            "SELECT product_id,old FROM shop_picture_sets WHERE state='done' AND style!='own'")}
    rows, squares = [], our_squares(db_path)
    for product in details:
        if product.get("published") not in (True, "true") or product.get("deleted") or _is_owner_product(product):
            continue
        why = gap(product, db_path, squares)
        mark = marks.get(str(product["id"]))
        if (why == 9 and not mark) or str(product["id"]) in undone:
            continue
        aid = gumroad_retitle.matching_aid(product, db_path)
        if why == 9 and aid is not None:                    # the file got a new page: the pictures must show it too
            folder = home(aid, db_path, products_dir)[0]
            why = 5 if folder and source_mark(folder) not in ("", mark) else 9
        if aid is not None and why != 9:
            rows.append((why, product, aid))
    import money_count
    busy = money_count.busiest(db_path, now)                # Y6-G-1: a page without a picture first, then the pages people open most
    return sorted(rows, key=lambda r: (str(r[1]["id"]) not in used, r[0], money_count.turn(r[2], busy), r[2]))


def run(db_path=None, products_dir=None, now=None, client=None, fetch=None):
    """Once per robot run, behind the owner's /autolist switch and the robot pause. Returns the pack numbers done."""
    import gumroad_autolist as auto
    import gumroad_retitle
    import listing_repairs
    import mockups
    if not mockups.available() or not listing_repairs.allowed(db_path):
        return []
    client = client or auto.Client(auto.configured_token())
    details = [auto.read_page(client, str(p["id"])) for p in gumroad_retitle.live_products(client)]
    done, missing, waiting = [], [], []
    _remember(details, db_path, now)
    for why, product, aid in todo(details, db_path, now, products_dir):
        folder, members = home(aid, db_path, products_dir)
        if folder is None:
            missing.append(aid)
            continue
        if why > 3 and older_file(product, folder):
            waiting.append(aid)                           # first the new file (file_upgrade), then its pictures
            continue
        with tempfile.TemporaryDirectory(prefix="chilli-shop-pictures-") as tmp:
            try:
                files = picture_set(folder, str(product.get("name") or ""), tmp, db_path, products_dir, aid, members)
            except ValueError:
                missing.append(aid)
                continue
            if files["style"] == "own" and why > 3:
                missing.append(aid)                       # the new look could not be drawn: its pictures stay
                continue
            result = refresh(client, product, aid, files, db_path, now, mark=source_mark(folder))
            if result == "done":
                keep_local(folder, files)
        if result == "full":
            break
        if result == "done":
            done.append(aid)
        elif not listing_repairs.allowed(db_path):
            break
    after = [auto.read_page(client, str(p["id"])) if done else p for p in details]
    _remember(after, db_path, now, missing, waiting)
    import llm_provider_state
    if fetch or not llm_provider_state.running_tests():      # tests never reach the real shop
        photo_check(after, db_path, now, fetch)
    return done


def _remember(details, db_path, now, missing=(), waiting=()):
    """What the store shows now, for the owner's sheet, the shop page and the daily line."""
    import gumroad_autolist as auto
    import gumroad_retitle
    live = [p for p in details if p.get("published") in (True, "true") and not p.get("deleted")]
    rows, squares = [], our_squares(db_path)
    for p in live:
        aid = None if _is_owner_product(p) else gumroad_retitle.matching_aid(p, db_path)
        if aid is not None:
            rows.append({"aid": aid, "name": str(p.get("name") or ""), "covers": len(covers_of(p)),
                         "square": bool(p.get("thumbnail_url")), "ours": square_is_ours(p, db_path, squares)})
    told = (auto.get("shop_pictures", {}, db_path) or {}).get("older_told")
    auto.put("shop_pictures", {"day": _day(now), "older_told": told, "total": len(live), "none": sum(gap(p, db_path, squares) == 0 for p in live),
                               "square": sum(square_is_ours(p, db_path, squares) for p in live), "missing": list(missing), "older_file": list(waiting),
                               "live": sorted(rows, key=lambda r: r["aid"])}, db_path)


# ------------------------------------------------------------------ the daily look at the public shop

CHECK_KEY = "shop_photo_check"      # {"day", "seen", "none", "square", "few", "names", "told"}


def public_json(link):
    """https://<shop>.gumroad.com/l/<code>.json of a product link, or '' for any other link."""
    found = re.match(r"^(https://[a-z0-9-]+\.gumroad\.com/l/[A-Za-z0-9_-]+)/?(?:\?.*)?$", str(link or ""))
    return found.group(1) + ".json" if found else ""


def photo_check(details, db_path=None, now=None, fetch=None, wait=0.3):
    """Once a day, what a visitor's browser gets for every live product (public JSON, no login, read-only): no
    picture, no square, fewer than 4 pictures, two products with one name. A product the store API also shows with a
    gap is repaired by run(); what the API cannot see becomes one line for the card."""
    import time
    import gumroad_autolist as auto
    import gumroad_retitle
    import public_store
    day, last = _day(now), auto.get(CHECK_KEY, {}, db_path) or {}
    if last.get("day") == day:
        return last
    fetch = fetch or public_store.http_get
    out = {"day": day, "seen": 0, "none": [], "square": [], "few": [], "names": [], "told": last.get("told")}
    names, allowed = {}, {}
    for product in details:
        link = public_json(product.get("short_url") or product.get("url"))
        if not link or product.get("published") not in (True, "true") or product.get("deleted") or _is_owner_product(product):
            continue
        aid = gumroad_retitle.matching_aid(product, db_path)
        host = link.split("/l/")[0]
        if host not in allowed:
            allowed[host] = public_store.allowed_by_robots(link, fetch)
        if aid is None or not allowed[host]:
            continue
        try:
            data = json.loads(fetch(link))
            data = data.get("product") if isinstance(data.get("product"), dict) else data
            covers = [c for c in data["covers"] if isinstance(c, dict)]
            name = str(data["name"]).strip()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue                                       # unreadable today: nothing is claimed about this product
        out["seen"] += 1
        names.setdefault(re.sub(r"\W+", " ", name.lower()).strip(), []).append(aid)
        kind = "none" if not covers else "square" if not data.get("thumbnail_url") else "few" if len(covers) < MIN_COVERS else ""
        if kind:
            out[kind].append(aid)
        if wait:
            time.sleep(wait)
    out["names"] = sorted(sorted(a) for n, a in names.items() if n and len(a) > 1)
    for kind in ("none", "square", "few"):
        out[kind].sort()                                   # the store's own order must not look like a new list
    if out["seen"]:
        auto.put(CHECK_KEY, out, db_path)
    return out


def _check_line(db_path=None):
    """One line when the public shop shows a gap: said once, again only when the list changes."""
    import gumroad_autolist as auto
    info = auto.get(CHECK_KEY, {}, db_path) or {}
    if info.get("told") == _check_mark(info):
        return ""
    short = lambda aids: ", ".join(f"#{a}" for a in aids[:5]) + (f" +{len(aids) - 5}" if len(aids) > 5 else "")  # noqa: E731
    parts = [f"{word}: {short(info[key])}" for key, word in (("none", "shop lo photo ledu"), ("square", "square photo ledu"),
                                                            ("few", "photos takkuva")) if info.get(key)]
    parts += [f"okate peru: {short(pair)}" for pair in (info.get("names") or [])[:2]]
    return "; ".join(parts)


def _check_mark(info):
    return json.dumps([info.get(k) or [] for k in ("none", "square", "few", "names")])


def evening_line(db_path=None, now=None):
    """'Shop photos: #35, #90 sari; inka 8 products ki photo ledu' ('' when nothing new)."""
    import gumroad_autolist as auto
    try:
        with connect(db_path) as conn:
            rows = conn.execute("SELECT aid,state FROM shop_picture_sets WHERE reported=0 ORDER BY aid").fetchall()
    except sqlite3.Error:
        return ""
    info = auto.get("shop_pictures", {}, db_path) or {}
    seen = _check_line(db_path)
    if not rows and not info.get("older_file"):
        return seen
    good = [f"#{a}" for a, s in rows if s == "done"]
    bad = [f"#{a}" for a, s in rows if s == "failed"]
    none = info.get("none")
    old = info.get("older_file") if info.get("older_told") != info.get("older_file") else []
    parts = (["Shop photos pettanu: " + ", ".join(good)] if good else []) + \
        ([f"photo ledu: {none} products (roju {MAX_A_DAY})"] if none else []) + \
        ([f"kotha photos mundu kotha file kosam agayi: #{', #'.join(map(str, old[:6]))}"] if old else []) + \
        (["photo confirm kaaledu, malli try: " + ", ".join(bad)] if bad else []) + ([seen] if seen else [])
    return "; ".join(parts)


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE shop_picture_sets SET reported=1")
    import gumroad_autolist as auto
    check = auto.get(CHECK_KEY, {}, db_path) or {}
    if check:
        auto.put(CHECK_KEY, dict(check, told=_check_mark(check)), db_path)
    info = auto.get("shop_pictures", {}, db_path) or {}
    if info.get("older_file") and info.get("older_told") != info["older_file"]:
        auto.put("shop_pictures", dict(info, older_told=info["older_file"]), db_path)
