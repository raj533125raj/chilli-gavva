"""The free 2027 calendar shelf: /calendar-2027/ and one page for each month, with PDFs to print.

The PDFs are drawn here (pdf_design) and committed in site_assets/calendar-2027 by tools/make_u3_assets.py; the site
build only copies them. Holidays come from holidays_2027 (official lists only), all other dates from Python's calendar.
"""
import calendar
from datetime import date, timedelta

import holidays_2027 as hol
import pdf_design as pd

YEAR = 2027
ROOT = "calendar-2027"
SIZES = ("A4", "Letter")
STARTS = {"sunday": 6, "monday": 0}
MONTHS = [calendar.month_name[m] for m in range(1, 13)]
SLUGS = [m.lower() for m in MONTHS]
M = 30
S = pd.STYLES["A"]
FOOT = "Free page from Chilli Gavva  ·  for personal use"
CAP_MM = 0.727 * 0.3528   # height of a printed digit in mm for each pt of font size
WALL_PT, BOX_PT = 16, 26  # digits of at least 4 mm: readable from one metre
# How each country usually prints its calendar: (first day of the week, paper).
COUNTRY_STYLE = {"us": ("sunday", "Letter"), "uk": ("monday", "A4"), "ca": ("sunday", "Letter"), "au": ("monday", "A4"), "in": ("sunday", "A4")}


# ---- drawing ------------------------------------------------------------------------------------------
def _pdf(size, wide=False):
    pdf = pd.Pdf(size, footer="", style="A")
    pdf.auto_notes = False
    if wide:
        pdf.w, pdf.h = pdf.h, pdf.w
    return pdf


def _foot(pdf, note=""):
    pdf.text(M, 18, FOOT, 8, color=S["muted"])
    if note:
        lines, size = pd.fit_text(note, 8, pdf.w - 2 * M - 200, False, 1, 6)
        pdf.text_right(pdf.w - M, 18, lines[0], size, color=S["muted"])


def _day_head(pdf, x, y, col, first, size=11, height=20, letters=None):
    for i, name in enumerate(pd.weekdays(first)):
        pdf.text_center(x + (i + 0.5) * col, y - height + 6, name[:letters] if letters else name, size, True, S["accent"])


def _names(pdf, x, y, width, room, names, size=10.5):
    """Holiday names in a day box: whole words, smaller until every line fits. Never cut."""
    while True:
        lines = [line for n in names for line in pd.wrap_text(n, size, width, True)]
        if (len(lines) * (size + 1.6) <= room and all(pd.text_width(l, size, True) <= width for l in lines)) or size <= 5:
            break
        size -= 0.25
    for i, line in enumerate(lines):
        pdf.text(x, y + (len(lines) - 1 - i) * (size + 1.6), line, size, True, "#a13a22")


def _grid(pdf, month, first, x, top, width, bottom, number, holidays=(), labels=True):
    """One month as boxes. Weekends are shaded, holiday names stand at the bottom of their box."""
    weeks = pd.month_weeks(YEAR, month, first)
    col, row = width / 7, (top - bottom) / len(weeks)
    weekend = [i for i, n in enumerate(pd.weekdays(first)) if n in ("Sat", "Sun")]
    for r, week in enumerate(weeks):
        for c, day in enumerate(week):
            bx, by = x + c * col, top - (r + 1) * row
            if day and c in weekend:
                pdf.fill(bx, by, col, row, S["weekend"])
            pdf.rect(bx, by, col, row, color=S["muted"] if day else S["line"], width=0.7)
            if day:
                here = [h for h in holidays if h.day.day == day]
                pdf.text(bx + 6, by + row - number * 0.727 - 6, str(day), number, True, "#a13a22" if here else S["ink"])
                if here and labels:
                    _names(pdf, bx + 5, by + 6, col - 10, row - number * 0.727 - 14, [hol.label(h) for h in here])


