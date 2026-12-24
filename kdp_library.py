"""kdp_library.py - the insides of the first twelve paperbacks (U1-C). Each function returns the pages of one book.

Plain words, no advice and no promises: the books are for writing things down. Year books take the year as a number, so
the same page plan gives the 2028 edition later. The shelf (title, size, look) is in kdp_books.SHELF.
"""
import calendar
import datetime as dt

from kdp_pages import (DAYS, DARK, GREY, INK, LINE, MONTHS, P, SOFT, bars, box, checks, fields, gap, grid, lines, month_grid,
                       numbered, picture, rows_of, scale, side, small_year, star, stars, sub, table, tag, words)
import kdp_pdf


def weeks_of(year):
    """Monday-start weeks that touch the year: [(monday, sunday)]."""
    day = dt.date(year, 1, 1)
    day -= dt.timedelta(days=day.weekday())
    out = []
    while day <= dt.date(year, 12, 31):
        out.append((day, day + dt.timedelta(days=6)))
        day += dt.timedelta(days=7)
    return out


def month_of(monday, year):
    return 1 if monday.year < year else monday.month


def span(a, b):
    short = lambda d: f"{MONTHS[d.month - 1][:3]} {d.day}"
    return f"{short(a)} - {short(b)}, {b.year}"


def notes(title="Notes", part="Notes"):
    return P("notes", title, lines(), part=part)


def spare(part="Extra pages"):
    """Useful pages that also fill the gap before a two-page spread."""
    for i in range(40):
        yield [P("notes", "Notes", lines(), part=part),
               P("dots", "Sketches and ideas", grid(), part=part),
               P("notes two", "Lists", side([lines("List 1")], [lines("List 2")]), part=part),
               P("later", "Do not forget", checks([], blank=16, share=1), part=part)][i % 4]


# ---- 1. large print planner -----------------------------------------------------------------------

def _day_rows(days, year):
    def make(k, room):
        def draw(c, x0, x1, top, h):
            each = h / len(days)
            for i, d in enumerate(days):
                y = top - i * each
                c.fill(x0, y - each + 7, 112, each - 7, SOFT)
                c.rect(x0, y - each + 7, x1 - x0, each - 7, LINE, 1)
                c.text(x0 + 8, y - 25, DAYS[d.weekday()], 17, True, INK)
                c.text(x0 + 8, y - 66, str(d.day), 36, True, INK)
                c.text(x0 + 8, y - 86, MONTHS[d.month - 1], 16.2, False, INK)
                yy = y - 34
                while yy > y - each + 12:
                    c.line(x0 + 122, yy, x1 - 8, yy, LINE)
                    yy -= 32
        return 110 * len(days), 1, draw
    return make


def planner(year):
    pages = [
        *[P("year", f"{y}: {name}", small_year(y, cols=2, months=half), part="The year")
          for y in (year, year + 1) for name, half in (("January to June", range(6)), ("July to December", range(6, 12)))],
        P("dates", "Important dates", table(["Date", "What", "Who"], [1.1, 3, 1.6]), part="The year"),
        P("birthdays", "Birthdays", table(["Name", "Day", "Card or call"], [2.4, 1.2, 1.4]), part="The year"),
        P("people", "People and numbers", table(["Name", "Phone", "Notes"], [2, 2, 1.6]), part="The year"),
    ]
    weeks = weeks_of(year)
    for m in range(1, 13):
        pages.append(P("month", MONTHS[m - 1], month_grid(year, m, big=True), sub=str(year), part=MONTHS[m - 1], left=(m == 1)))
        for a, b in weeks:
            if month_of(a, year) != m:
                continue
            days = [a + dt.timedelta(days=i) for i in range(7)]
            pages.append(P("week left", "This week", _day_rows(days[:4], year), sub=span(a, b), part=MONTHS[m - 1], left=True))
            pages.append(P("week right", "", _day_rows(days[4:], year),
                           side([sub("To do"), checks([], blank=5, share=1)], [sub("Call or write"), checks([], blank=5, share=1)], share=0.5), part=MONTHS[m - 1]))
        if m % 3 == 0:
            pages.append(P("look back", "The last three months", box("What went well", ruled=True), box("What I want to change", ruled=True),
                           box("Looking forward to", ruled=True), sub=f"{MONTHS[m - 3]} to {MONTHS[m - 1]}", part="Look back"))
    pages += [P("lists", "Books, movies and places", lines("I want to read"), lines("I want to see"), lines("I want to visit"), part="Lists"),
              P("home", "Things at home", table(["What", "Where it is", "Last done"], [2, 2, 1.2]), part="Lists"),
              P("gifts", "Gift ideas", table(["For whom", "Idea", "Done"], [1.6, 3, 0.7]), part="Lists"),
              P("next", f"To take into {year + 1}", lines(), part="Lists")]
    return pages


# ---- 2. appointment book ---------------------------------------------------------------------------

def _slots(days, start=8, end=20):
    def make(k, room):
        def draw(c, x0, x1, top, h):
            n = (end - start) * 2
            head, time = 30, 40
            col, row = (x1 - x0 - time) / len(days), (h - head - 6) / n
            c.fill(x0, top - head, x1 - x0, head, DARK)
            for i, d in enumerate(days):
                c.text(x0 + time + i * col + 6, top - 20, f"{DAYS[d.weekday()]} {d.day}", 12, True, "#ffffff")
            for r in range(n):
                y = top - head - r * row
                if r % 2 == 0:
                    c.fill(x0, y - row, time, row, SOFT)
                    c.text(x0 + 5, y - row * 0.68, f"{(start + r // 2 - 1) % 12 + 1} {'am' if start + r // 2 < 12 else 'pm'}", 10, True, INK)
                    c.line(x0, y, x1, y, GREY, 1)
                else:
                    c.text(x0 + 5, y - row * 0.66, f"{(start + r // 2 - 1) % 12 + 1}:30", 8.5, False, GREY)
                    c.line(x0 + time, y, x1, y, "#a6a6a6")
            bottom = top - head - n * row
            c.line(x0, bottom, x1, bottom, GREY, 1)
            for i in range(len(days) + 1):
                c.line(x0 + time + i * col, top, x0 + time + i * col, bottom, GREY, 0.9)
        return 36 + (end - start) * 2 * 20, 1, draw
    return make


def appointments(year):
    pages = [
        P("year", f"The year {year}", small_year(year, cols=3), part="Set up"),
        P("services", "My services", words("Write each service once with its usual time. It makes booking on the phone quick."),
          table(["Service", "Minutes", "Price", "Notes"], [3, 1, 1, 2]), part="Set up"),
        P("days off", "Days off and closed days", table(["From", "To", "Why", "Clients told"], [1, 1, 2.4, 1], tick=(3,)), part="Set up"),
    ]
    weeks = weeks_of(year)
    for m in range(1, 13):
        pages.append(P("month", f"{MONTHS[m - 1]} {year}", month_grid(year, m, share=3),
                       side([box("Goals for this month", ruled=True, share=1, least=110)], [box("To order", ruled=True, share=1, least=110)]),
                       part=MONTHS[m - 1]))
        for a, b in weeks:
            if month_of(a, year) != m:
                continue
            days = [a + dt.timedelta(days=i) for i in range(7)]
            pages.append(P("week left", "", _slots(days[:3]), part=MONTHS[m - 1], foot=span(a, b), left=True))
            pages.append(P("week right", "", _slots(days[3:6]), fields([(f"Sunday {days[6].day}", 1.4), ("Paid this week", 1)]), part=MONTHS[m - 1], foot=span(a, b)))
    for i in range(5):
        pages.append(P("clients", "Client list", rows_of(5, fields([("Name", 2), ("Phone", 1.4)], [("Usual service", 2), ("Birthday", 1)]),
                                                         lines("Likes, colors, notes", n=1)), part="Clients"))
    pages += [P("no show", "Late, moved or missed", table(["Date", "Client", "What happened", "New date"], [1, 2, 2.4, 1]), part="Clients"),
              P("waiting", "Waiting list", table(["Client", "Phone", "Wants", "Best time"], [2, 1.6, 2, 1.4]), part="Clients"),
              P("vouchers", "Vouchers sold", table(["No.", "Sold to", "Date", "Amount", "Used"], [0.7, 2.4, 1, 1, 0.7], tick=(4,)), part="Clients"),
              P("numbers", "My year in numbers", table(["Month", "Clients", "New clients", "Hours", "Money in"], [1.6, 1, 1.1, 1, 1.4], first=MONTHS),
                box("What was my best month, and why?", ruled=True), part="Look back"),
              P("chart", "Clients in each month", bars("Clients in each month", [x[:3] for x in MONTHS]), box("What I change next year", ruled=True), part="Look back")]
    return pages


