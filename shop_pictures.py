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

COVER = (1280, 720)
SQUARE = 1200
MIN_COVERS = 4            # cover + 3 previews at least, read back from the store
MAX_COVERS = 6            # cover + 5 previews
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


def own_set(folder, name, out, members=()):
    """{'style': 'own', 'covers': [paths], 'thumb': path} from the pack's own approved pictures."""
    covers = own_covers(folder, members)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if covers and len(covers) < MIN_COVERS:
        covers = _unique(covers + more_real_pages(folder, out, MIN_COVERS - len(covers), out))
    if len(covers) < MIN_COVERS:
        raise ValueError(f"only {len(covers)} own pictures")
    return {"style": "own", "covers": covers, "thumb": square_from_cover(covers[0], name, out / "square.png")}


def picture_set(folder, name, out, db_path=None, products_dir=None, aid=None, members=()):
    """The set that may go up today; ValueError when it cannot be made (a damaged file, a missing tool ...)."""
    try:
        return own_set(folder, name, out, members)
    except Exception as exc:     # any drawing problem means "no pictures yet", never a stopped robot run
        raise ValueError(f"pictures not made ({type(exc).__name__}: {exc})"[:200]) from exc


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


def upload(client, product_id, files, db_path=None, now=None, check=lambda: None):
    """The whole set up, each picture once; returns (cover ids in order, square link)."""
    day = _day(now)
    ids = []
    for path in files["covers"]:
        check()
        ids.append(_put_cover(client, product_id, path, db_path, day))
    check()
    return ids, _put_square(client, product_id, files["thumb"], db_path, day)


def square_is_ours(product, db_path=None):
    """True when the square picture on the store is one this module made (whole name, nothing cut)."""
    link = str((product or {}).get("thumbnail_url") or "")
    if not link:
        return False
    with connect(db_path) as conn:
        return bool(conn.execute("SELECT 1 FROM shop_picture_files WHERE product_id=? AND slot='square' AND state='done' "
                                 "AND cover_id=?", (str(product.get("id")), link)).fetchone())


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
        upload(client, product_id, files, db_path, now)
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


def gap(product, db_path=None):
    """0 no picture at all, 1 no square one, 2 too few pictures, 3 the square was cut from the wide cover, 9 fine."""
    count = len(covers_of(product))
    if not count:
        return 0
    if not product.get("thumbnail_url"):
        return 1
    if count < MIN_COVERS:
        return 2
    return 9 if square_is_ours(product, db_path) else 3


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


def _save_set(db_path, product, aid, files, state, day, old, new, note=""):
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO shop_picture_sets VALUES (?,?,?,?,?,?,?,?,?,0)",
                     (str(product["id"]), aid, files["style"], set_digest(files), state, day,
                      json.dumps(old), json.dumps(new), note))


def refresh(client, product, aid, files, db_path=None, now=None, limit=MAX_A_DAY):
    """One live product gets its set. Returns 'done', 'failed' or 'full' (today's ledger is used up)."""
    import listing_repairs
    day, pid = _day(now), str(product["id"])
    key = _reserve(db_path, product, files, day, limit)
    if not key:
        return "full"
    before = client.get_product(pid)
    old = {"covers": covers_of(before), "square": str(before.get("thumbnail_url") or "")}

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
    """The pack's own pictures only fill what is missing: a product that has enough covers gets just the square."""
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


def undo(client, product_id, db_path=None, now=None):
    """Take back the last set of one product: our pictures leave; a square that was there before cannot be sent back
    by the API, so then ours stays (the product never ends without one). True when the store shows the old covers."""
    with connect(db_path) as conn:
        row = conn.execute("SELECT aid,old,new FROM shop_picture_sets WHERE product_id=? AND state='done'",
                           (str(product_id),)).fetchone()
    if not row:
        return False
    old, new = json.loads(row[1]), json.loads(row[2])
    for cover_id in new.get("covers", []):
        client._request("DELETE", f"/products/{product_id}/covers/{cover_id}")
    if new.get("square") and not old.get("square"):
        client._request("DELETE", f"/products/{product_id}/thumbnail")
    with connect(db_path) as conn:
        conn.execute("DELETE FROM shop_picture_files WHERE product_id=?", (str(product_id),))
        conn.execute("UPDATE shop_picture_sets SET state='undone', reported=0 WHERE product_id=?", (str(product_id),))
    left = {k for k, _ in covers_of(client.get_product(str(product_id)))}
    return not left & set(new.get("covers", []))


