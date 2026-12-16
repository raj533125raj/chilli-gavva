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
STATES = ("pending", "approved", "rejected", "applied", "failed")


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
            for folder in sorted(parent.iterdir()):
                if folder.is_dir() and folder.name != "upload" and pattern.match(folder.name):
                    return folder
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
    import premium_covers
    import sell_previews
    prem = Path(folder) / "premium"
    out = [prem / premium_covers.FILES["cover"]] + [prem / "previews" / n for n in sell_previews.NAMES]
    out.append(prem / premium_covers.FILES["thumb"])
    return [str(p) for p in out if p.is_file()]


def _draw(folder, tmp):
    """Draw the candidates for one pack; returns the premium folder (inside the pack folder)."""
    import premium_covers
    import sell_previews
    source = Path(folder)
    if (source / "product.zip").is_file() and not any(source.glob("*.pdf")):
        import tg_pictures
        unpacked = tg_pictures.find_product(int(source.name.split("-")[0]),
                                            {"products_dir": str(source.parent.parent)}, tmp)
        source = Path(unpacked) if unpacked else source
    out = Path(folder) / "premium"
    premium_covers.write_set(source, out)
    sell_previews.write(source, out / "previews")
    return out


def prepare(db_path=None, products_dir=None, now=None, limit=MAX_NEW_PER_DAY):
    """Draw candidates for live packs that have no open review yet. Returns the new pending aids."""
    import shutil
    import tempfile
    import mockups
    if not mockups.available():
        return []
    day = _day(now)
    with connect(db_path) as conn:
        made_today = conn.execute("SELECT COUNT(*) FROM design_reviews WHERE substr(created,1,10)=?",
                                  (day,)).fetchone()[0]
        open_aids = {r[0] for r in conn.execute(
            "SELECT aid FROM design_reviews WHERE state IN ('pending','approved')")}
    room = max(0, limit - made_today)
    new = []
    for aid, product_id, url in live_packs(db_path):
        if len(new) >= room:
            break
        if aid in open_aids:
            continue
        folder = pack_folder(aid, products_dir)
        if folder is None:
            continue
        tmp = tempfile.mkdtemp(prefix="chilli-design-review-")
        try:
            _draw(folder, tmp)
        except Exception as exc:
            print(f"Design review: pack #{aid} skipped ({type(exc).__name__})")
            continue
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        after = after_images(folder)
        if len(after) < 3:
            continue
        digest = _digest(after)
        with connect(db_path) as conn:
            seen = conn.execute("SELECT state FROM design_reviews WHERE aid=? AND digest=?", (aid, digest)).fetchone()
            if seen:            # the same designs were already decided (a Reject is never asked again)
                continue
            conn.execute("INSERT INTO design_reviews (aid, product_id, url, digest, folder, state, created) "
                         "VALUES (?,?,?,?,?,'pending',?)", (aid, product_id, url, digest, str(folder),
                                                            day + _now(now).strftime("T%H:%M:%S")))
        new.append(aid)
    return new


def queue(aid, product_id, url, folder, db_path=None, now=None):
    """B12-A: a sell-test Change asks for new designs of ONE live pack now (outside the nightly 3 new).
    Same review as prepare(): drawn into <pack>/premium/, then 'pending' until the owner's /pics Approve.
    True when designs of pack aid wait for the owner (new or already waiting)."""
    import shutil
    import tempfile
    import mockups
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
        covers = [p for p in images if not p.endswith("thumb-premium.png")]
        thumb = next((p for p in images if p.endswith("thumb-premium.png")), None)
        try:
            before = client.get_product(product_id)
            for path in covers:
                if not _allowed(db_path):
                    raise gumroad_api.APIError("owner switch off")
                client.upload_image(product_id, path)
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
    items = pending(db_path)
    if not items:
        return None
    seen = _seen(db_path)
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