# ---- 3. family planner --------------------------------------------------------------------------------

def _people(days, extra=""):
    names = ["", "", "", "", "", "Everyone"]

    def make(k, room):
        def draw(c, x0, x1, top, h):
            n, head, who = len(names), 32, 62
            cols = len(days) + (1 if extra else 0)
            col, row = (x1 - x0 - who) / cols, (h - head - 6) / n
            c.fill(x0, top - head, x1 - x0, head, SOFT)
            c.text(x0 + 4, top - 20, "Who", 9.5, True, INK)
            for i, d in enumerate(days):
                c.text(x0 + who + i * col + 5, top - 14, DAYS[d.weekday()], 10, True, INK)
                c.text(x0 + who + i * col + 5, top - 27, f"{MONTHS[d.month - 1][:3]} {d.day}", 9, False, INK)
            if extra:
                c.text(x0 + who + len(days) * col + 5, top - 20, extra, 10, True, INK)
            for r, name in enumerate(names):
                y = top - head - r * row
                c.line(x0, y, x1, y, GREY, 1.1)
                if name:
                    c.text(x0 + 4, y - 14, name, 9, True, INK)
                else:
                    c.line(x0 + 4, y - 24, x0 + who - 6, y - 24, LINE)
                for j in range(1, int(row / 22)):
                    c.line(x0 + who, y - j * 22, x1, y - j * 22, "#b4b4b4")
            c.line(x0, top - head - n * row, x1, top - head - n * row, GREY, 1.1)
            for i in range(cols + 1):
                c.line(x0 + who + i * col, top, x0 + who + i * col, top - head - n * row, GREY)
        return 480, 3, draw
    return make


def family(year):
    pages = [
        P("people", "Our family", rows_of(4, fields([("Name", 2), ("Birthday", 1)], [("Shoe size", 1), ("Clothes size", 1), ("Phone", 1.6)]),
                                         lines("Likes and does not like", n=1)), part="About us"),
        P("school", "School and work dates", table(["Date", "Who", "What", "Bring or pay"], [1, 1, 2.4, 1.6]), part="About us"),
        P("birthdays", "Birthdays of family and friends", side([table(["Month", "Name and day"], [0.8, 2], first=[x[:3] for x in MONTHS[:6] for _ in range(4)])],
          [table(["Month", "Name and day"], [0.8, 2], first=[x[:3] for x in MONTHS[6:] for _ in range(4)])]), part="About us"),
        P("chores", "Who does what", words("Agree on the small jobs once. Change names when the season changes."),
          table(["Job", "Spring", "Summer", "Fall", "Winter"], [2, 1, 1, 1, 1],
                first=["Set the table", "Wash dishes", "Take out trash", "Laundry", "Vacuum", "Water plants", "Tidy the hall", "Feed the pet"], share=2, rows=20), part="About us"),
        P("contacts", "Numbers we need", table(["Who", "Phone", "Notes"], [2, 1.6, 2], first=["School", "Work 1", "Work 2", "Neighbor", "Babysitter", "Grandparents", "Dentist", "Plumber"], rows=24), part="About us"),
    ]
    ideas = ["Look at old photos together", "Eat outside once", "Each child picks one dinner", "Call someone far away", "Tidy one shelf together",
             "Play a board game", "Visit a library", "Take a walk after dinner", "Make a list of summer wishes", "Swap a chore for a week",
             "Write three thank-you notes", "Choose toys to give away"]
    weeks = weeks_of(year)
    for m in range(1, 13):
        pages.append(P("month", MONTHS[m - 1], month_grid(year, m, share=4), side([box("Coming up", ruled=True, least=110)], [box("Pay or sign", ruled=True, least=110)]),
                       words("Idea for this month: " + ideas[m - 1] + ".", bold=True, color=INK), sub=str(year), part=MONTHS[m - 1]))
        for a, b in weeks:
            if month_of(a, year) != m:
                continue
            days = [a + dt.timedelta(days=i) for i in range(7)]
            pages.append(P("week left", "Week " + str(a.isocalendar()[1]), _people(days[:4]), box("Dinner ideas", least=52, share=0.2), sub=span(a, b), part=MONTHS[m - 1], left=True))
            pages.append(P("week right", "", _people(days[4:], "Next week"), side([sub("To buy"), checks([], blank=3, share=1)], [sub("To do"), checks([], blank=3, share=1)], share=0.3), part=MONTHS[m - 1]))
    pages += [P("trip", "Packing for a trip", checks(["Tickets and papers", "Chargers", "Warm layer", "Rain jackets", "Swimsuits", "Toothbrushes", "Books and games",
                                                       "Snacks and water", "Favorite toy", "House keys", "Sun hats", "Walking shoes"], 2, blank=20, share=1), part="Lists"),
              P("saved", "Funny things we said", rows_of(6, lines(n=2), fields([("Who", 1.4), ("When", 1)])), part="Memories"),
              P("best", f"The best of {year}", box("Best day", ruled=True), box("Best laugh", ruled=True), box("Best place", ruled=True), box("What we learned", ruled=True), part="Memories")]
    return pages


# ---- 4. bills and budget ----------------------------------------------------------------------------------

def bills(year):
    pages = [
        P("wishes", "What I want from this year", words("This book helps you write things down. It does not give money advice."),
          rows_of(3, tag("Goal"), fields("What", [("By when", 1), ("Amount", 1)]), lines("First small step", n=1)), part="Start"),
        P("bill list", "All my bills", words("List every bill once. Tick the months in which it is due."),
          table(["Bill", "Day", "How paid"] + [x[0] for x in MONTHS], [3.2, 1, 1.6] + [0.62] * 12), part="Start"),
        P("not monthly", "Bills that come once or twice a year", table(["Bill", "Month", "Amount", "Put aside each month"], [2.4, 1, 1, 1.6]), part="Start"),
        P("owed", "What I owe", table(["To whom", "Start of year", "End of March", "End of June", "End of Sept.", "End of year"], [2, 1, 1, 1, 1, 1]), part="Start"),
        P("pots", "Savings pots", rows_of(4, fields([("Saving for", 2), ("Goal", 1)]), table([str(i) for i in range(1, 13)], rows=1, step=26, share=0.4), lines("What helps", n=1)), part="Start"),
    ]
    groups = ["Rent or mortgage", "Power and water", "Phone and internet", "Groceries", "Gas and travel", "Car", "Insurance", "Children", "Clothes", "Going out",
              "Presents", "Savings"]
    for m in range(1, 13):
        name = MONTHS[m - 1]
        pages += [
            P("plan", f"{name}: my plan", table(["Money in", "Expected", "Came in"], [2.4, 1, 1], rows=5),
              table(["Money out", "Plan", "Real", "Difference"], [2.4, 1, 1, 1], first=groups, rows=17), fields([("Left over", 1), ("Moved to savings", 1.3)]), sub=str(year), part=name, left=True),
            P("due", f"{name}: bills and due days", month_grid(year, m, share=2, least=230), table(["Bill", "Due", "Amount", "Paid"], [3, 0.8, 1, 0.7], tick=(3,), share=2), part=name),
        ]
        pages.append(P("payday", f"{name}: from payday to payday", words("Give each payday its own bills, so nothing waits for the wrong week."),
                       rows_of(2, numbered(lambda i: tag(f"Payday {i + 1}")), fields([("Date", 1), ("Amount", 1)]), table(["Pay from this money", "Due", "Amount", "Done"], [3, 0.8, 1, 0.7], tick=(3,)), fields([("Left until the next payday", 1)])), part=name))
        last = calendar.monthrange(year, m)[1]
        for a, b in ((1, 10), (11, 20), (21, last)):
            pages.append(P("spending", f"{name}: days {a} to {b}", table(["Day", "Where", "What for", "Group", "Amount"], [0.7, 2, 2.2, 1.2, 1], total="Total"), part=name))
        pages.append(P("month end", f"{name}: look back", side([box("Good choices", ruled=True)], [box("Costs I did not expect", ruled=True)]),
                       table(["My biggest three", "Amount", "Same next month?"], [2.4, 1, 1.3], rows=3),
                       scale("This month felt", ["tight", "fine", "easy"]), scale("All bills paid", ["yes", "not yet"]), box("One thing for next month", ruled=True, share=0.7), part=name))
        if m % 3 == 0:
            q = m // 3
            pages.append(P("quarter", f"Three months in one view", table(["", MONTHS[m - 3][:3], MONTHS[m - 2][:3], MONTHS[m - 1][:3], "Together"], [2, 1, 1, 1, 1.1],
                           first=["Money in"] + groups + ["Money out", "Left over"], share=2), box("What changed?", ruled=True), sub=f"Quarter {q}", part=f"Quarter {q}"))
            pages.append(P("no spend", "Days without spending", words("Color a circle for every day on which you bought nothing extra."),
                           picture(_circles([(MONTHS[i - 1], calendar.monthrange(year, i)[1]) for i in (m - 2, m - 1, m)]), 330), box("What helped me", ruled=True), part=f"Quarter {q}"))
    for i in range(4):
        pages.append(P("saving log", "Money put aside", fields([("Saving for", 1.6), ("Goal", 1)]), table(["Date", "Put in", "Taken out", "Now in the pot", "Note"], [0.9, 1, 1, 1.2, 2]), part="Savings"))
    pages += [P("subscriptions", "Subscriptions and contracts", table(["What", "Since", "Each month", "Notice by", "Keep?"], [2.4, 0.9, 1, 1.1, 0.7]), part="Contracts"),
              P("price checks", "Prices I compared", rows_of(3, fields([("For what", 1.6), ("Date", 0.8)]), table(["Offer", "Price", "What is in it", "Chosen"], [1.6, 0.9, 2.4, 0.7], rows=4, tick=(3,))), part="Contracts"),
              P("presents", "Presents through the year", table(["For whom", "Occasion", "Idea", "Plan", "Real"], [1.4, 1.2, 2, 0.8, 0.8]), part="Contracts")]
    pages += [P("year end", f"The whole of {year}", table(["Month", "Money in", "Money out", "Left over", "Saved"], [1.6, 1, 1, 1, 1], first=MONTHS, rows=13, total=""), box("What I am proud of", ruled=True), part="Year end"),
              P("year chart", "Left over, month by month", bars("Left over in each month", [x[:3] for x in MONTHS]), box("My plan for next year", ruled=True), part="Year end")]
    return pages


