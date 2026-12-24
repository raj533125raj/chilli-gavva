"""kdp_books.py - the shelf of Amazon paperbacks (U1): build a book folder and remember what the owner did with it.

build(n, out_dir) writes interior.pdf, cover.pdf, front.png, listing.json and UPLOAD.txt, reads them back with
kdp_rules.check_book and refuses a book that breaks a rule. Nothing here uploads, sells or signs in anywhere: the owner
puts the files on KDP himself. State (ready, uploaded, live, sold) is kept in the private database only.
"""
import json
import shutil
import tempfile
from pathlib import Path

import kdp_covers
import kdp_library
import kdp_library2
import kdp_listing
import kdp_pages
import kdp_pdf
import kdp_rules
from kdp_pages import INK, GREY, Look, P, fields, gap, words

SHELF = [   # number = place in this list + 1. dated books carry the year in the title.
    {"key": "planner_2027", "make": "planner", "trim": "8.5x11", "year": 2027, "look": Look("bar", 1.9),
     "title": "Large Print 2027 Planner", "subtitle": "Weekly and Monthly Pages with Big Letters and Wide Lines, January to December, Monday Start",
     "tips": ["Every month starts with a month page, then come its weeks, two pages for each week.", "Write fixed appointments on the month page first, then copy them into the week.", "Keep the box To do short: five things are enough.", "After three months, take ten minutes for the look back."]},
    {"key": "appointments_2027", "make": "appointments", "trim": "8.5x11", "year": 2027, "look": Look("double"),
     "title": "2027 Appointment Book", "subtitle": "Half-Hour Rows from 8 to 8 for Salons, Studios and One-Person Services, with Client List",
     "tips": ["Write your services with their usual minutes first. Then you see how many rows a booking needs.", "Each row is half an hour. Draw a line down for longer appointments.", "Write the phone number beside new names, so you can call if something changes.", "On Sunday, add up the week in the last line of the page."]},
    {"key": "family_2027", "make": "family", "trim": "8.5x11", "year": 2027, "look": Look("block"),
     "title": "2027 Family Planner", "subtitle": "One Row for Each Person and One Week on Two Pages, with School Dates, Chores and Birthdays",
     "tips": ["Write one name in each row, for example the oldest at the top. Keep the same order all year.", "The row Everyone is for plans you share.", "Sit down together once a week and fill in the next one.", "Things for later go into the column Next week."]},
    {"key": "bills_2027", "make": "bills", "trim": "8.5x11", "year": 2027, "look": Look("line"),
     "title": "2027 Bill and Budget Planner", "subtitle": "Plan Each Month, Tick Off the Bills and See Where the Money Went",
     "tips": ["Start with the list of all bills. It takes one evening and helps all year.", "At the start of a month, fill in the plan and copy the due days.", "Write down spending every day or two. Ten days fit on one page.", "On the last day, compare plan and real and choose one thing for next month."]},
    {"key": "income_expense", "make": "income_expense", "trim": "8.5x11", "look": Look("double"),
     "title": "Income and Expense Log", "subtitle": "Twelve Months for a One-Person Business, with Month-End Checks, Unpaid Invoices and a Receipt Finder",
     "tips": ["Give your costs numbers on the page My cost groups.", "Money you get goes on the left pages, money you pay on the pages after it.", "Do the month-end check with the bank statement next to you.", "This book is for your records. For tax questions, ask a professional."]},
    {"key": "order_book", "make": "order_book", "trim": "8.5x11", "look": Look("block"),
     "title": "Order Book for Small Shops", "subtitle": "160 Customer Orders with Promise Dates, Tick Steps, Drawing Pages and a Numbered Index",
     "tips": ["Every order has a number. Write the name into the index at the same time.", "Copy the promised day to the page Due soon.", "Tick the steps as you go. Anybody in the shop then sees where an order stands.", "Use a Special order page when a drawing helps."]},
    {"key": "home_care", "make": "home_care", "trim": "8.5x11", "look": Look("bar"),
     "title": "Home Maintenance Log", "subtitle": "Repairs, Appliances, Season Checklists and Projects for Five Years in One Place",
     "tips": ["Fill in the first pages in one walk through the house.", "Give each machine its own page and note every service.", "Look at the season list four times a year. It is made for five years.", "Number the repairs and write them into the repair index."]},
    {"key": "car_log", "make": "car_log", "trim": "6x9", "look": Look("bar", 1, 21, True),
     "title": "Car Service and Mileage Log", "subtitle": "Service, Fuel, Trips, Repairs and Yearly Costs of One Car, Sized for the Glove Box",
     "tips": ["Keep this book and a pen in the glove box.", "Copy the service times from the owner's manual of your car.", "Write the mileage at every stop for fuel. Mistakes show up early.", "When you sell the car, the service pages show how it was looked after."]},
    {"key": "job_search", "make": "job_search", "trim": "6x9", "look": Look("line", 1, 22, True),
     "title": "Job Search Log", "subtitle": "Sixty Applications with Follow-Up Dates, Interview Pages and a Weekly Look Back",
     "tips": ["Fill in My facts first. You will copy from it many times.", "Plan the week on Monday, look back on Friday.", "Use one page for each application and write down every answer.", "Before an interview, read your stories again."]},
    {"key": "kids_reading", "make": "kids_reading", "trim": "6x9", "look": Look("dots", 1.05, 25, True),
     "title": "My Reading Log", "subtitle": "Sixty Books for Young Readers Ages 7-12, with Questions, Drawings and Challenges",
     "tips": ["Write each finished book into the list and on its own page.", "Each page asks something different. If you do not like a question, draw instead.", "After every ten books there is a challenge.", "Color a circle on every day you read, even if it was only one page."]},
    {"key": "garden_log", "make": "garden_log", "trim": "8.5x11", "look": Look("line"),
     "title": "Garden Planner and Log", "subtitle": "Month Pages, Bed Plans, Plant Cards and Harvest Lists for Any Year",
     "tips": ["Start in any month and write its name at the top.", "The small jobs are ideas. Move them to the month that fits your weather.", "Draw every bed once a year. Next year you will know what stood where.", "Give new plants a card on the day you plant them."]},
    {"key": "market_days", "make": "market_days", "trim": "8.5x11", "look": Look("dots"),
     "title": "Craft Fair and Market Log", "subtitle": "Plan, Stock Count, Sales and Look Back for 24 Events",
     "tips": ["Write all events of the year on the first page, with the last day to apply.", "Each event has four pages: plan, stock, sales and look back.", "Count the stock before you leave and again at home.", "After six events, compare them side by side."]},
    # ---- eight more (U1-K) ----
    {"key": "wedding", "make": "wedding", "trim": "8.5x11", "look": Look("double"),
     "title": "Our Wedding Planning Book", "subtitle": "Countdown, Budget, Guest List, Vendors, Seating and Day Schedule for Couples Who Plan It Themselves",
     "tips": ["Start with the page Our wedding, together and with a pencil.", "The countdown has ideas for twelve months. With less time, do two pages in one month.", "Give every vendor a page and write down what you agreed.", "On the day, hand the schedule pages to a helper."]},
    {"key": "lesson_plans", "make": "lesson_plans", "trim": "8.5x11", "look": Look("block"),
     "title": "Undated Teacher Lesson Planner", "subtitle": "Forty School Weeks on Two Pages Each, with Class Lists, Term Reviews and Substitute Pages",
     "tips": ["Write the dates into the week when you reach it. No page is lost in the holidays.", "Each day has eight lesson boxes. Leave empty what you do not teach.", "Fill in one substitute page early, for a day when you are ill.", "After ten weeks, look back before you plan on."]},
    {"key": "cleaning_clients", "make": "cleaning_clients", "trim": "6x9", "look": Look("bar", 1, 22, True),
     "title": "Cleaning Business Client Log", "subtitle": "Two Pages for Each of 36 Clients, with Week Rounds, First-Visit Quotes and Supplies",
     "tips": ["Give each client a number and write it into the list.", "The left page is about the home, the right page about the visits.", "Do not write alarm codes or where a key is hidden into this book.", "Plan the round on Sunday and check who still has to pay."]},
    {"key": "print_3d", "make": "print_3d", "trim": "8.5x11", "look": Look("bar"),
     "title": "3D Print Log", "subtitle": "Settings and Results of 144 Prints, with Spool Cards, Printer Care and Design Sketches",
     "tips": ["Write the settings down before the print starts, the result when it is done.", "Copy the best ones to the page Settings that worked.", "Give each spool a card on the day you open it.", "After 24 prints, count what went wrong most often."]},
    {"key": "pottery", "make": "pottery", "trim": "6x9", "look": Look("dots", 1, 22, True),
     "title": "Pottery Project Log", "subtitle": "Sixty Pieces from Clay to Kiln, with Test Tiles, Glaze Cards and Firing Logs",
     "tips": ["Scratch the page number into the foot of the piece.", "Draw the piece before you glaze it.", "Write test tiles down at once. Colors change in the kiln.", "Let a bad piece have its page too. It teaches the most."]},
    {"key": "camping", "make": "camping", "trim": "6x9", "look": Look("block", 1, 22, True),
     "title": "Camping and RV Trip Log", "subtitle": "Two Pages for Each of 40 Stops, with Packing Lists, Route Plans and Room for Memories",
     "tips": ["Fill in the left page when you arrive, the right page before you leave.", "Write down good site numbers for the next visit.", "Tick the packing lists with a pencil and use them again.", "Let everybody in the crew write a page."]},
    {"key": "family_history", "make": "family_history", "trim": "8.5x11", "look": Look("line"),
     "title": "Family History Research Log", "subtitle": "People, Families, Sources and Interviews for Everyone Who Follows the Family Tree",
     "tips": ["Start with yourself and go back one step at a time.", "Give every source a number and write it next to each fact.", "Note searches that found nothing, too. It saves the second visit.", "Talk to the oldest people first."]},
    {"key": "minutes_book", "make": "minutes_book", "trim": "8.5x11", "look": Look("double"),
     "title": "Meeting Minutes Book", "subtitle": "Two Pages for Each of 48 Meetings, with Decisions, Tasks, Votes and Attendance for Clubs and Boards",
     "tips": ["The left page is for the talk, the right page for what comes out of it.", "Write each decision as one full sentence and read it aloud.", "Copy important decisions into the index.", "Begin each meeting with the open tasks of the last one."]},
]


