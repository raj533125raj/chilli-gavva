"""CVG-1: three vertical Pin designs per live pack (A / B / C), made from the new covers and previews.

For each live pack whose new design the owner APPROVED (/pics, design_review), this writes into
<pack>/premium/pins/:
  pin-A.png  cover pin     the premium cover + a short buyer headline
  pin-B.png  inside pin    "the real pages inside" preview grid
  pin-C.png  example pin   the sample filled page (it carries its own EXAMPLE stamp)
  pins.json  per Pin: two title options (A/B test), description with the keyword and a call to action,
             alt text, the live store link and the exact text layout (pin_ready re-measures it)
  PINS.txt   a copy-paste sheet for posting by hand
All three are 1000x1500 and pass pin_ready.check_ready_pin (size, safe margin, contrast, no money words,
no brands, real link).

Posting: only inside pinterest_api.run (token + board ID from the environment, Autolist ON, kill switch
off), through the same Client.create_pin, the same pinterest_posts / pinterest_daily tables and the same
5-a-day cap. One Pin per pack per day; title option A first, B the next time.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import pin_ready

FOLDER = "pins"
FILES = ("pin-A.png", "pin-B.png", "pin-C.png")
DESIGNS = ("cover", "inside", "example")


def _images(premium):
    previews = premium / "previews"
    return {"cover": premium / "pin-premium.png", "inside": previews / "1-inside.png",
            "example": previews / "5-example.png"}


CROP = {"inside": 0.50, "example": 0.55}      # previews: the pages sit in the right part of the wide image


def _page_area(design, image, work):
    """The wide preview cut to its page area (taller pictures fill a vertical Pin); the cover as it is."""
    if design not in CROP:
        return image
    from PIL import Image
    with Image.open(image) as im:
        w, h = im.size
        part = im.convert("RGB").crop((int(w * CROP[design]), 0, w, h))
    target = Path(work) / f".{design}-part.png"
    part.save(target)
    return target


def _keyword(title):
    words = re.findall(r"[A-Za-z0-9]+", title.lower())
    stop = {"the", "a", "an", "for", "and", "of", "with", "your", "to", "in", "pack", "kit", "set"}
    kept = [w for w in words if w not in stop]
    return " ".join(kept[-2:]) if len(kept) >= 2 else (kept[0] if kept else "printable planner")


def texts(title, link):
    """The three Pins' words: two title options each (A/B), description with keyword + call to action."""
    short = pin_ready.cut(pin_ready.clean(title), 60) or "Printable pack"
    kw = _keyword(short)
    out = []
    for design, heads, desc, alt in (
            ("cover", (short, f"{short}: ready to print"),
             f"{short}: a printable {kw} you can start using today. Download and print the pages you need.",
             f"Cover of {short}"),
            ("inside", (f"See the pages inside {short}", f"{short}: every page shown"),
             f"Look inside the {kw}: the real pages, as they come in the file. Visit the link to see them all.",
             f"Real inside pages of {short}"),
            ("example", (f"{short}: a filled example page", f"How a {kw} page looks in use"),
             f"An example page of the {kw}, filled in to show the idea. Your copy comes blank. Get it at the link.",
             f"Example filled page of {short}, marked example")):
        out.append({"design": design, "titles": [pin_ready.cut(h, 100) for h in heads],
                    "title": pin_ready.cut(heads[0], 100), "description": pin_ready.cut(desc, 500),
                    "alt": pin_ready.cut(alt, 500), "link": link, "main_keyword": kw})
    return out


def draw(design, headline, image, th):
    """One 1000x1500 Pin on pin_ready's Canvas (so the checker can re-measure every text line)."""
    W, H, S = pin_ready.PIN_W, pin_ready.PIN_H, pin_ready.SAFE
    cv = pin_ready.Canvas(W, H, th["bg"])
    if design == "cover":
        cv.rect((0, 0, W, 400), th["accent"])
        on = pin_ready._mv().contrast_text(th["accent"])
        cv.text("title", headline, S + 40, S + 50, W - 2 * S - 80, "bold", (70, 62, 56, 50, 44), 3, on,
                th["accent"], align="center")
        cv.page(image, (S + 10, 450, W - S - 10, 1310), th["paper"], th["shadow"])
    elif design == "inside":
        y = cv.text("title", headline, S + 30, S + 40, W - 2 * S - 60, "bold", (64, 58, 52, 46, 40), 3,
                    th["ink"], th["bg"], align="center")
        cv.page(image, (S + 10, max(y + 40, 330), W - S - 10, 1310), th["paper"], th["shadow"])
    else:
        cv.rect((0, H - 520, W, H), th["accent"])
        cv.page(image, (S + 40, S + 20, W - S - 40, 1030), th["paper"], th["shadow"])
        on = pin_ready._mv().contrast_text(th["accent"])
        cv.text("title", headline, S + 40, 1080, W - 2 * S - 80, "bold", (58, 52, 46, 40), 3, on,
                th["accent"], align="center")
    if design == "example":                                     # the footer sits on the accent band
        cv.text("footer", "Digital download - personal use", S + 20, H - S - 46, W - 2 * S - 40, "semibold",
                (28, 26, 24), 1, pin_ready._mv().contrast_text(th["accent"]), th["accent"], align="center")
    else:
        pin_ready._footer(cv, th)
    return cv


