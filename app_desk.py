"""Chat V1's part of the daily robot run (cowork_channel.PARTS calls run once; message_diet asks for one evening line)."""
from pathlib import Path

TOLD = "app_pages_told"           # how many free app pages the owner has heard of


def run(db_path=None, now=None):
    """The Draft id of today's year planner or offline app, or None (switches OFF, day full, or all done)."""
    import app_shop
    import planner_2027_shop
    return planner_2027_shop.queue(db_path, now) or app_shop.queue(db_path, now)


def _rows(db_path, table, column):
    import guardrails
    if not Path(db_path or guardrails.DB_PATH).is_file():
        return {}
    with guardrails.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            return {}
        return dict(conn.execute(f"SELECT {column}, day FROM {table}"))


def app_drafts(db_path=None):
    return _rows(db_path, "offline_app_drafts", "app")


def planner_drafts(db_path=None):
    return _rows(db_path, "year_planner_drafts", "edition")


def evening_line(db_path=None, now=None):
    """One short line: today's Draft, or new free app pages that the owner has not heard of."""
    import app_pages
    import app_shop
    import gumroad_autolist as auto
    import guardrails
    import planner_2027_shop
    if not Path(db_path or guardrails.DB_PATH).is_file():
        return ""
    day = auto.local_day(now)
    names = ([planner_2027_shop.title(k) for k, d in planner_drafts(db_path).items() if d == day]
             + [app_shop.title(k) for k, d in app_drafts(db_path).items() if d == day])
    if len(names) == 1:
        return f"{'App' if names[0].endswith(app_shop.WORD) else 'Planner'}: {names[0]} Draft ready, /list lo choodandi."
    if names:
        return f"{len(names)} Drafts ready (planner, app), /list lo choodandi."
    new = len(app_pages.PAGES) - int(auto.get(TOLD, 0, db_path) or 0)
    return f"Apps: {new} kotha free app pages ready, next website update lo vastayi." if new > 0 else ""


def mark_reported(db_path=None):
    """The pages are told once; a Draft line belongs to its day and is gone tomorrow by itself."""
    import app_pages
    import gumroad_autolist as auto
    auto.put(TOLD, len(app_pages.PAGES), db_path)