def _title(pdf, text, right="", size=34):
    y = pdf.h - M - size * 0.75
    pdf.text(M, y, text, size, True, S["accent"])
    if right:
        pdf.text_right(pdf.w - M, y, right, size * 0.8, True, S["muted"])
    return y - 14


def month_page(pdf, month, first, notes=False, country=""):
    pdf.new_page()
    top = _title(pdf, MONTHS[month - 1], (hol.COUNTRIES[country] + "  " if country else "") + str(YEAR), 38)
    days = hol.in_month(country, month) if country else ()
    width = pdf.w - 2 * M
    bottom = 34
    if notes:
        bottom = pdf.h * 0.40
        names = ("This month matters", "Notes")
        half = (width - 20) / 2
        for n, name in enumerate(names):
            x = M + n * (half + 20)
            pdf.text(x, bottom - 26, name, 12, True, S["accent"])
            y = bottom - 52
            while y >= 36:
                if n == 0:
                    pdf.box(x, y + 4, 10, S["accent"])
                pdf.line(x + (16 if n == 0 else 0), y, x + half, y, color=S["line"], width=0.8)
                y -= 23
    _day_head(pdf, M, top, width / 7, first, 12)
    _grid(pdf, month, first, M, top - 22, width, bottom, BOX_PT, days)
    _foot(pdf, hol.NOTES[country] if country else "")


def draw_month(size, month, first, notes=False, country=""):
    pdf = _pdf(size, wide=not notes)
    month_page(pdf, month, first, notes, country)
    return pdf


def draw_book(size, first, notes=False, country=""):
    pdf = _pdf(size, wide=not notes)
    for month in range(1, 13):
        month_page(pdf, month, first, notes, country)
    return pdf


def _small_month(pdf, month, first, x, y, w, h, number, marked=()):
    pdf.text(x, y - 14, MONTHS[month - 1], 15, True, S["accent"])
    col, head = w / 7, 37
    weeks = pd.month_weeks(YEAR, month, first)
    row = (h - head) / 6
    _day_head(pdf, x, y - 14, col, first, 9, 22, 1)
    weekend = [i for i, n in enumerate(pd.weekdays(first)) if n in ("Sat", "Sun")]
    for i in weekend:
        pdf.fill(x + i * col, y - head - row * len(weeks), col, row * len(weeks), S["weekend"])
    for r, week in enumerate(weeks):
        for c, day in enumerate(week):
            if not day:
                continue
            mx, my = x + (c + 0.5) * col, y - head - (r + 0.5) * row
            on = day in marked
            if on:
                pdf.round_rect(mx - col / 2 + 1, my - row / 2 + 0.7, col - 2, row - 1.4, 4, fill="#a13a22")
            pdf.text_center(mx, my - number * 0.36, str(day), number, True, "#ffffff" if on else S["ink"])


