"""The words of the pins (job U3): three pins for each free page, each with its own headline, title and description.

entries() -> [dict(id, page, board, season, sheet, headline, note, title, description)]. Every sentence is taken from the page itself
or from the official dates, so a pin promises nothing the page does not have. `sheet` names the picture (pin_factory).
"""
import re

import calendar_pages as cp
import free_printables
import free_tools
import holidays_2027 as hol

# board slug -> (name the owner creates, description)
BOARDS = {
    "calendars-2027": ("2027 Calendars to Print", "Free 2027 calendars to print: whole year, three months or one month a page, with and without public holidays. A4 and US Letter."),
    "budget": ("Budget Templates and Printables", "Simple budget sheets, bill lists and free calculators for one month of money on one page."),
    "debt-savings": ("Debt Payoff and Savings Trackers", "Debt payoff charts, savings challenges and sinking fund lists to colour, tick and print."),
    "job-search": ("Job Search and Resume Tips", "Resume checks, job application lists and follow-up plans for a calm job search."),
    "small-business": ("Small Business Sheets", "Invoice dates, hourly rates, client lists and order lists for freelancers and small shops."),
    "study-habits": ("Study Plans and Habit Trackers", "Study timetables, habit grids, weekly planners and home lists to print at home."),
}
TITLE_MAX, TEXT_MAX = 100, 500
TOPIC_BOARD = {"budget": "budget", "debt-payoff": "debt-savings", "job-search": "job-search", "small-business": "small-business",
               "students": "study-habits", "planners-2027": "study-habits", "": "study-habits"}
SAVINGS = re.compile(r"\b(?:saving|savings|sinking|yearly bills|yearly costs|no-spend|debt)\b", re.I)


def board_of(topic, text=""):
    if topic == "budget" and SAVINGS.search(text):
        return "debt-savings"
    if topic in ("", "planners-2027"):      # "monthly", "check" and "habit" say little: look at the subject
        for board, rx in (("job-search", r"apply|application|resume|cover letter|\bjob\b|professional summary"), ("small-business", r"event|vendor|client|invoice|freelanc"),
                          ("debt-savings", SAVINGS.pattern), ("budget", r"cost|expense|rent|bills?|spending|money|subscription|categor")):
            if re.search(rx, text, re.I):
                return board
    return TOPIC_BOARD.get(topic, "study-habits")


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join(str(text).split())) if s.strip()]


def join(*parts, limit=TEXT_MAX):
    """Whole sentences until the limit is reached; the last part always stays."""
    parts = [" ".join(str(p).split()) for p in parts if p]
    tail, out = parts[-1], ""
    for part in parts[:-1]:
        for s in sentences(part):
            if len(out) + len(s) + len(tail) + 2 > limit:
                return (out + " " + tail).strip()
            out = (out + " " + s).strip()
    return (out + " " + tail).strip()


def _pin(pid, page, board, sheet, headline, note, title, text, season=False):
    return dict(id=pid, page=page, board=board, season=season, sheet=sheet, headline=headline, note=note, title=title, description=text)


# ---- calendars ------------------------------------------------------------------------------------------
MONTH_HEAD = {
    1: ("January 2027 starts on a Friday", "Plan January on one page", "January 2027: a page with room for notes"),
    2: ("February 2027 is exactly four weeks", "Four weeks, one small test", "February 2027 with a list for what matters"),
    3: ("Easter is early: 28 March 2027", "Clock change and Easter on one page", "March 2027 with space for exam dates"),
    4: ("April 2027: long, quiet working weeks", "Print April and book two hours a week", "April 2027 page with a to-do list"),
    5: ("May 2027 is full of free Mondays", "Exams in May? Count back from here", "May 2027 with notes for family plans"),
    6: ("Half the year is done: June 2027", "June 2027 on the fridge door", "June 2027 page for the summer plan"),
    7: ("One page for the July trip", "July 2027 with big boxes", "July 2027: notes for the packing list"),
    8: ("Back to school starts in August", "August 2027: count ten days back", "August 2027 with a shopping list"),
    9: ("September is the second new year", "New timetables on one page", "September 2027 with a family list"),
    10: ("Three months left: October 2027", "October 2027, one goal to finish", "October 2027 with room for a gift list"),
    11: ("November 2027 without the rush", "Count back from the big meal", "November 2027 page with guest notes"),
    12: ("December 2027: only what matters", "Christmas 2027 is on a Saturday", "December 2027 with a visit list"),
}
COUNTRY_ADJ = {"us": "US", "uk": "UK", "ca": "Canadian", "au": "Australian", "in": "Indian"}


