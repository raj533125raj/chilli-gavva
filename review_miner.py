"""review_miner.py — our own buyer feedback -> themes -> one improvement task per theme (CUK-1, worklist M7).

Sources (our own shop only; nothing is scraped from other sites):
  1. Gumroad, official API: each robot-listed product is read with client.get_product(); rating /
     review fields are used only when the API really returns them (never guessed, never 0-filled).
  2. After-sale drafts (aftersale_drafts.py): the low-rating fix drafts keep the buyer's message.
  3. Buyer questions the owner forwards: /question N <the buyer's words>.
Every buyer text passes prompt_guard first (it is data, never instructions).

Themes come from fixed word lists (works without AI). For every pack and theme with feedback the miner
keeps ONE open improvement task in product_update_tasks (the product updater's / lead's worklist),
with a concrete fix line; more feedback on the same theme raises its count instead of adding tasks.
Switch: /reviews on | off (on by default). Max MAX_NEW_TASKS new tasks per run.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re

import guardrails

MAX_NEW_TASKS = 5
THEMES = {
    "printing": (("print", "a4", "letter size", "margin", "cut off", "printer"),
                 "Print test A4 + Letter; margins and page fit sari cheyali"),
    "download": (("download", "zip", "won't open", "wont open", "can't open", "cant open", "corrupt", "file missing"),
                 "ZIP open test; missing/broken file ni rebuild cheyali"),
    "instructions": (("how do i", "how to", "instructions", "confus", "explain", "guide", "where do i"),
                     "How-to page + README lo clear steps add cheyali"),
    "editing": (("edit", "editable", "google sheets", "excel", "formula", "type in", "fillable"),
                "Editable fields / formulas check chesi fix cheyali"),
    "dates": (("date", "year", "undated", "monday", "sunday", "calendar", "week start"),
              "Dates / week-start check; undated version kavala chudali"),
    "device": (("ipad", "goodnotes", "tablet", "phone", "hyperlink", "link doesn", "links don"),
               "Tablet links + app lo open test cheyali"),
    "value": (("more pages", "only a few", "not worth", "expected more", "very thin"),
              "Listing lo exact contents cheppali; avasaram ayithe pages add cheyali"),
    "design": (("font", "colour", "color", "ugly", "layout", "hard to read", "too light"),
               "Font size / contrast / layout readability fix cheyali"),
}


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS review_items (key TEXT PRIMARY KEY, source TEXT, aid INTEGER, rating INTEGER, "
                 "text TEXT, ts TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS product_update_tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, aid INTEGER NOT NULL, "
                 "theme TEXT NOT NULL, notes INTEGER NOT NULL, task TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open', "
                 "ts TEXT NOT NULL, UNIQUE(aid, theme, state))")
    conn.execute("CREATE TABLE IF NOT EXISTS review_settings (key TEXT PRIMARY KEY, value TEXT)")
    return conn


def is_on(db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT value FROM review_settings WHERE key='on'").fetchone()
    return json.loads(row[0]) if row else True


def set_on(on, db_path=None):
    with connect(db_path) as conn:
        conn.execute("INSERT INTO review_settings VALUES('on',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (json.dumps(bool(on)),))


def _clean(text, source, db_path=None):
    import prompt_guard
    return " ".join(prompt_guard.sanitize_untrusted_text(str(text or ""), source=source, db_path=db_path).split())[:600]


def _stamp(now=None):
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def add_item(source, aid, text, rating=None, key=None, db_path=None, now=None):
    """Store one buyer note once. Returns True when new."""
    text = _clean(text, f"review_miner:{source}", db_path)
    if not text and rating is None:
        return False
    key = key or hashlib.sha256(f"{source}|{aid}|{text}".encode()).hexdigest()
    with connect(db_path) as conn:
        cur = conn.execute("INSERT OR IGNORE INTO review_items VALUES(?,?,?,?,?,?)",
                           (key, source, aid, rating, text, _stamp(now)))
    return bool(cur.rowcount)


def _api_reviews(product):
    """Reviews the official product read really returned: [(key, rating, text)]."""
    out = []
    for field in ("reviews", "product_reviews"):
        for item in product.get(field) or []:
            if not isinstance(item, dict):
                continue
            rating = item.get("rating")
            rating = int(rating) if isinstance(rating, (int, float)) or str(rating).isdigit() else None
            text = item.get("message") or item.get("content") or item.get("text") or ""
            key = str(item.get("id") or "")
            if rating is None and not text:
                continue
            out.append((f"api:{product.get('id')}:{key or hashlib.sha256(str(item).encode()).hexdigest()[:16]}",
                        rating, str(text)))
    return out


def collect(db_path=None, client=None, now=None):
    """Read the three sources. Returns the number of new notes."""
    import gumroad_autolist as auto
    new = 0
    if client is None and auto.configured_token() and auto.get("probe", {}, db_path).get("ok"):
        client = auto.Client(auto.configured_token())
    if client is not None:
        for aid, rec in auto.records(db_path).items():
            if not rec.get("product_id") or rec.get("state") != "listed":
                continue
            try:
                product = client.get_product(str(rec["product_id"]))
            except Exception:
                continue
            for key, rating, text in _api_reviews(product):
                new += add_item("gumroad", aid, text, rating, key, db_path, now)
    import aftersale_drafts
    with connect(db_path) as conn:
        rows = conn.execute("SELECT id, payload FROM approvals WHERE kind=?", (aftersale_drafts.KIND,)).fetchall()
    for draft_id, payload in rows:
        try:
            meta = json.loads(payload or "{}")
        except ValueError:
            meta = {}
        body = meta.get("body") if isinstance(meta, dict) else ""
        if not isinstance(meta, dict) or meta.get("type") != "low_rating":
            continue
        message = re.search(r"Message: (.*)", str(body or "")) if body else None
        new += add_item("aftersale", int(meta.get("approval_id") or 0), message.group(1) if message else "",
                        meta.get("rating"), f"aftersale:{draft_id}", db_path, now)
    return new


def themes_of(text):
    low = str(text or "").lower()
    return [name for name, (words, _) in THEMES.items() if any(w in low for w in words)]


def mine(db_path=None, now=None):
    """Themes per pack -> one open improvement task per (pack, theme). Returns the new task ids."""
    counts = {}
    with connect(db_path) as conn:
        for aid, text, rating in conn.execute("SELECT aid, text, rating FROM review_items WHERE aid>0"):
            found = themes_of(text)
            if not found and rating is not None and int(rating) <= 2:
                found = ["value"]           # a very low rating without words: check the promise vs the files
            for theme in found:
                counts[(aid, theme)] = counts.get((aid, theme), 0) + 1
    created = []
    with connect(db_path) as conn:
        for (aid, theme), n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            row = conn.execute("SELECT id, notes FROM product_update_tasks WHERE aid=? AND theme=? AND state='open'",
                               (aid, theme)).fetchone()
            task = f"Pack #{aid}: buyers {theme} gurinchi chepparu ({n} notes). Fix: {THEMES[theme][1]}."
            if row:
                if row[1] != n:
                    conn.execute("UPDATE product_update_tasks SET notes=?, task=?, ts=? WHERE id=?",
                                 (n, task, _stamp(now), row[0]))
                continue
            if len(created) >= MAX_NEW_TASKS:
                continue
            cur = conn.execute("INSERT INTO product_update_tasks(aid,theme,notes,task,ts) VALUES(?,?,?,?,?)",
                               (aid, theme, n, task, _stamp(now)))
            created.append(cur.lastrowid)
    return created


def run(db_path=None, client=None, now=None):
    if not is_on(db_path) or guardrails.is_killed() or guardrails.is_paused(db_path):
        return []
    collect(db_path, client, now)
    return mine(db_path, now)


def daily(db_path=None, now=None):
    """At most one mining run per UTC day (called from the inbox run)."""
    day = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    with connect(db_path) as conn:
        row = conn.execute("SELECT value FROM review_settings WHERE key='last_day'").fetchone()
        if row and json.loads(row[0]) == day:
            return []
        conn.execute("INSERT INTO review_settings VALUES('last_day',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (json.dumps(day),))
    return run(db_path, None, now)


def open_tasks(db_path=None, aid=None):
    with connect(db_path) as conn:
        rows = conn.execute("SELECT id, aid, theme, notes, task FROM product_update_tasks WHERE state='open'"
                            + (" AND aid=?" if aid else "") + " ORDER BY notes DESC, id", (aid,) if aid else ()).fetchall()
    return [dict(zip(("id", "aid", "theme", "notes", "task"), r)) for r in rows]


def close_task(task_id, db_path=None):
    with connect(db_path) as conn:
        return bool(conn.execute("UPDATE product_update_tasks SET state='done' WHERE id=? AND state='open'",
                                 (task_id,)).rowcount)


def status_text(db_path=None):
    tasks = open_tasks(db_path)
    state = "ON" if is_on(db_path) else "OFF"
    if not tasks:
        return (f"Review miner {state}: open improvement tasks levu.\n"
                "Next: buyer question vaste /question N <buyer maata> pampandi.")
    lines = [f"Review miner {state}: {len(tasks)} improvement task(s)"]
    lines += [f"#{t['id']} {t['task']}" for t in tasks[:3]]
    lines.append(f"Next: fix ayyaka /reviews done {tasks[0]['id']}")
    return "\n".join(lines)
