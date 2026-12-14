"""CSC-1: the free traffic switches that are still OFF, as ONE line inside the morning card, at most every 3 days.

Live 7 Dec: 12 listed, 0 sales, and every free traffic switch still off. The owner sees one short line naming
only the switches still off, each with one short "why"; the line disappears when all of them are on.
  /site auto on      -> the website pages go live (Google can find them)
  /channel @name     -> new listings + free samples post to the buyer channel
  Pinterest token    -> pins bring buyers (a GitHub Secret, never typed in chat)
"""
import contextvars
import datetime as dt
import os

import gumroad_autolist as auto

EVERY_DAYS = 7   # B11-E-1: a repeating reminder at most once a week
SHOWN_KEY = "traffic_line_shown"
RENDERED = contextvars.ContextVar("traffic_line_rendered", default=None)


def off_switches(db_path=None, env=None):
    """[(switch, why)] for the free traffic switches that are still off, in the order the owner should do them."""
    import public_channel
    import site_seo
    env = os.environ if env is None else env
    out = []
    if not site_seo.auto_on(db_path):
        out.append(("/site auto on", "website Google lo kanipistundi"))
    if not public_channel.username(db_path):
        out.append(("/channel @name", "kotha listings channel lo free ga velthayi"))
    if not (str(env.get("PINTEREST_ACCESS_TOKEN", "")).strip() and str(env.get("PINTEREST_BOARD_ID", "")).strip()):
        out.append(("Pinterest token GitHub Secrets lo", "pins tho buyers vastaru"))
    return out


def _day(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return auto.local_day(now)


def line(db_path=None, now=None, env=None):
    """The card line, or '' when every switch is on or the line was shown less than 3 days ago."""
    off = off_switches(db_path, env)
    if not off:
        return ""
    last = auto.get(SHOWN_KEY, None, db_path)
    today = _day(now)
    if isinstance(last, str):
        try:
            if (dt.date.fromisoformat(today) - dt.date.fromisoformat(last)).days < EVERY_DAYS:
                return ""
        except ValueError:
            pass
    rendered = RENDERED.get()
    if rendered is not None:
        rendered.add(today)
    return "Traffic OFF: " + ", ".join(f"{switch} ({why})" for switch, why in off)


def mark_shown(days, db_path=None):
    """Only a card that was really delivered starts the 3-day wait."""
    for day in sorted(days or ()):
        auto.put(SHOWN_KEY, day, db_path)


def add_to(lines, db_path=None, now=None):
    """Join the line into the card (last line when the card already has 4+ lines; it stays <= 5 lines)."""
    try:
        traffic = line(db_path, now)
    except Exception:
        traffic = ""
    if traffic:
        if len(lines) >= 4:
            lines[-1] += "; " + traffic
        else:
            lines.append(traffic)
    return lines


def delivered(sent, db_path=None):
    """After the card send: start the 3-day wait only when the card really went out."""
    if sent:
        mark_shown(RENDERED.get(), db_path)
    return sent
