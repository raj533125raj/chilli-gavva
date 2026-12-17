"""Q1-H-1: the owner picks ONE cover style for the whole store from three mockups (docs/q1-cover-mockups).

MOCKUPS ONLY. Nothing here changes a live cover, a pack, a listing or Gumroad. "/pics styles" sends the six
mockup PNGs (3 styles x a planner and a spreadsheet); "/pics style b" only records the owner's pick, so the
cover owner (Q2, mockups.py) can apply it later behind the normal /pics before-after approval.
The /pics hook lives in tg_pictures.py (Q2): docs/Q1-HANDOFF-pics-cover-styles.patch.
"""
import datetime as dt
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MOCKUP_DIR = ROOT / "docs" / "q1-cover-mockups"
NAMES = {"a": "Shelf band", "b": "Big page", "c": "Split panel"}
KINDS = ("planner", "sheet")

_SHOW = re.compile(r"^\s*/?pics(?:@\w+)?\s+styles?\s*$", re.IGNORECASE)
_PICK = re.compile(r"^\s*/?pics(?:@\w+)?\s+style\s+([abc])\s*$", re.IGNORECASE)


def parse(text):
    """("show", None) / ("pick", "a"|"b"|"c") / None."""
    raw = str(text or "")
    m = _PICK.match(raw)
    if m:
        return "pick", m.group(1).lower()
    return ("show", None) if _SHOW.match(raw) else None


def files(folder=None):
    """The mockup PNGs in the owner's viewing order (style a, b, c; planner then sheet). Only real files."""
    folder = Path(folder or MOCKUP_DIR)
    return [str(folder / f"style-{s}-{k}.png") for s in NAMES for k in KINDS
            if (folder / f"style-{s}-{k}.png").is_file()]


def caption():
    return ("3 cover styles (mockups matrame; live covers maaravu): "
            + ", ".join(f"{s.upper()} {n}" for s, n in NAMES.items()) + ".\n"
            "Next: /pics style a, /pics style b leda /pics style c pampandi.")


def record_choice(letter, db_path=None, now=None):
    import guardrails
    when = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    with guardrails.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS q1_cover_style (id INTEGER PRIMARY KEY, style TEXT, ts TEXT)")
        conn.execute("INSERT INTO q1_cover_style (style, ts) VALUES (?, ?)", (letter, when))
    return letter


def chosen(db_path=None):
    """The owner's latest pick ("a"/"b"/"c") or None."""
    import guardrails
    with guardrails.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS q1_cover_style (id INTEGER PRIMARY KEY, style TEXT, ts TEXT)")
        row = conn.execute("SELECT style FROM q1_cover_style ORDER BY id DESC LIMIT 1").fetchone()
    return row[0] if row else None


def handle(text, ctx, owner=True):
    """Reply for "/pics styles" / "/pics style x", else None (other /pics commands go on as before)."""
    parsed = parse(text)
    if parsed is None:
        return None
    if not owner:
        return {"text": "Designs owner chat lo matrame."}
    kind, letter = parsed
    if kind == "pick":
        record_choice(letter, ctx.get("db_path"), ctx.get("now"))
        return {"text": f"Style {letter.upper()} ({NAMES[letter]}) note chesam. Live covers ippude maaravu.\n"
                        "Next: kotha covers /pics lo before-after tho chupistam."}
    paths = files()
    if not paths:
        return {"text": "Cover style mockups inka ready ledu.\nNext: tools/q1_cover_mockups.py run cheyyali."}
    if len(paths) >= 2:
        ctx["send_media_group"](paths[:10], caption=caption())
    else:
        ctx["send_photo"](paths[0], caption=caption())
    return {"handled": True}