def draw_year(size, first, country=""):
    """Wall page: digits of 4 mm. With a country: smaller months, the holidays marked and listed below."""
    pdf = _pdf(size)
    pdf.new_page()
    top = _title(pdf, str(YEAR), hol.COUNTRIES[country] if country else "", 40 if not country else 30)
    rows = sorted({(h.day, hol.label(h)) for h in hol.holidays(country)}) if country else []
    half = (len(rows) + 1) // 2
    bottom = 34 if not country else 48 + half * 11.5
    gap = 12
    w, h = (pdf.w - 2 * M - 2 * gap) / 3, (top - bottom - 3 * 10) / 4
    for month in range(1, 13):
        c, r = (month - 1) % 3, (month - 1) // 3
        _small_month(pdf, month, first, M + c * (w + gap), top - r * (h + 10), w, h, WALL_PT if not country else 11,
                     {d.day for d, _n in rows if d.month == month})
    col = (pdf.w - 2 * M) / 2
    for n, (day, name) in enumerate(rows):
        x, y = M + (n // half) * col, bottom - 16 - (n % half) * 11.5
        pdf.text(x, y, f"{day:%a} {day.day} {day:%b}", 8.5, True, "#a13a22")
        lines, fs = pd.fit_text(name, 8.5, col - 74, False, 1, 6)
        pdf.text(x + 64, y, lines[0], fs, color=S["ink"])
    _foot(pdf, hol.NOTES[country] if country else "")
    return pdf


def draw_quarters(size, first):
    """Three months on one page, four pages for the year."""
    pdf = _pdf(size)
    for start in (1, 4, 7, 10):
        pdf.new_page()
        top = _title(pdf, f"{MONTHS[start - 1]} to {MONTHS[start + 1]}", str(YEAR), 24)
        h = (top - 34 - 2 * 12) / 3
        for n in range(3):
            y = top - n * (h + 12)
            pdf.text(M, y - 15, MONTHS[start - 1 + n], 15, True, S["accent"])
            _day_head(pdf, M, y - 16, (pdf.w - 2 * M) / 7, first, 9.5, 22)
            _grid(pdf, start + n, first, M, y - 40, pdf.w - 2 * M, y - h, 14)
        _foot(pdf)
    return pdf


# ---- the list of files --------------------------------------------------------------------------------
def files():
    """{file name without .pdf: (pages, draw)} of every PDF on the shelf."""
    out = {}
    for start, first in STARTS.items():
        for size in SIZES:
            tail = f"{start}-{size}"
            out[f"2027-year-{tail}"] = (1, lambda s=size, f=first: draw_year(s, f))
            out[f"2027-three-months-{tail}"] = (4, lambda s=size, f=first: draw_quarters(s, f))
            out[f"2027-12-months-{tail}"] = (12, lambda s=size, f=first: draw_book(s, f))
            out[f"2027-12-months-notes-{tail}"] = (12, lambda s=size, f=first: draw_book(s, f, True))
            for n, slug in enumerate(SLUGS, 1):
                out[f"{slug}-2027-{tail}"] = (1, lambda s=size, f=first, m=n: draw_month(s, m, f))
                out[f"{slug}-2027-notes-{tail}"] = (1, lambda s=size, f=first, m=n: draw_month(s, m, f, True))
    for code, (start, _paper) in COUNTRY_STYLE.items():
        first = STARTS[start]
        for size in SIZES:
            out[f"2027-holidays-{code}-year-{size}"] = (1, lambda s=size, f=first, c=code: draw_year(s, f, c))
            out[f"2027-holidays-{code}-12-months-{size}"] = (12, lambda s=size, f=first, c=code: draw_book(s, f, False, c))
    return out


# ---- the pages ----------------------------------------------------------------------------------------
def _sunday(month, n):
    return pd_date(hol.nth(YEAR, month, 6, n))


def pd_date(day):
    return f"{day:%A}, {day.day} {day:%B}"


_easter = hol.easter(YEAR)
# (what happens, how to use it, steps, words to choose the guide). Dates are computed, never typed.
TEXT = {
    1: ("The first working week begins on Monday, 4 January. Offices and schools start again, yearly bills arrive, and many people write down what they want to do "
        "differently. It is also the month in which most appointments of the year are made: the dentist, the car check, the first school evening.",
        "Do not fill the page on the first day. Write the fixed dates in pen and your plans in pencil. A plan that is still there on the last day of January is worth "
        "more than ten that ended in the first week. Leave one evening of every week empty for whatever comes up.",
        ("Copy the birthdays and yearly renewals from last year's calendar.", "Mark the day your pay arrives and the days your fixed bills leave.",
         "Choose one habit and put a small cross in the box on each day you did it."), ("new year", "budget", "habit")),
    2: (f"February is the shortest month and it fits into exactly four weeks this year: it starts on a Monday and ends on a Sunday. Valentine's Day is {pd_date(date(YEAR, 2, 14))}. "
        "With only twenty working days, a bill or a deadline at the end of the month comes sooner than it feels.",
        "A month of four whole weeks is good for a small test. Try one change from Monday to Sunday, four times: a list for meals, a fixed evening for paperwork, or a "
        "month in which you only buy what is on the list. The page shows at a glance how each of the four weeks went.",
        ("Count the working days before you promise a date to a client or a teacher.", "Give each of the four weeks one task in the margin.",
         "On the last Sunday look back at January and February together and cross out what no longer matters."), ("no-spend", "week", "habit")),
    3: (f"March changes the clocks in many places: by the current rules on {_sunday(3, 2)}, in most of the United States and on {_sunday(3, -1)}, in the United Kingdom. "
        f"Easter is early this year. Good Friday falls on {pd_date(_easter - timedelta(2))}, and Easter Sunday on {pd_date(_easter)}, so the school break may come earlier than you expect.",
        "The first three months are over at the end of this page. That makes it a good place for a short check: what did you plan in January, and what is really happening? "
        "Move what still counts to April and let the rest go. For students, count back from the exam dates now, while there is still time to spread the work.",
        ("Write the clock change on the evening before, not on the Sunday itself.", "Mark the days on which schools and offices are closed around Easter.",
         "Put a one-hour check of the first quarter in the last week."), ("study", "exam", "budget")),
    4: (f"Easter Monday was still in March this year, so April has long working weeks in many countries. In the United States the usual day for the federal tax return is in the middle of the month; "
        "check the official date for your case. In Australia, Anzac Day is on Sunday, 25 April. In India, Ram Navami and Mahavir Jayanti fall in this month.",
        "April suits work that needs several quiet weeks: papers, a big clean-up, a course. Block the same two hours every week and treat them like an appointment. "
        "If you plan a summer trip, write the last day for booking and the last day for free cancelling next to each other. The two dates are easy to mix up.",
        ("Collect the papers you need in the first week, so the last week is only for checking.", "Choose one room or one drawer for each weekend.",
         "Write the return date of everything you book."), ("bill", "clean", "invoice")),
    5: (f"May has several free Mondays: {pd_date(hol.nth(YEAR, 5, 0, 1))} and {pd_date(hol.nth(YEAR, 5, 0, -1))} in the United Kingdom, Victoria Day on 24 May in Canada, and Memorial Day on 31 May in the United States. "
        f"Mother's Day in the United States, Canada and Australia is {_sunday(5, 2)}. In many places this is also the month of exams and graduation.",
        "Because the free days sit at both ends of the month, the weeks between them are full. Look at the page before you accept a new date and count the days that are really "
        "free. For exams, write the topics into the boxes from the exam day backwards. The first day of study is then a fact and no longer a feeling.",
        ("Draw a line through every day you are away or closed.", "Put exam dates in first, then study blocks, then everything else.",
         "Order cards and gifts a week before the day you need them."), ("exam", "study", "deadline")),
    6: (f"June is the middle of the year. Father's Day is {_sunday(6, 3)}, in the United States, Canada and the United Kingdom. Juneteenth, on 19 June, is a Saturday, and the federal day off is the Friday before. "
        "School ends in many places in this month or the next, and the summer plan for children has to stand before that.",
        "Half a year is enough to see a pattern. Take the pages from January to May and count: how many weeks went as planned? Which day was always too full? Then plan the second half "
        "with fewer things on that day. It is a quiet way to improve a year without starting again from nothing.",
        ("Write down three things that are done. They are easy to forget.", "Plan child care or camps week by week, with names in the boxes.",
         "Check yearly costs that are due in summer and set money aside."), ("sinking", "yearly", "review")),
    7: ("July begins the second half of the year. Canada Day is on Thursday, 1 July. Independence Day in the United States is on a Sunday, so the federal day off is Monday, 5 July. In the northern half of "
        "the world it is holiday season, while Australia is in the middle of its winter and of its school year.",
        "If you travel, this page can hold the whole trip: the day of the journey, the address of each night, and the day you are back at work. Leave the first day after a trip free "
        "for washing, post and shopping. If you stay at home, use the slow weeks for one thing that never fits elsewhere, such as sorting photos or old papers.",
        ("Write the trip in one colour from the first to the last day.", "Note who waters the plants and who has the key.",
         "Pay the bills that fall into the trip before you leave."), ("pack", "travel", "home")),
    8: (f"August is the last summer month in the north and the time to get ready for school. In England, Wales and Northern Ireland the summer bank holiday is {pd_date(hol.nth(YEAR, 8, 0, -1))}; in Scotland it is "
        f"{pd_date(hol.nth(YEAR, 8, 0, 1))}. In India, Independence Day on 15 August is a Sunday.",
        "School things are easier to pay for in three small trips than in one large one. Write one list for each child, cross out what is still good from last year, and spread the rest "
        "over the month. Move bedtime a little earlier in the last ten days. A row of boxes on the wall helps children to see when school begins.",
        ("Mark the first day of school and count ten days back.", "Give each shopping trip its own box and its own limit.",
         "Write new timetables, clubs and phone numbers on the back."), ("school", "student", "study")),
    9: (f"For many families September feels more like a new year than January does. Schools and courses begin, clubs start again and the evenings get shorter in the north. Labor Day in the United States and "
        f"Labour Day in Canada are on {pd_date(hol.nth(YEAR, 9, 0, 1))}. Canada also keeps 30 September as the National Day for Truth and Reconciliation.",
        "New timetables rarely fit together at the first try. Put school, work and travel times on one page for two weeks and look for the evening when three things happen at once. "
        "Change one of them early, while there is still room. After that, the month becomes calm by itself.",
        ("Write regular dates once, in the first week, with an arrow through the month.", "Keep one evening a week without any fixed date.",
         "Set a day for the first check of school costs."), ("weekly", "student", "routine")),
    10: (f"October starts the last quarter. Thanksgiving in Canada and Columbus Day in the United States are both on {pd_date(hol.nth(YEAR, 10, 0, 2))}. In India, Gandhi Jayanti, Dussehra and Diwali are all in this month. "
         f"Clocks in the United Kingdom go back on {_sunday(10, -1)}, by the current rule, which is also Halloween.",
         "There are now three months left, which is enough to finish one real thing. Choose it and write its last step in a box in December. Then place the steps in between on this page and the next one. "
         "It is also a good month to begin a small gift list, because spreading the cost over ten weeks is lighter than one weekend in December.",
         ("Pick one goal to finish and let the others wait for 2028.", "Write a name and an idea for each gift, and tick what you have.",
          "Test heaters, lights and smoke alarms before the cold weeks."), ("gift", "sinking", "goal")),
    11: (f"Clocks in most of the United States go back on {_sunday(11, 1)}, by the current rule. Veterans Day and Remembrance Day are on Thursday, 11 November, and Thanksgiving in the United States is on {pd_date(hol.nth(YEAR, 11, 3, 4))}. "
         "The weeks after that are full of offers, and it is easy to buy something only because a clock is running.",
         "Use the page to slow that down. Write each thing you would like to buy in a box one week ahead. If you still want it when the day comes, buy it. For guests, count back from the meal: "
         "shopping, cleaning, a list of who brings what. Three short evenings are easier than one long night.",
         ("Write a limit for gifts at the top of the page before the offers start.", "Mark the last posting days for parcels that go far.",
          "Ask at work now which days in December are free."), ("spending", "gift", "invoice")),
    12: ("Christmas Day is a Saturday and Boxing Day a Sunday this year. The United Kingdom and the four Australian states whose lists we read give Monday, 27 December and Tuesday, 28 December as free days. In the "
         "United States the federal day off is Friday, 24 December. Check your own work contract, because offices and shops differ.",
         "Keep this page simple. Write only visits, travel and the days when you cook, and leave the rest white. Between the holidays, take one hour with all twelve pages. Copy birthdays, renewals and "
         "good habits into the calendar for 2028, and throw away the plans you no longer want. The new year then starts with less paper.",
         ("Put the last working day in first and plan back from it.", "Write who is with whom on which day, so nobody is counted twice.",
          "Move the dates that come back every year into next year's calendar."), ("new year", "gift", "review")),
}
NEXT = {1: ("printables", "monthly-budget"), 2: ("printables", "habit-grid"), 3: ("tools", "study-hours-planner"), 4: ("printables", "cleaning-list"),
        5: ("printables", "study-timetable"), 6: ("tools", "sinking-fund-calculator"), 7: ("printables", "packing-list"), 8: ("tools", "study-timetable-maker"),
        9: ("printables", "week-planner"), 10: ("printables", "goal-page"), 11: ("printables", "bill-list"), 12: ("tools", "savings-goal-date")}
PRINT = "Print at 100 %. Choose “landscape” if your printer does not do it by itself, and take thicker paper for the wall."
FAQ = (("Which week start should I take?", "Take the one you are used to. Sunday is common in the United States and Canada, Monday in Europe and Australia. The dates are the same."),
       ("Which paper size do I have?", "US Letter is usual in the United States and Canada. Almost everywhere else the paper in the printer is A4."),
       ("Where do the holidays come from?", "From the official lists of each country, read on " + hol.READ_ON + ". States, provinces and employers can have other days, so check your own."),
       ("May I print more than one copy?", "Yes, as many as you like for your home, your class or your desk. Please do not sell the files."))


def month_facts(month):
    """One sentence with the numbers of the month."""
    last = calendar.monthrange(YEAR, month)[1]
    a, b = date(YEAR, month, 1), date(YEAR, month, last)
    work = sum(date(YEAR, month, d).weekday() < 5 for d in range(1, last + 1))
    return (f"{MONTHS[month - 1]} {YEAR} has {last} days. It starts on a {a:%A} and ends on a {b:%A}, with {work} days from Monday to Friday.")


def own_words(month):
    text = TEXT[month]
    return len(" ".join((month_facts(month), text[0], text[1]) + text[2]).split())


def _label(start, size):
    return f"{start.capitalize()} start, {'US Letter' if size == 'Letter' else size}"


def _copy(ctx, name, slug):
    import site_extras as sx
    link = sx.copy_asset(ctx, f"{ROOT}/{name}", f"{slug}/{name}")
    if not link:
        raise sx.PageProblem(slug, name + " missing")
    return link


def _buttons(ctx, slug, stem):
    import site_extras as sx
    out = ""
    for start in STARTS:
        for size in reversed(SIZES):
            link = _copy(ctx, f"{stem}-{start}-{size}.pdf", slug)
            out += f'<a class="button{" second" if out else ""}" href="{sx.e(link)}" download>{sx.e(_label(start, size))}</a>'
    return '<p class="acts">' + out + "</p>"


def _links_row(name, links):
    import site_extras as sx
    return "<tr><th scope=\"row\">" + sx.e(name) + "</th><td>" + " · ".join(f'<a href="{sx.e(u)}" download>{sx.e(t)}</a>' for t, u in links) + "</td></tr>"


def _table(rows):
    return '<div class="result scroll"><table>' + "".join(rows) + "</table></div>"


def _holiday_table(month=None):
    import site_extras as sx
    rows = ""
    for code, name in hol.COUNTRIES.items():
        found = hol.in_month(code, month) if month else hol.holidays(code)
        text = "; ".join(f"{h.day:%a} {h.day.day} {h.day:%b}: {hol.label(h)}" for h in found) or "no day in this list"
        rows += f'<tr><th scope="row">{sx.e(name)}</th><td>{sx.e(text)}</td></tr>'
    return '<div class="result scroll"><table>' + rows + "</table></div>"


def month_page_html(ctx, month):
    import site_extras as sx
    slug, name, base = f"{ROOT}/{SLUGS[month - 1]}", MONTHS[month - 1], ctx["base"]
    url, stem, text = f"{base}/{slug}/", f"{SLUGS[month - 1]}-2027", TEXT[month]
    picture = _copy(ctx, f"{stem}.jpg", slug)
    title = f"{name} 2027 Calendar: Free Printable PDF"
    desc = f"Free printable {name} 2027 calendar with big boxes or a notes area. Sunday or Monday start, A4 and US Letter, no sign-up."
    notes = [(_label(s, z), _copy(ctx, f"{stem}-notes-{s}-{z}.pdf", slug)) for s in STARTS for z in reversed(SIZES)]
    year = f"{base}/{ROOT}/"
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="800" height="618" alt="{sx.e(name)} 2027 calendar page"><div>'
            + "<p><strong>Big boxes, one page.</strong> Choose your week start and paper:</p>" + _buttons(ctx, slug, stem)
            + f"<p>{sx.e(month_facts(month))}</p></div></div>"
            + _table([_links_row("With notes and a list", notes)])
            + f'<section class="about-tool"><h2>What happens in {name}</h2><p>{sx.e(text[0])}</p><h2>How to use the page</h2><p>{sx.e(text[1])}</p><ol>'
            + "".join(f"<li>{sx.e(s)}</li>" for s in text[2]) + f"</ol><p>{sx.e(PRINT)}</p></section>"
            + f"<h2>Public holidays in {name} 2027</h2>" + _holiday_table(month)
            + f'<p>The calendars with holidays printed in are on the <a href="{sx.e(year)}#holidays">2027 calendar page</a>.</p>')
    product = sx.pick_product(ctx["models"], ("2027", "planner", "calendar"), "planners-2027")
    body += sx.product_card(product, "printable", stem, "When you want more than a calendar")
    others = [(f"{base}/{ROOT}/{SLUGS[n - 1]}/", f"{MONTHS[n - 1]} 2027") for n in (month - 1, month + 1) if 1 <= n <= 12]
    body += "<h2>More months</h2><ul>" + "".join(f'<li><a href="{sx.e(u)}">{sx.e(t)}</a></li>' for u, t in others) + f'<li><a href="{sx.e(year)}">The whole year 2027</a></li></ul>'
    body += sx.faq_html(FAQ[:2] + FAQ[3:])
    image = sx.copy_asset(ctx, f"share/calendar-{SLUGS[month - 1]}.jpg", f"{slug}/share.jpg")
    work = {"@context": "https://schema.org", "@type": "CreativeWork", "name": title, "url": url, "description": desc, "image": picture,
            "encodingFormat": "application/pdf", "isAccessibleForFree": True}
    sx.write_page(ctx, slug, title, desc, body, [("2027 calendars", year), (f"{name} 2027", url)], image, (work, sx.faq_schema(FAQ[:2] + FAQ[3:])))
    ctx["items"].append(dict(kind="calendar", slug=SLUGS[month - 1], title=title, line=f"{name} on one page, with big boxes or with notes.",
                             topic="planners-2027", picture=image, link=url))
    return url


