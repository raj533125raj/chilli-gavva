"""meme_channel.py — the owner's own memes, posted to the owner's meme channel on a schedule (CUC-1).

Intake (owner chat only): a photo (or an image file) with the caption /meme, or any photo while
"memes mode" is on (/memes mode on) — forwarded memes work too. The image is kept PRIVATELY in the
product store folder (<products dir>/.memes/), which the cloud run saves only inside the encrypted
products archive; never in git as a plain file. Caps: 5 MB per image, 60 MB waiting in total.
After an image is posted its file is deleted; only its SHA-256 stays, so the same image is never
posted (or queued) twice.

Posting: /memechannel @name sets the owner's channel (the bot must be admin there). Each inbox run
posts at most one waiting meme, at least SPACING_MINUTES apart, max per day (default 3, /memes limit N,
1-3; P4-D-1: the owner's 1-3 a day), never in quiet hours (22:00-07:30 IST), oldest first. /memes off stops posting (intake still
works); /memes status shows the numbers. Only images the owner sent: nothing is ever scraped or taken
from other people's channels, and nothing is posted anywhere except the owner's own channel.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_STORE_BYTES = 60 * 1024 * 1024
DEFAULT_PER_DAY = 3
MAX_PER_DAY = 5       # owner 2 January 2027: "five memes a day"
HOURS = {1: (20,), 2: (13, 20), 3: (9, 13, 20), 4: (9, 13, 18, 20), 5: (9, 12, 15, 18, 20)}      # from these hours on, one more may go
ARM_MINUTES = 10      # P4-D-1: '/meme' then forward: photos in the next 10 min are memes
SPACING_MINUTES = 90
USERNAME = re.compile(r"@[A-Za-z][A-Za-z0-9_]{4,31}\Z")
IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
_MAGIC = ((b"\xff\xd8\xff", ".jpg"), (b"\x89PNG\r\n\x1a\n", ".png"), (b"GIF8", ".gif"))


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS meme_queue (sha TEXT PRIMARY KEY, file TEXT, bytes INTEGER, "
                 "added_ts TEXT, state TEXT, posted_ts TEXT, channel TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS meme_settings (key TEXT PRIMARY KEY, value TEXT)")
    return conn


def get(key, default=None, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT value FROM meme_settings WHERE key=?", (key,)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row[0])
    except ValueError:
        return default


def put(key, value, db_path=None):
    with connect(db_path) as conn:
        conn.execute("INSERT INTO meme_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (key, json.dumps(value)))


def store_dir(products_dir=None):
    import product_builder
    base = Path(products_dir or os.environ.get("CHILLI_PRODUCTS_DIR") or product_builder.PRODUCTS_DIR)
    return base / ".memes"


def _stamp(now):
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _kind(data):
    for magic, ext in _MAGIC:
        if data.startswith(magic):
            return ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def waiting_bytes(db_path=None):
    with connect(db_path) as conn:
        return int(conn.execute("SELECT COALESCE(SUM(bytes),0) FROM meme_queue WHERE state='waiting'").fetchone()[0])


def add(data, db_path=None, products_dir=None, now=None):
    """Keep one owner image privately. Returns 'added' | 'duplicate' | 'too_big' | 'store_full' | 'not_image'."""
    if not data or len(data) > MAX_IMAGE_BYTES:
        return "too_big" if data else "not_image"
    ext = _kind(data)
    if not ext:
        return "not_image"
    sha = hashlib.sha256(data).hexdigest()
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM meme_queue WHERE sha=?", (sha,)).fetchone():
            return "duplicate"
    if waiting_bytes(db_path) + len(data) > MAX_STORE_BYTES:
        return "store_full"
    folder = store_dir(products_dir)
    folder.mkdir(parents=True, exist_ok=True)
    name = sha[:24] + ext
    tmp = folder / (name + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, folder / name)
    with connect(db_path) as conn:
        conn.execute("INSERT INTO meme_queue(sha,file,bytes,added_ts,state,posted_ts,channel) VALUES(?,?,?,?,?,?,?)",
                     (sha, name, len(data), _stamp(now), "waiting", "", ""))
    return "added"


def counts(db_path=None, now=None):
    import notification_hours
    with connect(db_path) as conn:
        rows = dict(conn.execute("SELECT state, COUNT(*) FROM meme_queue GROUP BY state").fetchall())
    return {"waiting": rows.get("waiting", 0), "posted": rows.get("posted", 0), "failed": rows.get("failed", 0),
            "today": posted_on(notification_hours.local_now(now).date().isoformat(), db_path)}


def posted_on(local_day, db_path=None):
    """Memes posted on this IST day (posted_ts is UTC; compare in IST)."""
    import notification_hours
    n = 0
    with connect(db_path) as conn:
        for (ts,) in conn.execute("SELECT posted_ts FROM meme_queue WHERE state='posted' AND posted_ts<>''"):
            try:
                moment = dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            except ValueError:
                continue
            if notification_hours.local_now(moment).date().isoformat() == local_day:
                n += 1
    return n


def channel(db_path=None):
    name = get("channel", "", db_path)
    return name if isinstance(name, str) and USERNAME.fullmatch(name) else ""


def is_on(db_path=None):
    return bool(get("on", True, db_path))


def per_day(db_path=None):
    try:
        return max(1, min(MAX_PER_DAY, int(get("per_day", DEFAULT_PER_DAY, db_path))))
    except (TypeError, ValueError):
        return DEFAULT_PER_DAY


def _last_post(db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT MAX(posted_ts) FROM meme_queue WHERE state='posted'").fetchone()
    if not row or not row[0]:
        return None
    return dt.datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def due(db_path=None, now=None):
    """(True, '') when one meme may be posted now, else (False, reason)."""
    import guardrails
    import notification_hours
    now = now or dt.datetime.now(dt.timezone.utc)
    if not channel(db_path):
        return False, "no_channel"
    if not is_on(db_path):
        return False, "off"
    if guardrails.is_killed() or guardrails.is_paused(db_path):
        return False, "paused"
    if notification_hours.quiet(now):
        return False, "quiet"
    if posted_on(notification_hours.local_now(now).date().isoformat(), db_path) >= __import__("switch_board").room("memes", per_day(db_path), db_path, now):
        return False, "limit"
    last = _last_post(db_path)
    done = posted_on(notification_hours.local_now(now).date().isoformat(), db_path)
    if notification_hours.local_now(now).hour < HOURS[per_day(db_path)][done]:
        return False, "later"
    if last and now - last < dt.timedelta(minutes=SPACING_MINUTES):
        return False, "spacing"
    return True, ""


def run(send_photo, db_path=None, products_dir=None, now=None):
    """Post at most one waiting meme. send_photo(chat, path, caption) -> bool. Returns a short result word."""
    import meme_store
    import notification_hours
    meme_store.look(db_path)
    import meme_coach
    meme_coach.daily(db_path, now)
    ok, reason = due(db_path, now)
    if not ok:
        return reason
    target = channel(db_path)
    folder = store_dir(products_dir)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT sha, file FROM meme_queue WHERE state='waiting' ORDER BY added_ts, rowid").fetchall()
    for sha, name in meme_store.order(rows, notification_hours.local_now(now).hour, db_path, meme_coach.liking(db_path, now)):
        stored = name.startswith('tg:')
        path = name if stored else folder / name
        if not stored and not path.is_file():          # lost with an old archive: never post a different image
            with connect(db_path) as conn:
                conn.execute("UPDATE meme_queue SET state='failed' WHERE sha=?", (sha,))
            continue
        post = send_photo(target, str(path), "")
        if not post:
            # Y6-D: a lost answer may mean that the picture IS in the channel, so it is never sent a second time
            with connect(db_path) as conn:
                conn.execute("UPDATE meme_queue SET state='uncertain' WHERE sha=?", (sha,))
            __import__("switch_board").note("memes", sha, "fail", "send_failed", db_path, now)
            return "send_failed"
        with connect(db_path) as conn:
            conn.execute("UPDATE meme_queue SET state='posted', posted_ts=?, channel=? WHERE sha=?",
                         (_stamp(now), target, sha))
        meme_coach.posted(post, sha, now, db_path)
        __import__("switch_board").note("memes", sha, "ok", target, db_path, now)
        if not stored:
            try:
                path.unlink()                # posted: only the hash is kept
            except OSError:
                pass
        return "posted"
    return "empty"


def status_text(db_path=None, now=None):
    c = counts(db_path, now)
    name = channel(db_path) or "set cheyaledu"
    state = "ON" if is_on(db_path) else "OFF"
    mode = "ON" if get("mode", False, db_path) else "OFF"
    mb = waiting_bytes(db_path) / (1024 * 1024)
    inside = __import__("meme_store").line(db_path)
    return (f"Memes: {state}; Channel {name}; ee roju {c['today']}/{per_day(db_path)} post ayyayi.\n"
            f"Waiting {c['waiting']} ({mb:.1f}/{MAX_STORE_BYTES // (1024 * 1024)} MB); posted {c['posted']}; memes mode {mode}.\n"
            "Quiet hours (22:00-07:30) lo post cheyanu; okka image rendu sarlu post avvadu.\n"
            + (inside + "\n" if inside else "")
            + ("Next: /memechannel @name pampandi." if not channel(db_path)
               else "Next: photo ki caption /meme petti pampandi."))


def arm(db_path=None, now=None):
    """'/meme' alone: the owner's next photos (forwards too) for ARM_MINUTES go to the memes."""
    put("armed_until", _stamp((now or dt.datetime.now(dt.timezone.utc)) + dt.timedelta(minutes=ARM_MINUTES)), db_path)