def _dates(rows):
    seen = dict.fromkeys(f"{h.day.day} {h.day:%B} ({h.day:%A}): {h.name}" + (" (day off)" if h.kind == "off" else "")
                         + (f", {h.where}" if h.where else "") for h in rows)
    return "; ".join(seen)


def _fit_dates(rows, room):
    """As many whole dates as fit."""
    while _dates(rows) and len(_dates(rows)) > room:
        rows = rows[:-1]
    return _dates(rows)


def calendar_pins():
    out, board = [], "calendars-2027"
    for n, (slug, name) in enumerate(zip(cp.SLUGS, cp.MONTHS), 1):
        page, text, heads = f"{cp.ROOT}/{slug}", cp.TEXT[n], MONTH_HEAD[n]
        for k, (sheet, note, title, body, tail) in enumerate((
                (f"pdf:{slug}-2027-sunday-Letter", "Free PDF, no sign-up", f"{name} 2027 calendar printable, one page with big boxes", text[0],
                 f"Free {name} 2027 calendar to print, Sunday or Monday start."),
                (f"pdf:{slug}-2027-monday-A4", "Monday or Sunday start", f"Free {name} 2027 calendar PDF, Monday start: {heads[1]}"[:100], cp.month_facts(n) + " " + text[1],
                 "Download it in A4 or US Letter."),
                (f"pdf:{slug}-2027-notes-sunday-Letter", "Calendar on top, notes below", f"{name} 2027 calendar with notes to print", " ".join(text[2]),
                 f"The {name} page has a tick list and lines for notes under the calendar. Free PDF in A4 and US Letter."))):
            out.append(_pin(f"cal-{slug}-{k + 1}", page, board, sheet, heads[k], note, title, join(body, tail), True))
    hub = cp.ROOT
    for k, (sheet, head, note, title, text) in enumerate((
            ("pdf:2027-year-sunday-Letter", "2027 on one page", "Numbers you can read from the door", "2027 calendar printable, whole year on one page",
             "The whole year 2027 on one sheet, with numbers large enough for the wall. It starts on a Friday and ends on a Friday, and Easter Sunday is on 28 March. "
             "Sunday or Monday start, A4 and US Letter. Free to print at home."),
            ("pdf:2027-12-months-monday-A4", "12 months, 12 pages", "Print one or all of them", "Printable monthly calendar 2027, 12 pages in one PDF",
             "One month on each page, with boxes that are large enough to write in. Print the month you are in and the next one: dates change, and a fresh page is easier to read. "
             "Free PDF, no sign-up."),
            ("pdf:2027-12-months-notes-sunday-Letter:9", "A 2027 calendar with room to think", "Half calendar, half notes", "2027 monthly calendar with notes section, free PDF",
             "The upper half is the month, the lower half has a tick list and lines for notes. Good for a folder, a desk or a class. Twelve pages in one file, Sunday or Monday start."))):
        out.append(_pin(f"cal-year-{k + 1}", hub, board, sheet, head, note, title, text, True))
    for k, (a, b, why) in enumerate((("January", "March", "a school term or a first plan for the year"), ("April", "June", "exams, papers and the summer plan"),
                                     ("July", "September", "travel, school things and new timetables"), ("October", "December", "one goal, a gift list and the holidays"))):
        out.append(_pin(f"cal-quarter-{k + 1}", hub, board, f"pdf:2027-three-months-{'monday-A4' if k % 2 else 'sunday-Letter'}:{k + 1}", f"{a} to {b} 2027 at one look", "Three months a page",
                        f"3 month calendar 2027 printable: {a} to {b}", f"{a}, {cp.MONTHS[cp.MONTHS.index(a) + 1]} and {b} 2027 on one sheet, so the next weeks are always in sight. "
                        f"Useful for {why}. The file has four pages, one for each quarter of the year. Free in A4 and US Letter.", True))
    for code, country in hol.COUNTRIES.items():
        rows, adj, (start, paper) = hol.holidays(code), COUNTRY_ADJ[code], cp.COUNTRY_STYLE[code]
        names = list(dict.fromkeys(h.name for h in rows))
        whole = (("year", f"2027 calendar with {adj} holidays", "All dates marked and listed", f"2027 calendar with {adj} public holidays, one page to print",
                  f"The year 2027 on one page with the public holidays of {'the ' if code in ('us', 'uk') else ''}{country} marked in red and listed below. {hol.NOTES[code]} Free PDF in A4 and US Letter."),
                 ("12-months:" + {"us": "7", "uk": "5", "ca": "10", "au": "1", "in": "3"}[code], f"{adj} holidays, already in the boxes", "12 pages, free PDF",
                  f"Printable monthly calendar 2027 with {adj} holidays", f"Twelve pages with the holiday names in the day boxes: {', '.join(names[:6])} and more. "
                  f"The week starts on {start.capitalize()}, as usual there. Checked against the official list on {hol.READ_ON}."))
        for k, (what, head, note, title, text) in enumerate(whole):
            stem, _, number = what.partition(":")
            out.append(_pin(f"cal-{code}-{k + 1}", hub, board, f"pdf:2027-holidays-{code}-{stem}-{paper}" + (":" + number if number else ""), head, note, title, text, True))
        lead = f"Public holidays {country} 2027:"
        out.append(_pin(f"cal-{code}-3", hub, board, "list:" + code, f"{country}: all public holidays 2027", "Dates from the official list", f"List of public holidays 2027, {country}",
                        lead + " " + _fit_dates(rows, 400) + ". See the page for the full list.", True))
        for month in range(1, 13):
            here = hol.in_month(code, month)
            if not here:
                continue
            first = here[0]
            tips = sentences(cp.TEXT[month][1]) + list(cp.TEXT[month][2])   # each country gets two other sentences of the month
            k = 2 * list(hol.COUNTRIES).index(code)
            own = " ".join(tips[(k + i) % len(tips)] for i in (0, 1))
            out.append(_pin(f"cal-{code}-m{month:02d}", hub, board, f"pdf:2027-holidays-{code}-12-months-{paper}:{month}",
                            f"{country}: {first.name} is on {first.day:%A}, {first.day.day} {first.day:%B}" if len(here) == 1 else f"{country}: {len(here)} dates to know in {cp.MONTHS[month - 1]} 2027",
                            f"{cp.MONTHS[month - 1]} page, free PDF",
                            f"{cp.MONTHS[month - 1]} 2027 calendar with {adj} holidays to print",
                            f"{country}, {cp.MONTHS[month - 1]} 2027: {_fit_dates(here, 230)}. " + join(own, "Free calendar page to print.", limit=240), True))
    return out


