"""kdp_listing.py - the words of every paperback for Amazon KDP (U1-E): true facts only.

Numbers in the points are written as <page type> and filled with the count from the finished pages; size and page count
come from the finished PDF. Search phrases come from specs/books/ideas.json, each seen in real titles. ai_answer() says
which words and pictures were made with an AI tool, because KDP asks and wants a true answer.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

IDEAS = Path(__file__).resolve().parent / "specs" / "books" / "ideas.json"
INCHES = {"6x9": "6 x 9 inches", "8.5x11": "8.5 x 11 inches"}

# make: who it is for / what it does (2 sentences), four points for back cover and listing, two inside pages for the back,
# three category ideas (words to look for in KDP's list), and one honest line about what the book is not
TEXT = {
    "planner": {
        "about": "A 2027 planner for everyone who is tired of tiny letters. Every printed word and number is 16 point or larger, and the pages stay simple.",
        "points": ["<month> month pages with real 2027 dates, weeks start on Monday", "<week left> weeks, two pages for each week", "Pages for birthdays, important dates, phone numbers and gift ideas", "<look back> short look-back pages, one after every three months"],
        "show": ("month", "week left"), "not": "It has no hourly rows. Choose an appointment book if you plan by the hour.",
        "cats": ["Calendars and planners", "Aging or large print living", "Time management"]},
    "appointments": {
        "about": "A 2027 appointment book for people who work alone with clients: hair, nails, lessons, repairs, studio time. Every day has a column with half-hour rows from 8 to 8.",
        "points": ["<week left> weeks on two pages each, half-hour rows from 8 am to 8 pm", "<month> month pages with real 2027 dates, weeks start on Monday", "<clients> pages of client list, plus a waiting list and a page for vouchers sold", "Your services with their usual minutes on one page"],
        "show": ("week left", "clients"), "not": "It has one column for each day, so it fits one person and not a team.",
        "cats": ["Small business", "Beauty and hair styling business", "Calendars and planners"]},
    "family": {
        "about": "A 2027 planner for a whole household. Each person has a row, each day has a column, and one week is always two open pages.",
        "points": ["<week left> weeks on two pages each, one row for each person", "<month> month pages with real 2027 dates, weeks start on Monday", "Pages for school dates, chores, birthdays and the numbers you need", "A page for funny things we said and one for the best of the year"],
        "show": ("week left", "chores"), "not": "It has rows for a household of up to five people and one shared row.",
        "cats": ["Family activities", "Parenting and family organization", "Calendars and planners"]},
    "bills": {
        "about": "A 2027 planner for the money of a household. Plan the month, tick off the bills, write down what you spend and compare at the end.",
        "points": ["<plan> month plans, each with a page for bills and due days", "<spending> pages for daily spending, ten days or so on each", "<quarter> pages that show three months in one view", "Lists for subscriptions, yearly bills, savings pots and money you owe"],
        "show": ("due", "spending"), "not": "It is a paper record without currency signs. It gives no financial advice.",
        "cats": ["Budgeting and personal money", "Home organization", "Calendars and planners"]},
    "income_expense": {
        "about": "A paper log for people who run a business alone and want one place for money in and money out. The months are not dated, so you can start at any time.",
        "points": ["12 months, each with two pages for money in and three for money out", "<month end> month-end checks and <unpaid> lists of unpaid invoices", "<quarter> quarter views and three pages for the whole year", "<receipts> pages to find a receipt again"],
        "show": ("money in", "month end"), "not": "It is a book for your own records. For tax questions, ask a professional.",
        "cats": ["Bookkeeping", "Small business", "Home-based business"]},
    "order_book": {
        "about": "An order book for makers and small shops that take orders by message, by phone or at the counter. Every order has a number, a promised day and steps to tick.",
        "points": ["160 numbered orders, two on each page", "<custom> special order pages with room for a drawing", "<index> index pages, so you can find an order by its number", "<due> pages for what is due soon and <regulars> for regular customers"],
        "show": ("order", "custom"), "not": "The pages have no carbon copies. Take a photo if the customer wants one.",
        "cats": ["Small business", "Retail", "Crafts and hobbies as a business"]},
    "home_care": {
        "about": "One book for the care of a home: what was repaired, who did it, when the filter was changed and which paint is on the wall.",
        "points": ["<appliance> machine pages for service dates and notes", "<season> season checklists: spring, summer, fall and winter for five years", "<repair> repair pages with an index", "<room> room pages, plus pages for paint, sizes, warranties and helpers"],
        "show": ("appliance", "season"), "not": "The lists are reminders. For gas, power and roofs, ask a professional.",
        "cats": ["Home maintenance and repair", "Home improvement how-to", "Home organization"]},
    "car_log": {
        "about": "A log for one car, small enough for the glove box. Service, fuel, trips and repairs stay together until the day you sell the car.",
        "points": ["<service> service pages and <repair> repair pages", "<fuel> pages for fuel or charging and <trips> for trips", "<year costs> yearly cost pages with a chart to fill in", "Checklists for a long trip, after an accident and before you sell"],
        "show": ("service", "trips"), "not": "It is a book for your own records. Ask what your employer or tax office accepts.",
        "cats": ["Automotive repair and maintenance", "Automobile ownership", "Transportation"]},
    "job_search": {
        "about": "A log for the weeks between jobs. It remembers what you sent, to whom and when to ask again.",
        "points": ["<application> application pages with follow-up dates", "12 week plans, each with a look back on Friday", "<prepare> pages to prepare an interview and <debrief> for notes after it", "<story> pages for your own work stories, plus a page to compare two offers"],
        "show": ("application", "week plan"), "not": "It keeps your search in order. It cannot promise a job.",
        "cats": ["Job hunting", "Interviewing", "Resumes and career planning"]},
    "kids_reading": {
        "about": "A reading log for children from about 7 to 12 years. Each book gets one page, and the question changes from page to page: the hero, new words, a letter to a friend.",
        "points": ["60 book pages with six different kinds of questions", "Reading bingo, a comic, a map and other challenges between the books", "<chain> pages with 30 circles to color, one for each reading day", "Lists for books to read, writers and new words"],
        "show": ("book: The hero", "break bingo"), "not": "It is made for any book your child reads and does not follow a school program.",
        "cats": ["Children's activity books", "Children's reading and writing", "Children's journal writing"]},
    "garden_log": {
        "about": "A garden book for beds, pots and small plots. It has no printed dates, so you can start in any month and in any climate.",
        "points": ["<month plan> months, each with a job list, week notes and a look around", "<bed> bed plans with a dot grid", "<plant card> pages of plant cards, two on each page", "<harvest> pages of harvest lists, plus seeds, tools and costs"],
        "show": ("bed", "plant card"), "not": "The small job lists are ideas. Your weather decides the right week.",
        "cats": ["Garden design", "Vegetable gardening", "Gardening techniques"]},
    "market_days": {
        "about": "A log for people who sell what they make at craft fairs and markets. Each event has four pages, from the packing list to the look back.",
        "points": ["24 events with four pages each: plan, stock, sales, look back", "<compare> pages that show six events side by side", "<stall> booth plans with a dot grid", "<orders> pages for orders taken at the booth, plus a packing list"],
        "show": ("event stock", "event back"), "not": "It is a book for your own records. For tax questions, ask a professional.",
        "cats": ["Crafts and hobbies as a business", "Small business", "Sales and selling"]},
    "wedding": {
        "about": "A planning book for couples who organize the wedding themselves. It goes from the first ideas to the thank-you notes, with a page for every vendor.",
        "points": ["<countdown> countdown pages, one for each month, with ideas and open questions", "Room for 252 guests with invitations, replies and tables", "<vendor> vendor pages for prices, payments and what you agreed", "<seating> seating pages with three round tables each, plus a day schedule and a rain plan"],
        "show": ("countdown", "vendor"), "not": "It has no year printed inside, so it fits any wedding date.",
        "cats": ["Wedding planning", "Event planning", "Weddings"]},
    "lesson_plans": {
        "about": "A lesson planner without dates. You write the dates yourself, so it can start in any week of the school year.",
        "points": ["40 school weeks, each on two facing pages", "Eight lesson boxes for every day from Monday to Friday", "<class list> class lists, a timetable and a seating plan", "<substitute> pages for a substitute teacher and <parents> for talks with parents"],
        "show": ("week left", "week right"), "not": "It is a planning book and does not follow a certain curriculum.",
        "cats": ["Lesson planning", "Classroom management", "Education and teaching"]},
    "cleaning_clients": {
        "about": "A client book for people who clean homes and offices on their own or with a small team. Each client has two facing pages: the home on the left, the visits on the right.",
        "points": ["36 clients with two pages each", "<round> week rounds to plan the route", "<first visit> pages for a first visit and a quote", "<supplies> supply lists, plus pages for money by month"],
        "show": ("client", "visits"), "not": "It is a book for your own records. For tax questions, ask a professional.",
        "cats": ["Small business", "House cleaning", "Customer relations"]},
    "print_3d": {
        "about": "A log for people who print at home or in a workshop. The settings stand next to the result, so you can find out why a print worked.",
        "points": ["144 prints, two on each page, with settings and result side by side", "<index> index pages to find a print again", "<spool> pages of spool cards and <care> for printer care", "<design> grid pages for your own designs, plus a print queue"],
        "show": ("print", "design"), "not": "It works with any printer. It does not give settings for a certain machine.",
        "cats": ["3D printing", "Crafts and hobbies", "Computer-aided design"]},
    "pottery": {
        "about": "A log for people who make pottery at home, in a class or in a studio. Each piece gets one page, from the lump of clay to the finished form.",
        "points": ["60 pieces with a sketch, dates and glazes", "<tiles> pages for test tiles and <glaze> for glaze cards", "<firing> firing logs with time and temperature", "<sketch> dot grid pages for new forms"],
        "show": ("piece", "tiles"), "not": "It is for writing down your own work and is not a pottery course.",
        "cats": ["Pottery and ceramics", "Crafts and hobbies", "Sculpture"]},
    "camping": {
        "about": "A log for trips with a tent, a van or an RV. Each stop has two facing pages: the campground on the left, your memories on the right.",
        "points": ["40 stops with two pages each", "Packing lists for living, kitchen, people and pets", "<route> route plans and a list of all stops", "Pages for animals you saw, people you met and repairs"],
        "show": ("stop", "days"), "not": "It has no list of campgrounds. The good places are the ones you write in.",
        "cats": ["Camping", "Recreational vehicles", "Travel journals"]},
    "family_history": {
        "about": "A research log for people who follow their family back in time. Facts, sources and open questions stay together, so you know what is proven and what is a story.",
        "points": ["<person> pages for people and <family> for families", "<search> search logs that also remember what you did not find", "<sources> source lists with 132 numbered lines", "<interview> interview pages with questions for older relatives"],
        "show": ("person", "tree"), "not": "It is a book to write in and does not give access to archives or websites.",
        "cats": ["Genealogy", "Family history", "Reference for researchers"]},
    "minutes_book": {
        "about": "A minutes book for clubs, boards and associations. Each meeting has two facing pages: the talk on the left, decisions and tasks on the right.",
        "points": ["48 meetings with two pages each", "Votes, tasks with a date and room for signatures", "<decisions> pages for a decision index", "<here> attendance lists and pages for open tasks"],
        "show": ("meeting", "outcome"), "not": "Look into the rules of your group to see what the minutes must contain.",
        "cats": ["Business meetings", "Nonprofit organizations", "Office management"]},
}


@lru_cache(maxsize=1)
def ideas():
    data = json.loads(IDEAS.read_text(encoding="utf-8"))
    return {i["key"]: i for i in (data if isinstance(data, list) else data["ideas"])}


def for_year(value, book):
    """The words were written for 2027; a book for another year says its own year."""
    year = book.get("year") or 2027
    if isinstance(value, str):
        return value.replace("2027", str(year))
    if isinstance(value, (list, tuple)):
        return [for_year(v, book) for v in value]
    return {k: for_year(v, book) for k, v in value.items()} if isinstance(value, dict) else value


def _filled(text, counts):
    def number(m):
        if not counts.get(m.group(1)):
            raise ValueError(f"the book has no page type {m.group(1)!r}")
        return str(counts[m.group(1)])
    return re.sub(r"<([^>]+)>", number, text)


def kinds(pages):
    out = {}
    for page in pages:
        out[page["kind"]] = out.get(page["kind"], 0) + 1
    return out


def points(book, pages):
    """The five points of the back cover; the last one is size and page count."""
    counts = kinds(pages)
    return for_year([_filled(p, counts) for p in TEXT[book["make"]]["points"]], book) + [
        f"{len(pages)} pages, {INCHES[book['trim']]}, black print on white paper"]


def shown(book, pages):
    """Numbers (0-based) of the two pages shown on the back."""
    order = [p["kind"] for p in pages]
    return [order.index(k) for k in TEXT[book["make"]]["show"]]


def listing(book, pages):
    """Everything the KDP screens ask for, as plain data. pages: the finished page list."""
    text, idea = for_year(TEXT[book["make"]], book), for_year(ideas()[book.get("idea", book["key"])], book)
    five = points(book, pages)
    description = "\n\n".join([text["about"], "What is on the pages:\n" + "\n".join("- " + p for p in five[:4]),
                               f"Size and paper: {five[4]}, soft matte cover.", "Good to know: " + text["not"]])
    out = {"key": book["key"], "title": book["title"], "subtitle": book["subtitle"], "description": description,
           "keywords": idea["phrases"], "categories": text["cats"], "trim": book["trim"], "pages": len(pages),
           "paper": "white", "ink": "black", "bleed": False, "cover_finish": "matte", "low_content": True,
           "isbn": "Publish without an ISBN", "language": "English", "adult": False, "ai": ai_answer(book)}
    if book["look"].big > 1.8:
        out["large_print"] = True                 # tests/test_u1_kdp_insides measures every letter: 16 point or larger
    if book["make"] == "kids_reading":
        out["reading_age"] = [7, 12]
    return out


def ai_answer(book):
    """KDP's question 'Did you use AI tools ...?': the words and the drawing code of these books came from an AI writer."""
    return {"answer": "Yes",
            "texts": "Entire work, with minimal or no editing",
            "images": "One or a few AI-generated images, with minimal or no editing", "translations": "None",
            "tool": "Claude",
            "why": "An AI tool (Claude) wrote the headings, tips and questions on the pages and the program that draws the lines "
                   "and the cover picture. No image generator was used. Dates come from a calendar program. "
                   "If you rewrite the words yourself, choose the answer about editing that is then true."}


