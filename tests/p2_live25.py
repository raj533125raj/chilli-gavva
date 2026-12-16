"""Test helper (P2-A): the 25 live listings, built in a temp folder.

21 rows mirror the public pages of 16 Dec 2026 (cowork-out5 path-a live-snapshot + path-c fixlist): the live
title, whether the store page shows it, and the wrong phrases the notes quote from the public text. Tab and file
names come from cowork-out4 product-facts / cowork-out5 path-b (file names and tab names only; no prices).
The notes name 21 of the 25 listed products; the last 4 rows (aid 201-204) are clearly-marked stand-ins for the
4 the notes do not show, written to already pass. Bundles 165 / 167 hold one folder per pack in the ZIP.
"""
import zipfile
from pathlib import Path

import truth_packs

OPEN = truth_packs.OLD_OPENING
JOB = {"Instructions", "Job Applications"}


def _resume(stem):
    return {f"{stem}-resume.docx": 2, f"{stem}-cover-letter.docx": 1,
            f"{stem}-job-tracker.xlsx": sorted(JOB, key=len)}


# (aid, folder, product name, buyer line, files, live title, live public text, on store page)
ROWS = [
    (12, "12-debt-payoff-tracker", "Debt Payoff Tracker for Adults", "Adults",
     {"debt-snowball-tracker.xlsx": ["Instructions", "Debts", "Payments", "Payoff Summary"]},
     "Adults Debt Payoff Tracker Template",
     OPEN + " Plan your path to debt-free living. All formulas are pre-tested. Start with a account of each debt. "
     "Download product.zip and open the .xlsx file.", False),
    (13, "13-freelance-invoice-tracker", "Freelance Invoice Tracker for Freelancers", "Freelancers",
     {"freelance-invoice-tracker.xlsx": ["Instructions", "Dashboard", "Invoices", "Overdue Invoices",
                                         "Client Summary"]},
     "Freelancers Invoice Tracker Template",
     "Log each invoice you send with a easy access to totals. Download product.zip and open the .xlsx file.", False),
    (15, "15-small-shop-inventory-tracker", "Small Shop Inventory and Order Tracker for Shop Owners", "Shop owners",
     {"small-shop-inventory-tracker.xlsx": ["Instructions", "Inventory", "Orders"]},
     "Families Budget Spreadsheet Organizing Daily Records",
     OPEN + " Track your e-commerce inventory, online orders and shop stock. Download product.zip.", False),
    (16, "16-college-textbook-expense-tracker", "College Textbook Expense Tracker for Students", "Students",
     {"college-textbook-expense-tracker.xlsx": ["Instructions", "Semester Planner", "Textbook List",
                                                "Budget Tracker"]},
     "Families Budget Spreadsheet Organizing Daily Records",
     OPEN + " Compare prices across retailers and log rental statuses. Download product.zip.", False),
    (17, "17-home-maintenance-budget", "Home Maintenance Budget for Homeowners", "Homeowners and renters",
     {"home-maintenance-budget.xlsx": ["Instructions", "Dashboard", "Seasonal Maintenance", "Expense Tracker",
                                       "Scheduled Calendar"]},
     "Families Budget Spreadsheet Organizing Daily Records",
     OPEN + " Works in any language setting. Avoid surprise repair costs. Download product.zip.", False),
    (22, "22-student-project-planner", "Student Project Planner Printable for Students", "Students",
     {"student-project-planner-A4.pdf": 7, "student-project-planner-Letter.pdf": 7},
     "Students Goal-Tracking Planner Template",
     "A goal planner made for ADHD learners, with focus timers. Files: adhd-student-planner-A4.pdf. "
     "Download product.zip.", False),
    (30, "30-single-column-resume", "Single Column Resume for Job Seekers", "Job seekers",
     _resume("single-column-resume"),
     "Applicants Resume Bundle Organizing Job Applications",
     "Open Resume_Template.docx and the PDF copy. Download the ZIP file from .", False),
    (31, "31-pet-care-expense-tracker", "Pet Care Expense Tracker for Pet Owners", "Pet owners",
     {"pet-care-expense-tracker.xlsx": ["Instructions", "Dashboard", "Supplies Tracker"]},
     "Owners Expense Tracker Spreadsheet",
     OPEN + " Track supplies, grooming and vet costs. Use the Grooming and Vet tabs to log visits. "
     "Download product.zip and open the .xlsx file.", True),
    (32, "32-subscription-cost-monitor", "Subscription Cost Monitor for Busy Parents", "Busy parents",
     {"subscription-cost-monitor.xlsx": ["Instructions", "Dashboard", "Subscriptions", "Calendar"]},
     "Families Budget Spreadsheet Template",
     OPEN + " Includes a Sheets (.gsheet) file. Download product.zip.", False),
    (35, "35-event-planner-budget-tracker", "Event Planner Budget Tracker for Event Planners", "Event planners",
     {"event-planner-budget-tracker.xlsx": ["Instructions", "Vendor List"]},
     "Freelancers Budget Spreadsheet Template",
     OPEN + " Log vendors, a payment log and a cash-flow forecast. Both spreadsheet and Sheets versions are "
     "included.", True),
    (36, "36-saas-revenue-tracker", "SaaS Revenue Tracker for Managers", "Managers",
     {"saas-revenue-tracker.xlsx": ["Instructions", "Dashboard", "Subscriptions"]},
     "Saas Revenue Tracker Spreadsheet for Managers",
     "Keep your SaaS revenue in one workbook. Download product.zip from your receipt.", True),
    (37, "37-musician-gear-budget", "Hobby Musician Gear Budget for Musicians", "Musicians",
     {"musician-gear-budget.xlsx": ["Instructions", "Dashboard", "Dashboard 2", "Equipment", "Categories",
                                    "Summary"]},
     "Families Gear Budget Spreadsheet",
     "Plan gear buys in six tabs: Notes, How-to-Use and more. Download product.zip.", True),
    (39, "39-college-rent-bills-tracker", "College Student Rent and Bills Tracker for Students", "Students",
     {"college-rent-bills-tracker.xlsx": ["Instructions", "Dashboard", "Dashboard 2", "Rent"]},
     "Students Daily College Student Spreadsheet",
     "Use the Template sheet, the Payments tab and the Utilities tab. Download product.zip.", True),
    (56, "56-professional-resume-tracker", "Professional Resume Tracker for Job Seekers", "Job seekers",
     _resume("professional-resume-tracker"),
     "Applicants Resume Bundle Organizing Job Applications",
     "Open Resume Template.docx to start. Download product.zip.", False),
    (57, "57-social-media-optimizer", "Social Media Optimizer Toolkit", "Job seekers",
     _resume("social-media-optimizer"),
     "Applicants Resume Bundle Pack",
     "Optimize your social media profiles. Templates for, Twitter,,, and Docs,, personal websites. Email support "
     "for 30 days and a private community forum. 7 days refund, no questions asked. Lifetime access.", False),
    (58, "58-resume-builder-pro", "Resume Builder Pro for Job Seekers", "Job seekers",
     _resume("resume-builder-pro"),
     "Applicants Resume Bundle Organizing Job Applications",
     "Build your resume in minutes. Download the PDF guide and printable flashcards.", False),
    (89, "89-skill-showcase-visual-resume", "Skill Showcase Visual Resume for Job Seekers", "Job seekers",
     _resume("skill-showcase-visual-resume"),
     "Applicants Resume Bundle Pack",
     "A visual resume kit. Includes a printable PDF, a Slides copy and PNG export presets. "
     "This product does not interviews or job placements. Download the product package from.", False),
    (90, "90-remote-resume-pack", "Remote Resume Pack for Job Seekers", "Job seekers",
     _resume("remote-resume-pack"),
     "Applicants Resume Bundle Pack",
     "A resume pack with seven fully editable templates. Works in Docs, document editor and PDF.", True),
    (110, "110-freelancer-income-log", "Freelancer Income Log for Small Online Shops", "Freelancers",
     {"freelancer-income-log.xlsx": ["Instructions", "Income Log"]},
     "Freelancers Small Online Spreadsheet for Freelancers",
     "A freelancers and small online shop owners spreadsheet. Download product.zip.", True),
]

