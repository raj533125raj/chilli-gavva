"""selltest_auto.py — the day-7 and day-14 sell-test decisions act by themselves (CUD-1).

For every robot-listed pack (tg_listed + a Gumroad product id) the rules decide once at day 7 and
once at day 14 after listing (owner days, IST):

  Keep    any sale; or traffic still too small to judge; or views UNKNOWN at day 7
  Change  enough known views (>= CHANGE_VIEWS) and 0 sales; or day 14 with views unknown and 0 sales:
          1. a new title through the BIG-20 retitle job's table + shared cap (title_tournament, a
             different title than the live one; copy only, same link)
          2. new cover designs for the owner's /pics review (design_review; uploaded only after Approve)
          3. price advice inside the private band (price_advice; never changes the store price)
  Drop    day 14, >= DROP_VIEWS known views, 0 sales and already changed at day 7: the product is
          disabled (unlisted) through the official API, never deleted. Undo: /relist N.

Views come from Gumroad (marketing.pack_numbers); unknown views are never treated as 0. Max 3 store
changes a day (shared with the retitle / repair jobs). Guarded by the owner's autolist switch,
the robot pause and its own switch (/selltest auto off). One evening line reports what was done.
"""
from __future__ import annotations

import contextvars
import datetime as dt
import json
import sqlite3
import tempfile
from pathlib import Path

import guardrails

CHECKPOINTS = (7, 14)
CHANGE_VIEWS = 30
DROP_VIEWS = 200
MAX_CHANGES_PER_DAY = 3
SWITCH_KEY = "selltest_auto"
RENDERED = contextvars.ContextVar("selltest_auto_rows", default=None)


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS selltest_decisions (aid INTEGER NOT NULL, checkpoint INTEGER NOT NULL, "
                 "day TEXT NOT NULL, action TEXT NOT NULL, reason TEXT NOT NULL, done TEXT NOT NULL DEFAULT '[]', "
                 "state TEXT NOT NULL, reported INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(aid, checkpoint))")
    return conn


def is_on(db_path=None):
    import gumroad_autolist as auto
    return bool(auto.get(SWITCH_KEY, True, db_path))


def set_on(on, db_path=None):
    import gumroad_autolist as auto
    auto.put(SWITCH_KEY, bool(on), db_path)


def listed_day(listed_ts):
    import post_planner
    moment = dt.datetime.fromisoformat(str(listed_ts).replace("Z", "+00:00"))
    moment = moment if moment.tzinfo else moment.replace(tzinfo=dt.timezone.utc)
    return post_planner.owner_today(moment)


def age_days(listed_ts, now=None):
    """Day 1 = the listing day (owner days)."""
    import post_planner
    return (post_planner.owner_today(now) - listed_day(listed_ts)).days + 1


def decide(checkpoint, views, sales, changed_before=False):
    """(action, reason) from the numbers. views None = unknown (never 0)."""
    if sales:
        return "Keep", f"{sales} sales"
    if views is None:
        if checkpoint == 7:
            return "Keep", "views teliyavu; day 14 lo malli chustanu"
        return "Change", "14 rojulu 0 sales (views teliyavu)"
    if views < CHANGE_VIEWS:
        return "Keep", f"{views} views matrame; traffic penchali"
    if checkpoint == 14 and views >= DROP_VIEWS and changed_before:
        return "Drop", f"{views} views, 0 sales, day 7 change tarvata kuda"
    return "Change", f"{views} views, 0 sales"


def due(db_path=None, now=None):
    """[(item, checkpoint)] listed packs at day >= 7 / >= 14 without a saved decision for that checkpoint."""
    import tg_listed
    with connect(db_path) as conn:
        made = {(a, c) for a, c in conn.execute("SELECT aid, checkpoint FROM selltest_decisions")}
    out = []
    for item in tg_listed.all_listed(db_path):
        try:
            age = age_days(item.get("listed_ts"), now)
        except (TypeError, ValueError):
            continue
        for checkpoint in reversed(CHECKPOINTS):
            if age >= checkpoint and (item["id"], checkpoint) not in made:
                # a pack first seen after day 14 gets only the day-14 decision
                out.append((item, checkpoint))
                break
    return out


def changes_today(db_path=None, now=None):
    import gumroad_autolist as auto
    day = auto.local_day(now)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT done FROM selltest_decisions WHERE day=? AND action IN ('Change','Drop')",
                            (day,)).fetchall()
    return sum(1 for (done,) in rows if json.loads(done or "[]"))


def _save(aid, checkpoint, day, action, reason, done, state, db_path=None):
    with connect(db_path) as conn:
        conn.execute("INSERT INTO selltest_decisions(aid,checkpoint,day,action,reason,done,state) VALUES(?,?,?,?,?,?,?) "
                     "ON CONFLICT(aid,checkpoint) DO UPDATE SET day=excluded.day, action=excluded.action, "
                     "reason=excluded.reason, done=excluded.done, state=excluded.state",
                     (aid, checkpoint, day, action, reason, json.dumps(done), state))


