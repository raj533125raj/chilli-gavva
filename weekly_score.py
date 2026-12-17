"""weekly_score.py — the Sunday score card line (P4-G-1).

  Vaaram: Listed 3 (mundu 1) · Visitors 12 (8) · Sales 0 (0) · Blocker: Website off

This week = the last 7 owner days (today included), last week = the 7 days before. Real saved facts only:
  listed   robot listings that succeeded (gumroad_success)
  visitors visits the robot can really count (marketing/analytics channel_visits: Pinterest API clicks);
           no counter at all -> 'data ledu' (never guessed, never 0-filled)
  sales    real paid sales (gumroad_sales.counts: samples / free downloads left out)
Biggest blocker: the first of a fixed list that is true today (robot paused, Autolist OFF, Website off,
products hidden on the store page, no listing this week, no buyer channel). Details: /more sunday.
"""
from __future__ import annotations

import datetime as dt


def _days(now=None):
    import notification_hours
    today = notification_hours.local_now(now).date()
    this = (today - dt.timedelta(days=6), today)
    last = (today - dt.timedelta(days=13), today - dt.timedelta(days=7))
    return [(a.isoformat(), b.isoformat()) for a, b in (this, last)]


def listed(since, until, db_path=None):
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM gumroad_success WHERE day>=? AND day<=?", (since, until)).fetchone()[0]


def visitors(since, until, db_path=None):
    """Counted visits, or None when the robot has no visit counter data for that week."""
    try:
        from marketing import analytics
        table = analytics.table(db_path, since, until)
    except Exception:
        return None
    known = [row["visits"] for row in table.values() if row.get("visits") is not None]
    return sum(known) if known else None


def sales(since, until, db_path=None):
    """Real paid sales, or None when the robot never read the Gumroad sales (no sales table: no data)."""
    import gumroad_sales
    rows = gumroad_sales.counts(db_path)
    if not rows and not _has_sales_data(db_path):
        return None
    return sum(int(row["sales"] or 0) for row in rows if since <= row["day"] <= until)


def _has_sales_data(db_path=None):
    import sqlite3
    from pathlib import Path
    import guardrails
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return False
    conn = sqlite3.connect(str(path))
    try:
        return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone())
    finally:
        conn.close()


def live(db_path=None):
    """Q4-H-1: (listed on Gumroad, visible on the store page) from the last real store check, or (None, None)."""
    import gumroad_autolist as auto
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    if not isinstance(saved, dict) or "api" not in saved:
        return None, None
    try:
        return int(saved["api"]), (int(saved["public"]) if saved.get("public") is not None else None)
    except (TypeError, ValueError):
        return None, None


def facts(db_path=None, now=None):
    (a, b), (c, d) = _days(now)
    return {"live": live(db_path),
            "listed": (listed(a, b, db_path), listed(c, d, db_path)),
            "visitors": (visitors(a, b, db_path), visitors(c, d, db_path)),
            "sales": (sales(a, b, db_path), sales(c, d, db_path)),
            "blocker": blocker(db_path, now, listed(a, b, db_path))}


def blocker(db_path=None, now=None, listed_this_week=None):
    """The biggest blocker today as (short words, where to look), or ('', '')."""
    import gumroad_autolist as auto
    import guardrails
    checks = []
    checks.append((lambda: guardrails.is_killed() or guardrails.is_paused(db_path), ("Robot pause", "/status")))
    checks.append((lambda: not auto.enabled(db_path), ("Autolist OFF", "/autolist status")))

    def site_off():
        import site_health
        return site_health.setup_missing(db_path)
    checks.append((site_off, ("Website off", "/site status")))

    def hidden():
        import public_store
        saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
        return "api" in saved and saved.get("public", 0) < saved.get("api", 0)
    checks.append((hidden, ("Store lo konni products kanipinchavu", "/hidden")))
    checks.append((lambda: listed_this_week == 0, ("Ee vaaram listing ledu", "/autolist status")))

    def no_channel():
        import public_channel
        return not public_channel.username(db_path)
    checks.append((no_channel, ("Buyer Channel ledu", "/channel status")))
    for test, result in checks:
        try:
            if test():
                return result
        except Exception:
            continue
    return ("", "")


NO_DATA = "data ledu"   # Q4-H-1: said plainly, never '?' and never a made-up 0


def _n(value):
    return NO_DATA if value is None else str(value)


def line(db_path=None, now=None):
    """One Sunday card part (<= 160 characters): real live / new listings, visitors and sales; every number that
    has no data is named once in 'Data ledu: ...' (plain words, never '?' and never a made-up 0)."""
    f = facts(db_path, now)
    words = f["blocker"][0] or "ledu"
    api, public = f["live"]
    parts, missing = [], []
    if api is None:
        missing.append("Live")
    else:
        parts.append(f"Live {api}" + (f" (store {public})" if public is not None else ""))
    parts.append(f"Kotha {f['listed'][0]} (mundu {f['listed'][1]})")
    for name in ("Visitors", "Sales"):
        this, last = f[name.lower()]
        if this is None and last is None:
            missing.append(name)
        else:
            parts.append(f"{name} {_n(this)} (mundu {_n(last)})")
    if missing:
        parts.append(f"Data ledu: {', '.join(missing)}")
    return ("Vaaram: " + " · ".join(parts) + f" · Blocker: {words}")[:160]


def details(db_path=None, now=None):
    """/more sunday lines."""
    f = facts(db_path, now)
    (a, b), (c, d) = _days(now)
    api, public = f["live"]
    out = [f"Score card {a}..{b} (paata vaaram {c}..{d}):",
           (f"Gumroad lo live {api}, store page lo {_n(public)}" if api is not None
            else f"Live products: {NO_DATA} (store check inka run kaaledu)"),
           f"Kotha listed {f['listed'][0]} vs {f['listed'][1]}; Sales "
           + (f"{f['sales'][0]} vs {f['sales'][1]}" if f['sales'] != (None, None) else f"{NO_DATA} (Gumroad sales inka chadavaledu)"),
           "Visitors " + (f"{_n(f['visitors'][0])} vs {_n(f['visitors'][1])} (Pinterest clicks matrame count avutayi)"
                          if f["visitors"][0] is not None or f["visitors"][1] is not None
                          else f"{NO_DATA} (visit counter ledu; Pinterest token vachaka count avutayi)")]
    words, where = f["blocker"]
    out.append(f"Pedda blocker: {words} — {where}" if words else "Pedda blocker: ledu")
    return out