# The bundles: (aid, folder, member aids, live title, item names the live page uses, on store page)
BUNDLES = [
    (165, "165-budget-bundle", (12, 17, 31, 37), "Budget Bundle: 4 Packs in One Download",
     ("Adults Debt Payoff Tracker Spreadsheet", "Families Maintenance Budget Spreadsheet",
      "Owners Expense Tracker Spreadsheet", "Families Gear Budget Spreadsheet"), True),
    (167, "167-student-bundle", (16, 22, 39), "Student Bundle: 3 Packs in One Download",
     ("Students Expense Tracker Spreadsheet", "Students Goal-Tracking Planner",
      "Students Daily College Student Spreadsheet"), True),
]

# Stand-ins for the 4 listed products the 16 Dec notes do not show (already truthful).
EXTRA = [
    (201, "201-habit-tracker-printable", "Habit Tracker Printable for Adults", "Adults",
     {"habit-tracker-A4.pdf": 12, "habit-tracker-Letter.pdf": 12},
     "Habit Tracker Printable PDF for Adults",
     "Twelve monthly habit pages to print. Pick one habit and tick the box each day.", False),
    (202, "202-wedding-guest-list", "Wedding Guest List Tracker for Couples", "Couples",
     {"wedding-guest-list.xlsx": ["Instructions", "Guests", "RSVP Summary"]},
     "Wedding Guest List Tracker Spreadsheet for Couples",
     "Keep every guest, RSVP and table in one workbook.", False),
    (203, "203-reading-log-printable", "Reading Log Printable for Kids", "Kids",
     {"reading-log-A4.pdf": 4, "reading-log-Letter.pdf": 4},
     "Reading Log Printable PDF for Kids",
     "Four reading log pages to print. Write the book title and the date you finished.", False),
    (204, "204-garden-planting-calendar", "Garden Planting Calendar for Gardeners", "Gardeners",
     {"garden-planting-calendar.xlsx": ["Instructions", "Calendar", "Seeds"]},
     "Garden Planting Calendar Spreadsheet for Gardeners",
     "Plan what to plant each month and log your seeds in one workbook.", False),
]