def year_page_html(ctx, months):
    """months = [(number, url)] of the month pages that were made."""
    import site_extras as sx
    base, url = ctx["base"], f"{ctx['base']}/{ROOT}/"
    picture = _copy(ctx, "2027-year.jpg", ROOT)
    title, desc = "Free Printable 2027 Calendars With Holidays (PDF)", ("Free 2027 calendars to print: whole year, three months or one month a page, with US, UK, "
                                                                       "Canada, Australia or India holidays. A4 and Letter.")
    pick = lambda stem: [(_label(s, z), _copy(ctx, f"{stem}-{s}-{z}.pdf", ROOT)) for s in STARTS for z in reversed(SIZES)]
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="600" height="776" alt="The year 2027 on one page"><div>'
            + "<p><strong>The whole year on one page.</strong> The numbers are large enough to read from across a desk:</p>" + _buttons(ctx, ROOT, "2027-year")
            + '<p><a href="#holidays"><strong>With public holidays</strong> for the US, UK, Canada, Australia or India</a></p>'
            + "<p>2027 has 365 days. It starts on a Friday and ends on a Friday, and Easter Sunday is on 28 March. Free for personal use, with no sign-up.</p></div></div>"
            + "<h2>More ways to see the year</h2>" + _table([_links_row("Three months on a page", pick("2027-three-months")), _links_row("12 pages, big boxes", pick("2027-12-months")),
                                                            _links_row("12 pages with notes", pick("2027-12-months-notes"))])
            + '<h2 id="holidays">With public holidays</h2>')
    rows = []
    for code, name in hol.COUNTRIES.items():
        links = []
        for what, words in (("year", "one page"), ("12-months", "12 pages")):
            for size in SIZES:
                links.append((f"{words}, {'US Letter' if size == 'Letter' else size}", _copy(ctx, f"2027-holidays-{code}-{what}-{size}.pdf", ROOT)))
        rows.append(_links_row(name, links))
    body += _table(rows) + "<h2>One month on a page</h2>" + sx.tiles(
        [(u, f"{MONTHS[n - 1]} 2027", "Big boxes or notes, four files each.", sx.item_picture(ctx, u)) for n, u in months]).replace("<h2>", "<h3>").replace("</h2>", "</h3>")
    body += ('<section class="about-tool"><h2>Which calendar for which place?</h2>'
             "<p>The year page belongs on a wall or inside a cupboard door: it answers the question “which day is that?” in a second. Three months on a page suit a project, a school term or a "
             "pregnancy, because the next weeks are always in sight. One month on a page is for a family or a small team, where everyone needs room to write.</p>"
             "<p>Print the month you are in and the one after it, not all twelve. Dates change, and a fresh page is easier to read than one with five corrections. Keep old pages in a folder. "
             "In December they show you what the year was really made of.</p><p>" + sx.e(PRINT) + "</p></section>"
             "<h2>All public holidays in our 2027 calendars</h2>" + _holiday_table()
             + "<ul>" + "".join(f'<li>{sx.e(hol.COUNTRIES[c])}: {sx.e(hol.NOTES[c])} Source: <a rel="noopener" href="{sx.e(link)}">{sx.e(name)}</a>.</li>'
                                for c, (name, link) in hol.SOURCES.items()) + "</ul>")
    body += sx.product_card(sx.pick_product(ctx["models"], ("2027", "planner", "calendar"), "planners-2027"), "printable", "calendar-2027", "When you want more than a calendar")
    body += sx.faq_html(FAQ)
    image = sx.copy_asset(ctx, "share/calendar-year.jpg", f"{ROOT}/share.jpg")
    items = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": f"{MONTHS[m - 1]} 2027 calendar", "url": u} for n, (m, u) in enumerate(months, 1)]}
    sx.write_page(ctx, ROOT, title, desc, body, [("2027 calendars", url)], image, (items, sx.faq_schema(FAQ)))
    ctx["items"].append(dict(kind="calendar", slug="year", title=title, line="The year, three months or one month a page, with holidays of five countries.",
                             topic="planners-2027", picture=image, link=url))
    return url


def build_pages(ctx):
    if ROOT in ctx["skip"]:
        return []
    months = [(n, month_page_html(ctx, n)) for n in range(1, 13) if f"{ROOT}/{SLUGS[n - 1]}" not in ctx["skip"]]
    return [year_page_html(ctx, months)] + [u for _n, u in months]