def todo(details, db_path=None, now=None):
    """[(gap, product, aid)] of the live products that need pictures: today's ledger products first (text, pictures
    and file on one day), then no picture, no square, too few, cut square."""
    import gumroad_retitle
    import listing_repairs
    with listing_repairs.connect(db_path) as conn:
        used = listing_repairs.used_products(conn, _day(now))
    with connect(db_path) as conn:
        undone = {r[0] for r in conn.execute("SELECT product_id FROM shop_picture_sets WHERE state='undone'")}
    rows = []
    for product in details:
        if product.get("published") not in (True, "true") or product.get("deleted") or _is_owner_product(product):
            continue
        why = gap(product, db_path)
        if why == 9 or str(product["id"]) in undone:
            continue
        aid = gumroad_retitle.matching_aid(product, db_path)
        if aid is not None:
            rows.append((why, product, aid))
    return sorted(rows, key=lambda r: (str(r[1]["id"]) not in used, r[0], r[2]))


def run(db_path=None, products_dir=None, now=None, client=None):
    """Once per robot run, behind the owner's /autolist switch and the robot pause. Returns the pack numbers done."""
    import gumroad_autolist as auto
    import gumroad_retitle
    import listing_repairs
    import mockups
    if not mockups.available() or not listing_repairs.allowed(db_path):
        return []
    client = client or auto.Client(auto.configured_token())
    details = [client.get_product(str(p["id"])) for p in gumroad_retitle.live_products(client)]
    done, missing = [], []
    for _why, product, aid in todo(details, db_path, now):
        folder, members = home(aid, db_path, products_dir)
        if folder is None:
            missing.append(aid)
            continue
        with tempfile.TemporaryDirectory(prefix="chilli-shop-pictures-") as tmp:
            try:
                files = picture_set(folder, str(product.get("name") or ""), tmp, db_path, products_dir, aid, members)
            except ValueError:
                missing.append(aid)
                continue
            result = refresh(client, product, aid, files, db_path, now)
        if result == "full":
            break
        if result == "done":
            done.append(aid)
        elif not listing_repairs.allowed(db_path):
            break
    after = [client.get_product(str(p["id"])) if done else p for p in details]
    live = [p for p in after if p.get("published") in (True, "true") and not p.get("deleted")]
    auto.put("shop_pictures", {"day": _day(now), "total": len(live), "none": sum(gap(p, db_path) == 0 for p in live),
                               "square": sum(square_is_ours(p, db_path) for p in live), "missing": missing}, db_path)
    return done


def evening_line(db_path=None, now=None):
    """'Shop photos: #35, #90 sari; inka 8 products ki photo ledu' ('' when nothing new)."""
    import gumroad_autolist as auto
    try:
        with connect(db_path) as conn:
            rows = conn.execute("SELECT aid,state FROM shop_picture_sets WHERE reported=0 ORDER BY aid").fetchall()
    except sqlite3.Error:
        return ""
    if not rows:
        return ""
    good = [f"#{a}" for a, s in rows if s == "done"]
    bad = [f"#{a}" for a, s in rows if s == "failed"]
    none = (auto.get("shop_pictures", {}, db_path) or {}).get("none")
    parts = (["Shop photos pettanu: " + ", ".join(good)] if good else []) + \
        ([f"photo ledu: {none} products (roju {MAX_A_DAY})"] if none else []) + \
        (["photo confirm kaaledu, malli try: " + ", ".join(bad)] if bad else [])
    return "; ".join(parts)


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE shop_picture_sets SET reported=1")