# ---- printables, tools, topics ----------------------------------------------------------------------------
# slug -> (headline, note) three times and the titles of pins 1, 2 and 3 with the words people type.
PRINTABLE = {
    "calendar-2027": (("The simplest 2027 calendar", "Dates only, free PDF"), ("Mark birthdays before January ends", "One page for the cupboard door"), ("Sunday or Monday start?", "Take the one you are used to"),
                      "Simple 2027 calendar printable without holidays", "How to use a one-page year calendar", "2027 calendar Sunday start or Monday start"),
    "monthly-budget": (("One page for a month of money", "Free budget sheet"), ("Write the plan first, then the truth", "Planned and real, side by side"), ("Income changes every month?", "Plan with the lowest one"),
                       "Monthly budget sheet printable, free PDF", "How to fill in a monthly budget sheet", "How to budget when your income changes"),
    "habit-grid": (("12 habits, 31 days, one page", "Free habit tracker"), ("Start with two habits, not twelve", "Empty lines are fine"), ("Missed a day? Leave the box empty", "And go on tomorrow"),
                   "Monthly habit tracker printable, free grid", "How to start a habit tracker and keep it", "What to do when you miss a day in your habit tracker"),
    "week-planner": (("Three things that count this week", "Free weekly planner page"), ("A box for “not this week”", "It keeps the seven days short"), ("Plan by the week, not by the hour", "No dates, use it any time"),
                     "Weekly planner printable on one page", "How to plan a week in ten minutes", "Undated weekly planner PDF to print"),
    "debt-payoff-chart": (("20 steps from debt to zero", "Free chart to colour"), ("Colour a step, see it shrink", "One page for one debt"), ("Several debts? One page each", "The extra one goes in front"),
                          "Debt payoff chart printable to colour", "How to use a debt tracker chart", "Debt tracker printable for more than one debt"),
    "52-week-savings-chart": (("52 weeks, 52 small steps", "You choose the step"), ("Do the big weeks early", "Any order works"), ("Start in any month", "The weeks have no dates"),
                              "52 week savings challenge printable, free chart", "How to do the 52 week savings challenge", "Savings chart to print: start in any month"),
    "bill-list": (("Every bill once, twelve boxes to tick", "Free bill tracker"), ("Find the bills you forgot", "Three months of bank lists"), ("Which bill is still open?", "One look at the page"),
                  "Bill tracker printable for the whole year", "How to make a list of all your bills", "Monthly bill checklist with due days"),
    "job-application-list": (("Where did I apply again?", "Free job application list"), ("Set the follow-up day at once", "On the day you apply"), ("The phone rings. Which role is it?", "Your list knows"),
                             "Job application tracker printable, free PDF", "How to keep track of job applications on paper", "Job search log with follow-up dates"),
    "study-timetable": (("A study week from 8 to 9", "Free timetable to print"), ("Lessons first, study blocks second", "One block stays free"), ("How long is a good study block?", "Try 45 to 60 minutes"),
                        "Study timetable printable for the week", "How to make a study timetable you can keep", "How long should a study session be?"),
    "goal-page": (("One goal gets one page", "Free goal worksheet"), ("Make the first step tiny", "Small enough for today"), ("What if a hard week comes?", "Write that plan now"),
                  "Goal setting worksheet printable, free PDF", "How to write a goal you can check", "Goal planner page with a plan for hard weeks"),
    "cleaning-list": (("Daily, weekly, monthly, seasonal", "Free cleaning checklist"), ("Two jobs a day, no cleaning day", "Share it with names"), ("Clean home, short list", "Cross out what you do not have"),
                      "House cleaning checklist printable by day, week and month", "How to share house cleaning in a family", "Simple cleaning schedule to print"),
    "packing-list": (("Pack the evening before", "Free packing list"), ("What goes in the hand bag?", "Papers, keys, chargers"), ("The things we forget in the last hour", "Tick them when they are in"),
                     "Travel packing list printable, free checklist", "What to put in your hand luggage", "How to pack without forgetting things"),
}
TOOL = {
    "debt-payoff-calculator": (("When is the last debt gone?", "Free calculator"), ("Four numbers for each debt", "Then print the order"), ("Smallest first or highest rate first?", "See both results"),
                               "Debt payoff calculator with snowball and avalanche", "How to make a debt payoff plan step by step", "Debt snowball or avalanche: which is better?"),
    "sinking-fund-calculator": (("Yearly bills, small monthly amounts", "Free calculator"), ("No more surprise bills", "List them once"), ("What is a sinking fund?", "Money for a cost you expect"),
                                "Sinking fund calculator for yearly bills", "How to start sinking funds, step by step", "Sinking funds for beginners: how many do you need?"),
    "rent-and-bills-split": (("Split the rent fairly", "Equal or by income"), ("Talk first, then do the sum", "Rent, power, internet"), ("One earns more. What is fair?", "Two ways, side by side"),
                             "Rent split calculator for roommates", "How to split bills with roommates", "Splitting rent by income: is it fair?"),
    "savings-goal-date": (("Which month will you get there?", "Free savings calculator"), ("One goal, one monthly amount", "Also in an expensive month"), ("What if you miss a month?", "Type it in and look again"),
                          "Savings goal calculator: find your finish month", "How to plan a savings goal", "What happens when you skip a month of saving"),
    "invoice-due-date": (("Net 30: which day is that?", "Free date calculator"), ("Three polite reminder texts", "Ready to copy"), ("When do I send a reminder?", "A few days before the due date"),
                         "Invoice due date calculator, net 14 and net 30", "Polite invoice reminder text to copy", "When to send an invoice payment reminder"),
    "invoice-late-fee": (("The invoice is late. How much?", "Free late fee calculator"), ("Check the contract first", "Then do the sum"), ("Which day counts as late?", "The day after the due date"),
                         "Late fee calculator for unpaid invoices", "How to work out a late payment fee", "How to count the days an invoice is overdue"),
    "freelance-hourly-rate": (("Your lowest hourly rate", "Free freelance calculator"), ("Count only the hours clients pay", "Emails are not billable"), ("Why your rate must cover more", "Weeks off, costs, quiet weeks"),
                              "Freelance hourly rate calculator", "How to set your hourly rate as a freelancer", "What a freelance rate has to pay for"),
    "budget-50-30-20": (("Needs, wants, savings", "Free budget calculator"), ("50, 30, 20 in one minute", "Change it to your life"), ("Is 50-30-20 right for you?", "Start with real numbers"),
                        "50 30 20 budget calculator", "How to use the 50 30 20 budget rule", "50 30 20 budget: needs, wants and savings explained"),
    "study-hours-planner": (("How many hours a day?", "Free exam planner"), ("Count back from the exam", "Topics, hours, days"), ("Too many hours? Good to know now", "Start sooner or cut a topic"),
                            "Study hours calculator for exams", "How to plan study time before an exam", "How many hours a day should you study?"),
    "study-timetable-maker": (("Your study week in one minute", "Free timetable maker"), ("Subjects mixed over the week", "Move them as you like"), ("Best study timetable? A light one", "Two or three blocks a day"),
                              "Study timetable maker, free and printable", "How to spread subjects over a study week", "How to make a study schedule that is not too full"),
    "calendar-2027-maker": (("Any month of 2027, your title", "Free calendar maker"), ("Pick a month, press print", "Then add birthdays by hand"), ("Sunday or Monday? You choose", "Nothing is saved or sent"),
                            "2027 calendar maker: print any month you need", "How to add birthdays and bills to a printed calendar", "Make a 2027 month calendar with a Monday start"),
    "bill-calendar-maker": (("Which payday pays which bill?", "Free bill calendar maker"), ("Bills on a calendar page", "Type, look, print"), ("What about a bill on day 31?", "And yearly bills"),
                            "Bill calendar maker with due dates and paydays", "How to make a bill payment calendar", "Monthly bill calendar: questions and answers"),
    "no-spend-month-tracker": (("Your rules, 31 boxes", "Free no-spend tracker"), ("Four steps to a no-spend month", "Write the rules first"), ("Do groceries count?", "No-spend questions"),
                               "No-spend month tracker printable with your rules", "How to do a no-spend month", "No-spend January: what is allowed?"),
    "meal-plan-maker": (("Seven dinners, one list", "Free meal plan maker"), ("Look in the fridge first", "Then type what is missing"), ("Five planned dinners are enough", "Leave two evenings open"),
                        "Weekly meal planner with shopping list to print", "How to plan dinners for a week", "Meal planning for beginners: keep it small"),
    "chore-chart-maker": (("Whose turn is it?", "Free chore chart maker"), ("Every job, a day and a name", "Print it for the fridge"), ("One person gets fewer turns?", "Fair does not mean equal"),
                          "Family chore chart maker with weekly turns", "How to set up a chore chart at home", "Rotating chore chart: questions and answers"),
    "savings-challenge-maker": (("Your goal, your number of weeks", "Free challenge maker"), ("Look at the largest step first", "Then print the chart"), ("Skipped a step? Do it later", "The total stays the same"),
                                "Savings challenge maker for any goal", "How to make your own savings challenge", "26 week or 52 week savings challenge?"),
    "invoice-number-helper": (("What comes after 2027-001?", "Free invoice number list"), ("Use each number only once", "Also when you cancel"), ("Letters in the number?", "Yes, you can"),
                              "Invoice number generator with due dates", "How to number your invoices", "Invoice number format: questions and answers"),
    "exam-countdown-plan": (("A topic for each day until the exam", "Free exam planner"), ("Hardest topics first", "Then questions, then repeat"), ("Two exams? Make two plans", "Each gets its own days"),
                            "Exam study planner by day, free to print", "How to spread topics before an exam", "How to plan for two exams at the same time"),
    "weekly-schedule-maker": (("Your real week on one page", "Free schedule maker"), ("Fixed hours first", "Then meals, then tasks"), ("Night shift? Write two lines", "Schedule questions"),
                              "Weekly schedule maker by the hour, printable", "How to make a weekly schedule", "Weekly schedule template for shifts and school"),
    "resume-keyword-match": (("Does your resume match the ad?", "Free keyword check"), ("Find the missing words", "Add only what is true"), ("Paste the ad, paste your resume", "The text stays on your page"),
                             "Resume keyword checker, free and private", "How to match your resume to a job description", "Resume keywords: which words matter?"),
}
TOPIC = {
    "budget": ("Start with one normal month", "The bills that come once a year", "Budget for beginners: free sheets and calculators", "How to budget for bills that come once a year"),
    "debt-payoff": ("Your debts on one page", "Which debt goes first?", "Debt payoff plan: free chart, calculator and guides", "How to choose which debt to pay first"),
    "job-search": ("A job search in small steps", "Write every application down", "Job search help: free tracker and resume check", "How to stay organised in a job search"),
    "small-business": ("Know what an hour must bring in", "Send the invoice the same day", "Small business templates and free invoice tools", "Simple office habits for freelancers"),
    "students": ("Count backwards from the exam", "Fixed things go in first", "Student planner printables and free study tools", "How to plan a study week that works"),
    "planners-2027": ("Set up 2027 in one hour", "Plan by the week, not the hour", "2027 planner printables, calendars and habit pages", "How to set up a planner for the new year"),
}