def upload_text(data, price=None):
    """UPLOAD.txt: the KDP screens in their order, one line for each field, ready to copy. The screens were read from KDP's
    help pages, not from inside an account, so a name on the screen can differ a little."""
    ai = data["ai"]
    age = data.get("reading_age")
    lines = [
        f"UPLOAD.txt - {data['title']}", "Do this on a computer, at kdp.amazon.com: Create > Paperback.", "",
        "===== PAGE 1: PAPERBACK DETAILS =====", "",
        f"Language: {data['language']}", "",
        "Book Title:", data["title"], "", "Subtitle:", data["subtitle"], "",
        "Series: leave empty", "Edition Number: leave empty",
        "Author: your own name or the pen name you want buyers to see (it is not printed on the cover)",
        "Contributors: leave empty", "", "Description (copy everything between the lines):", "-----", data["description"], "-----", "",
        "Publishing Rights: I own the copyright and I hold necessary publishing rights",
        "Sexually explicit images or title: No",
        f"Reading age: {age[0]} to {age[1]}" if age else "Reading age: leave empty",
        "Primary marketplace: Amazon.com", "",
        "Categories (choose up to three; look for the nearest name in the list):", *[f"{i}. {c}" for i, c in enumerate(data["categories"], 1)], "",
        "Low-content book: tick the box", *(["Large-print book: tick the box (all printed words are 16 point or larger)"] if data.get("large_print") else []), "",
        "Keywords (one phrase in each of the seven boxes):", *data["keywords"], "",
        "Publication date: leave as it is", "Release date: release my book for sale now", "",
        "===== PAGE 2: PAPERBACK CONTENT =====", "",
        f"Print ISBN: {data['isbn']}", "Ink and paper: black & white interior with white paper",
        f"Trim size: {data['trim'].replace('x', ' x ')} in", "Bleed settings: No Bleed", "Paperback cover finish: Matte",
        "Manuscript: upload inside.pdf", "Book cover: upload a cover you already have, then cover.pdf",
        "Barcode: do not tick 'my cover has a barcode'; Amazon prints it in the empty box", "",
        f"AI-generated content: {ai['answer']}", f"  Texts: {ai['texts']}", f"  Images: {ai['images']}",
        f"  Translations: {ai['translations']}", f"  Tool: {ai['tool']}", f"  Why: {ai['why']}", "",
        f"Launch Previewer: look at every page, then Approve. It must show {data['pages']} pages.", "",
        "===== PAGE 3: PAPERBACK RIGHTS & PRICING =====", "",
        "Territories: All territories (worldwide rights)", "Primary marketplace: Amazon.com",
        f"List price: {price}" if price else "List price: ask the robot in your own chat (/books N)", "",
        "Last button: Publish Your Paperback Book. This is your decision. Then wait for Amazon's e-mail.",
    ]
    return "\n".join(lines) + "\n"
