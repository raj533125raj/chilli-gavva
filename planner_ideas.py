"""planner_ideas.py — ten pages that solve one real problem each (V1-I). Every page draws itself on a pdf_book.Book.

PAGES[key] = (title, draw, line under the title). draw(book) fills the free area below the heading, on A4, Letter, A5
and Half Letter. SETS says which planner gets which page.
"""
import pdf_design
from pdf_design import BOTTOM, fit_text, text_width, wrap_text
from planner_pages import C, K, L, R, T

SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _put(book, node, top=None, bottom=BOTTOM, left=None, width=None):
    book.draw(node, book.left if left is None else left, book.y if top is None else top, width or book.width, bottom)


def _head(book, x, top, width, words, high=16, size=8):
    pdf, st = book.pdf, book.st
    if st.get("soft"):
        pdf.fill(x, top - high, width, high, st["soft"])
    pdf.line(x, top - high, x + width, top - high, color=st["accent"], width=.8)
    pdf.text(x + 3, top - high + 4.5, words, size, True, st["accent"])


def _months(book, first, rows, low_text, cell_note="", share=.30):
    """A row for each thing, a box for each month."""
    pdf, st = book.pdf, book.st
    left, top, width = book.left, book.y, book.width
    name = width * share
    col, head = (width - name) / 12, 18
    row = (top - BOTTOM - head - 16) / rows
    _head(book, left, top, width, first, head)
    for n, month in enumerate(SHORT):
        pdf.text_center(left + name + (n + .5) * col, top - head + 5, month if col > 21 else month[0], 7.5, True, st["accent"])
    for r in range(rows):
        low = top - head - (r + 1) * row
        pdf.rect(left, low, name, row, color=st["cell"], width=.6)
        for n in range(12):
            x = left + name + n * col
            pdf.rect(x, low, col, row, color=st["cell"], width=.6)
            if cell_note:
                pdf.circle(x + col - 7, low + 7, 3.4, stroke=st["cell"], width=.7)
    pdf.text(left, BOTTOM + 3, fit_text(low_text, 8, width, max_lines=1, min_size=7)[0][0], 8, False, st["muted"])


def bills(book):
    _months(book, "Bill, day it is due", 13 if book.w < 450 else 19, "Write the amount into the month, colour the ring when it is paid.", "ring")


def runs_out(book):
    left, top, width, small = book.left, book.y, book.width, book.w < 450
    foot = 70 if small else 104
    node = T("", ["What", "Number is kept in", "Runs out on", "Ask or renew by", "Done"], [2.1, 1.7, 1.2, 1.4, .7], [], 24,
             ["Passport", "Identity card", "Driving licence", "Car check", "Travel insurance", "Home contract", "Phone contract", "Library card", "Smoke alarm battery", "First-aid box", "", ""][:12 if not small else 11])
    _put(book, node, top, BOTTOM + foot + 10)
    _put(book, K(L("This year I must not miss"), L("Can be ended now")), BOTTOM + foot, BOTTOM)


def comes_back(book):
    """52 small boxes for each thing with its own rhythm."""
    pdf, st = book.pdf, book.st
    small = book.w < 450
    left, top, width = book.left, book.y, book.width
    rows, name = (9 if small else 13), (0 if small else 128)
    row = (top - BOTTOM - 18) / rows
    ideas = ["Change the bed", "Clean the filter", "Water the big plant", "Back up the photos", "Descale the kettle", "Check the tyres", "Call Grandma"]
    for r in range(rows):
        y = top - r * row
        pdf.line(left, y - row + 5, left + width, y - row + 5, color=st["cell"], width=.5)
        idea = ideas[r] if r < len(ideas) else ""
        pdf.text(left, y - 12, idea, 9.5, True, st["ink"])
        if not idea:
            pdf.line(left, y - 14, left + 118, y - 14, color=st["line"], width=.6)
        ry = y - 12 if small else y - 26
        rx = left + (128 if small else 0)
        pdf.text(rx, ry, "every ____ weeks", 8, False, st["muted"])
        x0, w = (left, width) if small else (left + name, width - name)
        size = min(w / 26, (row - (24 if small else 12)) / 2)
        y0 = y - (18 if small else 4)
        step = w / 26
        for week in range(52):
            line, n = divmod(week, 26)
            x, low = x0 + n * step, y0 - (line + 1) * size - line * 1.5
            pdf.rect(x, low, step - 1.5, size - .5, color=st["cell"], width=.6)
            pdf.text(x + 1.8, low + size - 6.6, str(week + 1), 5.2 if small else 5.6, False, st["muted"])
    pdf.text(left, BOTTOM + 3, "Mark the weeks when it is due with a dot, then tick the dot.", 8, False, st["muted"])