def printable_pins():
    out = []
    for p in free_printables.PRINTABLES:
        if p["slug"] not in PRINTABLE:
            continue
        a, b, c, t1, t2, t3 = PRINTABLE[p["slug"]]
        board = "calendars-2027" if p["slug"] == "calendar-2027" else board_of(p["topic"], p["title"])
        page, stem = "printables/" + p["slug"], free_printables.files_of(p["slug"])[-1]
        season = p["slug"] in ("calendar-2027", "habit-grid", "goal-page", "monthly-budget", "52-week-savings-chart", "bill-list", "week-planner")
        q, answer = p["faq"][0]
        q2, answer2 = p["faq"][1]
        rows = ((a, "pdf", t1, join(p["text"][0], f"Free {p['short'].lower()} in A4 and US Letter.")), (b, "steps", t2, join(" ".join(p["use"]), "Print the page for free, no sign-up.")),
                (c, "pdf-zoom", t3, join(p["text"][1], f"{q} {answer} {q2} {answer2}", "Free printable PDF.")))
        for k, ((head, note), kind, title, text) in enumerate(rows, 1):
            out.append(_pin(f"print-{p['slug']}-{k}", page, board, f"{kind}:{stem if kind != 'steps' else 'printable/' + p['slug']}", head, note, title, text, season))
    return out


