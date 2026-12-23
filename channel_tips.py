"""CUK-1: the buyer channel's tip queue — one useful tip post a day, taken from owner-APPROVED articles
(site_articles: their FAQ answers, already gated). A product link only on every 3rd post, and only a verified
public product (listed, not hidden). Uses the existing channel limits: /channel set, Autolist ON, kill switch
off, owner quiet hours (notification_hours), and the shared 3-posts-a-day channel budget (public_channel.claim).
When /channel is not set nothing is sent; /channel status says how many tips are waiting.
"""
import datetime as dt
import hashlib
import re

LINK_EVERY = 3
PRODUCT_RX = re.compile(r"product:([A-Za-z0-9_-]+)")


def _schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS channel_tips (key TEXT PRIMARY KEY, slug TEXT NOT NULL, "
                 "text TEXT NOT NULL, state TEXT NOT NULL, day TEXT NOT NULL, ts TEXT NOT NULL)")


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    _schema(conn)
    return conn


def _clean(text):
    import cowork_gate
    import secret_guard
    import sell_ready
    text = " ".join(str(text or "").split())
    return bool(text) and cowork_gate.clean(text) == (text, []) and not sell_ready.check_money_text(text) \
        and not secret_guard.scan_text(text)


def candidates(db_path=None, today=None, folder=None):
    """[(key, slug, question, answer, product codes)] from approved articles, Jan-Mar peak articles first."""
    import season
    import site_articles
    approved = site_articles.approved_slugs(db_path)
    articles = [a for a in site_articles.load(folder) if a["slug"] in approved]
    articles = season.peak_first(articles, lambda a: a["title"], today)
    out = []
    for article in articles:
        codes = PRODUCT_RX.findall(article["body"])
        for question, answer in site_articles.faq(site_articles._sections(article["body"])):
            if _clean(question) and _clean(answer):
                key = hashlib.sha256((article["slug"] + "\n" + question).encode()).hexdigest()[:24]
                out.append((key, article["slug"], question, answer, codes))
    return out


def _done(db_path=None):
    with connect(db_path) as conn:
        return {k: s for k, s in conn.execute("SELECT key, state FROM channel_tips")}


def waiting(db_path=None, today=None, folder=None):
    done = _done(db_path)
    return [c for c in candidates(db_path, today, folder) if c[0] not in done]


def product_link(codes, db_path=None):
    """The LISTED, not-hidden product URL (robot listing receipts) for the first matching store code ('' if none)."""
    import gumroad_autolist as auto
    import site_articles
    import tg_listed
    hidden = site_articles._hidden_product_ids(db_path)
    for _aid, row in sorted(auto.records(db_path).items()):
        url = str(row.get("url") or "")
        match = re.search(r"/l/([A-Za-z0-9_-]+)", url)
        if row.get("state") != "listed" or not match or match.group(1) not in codes:
            continue
        if str(row.get("product_id") or "") in hidden:
            continue
        clean = tg_listed.validate_url(url)[0]
        return __import__("utm").tag(clean, "channel") if clean else ""   # B12-B source tag
    return ""


def compose(question, answer, link=""):
    lines = ["Tip: " + question, answer]
    if link:
        lines.append("Template: " + link)
    return "\n".join(lines)


def run(db_path=None, now=None, send=None, folder=None, env=None):
    """Send at most one tip today. Returns the sent key or None."""
    import gumroad_autolist as auto
    import guardrails
    import notification_hours
    import public_channel
    now = now or dt.datetime.now(dt.timezone.utc)
    channel = public_channel.username(db_path)
    if not channel or not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return None
    if notification_hours.quiet(now) or __import__("channel_plan").active(db_path):   # T5-B-1: the plan sends instead
        return None
    day = auto.local_day(now)
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM channel_tips WHERE day=? AND state!='skipped'", (day,)).fetchone():
            return None                                        # one tip a day
        sent_before = conn.execute("SELECT COUNT(*) FROM channel_tips WHERE state='sent'").fetchone()[0]
    queue = waiting(db_path, now.date(), folder)
    if not queue:
        return None
    key, slug, question, answer, codes = queue[0]
    link = product_link(codes, db_path) if (sent_before + 1) % LINK_EVERY == 0 else ""
    text = compose(question, answer, link)
    if not _clean(text.replace("Template: " + link, "").strip()):
        return None
    test_env = {} if guardrails._TEST_DATABASE is not None and env is None else env
    reserved = public_channel.claim(channel, hashlib.sha256(("tip:" + key).encode()).hexdigest(), day, db_path,
                                    env=test_env)
    if reserved != "reserved":
        return None                                            # shared 3/day channel budget used, or a repeat
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO channel_tips VALUES(?,?,?,?,?,?)",
                     (key, slug, text, "reserved", day, now.isoformat(timespec="seconds")))
    if send is None:
        import notify
        _configured, token, _chat = notify._telegram_configured()
        if not token:
            return None
        import telegram_inbox
        send = lambda target, value: telegram_inbox._call(token, "sendMessage", {"chat_id": target, "text": value})  # noqa: E731
    try:
        ok = bool(send(channel, text))
    except Exception:
        ok = False
    with connect(db_path) as conn:        # an uncertain delivery is never retried
        conn.execute("UPDATE channel_tips SET state=? WHERE key=?", ("sent" if ok else "uncertain", key))
    return key if ok else None


def status_line(db_path=None, today=None, folder=None):
    """One /channel status line about tips."""
    import public_channel
    count = len(waiting(db_path, today, folder))
    if not public_channel.username(db_path):
        return f"Tips waiting: {count} (approved articles nundi; channel set chesthe rojuki 1)"
    return f"Tips waiting: {count}; rojuki 1 tip, prathi 3rd post lo product link"
