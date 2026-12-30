"""CVD-1: the owner sees new designs FIRST; nothing changes on Gumroad until Approve.

Flow for each LIVE pack (a robot listing with a Gumroad product id):
  1. prepare()      draws the candidate images (premium cover / thumbnail / pin, CVB-1, and the five
                    previews, CVC-1) into <pack>/premium/ and records a 'pending' review. Max 3 new a day.
  2. evening_line() "3 kotha designs ready — /pics 12" (the first pending pack).
  3. /pics 12       (tg_pics) sends a BEFORE album (today's cover + previews) and an AFTER album, then
                    Approve / Reject buttons. Owner chat only.
  4. Approve        marks the review 'approved'. Reject marks it 'rejected' (never shown again for the same
                    designs).
  5. apply_approved() (the Gumroad run calls it) uploads ONLY the approved cover + previews and the
                    thumbnail to the SAME product: never the name, description, price, file or link. At most
                    3 products a day, behind the owner's /autolist switch and the robot pause. The product
                    link is read before and after: when anything but the images changed, it stops and
                    reports. Every action is one evening line.

T3 (Dec 2026): the owner says yes to the LOOK, not to every product. prepare() makes ONE sheet with every live
product before | after (packs, bundles, free samples). "/pics sheet approve" = every product and every new pack gets
the new look by itself, 3 a day (shop_pictures.run); "/pics sheet reject" keeps today's pictures. Only a new
cover_shop.STYLE asks again. Steps 3-5 above stay for a sell test's own Change (queue) and for older rows.

No network in tests: the Gumroad client is passed in (fake API).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MAX_NEW_PER_DAY = 3
MAX_APPLY_PER_DAY = 3
STATES = ("pending", "approved", "rejected", "applied", "failed", "replaced")
STYLE_KEY = "shop_style"          # {"version", "state": waiting|approved|rejected, "day", "products"}
OLD_PREVIEWS = ("1-inside.png", "2-how.png", "3-who.png", "4-formats.png", "5-example.png")


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS design_reviews (aid INTEGER NOT NULL, product_id TEXT, url TEXT, "
                 "digest TEXT NOT NULL, folder TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL, "
                 "decided TEXT, applied_day TEXT, note TEXT, reported INTEGER NOT NULL DEFAULT 0, "
                 "PRIMARY KEY (aid, digest))")
    return conn


def _now(now=None):
    return now or dt.datetime.now(dt.timezone.utc)


def _day(now=None):
    try:
        import gumroad_autolist
        return gumroad_autolist.local_day(_now(now))
    except Exception:
        return _now(now).date().isoformat()


def live_packs(db_path=None):
    """[(aid, product_id, url)] of the robot's live Gumroad listings."""
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        rows = conn.execute("SELECT aid, product_id, url FROM gumroad_attempts WHERE state='listed' "
                            "AND product_id IS NOT NULL AND product_id != '' ORDER BY aid").fetchall()
    return [(int(a), str(p), str(u or "")) for a, p, u in rows]


def pack_folder(aid, products_dir=None):
    """The pack's own folder on disk (the upload pack folder or the built folder); candidates live here."""
    import re
    import product_builder
    base = Path(products_dir or os.environ.get("CHILLI_PRODUCTS_DIR") or product_builder.PRODUCTS_DIR)
    pattern = re.compile(rf"^{int(aid)}(?:-.*)?$")
    for parent in (base / "upload", base):
        if parent.is_dir():
            # Names first: asking the disk about each of 200 folders for each of 200 packs took seconds.
            for name in sorted(name for name in os.listdir(parent) if pattern.match(name)):
                if (parent / name).is_dir():
                    return parent / name
    return None


def _digest(paths):
    h = hashlib.sha256()
    for path in sorted(paths):
        h.update(Path(path).name.encode())
        h.update(Path(path).read_bytes())
    return h.hexdigest()[:16]


def before_images(folder):
    """Today's live images of the pack (cover + previews), as built."""
    folder = Path(folder)
    out = [folder / "cover.png"] + sorted(folder.glob("preview-*.png"))
    return [str(p) for p in out if p.is_file()]