def tool_pins():
    out = []
    for t in free_tools.TOOLS:
        if t["slug"] not in TOOL:
            continue
        a, b, c, t1, t2, t3 = TOOL[t["slug"]]
        board = "calendars-2027" if t["slug"] == "calendar-2027-maker" else board_of(t["topic"], t["title"])
        season = t["slug"] in ("calendar-2027-maker", "bill-calendar-maker", "no-spend-month-tracker", "savings-challenge-maker", "weekly-schedule-maker", "budget-50-30-20", "savings-goal-date", "sinking-fund-calculator", "debt-payoff-calculator")
        faq = " ".join(q + " " + x for q, x in t["faq"])
        rows = ((a, "result", t1, join(t["intro"], t["line"], "It runs in the page, with no sign-up.")), (b, "steps", t2, join(" ".join(t["steps"]), "The free tool does the sum.")),
                (c, "faq", t3, join(faq, t["about"], f"Try the free {t['short'].lower()} page.")))
        for k, ((head, note), kind, title, text) in enumerate(rows, 1):
            out.append(_pin(f"tool-{t['slug']}-{k}", "tools/" + t["slug"], board, f"{kind}:{'tool/' if kind != 'result' else ''}{t['slug']}", head, note, title, text, season))
    return out


def kit_pins():
    """The January kit and the 2028 calendar (its pins wait until that page is online, July 2027)."""
    import calendar_2028 as nxt
    import january_kit as kit
    tips = " ".join(line for _s, _f, line in kit.PAGES)
    rows = (("kit-1", kit.ROOT, "study-habits", "kit:five", "Five free pages for January", "One ZIP, no sign-up", "Free January printables: calendar, budget, habits, bills, goal", kit.DESC, True),
            ("kit-2", kit.ROOT, "budget", "list:kit", "What to do in week one", "Free January kit", "New year reset checklist with five free printables", tips + " All five pages come in one free download.", True),
            ("kit-3", kit.ROOT, "calendars-2027", "pdf:calendar-2027-monday", "Calendar plus four helpers", "Free download, A4 or Letter", "Free printable planner kit for January 2027",
             "Print the 2027 calendar and one other page today. The rest of the kit can wait: a budget page, a habit grid, a bill list and a goal page. " + " ".join(kit.FAQ[3]), True),
            ("next-2028-1", nxt.ROOT, "calendars-2027", "pdf:2028-year-sunday-Letter", "2028 on one page", "Free PDF, no sign-up", "2028 calendar printable, whole year on one page", nxt.DESC + " " + nxt.facts(), False),
            ("next-2028-2", nxt.ROOT, "calendars-2027", "pdf:2028-12-months-monday-A4:2", "2028 has a 29 February", "Twelve pages to print", "Printable monthly calendar 2028 with Monday start",
             "Twelve pages in one free file, one for each month of 2028. The leap day is a Tuesday. Mark birthdays, weddings and school breaks first, and leave the rest open. A4 and US Letter.", False),
            ("next-2028-3", nxt.ROOT, "calendars-2027", "pdf:2028-12-months-sunday-Letter:9", "Planning next year already?", "Start with the fixed dates", "2028 planning calendar: what to write in first",
             "Weddings, trips and contracts are often fixed a year ahead. Print the month you need and write them in with a pencil. Then add the bills that come once a year. Free to download and print.", False))
    return [_pin(pid, page, board, sheet, head, note, title, join(text, "Free for personal use."), season) for pid, page, board, sheet, head, note, title, text, season in rows]