ALL = ROWS + EXTRA


def make_bundle(root, bundle, packs):
    aid, folder, members, *_ = bundle
    pack = Path(root) / folder
    pack.mkdir(parents=True, exist_ok=True)
    (pack / "README.md").write_text("# Bundle\n")
    (pack / "listing.md").write_text("# Bundle\n\n**Buyer:** Buyers of the single packs\n")
    with zipfile.ZipFile(pack / "product.zip", "w") as z:
        for member in members:
            with zipfile.ZipFile(packs[member] / "product.zip") as inner:
                for name in inner.namelist():
                    z.writestr(f"{packs[member].name}/{name}", inner.read(name))
        z.writestr("CONTENTS.txt", "One folder per pack.\n")
        z.writestr("LICENSE.txt", "Personal use only. Do not resell or share the files.\n")
    return pack


def make_all(root):
    """{aid: pack folder} for all 25 packs under root/upload/."""
    upload = Path(root) / "upload"
    packs = {row[0]: truth_packs.make_pack(upload, row[:7]) for row in ALL}
    for bundle in BUNDLES:
        packs[bundle[0]] = make_bundle(upload, bundle, packs)
    return packs


def _row(aid, title, desc):
    return {"id": f"p{aid}", "name": title, "description": "<p>" + desc + "</p>", "published": True,
            "deleted": False, "short_url": f"https://example.gumroad.com/l/pack-{aid}",
            "url": f"https://example.gumroad.com/l/pack-{aid}", "price": 100, "currency": "usd",
            "files": [{"id": f"f{aid}", "name": "product.zip", "size": 1000, "filetype": "zip"}],
            "custom_permalink": f"pack-{aid}"}


def bundle_text(bundle):
    _aid, _folder, members, _title, items, _vis = bundle
    lines = [f"{len(members)} packs in one download."]
    lines += [f"{n}. {name} - single pack page: https://example.gumroad.com/l/pack-{m}"
              for n, (m, name) in enumerate(zip(members, items), 1)]
    return "<br>".join(lines)


def live_products():
    """The 25 live store rows (fake API shape) as the public pages showed them on 16 Dec."""
    rows = [_row(aid, title, desc) for aid, _f, _p, _b, _files, title, desc, _vis in ALL]
    for bundle in BUNDLES:
        row = _row(bundle[0], bundle[3], "")
        row["description"] = "<p>" + bundle_text(bundle) + "</p>"
        rows.append(row)
    return rows


def visible_ids():
    """Product ids the public store page listed on 16 Dec (9 of the 21 in the notes)."""
    return {f"p{r[0]}" for r in ALL if r[7]} | {f"p{b[0]}" for b in BUNDLES if b[5]}