def after_images(folder):
    """The candidate images, in the order the buyer would see them."""
    import cover_shop
    prem = Path(folder) / "premium"
    new = [prem / "previews" / n for n in cover_shop.NAMES]
    if not any(p.is_file() for p in new):
        new = [prem / "previews" / n for n in OLD_PREVIEWS]     # designs the owner saw before the new look
    out = [prem / cover_shop.FILES["cover"]] + new + [prem / cover_shop.FILES["thumb"]]
    return [str(p) for p in out if p.is_file()]


def _draw(folder, tmp):
    """Draw the candidates for one pack; returns the premium folder (inside the pack folder)."""
    import shutil
    import cover_shop
    made = Path(tmp) / "new-look"
    cover_shop.write(folder, made)
    out = Path(folder) / "premium"
    for name in OLD_PREVIEWS:
        (out / "previews" / name).unlink(missing_ok=True)       # our own older drawings of this pack
    shutil.copytree(made, out, dirs_exist_ok=True)
    return out


# ---- T3: ONE yes for the look of the whole shop -------------------------------------------------------------

def style_state(db_path=None):
    """'' (not asked yet), 'waiting', 'approved' or 'rejected' for the look that is in the code now."""
    import cover_shop
    import gumroad_autolist as auto
    row = auto.get(STYLE_KEY, {}, db_path) or {}
    return str(row.get("state") or "") if row.get("version") == cover_shop.STYLE else ""


def _style_file(products_dir=None):
    import cover_shop
    import selltest
    return selltest.products_root(products_dir or os.environ.get("CHILLI_PRODUCTS_DIR")) / "shop-style" / f"{cover_shop.STYLE}.png"


def style_sheet(db_path=None, products_dir=None):
    """(sheet picture, [pack numbers on it], [live products whose files are not here]). Every live product: packs,
    bundles, free samples. BEFORE is what the store showed at the last look (shop_pictures.run)."""
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    import cover_shop
    import gumroad_autolist as auto
    import shop_pictures
    products_dir = products_dir or os.environ.get("CHILLI_PRODUCTS_DIR")
    live = (auto.get("shop_pictures", {}, db_path) or {}).get("live") or []

    def one(item):
        folder, members = shop_pictures.home(item["aid"], db_path, products_dir)
        if folder is None:
            return None
        with tempfile.TemporaryDirectory(prefix="chilli-shop-style-") as tmp:
            try:
                before = None
                if item["covers"] or item["square"]:
                    own = shop_pictures.own_covers(folder, members)
                    before = _picture(own[0]) if own else None
                    if before is not None and item["ours"]:
                        before = _picture(shop_pictures.square_from_cover(own[0], item["name"], Path(tmp) / "own.png"))
                product = cover_shop.read(folder, item["name"], members, shop_pictures.is_sample(item["aid"], item["name"], db_path), tmp)
                return product["title"], before, cover_shop.square(product).done()
            except Exception as exc:
                print(f"Shop look: pack #{item['aid']} skipped ({type(exc).__name__})")
                return None
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(one, live))
    good = [(item["aid"], row) for item, row in zip(live, rows) if row]
    missing = [item["aid"] for item, row in zip(live, rows) if not row]
    if not good:
        return None, [], missing
    path = _style_file(products_dir)
    return cover_shop.save(cover_shop.pairs_view([row for _, row in good]), path), [a for a, _ in good], missing


def _picture(path):
    from PIL import Image
    with Image.open(path) as image:
        return image.convert("RGB")


def decide_style(approve, db_path=None, now=None):
    """The owner's yes / no to the whole look. Returns the new state, or None when no sheet was shown yet."""
    import gumroad_autolist as auto
    if not style_state(db_path):
        return None
    row = dict(auto.get(STYLE_KEY, {}, db_path), state="approved" if approve else "rejected", day=_day(now))
    auto.put(STYLE_KEY, row, db_path)
    if approve:                    # the new look brings its own pictures: an older yes is not uploaded first
        with connect(db_path) as conn:
            conn.execute("UPDATE design_reviews SET state='replaced' WHERE state IN ('pending','approved')")
    return row["state"]


def new_look(aid, db_path=None):
    """True when the owner said yes to the pictures in <pack>/premium/ (this pack's own yes, or the whole look)."""
    import shop_pictures
    item = review(aid, db_path)
    if item and item["state"] in ("approved", "applied"):
        return True
    return style_state(db_path) == "approved" and shop_pictures.wears(aid, db_path)


