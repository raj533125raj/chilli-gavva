"""Public holidays for the free 2027 calendars: United States, United Kingdom, Canada, Australia and India.

Only days that were read in an official list. The lists and the day they were read are in SOURCES and in
docs/U3-HOLIDAYS.md. Rules (Easter, "third Monday") are tested against the official 2025 and 2026 dates.
India has no rule here: its festival days are copied from the government's own order for 2027.

  holidays(country, year=2027) -> [Holiday(day, name, kind, where)], sorted by day
      kind  'day'  the holiday itself        'off'  the free weekday given for a holiday on a weekend
      where ''     the whole country         else   the part of the country
"""
import calendar
from collections import namedtuple
from datetime import date, timedelta

Holiday = namedtuple("Holiday", "day name kind where")
READ_ON = "24 December 2026"
COUNTRIES = {"us": "United States", "uk": "United Kingdom", "ca": "Canada", "au": "Australia", "in": "India"}
SOURCES = {
    "us": ("US Office of Personnel Management, federal holidays",
           "https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/"),
    "uk": ("GOV.UK, bank holidays", "https://www.gov.uk/bank-holidays"),
    "ca": ("Bank of Canada holiday schedule, and Government of Canada, general holidays",
           "https://www.bankofcanada.ca/press/upcoming-events/bank-of-canada-holiday-schedule/"),
    "au": ("Government lists of New South Wales, Queensland, Western Australia and South Australia",
           "https://www.nsw.gov.au/about-nsw/public-holidays"),
    "in": ("Government of India, DoPT order F.No.12/2/2023-JCA of 16 July 2026, Annexure I",
           "https://documents.doptcirculars.nic.in/D2/D02est/Holiday%20list%202027Cj0HU.PDF"),
}
# One short true line for the foot of the page.
NOTES = {
    "us": "Federal holidays. States and employers can differ.",
    "uk": "Bank holidays. Days marked with a place are for that place only.",
    "ca": "Federal general holidays. Provinces have more days of their own.",
    "au": "Days shared by the NSW, Queensland, WA and SA lists. Check your state for more.",
    "in": "Central government list for Delhi offices. Id, Muharram and Milad depend on the moon.",
}
IN_2027 = ((1, 26, "Republic Day"), (3, 10, "Id-ul-Fitr"), (3, 23, "Holi"), (3, 26, "Good Friday"), (4, 15, "Ram Navami"),
           (4, 19, "Mahavir Jayanti"), (5, 17, "Id-ul-Zuha (Bakrid)"), (5, 20, "Buddha Purnima"), (6, 16, "Muharram"),
           (8, 15, "Independence Day"), (8, 15, "Milad-un-Nabi"), (8, 25, "Janmashtami"), (10, 2, "Gandhi Jayanti"),
           (10, 9, "Dussehra"), (10, 29, "Diwali"), (11, 14, "Guru Nanak's Birthday"), (12, 25, "Christmas Day"))