def topic_pins():
    import site_extras
    import topic_pages
    out = []
    for slug, (h1, h2, t1, t2) in TOPIC.items():
        page = topic_pages.PAGES[slug]
        name, board = site_extras.TOPICS[slug][0], TOPIC_BOARD[slug]
        place = 2 if slug == "job-search" else 1
        part = page["parts"][place]
        last = page["parts"][3]
        rows = ((h1, "Free tools and pages", "shots:" + slug, t1, join(page["desc"], page["intro"], "Everything on the page is free to use.")),
                (h2, "Read how", f"text:{slug}/{place}", t2, join(" ".join(part[1:]), "More on the page.")),
                (last[0].rstrip("?"), name, "text:" + slug + "/3", f"{name}: {last[0][0].lower() + last[0][1:]}"[:100], join(" ".join(last[1:]), "Free guide.")))
        for k, (head, note, sheet, title, text) in enumerate(rows, 1):
            out.append(_pin(f"topic-{slug}-{k}", slug, board, sheet, head, note, title, text, slug in ("planners-2027", "budget")))
    return out


# ---- guides ---------------------------------------------------------------------------------------------
def guide_parts(article):
    """(lead, [(heading, [sentences], [bullets])]) of a guide without product sections and without links."""
    import site_articles
    lead, parts = "", []
    for heading, text in site_articles._sections(site_articles.tidy(article["body"])[0]):
        if site_articles.LINK_RX.search(text) or "question" in (heading or "").lower():      # product part, questions at the end
            continue
        bullets = [re.sub(r"\*\*|`", "", m) for m in re.findall(r"^\s*(?:[-*]|\d+[.)])\s+(.+)$", text, re.M)]
        plain = re.sub(r"\*\*|`|^\s*(?:[-*]|\d+[.)])\s+.+$", "", text, flags=re.M)
        if not heading:
            lead = " ".join(plain.split())
        else:
            parts.append((heading, sentences(plain), bullets))
    return lead, parts


