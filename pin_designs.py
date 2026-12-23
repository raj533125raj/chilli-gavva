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


COWORK_FILE = Path(__file__).resolve().parent / "pin_texts.json"


def _pin_text_ok(text):
    return bool(text) and not pin_ready.check_money_text(text) and not pin_ready.BRAND_CHECK.search(text)


def cowork_texts(link, facts):
    """CUH-1: the Cowork pin titles / descriptions for this product (pin_texts.json, keyed by store link code)
    that pass the Cowork gate, the claim check against the pack's REAL files and the Pin text rules.
    {'titles': [...], 'descriptions': [...]} ({} when none fit)."""
    import cowork_gate
    match = re.search(r"/l/([A-Za-z0-9_-]+)", str(link or ""))
    try:
        data = json.loads(COWORK_FILE.read_text(encoding="utf-8")) if match else {}
    except (OSError, ValueError):
        data = {}
    raw = data.get(match.group(1), {}) if match else {}
    if not raw or facts is None:
        return {}
    keep = lambda t: cowork_gate.clean(t, facts) == (t, []) and _pin_text_ok(t)  # noqa: E731
    out = {"titles": [t for t in raw.get("titles", []) if keep(t) and not cowork_gate.title_problems(t)][:4],
           "descriptions": [d for d in raw.get("descriptions", []) if keep(d)][:2]}
    return out if out["titles"] or out["descriptions"] else {}


def texts(title, link, cowork=None, printable=True, filled=True):
    """The three Pins' words: two title options each (A/B), description with keyword + call to action.
    Checked Cowork titles / descriptions (cowork_texts) replace the cover and inside Pins' words."""
    short = pin_ready.cut(pin_ready.clean(title), 60) or "Printable pack"
    kw = _keyword(short)
    out = []
    cowork = cowork or {}
    titles, descriptions = list(cowork.get("titles") or []), list(cowork.get("descriptions") or [])
    for design, heads, desc, alt in (
            ("cover", (short, f"{short}: ready to print" if printable else f"{short}: ready to fill in"),
             f"{short}: a printable {kw} you can start using today. Download and print the pages you need." if printable else
             f"{short}: a ready-made {kw} you can start using today. Download the files and fill in your own copy.",
             f"Cover of {short}"),
            ("inside", (f"See the pages inside {short}", f"{short}: every page shown"),
             f"Look inside the {kw}: the real pages, as they come in the file. Visit the link to see them all.",
             f"Real inside pages of {short}"),
            ("example", (f"{short}: a filled example page", f"How a {kw} page looks in use"),
             f"An example page of the {kw}, filled in to show the idea. Your copy comes blank. Get it at the link.",
             f"Example filled page of {short}, marked example") if filled else
            ("example", (f"{short}: a real page, close up", f"A close look at the {kw}"),
             f"One real page of the {kw}, close up, as it comes in the file. Visit the link to see all of it.",
             f"One real page of {short}, close up")):
        if design in ("cover", "inside"):   # the example Pin keeps its own "filled example" words
            n = 0 if design == "cover" else 1
            mine = titles[2 * n:2 * n + 2]
            if mine:
                heads = (mine[0], mine[1] if len(mine) > 1 else heads[0])
            if len(descriptions) > n:   # keyword + call to action the Pin check needs
                desc = pin_ready.cut(descriptions[n], 430).rstrip(".") + f". Visit the link to see the {kw}."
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


def write(folder, title, link, now=None, cowork=None):
    """Make the three Pins of one pack folder (its premium/ set must exist). Returns pins.json data."""
    folder = Path(folder)
    premium = folder / "premium"
    look = _new_look(premium)
    if look:
        return _write_new(folder, look, title, link, now, cowork)
    images = _images(premium)
    missing = [p.name for p in images.values() if not p.is_file()]
    if missing:
        raise FileNotFoundError("new covers/previews missing: " + ", ".join(missing))
    th = pin_ready._theme(premium) if list(premium.glob("cover*.png")) else pin_ready._theme(folder)
    out = premium / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    pins = []
    for name, meta in zip(FILES, texts(title, link, cowork)):
        part = _page_area(meta["design"], images[meta["design"]], out)
        cv = draw(meta["design"], meta["titles"][0], part, th)
        if part != images[meta["design"]]:
            part.unlink()
        cv.image.save(out / name, "PNG", optimize=True)
        pins.append(dict(meta, file=name, board=meta.get("board") or "Printable planners",
                         width=pin_ready.PIN_W, height=pin_ready.PIN_H, layout=cv.blocks))
    return _save_pins(folder, out, pins, now, cowork)