def appointment(book):
    _put(book, R((.75, K((1.4, L("With whom, where")), (1, L("Day and time")), (1, L("Bring along")))),
                 (2.5, T("What I want to ask", ["My question", "The answer"], [1, 1.4], [], 34)),
                 (1.15, K(L("What we agreed"), C("What I do next"))),
                 (.6, K(L("Next appointment"), L("Costs, papers to come"))),
                 (.75, L("How it went, in one sentence"))))


def backwards(book):
    """From the day it must be ready, back to today."""
    pdf, st = book.pdf, book.st
    top, small = book.y, book.w < 450
    high = 44 if small else 52
    _put(book, K((2, L("It must be ready: what")), (1, L("On which day"))), top, top - high)
    top -= high + 8
    steps = ["The day", "1 day before", "3 days before", "1 week before", "2 weeks before", "3 weeks before", "4 weeks before", "6 weeks before", "8 weeks before", "Today"]
    row = (top - BOTTOM) / len(steps)
    left, spine = book.left, book.left + (76 if small else 100)
    pdf.line(spine, top - row / 2, spine, BOTTOM + row / 2, color=st["accent"], width=1.6)
    for n, words in enumerate(steps):
        mid = top - (n + .5) * row
        pdf.circle(spine, mid, 5, fill=st["accent"] if n in (0, len(steps) - 1) else "#ffffff", stroke=st["accent"], width=1.4)
        pdf.text(left, mid - 3, words, 8.5 if small else 9.5, True, st["ink"])
        pdf.text(left, mid - 14, "date: ________", 7.5, False, st["muted"])
        x0 = spine + 16
        for k in range(2):
            y = mid + (2 if small else 5) - k * min(20, row * .5)
            pdf.box(x0, y - 1, 8, color=st["accent"])
            pdf.line(x0 + 14, y - 1, book.right, y - 1, color=st["line"], width=.6)


def project(book):
    pdf, st = book.pdf, book.st
    small = book.w < 450
    top = book.y
    a = top - (70 if small else 96)
    _put(book, K((1.5, L("Finished means")), (1, L("Why it matters")), (1, L("Not part of it"))), top, a)
    a -= 8
    foot = BOTTOM + (74 if small else 104)
    left, width = book.left, book.width
    name, who = width * .36, width * .13
    weeks = 12
    col, head = (width - name - who) / weeks, 18
    rows = 9 if small else 14
    row = (a - foot - 8 - head) / rows
    _head(book, left, a, width, "Step", head)
    pdf.text(left + name + 3, a - head + 4.5, "Who", 8, True, st["accent"])
    for n in range(weeks):
        pdf.text_center(left + name + who + (n + .5) * col, a - head + 5, f"{n + 1}", 7.5, True, st["accent"])
    for r in range(rows):
        low = a - head - (r + 1) * row
        pdf.rect(left, low, name, row, color=st["cell"], width=.6)
        pdf.rect(left + name, low, who, row, color=st["cell"], width=.6)
        for n in range(weeks):
            pdf.rect(left + name + who + n * col, low, col, row, color=st["cell"], width=.6)
    _put(book, K(L("What can go wrong, and then"), L("Who must agree"), L("What it may cost")), foot, BOTTOM)


