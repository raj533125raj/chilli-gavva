"""channel_queue.py — Cowork channel posts -> the buyer channel queue (P4-C-1).

Sources (committed, already through tools/import_cowork_content.py and cowork_gate):
  cowork_content/channel_posts_first14.json   cowork-out5 path-i: 14 posts for the first 14 days (sent first)
  cowork_content/channel_posts.json           cowork-out4 path-d: the 90-post calendar (gated set)

Rules (all checked again right before each send, nothing is trusted from the file):
  * nothing is sent until the owner set /channel @name (and Autolist ON, kill switch off, not paused);
  * truth gate: cowork_gate wording, no money amounts, no secrets, <= 280 characters, no raw links;
  * a product link only on every 3rd post, only a LISTED, not-hidden product (channel_tips.product_link,
    utm tagged); a post that names a product waits for a 3rd slot, the other slots get tip-only posts;
  * budget: 1 queue post a day, inside the shared 3-posts-a-day channel budget (public_channel.claim);
  * owner quiet hours (notification_hours.quiet): nothing is sent at night;
  * a post the owner rejected in /list (cowork_channel drafts) is never sent;
  * an uncertain delivery is never retried.
/channel preview shows the next 3 posts exactly as they would go out.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Q4-C-1: the owner's first 14 channel posts (a tip + ONE real listed product each) go first.
SOURCES = (ROOT / "cowork_content" / "channel_posts_q4_first14.json",
           ROOT / "cowork_content" / "channel_posts_first14.json", ROOT / "cowork_content" / "channel_posts.json")
LINK_EVERY = 3
PER_DAY = 1
MAX_CHARS = 280


def _schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS channel_queue (key TEXT PRIMARY KEY, text TEXT NOT NULL, "
                 "state TEXT NOT NULL, day TEXT NOT NULL, ts TEXT NOT NULL)")


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    _schema(conn)
    return conn


def load(sources=None):
    """[{'key', 'src', 'n', 'text', 'codes'}] in send order (first-14 file first)."""
    out = []
    for path in sources or SOURCES:
        path = Path(path)
        if not path.is_file():
            continue
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or not str(row.get("text") or "").strip():
                continue
            text = " ".join(str(row["text"]).split())
            codes = [c for c in row.get("codes") or [] if re.fullmatch(r"[A-Za-z0-9_-]+", str(c))]
            key = hashlib.sha256((path.name + "\n" + text).encode("utf-8")).hexdigest()[:24]
            out.append({"key": key, "src": path.name, "n": row.get("n"), "text": text, "codes": codes,
                        "always": row.get("link") == "always" and len(codes) == 1})
    return out


def truth_ok(text):
    """The post body (without the verified link) passes every gate."""
    import channel_tips
    body = " ".join(str(text or "").split())
    return bool(body) and len(body) <= MAX_CHARS and not re.search(r"https?://|www\.|@\w", body) \
        and channel_tips._clean(body)


def _rejected_texts(db_path=None):
    """Post texts the owner rejected as cowork_channel drafts in /list."""
    import guardrails
    try:
        with guardrails.connect(db_path) as conn:
            rows = conn.execute("SELECT payload FROM approvals WHERE kind='channel_post' AND status='rejected'").fetchall()
    except Exception:
        return set()
    out = set()
    for (payload,) in rows:
        parts = str(payload or "").split("\n\n")
        if len(parts) >= 2:
            out.add(" ".join(parts[1].split()))
    return out


def _done(db_path=None):
    with connect(db_path) as conn:
        return {k for (k,) in conn.execute("SELECT key FROM channel_queue")}


def sent_count(db_path=None):
    with connect(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM channel_queue WHERE state='sent'").fetchone()[0]


def waiting(db_path=None, sources=None):
    done, rejected = _done(db_path), _rejected_texts(db_path)
    return [p for p in load(sources) if p["key"] not in done and p["text"] not in rejected and truth_ok(p["text"])]


def compose(post, link=""):
    text = post["text"].rstrip(" .:")
    return (text + ": " + link) if link else post["text"]


def plan(db_path=None, count=3, sources=None, link_for=None):
    """The next `count` posts as (post, final text), the same choice run() makes."""
    import channel_tips
    link_for = link_for or (lambda codes: channel_tips.product_link(codes, db_path))
    pool, slot, out = waiting(db_path, sources), sent_count(db_path), []
    while pool and len(out) < count:
        slot += 1
        pick = None
        # Q4-C-1: a first-14 post is a tip + its ONE product: it goes out only with that product's verified
        # link (listed, not hidden), on any day; while the product is not listed it waits.
        for post in pool:
            link = link_for(post["codes"]) if post["always"] else ""
            if link:
                pick = (post, compose(post, link))
                break
        if pick is None and slot % LINK_EVERY == 0:
            for post in pool:
                link = link_for(post["codes"]) if post["codes"] else ""
                if link:
                    pick = (post, compose(post, link))
                    break
        if pick is None:
            plain = next((p for p in pool if not p["codes"] and not p["always"]), None)
            if plain is None:
                break                       # only product posts left and no listed product yet
            pick = (plain, compose(plain))
        pool.remove(pick[0])
        out.append(pick)
    return out


def run(db_path=None, now=None, send=None, env=None, sources=None):
    """Send at most PER_DAY queue posts today. Returns the sent keys."""
    import gumroad_autolist as auto
    import guardrails
    import notification_hours
    import public_channel
    now = now or dt.datetime.now(dt.timezone.utc)
    channel = public_channel.username(db_path)
    if not channel or not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    if notification_hours.quiet(now):
        return []
    import channel_welcome   # Q4-D-1: the owner-approved welcome post goes out (and is pinned) once, first
    channel_welcome.run(db_path, now, env=env)
    import channel_plan      # T5-B-1: with the 30-day plan ON it is the only daily sender; this queue rests
    if channel_plan.active(db_path):
        channel_plan.run(db_path, now, env=env)
        return []
    day = auto.local_day(now)
    with connect(db_path) as conn:
        today = conn.execute("SELECT COUNT(*) FROM channel_queue WHERE day=? AND state IN ('sent','reserved','uncertain')",
                             (day,)).fetchone()[0]
    if today >= PER_DAY:
        return []
    picks = plan(db_path, 1, sources)
    if not picks:
        return []
    post, text = picks[0]
    body = text.split(": http", 1)[0] if "http" in text else text
    if not truth_ok(body) or len(text) > MAX_CHARS + 120:
        return []
    test_env = {} if guardrails._TEST_DATABASE is not None and env is None else env
    reserved = public_channel.claim(channel, hashlib.sha256(("queue:" + post["key"]).encode()).hexdigest(), day,
                                    db_path, env=test_env)
    if reserved != "reserved":
        return []                          # shared 3/day budget used, or already sent
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO channel_queue VALUES(?,?,?,?,?)",
                     (post["key"], text, "reserved", day, now.isoformat(timespec="seconds")))
    if send is None:
        import notify
        _configured, token, _chat = notify._telegram_configured()
        if not token:
            return []
        import telegram_inbox
        send = lambda target, value: telegram_inbox._call(token, "sendMessage", {"chat_id": target, "text": value})  # noqa: E731
    try:
        ok = bool(send(channel, text))
    except Exception:
        ok = False
    with connect(db_path) as conn:
        conn.execute("UPDATE channel_queue SET state=? WHERE key=?", ("sent" if ok else "uncertain", post["key"]))
    return [post["key"]] if ok else []


def status_line(db_path=None, sources=None):
    """One /channel status line about the Cowork post queue."""
    return f"Queue posts: {len(waiting(db_path, sources))} waiting, {sent_count(db_path)} sent; rojuki 1"


def preview_text(db_path=None, sources=None):
    """/channel preview: the next 3 posts (Tenglish header, buyer text as is)."""
    import public_channel
    picks = plan(db_path, 3, sources)
    head = ("Channel queue: " + str(len(waiting(db_path, sources))) + " posts waiting; "
            + ("rojuki 1 post." if public_channel.username(db_path) else "channel set cheyaledu, emi pampanu."))
    if not picks:
        return head + "\nNext: /channel status"
    lines = [head] + [f"{i}. {text}" for i, (_post, text) in enumerate(picks, 1)]
    return "\n\n".join(lines) + "\n\nNext: " + ("/channel status" if public_channel.username(db_path) else "/channel @name")
