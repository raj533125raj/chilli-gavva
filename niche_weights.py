"""P1-H-1: a small weekly weight on niche scores from real views, sales and source-tagged (utm) sales.

Once per ISO week, update(db_path, now) reads the last 7 days of the robot's OWN numbers:
- views and sales per live pack from selltest.stats (Gumroad API rows + the owner's /selltest numbers;
  views the API did not give are unknown, never zero);
- sales that carry a real source tag (sale_sources.real = 1 and a utm/referrer source) count once more,
  because a tagged sale proves the niche found buyers through our own links.
Each pack maps to its niche through its draft title ("[Budget Sheets Agent]").

Per niche: a sale (tagged sales count double) -> +STEP; at least MIN_VIEWS known views and no sale -> -STEP;
anything else ("no data") -> the weight stays exactly where it was. The weight lives in [LOW, HIGH] (+-10%),
so one week moves a /35 score by at most one point and no niche can be pushed far. Read-only on sales;
it writes only its own table. Nothing is posted, listed or priced.
"""
import datetime as dt
import sqlite3
from contextlib import closing

STEP = 0.02
LOW, HIGH = 0.90, 1.10
MIN_VIEWS = 30
WINDOW_DAYS = 7


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS niche_weights (niche TEXT PRIMARY KEY, weight REAL NOT NULL, "
                 "week TEXT NOT NULL, views INTEGER, sales INTEGER, tagged INTEGER, why TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS niche_weight_weeks (week TEXT PRIMARY KEY, ts TEXT NOT NULL)")
    return conn


def week_of(now=None):
    year, week, _ = (now or dt.datetime.now(dt.timezone.utc)).date().isocalendar()
    return f"{year}-W{week:02d}"


def niche_of_aid(aid, db_path=None):
    import guardrails
    import product_builder
    import ready_buffer
    saved = guardrails.get_approval(aid, db_path) or {}
    agent = product_builder.niche_of(saved.get("title", ""))
    return next((key for key, name in ready_buffer.AGENTS.items() if name == agent), None)


def _tagged_sales(db_path, start, end):
    """{aid: sales with a real source tag} between start and end (ISO days, inclusive)."""
    import guardrails
    path = db_path or guardrails.DB_PATH
    try:
        conn = sqlite3.connect(str(path))
    except sqlite3.Error:
        return {}
    with closing(conn):
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"gumroad_sales", "sale_sources"} <= names:
            return {}
        rows = conn.execute("SELECT g.aid, COUNT(*) FROM gumroad_sales g JOIN sale_sources s ON s.sale_id=g.sale_id "
                            "WHERE g.active=1 AND s.real=1 AND s.source NOT IN ('direct','unknown','') "
                            "AND g.day BETWEEN ? AND ? GROUP BY g.aid", (start, end)).fetchall()
    return {int(a): int(n) for a, n in rows}


def evidence(db_path=None, now=None):
    """{niche: {'views': known views, 'sales': n, 'tagged': n}} for the last WINDOW_DAYS days."""
    import selltest
    end = (now or dt.datetime.now(dt.timezone.utc)).date()
    start = end - dt.timedelta(days=WINDOW_DAYS - 1)
    out = {}
    try:
        rows = selltest.stats(db_path, now=now, refresh=False)
    except Exception:
        rows = []
    niches = {}
    for row in rows:
        if not start.isoformat() <= row["day"] <= end.isoformat():
            continue
        aid = int(row["id"])
        niche = niches.setdefault(aid, niche_of_aid(aid, db_path))
        if not niche:
            continue
        item = out.setdefault(niche, {"views": 0, "sales": 0, "tagged": 0})
        if not row.get("views_unknown"):
            item["views"] += int(row.get("views") or 0)
        item["sales"] += int(row.get("sales") or 0)
    for aid, n in _tagged_sales(db_path, start.isoformat(), end.isoformat()).items():
        niche = niches.setdefault(aid, niche_of_aid(aid, db_path))
        if niche:
            out.setdefault(niche, {"views": 0, "sales": 0, "tagged": 0})["tagged"] += n
    return out


def step_for(item):
    """(+STEP / -STEP / 0, why) for one niche's week of numbers."""
    if not item:
        return 0.0, "no data"
    if item["sales"] or item["tagged"]:
        return STEP, f"{item['sales']} sales ({item['tagged']} tagged) in {WINDOW_DAYS} days"
    if item["views"] >= MIN_VIEWS:
        return -STEP, f"{item['views']} views, no sale in {WINDOW_DAYS} days"
    return 0.0, "no data" if not item["views"] else f"only {item['views']} views: not enough to judge"


def weights(db_path=None):
    """{niche: weight} as stored; a niche never weighed is 1.0 (callers use .get(niche, 1.0))."""
    with closing(_connect(db_path)) as conn:
        return {n: float(w) for n, w in conn.execute("SELECT niche, weight FROM niche_weights")}


def update(db_path=None, now=None):
    """Run once per ISO week; later calls in the same week return the stored weights unchanged."""
    week = week_of(now)
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    with closing(_connect(db_path)) as conn:
        if conn.execute("SELECT 1 FROM niche_weight_weeks WHERE week=?", (week,)).fetchone():
            return {n: float(w) for n, w in conn.execute("SELECT niche, weight FROM niche_weights")}
        old = {n: float(w) for n, w in conn.execute("SELECT niche, weight FROM niche_weights")}
        for niche, item in evidence(db_path, now).items():
            step, why = step_for(item)
            if not step:
                continue                  # "no data" keeps the weight exactly
            weight = round(min(HIGH, max(LOW, old.get(niche, 1.0) + step)), 4)
            conn.execute("INSERT INTO niche_weights VALUES(?,?,?,?,?,?,?) ON CONFLICT(niche) DO UPDATE SET "
                         "weight=excluded.weight, week=excluded.week, views=excluded.views, sales=excluded.sales, "
                         "tagged=excluded.tagged, why=excluded.why",
                         (niche, weight, week, item["views"], item["sales"], item["tagged"], why))
        conn.execute("INSERT INTO niche_weight_weeks VALUES(?,?)", (week, stamp))
        conn.commit()
        return {n: float(w) for n, w in conn.execute("SELECT niche, weight FROM niche_weights")}
