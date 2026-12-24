"""kdp_desk.py - what happens after a paperback is finished (U1-F, U1-G-2, U1-J): price helper, calendar, private notes.

Nothing here talks to Amazon. The owner uploads by hand and tells the robot what he did; that is written to the private
database only. Prices are shown only in the owner's own chat.
"""
import datetime as dt
import re

import guardrails
import kdp_books
import kdp_rules

LINK = re.compile(r"^https://(?:www\.)?(amazon\.(?:com|co\.uk|de|fr|es|it|nl|pl|se|ie|ca|in|co\.jp|com\.(?:au|br|mx|be)))/(?:[^\s?#]*/)?(?:dp|gp/product)/([A-Z0-9]{10})(?:[/?#]\S*)?$", re.I)
LADDER = (9.99, 10.99, 11.99, 12.99, 13.99, 14.99, 16.99, 18.99)
FAIR_SHARE = 0.30          # our own rule: at least this part of the price is left for the owner

# Months in which an upload makes sense, about two months before people buy. This is our own judgement from the year's
# calendar, not a measured demand. Books without an entry fit all year.
SEASONS = {
    "income_expense": ((12, 1, 6), "new year records"), "garden_log": ((12, 1, 2, 3), "spring garden"),
    "wedding": ((11, 12, 1, 2, 3), "wedding season"), "lesson_plans": ((4, 5, 6, 7), "back to school"),
    "kids_reading": ((4, 5, 7, 8), "summer reading, back to school"), "camping": ((2, 3, 4, 5), "summer trips"),
    "market_days": ((1, 2, 3, 8, 9), "spring and winter markets"), "home_care": ((2, 3, 8, 9), "spring and fall checks"),
}
DATED_FROM, DATED_LAST = (6, 1), (1, 31)       # next year's planners from 1 June; this year's leave after 31 January
DATED_LIVE_BY = (1, 5)     # a planner that is live later than this misses the weeks in which people buy one (lead, 24 Dec)


# ---- price --------------------------------------------------------------------------------------------------

def pages(n, year=None):
    item = kdp_books.book(n)
    return len(kdp_books.pages_of(kdp_books.for_year(item, year) if year else item))


def suggest(trim, count):
    """The lowest usual price in the 60 % range that leaves a fair part; never a price under the line."""
    for price in LADDER:
        if kdp_rules.royalty(price, trim, count) >= FAIR_SHARE * price:
            return price
    return LADDER[-1]


def price_table(trim, count):
    """[(price, royalty, True when the 60 % rate applies)]: one under the line as a warning, the suggestion, one higher."""
    best = suggest(trim, count)
    return [(p, kdp_rules.royalty(p, trim, count), p >= kdp_rules.RATE_LINE) for p in (8.99, best, round(best + 2, 2))]


# ---- private notes ------------------------------------------------------------------------------------------

