"""builder_offline_app.py: an app that works without internet as a product (V1-J-1).

The pack: the app (one HTML file from app_kit), and a printable guide with paper sheets in A4 and US Letter.
"""
import os

import app_kit
import app_shop
import app_shop_more
import pdf_book
from planner_pages import C, K, L, R, T

FORMAT = "offline_app"
KEYWORDS = ["offline app", "browser app", "planner offline app", "tracker offline app"]
THEME = {"invoice-desk": "ocean", "year-budget": "calm_sage", "week-board": "ocean", "order-desk": "terracotta", "job-board": "calm_sage", "study-plan": "ocean"}

FIRST = {   # the first ten minutes, with the words that stand on the buttons
    "invoice-desk": ["Open Print, press My details and write your name, your address and how you want to be paid.", "Open Clients and press + Client for the first one.",
                     "Open Things I sell and write two or three of them with their price.", "Open Quotes and invoices, press + Quote or invoice, choose the client and write the lines.",
                     "Open Print, look at the page, and press Print or save as PDF. In the print window you can choose a PDF instead of a printer."],
    "year-budget": ["Open Groups and write what your money goes to: rent, groceries, going out. Give each group a plan for one month.",
                    "Download the CSV file of the last month from your bank, press Open a bank file and choose it.", "Look at the first lines in the window. If date, text or amount stand in the wrong place, choose the right column above them.",
                    "Press Take over, then Choose groups for the lines without a group. The next file will know them.", "Look at the Month page once a week and change the plan when it is not true."],
    "week-board": ["Open Week and type one task under today. The Enter key saves it.", "Put tasks without a date under No day yet.", "Open Habits, press + Habit and write one habit. One is enough for the first week.",
                   "Write the small version for a bad day next to it: one page, one minute.", "On Sunday go to the next week and write only what has a fixed day."],
    "order-desk": ["Press + Order and write what was ordered, for whom and when it must go out.", "Move the card with the arrow when you start to make it.", "Open Material and write what is on your shelf and when you must buy again.",
                   "Look at Going out every morning.", "When a parcel leaves, move the card to Sent. The date is written for you."],
    "job-board": ["Press + Job and write the first advert you like.", "Copy three words from the advert into Why I fit. They help you with the letter.", "Write a next step with a date for every job, even a small one.",
                  "Move the card to Applied when the letter is out. The date is written for you.", "Open My answers and write your answer to one hard question."],
    "study-plan": ["Open Exams and write every exam with its date.", "Open Topics and cut each exam into pieces of 30 to 90 minutes.", "Open Plan and set the minutes you really have on each day of the week.",
                   "Tick a topic when it is done.", "When a day goes wrong, do nothing: the plan is made new from today on."],
}
SHEETS = {   # paper for days without a screen; type it into the app later
    "job": ("Job sheet", R((1, K(L("Client"), L("Date and place"))), (2.2, L("What they want")), (3, T("Work and material", ["What", "How many", "Price of one", "Sum"], [4, 1.2, 1.4, 1.4])), (1.2, L("What we agreed, and until when")))),
    "calls": ("Calls and follow-ups", R((3, T("Who to call", ["Date", "Who", "About", "Next step"], [1, 1.6, 2.4, 2])), (1, C("To send this week")))),
    "groups": ("My groups and my plan", R((3, T("One month", ["Group", "Plan", "Really spent", "Difference"], [3, 1.3, 1.3, 1.3])), (1, L("What I want to change")))),
    "bills": ("Fixed bills of the year", R((3, T("What comes when", ["Bill", "Month", "Amount", "Paid"], [3, 1.4, 1.4, .8])), (1, L("Contracts I want to look at again")))),
    "week": ("My week on paper", R((1.2, K(L("Monday"), L("Tuesday"))), (1.2, K(L("Wednesday"), L("Thursday"))), (1.2, K(L("Friday"), L("Saturday"))), (1.2, K(L("Sunday"), L("No day yet"))))),
    "habits": ("One month of habits", R((2.4, ("grid", "Tick the day", [], 31, "Habit", None, 8, None)), (1, K(L("Small version for a bad day"), L("What helped"))))),
    "order": ("Order sheet", R((1, K(L("Customer"), L("Must go out on"))), (2, L("What: size, colour, name")), (1.6, L("Address")), (1.6, K(C("Before it leaves", "Checked in good light", "Card is in the box", "Address read twice", "Order is paid"), L("Price, material, postage"))))),
    "stock": ("Count the shelf", R((3.4, T("Material", ["What", "How much is here", "Buy again below", "Where"], [3, 1.4, 1.4, 2])), (.8, L("To buy this week")))),
    "advert": ("One advert, read slowly", R((1, K(L("Job and company"), L("Last day to apply"))), (1.6, T("What they ask and what I can show", ["They ask for", "I did this"], [1, 1.4])), (1, K(L("Three words for the letter"), L("Questions I have"))))),
    "talk": ("After the talk", R((1, K(L("Who was there"), L("Date"))), (1.6, L("What they asked")), (1.2, K(L("This went well"), L("This I say better next time"))), (.9, L("Next step and date")))),
    "topics": ("Cut an exam into pieces", R((3.2, T("Topics", ["Topic", "Minutes", "How hard, 1 to 3", "Done"], [3.4, 1, 1.3, .7])), (.9, K(L("Exam, date, room"), L("Bring along"))))),
    "mistakes": ("Mistakes worth keeping", R((3, T("Learn from them", ["Question", "What I wrote", "What is right"], [1.4, 1.4, 1.8])), (.8, L("Look at these again the day before")))),
}

