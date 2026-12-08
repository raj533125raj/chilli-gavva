"""doctor_recipes — the Doctor's recipe book (CUJ-1, worklist M6).

15 short fix recipes in our own words live next to this file (NN-name.md). Each has a small header:
  id:     recipe name            class: the Doctor's error class (doctor.match_playbook category)
  match:  words found in errors  auto:  the SAFE automatic part (names from SAFE_ACTIONS below)
The Doctor picks 1-2 recipes for an error (class first, then matching words), runs only the safe
automatic part, and logs each use. A use "worked" when the same agent/step does not fail again within
WORKED_AFTER_HOURS; a repeat in that time marks it "failed". weekly_line() names the best recipes.
Safe actions never delete product files, never touch secrets, never post or pay.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

import guardrails

HERE = Path(__file__).resolve().parent
WORKED_AFTER_HOURS = 24
MAX_PICK = 2


def load():
    """[{id, class, match: [words], auto: [actions], title, text}] in file order."""
    out = []
    for path in sorted(HERE.glob("[0-9][0-9]-*.md")):
        head, _, body = path.read_text(encoding="utf-8").partition("\n\n")
        meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
        title = next((l[2:].strip() for l in body.splitlines() if l.startswith("# ")), meta.get("id", path.stem))
        out.append({"id": meta["id"], "class": meta["class"],
                    "match": [w.strip().lower() for w in meta.get("match", "").split(",") if w.strip()],
                    "auto": [a.strip() for a in meta.get("auto", "").split(",") if a.strip()],
                    "title": title, "text": body.strip()})
    return out


def error_class(facts):
    """The Doctor's class plus the classes the playbook does not name (disk full, Gumroad, Telegram 429)."""
    msg = f"{facts.get('error_class', '')} {facts.get('error_message', '')}".lower()
    if "no space left" in msg or "errno 28" in msg or "disk full" in msg:
        return "disk_full"
    if "gumroad" in msg:
        code = re.search(r"\b([45]\d\d)\b", msg)
        if code:
            return "gumroad_5xx" if code.group(1).startswith("5") else "gumroad_4xx"
    if "telegram" in msg and ("429" in msg or "retry after" in msg):
        return "telegram_429"
    if "stuck" in msg or "lease" in msg:
        return "stuck"
    if "save failed" in msg or "push rejected" in msg or "encrypt failed" in msg:
        return "save"
    import doctor
    return doctor.match_playbook(facts)[0]


def pick(facts, recipes=None):
    """1-2 recipes: the one for the error class first, then the best word match (never more than 2)."""
    recipes = recipes if recipes is not None else load()
    cls = error_class(facts)
    msg = f"{facts.get('error_class', '')} {facts.get('error_message', '')}".lower()
    chosen = [r for r in recipes if r["class"] == cls][:1]
    scored = sorted(((sum(w in msg for w in r["match"]), i, r) for i, r in enumerate(recipes) if r not in chosen),
                    key=lambda t: (-t[0], t[1]))
    for score, _, recipe in scored:
        if len(chosen) >= MAX_PICK or score == 0:
            break
        chosen.append(recipe)
    return chosen


# ---- safe automatic parts -----------------------------------------------------------------------
def _cool_ai(facts, db_path, minutes=(30, 15)):
    import llm_router
    llm_router.set_cooldown("Groq", minutes=minutes[0], db_path=db_path)
    llm_router.set_cooldown("Gemini", minutes=minutes[1], db_path=db_path)
    return "AI providers rested"


def _task(facts, db_path, status, note):
    task_id = facts.get("task_id")
    if facts.get("task_handled"):
        return "task already moved by the Doctor playbook"   # never undo the playbook's own choice
    if not task_id:
        return "no task"
    import workforce
    with guardrails.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='tasks'").fetchone():
            return "no task"
        conn.execute("UPDATE tasks SET status=?, error=? WHERE id=? AND attempts < ?",
                     (status, note, task_id, workforce.MAX_ATTEMPTS))
    return f"task {status}"


def _product_fallback(facts, db_path):
    m = re.search(r"product_(\d+)_", str(facts.get("step", "")))
    if not m:
        return "not a product build"
    import product_pipeline
    with product_pipeline.connect(db_path) as conn:
        conn.execute("UPDATE product_deliveries SET force_fallback=1 WHERE approval_id=?", (int(m.group(1)),))
    return "next build uses the rules spec"


def _ensure_dirs(facts, db_path):
    import product_builder
    base = Path(os.environ.get("CHILLI_PRODUCTS_DIR") or product_builder.PRODUCTS_DIR)
    for folder in (base, base / "upload", Path(os.environ.get("CHILLI_MARKETING_DIR") or base / "marketing")):
        folder.mkdir(parents=True, exist_ok=True)
    return "output folders ready"