def reading(book):
    """Books with a bar: colour as far as you have read."""
    pdf, st = book.pdf, book.st
    small = book.w < 450
    top, rows = book.y, 8 if small else 11
    row = (top - BOTTOM) / rows
    for r in range(rows):
        y, low = top - r * row, top - (r + 1) * row + 7
        pdf.rect(book.left, low, book.width, row - 7, color=st["cell"], width=.6)
        pdf.text(book.left + 6, y - 13, "Title, writer", 7.5, True, st["accent"])
        pdf.line(book.left + 60, y - 15, book.left + book.width * .66, y - 15, color=st["line"], width=.6)
        pdf.text(book.left + book.width * .68, y - 13, "Began, ended", 7.5, True, st["accent"])
        x0, wide = book.left + 6, book.width - 12
        for n in range(20):
            pdf.rect(x0 + n * wide / 20, y - 31, wide / 20, 9, color=st["accent"], width=.5)
        pdf.fill(x0 + wide / 2 - .8, y - 33, 1.6, 13, st["accent"])                        # the middle of the book
        pdf.text(book.left + 6, low + 5, "One sentence I keep", 7.5, True, st["accent"])
        pdf.line(book.left + 88, low + 4, book.right - 6, low + 4, color=st["line"], width=.6)


def decision(book):
    _put(book, R((.55, K((2, L("The question")), (1, L("I decide until")))),
                 (2.6, T("Points from 0 to 5, times the weight", ["What matters to me", "Weight 1-3", "Way A", "Way B", "Way C"], [2.4, .9, 1, 1, 1], [], 24, [""] * (5 if book.w < 450 else 8) + ["Total"])),
                 (1, K(L("What my stomach says"), L("What I would tell a friend"))),
                 (.8, K(L("If it goes wrong, I can still"), L("Decided, and why")))))


def meals(book):
    """Meals above, the shopping strip below the cut line."""
    pdf, st = book.pdf, book.st
    small = book.w < 450
    top = book.y
    cut = BOTTOM + (top - BOTTOM) * .48
    _put(book, T("", ["Day", "Midday", "Evening", "Cook double, use up"], [.7, 1.6, 1.6, 1.4], [], 20, ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]), top, cut + 12)
    x = book.left
    while x < book.right:
        pdf.line(x, cut, min(x + 5, book.right), cut, color=st["ink"], width=.8)
        x += 9
    words = "cut here, take the list along"
    pdf.fill(book.w / 2 - 66, cut - 4, 132, 9, "#ffffff")
    pdf.text_center(book.w / 2, cut - 2.5, words, 7.5, True, st["muted"])
    first = K(C("Fruit and vegetables"), C("Bread and dry things"), C("Cold shelf"))
    second = K(C("Frozen"), C("Drinks"), C("House and bath"))
    _put(book, R((1, first), (1, second)), cut - 12, BOTTOM)