def _circles(months):
    def draw(c, x0, x1, top, h):
        each = h / len(months)
        for r, (name, n) in enumerate(months):
            y = top - r * each
            c.text(x0, y - 14, name, 11, True, INK)
            for i in range(n):
                cx, cy = x0 + 14 + (i % 16) * (x1 - x0 - 28) / 15, y - 38 - (i // 16) * 34
                c.outline(kdp_pdf.circle(cx, cy, 11, n=28), LINE, 0.9)
                c.center(cx, cy - 3, str(i + 1), 8, False, GREY)
    return draw


# ---- 5. income and expense log ------------------------------------------------------------------------

def income_expense(_year=None):
    pages = [
        P("business", "My business", fields("Business name", "My name", [("Year", 1), ("First month in this book", 1.6)], [("Phone", 1), ("E-mail", 1.4)]),
          box("What I sell or do", ruled=True), box("Where I keep receipts and invoices", ruled=True), box("My rule for writing in this book, for example every Friday", ruled=True), part="Set up"),
        P("groups", "My cost groups", words("Give each kind of cost a number. In the logs you then write only the number."),
          table(["No.", "Cost group", "Examples"], [0.5, 2, 3], first=list(range(1, 21)),
                second=["Material", "Tools", "Shipping and packing", "Phone and internet", "Travel", "Rent and power", "Fees", "Advertising", "Office things", "Training"]), part="Set up"),
        P("customers", "Customers", table(["Name", "Phone or e-mail", "Agreed terms"], [2, 2.4, 1.6]), part="Set up"),
        P("suppliers", "Suppliers", table(["Name", "What I buy there", "Customer no.", "Contact"], [1.8, 2, 1.1, 1.8]), part="Set up"),
        P("fixed", "Costs that come every month", table(["What", "Day", "Group", "Amount", "Ends on"], [2.6, 0.7, 0.8, 1, 1.1]), part="Set up"),
        P("things", "Things I bought to keep", words("Machines, furniture and tools that last for years. Note where the receipt is."),
          table(["What", "Bought on", "Price", "Serial no.", "Receipt"], [2.4, 1.1, 1, 1.4, 1]), part="Set up"),
    ]
    for m in range(1, 13):
        name = f"Month {m}"
        pages += [
            P("money in", "Money in", table(["Date", "From whom", "For what", "Invoice", "Amount", "In bank"], [0.9, 2, 2, 0.9, 1.1, 0.7], tick=(5,), total="Total"), sub="Month: ______________", part=name, left=True),
            P("money in 2", "Money in", table(["Date", "From whom", "For what", "Invoice", "Amount", "In bank"], [0.9, 2, 2, 0.9, 1.1, 0.7], rows=17, tick=(5,), total="Total"),
              sub("Where the money came from"), table(["Way of selling", "Amount", "How many sales"], [2.4, 1, 1.2]), sub="Page 2", part=name),
            P("money out", "Money out", table(["Date", "Paid to", "What for", "Group", "Receipt", "Amount"], [0.9, 2, 2, 0.7, 0.8, 1.1], total="Carry over"), sub="Page 1 of 3", part=name),
            P("money out 2", "Money out", table(["Date", "Paid to", "What for", "Group", "Receipt", "Amount"], [0.9, 2, 2, 0.7, 0.8, 1.1], first=["From page 1"], rows=26, total="Carry over"), sub="Page 2 of 3", part=name),
            P("money out 3", "Money out and trips", table(["Date", "Paid to", "What for", "Group", "Receipt", "Amount"], [0.9, 2, 2, 0.7, 0.8, 1.1], first=["From page 2"], rows=12, total="Total"),
              sub("Trips for work"), table(["Date", "From - to", "Why", "Start", "End", "Distance"], [0.9, 2, 1.8, 0.9, 0.9, 1], share=1), sub="Page 3 of 3", part=name),
            P("unpaid", "Who still has to pay me", table(["Customer", "Invoice", "Due", "Amount", "Reminded", "Paid"], [2.2, 1, 0.9, 1, 1, 0.6], tick=(5,)),
              box("Next steps", ruled=True, share=0.3, least=100), part=name),
            P("month end", "Month-end check", checks(["All receipts are in the folder", "Every invoice is written and sent", "Bank and book show the same", "Trips are written down",
                                                      "Unpaid invoices are listed", "Next month's fixed costs are ready"], share=0.5),
              table(["", "This month", "Last month", "Difference"], [1.6, 1, 1, 1], first=["Money in", "Money out", "Left over", "Set aside"], rows=4, step=28),
              table(["My three largest costs", "Group", "Amount"], [3, 1, 1], rows=3), side([box("What sold well", ruled=True)], [box("What cost too much time", ruled=True)]), part=name),
        ]
        if m % 3 == 0:
            pages.append(P("quarter", "Three months together", table(["Group", "Month 1", "Month 2", "Month 3", "Together"], [1, 1, 1, 1, 1.1], first=[f"Group {i}" for i in range(1, 21)], share=3, rows=22, total=""),
                           fields([("Money in", 1), ("Money out", 1), ("Left over", 1)]), sub=f"Quarter {m // 3}", part=f"Quarter {m // 3}"))
    pages += [P("year in", "The year: month by month", table(["Month", "Money in", "Money out", "Left over", "Set aside"], [1, 1, 1, 1, 1], first=[f"Month {i}" for i in range(1, 13)], rows=13),
                box("My best month, and why", ruled=True), part="Year end"),
              P("year groups", "The year: cost groups", table(["Group", "Together", "Last year", "Note"], [1, 1.2, 1.2, 2.4], first=[f"Group {i}" for i in range(1, 21)]), part="Year end"),
              P("year chart", "The year as a picture", bars("Money in, month by month", [str(i) for i in range(1, 13)]), bars("Money out, month by month", [str(i) for i in range(1, 13)]), part="Year end")]
    for i in range(3):
        pages.append(P("offers", "Offers I wrote", table(["Date", "Customer", "What", "Amount", "Answer"], [0.9, 1.8, 2.2, 1, 1]), part="Offers"))
    for i in range(4):
        pages.append(P("receipts", "Receipt finder", words("One line for each important receipt: guarantee, machine, contract."),
                       table(["No.", "Date", "Shop", "What", "Kept in"], [0.6, 0.9, 1.8, 2.2, 1.3], first=list(range(i * 25 + 1, i * 25 + 26))), part="Receipts"))
    pages.append(P("papers", "Papers for the year end", checks(["This book, all months filled in", "Bank statements", "Invoices I wrote", "Receipts, sorted by month", "Contracts", "List of things I bought to keep",
                                                                "Trips for work", "Letters from offices"], blank=12, share=1), part="Year end"))
    return pages


# ---- 6. order book ---------------------------------------------------------------------------------------------

def order_book(_year=None):
    def order(i0):
        return rows_of(2, numbered(lambda i: tag(f"Order {i0 + i:03d}", "Ordered on ____________   Promised for ____________")),
                       fields([("Customer", 1.5), ("Phone or e-mail", 1.5)], [("Address or pick-up", 1)]),
                       table(["What", "How many", "Color / size", "Price each", "Sum"], [2.4, 0.8, 1.4, 0.9, 0.9], rows=5, total=""),
                       fields([("Deposit", 1), ("Shipping", 1), ("Total", 1), ("Paid on", 1)]),
                       checks(["Order confirmed", "Material here", "Made", "Checked", "Packed", "Sent or picked up"], 3))
    pages = [
        P("prices", "My price list", table(["Product", "Size", "Price", "Days to make"], [2.6, 1, 1, 1.1]), part="Set up"),
        P("rules", "My order rules", words("Decide once, then you can answer every customer the same way."), box("How much deposit do I ask for?", ruled=True), box("How long does it take to make and send?", ruled=True),
          box("What can be changed after ordering?", ruled=True), box("What happens when something breaks?", ruled=True), part="Set up"),
        P("post", "Shipping and packing", table(["Package size", "Weight up to", "Price", "Days"], [2, 1.2, 1, 1], rows=10), box("My packing steps", ruled=True), box("What always goes into the package", ruled=True), part="Set up"),
    ]
    for i in range(4):
        pages.append(P("index", "Order index", side([table(["No.", "Customer", "Done"], [0.7, 2.4, 0.7], first=[f"{n:03d}" for n in range(i * 40 + 1, i * 40 + 21)], tick=(2,))],
                                                    [table(["No.", "Customer", "Done"], [0.7, 2.4, 0.7], first=[f"{n:03d}" for n in range(i * 40 + 21, i * 40 + 41)], tick=(2,))]),
                       sub=f"{i * 40 + 1:03d} - {i * 40 + 40:03d}", part="Index"))
    for block in range(4):
        part = f"Orders {block * 40 + 1:03d}-{block * 40 + 40:03d}"
        pages.append(P("due", "Due soon", words("Copy the promised day of each order here and look at this page every morning."),
                       table(["Promised day", "Order no.", "Customer", "Sent"], [1.2, 1, 2.6, 0.7], tick=(3,)), part=part))
        for i in range(20):
            pages.append(P("order", "", order(block * 40 + i * 2 + 1), part=part))
        pages += [P("custom", "Special order", fields([("Customer", 1.6), ("Order no.", 0.8), ("Promised for", 1)]), grid("Drawing", note="1 box = ______", share=2), box("Measures, colors, words to write on it", ruled=True),
                    fields([("Price agreed", 1), ("Customer said yes on", 1.4)]), part=part) for _ in range(4)]
        pages.append(P("block review", "What these 40 orders tell me", table(["Best sellers", "How many", "Left per piece"], [2.4, 1, 1], rows=6), box("Questions customers ask again and again", ruled=True),
                       box("What took too long", ruled=True), fields([("Money in", 1), ("Material", 1), ("Shipping", 1)]), part=part))
    for i in range(3):
        pages.append(P("regulars", "Regular customers", rows_of(6, fields([("Name", 1.4), ("Contact", 1.6)]), lines("Likes, sizes, birthday, last order", n=1)), part="Customers"))
    for i in range(2):
        pages.append(P("material", "Material to buy again", table(["Material", "Shop", "Price", "Buy when under", "Ordered"], [2.2, 1.8, 0.9, 1.2, 1]), part="Material"))
    pages += [P("returns", "Returns and repairs", table(["Date", "Order", "What was wrong", "What I did", "Closed"], [0.9, 0.7, 2.2, 2.2, 0.8], tick=(4,)), part="Customers"),
              P("months", "Orders month by month", table(["Month", "Orders", "Money in", "Money out", "Left over"], [1.6, 0.8, 1, 1, 1], first=MONTHS, rows=12), bars("Orders in each month", [x[:3] for x in MONTHS]), part="Look back")]
    return pages


# ---- 7. home maintenance -----------------------------------------------------------------------------------------

SEASONS = {
    "Spring": ["Look at the roof from the ground", "Clean the gutters", "Wash the windows", "Check window and door seals", "Test the outdoor faucet", "Clean the range hood filter", "Test smoke alarms",
               "Look for damp spots", "Oil door hinges", "Clean the fridge at the back", "Check the fence and gate", "Schedule the heating service"],
    "Summer": ["Paint or oil outdoor wood", "Check the walkway for loose stones", "Trim plants near walls", "Clean the washing machine", "Look at the attic on a dry day", "Wash the trash cans", "Clean ceiling fans",
               "Check the garden hose", "Repair insect screens", "Air the basement", "Clean the oven", "Look at the outside paint"],
    "Fall": ["Clear leaves from the drains", "Turn off outdoor water", "Change the furnace filter", "Sweep the chimney if there is one", "Test smoke alarms", "Check outdoor lights", "Store garden furniture",
               "Seal drafty gaps", "Clean the dryer hose", "Check the flashlight and spare bulbs", "Look at the roof again", "Get salt for ice"],
    "Winter": ["Look for ice near the gutters", "Air rooms every day", "Clean the shower head", "Check under every sink", "Tighten loose handles", "Test the main water valve", "Vacuum behind furniture",
               "Check the first-aid kit", "Sort the tool box", "Read this book and plan repairs", "Touch up inside paint", "Check the warranty list"]}


def home_care(_year=None):
    pages = [
        P("home facts", "Our home", fields("Address", [("Built in", 1), ("Moved in on", 1.2)], [("Living space", 1), ("Lot", 1)]), sub("Where is it?"),
          table(["Where to find", "Place", "How to turn it off"], [1.6, 2, 2.4], first=["Main water valve", "Breaker box", "Gas valve", "Heating switch", "Water meter", "Power meter", "Attic hatch", "Spare keys"], rows=11), box("Good to know about this house", ruled=True), part="Our home"),
        P("helpers", "People who help", table(["Job", "Name", "Phone", "Again?"], [1.4, 2, 1.8, 0.9], first=["Plumber", "Electrician", "Heating", "Roof", "Chimney", "Windows", "Garden", "Painter", "Locksmith", "Appliances", "Insurance", "Neighbor"], rows=24), part="Our home"),
        P("paint", "Paint and colors", table(["Room", "Color name and no.", "Shop", "Date", "Left over"], [1.4, 2.2, 1.4, 0.9, 1]), part="Our home"),
        P("sizes", "Sizes to know in the shop", table(["What", "Where", "Size"], [2, 1.8, 2], first=["Light bulb", "Light bulb", "Battery", "Air filter", "Water filter", "Curtain width", "Mattress", "Vacuum bag", "Door lock"], rows=22), part="Our home"),
        P("warranty", "Warranties", table(["What", "Bought on", "Ends on", "Paper is in"], [2.4, 1.1, 1.1, 1.8]), part="Our home"),
    ]
    rooms = ["Kitchen", "Living room", "Bathroom", "Bedroom", "Children's room", "Hall and stairs", "Basement or attic", "Garage", "Garden and terrace", "", "", ""]
    for r in rooms:
        pages.append(P("room", r or "Another room", *([] if r else [fields("Room")]), side([fields("Floor", "Walls", "Ceiling")], [fields("Windows", "Lights", "Outlets")]), grid("Floor plan", share=2, note="1 box = ______"),
                       table(["Done in this room", "Date", "Who", "Cost"], [3, 1, 1.4, 0.9]), part="Rooms"))
    things = ["Heating", "Water heater", "Fridge", "Freezer", "Stove and oven", "Dishwasher", "Washing machine", "Dryer", "Range hood", "Smoke alarms", "Air conditioner", "TV", "Router", "Vacuum cleaner", "Lawn mower"] + [""] * 9
    for t in things:
        pages.append(P("appliance", t or "Appliance", *([] if t else [fields("What")]), fields([("Maker and type", 2), ("Serial no.", 1.4)], [("Bought at", 1.6), ("Date", 1), ("Price", 0.8)], [("Warranty until", 1), ("Service phone", 1.4)]),
                       table(["Date", "Cleaned, serviced or repaired", "Who", "Cost", "Next time"], [0.9, 3, 1.2, 0.8, 1]), box("Tricks and settings", ruled=True, share=0.35, least=90), part="Appliances"))
    for y in range(1, 6):
        for season, jobs in SEASONS.items():
            pages.append(P("season", season, checks(jobs, 2, share=0.4), checks([], 2, blank=6), table(["Found while checking", "What to do", "Done on"], [2.4, 2.4, 1]), sub=f"Year {y}: 20____", part=f"Year {y}"))
        pages.append(P("year costs", "What the house cost this year", table(["For what", "Planned", "Real", "Note"], [2, 1, 1, 2], first=["Heating", "Power", "Water", "Repairs", "Insurance", "Garden", "New things"], rows=12),
                       table(["Meter", "Start of year", "End of year", "Used"], [1.4, 1, 1, 1], first=["Power", "Water", "Gas"], rows=4), box("Biggest job for next year", ruled=True), sub=f"Year {y}: 20____", part=f"Year {y}"))
    for y in range(1, 6):
        pages.append(P("meters", "Meter readings", table(["Month", "Power", "Water", "Gas or heat", "Note"], [1.4, 1, 1, 1.1, 1.8], first=MONTHS, rows=12), bars("Power used in each month", [x[:3] for x in MONTHS]), sub=f"Year {y}: 20____", part="Meters"))
    for i in range(3):
        pages.append(P("repair index", "Repair index", table(["No.", "Date", "What", "Where", "Cost"], [0.6, 0.9, 2.8, 1.4, 0.9], first=list(range(i * 25 + 1, i * 25 + 26))), part="Repairs"))
    for i in range(24):
        pages.append(P("repair", "", rows_of(2, tag("Repair no. ____"), fields([("What broke", 2), ("Date", 0.8)], [("Who repaired it", 1.6), ("Phone", 1.2)]), box("What was done", ruled=True), fields([("Parts", 1.6), ("Cost", 0.7), ("Warranty until", 1.1)]), scale("Would call again", ["yes", "maybe", "no"])), part="Repairs"))
    for i in range(6):
        pages += [P("project plan", "House project", fields("Project", [("Start", 1), ("Ready by", 1), ("Budget", 1)]), box("Why, and how it should look", ruled=True), table(["Offer from", "Price", "Can start", "Good / bad"], [1.8, 0.9, 1, 2.2], rows=5),
                    checks([], 2, blank=12), part="Projects", left=True),
                  P("project log", "How it went", table(["Date", "Step or payment", "Cost", "Sum so far"], [0.9, 3, 0.9, 1], share=2), grid("Sketch and measures"), part="Projects")]
    return pages


# ---- 8. car log (6 x 9) ----------------------------------------------------------------------------------------------

def car_log(_year=None):
    pages = [
        P("car", "My car", fields("Make and model", [("Year", 0.7), ("Color", 1)], [("License plate", 1), ("Bought on", 1)], "Vehicle number (VIN)", [("Bought from", 1.6), ("Price", 0.8)], [("Mileage when bought", 1)], "Engine and fuel", "Oil type", [("Key number", 1), ("Radio code", 1)]), box("Extras and good to know", ruled=True), part="My car"),
        P("service plan", "Service plan", words("Copy the times from the owner's manual of your car."), table(["What", "Every", "Last", "Next"], [2, 1, 1, 1], first=["Oil and filter", "Air filter", "Cabin filter", "Brake fluid", "Brake pads", "Coolant", "Spark plugs", "Timing belt", "Battery", "Wiper blades", "Tires rotated", "Transmission fluid"], rows=17), part="My car"),
        P("tires", "Tires", rows_of(3, fields([("Set", 1), ("Size", 1)], [("Bought on", 1), ("Price", 0.8)], [("Pressure front", 1), ("Pressure back", 1)]), lines("Tread depth and date", n=2)), part="My car"),
        P("renewals", "Dates that come back", table(["What", "Year 1", "Year 2", "Year 3"], [1.8, 1, 1, 1], first=["Inspection", "Insurance", "Registration", "Parking permit", "Roadside help", "Winter tires on", "Winter tires off"], rows=18), part="My car"),
        P("phones", "Who to call", table(["Who", "Phone"], [1.4, 2], first=["Repair shop", "Roadside help", "Insurance", "Policy number", "Tire shop", "Body shop"], rows=20), part="My car"),
    ]
    for i in range(18):
        pages.append(P("service", "", rows_of(2, tag("Service", "Date ____________"), fields([("Mileage", 1), ("Shop", 1.6)]), checks(["Oil", "Oil filter", "Air filter", "Brakes", "Tires", "Lights", "Coolant", "Battery", "Wipers"], 3), lines("Other work and parts", n=2), fields([("Cost", 0.8), ("Next at", 1), ("Invoice in", 1)])), part="Service"))
    for i in range(20):
        pages.append(P("fuel", "Fuel or charging", table(["Date", "Mileage", "Amount", "Price", "Since last"], [1, 1.2, 1, 1, 1.1]), fields([("Average on this page", 1)]), part="Fuel"))
    for i in range(36):
        pages.append(P("trips", "Trips", table(["Date", "From - to", "Why", "Start", "End", "Total"], [0.9, 2, 1.3, 1, 1, 0.8], total="Total"), part="Trips"))
        if i % 9 == 8:
            pages.append(P("trip sum", "Trips added up", table(["Month", "Work", "Personal", "Together"], [1.2, 1, 1, 1], first=["", "", ""], rows=12), box("Notes for my records", ruled=True), part="Trips"))
    monthly = ["Tire pressure", "Tire tread", "Oil level", "Coolant", "Washer water", "All lights", "Horn", "Wipers", "Brake feel", "Belts and hoses", "Warning triangle", "First-aid kit"]
    for y in range(1, 4):
        pages.append(P("monthly check", "Ten-minute check", table(["Check"] + [x[0] for x in MONTHS], [3.4] + [0.62] * 12, first=monthly, rows=16, share=3), lines("Seen and to do", share=0.5), sub=f"Year {y}", part="Checks"))
        pages.append(P("year costs", "What the car cost", table(["For what", "Amount", "Note"], [1.6, 1, 1.8], first=["Fuel", "Service", "Repairs", "Tires", "Insurance", "Tax and permits", "Parking", "Car wash", "Fines"], rows=14, total=""), fields([("Mileage: start", 1), ("end", 0.8)], [("Cost of one mile or km", 1)]), sub=f"Year {y}", part="Year view"))
        pages.append(P("fuel chart", "Fuel cost by month", bars("Fuel cost in each month", [x[0] for x in MONTHS]), box("What I notice", ruled=True, share=0.4), sub=f"Year {y}", part="Year view"))
    for i in range(12):
        pages.append(P("repair", "", rows_of(2, tag("Repair", "Date ____________"), fields([("What was wrong", 1)], [("Mileage", 1), ("Shop", 1.4)]), box("What was done", ruled=True, least=52), fields([("Cost", 0.8), ("Warranty until", 1.2)])), part="Repairs"))
    for i in range(3):
        pages.append(P("parts", "Parts I bought", table(["Date", "Part and number", "Shop", "Price"], [0.9, 2.4, 1.3, 0.9]), part="Repairs"))
    pages += [P("long trip", "Before a long trip", checks(["Tires and spare tire", "Oil and washer fluid", "Lights clean", "Papers in the car", "Phone cable", "Water and snacks", "Blanket", "Flashlight", "Map for no signal", "Toll or pass", "Windows clean", "Spare key with a friend"], share=0.6), lines("My own points"), part="Checks"),
              P("accident", "After an accident", words("First get safe and call for help. Then write down:"), fields([("Date", 1), ("Time", 0.8)], "Place", "Other driver", [("License plate", 1), ("Phone", 1)], "Other insurance", "Witness"), grid("Sketch of the place", share=1), part="Checks", left=True),
              P("accident 2", "What happened", lines("In my own words"), fields([("Photos taken", 1), ("Police report no.", 1.4)]), part="Checks"),
              P("sell", "Ready to sell", checks(["Both keys", "Service pages in this book", "Invoices in one folder", "Car cleaned inside", "Photos in daylight", "Small lamps work", "Personal things out", "Saved addresses deleted"], share=0.5), fields([("Wanted price", 1), ("Lowest price", 1)]), table(["Who asked", "Phone", "Offer"], [1.6, 1.4, 1]), part="Checks")]
    return pages


# ---- 9. job search log (6 x 9) -----------------------------------------------------------------------------------------

def job_search(_year=None):
    pages = [
        P("aim", "The job I am looking for", box("Jobs that fit me", ruled=True), box("Places and travel time", ruled=True), box("Must have", ruled=True), box("Rather not", ruled=True), part="Start"),
        P("facts", "My facts for every form", words("Copy dates once, then forms take minutes."), rows_of(3, fields("Company and job", [("From", 1), ("To", 1)]), lines("What I did there", n=2)), part="Start"),
        P("facts 2", "School and courses", table(["What", "Where", "From - to"], [2, 1.6, 1.1], rows=8), sub("People who can speak for me"), table(["Name", "Phone or e-mail", "Asked"], [1.6, 2, 0.7], tick=(2,)), part="Start"),
    ]
    for q in ("I solved a problem", "I helped a team", "I learned something fast", "I made a mistake and fixed it", "I handled a hard customer", "I finished something under pressure"):
        pages.append(P("story", q, words("One true story you can tell in an interview."), box("What was going on?", ruled=True), box("What did I do?", ruled=True), box("What came out of it?", ruled=True), fields("Answers the question"), part="My stories"))
    for i in range(3):
        pages.append(P("index", "All applications", table(["No.", "Company", "Sent", "Answer"], [0.6, 2.4, 0.9, 1.3], first=list(range(i * 20 + 1, i * 20 + 21))), part="Index"))
    n = 0
    for week in range(1, 13):
        pages.append(P("week plan", f"Week {week}: plan", fields([("From", 1), ("To", 1)]), table(["Day", "What I will do", "Done"], [0.9, 3, 0.7], first=[d[:3] for d in DAYS[:6]], tick=(2,), rows=6, step=34), checks([], blank=4), box("Something good that is not job search", ruled=True, share=0.5), part=f"Week {week}"))
        for _ in range(5):
            n += 1
            pages.append(P("application", f"Application {n}", fields("Company", "Job title", [("Found at", 1.4), ("Sent on", 1)], [("Contact", 1.4), ("Phone", 1.2)]), box("Why this job? Words from the ad", ruled=True, share=1.2),
                           fields([("Resume version", 1), ("Pay in the ad", 1.1)]), table(["Follow-up", "Date", "What they said"], [1, 0.9, 2.4], first=["1st", "2nd", "3rd"], rows=3, step=24),
                           scale("Now", ["waiting", "interview", "offer", "closed"]), part=f"Week {week}"))
        pages.append(P("week back", f"Week {week}: look back", table(["This week", "How many"], [2.4, 1], first=["Applications sent", "Follow-ups", "People I spoke to", "Interviews", "Answers"], rows=5), box("What worked", ruled=True), box("What I try next week", ruled=True), scale("My energy", ["low", "okay", "good"]), part=f"Week {week}"))
    for i in range(8):
        pages += [P("prepare", "Before the interview", fields("Company", [("Date", 1), ("Time", 0.8)], "Where or which link", "Who will be there"), box("Three things I know about them", ruled=True), box("Three things they should know about me", ruled=True), box("My questions for them", ruled=True), part="Interviews", left=True),
                  P("debrief", "After the interview", box("What they asked", ruled=True, share=1.5), box("What went well", ruled=True), box("What I would say differently", ruled=True), checks(["Thank-you note sent", "Next step is clear"]), fields([("They answer by", 1)]), part="Interviews")]
    for i in range(2):
        pages.append(P("people", "People I talked to", table(["Name", "How we know", "Date", "Next step"], [1.5, 1.4, 0.8, 1.6]), part="People"))
    pages.append(P("offers", "Compare two offers", table(["", "Offer 1", "Offer 2"], [1.4, 1.4, 1.4], first=["Company", "Pay", "Hours", "Days off", "Way to work", "Team", "Learning", "Start date", "Contract"], rows=14), box("My feeling after one night", ruled=True, share=0.6), part="Offers"))
    return pages


# ---- 10. reading log for children (6 x 9) ----------------------------------------------------------------------------------

def _book_pages():
    top = [fields("Title", "Written by", [("Started", 1), ("Finished", 1)])]
    return [
        ("My favorite part", top + [box("I liked it when ...", ruled=True), box("Draw the best moment", share=1.4), stars()]),
        ("The hero", top + [side([box("Draw the hero")], [box("Three words for the hero", ruled=True)]), box("What does the hero want?", ruled=True), box("Would you be friends? Why?", ruled=True), stars()]),
        ("New words", top + [table(["Word", "I think it means"], [1, 2], rows=5, step=30), box("Use one new word in a funny sentence", ruled=True), box("Draw one of the words"), stars()]),
        ("Beginning, middle, end", top + [box("At the beginning", ruled=True), box("In the middle", ruled=True), box("At the end", ruled=True), scale("The end was", ["happy", "sad", "a surprise"]), stars()]),
        ("If I were the author", top + [box("I would change ...", ruled=True), box("My own title for this book", ruled=True, share=0.4), box("Draw a new cover", share=1.5), stars()]),
        ("A letter to a friend", top + [box("Dear ...", "Tell your friend about this book without giving away the end.", ruled=True, share=3), scale("My friend should", ["read it", "skip it"]), stars()]),
    ]


def kids_reading(_year=None):
    def chain(c, x0, x1, top, h):
        n = 0
        for r in range(6):
            for i in range(5):
                k = i if r % 2 == 0 else 4 - i
                cx, cy = x0 + 34 + k * (x1 - x0 - 68) / 4, top - 32 - r * (h - 60) / 5
                c.outline(kdp_pdf.circle(cx, cy, 24, n=40), GREY, 1.2)
                n += 1
                c.center(cx, cy + 9, str(n), 8, True, GREY)
                if i < 4:
                    d = 1 if r % 2 == 0 else -1
                    c.line(cx + d * 24, cy, cx + d * ((x1 - x0 - 68) / 4 - 24), cy, GREY, 1.2)
                elif r < 5:
                    c.line(cx, cy - 24, cx, cy - (h - 60) / 5 + 24, GREY, 1.2)

    def medal(c, x0, x1, top, h):
        cx, cy = (x0 + x1) / 2, top - 80
        c.poly([(cx - 34, cy), (cx - 60, cy - 100), (cx - 34, cy - 84), (cx - 16, cy - 104), (cx, cy - 20)], "#bdbdbd")
        c.poly([(cx + 34, cy), (cx + 60, cy - 100), (cx + 34, cy - 84), (cx + 16, cy - 104), (cx, cy - 20)], "#bdbdbd")
        c.disc(cx, cy, 62, DARK)
        c.disc(cx, cy, 52, "#ffffff")
        star(c, cx, cy, 38, fill=INK)

    pages = [
        P("me", "All about me", side([box("This is me", "Draw yourself with a book.", least=170)], [fields("Name", "Age", "Class", "Best friend", "Best animal")]), box("I like books about", ruled=True), box("My cozy reading place", ruled=True), box("Who reads with me?", ruled=True), part="About me"),
        P("ideas", "What can I read next?", checks(["a book with an animal in it", "a book with a map", "a book older than me", "a funny book", "a book about space", "a true story", "a book of poems", "a mystery", "a book my friend loves", "a book from the top shelf", "a book with a blue cover", "a comic", "a book about sport", "a fairy tale"], share=1), part="About me"),
    ]
    for i in range(3):
        pages.append(P("list", "My books", table(["No.", "Title", "Stars"], [0.6, 3.6, 0.9], first=list(range(i * 20 + 1, i * 20 + 21)), step=23), part="My list"))
    forms, n = _book_pages(), 0
    breaks = [
        [P("break bingo", "Reading bingo", words("Color a box when you have done it. Can you fill a row?"), picture(_bingo, 390), part="Challenge"),
         P("break words", "My word collection", table(["Word", "From which book"], [1.4, 2]), part="Words")],
        [P("break map", "Draw a map", words("Pick a place from a book. Where are the forest, the river and the house?"), box(share=1), part="Challenge"),
         P("break talk", "Talk with the hero", box("I ask:", ruled=True), box("The hero says:", ruled=True), box("I ask:", ruled=True), box("The hero says:", ruled=True), part="Challenge")],
        [P("break top", "My top five", rows_of(5, numbered(lambda i: tag(f"Place {i + 1}")), lines(n=2)), part="Challenge"),
         P("break comic", "Make a comic", words("Tell one scene in six pictures."), side([box("1"), box("3"), box("5")], [box("2"), box("4"), box("6")]), part="Challenge")],
        [P("break author", "A letter to an author", box("Dear ...", ruled=True), part="Challenge"),
         P("break words 2", "Words that sound funny", table(["Word", "What it sounds like"], [1.2, 2]), part="Words")],
        [P("break dinner", "Dinner with book people", words("Invite four people or animals from your books."), side([box("Guest 1", ruled=True), box("Guest 2", ruled=True)], [box("Guest 3", ruled=True), box("Guest 4", ruled=True)]), box("What do we eat, and what do we talk about?", ruled=True, share=0.7), part="Challenge"),
         P("break weather", "Weather in my books", table(["Book", "Sun, rain, snow or storm?"], [1.6, 2], rows=6, step=28), box("Draw the wildest weather"), part="Challenge")],
        [P("break my story", "My own story", fields("Title"), lines(), part="Challenge"),
         P("break my story 2", "My own story goes on", lines(share=1), box("A picture for my story", share=1), part="Challenge")],
    ]
    for block in range(6):
        name = f"Books {block * 10 + 1}-{block * 10 + 10}"
        for i in range(10):
            n += 1
            title, parts = forms[(n - 1) % len(forms)]
            pages.append(P("book: " + title, title, *parts, sub=f"Book {n}", part=name))
        pages += breaks[block]
    for i in range(12):
        pages.append(P("chain", "Thirty days of reading", words("Color one circle for each day you read."), picture(chain, 420), fields([("Month", 1), ("My goal", 1)]), part="Reading days"))
    for i in range(6):
        pages.append(P("minutes", "My reading minutes", table(["Week"] + [d[:2] for d in DAYS] + ["All"], [1.1] + [0.8] * 7 + [0.9], first=[f"{i * 9 + j}" for j in range(1, 10)], step=30, rows=9), box("The best minute of these weeks", ruled=True), part="Reading days"))
    pages += [P("authors", "Writers I know", table(["Name", "Books", "I like"], [1.6, 1.6, 1.6], step=30), part="My list"),
              P("places", "Places I traveled to in books", box("A real place", ruled=True), box("A place that does not exist", ruled=True), box("Draw the place where you would stay", share=1.6), part="Challenge"),
              P("animals", "Animals in my books", table(["Animal", "Book", "Nice or not?"], [1.3, 2, 1], rows=8, step=28), box("Draw the best animal"), part="Challenge"),
              P("questions", "Ask a grown-up", box("Which book did you love when you were my age?", ruled=True), box("Who read to you?", ruled=True), box("What was your favorite place to read?", ruled=True), box("Can you tell me the story in three sentences?", ruled=True), part="Challenge"),
              P("holiday", "My vacation reading plan", table(["Day", "Book", "Done"], [1, 3, 0.7], tick=(2,)), part="Reading days"),
              P("rules", "My rules for a reading club", fields("Name of the club"), checks([], blank=6), box("Secret sign of the club"), box("Members", ruled=True), part="Challenge"),
              P("sounds", "Read it aloud", words("Try the same line in different voices. Circle how it felt."), rows_of(5, lines("My line", n=1), scale("Voice", ["whisper", "robot", "giant"])), part="Challenge")]
    pages += [P("family book", "Read together", words("Pick one book for the whole family and ask everybody."), fields("Our book"), rows_of(3, fields([("Who", 1), ("Stars out of 5", 1)]), lines("What they said", n=2)), part="Challenge"),
              P("shelf", "Tidy my shelf", words("Give each book a place. Write what lives where."), rows_of(4, numbered(lambda i: tag(f"Shelf {i + 1}")), lines(n=3)), part="My list")]
    pages += [P("wishes", "Books I want to read", table(["Title", "Who told me about it?"], [2, 1.5]), part="My list"),
              P("lent", "Books I lent or borrowed", table(["Book", "Who", "Back"], [2, 1.4, 0.7], tick=(2,)), part="My list"),
              P("look back", "Look what I did!", fields("Books I finished", "Longest book", "Funniest book"), box("Reading is ...", ruled=True), box("Next year I want to", ruled=True), part="The end"),
              P("certificate", "", gap(30), picture(medal, 200), words("Reading star", 26, True, INK, middle=True), gap(8), words("This page belongs to somebody who read a lot of books.", 11, middle=True), gap(16),
                fields("Name", [("Books", 1), ("Date", 1.4)], h=40), part="The end")]
    return pages


def _bingo(c, x0, x1, top, h):
    boxes = ["Read in bed", "Read to a pet", "Read outside", "Read a poem aloud", "Read before breakfast", "Read under a table", "Read a road sign", "Read on a bus", "Read to someone older",
             "Read a map", "Read in a silly voice", "Read by flashlight", "Read a whole book in a day", "Read with a friend", "Read in the library", "Read something true"]
    cell = min((x1 - x0) / 4, (h - 6) / 4)
    for i, t in enumerate(boxes):
        x, y = x0 + (i % 4) * cell, top - (i // 4) * cell
        c.rect(x, y - cell, cell, cell, GREY, 1)
        for j, line in enumerate(kdp_pdf.wrap(t, 9.5, cell - 12, True)):
            c.text(x + 6, y - 18 - j * 13, line, 9.5, True, INK)


# ---- 11. garden log -------------------------------------------------------------------------------------------------------

def garden_log(_year=None):
    pages = [
        P("garden facts", "My garden", fields([("Size", 1), ("Soil", 1.4)], [("Last frost, about", 1), ("First frost, about", 1)], [("Sunny side", 1), ("Shady side", 1)], [("Water comes from", 1)]), box("What I want from this garden", ruled=True), box("What grew well last year", ruled=True), box("What I will not do again", ruled=True), part="Plan"),
        P("whole plan", "The whole garden", grid("Draw beds, paths, trees and the faucet", note="1 box = ______", cell=20), part="Plan"),
        P("sun map", "Where is the sun?", words("On one clear day, walk around three times and shade the dark places."), grid("Morning", cell=20), grid("Noon", cell=20), grid("Evening", cell=20), part="Plan"),
        P("year wheel", "Sow, plant, harvest: my year", words("Write a plant on each line, then mark S (sow), P (plant) and H (harvest) in the months."), table(["Plant"] + [x[:3] for x in MONTHS], [2.6] + [0.8] * 12), part="Plan"),
        P("year wheel 2", "Flowers and shrubs: my year", words("Mark B (blooms), C (cut back) and F (feed) in the months."), table(["Plant"] + [x[:3] for x in MONTHS], [2.6] + [0.8] * 12), part="Plan"),
    ]
    for i in range(3):
        pages.append(P("seeds", "Seed box", table(["Plant and variety", "Bought", "Use by", "How many", "Came up"], [2.6, 0.9, 0.9, 0.9, 1]), part="Seeds"))
    small = [["Clean the tools", "Sort old seeds", "Draw this year's beds", "Order seeds", "Feed the birds"], ["Sow the first pots indoors", "Prune on a dry day", "Look for the first shoots", "Clean pots", "Turn the compost"],
             ["Loosen the soil", "Sow hardy plants", "Divide large plants", "Fix supports", "Check the rain barrel"], ["Harden off young plants", "Pull weeds while small", "Plant potatoes", "Mulch the beds", "Sow a second row"],
             ["Plant out after the frost", "Tie up climbers", "Water in the morning", "Thin the rows", "Look under leaves"], ["Pick often", "Cut old blooms", "Feed pots", "Shade young plants", "Sow for fall"],
             ["Water deeply, not often", "Take cuttings", "Dry herbs", "Note the best plants", "Pick up fallen fruit"], ["Sow salad again", "Save seeds", "Order bulbs", "Trim the hedges", "Clean the greenhouse"],
             ["Harvest before the frost", "Plant bulbs", "Sow a green cover", "Store the harvest", "Move tender pots"], ["Rake leaves for the compost", "Lift tender roots", "Plant bare-root shrubs", "Cover empty beds", "Drain the hose"],
             ["Protect pots from frost", "Clean bird boxes", "Check stored fruit", "Repair fences", "Oil wooden handles"], ["Read this book again", "Write a wish list", "Plan the new beds", "Rest", "Look at the garden in winter light"]]
    for m in range(1, 13):
        name = f"Garden month {m}"
        pages += [
            P("month plan", "This month", side([checks(small[m - 1], share=1), checks([], blank=6, share=1)], [box("Sow and plant", ruled=True), box("Buy or borrow", ruled=True)]), words("Move jobs to the month that fits your weather."), month_grid(share=1.2, least=250), sub="Month: ______________", part=name, left=True),
            P("weeks", "Week by week", rows_of(5, numbered(lambda i: tag(f"Week {i + 1}", "Rain ______   Warmest ______   Coldest ______")), lines("Seen, done, sown", n=3)), part=name),
            P("month end", "Look around", table(["What is growing", "How it looks", "What it needs"], [1.6, 2, 2], share=1.2), box("Draw or stick in a photo", share=1.5), scale("This month was", ["too dry", "just right", "too wet"]), part=name),
        ]
    for i in range(16):
        pages.append(P("bed", "Bed plan", fields([("Bed or pot", 1.6), ("Size", 1), ("Year", 0.7)]), grid("Who stands where", cell=20, share=2.2, note="1 box = ______"), table(["Plant", "Last year here", "Planted on", "Result"], [1.8, 1.4, 1, 1.8], rows=7), part="Beds"))
    for i in range(24):
        pages.append(P("plant card", "", rows_of(2, tag("Plant card"), fields([("Name", 1.6), ("Variety", 1.2)], [("From", 1.4), ("Planted on", 1), ("Where", 1.2)], [("Height", 1), ("Space", 1), ("Blooms or crops in", 1.6)]), scale("Light", ["sun", "half shade", "shade"]), scale("Water", ["little", "normal", "a lot"]), lines("How it did", least=2)), part="Plants"))
    for i in range(5):
        pages.append(P("harvest", "Harvest list", table(["Date", "What", "How much", "Taste or use"], [0.9, 2, 1.2, 2.2]), part="Harvest"))
    for i in range(3):
        pages.append(P("trouble", "Trouble spots", rows_of(4, fields([("Plant", 1.4), ("Date", 0.8)]), lines("What I saw", n=1), lines("What I tried, and what happened", n=2)), part="Plants"))
    pages += [P("costs", "What the garden cost", table(["Date", "What", "Shop", "Price"], [0.9, 2.6, 1.6, 0.9], total="Total"), part="Harvest"),
              P("swap", "Swapped and given away", table(["Plant or seeds", "With whom", "Date"], [2.4, 2, 1]), part="Harvest"),
              P("tools", "Tools and care", table(["Tool", "Cleaned", "Sharpened", "Replace"], [2.4, 1, 1, 1], first=["Spade", "Fork", "Hoe", "Pruners", "Shears", "Saw", "Mower", "Watering can", "Hose"], rows=22), part="Harvest"),
              P("year end", "The garden year", box("The three best plants", ruled=True), box("Surprise of the year", ruled=True), box("What I learned about my soil", ruled=True), box("Next year I will", ruled=True), part="Look back"),
              P("wishes", "Wish list", table(["Plant", "Seen where", "Place in my garden"], [2, 1.8, 2]), part="Look back")]
    return pages


# ---- 12. craft fair and market log --------------------------------------------------------------------------------------------

def market_days(_year=None):
    pages = [
        P("calendar", "All events of the year", table(["No.", "Event", "Date", "Apply by", "Fee", "Got in"], [0.5, 2.6, 0.9, 1, 0.8, 0.7], first=list(range(1, 25)), tick=(5,)), part="Plan"),
        P("goals", "What I want this year", box("Which events suit my things?", ruled=True), box("How much do I need to sell for a good day?", ruled=True), box("New things I want to try at the booth", ruled=True), part="Plan"),
        P("packing", "Master packing list", side([sub("Booth"), checks(["Table", "Cloth", "Tent and weights", "Chair", "Lights", "Name sign", "Clips and tape", "Scissors", "Extension cord"], share=1)],
                                                 [sub("Selling"), checks(["Cash box and change", "Card reader, charged", "Price tags", "Bags and paper", "Order forms", "Business cards", "This book and pens", "Water and food", "Warm jacket"], share=1)]), checks([], 2, blank=14, share=0.6), part="Plan"),
    ]
    for i in range(2):
        pages.append(P("prices", "Products and prices", table(["Product", "Material cost", "Time", "Price", "Lowest price"], [2.4, 1, 0.8, 0.9, 1]), part="Plan"))
    for i in range(4):
        pages.append(P("stall", "Booth plan", fields([("For event", 1.6), ("Table size", 1)]), grid("Seen from above", note="1 box = ______"), grid("Seen from the front"), box("What people see first", ruled=True, share=0.4), part="Booth"))
    for e in range(1, 25):
        name, foot = f"Events {(e - 1) // 6 * 6 + 1}-{(e - 1) // 6 * 6 + 6}", f"Event {e}"
        pages += [
            P("event plan", f"Event {e}: plan", fields("Name of the event", [("Date", 1), ("Opens", 0.7), ("Closes", 0.7)], "Address and parking", [("Contact", 1.4), ("Phone", 1.2)], [("Booth no.", 0.8), ("Fee", 0.7), ("Set up from", 1)]),
              side([sub("To make before"), checks([], blank=7, share=1)], [sub("To bring"), checks([], blank=7, share=1)]), box("Ideas for this event: theme, season, offer", ruled=True), part=name, foot=foot, left=True),
            P("event stock", f"Event {e}: stock", table(["Product", "Price", "Taken", "Sold", "Home", "Make again"], [2.8, 0.8, 0.8, 0.8, 0.8, 0.8], tick=(5,)), part=name, foot=foot),
            P("event sales", f"Event {e}: sales", words("One line for each sale. For small things, make a tally mark."), table(["Time", "What", "How many", "Amount", "Cash", "Card"], [0.8, 2.8, 1, 1, 0.6, 0.6], tick=(4, 5), total="Total"), part=name, foot=foot),
            P("event back", f"Event {e}: look back", table(["Money", "Amount"], [2.4, 1], first=["Sales in cash", "Sales by card", "Fee", "Travel and food", "Material of sold things", "Left over"], rows=6), side([box("Sold best", ruled=True)], [box("Nobody wanted", ruled=True)]),
              box("Questions and wishes from visitors", ruled=True), fields([("Hours worked", 1), ("Weather", 1), ("Visitors, about", 1.2)]), scale("Go again", ["yes", "maybe", "no"]), part=name, foot=foot),
        ]
        if e % 6 == 0:
            pages.append(P("compare", "Six events side by side", table(["Event", "Sales", "Costs", "Left over", "Per hour"], [1.4, 1, 1, 1, 1], first=[f"Event {i}" for i in range(e - 5, e + 1)], rows=6, step=30),
                           bars("Left over from each event", [f"Event {i}" for i in range(e - 5, e + 1)]), box("Which one do I drop? Which one twice?", ruled=True), part="Compare"))
            pages.append(P("orders", "Orders taken at the booth", table(["Name", "Contact", "What", "By when", "Done"], [1.6, 1.8, 2.2, 0.9, 0.7], tick=(4,)), part="Orders"))
    pages += [P("people", "People I met", table(["Name", "Makes or does", "Contact", "Event"], [1.6, 1.8, 2, 0.8]), part="People"),
              P("mail", "Asked to hear from me", words("Only write people down who asked for it."), table(["Name", "E-mail or phone", "Interested in"], [1.6, 2.4, 1.8]), part="People"),
              P("year end", "The market year", table(["", "This year", "Last year"], [2, 1, 1], first=["Events", "Sales", "Fees", "Left over", "Best event", "Best product"], rows=6, step=30), box("What I change at the booth", ruled=True), box("Events to apply for first", ruled=True), part="Look back")]
    return pages
