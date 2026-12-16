"""W6-H-1: the robot's own Monday outside check of the public store (cowork-out5 path-j, steps 1-4).

Logged out, plain GETs only, robots.txt respected, bounded: the store home page and three product pages (rotated
by week). It reads the visible product count, each page's title, the price, banned words, garbled text, and
compares everything with last week's saved result. Only CHANGES reach the owner: one line for /more and one
/todo row. No login, no purchase, no post, nothing is changed in the store."""
import datetime as dt
import html
import re

import public_store

STATE_KEY = "weekly_outside"
SAMPLE_SIZE = 3
BANNED = ("adhd", "seven", "guarantee", "best", "debt-free", "interview", "free download")   # prefix match: "guaranteed"
PRICE_RX = re.compile(r"\$\s?(\d+(?:\.\d{2})?)")
H1_RX = re.compile(r"(?is)<h1[^>]*>(.*?)</h1>")
TITLE_RX = re.compile(r"(?is)<title[^>]*>(.*?)</title>")
TAG_RX = re.compile(r"(?s)<[^>]+>")
SCRIPT_RX = re.compile(r"(?is)<(script|style)[^>]*>.*?</\1>")


def week_key(now=None):
    day = (now or dt.datetime.now(dt.timezone.utc)).date()
    iso = day.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _text(fragment):
    return " ".join(html.unescape(TAG_RX.sub(" ", str(fragment or ""))).split())


def page_facts(page):
    """Facts of one product page: title, price, banned words, garbled-text checks on its visible words."""
    import listing_lint
    body = SCRIPT_RX.sub(" ", str(page or ""))
    head = H1_RX.search(body) or TITLE_RX.search(body)
    title = _text(head.group(1)) if head else ""
    visible = _text(body)
    price = PRICE_RX.search(visible)
    low = visible.lower()
    banned = [word for word in BANNED if re.search(r"\b" + re.escape(word), low)]
    garbled = listing_lint.garble_issues(visible)
    return {"title": title[:120], "price": price.group(1) if price else "", "banned": banned, "garbled": garbled[:3]}


def sample_codes(codes, week):
    """Up to SAMPLE_SIZE product codes, rotated by ISO week so every product gets looked at over time."""
    codes = sorted(codes)
    if not codes:
        return []
    start = (int(week.split("-W")[1]) * SAMPLE_SIZE) % len(codes)
    return [codes[(start + n) % len(codes)] for n in range(min(SAMPLE_SIZE, len(codes)))]


def compare(previous, current):
    """Human changes between last week's result and this week's (empty list when nothing changed)."""
    if not previous or not previous.get("week"):
        return []
    changes = []
    if previous.get("shown") is not None and current.get("shown") != previous.get("shown"):
        changes.append(f"shown {previous.get('shown')} -> {current.get('shown')}")
    for code, now in (current.get("pages") or {}).items():
        before = (previous.get("pages") or {}).get(code)
        if not before:
            continue
        if now["title"] != before["title"]:
            changes.append(f"{code} title changed")
        if now["price"] != before["price"]:
            changes.append(f"{code} price {before['price'] or '-'} -> {now['price'] or '-'}")
        new_banned = sorted(set(now["banned"]) - set(before["banned"]))
        if new_banned:
            changes.append(f"{code} banned words: {', '.join(new_banned)}")
        if now["garbled"] and not before["garbled"]:
            changes.append(f"{code} garbled text")
    return changes


def run(db_path=None, now=None, fetch=None, store_url=None):
    """Once per ISO week (Monday or later): saved result, or None when it already ran this week."""
    import gumroad_autolist as auto
    week = week_key(now)
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if saved.get("week") == week:
        return saved
    fetch = fetch or public_store.http_get
    if not store_url:
        import site_trust
        store_url = site_trust._gumroad_profile(db_path)   # the seller's own public profile, from listed links
    if not store_url:
        return saved or None
    try:
        if not public_store.allowed_by_robots(store_url, fetch):
            return saved or None
        home = fetch(store_url.rstrip('/') + '/')
        codes = sorted(public_store.visible_permalinks(home))
        pages = {}
        for code in sample_codes(codes, week):
            page_url = store_url.rstrip("/") + "/l/" + code
            pages[code] = page_facts(fetch(page_url))
    except (OSError, ValueError) as error:
        result = {"week": week, "error": type(error).__name__}
        auto.put(STATE_KEY, result, db_path)
        return result
    result = {"week": week, "shown": len(codes), "pages": pages, "changes": compare(saved, {
        "shown": len(codes), "pages": pages})}
    auto.put(STATE_KEY, result, db_path)
    return result


def line(db_path=None):
    """One /more line, only when this week's check found changes."""
    import gumroad_autolist as auto
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    changes = saved.get("changes") or []
    if not changes:
        return ""
    return "Outside check: " + "; ".join(changes[:3]) + " — /todo"


def todo_rows(db_path=None):
    """The /todo rows for this week's changes (none when there are none)."""
    import gumroad_autolist as auto
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    return list(saved.get("changes") or [])