def prepare(db_path=None, products_dir=None, now=None):
    """ONE sheet for the whole shop, once per look (cover_shop.STYLE). Returns the pack numbers on a new sheet.
    It waits until shop_pictures.run has read the store, so that BEFORE is the truth."""
    import cover_shop
    import gumroad_autolist as auto
    import mockups
    if not mockups.available() or style_state(db_path):
        return []
    path, aids, missing = style_sheet(db_path, products_dir)
    if not path:
        return []
    auto.put(STYLE_KEY, {"version": cover_shop.STYLE, "state": "waiting", "day": _day(now), "products": aids,
                         "missing": missing}, db_path)
    with connect(db_path) as conn:       # one question for the shop: the old questions per product leave
        conn.execute("UPDATE design_reviews SET state='replaced' WHERE state='pending'")
    return aids


def queue(aid, product_id, url, folder, db_path=None, now=None):
    """B12-A: a sell-test Change asks for new designs of ONE live pack now (outside the nightly 3 new).
    Same review as prepare(): drawn into <pack>/premium/, then 'pending' until the owner's /pics Approve.
    True when designs of pack aid wait for the owner (new or already waiting)."""
    import shutil
    import tempfile
    import mockups
    if style_state(db_path) in ("approved", "rejected"):
        return False               # the owner already decided the look; the shop job brings it by itself
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM design_reviews WHERE aid=? AND state IN ('pending','approved')",
                        (int(aid),)).fetchone():
            return True
    if not mockups.available():
        return False
    tmp = tempfile.mkdtemp(prefix="chilli-design-review-")
    try:
        _draw(folder, tmp)
    except Exception as exc:
        print(f"Design review: pack #{aid} skipped ({type(exc).__name__})")
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    after = after_images(folder)
    if len(after) < 3:
        return False
    digest = _digest(after)
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM design_reviews WHERE aid=? AND digest=?", (int(aid), digest)).fetchone():
            return False          # the same designs were already decided (a Reject is never asked again)
        conn.execute("INSERT INTO design_reviews (aid, product_id, url, digest, folder, state, created) "
                     "VALUES (?,?,?,?,?,'pending',?)", (int(aid), str(product_id), url, digest, str(folder),
                                                        _day(now) + _now(now).strftime("T%H:%M:%S")))
    return True


def pending(db_path=None):
    with connect(db_path) as conn:
        rows = conn.execute("SELECT aid, folder, digest FROM design_reviews WHERE state='pending' ORDER BY aid").fetchall()
    return [{"aid": r[0], "folder": r[1], "digest": r[2]} for r in rows]


def review(aid, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT aid, product_id, url, digest, folder, state FROM design_reviews WHERE aid=? "
                           "ORDER BY created DESC LIMIT 1", (int(aid),)).fetchone()
    if not row:
        return None
    item = dict(zip(("aid", "product_id", "url", "digest", "folder", "state"), row))
    item["folder"] = _folder(item["aid"], item["folder"])
    return item


def _folder(aid, folder):
    """The stored candidate folder, or the pack's folder found again (the cloud unpacks to a new place)."""
    if folder and Path(folder).is_dir():
        return str(folder)
    found = pack_folder(aid)
    return str(found) if found else str(folder or "")


def decide(aid, approve, db_path=None, now=None):
    """Owner's Approve / Reject of pack aid's pending designs. Returns the new state or None."""
    item = review(aid, db_path)
    if not item or item["state"] != "pending":
        return None
    if approve and _digest(after_images(_folder(aid, item["folder"]))) != item["digest"]:
        return "changed"           # the files changed after the owner saw them: show them again first
    state = "approved" if approve else "rejected"
    with connect(db_path) as conn:
        conn.execute("UPDATE design_reviews SET state=?, decided=? WHERE aid=? AND digest=?",
                     (state, _now(now).isoformat(), int(aid), item["digest"]))
    return state


def evening_line(db_path=None, now=None):
    """'3 kotha designs ready — /pics 12' and the last day's applied / failed updates; '' when nothing."""
    try:
        items = pending(db_path)
        with connect(db_path) as conn:
            done = conn.execute("SELECT aid, state FROM design_reviews WHERE state IN ('applied','failed') "
                                "AND reported=0 ORDER BY aid").fetchall()
    except sqlite3.Error:
        return ""
    parts = []
    if style_state(db_path) == "waiting":
        parts.append("Shop kotha look ready — /pics sheet")
    if items:
        parts.append(f"{len(items)} kotha designs ready — /pics {items[0]['aid']}")
    applied = [str(a) for a, s in done if s == "applied"]
    failed = [str(a) for a, s in done if s == "failed"]
    if applied:
        parts.append("Gumroad lo kotha photos: #" + ", #".join(applied))
    if failed:
        parts.append("photos update aagindi: #" + ", #".join(failed))
    return "; ".join(parts)


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE design_reviews SET reported=1 WHERE state IN ('applied','failed')")


