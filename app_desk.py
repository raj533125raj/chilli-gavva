"""Chat V1's part of the daily robot run (cowork_channel.PARTS calls run once; message_diet asks for one evening line)."""


def run(db_path=None, now=None):
    """The Draft id of today's year planner, or None (switch OFF, day full, or all editions done)."""
    import planner_2027_shop
    return planner_2027_shop.queue(db_path, now)


def evening_line(db_path=None, now=None):
    import gumroad_autolist as auto
    import guardrails
    from pathlib import Path
    if not Path(db_path or guardrails.DB_PATH).is_file():
        return ""
    with guardrails.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='year_planner_drafts'").fetchone():
            return ""
        row = conn.execute("SELECT edition FROM year_planner_drafts WHERE day=?", (auto.local_day(now),)).fetchone()
    if not row:
        return ""
    import planner_2027_shop
    return f"Planner: {planner_2027_shop.title(row[0])} Draft ready, /list lo choodandi."


def mark_reported(db_path=None):
    return None          # the line belongs to its day; tomorrow it is gone by itself