FIRST.update(app_shop_more.FIRST)
SHEETS.update(app_shop_more.SHEETS)
THEME.update({key: pack["theme"] for key, pack in app_shop_more.PACKS.items()})


def guide(path, size, key, short_name):
    """The printable guide with two paper sheets. Returns the page count."""
    name, pack = app_shop.title(key), app_shop.PACKS[key]
    book = pdf_book.Book(size, name, THEME[key])
    book.page("Start here", "Five minutes from the download to your first entry.")
    book.steps(app_shop.steps(key))
    book.h2("Which computer and which browser")
    book.para("Any computer with a current web browser. The app is one file and loads nothing from the internet, so it also works on a train or in a cellar. "
              "A phone can show the pages, but many phones do not keep what you type into a file, so use a computer for your real entries.")
    book.h2("Where your entries are")
    book.para("They stay in the browser on this computer. Nobody else gets them, and there is no copy anywhere else. That is why the backup file matters.")
    book.fill("Where I keep the app and my backups")
    book.page("The first ten minutes", f"For {pack['who']}.")
    book.steps(FIRST[key])
    book.h2("The screens")
    book.bullets(app_shop.screens(key))
    book.h2("If it feels like too much")
    book.para("Start with one entry. An app with one true entry is more useful than one with fifty that you copied to have them all.")
    book.fill("What I want to write into it first")
    book.page("Save a backup", "The most important page of this guide.")
    book.para("Press Save a backup at the top. The browser puts one file into your downloads folder. Move it to a safe place, for example a USB stick.")
    book.h2("Do it")
    book.bullets(["once a week, on a fixed day", "before you move the app file to another folder or rename it", "before you clean the browser or change to another browser", "before you change to a new computer"], box=True)
    book.h2("Bring everything back")
    book.steps(["Open the app and go to Backup and settings.", "Press Open a backup file and choose the newest file.", "Look at the dates of your last entries. If something is wrong, press Undo."])
    book.fill("Dates of my backups")
    book.page("Questions and answers", "")
    for question, answer in [
            ("My entries are gone. What happened?", "Most often it is another browser or a private window. Open the app with the browser you used before. If the browser was cleaned, open your newest backup file."),
            ("Can two people use it?", "Yes, one after the other: save a backup, give the file to the other person, and they open it. Two people at the same time on two computers is not possible."),
            ("How do I print?", "Press Print at the top or the letter P. In the print window you can choose a PDF instead of a printer."),
            ("Can I use my numbers in a spreadsheet?", "Yes. Backup and settings can save every list as a CSV file, which a spreadsheet program opens."),
            ("Which keys can I use?", "N makes a new entry, / jumps to the search, S saves a backup, Z takes back the last step, P prints, and the numbers 1 to 9 open the screens."),
            ("What if I do something wrong?", "Press Undo at the top. It takes back the last fifteen steps, as long as the page stays open.")]:
        book.h2(question)
        book.para(answer)
    book.fill("My own questions")
    for sheet in pack["paper"]:
        title, node = SHEETS[sheet]
        book.layout(title, node, "Print it as often as you like and type it into the app later.")
    count = book.save(path, "GUIDE AND PAPER SHEETS", f"How to use {short_name}.html, and two sheets for days without a screen.",
                      ["Start here", "Backup", "Questions", "Two paper sheets"], subject=f"Guide for {name}", keywords=pack["tags"])
    return count


def build(spec=None, out_dir=None):
    """The files of the pack in out_dir. Returns their names, the app first."""
    spec = spec or {}
    key = spec.get("app") or app_shop.app_for(spec.get("name") or spec.get("title")) or app_shop.ORDER[0]
    os.makedirs(out_dir, exist_ok=True)
    base = spec.get("short_name") or app_shop.file_name(key)
    page = f"{base}.html"
    with open(os.path.join(out_dir, page), "w", encoding="utf-8") as handle:
        handle.write(app_kit.make(key))
    names = [page]
    for size in ("A4", "Letter"):
        name = f"{base}-install-guide-{size}.pdf"
        guide(os.path.join(out_dir, name), size, key, base)
        names.append(name)
    return names