def _allowed(db_path):
    import gumroad_autolist as auto
    import guardrails
    return auto.enabled(db_path) and guardrails.automation_allowed(db_path) and not guardrails.is_killed()


def _keep(product):
    """What must NOT change when only images are updated."""
    return {k: product.get(k) for k in ("id", "name", "description", "price", "short_url", "custom_permalink",
                                        "published")}


def apply_approved(db_path=None, client=None, now=None, limit=MAX_APPLY_PER_DAY):
    """Upload approved images to the same Gumroad product (covers + thumbnail only). Returns applied aids."""
    import gumroad_api
    if client is None:
        import gumroad_autolist as auto
        if not auto.configured_token():
            return []
        client = auto.Client(auto.configured_token())
    if not _allowed(db_path):
        return []
    day = _day(now)
    import listing_repairs
    with connect(db_path) as conn:
        # B12-A: one shared ledger: store changes by the repair / retitle / sell-test jobs count here too.
        used_ids = listing_repairs.used_products(conn, day)
        used = len(used_ids)
        todo = conn.execute("SELECT aid, product_id, url, digest, folder FROM design_reviews WHERE state='approved' "
                            "ORDER BY decided, aid").fetchall()
    done = []
    for aid, product_id, url, digest, folder in todo:
        if not _allowed(db_path):
            break
        if str(product_id) not in used_ids and used >= limit:
            continue              # waits for tomorrow; a product already changed today may still get its images
        images = after_images(_folder(aid, folder))
        if _digest(images) != digest:
            _finish(db_path, aid, digest, "failed", day, "files changed after approve")
            used_ids.add(str(product_id)); used = len(used_ids)
            continue
        import shop_pictures
        covers = [p for p in images if not p.endswith("thumb-premium.png")]
        thumb = next((p for p in images if p.endswith("thumb-premium.png")), None)
        try:
            before = client.get_product(product_id)
            old = [k for k, _ in shop_pictures.covers_of(before)]
            for path in covers:
                if not _allowed(db_path):
                    raise gumroad_api.APIError("owner switch off")
                shop_pictures.make_room(client, product_id, old)
                client.upload_image(product_id, path)
            shop_pictures.new_first(client, product_id, old)      # the new cover leads; the old ones leave after it
            if thumb:
                client.upload_image(product_id, thumb, thumbnail=True)
            after = client.get_product(product_id)
            if _keep(after) != _keep(before) or (url and after.get("short_url") and after.get("short_url") != url):
                _finish(db_path, aid, digest, "failed", day, "listing changed beyond images")
            else:
                _finish(db_path, aid, digest, "applied", day, f"{len(covers)} images + thumbnail")
                done.append(aid)
        except (gumroad_api.APIError, OSError, ValueError, KeyError) as exc:
            _finish(db_path, aid, digest, "failed", day, type(exc).__name__)
        used_ids.add(str(product_id)); used = len(used_ids)
    return done


def _finish(db_path, aid, digest, state, day, note):
    with connect(db_path) as conn:
        conn.execute("UPDATE design_reviews SET state=?, applied_day=?, note=?, reported=0 WHERE aid=? AND digest=?",
                     (state, day, note, int(aid), digest))


# P2-G-1: every waiting design as ONE album in the morning card, once per design; one reminder after 7 days.
ALBUM_KEY = "pics_album_seen"     # {"<aid>:<digest>": {"shown": day, "reminded": bool}}
REMIND_DAYS = 7
ALBUM_MAX = 10                     # a Telegram album holds at most 10 pictures


def _seen(db_path=None):
    import gumroad_autolist as auto
    value = auto.get(ALBUM_KEY, {}, db_path) or {}
    return value if isinstance(value, dict) else {}


def _days_since(day, now=None):
    try:
        return (dt.date.fromisoformat(_day(now)) - dt.date.fromisoformat(str(day)[:10])).days
    except ValueError:
        return 0


