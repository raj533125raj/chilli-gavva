"""weekly_score.py — the Sunday score card line (P4-G-1).

  Ee vaaram: Listed 3 (paata vaaram 1) · Visitors 12 (8) · Sales 0 (0) · Blocker: Website off

This week = the last 7 owner days (today included), last week = the 7 days before. Real saved facts only:
  listed   robot listings that succeeded (gumroad_success)
  visitors visits the robot can really count (marketing/analytics channel_visits: Pinterest API clicks);
           no counter at all -> '?' (never guessed, never 0-filled)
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
    import gumroad_sales
    return sum(int(row["sales"] or 0) for row in gumroad_sales.counts(db_path) if since <= row["day"] <= until)


def facts(db_path=None, now=None):
    (a, b), (c, d) = _days(now)
    return {"listed": (listed(a, b, db_path), listed(c, d, db_path)),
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


def _n(value):
    return "?" if value is None else str(value)


def line(db_path=None, now=None):
    """One Sunday card part (<= 160 characters)."""
    f = facts(db_path, now)
    words = f["blocker"][0] or "ledu"
    text = (f"Ee vaaram: Listed {f['listed'][0]} (paata vaaram {f['listed'][1]}) · Visitors {_n(f['visitors'][0])} "
            f"({_n(f['visitors'][1])}) · Sales {f['sales'][0]} ({f['sales'][1]}) · Blocker: {words}")
    return text[:160]


def details(db_path=None, now=None):
    """/more sunday lines."""
    f = facts(db_path, now)
    (a, b), (c, d) = _days(now)
    out = [f"Score card {a}..{b} (paata vaaram {c}..{d}):",
           f"Listed {f['listed'][0]} vs {f['listed'][1]}; Sales {f['sales'][0]} vs {f['sales'][1]}",
           "Visitors " + (f"{_n(f['visitors'][0])} vs {_n(f['visitors'][1])} (Pinterest clicks matrame count avutayi)"
                          if f["visitors"][0] is not None or f["visitors"][1] is not None
                          else "? (visit counter ledu; Pinterest token vachaka count avutayi)")]
    words, where = f["blocker"]
    out.append(f"Pedda blocker: {words} — {where}" if words else "Pedda blocker: ledu")
    return out