def _changed_before(aid, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT done FROM selltest_decisions WHERE aid=? AND checkpoint=7 AND action='Change'",
                           (aid,)).fetchone()
    return bool(row and json.loads(row[0] or "[]"))


def _upload_pack(aid, products_dir=None):
    import gumroad_autolist as auto
    paths = sorted((auto.selltest.products_root(products_dir) / "upload").glob(f"{aid}-*"))
    return paths[0] if len(paths) == 1 else None


def _retitle(aid, product, pack_dir, client, db_path=None, products_dir=None, now=None):
    """A new, different title through the retitle job (its table, its daily cap). True when confirmed."""
    import html
    import gumroad_autolist as auto
    import gumroad_retitle
    import listing_repairs
    import title_tournament
    pid = str(product["id"])
    live = gumroad_retitle.live_products(client)
    pack = auto.listing_builder.build(pack_dir, db_path, auto.selltest.products_root(products_dir))
    excluded = [p.get("name", "") for p in live]
    result = title_tournament.run(pack.pack, pack.kind, aid, pack.name, db_path, now=now, excluded_titles=excluded)
    import title_truth
    # B12-A: truth-gated: a new title must still name what is really inside the pack (same rule as the retitle job).
    title = next((t for t in (result.get("B"), result.get("A"))
                  if t and t.casefold() != str(product.get("name", "")).casefold()
                  and not title_truth.truth_reasons(t, pack_dir)), None)
    url = product.get("short_url") or product.get("url")
    if not title or not url:
        return False
    gumroad_retitle.require_unique(title, client, db_path, exclude_product=pid, exclude_aid=aid)
    description = "<p>" + html.escape(title) + "</p>\n" + pack.description
    day = auto.local_day(now)
    with listing_repairs.connect(db_path):
        pass                                   # the shared daily cap reads both tables
    with gumroad_retitle.connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        used = listing_repairs.used_products(conn, day)
        if pid not in used and len(used) >= MAX_CHANGES_PER_DAY:
            return False
        # The retitle job keeps one row per product: a sell-test title replaces the older row.
        conn.execute("INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,state,reported) "
                     "VALUES(?,?,?,?,?,?,?,'reserved',0) ON CONFLICT(product_id) DO UPDATE SET aid=excluded.aid, "
                     "day=excluded.day, old_title=excluded.old_title, new_title=excluded.new_title, "
                     "description=excluded.description, url=excluded.url, state='reserved', reported=0",
                     (pid, aid, day, product.get("name", ""), title, description, url))
    if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return False
    client.update_product(pid, name=title, description=description)
    actual = client.get_product(pid)
    if actual.get("name") != title or (actual.get("short_url") or actual.get("url")) != url \
            or actual.get("published") not in (True, "true"):
        return False
    with gumroad_retitle.connect(db_path) as conn:
        conn.execute("UPDATE listing_retitles SET state='done' WHERE product_id=?", (pid,))
    with auto.connect(db_path) as conn:
        conn.execute("UPDATE gumroad_attempts SET title=? WHERE aid=?", (title, aid))
    return True


def _queue_cover(aid, product, pack_dir, db_path=None, now=None):
    """B12-A: a new cover goes through the owner's /pics review (design_review), never straight to the store.
    True when pack aid has designs waiting for the owner's Approve (new or already waiting)."""
    import design_review
    url = product.get("short_url") or product.get("url") or ""
    return design_review.queue(aid, str(product["id"]), url, pack_dir, db_path, now)


def _price_note(aid, db_path=None, products_dir=None):
    """Private advice: the lower end of the pack's own band (views without sales). Never an amount in a
    message, never a store price change; the owner sees it with /price N."""
    import price_advice
    try:
        advice = price_advice.save(aid, db_path, products_dir)
    except Exception:
        return False
    if not advice:
        return False
    with price_advice._connect(db_path) as conn:
        conn.execute("UPDATE price_advice SET suggested_usd=low_usd, reason=? WHERE approval_id=?",
                     ("sell test: views unnayi, sales levu -> band lo takkuva vaipu", aid))
    return True