def _save_pins(folder, out, pins, now, cowork, look=""):
    problems = [p for i, pin in enumerate(pins, 1)
                for p in pin_ready.check_ready_pin(pin, out / pin["file"], label=f"Pin {FILES[i - 1][4]}")]
    data = {"pack": folder.name, "made_at": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds"),
            "pins": pins, "check": {"ok": not problems, "problems": problems}, "cowork": bool(cowork), "look": look}
    (out / "pins.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    sheet = [f"Pinterest Pins (A/B/C): {folder.name}", "Token + Board ID + Autolist ON unte robot post chestundi; "
             "lekapothe chethiga post cheyochu.", ""]
    for pin in pins:
        sheet += [f"== {pin['file']} ({pin['design']}) ==", f"Title A: {pin['titles'][0]}", f"Title B: {pin['titles'][1]}",
                  f"Description: {pin['description']}", f"Link: {pin['link']}", f"Alt text: {pin['alt']}", ""]
    (out / "PINS.txt").write_text("\n".join(sheet), encoding="utf-8")
    return data


def _new_look(premium):
    """T3-M-1: the three finished pins of the approved look (cover_shop.write), or None for an older set."""
    import cover_shop
    try:
        look = json.loads((Path(premium) / cover_shop.PINS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    files = [Path(premium) / n for n in (cover_shop.FILES["pin"], "pin-inside.png", "pin-example.png")]
    return dict(look, files=files) if all(f.is_file() for f in files) and len(look.get("layouts") or []) == 3 else None


def _write_new(folder, look, title, link, now=None, cowork=None):
    import shutil
    out = Path(folder) / "premium" / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    pins = []
    for name, source, layout, meta in zip(FILES, look["files"], look["layouts"], texts(title, link, cowork, look.get("printable", True),
                                                                                        look.get("filled", True))):
        shutil.copyfile(source, out / name)
        pins.append(dict(meta, file=name, board=meta.get("board") or "Printable planners", width=pin_ready.PIN_W, height=pin_ready.PIN_H,
                         layout=layout))
    return _save_pins(folder, out, pins, now, cowork, look["style"])


# ------------------------------------------------------------------ live packs

def _approved(db_path=None):
    """[(aid, url, folder)] live packs whose new design the owner approved (or that was applied)."""
    import design_review
    out = []
    for aid, _pid, url in design_review.live_packs(db_path):
        item = design_review.review(aid, db_path)
        if item and item.get("state") in ("approved", "applied") and item.get("folder"):
            out.append((aid, url, Path(item["folder"])))
        elif design_review.new_look(aid, db_path):          # T3: the owner's one yes to the whole look
            folder = design_review.pack_folder(aid)
            if folder:
                out.append((aid, url, folder))
    return out


def prepare(db_path=None, now=None):
    """Make the Pins of every approved live pack that has none yet. Returns [(aid, ok)]."""
    import gumroad_autolist as auto
    done = []
    for aid, url, folder in _approved(db_path):
        cowork = cowork_texts(url, _facts(folder))
        saved = folder / "premium" / FOLDER / "pins.json"
        if saved.is_file():
            try:
                old = json.loads(saved.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                old = {}
            had, look = old.get("cowork"), _new_look(folder / "premium")
            if (had or not cowork) and (not look or old.get("look") == look["style"]):
                continue                                        # remade once when checked Cowork words exist
        title = (auto.records(db_path).get(aid) or {}).get("title") or folder.name
        try:
            data = write(folder, title, url, now, cowork)
            done.append((aid, data["check"]["ok"]))
        except (OSError, ValueError):
            done.append((aid, False))
    return done


def _facts(folder):
    import file_facts
    import zipfile
    try:
        return file_facts.read(Path(folder) / file_facts.DELIVERY_ZIP)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return None


def _hidden(aid, db_path=None):
    """CUH-1: a product the public store page does not show is held (no Pin points to a hidden product)."""
    import gumroad_autolist as auto
    saved = auto.get("public_store_check", {}, db_path) or {}
    hidden = {str(h.get("id")) for h in saved.get("hidden", []) if isinstance(h, dict)}
    return str((auto.records(db_path).get(aid) or {}).get("product_id") or "") in hidden


def post_ready(db_path, client, now=None, limit=5):
    """Called from pinterest_api.run only (token + board present, Autolist ON): one checked Pin per pack
    per day, sharing pinterest_posts / pinterest_daily and the 5-a-day cap. Returns the new pin ids."""
    import gumroad_autolist as auto
    day = auto.local_day(now)
    posted = []
    with auto.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_posts (asset_key TEXT PRIMARY KEY, day TEXT, state TEXT, pin_id TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))')
    import season   # CUJ-1: packs matching a Jan-Mar peak get the day's 5 Pin slots first
    records = auto.records(db_path)
    packs = season.peak_first(_approved(db_path), lambda item: (records.get(item[0]) or {}).get("title", ""), now)
    for aid, url, folder in packs:
        if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):
            break
        if _hidden(aid, db_path):
            continue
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