def _title_page(book):
    def rule(c, x0, x1, top, h):
        mid = (x0 + x1) / 2
        c.fill(mid - 60, top - 6, 120, 3, INK)
        c.disc(mid, top - 4.5, 5, INK)
    big = 26 if book["trim"] == "6x9" else 34
    owner = "This book belongs to" if book["key"] != "order_book" else "Shop"
    return P("title", "", gap(70, 1), words(book["title"], big, True, INK, middle=True), gap(10), kdp_pages.picture(rule, 24), gap(4),
             words(book["subtitle"], max(16.2 if book["look"].big > 1.8 else 0, big * 0.42), middle=True), gap(40, 2), fields(owner, [("From", 1), ("To", 1)], h=36), gap(30, 0.6))


def _contents_page(entries, tips):
    def make(k, room):
        s = k.body + 1

        def draw(c, x0, x1, top, h):
            tips_high = sum(len(kdp_pdf.wrap(t, s, room - 22)) * s * 1.35 + 7 for t in tips) + s + 26
            step = min(25 * max(1, k.big * 0.9), (h - 26 - tips_high) / max(1, len(entries)))
            y = top - step + 4
            for name, page in entries:
                c.text(x0, y, name, s, False, INK)
                c.right(x1, y, str(page), s, True, INK)
                x = x0 + kdp_pdf.width(name, s) + 8
                while x < x1 - 34:
                    c.fill(x, y, 1.2, 1.2, GREY)
                    x += 6
                y -= step
            y = top - h + tips_high - s - 2
            c.text(x0, y, "How to use this book", s + 2.5, True, INK)
            y -= 8
            for number, tip in enumerate(tips, 1):
                y -= 5
                for i, line in enumerate(kdp_pdf.wrap(tip, s, room - 22)):
                    y -= s * 1.35
                    if i == 0:
                        c.text(x0, y, f"{number}.", s, True, INK)
                    c.text(x0 + 22, y, line, s, False, INK)
        return 300, 1, draw
    return make


