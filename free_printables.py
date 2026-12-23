"""Free one-page printables of the public site: A4 and US Letter PDFs, each on its own page.

The PDFs are drawn here with the shop's own PDF writer (pdf_design) and committed in site_assets/printables by
tools/make_site_assets.py, together with a picture of the page. The site build only copies them: publish.yml has no
picture tools. A free page is never a page of a paid pack: it is drawn separately and says which pack goes further.
"""
import calendar
from datetime import date

import pdf_design as pd

SIZES = ("A4", "Letter")
M = pd.MARGIN
ROW = 21
STYLE = pd.STYLES["A"]


# ---- drawing ------------------------------------------------------------------------------------------
def _start(size, title, subtitle):
    pdf = pd.Pdf(size, footer="", style="A")
    pdf.auto_notes = False
    pdf.new_page()
    top = pd._header(pdf, title, subtitle)
    pdf.text(M, 26, "Free page from Chilli Gavva  ·  for personal use", 8, color=STYLE["muted"])
    return pdf, top


def _table(pdf, x, top, width, bottom, cols, rows=None, row_h=ROW, first=None):
    """Ruled table that fills the space down to `bottom`. cols = [(name, share)], first = texts of column one."""
    total = sum(s for _n, s in cols)
    rows = rows or int((top - 20 - bottom) // row_h)
    row_h = (top - 20 - bottom) / rows
    pdf.fill(x, top - 20, width, 20, STYLE["accent"])
    left = x
    edges = [x]
    for name, share in cols:
        w = width * share / total
        lines, size = pd.fit_text(name, 9.5, w - 8, True, 1, 7)
        pdf.text(left + 5, top - 14, lines[0], size, True, STYLE["on_accent"])
        left += w
        edges.append(left)
    for r in range(rows):
        y = top - 20 - (r + 1) * row_h
        if r % 2:
            pdf.fill(x, y, width, row_h, "#f1f6f6")
        if first and r < len(first):
            pdf.text(x + 5, y + row_h / 2 - 3.5, first[r], 9.5, color=STYLE["ink"])
    for r in range(rows + 1):
        y = top - 20 - r * row_h
        pdf.line(x, y, x + width, y, color=STYLE["line"], width=0.6)
    for edge in edges:
        pdf.line(edge, top - 20, edge, top - 20 - rows * row_h, color=STYLE["line"], width=0.6)
    return top - 20 - rows * row_h


def _lines(pdf, x, top, width, bottom, title, boxes=False, step=ROW):
    pdf.text(x, top - 12, title, 11, True, STYLE["accent"])
    y = top - 20 - step
    while y >= bottom - 0.5:
        if boxes:
            pdf.box(x, y + 4, 10, STYLE["accent"])
        pdf.line(x + (16 if boxes else 0), y, x + width, y, color=STYLE["line"])
        y -= step


def _checks(pdf, x, top, width, title, items, blanks, step):
    pdf.text(x, top - 12, title, 11, True, STYLE["accent"])
    y = top - 20 - step
    for item in list(items) + [""] * blanks:
        pdf.box(x, y + 3, 10, STYLE["accent"])
        if item:
            pdf.text(x + 17, y + 4, item, 10, color=STYLE["ink"])
        pdf.line(x + 17, y, x + width, y, color=STYLE["line"], width=0.4)
        y -= step
    return y


def _fields(pdf, top, names):
    """One line of 'Name ______' fields. Returns the y below."""
    width = (pdf.w - 2 * M - 16 * (len(names) - 1)) / len(names)
    for n, name in enumerate(names):
        x = M + n * (width + 16)
        pdf.text(x, top - 12, name, 10, True, STYLE["ink"])
        pdf.line(x + pd.text_width(name, 10, True) + 6, top - 14, x + width, top - 14, color=STYLE["muted"])
    return top - 30


def draw_calendar(size, first=6):
    pdf, top = _start(size, "2027", "Year at a glance  ·  week starts on " + ("Sunday" if first == 6 else "Monday"))
    names = pd.weekdays(first)
    gap, cols, rows = 18, 3, 4
    w = (pdf.w - 2 * M - gap * (cols - 1)) / cols
    h = (top - 44 - gap * (rows - 1)) / rows
    for month in range(1, 13):
        c, r = (month - 1) % cols, (month - 1) // cols
        x, y = M + c * (w + gap), top - r * (h + gap)
        pdf.text(x, y - 13, calendar.month_name[month], 13, True, STYLE["accent"])
        cell, line = w / 7, (h - 36) / 6
        for i, name in enumerate(names):
            if name in ("Sat", "Sun"):
                pdf.fill(x + i * cell, y - h + 2, cell, h - 20, STYLE["weekend"])
            pdf.text_center(x + (i + 0.5) * cell, y - 29, name[:2], 7.5, True, STYLE["muted"])
        for n, week in enumerate(pd.month_weeks(2027, month, first)):
            for i, day in enumerate(week):
                if day:
                    pdf.text_center(x + (i + 0.5) * cell, y - 36 - (n + 0.65) * line, str(day), 9.5, color=STYLE["ink"])
    return pdf


def draw_budget(size):
    pdf, top = _start(size, "Monthly budget", "One page for one month: plan first, then write what really happened.")
    top = _fields(pdf, top, ["Month", "Money left from last month"])
    w = pdf.w - 2 * M
    y = _table(pdf, M, top, w, top - 20 - 4 * ROW, [("Income", 4), ("Planned", 2), ("Real", 2)], 4)
    y = _table(pdf, M, y - 14, w, y - 34 - 8 * ROW, [("Fixed bills", 3), ("Due day", 1), ("Planned", 2), ("Real", 2)], 8,
               first=["Rent or mortgage", "Electricity", "Water", "Internet and phone", "Insurance", "Transport"])
    y = _table(pdf, M, y - 14, w, 118, [("Spending that changes", 4), ("Planned", 2), ("Real", 2)],
               first=["Food", "Household", "Clothes", "Going out", "Gifts"])
    for n, name in enumerate(("Income", "Minus all spending", "Left for savings or debt")):
        bw = (w - 24) / 3
        x = M + n * (bw + 12)
        pdf.round_rect(x, 48, bw, 56, 8, fill="#e6f2f1")
        pdf.text(x + 10, 88, name, 9.5, True, STYLE["accent"])
        pdf.line(x + 10, 60, x + bw - 10, 60, color=STYLE["muted"])
    return pdf


def draw_habit(size):
    pdf, top = _start(size, "Habit grid", "Colour one box for each day you did it. An empty box is only an empty box.")
    top = _fields(pdf, top, ["Month", "Why I do this"])
    name_w, days = 118, 31
    cell = (pdf.w - 2 * M - name_w) / days
    rows = 12
    bottom = 190
    line = (top - 22 - bottom) / rows
    for d in range(days):
        x = M + name_w + d * cell
        if d % 2 == 0:
            pdf.fill(x, bottom, cell, top - 22 - bottom, "#f1f6f6")
        pdf.text_center(x + cell / 2, top - 14, str(d + 1), 7.5, True, STYLE["muted"])
    pdf.text(M, top - 14, "Habit", 9.5, True, STYLE["accent"])
    for r in range(rows + 1):
        pdf.line(M, top - 22 - r * line, pdf.w - M, top - 22 - r * line, color=STYLE["line"])
    for d in range(days + 1):
        x = M + name_w + d * cell
        pdf.line(x, top - 22, x, bottom, color=STYLE["line"], width=0.5)
    half = (pdf.w - 2 * M - 20) / 2
    _lines(pdf, M, 172, half, 52, "What made it easy")
    _lines(pdf, M + half + 20, 172, half, 52, "What I change next month")
    return pdf


def draw_week(size):
    pdf, top = _start(size, "Week planner", "Three things that count, seven days, one list for later.")
    top = _fields(pdf, top, ["Week of", "This week I want to"])
    w = pdf.w - 2 * M
    _lines(pdf, M, top, w, top - 20 - 3 * ROW, "Three things that count", True)
    top -= 100
    gap = 12
    bw, bh = (w - gap) / 2, (top - 48 - 3 * gap) / 4
    for n, day in enumerate(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Later or next week")):
        x, y = M + (n % 2) * (bw + gap), top - (n // 2) * (bh + gap)
        pdf.round_rect(x, y - bh, bw, bh, 8, fill="#f1f6f6" if n in (5, 6) else "#ffffff", stroke=STYLE["line"])
        pdf.text(x + 10, y - 16, day, 10.5, True, STYLE["accent"])
        yy = y - 22 - ROW
        while yy > y - bh + 6:
            pdf.line(x + 10, yy, x + bw - 10, yy, color=STYLE["line"])
            yy -= ROW
    return pdf


def draw_debt(size):
    pdf, top = _start(size, "Debt payoff chart", "One debt, twenty steps. Colour a step each time a twentieth of the debt is paid.")
    top = _fields(pdf, top, ["Debt", "Start balance"])
    top = _fields(pdf, top, ["One step = balance divided by 20", "Yearly rate"])
    w = pdf.w - 2 * M
    chart_w = w * 0.4
    step = (top - 70) / 20
    for n in range(20):
        y = 50 + n * step
        pdf.rect(M + 34, y, chart_w - 34, step, color=STYLE["accent"], width=0.9)
        pdf.text_right(M + 28, y + step - 9, f"{(n + 1) * 5}%", 8.5, True, STYLE["muted"])
    x = M + chart_w + 22
    _table(pdf, x, top - 8, w - chart_w - 22, 50, [("Date", 2), ("Paid", 2), ("Balance left", 3)])
    return pdf


def draw_savings(size):
    pdf, top = _start(size, "52-week savings chart", "Week 1 is one step, week 52 is 52 steps. You choose what one step is worth.")
    top = _fields(pdf, top, ["I save for", "One step is worth"])
    w, cols, rows = pdf.w - 2 * M, 6, 9
    cw, ch = w / cols, (top - 112) / rows
    for n in range(52):
        c, r = n % cols, n // cols
        x, y = M + c * cw, top - (r + 1) * ch
        pdf.round_rect(x + 3, y + 3, cw - 6, ch - 6, 7, fill="#ffffff", stroke=STYLE["accent"], width=0.9)
        pdf.text(x + 11, y + ch - 17, f"Week {n + 1}", 8, color=STYLE["muted"])
        pdf.text_center(x + cw / 2, y + ch / 2 - 13, str(n + 1), 17, True, STYLE["accent"])
    pdf.round_rect(M, 48, w, 46, 8, fill="#e6f2f1")
    pdf.text(M + 14, 74, "All 52 weeks together are 1,378 steps.", 11, True, STYLE["ink"])
    pdf.text(M + 14, 58, "Hard month? Colour the small weeks first and keep the large ones for later. The order is up to you.", 9, color=STYLE["muted"])
    return pdf


def draw_bills(size):
    pdf, top = _start(size, "Bill list", "Every bill once. Tick the month when it is paid.")
    w = pdf.w - 2 * M
    rows = int((top - 20 - 50) // 26)
    months = [m[0] for m in calendar.month_abbr[1:]]
    _table(pdf, M, top, w, 50, [("Bill", 7), ("Due day", 3), ("Amount", 3.4)] + [(m, 1.15) for m in months], rows)
    return pdf


def draw_jobs(size):
    pdf, top = _start(size, "Job application list", "One line for each application, so no follow-up gets lost.")
    w = pdf.w - 2 * M
    y = _table(pdf, M, top, w, 170, [("Date", 1.5), ("Company", 3), ("Role", 3), ("Where I saw it", 2.4), ("Follow up on", 2), ("Status", 2)],
               int((top - 190) // 27))
    half = (w - 20) / 2
    _lines(pdf, M, y - 16, half, 50, "Follow up this week", True)
    _lines(pdf, M + half + 20, y - 16, half, 50, "Questions for the next interview")
    return pdf


def draw_study(size):
    pdf, top = _start(size, "Study timetable", "Fill the fixed lessons first, then two or three study blocks a day.")
    top = _fields(pdf, top, ["Term", "Next exam"])
    w = pdf.w - 2 * M
    hours = [f"{h:02d}:00" for h in range(8, 22)]
    y = _table(pdf, M, top, w, 170, [("Time", 1.2)] + [(d, 2) for d in pd.weekdays(0)], len(hours), first=hours)
    half = (w - 20) / 2
    _lines(pdf, M, y - 16, half, 50, "Topics for this week", True)
    _lines(pdf, M + half + 20, y - 16, half, 50, "Dates and deadlines")
    return pdf


def draw_goal(size):
    pdf, top = _start(size, "Goal page", "One goal on one page. Small steps with a date are easier to start.")
    w = pdf.w - 2 * M
    _lines(pdf, M, top, w, top - 20 - 2 * 24, "My goal in one sentence", step=24)
    top -= 86
    half = (w - 20) / 2
    _lines(pdf, M, top, half, top - 20 - 3 * 24, "Why it matters to me", step=24)
    _lines(pdf, M + half + 20, top, half, top - 20 - 3 * 24, "How I know it is done", step=24)
    top -= 112
    y = _table(pdf, M, top, w, 190, [("Small step", 6), ("By when", 2), ("Done on", 2)], int((top - 210) // 27))
    _lines(pdf, M, y - 16, half, 50, "What could get in the way", step=24)
    _lines(pdf, M + half + 20, y - 16, half, 50, "What I do then", step=24)
    return pdf


def draw_cleaning(size):
    pdf, top = _start(size, "Cleaning list", "Small jobs most days, bigger jobs in turns. Add your own on the empty lines.")
    w = (pdf.w - 2 * M - 24) / 2
    x2 = M + w + 24
    blocks = [("Every day", ["Make the beds", "Dishes and sink", "Wipe the table", "Ten-minute tidy-up", "Take out the rubbish"], 1),
              ("Every week", ["Bathroom", "Vacuum the floors", "Mop the floors", "Change bed sheets", "Dust", "Laundry", "Clean the mirrors"], 2),
              ("Every month", ["Clean the fridge", "Wash the windows", "Clean the oven", "Under the furniture", "Descale the kettle"], 2),
              ("Every season", ["Sort the wardrobe", "Wash the curtains", "Clean behind appliances", "Turn the mattress"], 2)]
    step = min(32, (top - 50 - 44) / 18.4)
    y = _checks(pdf, M, top, w, blocks[0][0], *blocks[0][1:], step)
    _checks(pdf, M, y - 2, w, blocks[1][0], *blocks[1][1:], step)
    y = _checks(pdf, x2, top, w, blocks[2][0], *blocks[2][1:], step)
    _checks(pdf, x2, y - 2, w, blocks[3][0], *blocks[3][1:], step)
    return pdf


def draw_packing(size):
    pdf, top = _start(size, "Packing list", "Tick once when you put it out, and once when it is in the bag.")
    top = _fields(pdf, top, ["Trip", "Dates"])
    w = (pdf.w - 2 * M - 24) / 2
    x2 = M + w + 24
    step = min(32, (top - 50 - 44) / 18.4)
    y = _checks(pdf, M, top, w, "Papers and money", ["Passport or ID", "Tickets", "Bank cards", "Insurance papers", "Address of the stay"], 1, step)
    _checks(pdf, M, y - 2, w, "Clothes", ["Underwear and socks", "Shirts and tops", "Trousers or skirts", "Sweater or jacket", "Sleepwear", "Shoes", "Swimwear"], 2, step)
    y = _checks(pdf, x2, top, w, "Bathroom", ["Toothbrush and paste", "Soap and shampoo", "Sun cream", "Hairbrush", "Glasses or lenses"], 2, step)
    _checks(pdf, x2, y - 2, w, "Bag for the way", ["Phone and charger", "Headphones", "Water bottle", "Snacks", "Book", "Keys"], 2, step)
    return pdf


FILES = [("calendar-2027", "calendar-2027-sunday", lambda s: draw_calendar(s, 6)), ("calendar-2027", "calendar-2027-monday", lambda s: draw_calendar(s, 0)),
         ("monthly-budget", "monthly-budget", draw_budget), ("habit-grid", "habit-grid", draw_habit), ("week-planner", "week-planner", draw_week),
         ("debt-payoff-chart", "debt-payoff-chart", draw_debt), ("52-week-savings-chart", "52-week-savings-chart", draw_savings),
         ("bill-list", "bill-list", draw_bills), ("job-application-list", "job-application-list", draw_jobs), ("study-timetable", "study-timetable", draw_study),
         ("goal-page", "goal-page", draw_goal), ("cleaning-list", "cleaning-list", draw_cleaning), ("packing-list", "packing-list", draw_packing)]


# ---- the pages ----------------------------------------------------------------------------------------
def P(slug, title, short, line, topic, product, guide, desc, text, use, faq):
    return dict(slug=slug, title=title, short=short, line=line, topic=topic, product=product, guide=guide, desc=desc, text=text,
                use=use, faq=faq)


PRINT_STEPS = ("Open the A4 file in most countries, or the US Letter file in the United States and Canada.",
               "In the print window choose “Actual size” or 100%, portrait, and one page per sheet.",
               "Print one copy first. A clean copy in a plastic sleeve can be used again with a wipe-off pen.")

PRINTABLES = [
    P("calendar-2027", "Printable 2027 Calendar on One Page (PDF)", "2027 calendar", "The whole year on one page, Sunday or Monday start.",
      "planners-2027", ("2027", "planner", "calendar"), ("2027", "planner"),
      "Free printable 2027 calendar on one page. Sunday or Monday start, A4 and US Letter PDF, no sign-up.",
      ("All twelve months of 2027 on one sheet, with the weekends shaded. It is made for the wall, the inside of a cupboard door or the "
       "first page of a folder: you see the year at once instead of turning pages.",
       "The page has dates only. Public holidays are not printed, because they differ from country to country; mark your own with a pen. "
       "January 2027 begins on a Friday and the year has 365 days."),
      ("Circle the fixed dates first: birthdays, school breaks, renewals and trips.",
       "Use one colour for each person or subject, and write the colours at the bottom.",
       "Look at the page at the start of each month and move the next dates to your week page."),
      (("Which file should I take?", "Take the one with the week start you are used to. The dates are the same in both."),
       ("Are holidays included?", "No. Holidays depend on the country, so the page leaves room for yours."))),
    P("monthly-budget", "Printable Monthly Budget Sheet (PDF)", "Monthly budget sheet", "Income, bills and spending for one month on one page.",
      "budget", ("budget", "expense"), ("budget", "expense"),
      "Free printable monthly budget sheet: income, fixed bills and changing spending on one page. A4 and US Letter PDF, no sign-up.",
      ("One page for one month. At the top is the money that comes in, in the middle the bills that stay the same, and below them the "
       "spending that changes. Each line has a planned and a real column, so the page shows where the month went another way.",
       "The three boxes at the bottom hold the only sum you need: income, minus all spending, is what is left for savings or debt."),
      ("Fill in the planned column before the month starts. Last month's bank list helps.",
       "Write the real numbers once a week. Five minutes are enough when it is only one week.",
       "At the end compare both columns and change only one or two plans for the next month."),
      (("What if my income changes every month?", "Plan with the lowest month of the last few. More money can then go to savings or debt."),
       ("Where do yearly bills go?", "Divide them by twelve and write the part under fixed bills."))),
    P("habit-grid", "Printable Monthly Habit Tracker Grid (PDF)", "Habit grid", "Twelve habits, thirty-one days, one box a day.",
      "planners-2027", ("habit", "routine"), ("habit", "routine"),
      "Free printable habit tracker: twelve habits and thirty-one days on one page. A4 and US Letter PDF, no sign-up.",
      ("A grid with twelve lines for habits and one box for every day of the month. It works for any month: in a short month the last boxes "
       "simply stay empty.",
       "Below the grid are two short lists. One is for what made a habit easy, the other for what you want to change next month. "
       "They are often more useful than the number of filled boxes."),
      ("Start with two or three habits, not twelve. Empty lines are fine.",
       "Write habits you can answer with yes or no, such as “walk ten minutes”.",
       "Keep the page where the habit happens: at the mirror, the kettle or the desk."),
      (("What if I miss a day?", "Leave the box empty and go on the next day. The page is a record, not a grade."),
       ("Can I track something weekly?", "Yes. Colour only the day it was done, and leave the others empty."))),
    P("week-planner", "Printable Weekly Planner on One Page (PDF)", "Week planner", "Three things that count and seven days on one page.",
      "planners-2027", ("weekly", "week", "planner"), ("week", "planner"),
      "Free printable weekly planner: three main things, seven days and a list for later. A4 and US Letter PDF, no sign-up.",
      ("A week without hours: three lines for the things that count, a box for each day, and one box for everything that can wait. "
       "It has no dates, so a page works for any week of the year.",
       "The box for later is there on purpose. A list with a place for “not this week” makes it easier to keep the seven days short."),
      ("Write the three things first, before the days fill up.",
       "Put fixed appointments in the day boxes, then give each of the three things a day.",
       "On the last day move what is open to the new page, or cross it out."),
      (("Does the week start on Sunday or Monday?", "The boxes begin with Monday. Saturday and Sunday are shaded."),
       ("How many pages do I need?", "One for each week. Print four or five for a month."))),
    P("debt-payoff-chart", "Printable Debt Payoff Chart to Colour (PDF)", "Debt payoff chart", "Twenty steps from the start balance to zero.",
      "debt-payoff", ("debt", "snowball"), ("debt", "snowball"),
      "Free printable debt payoff chart: twenty steps to colour and a payment list. A4 and US Letter PDF, no sign-up.",
      ("One page for one debt. The tower on the left has twenty steps, and each step is a twentieth of the start balance. The list on the "
       "right is for the date, the payment and the balance that is left.",
       "Colouring a step is a small thing, but it shows a long payoff in pieces you can see. The page only records; it does not say which debt "
       "to pay first or when you will be done."),
      ("Divide the start balance by 20 and write the result in the line for one step.",
       "Write every payment in the list, with the new balance from your statement.",
       "Colour a step when the balance has gone down by one more step."),
      (("What about interest?", "Use the balance from your statement. It already has the interest in it."),
       ("I have several debts. What now?", "Print one page for each debt and put the one you pay extra on at the front."))),
    P("52-week-savings-chart", "Printable 52-Week Savings Chart (PDF)", "52-week savings chart", "Fifty-two boxes; you choose what a step is worth.",
      "budget", ("saving", "sinking", "budget"), ("saving", "sinking"),
      "Free printable 52-week savings chart. You choose what one step is worth. A4 and US Letter PDF, no sign-up.",
      ("The chart has a box for each week of the year. Week 1 stands for one step, week 2 for two steps, and so on up to 52. You decide "
       "what one step is worth, so the chart fits a small or a larger budget.",
       "All 52 weeks together are 1,378 steps. If one step is 0.50, the total is 689. If that is too much, "
       "choose a smaller step or colour every second week."),
      ("Write what you save for and what one step is worth at the top.",
       "Once a week put the money aside and colour the box.",
       "The large weeks are at the end of the year. If those months are full, do some of them early."),
      (("Do I have to go in order?", "No. Any week can be coloured in any order, the total stays the same."),
       ("Can I start in the middle of the year?", "Yes. The weeks are only numbered, they have no dates."))),
    P("bill-list", "Printable Bill Tracker for the Year (PDF)", "Bill list", "Every bill once, twelve boxes to tick.",
      "budget", ("bill", "subscription", "budget"), ("bill", "subscription"),
      "Free printable bill tracker: every bill, its due day and twelve months to tick. A4 and US Letter PDF, no sign-up.",
      ("Each bill gets one line with its due day and amount, followed by a box for each month. One look shows what is paid this month and what "
       "is still open.",
       "The list is also useful once a year. When all bills are on one page, it is easy to see which ones you forgot about, which went up, and "
       "which you no longer need."),
      ("Go through three months of bank lists and write every bill that comes back.",
       "Sort them by due day, so that you can work from top to bottom.",
       "Tick the month when the bill is paid, not when it arrives."),
      (("How do I mark a bill that comes twice a year?", "Cross out the months without a bill. Only the open boxes then need a tick."),
       ("Should I write account numbers here?", "Better not. The name of the bill is enough, and the page may hang where others see it."))),
    P("job-application-list", "Printable Job Application Tracker (PDF)", "Job application list", "Company, role, follow-up day and status in one list.",
      "job-search", ("application", "job", "resume"), ("job", "resume", "interview"),
      "Free printable job application tracker with follow-up dates and interview questions. A4 and US Letter PDF, no sign-up.",
      ("A list for every application you send: the date, the company, the role, where you saw it, the day to follow up and the status. "
       "When a company calls, you know at once which role it is about.",
       "Below the list are two short parts for this week: the follow-ups that are due and the questions you want to ask in the next interview."),
      ("Write the line on the day you apply. Later the details are hard to find.",
       "Set the follow-up day at once, for example one or two weeks later.",
       "Use short words for the status: sent, call, interview, offer, no."),
      (("Should I keep the job ad?", "Yes. Save a copy, because ads are often taken down before the interview."),
       ("What do I write after a no?", "Write “no” and the date. It keeps the open lines easy to see."))),
    P("study-timetable", "Printable Study Timetable for the Week (PDF)", "Study timetable", "Seven days from 08:00 to 21:00 with a topic list.",
      "students", ("study", "student", "college", "exam"), ("study", "student", "exam"),
      "Free printable study timetable from 08:00 to 21:00 with a topic list and deadlines. A4 and US Letter PDF, no sign-up.",
      ("A week from Monday to Sunday with one line for each hour from 08:00 to 21:00. Below it is a list for the topics of this week and "
       "a place for dates and deadlines.",
       "A timetable is easiest to keep when it is not full. Two or three study blocks a day with a break between them leave room for "
       "homework that takes longer than planned."),
      ("Fill in lessons, work and travel first. What is left is your real study time.",
       "Give each block a subject and one topic, such as “History: chapter 4”.",
       "Keep one block a week free for what did not get done."),
      (("How long should a block be?", "Many people use 45 to 60 minutes with a short break. Try it for a week and change it if it does not suit you."),
       ("Can I use it for more than one week?", "Yes. Write the lessons in pen, print copies of that page, and use a pencil for the study blocks."))),
    P("goal-page", "Printable Goal Setting Worksheet (PDF)", "Goal page", "One goal, small steps, and a plan for hard weeks.",
      "planners-2027", ("goal", "planner", "habit"), ("goal", "planner", "habit"),
      "Free printable goal worksheet: one goal, small steps with dates and a plan for hard weeks. A4 and US Letter PDF, no sign-up.",
      ("One goal gets one page. You write it in a sentence, say why it matters, and describe how you will know that it is done. Then come "
       "small steps, each with a day.",
       "The last part asks what could get in the way and what you do then. Thinking about it early is easier than in the week when "
       "it happens."),
      ("Write a goal you can check. “Read six books by June” is easier to check than “read more”.",
       "Make the first step so small that you can do it today.",
       "Look at the page once a week and write the day when a step is done."),
      (("How many goals should I have?", "One page for each goal. Two or three pages at the same time are easier to keep than ten."),
       ("What if the goal changes?", "Take a new page and keep the old one. The finished steps still count."))),
    P("cleaning-list", "Printable House Cleaning Checklist (PDF)", "Cleaning list", "Daily, weekly, monthly and seasonal jobs.",
      "planners-2027", ("cleaning", "chore", "home maintenance", "home"), ("cleaning", "home", "chore"),
      "Free printable cleaning checklist with daily, weekly, monthly and seasonal jobs. A4 and US Letter PDF, no sign-up.",
      ("The page sorts the house into four lists: every day, every week, every month and every season. The small jobs keep the rooms "
       "usable, and the bigger ones take turns, so nothing has to be done all at once.",
       "Every list has empty lines, because each home is different. Cross out what you do not have and add what is missing."),
      ("Choose a fixed day for two or three weekly jobs instead of one long cleaning day.",
       "Write a name next to each job if you share the home.",
       "Put the page in a plastic sleeve and wipe off the ticks every week."),
      (("How long do the daily jobs take?", "That depends on the home. If the list feels long, begin with the dishes and the ten-minute tidy-up."),
       ("Is it for a flat or a house?", "Both. The empty lines are for a garden, stairs or pets."))),
    P("packing-list", "Printable Travel Packing Checklist (PDF)", "Packing list", "Papers, clothes, bathroom and the bag for the way.",
      "", ("travel", "trip", "packing"), ("travel", "trip", "packing"),
      "Free printable packing checklist: papers, clothes, bathroom and hand luggage. A4 and US Letter PDF, no sign-up.",
      ("A list for a weekend or a longer trip, in four parts: papers and money, clothes, bathroom, and the bag you keep with you on the way. "
       "The empty lines are for things only you need.",
       "Things are most often forgotten in the last hour. If you put everything out the evening before and tick it when it goes into the bag, "
       "the morning is calm."),
      ("Write the trip and the dates at the top, then look at the weather for the place.",
       "Cross out what you do not need before you start to pack.",
       "Keep papers, keys, chargers and anything you cannot do without in the bag for the way."),
      (("How many clothes should I take?", "Count the days, and plan to wash once if the trip is longer than a week."),
       ("Can I use the list again?", "Yes. Keep the used page. What you did not need is a good hint for the next trip."))),
]


def files_of(slug):
    return [name for page, name, _draw in FILES if page == slug]


def _downloads(ctx, item):
    """Copies the committed PDFs next to the page. Returns the buttons; a missing file is a reason to leave the page out."""
    import site_extras as sx
    buttons = []
    names = files_of(item["slug"])
    for name in names:
        for size in SIZES:
            link = sx.copy_asset(ctx, f"printables/{name}-{size}.pdf", f"printables/{item['slug']}/{name}-{size}.pdf")
            if not link:
                raise sx.PageProblem("printables/" + item["slug"], "PDF missing")
            label = ("US Letter" if size == "Letter" else size) + " PDF"
            if len(names) > 1:
                label = name.rsplit("-", 1)[1].capitalize() + " start, " + label
            buttons.append('<a class="button' + (" second" if buttons else "") + '" href="' + sx.e(link) + '" download>Download ' + sx.e(label) + "</a>")
    return '<p class="acts">' + "".join(buttons) + "</p>"


def printable_page(ctx, item):
    import site_extras as sx
    base, slug = ctx["base"], item["slug"]
    url = f"{base}/printables/{slug}/"
    picture = sx.copy_asset(ctx, f"printables/{slug}.jpg", f"printables/{slug}/page.jpg")
    if not picture:
        raise sx.PageProblem("printables/" + slug, "picture missing")
    # Only a pack that really fits: the topic's first pack, never a random one.
    product = sx.pick_product(ctx["models"], item["product"], item["topic"])
    guide = sx.pick_guide(ctx, item["guide"])
    body = ('<div class="sheet"><img src="' + sx.e(picture) + '" width="600" height="776" alt="' + sx.e(item["short"] + ", the printed page")
            + '"><div><p>' + sx.e(item["text"][0]) + "</p>" + _downloads(ctx, item)
            + "<p><small>One page, free for personal use. No sign-up.</small></p><p>" + sx.e(item["text"][1]) + "</p></div></div>"
            + '<section class="about-tool"><h2>How to use it</h2><ol>' + "".join(f"<li>{sx.e(s)}</li>" for s in item["use"])
            + "</ol><h2>How to print it</h2><ol>" + "".join(f"<li>{sx.e(s)}</li>" for s in PRINT_STEPS) + "</ol>"
            + (f'<p>Read next: <a href="{sx.e(guide[0])}">{sx.e(guide[1])}</a></p>' if guide else "") + "</section>"
            + sx.product_card(product, "printable", slug, "When one page is not enough") + sx.faq_html(item["faq"]))
    image = sx.copy_asset(ctx, f"share/printable-{slug}.jpg", f"printables/{slug}/share.jpg")
    work = {"@context": "https://schema.org", "@type": "CreativeWork", "name": item["title"], "url": url, "description": item["desc"],
            "image": picture, "encodingFormat": "application/pdf", "isAccessibleForFree": True}
    sx.write_page(ctx, f"printables/{slug}", item["title"], item["desc"], body,
                  [("Free printables", f"{base}/printables/"), (item["title"], url)], image, (work, sx.faq_schema(item["faq"])))
    ctx["items"].append(dict(kind="printable", slug=slug, title=item["title"], line=item["line"], topic=item["topic"], picture=image, link=url))
    return url


def build_pages(ctx):
    import site_extras as sx
    base = ctx["base"]
    made = [(p, printable_page(ctx, p)) for p in PRINTABLES if f"printables/{p['slug']}" not in ctx["skip"]]
    if not made or "printables" in ctx["skip"]:
        return []
    body = ("<p>One-page PDFs to print at home, each in A4 and US Letter. Free for personal use, with no sign-up.</p>"
            + sx.tiles([(u, p["short"], p["line"], sx.item_picture(ctx, u)) for p, u in made]))
    items = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": p["title"], "url": u} for n, (p, u) in enumerate(made, 1)]}
    hub = sx.write_page(ctx, "printables", "Free Printables: One-Page PDFs for Home and Work",
                        f"{len(made)} free one-page printables: budget, bills, habits, week plan, study, job search and a 2027 calendar. A4 and US Letter.",
                        body, [("Free printables", f"{base}/printables/")], sx.copy_asset(ctx, "share/printables.jpg", "printables/share.jpg"), (items,))
    return [hub] + [u for _p, u in made]
