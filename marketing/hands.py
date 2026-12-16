"""P4-H-1: the Marketing Captain's right hand and left hand. Proposals only; the owner decides in /todo.

  right hand  once a week (Sunday) looks at the last 14 days of the team's real jobs and proposes ONE
              improvement, from fixed rules (works without AI):
                1. a cube that FAILED every job (>= 3, none done) -> switch it off until it is fixed
                2. a cube that is OFF but has real work waiting for the listed products -> switch it on
              (the weekly fewer/more job limits stay with marketing/decisions.py; this proposes switches)
  left hand   dry-runs the proposal on a COPY of the database: next week's Captain plan without and with
              the change (plan_week on two private copies) and keeps the difference. The real database,
              switches and plans are never changed by the dry run.

The owner sees it in /todo and /team hands. Approving only records the decision and names the exact
command (/team on|off <cube>); nothing is switched by the robot itself.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

WINDOW = 14
MIN_FAILS = 3


def schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS marketing_hands (id INTEGER PRIMARY KEY AUTOINCREMENT, week TEXT UNIQUE, "
                 "cube TEXT, action TEXT, why TEXT, dry_run TEXT, state TEXT, ts TEXT)")


def connect(db_path=None):
    from marketing import team
    conn = team.connect(db_path)
    schema(conn)
    return conn


def right_hand(db_path=None, now=None):
    """One proposal {'cube', 'action', 'why'} or None."""
    from marketing import captain, team
    day = dt.date.fromisoformat(captain.today(now))
    since = (day - dt.timedelta(days=WINDOW - 1)).isoformat()
    rows = team.jobs(None, db_path, since=since, until=day.isoformat())
    stats = {}
    for row in rows:
        if row["cube"] in ("captain", "analytics"):
            continue
        s = stats.setdefault(row["cube"], {"done": 0, "failed": 0})
        if row["state"] in s:
            s[row["state"]] += 1
    for cube in team.ORDER:
        s = stats.get(cube)
        if s and s["failed"] >= MIN_FAILS and not s["done"] and team.is_on(cube, db_path):
            return {"cube": cube, "action": "off",
                    "why": f"{WINDOW} rojullo {s['failed']} jobs fail, okkati kuda done kaaledu"}
    try:
        from marketing import runners
        ctx = captain.context(db_path, None, now)
        listed = captain.products(db_path, now)
    except Exception:
        return None
    for cube in team.ORDER[1:]:
        if cube == "analytics" or team.is_on(cube, db_path):
            continue
        spec = runners.RUNNERS.get(cube)
        if spec is None or team.load_card(cube)["scope"] == "global":
            continue
        try:
            waiting = sum(len(spec["wants"](p, ctx)) for p in listed)
        except Exception:
            continue
        if waiting:
            return {"cube": cube, "action": "on", "why": f"OFF lo undi kani listed packs ki {waiting} jobs ready"}
    return None


def _copy_db(db_path, folder):
    import guardrails
    src = str(db_path or guardrails.DB_PATH)
    dst = os.path.join(folder, "copy.db")
    if os.path.exists(src):
        with sqlite3.connect(src) as a, sqlite3.connect(dst) as b:
            a.backup(b)
    return dst


def left_hand(proposal, db_path=None, products_dir=None, now=None):
    """Dry run on private copies: {'before': targets, 'after': targets, 'delta': {cube: change}}."""
    from marketing import captain, team
    folder = tempfile.mkdtemp(prefix="chilli-hands-")
    try:
        plans = []
        for apply in (False, True):
            sub = os.path.join(folder, "after" if apply else "before")
            os.mkdir(sub)
            copy = _copy_db(db_path, sub)
            if apply:
                team.set_on(proposal["cube"], proposal["action"] == "on", copy, now)
            plans.append(captain.plan_week(copy, products_dir, now)["targets"])
        before, after = plans
        delta = {c: after.get(c, 0) - before.get(c, 0) for c in set(before) | set(after)
                 if after.get(c, 0) != before.get(c, 0)}
        return {"before": before, "after": after, "delta": delta}
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def weekly(db_path=None, products_dir=None, now=None):
    """Sunday: at most one proposal per week, dry-run attached. Returns the row id or None."""
    from marketing import captain
    week = captain.week_key(now)
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM marketing_hands WHERE week=?", (week,)).fetchone():
            return None
    proposal = right_hand(db_path, now)
    if not proposal:
        return None
    try:
        dry = left_hand(proposal, db_path, products_dir, now)
    except Exception as exc:
        dry = {"error": type(exc).__name__}
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    with connect(db_path) as conn:
        cur = conn.execute("INSERT OR IGNORE INTO marketing_hands(week,cube,action,why,dry_run,state,ts) "
                           "VALUES(?,?,?,?,?,?,?)", (week, proposal["cube"], proposal["action"], proposal["why"],
                                                       json.dumps(dry, sort_keys=True), "proposed", stamp))
        return cur.lastrowid or None


def open_rows(db_path=None):
    with connect(db_path) as conn:
        rows = conn.execute("SELECT id,week,cube,action,why,dry_run,ts FROM marketing_hands WHERE state='proposed' "
                            "ORDER BY id DESC LIMIT 3").fetchall()
    keys = ("id", "week", "cube", "action", "why", "dry_run", "ts")
    return [dict(zip(keys, r), dry_run=json.loads(r[5] or "{}")) for r in rows]


def decide(pid, approve, db_path=None, now=None):
    """Owner yes/no: records it only. Returns the exact command for a yes, '' for a no, None if unknown."""
    with connect(db_path) as conn:
        row = conn.execute("SELECT cube,action FROM marketing_hands WHERE id=? AND state='proposed'", (int(pid),)).fetchone()
        if not row:
            return None
        conn.execute("UPDATE marketing_hands SET state=? WHERE id=?", ("approved" if approve else "rejected", int(pid)))
    return f"/team {row[1]} {row[0]}" if approve else ""


def dry_text(dry):
    if "error" in dry:
        return "dry run fail ayindi"
    from marketing import team
    if not dry.get("delta"):
        return "copy lo dry run chesindi: vachey vaaram plan lo marpu ledu"
    parts = [("+" + team.unit_text(c, n)) if n > 0 else f"{c} {n}" for c, n in sorted(dry["delta"].items())]
    return "copy lo dry run chesindi: vachey vaaram " + ", ".join(parts)


def text(db_path=None):
    """/team hands: max 5 lines."""
    rows = open_rows(db_path)
    if not rows:
        return "Right hand ee vaaram emi propose cheyaledu.\nNext: /team status"
    r = rows[0]
    word = "ON" if r["action"] == "on" else "OFF"
    return (f"Right hand #{r['id']}: {r['cube']} cube ni {word} cheyali ani idea.\nEnduku: {r['why']}.\n"
            f"Left hand {dry_text(r['dry_run'])}.\nNext: /todo lo yes/no cheppandi (robot switch marchadu).")