def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS kdp_shelf (key TEXT PRIMARY KEY, uploaded_at TEXT, live_at TEXT, url TEXT, sold INTEGER NOT NULL DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS kdp_notes (name TEXT PRIMARY KEY, value TEXT)")
    return conn


def _now(now=None):
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    elif not isinstance(now, dt.datetime):
        now = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def note(name, value=None, db_path=None):
    with connect(db_path) as conn:
        if value is not None:
            conn.execute("INSERT INTO kdp_notes VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (name, str(value)))
        row = conn.execute("SELECT value FROM kdp_notes WHERE name=?", (name,)).fetchone()
    return row[0] if row else ""


def clean_link(text):
    """https://www.amazon.com/dp/ASIN from a pasted product link, or '' when it is not one."""
    m = LINK.match(str(text or "").strip())
    if not m:
        return ""
    host = m.group(1).lower()
    return f"https://www.{host}/dp/{m.group(2).upper()}"


def rows(db_path=None):
    with connect(db_path) as conn:
        return {r[0]: {"uploaded_at": r[1] or "", "live_at": r[2] or "", "url": r[3] or "", "sold": r[4]}
                for r in conn.execute("SELECT key, uploaded_at, live_at, url, sold FROM kdp_shelf")}


def mark(n, what, db_path=None, now=None, link="", count=1):
    """what: 'uploaded', 'live' (with link), 'sale', 'back' (forget a mistake). Returns the book's new row."""
    key, stamp = shelf_item(n, now)["key"], _now(now).isoformat(timespec="seconds")
    with connect(db_path) as conn:
        conn.execute("INSERT OR IGNORE INTO kdp_shelf(key) VALUES(?)", (key,))
        if what == "uploaded":
            conn.execute("UPDATE kdp_shelf SET uploaded_at=COALESCE(uploaded_at, ?) WHERE key=?", (stamp, key))
        elif what == "live":
            conn.execute("UPDATE kdp_shelf SET uploaded_at=COALESCE(uploaded_at, ?), live_at=COALESCE(live_at, ?), url=? WHERE key=?", (stamp, stamp, link, key))
        elif what == "sale":
            conn.execute("UPDATE kdp_shelf SET sold=MAX(0, sold+?) WHERE key=?", (int(count), key))
        elif what == "back":
            conn.execute("DELETE FROM kdp_shelf WHERE key=?", (key,))
        else:
            raise ValueError(what)
    return rows(db_path).get(key, {"uploaded_at": "", "live_at": "", "url": "", "sold": 0})


# ---- calendar ------------------------------------------------------------------------------------------------

def dated_year(now=None):
    """The year a dated planner should carry today, or None in the months in which nobody buys one."""
    day = _now(now).date()
    if (day.month, day.day) <= DATED_LAST:
        return day.year
    return day.year + 1 if (day.month, day.day) >= DATED_FROM else None


def shelf_item(n, now=None):
    item = kdp_books.book(n)
    return kdp_books.for_year(item, dated_year(now) or item["year"]) if item.get("year") else item


def week_start(now=None):
    """KDP counts new titles from Sunday 00:00 UTC."""
    day = _now(now)
    return (day - dt.timedelta(days=(day.weekday() + 1) % 7)).replace(hour=0, minute=0, second=0, microsecond=0)


def left_this_week(db_path=None, now=None):
    start = week_start(now).isoformat(timespec="seconds")
    used = sum(1 for r in rows(db_path).values() if r["uploaded_at"] >= start)
    return max(0, kdp_rules.WEEKLY_NEW_TITLES - used)


def shelf(db_path=None, now=None):
    """[{n, key, title, state, sold, url, listed, late, why}] for every book. listed=False: not for sale at this time."""
    have, year, today, out = rows(db_path), dated_year(now), _now(now).date(), []
    for n, item in enumerate(kdp_books.SHELF, 1):
        shown = shelf_item(n, now)
        row = have.get(shown["key"], {})
        state = "live" if row.get("live_at") else "uploaded" if row.get("uploaded_at") else "ready"
        late, why = False, ""
        if item.get("year"):
            ready_on = today + dt.timedelta(days=kdp_rules.REVIEW_DAYS[1])
            late = bool(year) and ready_on > dt.date(year, *DATED_LIVE_BY)
            why = f"{shown['year']} planner"
        out.append({"n": n, "key": shown["key"], "title": shown["title"], "state": state, "sold": row.get("sold", 0), "url": row.get("url", ""),
                    "listed": not item.get("year") or year is not None or state != "ready", "late": late, "dated": bool(item.get("year")), "why": why})
    return out


def book_calendar(db_path=None, now=None):
    """Books still to upload, best first: dated planners while there is time, then the season's books, then the rest.
    Only two new books a week: when Amazon's own check (3 to 4 weeks) would end after the first days of January, one dated
    planner stays in the second place in case the check is quicker; the others wait for the next year."""
    today, month, todo = _now(now).date(), _now(now).month, []
    for row in shelf(db_path, now):
        if row["state"] != "ready" or not row["listed"]:
            continue
        months, why = SEASONS.get(kdp_books.SHELF[row["n"] - 1]["make"], ((), ""))
        if row["dated"]:
            rank = 3 if row["late"] else 0
        elif month in months:
            rank, row["why"] = 1, why
        else:
            rank = 2
        todo.append((rank, row["n"], row))
    out = [row for _, _, row in sorted(todo, key=lambda t: t[:2])]
    hope = next((row for row in out if row["dated"] and row["late"]), None)
    if hope and today + dt.timedelta(days=kdp_rules.REVIEW_DAYS[1]) <= dt.date(dated_year(now), *DATED_LAST):
        out.remove(hope)
        out.insert(1, hope)
    return out


# ---- one quiet line a week ---------------------------------------------------------------------------------------

def run(db_path=None, now=None):
    """Once per robot run: prepare the weekly line. Sends nothing itself."""
    if note("quiet", db_path=db_path) == "yes" or not book_calendar(db_path, now) or not left_this_week(db_path, now):
        note("due", "no", db_path)
        return ""
    last = note("last_line", db_path=db_path)
    due = not last or _now(now) - dt.datetime.fromisoformat(last) >= dt.timedelta(days=7)
    note("due", "yes" if due else "no", db_path)
    return "due" if due else ""


def evening_line(db_path=None, now=None):
    if note("due", db_path=db_path) != "yes" or note("quiet", db_path=db_path) == "yes":
        return ""
    todo = book_calendar(db_path, now)
    if not todo:
        return ""
    return f"Amazon books: {len(todo)} ready ga unnayi. Modata /books {todo[0]['n']} ({todo[0]['title']}). Account inka ledu ante: /books later"


def mark_reported(db_path=None, now=None):
    note("last_line", _now(now).isoformat(timespec="seconds"), db_path)
    note("due", "no", db_path)
