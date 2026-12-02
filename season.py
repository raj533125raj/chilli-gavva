"""season.py — COC-1 Season watcher: a FIXED buyer calendar (no web, no scraping).

Seasons (month/day, inclusive; a season may cross the new year):
  new-year   1 Dec - 31 Jan   new-year planners + budgets
  tax        1 Jan - 28 Feb   tax / expense trackers
  school     1 Jul - 31 Aug   back-to-school + teacher planners
  holiday    1 Oct - 30 Nov   holiday planning + gift budgets
  steady     every month      freelance + ADHD (never pushed ahead of a season, never dropped)

Priority window: products must be ready and listed BEFORE buyers search, so a season gets priority from
6 weeks before it starts until 2 weeks before it ends ("2-6 weeks before the season"). Inside that window:
  * the niche agents (niche_topics) get the season's ideas first on their own night,
  * the Captain's marketing jobs put in-season listed packs first (after the brand-new ones),
  * the Sunday card shows one line: "Season: new-year planners (next 4 weeks)".
"""
import datetime as dt
import re

LEAD_DAYS = 42        # priority starts 6 weeks before the season
STOP_DAYS = 14        # and stops 2 weeks before the season ends

SEASONS = [
    {"key": "new-year", "label": "new-year planners", "start": (12, 1), "end": (1, 31),
     "niches": ["niche_planners_2027", "niche_budget_sheets"],
     "words": r"new[- ]year|20\d\d planner|year planner|yearly|annual|goal|budget|digital planner",
     "ideas": {
         "niche_planners_2027": ["new-year 2027 goal and monthly planner for adults restarting their routines in "
                                 "January, with a year overview and 12 monthly calendar pages"],
         "niche_budget_sheets": ["new-year 2027 monthly budget spreadsheet for adults setting a fresh money plan "
                                 "in January, with yearly overview and monthly sheets"],
     }},
    {"key": "tax", "label": "tax and expense trackers", "start": (1, 1), "end": (2, 28),
     "niches": ["niche_freelancer_trackers", "niche_budget_sheets"],
     "words": r"\btax|expense|receipt|deduct|mileage",
     "ideas": {
         "niche_freelancer_trackers": ["yearly expense and receipt tracker spreadsheet for freelancers getting "
                                       "their records ready for tax time, with monthly totals by category"],
         "niche_budget_sheets": ["household expense tracker spreadsheet for adults sorting last year's receipts "
                                 "and bills by category before tax time"],
     }},
    {"key": "school", "label": "back-to-school and teacher planners", "start": (7, 1), "end": (8, 31),
     "niches": ["niche_planners_2027", "niche_adhd_planners"],
     "words": r"school|teacher|student|classroom|semester|lesson|academic",
     "ideas": {
         "niche_planners_2027": ["academic year planner for classroom teachers from August to July with lesson "
                                 "goals, key school dates and monthly calendar pages"],
         "niche_adhd_planners": ["back-to-school routine planner for students who like short, clear pages for "
                                 "homework, focus blocks and weekly check-ins"],
     }},
    {"key": "holiday", "label": "holiday planning and gift budgets", "start": (10, 1), "end": (11, 30),
     "niches": ["niche_budget_sheets", "niche_planners_2027"],
     "words": r"holiday|gift|christmas|festive|seasonal|party",
     "ideas": {
         "niche_budget_sheets": ["holiday gift budget spreadsheet for families listing every person, gift idea "
                                 "and spending limit in one place"],
         "niche_planners_2027": ["holiday season planner for busy families with gift lists, event dates and a "
                                 "December calendar page"],
     }},
]
STEADY = {"label": "freelance and ADHD planners", "niches": ["niche_freelancer_trackers", "niche_adhd_planners"]}


def _today(today=None):
    if today is None:
        return dt.datetime.now(dt.timezone.utc).date()
    return today.date() if isinstance(today, dt.datetime) else today


def dates(season, today=None):
    """(start, end) of the season occurrence that is current or next for today."""
    today = _today(today)
    for year in (today.year - 1, today.year, today.year + 1):
        start = dt.date(year, *season["start"])
        end_year = year + 1 if season["end"] < season["start"] else year
        end = dt.date(end_year, *season["end"])
        if end - dt.timedelta(days=STOP_DAYS) >= today:
            return start, end
    raise ValueError("season calendar error")


def window(season, today=None):
    """(first, last) day of the priority window of the current/next occurrence."""
    start, end = dates(season, today)
    return start - dt.timedelta(days=LEAD_DAYS), end - dt.timedelta(days=STOP_DAYS)


def active(today=None):
    """Seasons whose priority window contains today, soonest start first."""
    today = _today(today)
    found = []
    for season in SEASONS:
        first, last = window(season, today)
        if first <= today <= last:
            found.append(season)
    return sorted(found, key=lambda s: dates(s, today)[0])


def weeks_left(season, today=None):
    today = _today(today)
    return max(1, (window(season, today)[1] - today).days // 7)


def line(today=None):
    """One weekly card line, or "" when no season is in its window."""
    now = active(today)
    if not now:
        return ""
    first = now[0]
    return f"Season: {first['label']} (next {weeks_left(first, today)} weeks)"


def niche_priority(niche, today=None):
    """True when this niche agent belongs to an in-season niche today."""
    return any(niche in s["niches"] for s in active(today))


def ideas_for(niche, today=None):
    """In-season product ideas for a niche agent (fixed list), most urgent season first."""
    out = []
    for s in active(today):
        out += s["ideas"].get(niche, [])
    return out


def in_season(text, today=None):
    """True when a product title / tags match a season in its priority window."""
    low = str(text or "").lower()
    return any(re.search(s["words"], low) for s in active(today))