def write(folder, title, link, now=None):
    """Make the three Pins of one pack folder (its premium/ set must exist). Returns pins.json data."""
    folder = Path(folder)
    premium = folder / "premium"
    images = _images(premium)
    missing = [p.name for p in images.values() if not p.is_file()]
    if missing:
        raise FileNotFoundError("new covers/previews missing: " + ", ".join(missing))
    th = pin_ready._theme(premium) if list(premium.glob("cover*.png")) else pin_ready._theme(folder)
    out = premium / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    pins = []
    for name, meta in zip(FILES, texts(title, link)):
        part = _page_area(meta["design"], images[meta["design"]], out)
        cv = draw(meta["design"], meta["titles"][0], part, th)
        if part != images[meta["design"]]:
            part.unlink()
        cv.image.save(out / name, "PNG", optimize=True)
        pins.append(dict(meta, file=name, board=meta.get("board") or "Printable planners",
                         width=pin_ready.PIN_W, height=pin_ready.PIN_H, layout=cv.blocks))
    problems = [p for i, pin in enumerate(pins, 1)
                for p in pin_ready.check_ready_pin(pin, out / pin["file"], label=f"Pin {FILES[i - 1][4]}")]
    data = {"pack": folder.name, "made_at": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds"),
            "pins": pins, "check": {"ok": not problems, "problems": problems}}
    (out / "pins.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    sheet = [f"Pinterest Pins (A/B/C): {folder.name}", "Token + Board ID + Autolist ON unte robot post chestundi; "
             "lekapothe chethiga post cheyochu.", ""]
    for pin in pins:
        sheet += [f"== {pin['file']} ({pin['design']}) ==", f"Title A: {pin['titles'][0]}", f"Title B: {pin['titles'][1]}",
                  f"Description: {pin['description']}", f"Link: {pin['link']}", f"Alt text: {pin['alt']}", ""]
    (out / "PINS.txt").write_text("\n".join(sheet), encoding="utf-8")
    return data


# ------------------------------------------------------------------ live packs

def _approved(db_path=None):
    """[(aid, url, folder)] live packs whose new design the owner approved (or that was applied)."""
    import design_review
    out = []
    for aid, _pid, url in design_review.live_packs(db_path):
        item = design_review.review(aid, db_path)
        if item and item.get("state") in ("approved", "applied") and item.get("folder"):
            out.append((aid, url, Path(item["folder"])))
    return out


def prepare(db_path=None, now=None):
    """Make the Pins of every approved live pack that has none yet. Returns [(aid, ok)]."""
    import gumroad_autolist as auto
    done = []
    for aid, url, folder in _approved(db_path):
        if (folder / "premium" / FOLDER / "pins.json").is_file():
            continue
        title = (auto.records(db_path).get(aid) or {}).get("title") or folder.name
        try:
            data = write(folder, title, url, now)
            done.append((aid, data["check"]["ok"]))
        except (OSError, ValueError):
            done.append((aid, False))
    return done


def post_ready(db_path, client, now=None, limit=5):
    """Called from pinterest_api.run only (token + board present, Autolist ON): one checked Pin per pack
    per day, sharing pinterest_posts / pinterest_daily and the 5-a-day cap. Returns the new pin ids."""
    import gumroad_autolist as auto
    day = auto.local_day(now)
    posted = []
    with auto.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_posts (asset_key TEXT PRIMARY KEY, day TEXT, state TEXT, pin_id TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))')
    for aid, url, folder in _approved(db_path):
        if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):
            break
        out = folder / "premium" / FOLDER
        try:
            data = json.loads((out / "pins.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        with auto.connect(db_path) as conn:
            done = {r[0] for r in conn.execute("SELECT asset_key FROM pinterest_posts WHERE state IN ('posted','working','uncertain')")}
            today = {r[0] for r in conn.execute("SELECT asset_key FROM pinterest_daily WHERE day=?", (day,))}
        if any(k.startswith(f"cvg:{aid}:") for k in today):
            continue                                            # one Pin per pack per day
        choice = None
        for option in (0, 1):                                   # title A for all three first, then B
            for pin in data.get("pins") or []:
                key = f"cvg:{aid}:{pin.get('file')}:{option}"
                if key not in done:
                    choice = (key, dict(pin, title=(pin.get("titles") or [pin.get("title")])[option]))
                    break
            if choice:
                break
        if choice is None:
            continue
        key, pin = choice
        image = out / str(pin.get("file"))
        if pin.get("link") != url or pin_ready.check_ready_pin(pin, image):
            continue
        with auto.connect(db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT COUNT(*) FROM pinterest_daily WHERE day=?", (day,)).fetchone()[0] >= limit:
                break
            conn.execute("INSERT INTO pinterest_daily VALUES(?,?)", (day, key))
            conn.execute("INSERT OR REPLACE INTO pinterest_posts VALUES(?,?,'working',NULL)", (key, day))
        try:
            pin_id = client.create_pin(pin["title"], pin["description"], url, image)
        except Exception as exc:                                # APIError: failed, no retry of an ambiguous POST
            with auto.connect(db_path) as conn:
                conn.execute("UPDATE pinterest_posts SET state=? WHERE asset_key=?",
                             ("failed" if getattr(exc, "status", None) else "uncertain", key))
            break
        with auto.connect(db_path) as conn:
            conn.execute("UPDATE pinterest_posts SET state='posted', pin_id=? WHERE asset_key=?", (pin_id, key))
            auto.notice(conn, "pin:" + pin_id, f"Pinterest Pin pettanu ✅ Pack #{aid} ({pin['design']})\n"
                        f"https://www.pinterest.com/pin/{pin_id}/\nNext: /today")
        posted.append(pin_id)
    return posted

