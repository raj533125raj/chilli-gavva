"""Q3-F-1: Pin design 2 per product — TEXT-FIRST (big words on top, small real cover below).

Mockup first, owner decides on /pics, RSS uses only approved designs:

  mockups   for every live pack whose new design the owner already approved (pin_designs._approved), draw
            <pack>/premium/pins/pin-T.png (1000x1500) + pin-T.json (texts, layout, check). The words are only
            the pack's own title and three lines that are true for every pack (digital download, you fill in
            your own details, see the real pages at the link): no new claim, no money, no brand.
  review    each new or changed mockup waits as 'waiting' (sha256 of the PNG). The owner sees it on /pics
            ('/pics pin2' -> photo + Approve / Reject words) and decides. A mockup that changes after a decision
            waits again (the decision belongs to the exact picture).
  rss       pinterest_rss adds the text-first Pin as a second feed item ONLY for approved, unchanged, checked
            mockups (approved_pins). Nothing is posted by the robot: Pinterest reads the feed after the owner
            connects it.

Card / command wiring for /pics lives in tg_pictures.py (not a Q3 file): docs/Q3-HANDOFF-pics-pin2.patch calls
handle() first. Without Pillow nothing is drawn.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import pin_ready

FILE = "pin-T.png"
META = "pin-T.json"
STATE_KEY = "pin_text_review"
LINES = ("Digital download", "You fill in your own details", "See the real pages at the link")
MAX_LIST = 5


def _digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def texts(title, link):
    """Title, description (keyword + call to action), alt text of the text-first Pin."""
    import pin_designs
    short = pin_ready.cut(pin_ready.clean(title), 60) or "Printable pack"
    kw = pin_designs._keyword(short)
    desc = (f"{short}. Digital download for personal use; you fill in your own details. "
            f"Visit the link to see the real pages of the {kw}.")
    return {"design": "text", "title": pin_ready.cut(short, 100), "titles": [pin_ready.cut(short, 100)],
            "description": pin_ready.cut(desc, 500), "alt": pin_ready.cut(f"Text Pin: {short}, with a small cover", 500),
            "link": link, "main_keyword": kw, "board": "Printable planners"}


def draw(headline, cover, th):
    """The text-first layout on pin_ready's Canvas (the checker re-measures every text line)."""
    W, H, S = pin_ready.PIN_W, pin_ready.PIN_H, pin_ready.SAFE
    cv = pin_ready.Canvas(W, H, th["bg"])
    cv.rect((0, 0, W, 24), th["accent"])
    y = cv.text("title", headline, S + 30, S + 70, W - 2 * S - 60, "bold", (92, 84, 76, 68, 60, 54), 4,
                th["ink"], th["bg"], align="center")
    y += 50
    cv.rect((W // 2 - 90, y, W // 2 + 90, y + 8), th["accent"])
    y += 60
    for line in LINES:
        y = cv.text("body", line, S + 40, y, W - 2 * S - 80, "semibold", (44, 40, 36), 2, th["ink"], th["bg"],
                    align="center") + 26
    cv.page(cover, (S + 230, max(y + 40, 900), W - S - 230, H - S - 110), th["paper"], th["shadow"])
    pin_ready._footer(cv, th)
    return cv


def write(folder, title, link, now=None):
    """Draw pin-T.png + pin-T.json in <folder>/premium/pins. Returns the saved meta."""
    import pin_designs
    folder = Path(folder)
    premium = folder / "premium"
    cover = premium / "pin-premium.png"
    if not cover.is_file():
        raise FileNotFoundError("approved cover missing: pin-premium.png")
    th = pin_ready._theme(premium) if list(premium.glob("cover*.png")) else pin_ready._theme(folder)
    out = premium / pin_designs.FOLDER
    out.mkdir(parents=True, exist_ok=True)
    meta = texts(title, link)
    cv = draw(meta["title"], cover, th)
    cv.image.save(out / FILE, "PNG", optimize=True)
    meta.update(file=FILE, width=pin_ready.PIN_W, height=pin_ready.PIN_H, layout=cv.blocks)
    problems = pin_ready.check_ready_pin(meta, out / FILE, label="Pin T")
    data = {"pack": folder.name, "made_at": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds"),
            "pin": meta, "check": {"ok": not problems, "problems": problems}}
    (out / META).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


# ---- owner review ------------------------------------------------------------------------------
def _state(db_path=None):
    import gumroad_autolist as auto
    data = auto.get(STATE_KEY, {}, db_path)
    return data if isinstance(data, dict) else {}


def _save(data, db_path=None):
    import gumroad_autolist as auto
    auto.put(STATE_KEY, data, db_path)


def _paths(folder):
    import pin_designs
    out = Path(folder) / "premium" / pin_designs.FOLDER
    return out / FILE, out / META


def prepare(db_path=None, now=None):
    """Make the text-first mockup of every approved live pack that has none (or whose cover changed).
    Returns [(aid, ok)]. A new picture waits for the owner."""
    import gumroad_autolist as auto
    import pin_designs
    try:
        import PIL  # noqa: F401
    except ImportError:
        return []
    state = _state(db_path)
    done = []
    for aid, url, folder in pin_designs._approved(db_path):
        if pin_designs._hidden(aid, db_path):
            continue
        image, meta = _paths(folder)
        row = state.get(str(aid)) or {}
        if image.is_file() and meta.is_file() and row.get("digest") == _digest(image):
            continue
        title = (auto.records(db_path).get(aid) or {}).get("title") or Path(folder).name
        try:
            data = write(folder, title, url, now)
        except (OSError, ValueError):
            done.append((aid, False))
            continue
        ok = data["check"]["ok"]
        state[str(aid)] = {"state": "waiting" if ok else "failed", "digest": _digest(image), "folder": str(folder),
                           "day": auto.local_day(now)}
        done.append((aid, ok))
    _save(state, db_path)
    return done


def waiting(db_path=None):
    """[aid] of mockups the owner has not decided yet (oldest pack id first)."""
    return sorted(int(a) for a, row in _state(db_path).items() if row.get("state") == "waiting")


def decide(aid, approve, db_path=None, now=None):
    """Owner decision for the CURRENT picture. Returns 'approved' | 'rejected' | '' (no mockup / changed)."""
    import gumroad_autolist as auto
    state = _state(db_path)
    row = state.get(str(int(aid)))
    if not row or row.get("state") not in ("waiting", "approved", "rejected"):
        return ""
    image, _meta = _paths(row["folder"])
    if not image.is_file() or _digest(image) != row.get("digest"):
        return ""
    row.update(state="approved" if approve else "rejected", decided=auto.local_day(now))
    _save(state, db_path)
    return row["state"]


def approved_pins(db_path=None):
    """{aid: Path(pin-T.png)} — approved by the owner, picture unchanged since, and its own check passed."""
    out = {}
    for aid, row in _state(db_path).items():
        if row.get("state") != "approved":
            continue
        image, meta = _paths(row.get("folder") or "")
        try:
            ok = json.loads(meta.read_text(encoding="utf-8")).get("check", {}).get("ok")
        except (OSError, ValueError):
            ok = False
        if ok and image.is_file() and _digest(image) == row.get("digest"):
            out[int(aid)] = image
    return out


def meta_for(aid, db_path=None):
    row = _state(db_path).get(str(int(aid))) or {}
    try:
        return json.loads(_paths(row.get("folder") or "")[1].read_text(encoding="utf-8")).get("pin") or {}
    except (OSError, ValueError):
        return {}


# ---- /pics text (wired by docs/Q3-HANDOFF-pics-pin2.patch) ------------------------------------------
def pics_line(db_path=None):
    """ONE Tenglish line for the /pics list ('' when nothing waits)."""
    ids = waiting(db_path)
    if not ids:
        return ""
    return f"Pin design 2 (text-first): {len(ids)} mockups waiting → /pics pin2 {ids[0]}"


_RX = re.compile(r"^\s*/?pics(?:@\w+)?\s+pin2(?:\s+(approve|reject))?(?:\s+#?(\d+))?\s*$", re.I)


def handle(text, ctx):
    """'/pics pin2' (list), '/pics pin2 N' (photo of the mockup), '/pics pin2 approve|reject N'.
    Returns None when the text is not for Pin design 2."""
    match = _RX.match(str(text or ""))
    if not match:
        return None
    db = ctx.get("db_path")
    action, number = match.group(1), match.group(2)
    if number is None:
        ids = waiting(db)
        if not ids:
            return {"text": "Pin design 2 mockups emi waiting lo levu.\nNext: /pics tho kotha designs chudandi."}
        shown = ", ".join(f"#{i}" for i in ids[:MAX_LIST])
        return {"text": f"Pin design 2 (text-first): {len(ids)} mockups waiting: {shown}.\nNext: /pics pin2 {ids[0]}"}
    aid = int(number)
    if action:
        result = decide(aid, action.lower() == "approve", db, ctx.get("now"))
        if not result:
            return {"text": f"#{aid} ki Pin design 2 mockup ledu (leda maarindi).\nNext: /pics pin2 tho list chudandi."}
        if result == "approved":
            return {"text": f"#{aid} Pin design 2 approve ✅ next site publish lo Pinterest feed lo vastundi.\n"
                            f"Next: /pics pin2 reject {aid} (undo)"}
        return {"text": f"#{aid} Pin design 2 reject; feed lo raadu.\nNext: /pics pin2 approve {aid} (undo)"}
    row = _state(db).get(str(aid)) or {}
    image = _paths(row.get("folder") or "")[0] if row else None
    if not image or not image.is_file():
        return {"text": f"#{aid} ki Pin design 2 mockup ledu.\nNext: /pics pin2 tho list chudandi."}
    sender = ctx.get("send_photo")
    caption = f"Pin design 2 #{aid} (text-first) — /pics pin2 approve {aid} leda /pics pin2 reject {aid}"
    if not callable(sender) or sender(str(image), caption=caption) is False:
        return {"text": f"Photo pampalekapoyanu.\nNext: /pics pin2 {aid} malli pampandi."}
    return {"handled": True}