def pages_of(book):
    """The finished page list: title page, contents with real page numbers, then the book."""
    year = book.get("year")
    entries = []
    body = getattr(kdp_library if hasattr(kdp_library, book["make"]) else kdp_library2, book["make"])(year)
    if book.get("extra"):
        body = book["extra"](body)
    front = [_title_page(book), P("contents", "What is inside", _contents_page(entries, book["tips"]), part="")]
    pages = kdp_pages.paginate(front + body, kdp_library.spare())
    seen = set()
    for number, page in enumerate(pages, 1):
        part = page["part"]
        if part and part not in seen and part not in ("Extra pages",):
            seen.add(part)
            entries.append((part, number))
    if len(entries) > 26:                 # week 1..12 or event 1..24: name the first of each group only
        short, last = [], None
        for name, number in entries:
            stem = "".join(ch for ch in name if not ch.isdigit()).strip()
            if stem != last:
                short.append((name, number))
            last = stem
        entries[:] = short
    return pages


def draw_inside(book):
    return kdp_pages.draw_book(pages_of(book), book["trim"], book["look"])


FILES = ("interior.pdf", "cover.pdf", "front.png", "listing.json", "UPLOAD.txt")


class BookError(ValueError):
    """A book that breaks a KDP rule is never handed out."""