def list_parts(parts):
    """The parts that make a list when a guide has no numbered steps."""
    return [p for p in parts if "mistake" not in p[0].lower()][:6]


def plain_head(heading):
    return re.sub(r"^(?:Step|Part|Rule|Week|Way) \d+:\s*", "", heading).strip()


def guide_pins(folder=None):
    import pin_ready
    import site_articles
    import site_extras
    from pin_words_guides import GUIDES
    safe = lambda text: " ".join(x for x in sentences(text) if not pin_ready.text_problems(x, "s", TEXT_MAX))
    out = []
    for a in site_articles.load(folder):
        lead, parts = guide_parts(a)
        if a["slug"] not in GUIDES or not a["meta"] or len(parts) < 3:
            continue
        head2, title2, head3, title3 = GUIDES[a["slug"]]
        steps = [p for p in parts if re.match(r"(?:Step|Part|Rule|Week|Way) \d", p[0])]
        steps = steps if len(steps) >= 3 else list_parts(parts)
        third = next((p for word in ("mistake", "avoid", "miss") for p in parts if word in p[0].lower()), parts[-1])
        page, board, base = "blog/" + a["slug"], board_of(site_extras.topic_of(a["title"]), a["title"] + " " + a["slug"].replace("-", " ")), "guide-" + a["slug"]
        season = bool(site_articles.JANUARY_RX.search(a["slug"])) or "budget" in a["slug"]
        names = [plain_head(p[0]) for p in steps]
        out.append(_pin(base + "-1", page, board, "guide:" + a["slug"], a["title"].split(":")[0], "Free guide", a["title"][:TITLE_MAX], join(safe(a["meta"]), safe(lead), "Read the free guide."), season))
        out.append(_pin(base + "-2", page, board, "guide-steps:" + a["slug"], head2, "Save this list", title2,
                        join(f"The short version: {'; '.join(n[0].lower() + n[1:] for n in names)}.", safe(" ".join(steps[0][1][:3])), "Open the guide for the details."), season))
        text = " ".join(x.rstrip(".") + "." for x in third[2]) or " ".join(third[1])
        out.append(_pin(base + "-3", page, board, f"guide-part:{a['slug']}/{parts.index(third)}", head3, "From the free guide", title3,
                        join(plain_head(third[0]).rstrip("?.") + ".", safe(text), safe(" ".join(parts[-1][1][:3]) if third is not parts[-1] else lead), "From our free guide."), season))
    return out


def entries():
    import pin_words_templates
    return calendar_pins() + printable_pins() + tool_pins() + kit_pins() + topic_pins() + guide_pins() + pin_words_templates.entries()