def armed(db_path=None, now=None):
    until = get("armed_until", "", db_path)
    try:
        moment = dt.datetime.strptime(str(until), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return False
    return (now or dt.datetime.now(dt.timezone.utc)) <= moment


def stats_text(db_path=None, now=None):
    """/meme stats: posted this week / all time, waiting, failed (max 5 lines)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    c = counts(db_path, now)
    week = 0
    with connect(db_path) as conn:
        for (ts,) in conn.execute("SELECT posted_ts FROM meme_queue WHERE state='posted' AND posted_ts<>''"):
            try:
                moment = dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            except ValueError:
                continue
            if now - moment <= dt.timedelta(days=7):
                week += 1
    days_left = -(-c["waiting"] // per_day(db_path)) if c["waiting"] else 0
    return (f"Meme stats: ee roju {c['today']}/{per_day(db_path)}; 7 rojullo {week}; mottham {c['posted']} post ayyayi.\n"
            f"Waiting {c['waiting']} (~{days_left} rojulu saripotayi); fail {c['failed']}.\n"
            f"Channel: {channel(db_path) or 'set cheyaledu (OFF)'}.\n"
            + ("Next: /memechannel @name pampandi." if not channel(db_path)
               else "Next: /meme pampi tarvata memes forward cheyandi."))


def add_reply(result, db_path=None):
    c = counts(db_path)
    return {"added": f"Meme save chesanu (waiting {c['waiting']}).",
            "duplicate": "Ee meme already undi; rendu sarlu post cheyanu.",
            "too_big": "Ee image 5 MB kanna pedda; chinnadi pampandi.",
            "store_full": f"Meme store full ({MAX_STORE_BYTES // (1024 * 1024)} MB); konni post ayyaka malli pampandi.",
            "not_image": "Idi image kaadu (jpg/png/webp/gif matrame).",
            "download_failed": "Image download avvaledu (Telegram); malli pampandi."}.get(result, "Meme save kaaledu.")