def book(n):
    if not 1 <= int(n) <= len(SHELF):
        raise BookError(f"there is no book {n}; the shelf has 1 to {len(SHELF)}")
    return SHELF[int(n) - 1]


def for_year(item, year):
    """The same book for another year (dated books only)."""
    if not item.get("year") or item["year"] == year:
        return item
    old, new = str(item["year"]), str(year)
    return {**item, "idea": item.get("idea", item["key"]), "key": item["key"].replace(old, new), "year": year,
            "title": item["title"].replace(old, new), "subtitle": item["subtitle"].replace(old, new)}


def draw_cover(item, pages=None, sheets=None):
    pages = pages or pages_of(item)
    sheets = sheets or kdp_pages.draw_book(pages, item["trim"], item["look"])
    return kdp_covers.draw(item, len(pages), kdp_listing.points(item, pages), [sheets[i] for i in kdp_listing.shown(item, pages)])


def build(n, out_dir, year=None):
    """Write <out_dir>/<nn>-<key>/ and return the folder; everything is read back first and a broken rule stops it."""
    item, out_dir = book(n), Path(out_dir)
    item = for_year(item, year) if year else item
    pages = pages_of(item)
    sheets = kdp_pages.draw_book(pages, item["trim"], item["look"])
    out_dir.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".kdp-", dir=str(out_dir)))
    try:
        kdp_pdf.write(temp / "interior.pdf", sheets)
        cover = draw_cover(item, pages, sheets)
        kdp_pdf.write(temp / "cover.pdf", [cover], colour=True)
        kdp_covers.front_picture(cover, item["trim"], len(pages), 900).save(temp / "front.png", optimize=True)
        data = kdp_listing.listing(item, pages)
        (temp / "listing.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (temp / "UPLOAD.txt").write_text(kdp_listing.upload_text(data), encoding="utf-8")
        problems = kdp_rules.check_book(temp)
        if problems:
            raise BookError(f"{item['title']}: {problems[:4]}")
        folder = out_dir / f"{int(n):02d}-{item['key']}"
        folder.mkdir(exist_ok=True)
        for name in FILES:
            shutil.move(str(temp / name), str(folder / name))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return folder


# ---- plug points of the robot (cowork_channel.PARTS, message_diet.EVENING_PARTS) ----------------------------

def run(db_path=None, now=None):
    import kdp_desk
    return kdp_desk.run(db_path, now)


def evening_line(db_path=None, now=None):
    import kdp_desk
    return kdp_desk.evening_line(db_path, now)


def mark_reported(db_path=None, now=None):
    import kdp_desk
    return kdp_desk.mark_reported(db_path, now)