def _clear_leases(facts, db_path):
    import product_pipeline
    import workforce
    tasks = workforce.recover_stuck(db_path)
    with product_pipeline.connect(db_path) as conn:
        leases = conn.execute("UPDATE product_deliveries SET lease_until=0 WHERE lease_until>0 AND lease_until<?",
                              (time.time(),)).rowcount
    return f"{tasks} tasks back in queue, {leases} leases freed"


ROBOT_TEMP = ("chilli-pictures-", "chilli-meme-", "chilli-cover-")   # only folders this robot makes


def _clean_temp(facts, db_path, now=None, temp_root=None, upload_root=None):
    """Remove only the robot's own temporary folders older than a day."""
    cutoff = (now or time.time()) - 86400
    removed = 0
    roots = [(Path(temp_root or tempfile.gettempdir()), ROBOT_TEMP)]
    import product_builder
    upload = Path(upload_root or Path(os.environ.get("CHILLI_PRODUCTS_DIR") or product_builder.PRODUCTS_DIR) / "upload")
    roots.append((upload, (".prepare-",)))
    for root, prefixes in roots:
        if not root.is_dir():
            continue
        for child in root.iterdir():
            try:
                if child.is_dir() and not child.is_symlink() and child.name.startswith(prefixes) \
                        and child.stat().st_mtime < cutoff:
                    shutil.rmtree(child)
                    removed += 1
            except OSError:
                continue
    return f"{removed} old temp folders removed"


SAFE_ACTIONS = {
    "cool_ai": _cool_ai,
    "cool_ai_long": lambda f, db: _cool_ai(f, db, (120, 60)),
    "backoff_task": lambda f, db: _task(f, db, "queued", "Doctor recipe: retry later"),
    "defer_task": lambda f, db: _task(f, db, "deferred", "Doctor recipe: deferred 24h"),
    "product_fallback": _product_fallback,
    "ensure_dirs": _ensure_dirs,
    "clear_leases": _clear_leases,
    "clean_temp": _clean_temp,
    "log_only": lambda f, db: "owner/lead step (no automatic part)",
}


# ---- log + learning ----------------------------------------------------------------------------
def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS doctor_recipe_log (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, "
                 "recipe TEXT NOT NULL, agent TEXT, step TEXT, outcome TEXT NOT NULL DEFAULT 'applied', note TEXT)")
    return conn


def _iso(now):
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def settle(db_path=None, now=None, agent=None, step=None):
    """A new failure of agent/step marks its recent uses 'failed'; older quiet uses become 'worked'."""
    now = now or dt.datetime.now(dt.timezone.utc)
    cutoff = _iso(now - dt.timedelta(hours=WORKED_AFTER_HOURS))
    with connect(db_path) as conn:
        if agent is not None:
            conn.execute("UPDATE doctor_recipe_log SET outcome='failed' WHERE outcome='applied' AND agent=? AND step=? "
                         "AND ts>=?", (agent, step, cutoff))
        conn.execute("UPDATE doctor_recipe_log SET outcome='worked' WHERE outcome='applied' AND ts<?", (cutoff,))


def apply(facts, db_path=None, now=None):
    """Pick 1-2 recipes for this error, run their safe automatic parts, log them. Returns [(id, note)]."""
    settle(db_path, now, facts.get("agent"), facts.get("step"))
    done = []
    for recipe in pick(facts):
        notes = []
        for action in recipe["auto"]:
            fn = SAFE_ACTIONS.get(action)
            if fn is None:
                continue
            try:
                notes.append(str(fn(facts, db_path)))
            except Exception as exc:
                notes.append(f"{action} failed ({type(exc).__name__})")
        note = "; ".join(notes)[:200]
        with connect(db_path) as conn:
            conn.execute("INSERT INTO doctor_recipe_log(ts,recipe,agent,step,note) VALUES(?,?,?,?,?)",
                         (_iso(now), recipe["id"], facts.get("agent"), facts.get("step"), note))
        done.append((recipe["id"], note))
    return done


def best(db_path=None, now=None, days=7, limit=3):
    """[(recipe, worked, used)] over the last `days`, best first (recipes that worked at least once)."""
    settle(db_path, now)
    since = _iso((now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=days))
    with connect(db_path) as conn:
        rows = conn.execute("SELECT recipe, SUM(outcome='worked'), SUM(outcome IN ('worked','failed')) "
                            "FROM doctor_recipe_log WHERE ts>=? GROUP BY recipe", (since,)).fetchall()
    rows = [(r, int(w or 0), int(n or 0)) for r, w, n in rows if n and w]
    return sorted(rows, key=lambda t: (-t[1] / t[2], -t[1], t[0]))[:limit]


def weekly_line(db_path=None, now=None):
    """'Doctor best recipes: rate-limit-ai 4/4, timeout 2/3' (empty when no recipe was judged yet)."""
    rows = best(db_path, now)
    return ("Doctor best recipes: " + ", ".join(f"{r} {w}/{n}" for r, w, n in rows)) if rows else ""
