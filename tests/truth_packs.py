"""Test helper (CC-BIG-9): twelve live-like packs, built in a temp folder.

Nine mirror what the public store showed on 9 Dec (file names and tab names only; no prices); three more are
the packs the public page did not show. Each pack folder holds README.md, product.zip (buyer files, README,
LICENSE) and the old live title + description the store had, so tests can run the truth checks end to end.
"""
import io
import zipfile
from pathlib import Path

OLD_OPENING = "Scattered records make your next financial check harder than it needs to be."

PACKS = [
    # (aid, folder, product name, buyer line, files {name: sheet list | pages | None}, old title, old description)
    (31, "31-pet-care-expense-tracker", "Pet Care Expense Tracker for Pet Owners", "Pet owners",
     {"pet-care-expense-tracker.xlsx": ["Instructions", "Dashboard", "Supplies Tracker"]},
     "Families Budget Spreadsheet Template",
     OLD_OPENING + " Track supplies, grooming and vet costs. Use the Grooming and Vet tabs to log visits. "
     "Download product.zip and open the file."),
    (32, "32-subscription-cost-monitor", "Subscription Cost Monitor for Busy Parents", "Busy parents",
     {"subscription-cost-monitor.xlsx": ["Instructions", "Dashboard", "Subscriptions", "Calendar", "Dashboard 2"]},
     "Families Budget Spreadsheet Template",
     OLD_OPENING + " Purchase the product on and download. The line summaries shows your monthly total. "
     "Includes a Sheets (.gsheet) file."),
    (17, "17-home-maintenance-budget", "Home Maintenance Budget for Homeowners", "Homeowners and renters",
     {"home-maintenance-budget.xlsx": ["Instructions", "Dashboard", "Seasonal Maintenance", "Expense Tracker",
                                       "Scheduled Calendar"]},
     "Families Budget Spreadsheet Organizing Daily Records",
     OLD_OPENING + " Plan repairs by season. Print the image files to keep on the fridge."),
    (16, "16-college-textbook-expense-tracker", "College Textbook Expense Tracker for Students", "Students",
     {"college-textbook-expense-tracker.xlsx": ["Instructions", "Semester Planner", "Textbook List", "Budget Tracker"]},
     "Families Budget Spreadsheet Organizing Daily Records",
     OLD_OPENING + " Click the Sheets link provided after purchase."),
    (35, "35-event-planner-budget-tracker", "Event Planner Budget Tracker for Event Planners", "Event planners",
     {"event-planner-budget-tracker.xlsx": ["Instructions", "Vendor List"]},
     "Freelancers Budget Spreadsheet Template",
     OLD_OPENING + " Log vendors, a payment log and a cash-flow forecast. The Overview overview provides totals. "
     "Both spreadsheet and Sheets versions are included."),
    (90, "90-remote-resume-pack", "Remote Resume Pack for Job Seekers", "Job seekers",
     {"remote-resume-pack-resume.docx": 2, "remote-resume-pack-cover-letter.docx": 1,
      "remote-resume-pack-job-tracker.xlsx": ["Instructions", "Job Applications"]},
     "Applicants Resume Bundle Pack",
     "A resume pack with seven fully editable templates. Works in Docs, document editor and PDF. "
     "Replace all placeholder text (e.g. [Name], [Phone], [])."),
    (89, "89-skill-showcase-visual-resume", "Skill Showcase Visual Resume for Job Seekers", "Job seekers",
     {"skill-showcase-visual-resume-resume.docx": 2, "skill-showcase-visual-resume-cover-letter.docx": 1,
      "skill-showcase-visual-resume-job-tracker.xlsx": ["Instructions", "Job Applications"]},
     "Applicants Resume Bundle Pack",
     "A visual resume kit. Includes a printable PDF, a Slides copy and PNG export presets. "
     "This product does not interviews or job placements. Download the product package from."),
    (57, "57-social-media-optimizer", "Social Media Optimizer Toolkit", "Job seekers",
     {"social-media-optimizer-resume.docx": 2, "social-media-optimizer-cover-letter.docx": 1,
      "social-media-optimizer-job-tracker.xlsx": ["Instructions", "Job Applications"]},
     "Applicants Resume Bundle Pack",
     "Optimize your social media profiles. Templates for, Twitter,,, and personal websites. A 30-day content "
     "calendar with post ideas and hashtags, an analytics tracker and an intro PDF. Email support for 30 days "
     "and a private community forum. 7 days refund, no questions asked."),
    (58, "58-resume-builder-pro", "Resume Builder Pro for Job Seekers", "Job seekers",
     {"resume-builder-pro-resume.docx": 2, "resume-builder-pro-cover-letter.docx": 1,
      "resume-builder-pro-job-tracker.xlsx": ["Instructions", "Job Applications"]},
     "Applicants Resume Bundle Organizing Job Applications",
     "Build your resume step by step. Download the PDF guide and printable flashcards."),
    (41, "41-debt-payoff-tracker", "Debt Payoff Tracker for Families", "Families",
     {"debt-payoff-tracker.xlsx": ["Instructions", "Debts", "Payoff Plan", "Progress"]},
     "Debt Payoff Tracker Spreadsheet for Families",
     OLD_OPENING + " List each debt and follow the payoff plan."),
    (62, "62-habit-tracker-printable", "Habit Tracker Printable for Adults", "Adults",
     {"habit-tracker-A4.pdf": 12, "habit-tracker-Letter.pdf": 12},
     "Habit Tracker Printable Pages for Adults",
     "Twelve monthly habit pages to print. Pick one habit and tick the box each day."),
    (70, "70-freelance-invoice-tracker", "Freelance Invoice Tracker for Freelancers", "Freelancers",
     {"freelance-invoice-tracker.xlsx": ["Instructions", "Invoices", "Clients", "Summary"]},
     "Freelancers Budget Spreadsheet Template",
     OLD_OPENING + " Log every invoice and client."),
]


