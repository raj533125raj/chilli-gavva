"""W6-E-2: Cowork channel posts (tools/import_cowork_content.py channel -> cowork_content/channel_posts.json)
go into the owner's /list as normal DRAFTS, a few a day. Nothing is posted from here: a post goes out only
through the existing channel switches (/channel set, Autolist ON, kill switch off, quiet hours, the shared
3-posts-a-day channel budget), and only after the owner approved it."""
import hashlib
import json
import signal
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import gumroad_autolist as auto
import guardrails

ROOT = Path(__file__).resolve().parent
POSTS_FILE = ROOT / "cowork_content" / "channel_posts.json"
KIND = "channel_post"
QUEUE_PER_DAY = 3


def load(path=None):
    """[{'n', 'day', 'text', 'codes'}] of the committed, gated posts ([] when there is no file)."""
    path = Path(path or POSTS_FILE)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [p for p in data if isinstance(p, dict) and str(p.get("text") or "").strip()]


def _key(post):
    return str(post["n"]) + ":" + hashlib.sha1(post["text"].encode("utf-8")).hexdigest()[:12]


def _schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS cowork_channel_queue (key TEXT PRIMARY KEY, approval_id INTEGER NOT NULL, "
                 "day TEXT NOT NULL)")


# T5: work of this team that runs once per robot run; each part has its own daily limit and its own OFF switch.
PARTS = (("channel_check", "daily"),      # is the channel still connected? silent when nothing changed
         ("tg_shorts", "daily"),         # one short video a day in the owner's chat (default OFF)
         ("receipts", "run"),            # words after buying (default OFF, 3 products a day)
         ("newyear_offer", "run"),       # only after the owner's yes; the store starts and ends the code
         ("refund_choice", "run"),       # only after the owner chose a refund rule
         # Plug points for the six money jobs of 24 Dec (U1-U6): used as soon as the module exists, silent until then.
         ("kdp_books", "run"),           # U1: Amazon books that wait for an upload
         ("order_desk", "run"),          # U2: reminders for custom orders
         ("pin_factory", "run"),         # U3: new pins for the feeds
         ("social_week", "run"),         # U4: the weekly video pack
         ("partners", "run"),            # U5: follow-ups for partners
         ("keep_or_stop", "run"),        # U6: the weekly decision per product
         # Second round of 24 Dec (V1-V6): the same rule, silent until the file exists.
         ("app_desk", "run"), ("second_shelves", "run"), ("india_desk", "run"), ("today_card", "run"), ("live_check", "run"),
         # 25 Dec (Y1-Y6), the parts that finish the system. Each also measures four gates of system_gates.py.
         ("memory_watch", "run"), ("code_watch", "run"), ("owner_watch", "run"), ("brain_watch", "run"), ("safety_watch", "run"),
         ("money_watch", "run"))


# Lead push147: one of these parts used up the rest of the workflow's 300 seconds in every run since 1 January, so the parts after it and the
# channel posts never had their turn, and the log did not say which one. Now each part has its own time, and a slow one is named.
PART_SECONDS, LONGER = 40, {"tg_shorts": 120, "social_week": 120, "live_check": 150}


class TooLong(Exception):
    """This part has used its time; the others go on."""


@contextmanager
def within(seconds):
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def stop(*_):
        raise TooLong
    before = signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, seconds, 5)          # again after 5 seconds: a part that swallows the first one hears the next
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


def robot_day(db_path=None, now=None):
    """Run every part; a problem in one part never stops the others or the listings."""
    import importlib.util
    failed = []
    for module, function in PARTS:
        if importlib.util.find_spec(module) is None:
            continue
        start = time.monotonic()
        try:
            with within(LONGER.get(module, PART_SECONDS)):
                getattr(importlib.import_module(module), function)(db_path, now)
        except Exception as exc:
            failed.append(module)
            print(f"T5 part {module} skipped: {type(exc).__name__}", flush=True)
        if time.monotonic() - start > 5:
            print(f"Part {module}: {time.monotonic() - start:.0f} s", flush=True)
    return failed


def queue(db_path=None, now=None, path=None):
    """Put up to QUEUE_PER_DAY posts that are not queued yet into /list as drafts. Returns the approval ids."""
    robot_day(db_path, now)
    day = auto.local_day(now)
    with guardrails.connect(db_path) as conn:
        _schema(conn)
        done = {r[0] for r in conn.execute("SELECT key FROM cowork_channel_queue")}
        today = conn.execute("SELECT COUNT(*) FROM cowork_channel_queue WHERE day=?", (day,)).fetchone()[0]
    ids = []
    for post in load(path):
        key = _key(post)
        if key in done or today + len(ids) >= QUEUE_PER_DAY:
            continue
        links = " ".join("product:" + code for code in post.get("codes") or [])
        payload = "CHANNEL POST " + str(post["n"]) + " (" + str(post.get("day", "")) + ")\n\n" + post["text"]
        if links:
            payload += "\n\nProduct link (checked before posting): " + links
        aid = guardrails.request_approval(KIND, "Channel post " + str(post["n"]), payload, db_path=db_path)
        with guardrails.connect(db_path) as conn:
            _schema(conn)
            conn.execute("INSERT OR IGNORE INTO cowork_channel_queue VALUES(?,?,?)", (key, aid, day))
        ids.append(aid)
    return ids


def approved_texts(db_path=None):
    """Owner-approved channel post texts, in queue order (for the channel poster; never posts by itself)."""
    with guardrails.connect(db_path) as conn:
        _schema(conn)
        rows = conn.execute("SELECT q.key, a.payload FROM cowork_channel_queue q JOIN approvals a ON a.id=q.approval_id "
                            "WHERE a.status='approved' AND a.kind=? ORDER BY q.day, q.key", (KIND,)).fetchall()
    return [payload for _key_value, payload in rows]
