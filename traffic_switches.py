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


# ---- B11-H-1: /traffic — one honest card, 4 switches ✅/❌, the exact one step for each ❌ ----------------------
CHANNEL_STEP = ('Telegram lo public channel create cheyandi → bot ni Admin ga add cheyandi → '
                '/channel @mee_channel pampandi (docs/CHANNEL-TENGLISH.md)')
PINTEREST_STEP = ('GitHub → chilli-gavva → Settings → Secrets and variables → Actions: Secret PINTEREST_ACCESS_TOKEN + '
                  'Variable PINTEREST_BOARD_ID (docs/PINTEREST-SETUP-TENGLISH.md)')
GOOGLE_STEP = ('Search Console → Add property → URL prefix → HTML tag content code copy → /google CODE pampandi '
               '(docs/GOOGLE-SEARCH-TENGLISH.md)')


def status(db_path=None, env=None):
    """[(name, on, detail_or_step)] for the four free traffic switches, read from saved facts only."""
    import public_channel
    import site_health
    import site_seo
    env = os.environ if env is None else env
    site = site_health.saved(db_path)
    url = str(site.get('url') or '').rstrip('/')
    out = []
    if site.get('state') == 'live':
        out.append(('Website', True, 'live ' + url))
    elif not site_seo.auto_on(db_path):
        out.append(('Website', False, '/site auto on pampandi (okkasari)'))
    else:
        step = site_health.missing_step(db_path) or 'robot repu site check chestundi (/site status)'
        out.append(('Website', False, step))
    name = public_channel.username(db_path)
    out.append(('Channel', bool(name), name if name else CHANNEL_STEP))
    pin = (bool(str(env.get('PINTEREST_ACCESS_TOKEN', '')).strip() and str(env.get('PINTEREST_BOARD_ID', '')).strip())
           or auto.get('optional:pinterest', False, db_path) is True)
    out.append(('Pinterest', pin, 'token + board ready' if pin else PINTEREST_STEP))
    code = auto.get('google_site_verification', '', db_path) or auto.get('google_site_file', '', db_path)
    if code and site.get('state') == 'live':
        out.append(('Search Console', True, 'code site lo undi; Google lo Verify meere okkasari nokkali'))
    elif code:
        out.append(('Search Console', False, 'code undi; website live ayyaka Search Console → Verify nokkandi'))
    else:
        out.append(('Search Console', False, GOOGLE_STEP))
    return out


def card_text(db_path=None, env=None):
    rows = status(db_path, env)
    on = sum(1 for _n, ok, _d in rows if ok)
    lines = [f"{'✅' if ok else '❌'} {name}: {detail}" for name, ok, detail in rows]   # 4 lines + Next = 5
    first = next((name for name, ok, _d in rows if not ok), None)
    lines.append(f'Next: Traffic {on}/{len(rows)} ON; ' + (f'{first} step chesi /traffic malli chudandi.' if first
                                                          else 'anni ON ✅'))
    return '\n'.join(lines)


def count_line(db_path=None, env=None):
    """Evening card part: 'Traffic 1/4 ON — /traffic' ('' when all four are ON)."""
    try:
        rows = status(db_path, env)
    except Exception:
        return ''
    on = sum(1 for _n, ok, _d in rows if ok)
    return '' if on == len(rows) else f'Traffic {on}/{len(rows)} ON — /traffic'