def easter(year):
    """Easter Sunday of the western churches (Gregorian calendar, anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e, f = b // 4, b % 4, (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def nth(year, month, weekday, n):
    """The n-th weekday (0 = Monday) of a month; n = -1 is the last one."""
    days = [d for d in calendar.Calendar().itermonthdates(year, month) if d.month == month and d.weekday() == weekday]
    return days[n - 1 if n > 0 else n]


def _us(year):
    fixed = ((date(year, 1, 1), "New Year's Day"), (date(year, 6, 19), "Juneteenth"), (date(year, 7, 4), "Independence Day"),
             (date(year, 11, 11), "Veterans Day"), (date(year, 12, 25), "Christmas Day"))
    out = [Holiday(d, n, "day", "") for d, n in fixed]
    for d, n in fixed:   # Saturday -> the Friday before, Sunday -> the Monday after
        off = d - timedelta(1) if d.weekday() == 5 else d + timedelta(1) if d.weekday() == 6 else None
        if off and off.year == year:
            out.append(Holiday(off, n, "off", ""))
    new_year = date(year + 1, 1, 1)
    if new_year.weekday() == 5:
        out.append(Holiday(date(year, 12, 31), "New Year's Day", "off", ""))
    for month, weekday, n, name in ((1, 0, 3, "Martin Luther King Jr. Day"), (2, 0, 3, "Washington's Birthday"), (5, 0, -1, "Memorial Day"),
                                    (9, 0, 1, "Labor Day"), (10, 0, 2, "Columbus Day"), (11, 3, 4, "Thanksgiving Day")):
        out.append(Holiday(nth(year, month, weekday, n), name, "day", ""))
    return out


def _next_free(day, taken):
    while day.weekday() > 4 or day in taken:
        day += timedelta(1)
    return day


def _uk(year):
    sunday = easter(year)
    ni, scot, not_scot = "Northern Ireland", "Scotland", "not Scotland"
    out = [Holiday(sunday - timedelta(2), "Good Friday", "day", ""), Holiday(sunday + timedelta(1), "Easter Monday", "day", not_scot),
           Holiday(nth(year, 5, 0, 1), "Early May bank holiday", "day", ""), Holiday(nth(year, 5, 0, -1), "Spring bank holiday", "day", ""),
           Holiday(nth(year, 8, 0, 1), "Summer bank holiday", "day", scot), Holiday(nth(year, 8, 0, -1), "Summer bank holiday", "day", not_scot)]
    for group in (((1, 1, "New Year's Day", ""), (1, 2, "2 January", scot)), ((3, 17, "St Patrick's Day", ni),), ((7, 12, "Orangemen's Day", ni),),
                  ((11, 30, "St Andrew's Day", scot),), ((12, 25, "Christmas Day", ""), (12, 26, "Boxing Day", ""))):
        days = [date(year, m, d) for m, d, _n, _w in group]
        taken = {d for d in days if d.weekday() < 5}
        for day, (_m, _d, name, where) in zip(days, group):
            out.append(Holiday(day, name, "day", where))
            if day.weekday() > 4:
                off = _next_free(day, taken)
                taken.add(off)
                out.append(Holiday(off, name, "off", where))
    return out


def _ca(year):
    """The ten federal general holidays. For a day on a weekend the employer chooses the free day, so none is printed."""
    victoria = date(year, 5, 24)
    victoria -= timedelta(victoria.weekday())   # the Monday on or before 24 May
    rows = [(date(year, 1, 1), "New Year's Day"), (easter(year) - timedelta(2), "Good Friday"), (victoria, "Victoria Day"),
            (date(year, 7, 1), "Canada Day"), (nth(year, 9, 0, 1), "Labour Day"),
            (date(year, 9, 30), "Day for Truth and Reconciliation"), (nth(year, 10, 0, 2), "Thanksgiving Day"),
            (date(year, 11, 11), "Remembrance Day"), (date(year, 12, 25), "Christmas Day"), (date(year, 12, 26), "Boxing Day")]
    return [Holiday(d, n, "day", "") for d, n in rows]


# The free days given for a weekend holiday are copied from the state lists, not computed: the states differ.
AU_OFF = {2027: ((4, 26, "Anzac Day", "NSW, Queensland, WA"), (12, 27, "Christmas Day", ""), (12, 28, "Boxing Day", ""))}


def _au(year):
    sunday = easter(year)
    rows = [(date(year, 1, 1), "New Year's Day"), (_next_free(date(year, 1, 26), ()), "Australia Day"),
            (sunday - timedelta(2), "Good Friday"), (sunday + timedelta(1), "Easter Monday"), (date(year, 4, 25), "Anzac Day"),
            (date(year, 12, 25), "Christmas Day"), (date(year, 12, 26), "Boxing Day")]
    return [Holiday(d, n, "day", "") for d, n in rows] + [
        Holiday(date(year, m, d), n, "off", w) for m, d, n, w in AU_OFF.get(year, ())]


def _in(year):
    if year != 2027:
        raise ValueError("India: only the official list of 2027 was read")
    return [Holiday(date(year, m, d), n, "day", "") for m, d, n in IN_2027]


def holidays(country, year=2027):
    return sorted({"us": _us, "uk": _uk, "ca": _ca, "au": _au, "in": _in}[country](year), key=lambda h: (h.day, h.kind, h.name, h.where))


def in_month(country, month, year=2027):
    return [h for h in holidays(country, year) if h.day.month == month]


def label(holiday):
    """What stands in the day box."""
    return ("Day off: " if holiday.kind == "off" else "") + holiday.name + (f" ({holiday.where})" if holiday.where else "")