def morning_album(db_path=None, now=None):
    """The morning card's /pics part: {'paths', 'caption', 'keyboard', 'keys', 'kind'} or None.
    'new'      every waiting design the owner was not shown yet, ONE album (new cover of each), once;
    'reminder' designs shown 7+ days ago and still waiting: ONE text reminder, once, never again after it.
    Buttons: Approve all + Approve / Reject per design (the existing /pics commands)."""
    seen = _seen(db_path)
    sheet = _style_album(seen, db_path, now)
    if sheet:
        return sheet
    items = pending(db_path)
    if not items:
        return None
    fresh, late = [], []
    for item in items:
        key = f"{item['aid']}:{item['digest']}"
        mark = seen.get(key)
        if mark is None:
            fresh.append(item)
        elif not mark.get("reminded") and _days_since(mark.get("shown"), now) >= REMIND_DAYS:
            late.append(item)
    chosen, kind = (fresh, "new") if fresh else (late, "reminder") if late else ([], "")
    if not chosen:
        return None
    paths = []
    for item in chosen:
        try:
            after = after_images(_folder(item["aid"], item["folder"]))
        except (OSError, ValueError, ImportError):
            after = []
        if after:
            paths.append(str(after[0]))      # the new cover: one picture per design
    if kind == "new" and not paths:
        return None
    aids = [f"#{i['aid']}" for i in chosen]
    waiting = len(items)
    head = (f"{len(chosen)} kotha designs (covers): {', '.join(aids[:8])}" if kind == "new"
            else f"Reminder (7 rojulu): {len(chosen)} designs inka waiting: {', '.join(aids[:8])}")
    caption = "\n".join([head, "Approve ayithe Gumroad lo photos matrame marustayi (link, price same; roju max "
                         f"{MAX_APPLY_PER_DAY}).", f"Next: Approve all leda okkokkati — /pics N tho before | after chudandi."])
    keyboard = [[f"/pics approve all {waiting}"]] + [[f"/pics approve {i['aid']}", f"/pics reject {i['aid']}"]
                                                     for i in chosen[:ALBUM_MAX]]
    return {"kind": kind, "paths": paths[:ALBUM_MAX] if kind == "new" else [], "caption": caption,
            "keyboard": keyboard, "keys": [f"{i['aid']}:{i['digest']}" for i in chosen]}


def style_caption(count):
    return (f"Shop kotha look: {count} products, okko daniki BEFORE | AFTER.\n"
            f"Approve ayithe anni products ki, kotha packs ki ide look vastundi (roju max {MAX_APPLY_PER_DAY}).\n"
            "Name, price, link, file emi maaravu.\n"
            "Reject ayithe ippati photos ne untayi.\n"
            "Next: Approve leda Reject nokkandi.")


STYLE_BUTTONS = [["/pics sheet approve", "/pics sheet reject"]]


def _style_album(seen, db_path=None, now=None):
    """The one sheet for the morning card: once, then one text reminder after 7 days."""
    import cover_shop
    import gumroad_autolist as auto
    if style_state(db_path) != "waiting":
        return None
    key = f"style:{cover_shop.STYLE}"
    mark = seen.get(key)
    count = len(auto.get(STYLE_KEY, {}, db_path).get("products") or [])
    if mark is None:
        path = _style_file()
        if not path.is_file():
            path = style_sheet(db_path)[0]
        return path and {"kind": "new", "paths": [str(path)], "caption": style_caption(count),
                         "keyboard": STYLE_BUTTONS, "keys": [key]}
    if not mark.get("reminded") and _days_since(mark.get("shown"), now) >= REMIND_DAYS:
        return {"kind": "reminder", "paths": [], "caption": "Reminder (7 rojulu): shop kotha look inka waiting; ippati "
                "photos ne unnayi.\nNext: /pics sheet tho picture chusi Approve leda Reject nokkandi.",
                "keyboard": STYLE_BUTTONS, "keys": [key]}
    return None


def mark_album_sent(album, db_path=None, now=None):
    """Call only after the album / reminder really reached the owner."""
    import gumroad_autolist as auto
    if not album:
        return
    seen = _seen(db_path)
    for key in album["keys"]:
        if album["kind"] == "new":
            seen[key] = {"shown": _day(now), "reminded": False}
        else:
            seen.setdefault(key, {"shown": _day(now)})["reminded"] = True
    auto.put(ALBUM_KEY, seen, db_path)