def pocket(book):
    """One sheet becomes a booklet with eight small pages: cover, seven days. The upper row stands on its head."""
    pdf, st = book.pdf, book.st
    top = book.y
    note = "Cut around the frame. Fold it in half three times and open it. Cut the thick line. Fold it lengthwise, push both ends together, close it like a book."
    lines = wrap_text(note, 8, book.width)
    for n, line in enumerate(lines):
        pdf.text(book.left, top - 8 - 10 * n, line, 8, False, st["muted"])
    top -= 10 * len(lines) + 8
    left, width, high = book.left, book.width, top - BOTTOM
    # the sheet lies on its side: four pages along the height, two across the width
    pw, ph = high / 4, width / 2
    book.turned = []
    names = [("My week", ""), "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    # lower row, left to right, seen with the sheet turned: back cover (Sunday), cover, Monday, Tuesday; upper row upside down: Saturday, Friday, Thursday, Wednesday
    order = [["Sunday", "My week", "Monday", "Tuesday"], ["Saturday", "Friday", "Thursday", "Wednesday"]]
    assert len(names) == 8
    for r, row in enumerate(order):
        for c, name in enumerate(row):
            # local page: origin at its lower left corner, pw wide, ph high
            if r == 0:                                   # turned 90 degrees: the top of the page looks to the middle line
                a, b, cc, d, e, f = 0, 1, -1, 0, left + width, BOTTOM + c * pw
            else:
                a, b, cc, d, e, f = 0, -1, 1, 0, left, BOTTOM + (c + 1) * pw
            turned = []
            pdf.pages[-1].append(f"q {a} {b} {cc} {d} {e:.1f} {f:.1f} cm")
            pdf.rect(0, 0, pw, ph, color=st["cell"], width=.6)

            def write(x, y, words, size, color, m=(a, b, cc, d, e, f)):
                """Turned words, placed on the paper itself: readers of the file see where they really stand."""
                red, green, blue = pdf_design._rgb(color)
                px, py = m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]
                turned.append(f"{red:.3f} {green:.3f} {blue:.3f} rg BT /F2 {size:g} Tf {m[0]} {m[1]} {m[2]} {m[3]} {px:.1f} {py:.1f} Tm ({pdf_design._pdf_text(words)}) Tj ET 0 g")
                book.turned.append((px, py, px + m[0] * pdf_design.text_width(words, size, True), py + m[1] * pdf_design.text_width(words, size, True)))
            write(10, ph - 22, name, 13 if name != "My week" else 18, st["accent"])
            y = ph - 40
            if name == "My week":
                for words in ("From, to", "The one big thing", "Do not forget", "Call", "Buy"):
                    write(10, y, words, 7.5, st["muted"])
                    pdf.line(10, y - 20, pw - 10, y - 20, color=st["line"], width=.6)
                    pdf.line(10, y - 38, pw - 10, y - 38, color=st["line"], width=.6)
                    y -= 52
                    if y < 46:
                        break
            else:
                while y > 60:
                    pdf.line(10, y, pw - 10, y, color=st["line"], width=.6)
                    y -= 18
                for k in range(3):
                    pdf.box(10, 12 + 14 * k, 8, color=st["accent"])
                    pdf.line(24, 12 + 14 * k, pw - 10, 12 + 14 * k, color=st["line"], width=.6)
            pdf.pages[-1].append("Q")
            pdf.pages[-1] += turned
    mid = left + width / 2
    pdf.line(mid, BOTTOM + pw, mid, BOTTOM + 3 * pw, color=st["ink"], width=2.2)


PAGES = {
    "bills": ("A year of bills", bills, "One look shows what is due and what is paid."),
    "runs_out": ("Papers that run out", runs_out, "No numbers and no passwords here, only where to find them."),
    "comes_back": ("Jobs that come back", comes_back, "Every job has its own rhythm. One box is one week of the year."),
    "appointment": ("Appointment sheet", appointment, "Write the questions at home, the answers while you are there."),
    "backwards": ("Backwards from the date", backwards, "Begin at the top with the date, then ask: what must be done before that?"),
    "project": ("A project and its twelve weeks", project, "Draw a bar over the weeks a step needs."),
    "reading": ("Books with a progress bar", reading, "Colour the bar as far as you have read."),
    "decision": ("A hard decision", decision, "Give each thing a weight, then points. The highest total is a hint, not an order."),
    "meals": ("Meals and shopping", meals, "Plan above, shop below: the list comes off along the line."),
    "pocket": ("Pocket week to fold", pocket, "One sheet, no glue: a booklet for your pocket."),
}
SETS = {
    "year": ["bills", "runs_out", "comes_back", "appointment", "backwards", "decision", "pocket"],
    "habit": ["comes_back", "decision", "pocket"], "study": ["backwards", "reading", "project", "pocket"], "kitchen": ["meals"],
    "adhd_planner": ["comes_back", "backwards", "appointment", "pocket"], "baby_tracker": ["appointment", "comes_back"], "event": ["backwards", "decision"], "wedding": ["decision"],
    "fitness_planner": ["comes_back", "pocket"], "small_business_log": ["bills", "project", "backwards"], "teacher_planner": ["project", "appointment", "pocket"],
    "kids_chore_reward": ["reading", "pocket"],
}


def pages(name, group="Problem solvers"):
    return [(group, *PAGES[key]) for key in SETS.get(name, ())]


def draw(book, node):
    """A page of this library is a function, every other page a layout tree."""
    node(book) if callable(node) else book.draw(node, book.left, book.y, book.width, BOTTOM)