def run(db_path=None, products_dir=None, now=None, client=None):
    """Decide every due checkpoint; act on Change / Drop within the limits. Returns the saved decisions."""
    import gumroad_autolist as auto
    from marketing import pack_numbers
    if not is_on(db_path) or not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    if client is None and not auto.configured_token():
        return []
    client = client or auto.Client(auto.configured_token())
    day = auto.local_day(now)
    records = auto.records(db_path)
    saved = []
    for item, checkpoint in due(db_path, now):
        aid = item["id"]
        numbers = pack_numbers.totals(aid, db_path, now, days=14)
        action, reason = decide(checkpoint, numbers["views"], numbers["sales"], _changed_before(aid, db_path))
        rec = records.get(aid) or {}
        if action == "Keep":
            _save(aid, checkpoint, day, action, reason, [], "done", db_path)
            saved.append((aid, checkpoint, action))
            continue
        if not rec.get("product_id"):
            _save(aid, checkpoint, day, "Keep", reason + "; robot product id ledu", [], "done", db_path)
            continue
        if changes_today(db_path, now) >= MAX_CHANGES_PER_DAY:
            break                                   # the rest waits for tomorrow (no row saved)
        done = []
        try:
            if action == "Drop":
                text = auto.change_listing(aid, False, db_path, products_dir, now, client=client)
                if "disable chesanu" in text:
                    done.append("unlisted")
            else:
                product = client.get_product(str(rec["product_id"]))
                pack_dir = _upload_pack(aid, products_dir)
                if pack_dir is not None:
                    try:
                        if _retitle(aid, product, pack_dir, client, db_path, products_dir, now):
                            done.append("title")
                    except Exception as exc:
                        print(f"Sell test pack {aid}: new title not made ({type(exc).__name__})")
                    try:
                        if _queue_cover(aid, product, pack_dir, db_path, now):
                            done.append("cover review")
                    except Exception as exc:
                        print(f"Sell test pack {aid}: new cover not queued ({type(exc).__name__})")
                if _price_note(aid, db_path, products_dir):
                    done.append("price advice")
        except Exception as exc:
            print(f"Sell test pack {aid}: {action} stopped ({type(exc).__name__})")
        state = "done" if done else "retry"
        if state == "retry":
            continue                                # nothing confirmed: decided again at the next run
        _save(aid, checkpoint, day, action, reason, done, state, db_path)
        saved.append((aid, checkpoint, action))
    return saved


STAGE = {7: "day 7 review", 14: "day 14 result"}


_DONE_WORDS = {"title": "kotha title pettanu", "cover": "kotha cover pettanu", "cover review": "cover /pics {aid} lo",
               "price advice": "price advice /price {aid} lo"}


def _verdict(aid, action, done):
    if action == "Drop":
        return f"Drop (/relist {aid})"
    if action == "Change":   # B12-A: what the robot really did: '#12 kotha title pettanu; cover /pics 12 lo'
        return "; ".join(_DONE_WORDS.get(d, d).format(aid=aid) for d in done) if done else "Change"
    return "Keep"


def evening_line(db_path=None, now=None):
    """B11-B-1: per pack, only on the day it happens:
    'Sell test: #12 day 14 result — Change (title, cover); #13 day 7 review — Keep'.
    Decisions of earlier days are never repeated on the card (they stay in /selltest status). The rows shown are
    remembered (RENDERED) and marked only after the card is delivered."""
    import gumroad_autolist as auto
    today = auto.local_day(now)
    try:
        with connect(db_path) as conn:
            rows = conn.execute("SELECT aid, checkpoint, action, done, day FROM selltest_decisions "
                                "WHERE reported=0 AND state='done' ORDER BY checkpoint DESC, aid").fetchall()
    except sqlite3.Error:
        return ""
    rendered = RENDERED.get()
    if rendered is not None:   # older unreported rows are closed too: their day has passed
        rendered.update((aid, checkpoint) for aid, checkpoint, _, _, _ in rows)
    parts = [f"#{aid} {STAGE.get(checkpoint, f'day {checkpoint}')} — {_verdict(aid, action, json.loads(done or '[]'))}"
             for aid, checkpoint, action, done, day in rows if day == today]
    if len(parts) > 3:
        parts = parts[:3] + [f"+{len(parts) - 3} (/selltest status)"]
    return ("Sell test: " + "; ".join(parts)) if parts else ""


def recent_lines(db_path=None, limit=5):
    """Last decisions per pack for /selltest status: '13 Dec: #12 day 7 review — Keep (views teliyavu ...)'."""
    with connect(db_path) as conn:
        rows = conn.execute("SELECT aid, checkpoint, action, done, day, reason FROM selltest_decisions "
                            "WHERE state='done' ORDER BY day DESC, checkpoint DESC, aid LIMIT ?", (limit,)).fetchall()
    out = []
    for aid, checkpoint, action, done, day, reason in rows:
        try:
            label = dt.date.fromisoformat(day).strftime("%d %b")
        except ValueError:
            label = day
        out.append(f"{label}: #{aid} {STAGE.get(checkpoint, f'day {checkpoint}')} — "
                   f"{_verdict(aid, action, json.loads(done or '[]'))} ({reason[:50]})")
    return out


def mark_reported(keys, db_path=None):
    if not keys:
        return
    with connect(db_path) as conn:
        conn.executemany("UPDATE selltest_decisions SET reported=1 WHERE aid=? AND checkpoint=? AND state='done'",
                         list(keys))


def status_text(db_path=None, now=None):
    state = "ON" if is_on(db_path) else "OFF"
    with connect(db_path) as conn:
        rows = conn.execute("SELECT action, COUNT(*) FROM selltest_decisions GROUP BY action").fetchall()
    counts = ", ".join(f"{a} {n}" for a, n in rows) or "inka decisions levu"
    recent = recent_lines(db_path, 2)   # the reply stays <= 5 lines
    return (f"Sell test auto: {state}; rojuki max {MAX_CHANGES_PER_DAY} changes.\nDecisions: {counts}.\n"
            + "".join(line + "\n" for line in recent)
            + ("Next: /selltest auto off tho aapandi." if state == "ON" else "Next: /selltest auto on."))