def _xlsx(sheets):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/workbook.xml", "<workbook><sheets>" + "".join(
            f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>' for i, name in enumerate(sheets, 1))
            + "</sheets></workbook>")
        for i, _ in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", "<worksheet/>")
    return out.getvalue()


def _docx(pages, heading):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("docProps/app.xml", f"<Properties><Pages>{pages}</Pages></Properties>")
        z.writestr("word/document.xml", '<w:document><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
                   f"<w:r><w:t>{heading}</w:t></w:r></w:p></w:body></w:document>")
    return out.getvalue()


def _pdf(pages, size):
    w, h = (595.28, 841.89) if size == "A4" else (612, 792)
    body = b"%PDF-1.4\n" + b"".join(
        b"%d 0 obj << /Type /Page /MediaBox [0 0 %s %s] >> endobj\n" % (i + 3, str(w).encode(), str(h).encode())
        for i in range(pages)) + b"%%EOF\n"
    return body


def buyer_bytes(name, spec):
    if name.endswith(".xlsx"):
        return _xlsx(spec)
    if name.endswith(".docx"):
        return _docx(spec, Path(name).stem.replace("-", " ").title())
    if name.endswith(".pdf"):
        return _pdf(spec, "Letter" if "Letter" in name else "A4")
    return b"data"


def make_pack(root, row):
    aid, folder, product, buyer, files, _title, _desc = row
    pack = Path(root) / folder
    pack.mkdir(parents=True, exist_ok=True)
    (pack / "README.md").write_text(f"# {product}\n")
    (pack / "listing.md").write_text(f"# {product}\n\n**Buyer:** {buyer}\n")
    with zipfile.ZipFile(pack / "product.zip", "w") as z:
        for name, spec in files.items():
            z.writestr(name, buyer_bytes(name, spec))
        z.writestr("README.md", f"# {product}\n")
        z.writestr("LICENSE.txt", "Personal use only. Do not resell or share the files.\n")
    return pack


def make_all(root):
    """{aid: pack folder} for all twelve packs under root/upload/."""
    upload = Path(root) / "upload"
    return {row[0]: make_pack(upload, row) for row in PACKS}


def live_products(packs=None):
    """The old live store rows (fake API shape) for the twelve packs."""
    rows = []
    for aid, folder, _p, _b, files, title, desc in PACKS:
        rows.append({"id": f"p{aid}", "name": title, "description": "<p>" + desc + "</p>", "published": True,
                     "deleted": False, "short_url": f"https://example.gumroad.com/l/pack-{aid}",
                     "url": f"https://example.gumroad.com/l/pack-{aid}", "price": 100, "currency": "usd",
                     "files": [{"id": f"f{aid}", "name": "product.zip", "size": 1000, "filetype": "zip"}],
                     "custom_permalink": f"pack-{aid}"})
    return rows
