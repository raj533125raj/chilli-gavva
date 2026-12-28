"""CSA-1: every new Draft names a buyer, an exact contents list, the job it does and a format the builder can make.

Live 6-7 Dec: 40 Drafts were rejected for "Buyer ki use clear ga ledu" (21), "Format the builder cannot make
(app/physical/course)" (6) and "Buyer details inka ready kaaledu" (4), and generic titles such as "Families Budget
Spreadsheet Organizing Daily Records" still reached the council. This module is used by workforce.step_draft:

- plan_format(topic): the registered format is chosen BEFORE writing (format_registry); an app / physical /
  course idea is never written.
- prompt_block(fid, taken): the exact rules the AI writer gets (buyer, contents, job, FORMAT line, titles
  already used by a Draft, a Pack or a live listing).
- completeness_reasons(text, topic): the same rules as a check; an AI Draft that fails them gets one real
  rewrite (draft_quality.prepare) and is then replaced by the rules writer below.
- write_rules_draft(topic): the no-AI writer. It writes only from PROVEN specs: contents lines in the exact
  shapes product_builder turns into files (sheets "Tab N Name (Columns: ...)", Notion "X page, Y database",
  planner "Page N Name (Sections: ...)", the fixed resume bundle). Buyer and job come from the topic; a title
  already used, or a Draft too similar to a recent one, is never written (no Draft is better than a reject).
"""
import re
from pathlib import Path

import draft_titles
import draft_uniqueness

# What the checker caps at 40 ("Format the builder cannot make"), plus plain physical / course wording.
UNBUILDABLE = re.compile(
    r"\b(mobile app|ios app|android app|software|saas(?!\s+(?:founders?|mrr|revenue)\b)|web app|web application|video course|audio course|"
    r"online course|e-course|masterclass|physical book|physical product|physical planner|printed and shipped|"
    r"hardcover|paperback|t-shirt|merchandise|hardware|consulting call|1-on-1 coaching|membership site|"
    r"chrome extension|figma plugin|api service|backend service|database hosting)\b", re.I)
# The buyer_check / template signature: "<Buyer> <Product> Organizing Daily Records", "... Bundle Pack".
GENERIC_TITLE = re.compile(
    r"(?i)organi[sz]ing (?:daily|job|important|yearly|classroom|favorite|study|weekly)\s+\w+\s*$|"
    r"organizing daily records|\bwork spreadsheet\b|\bbundle pack\b|\bdigital product\b|^\s*\w+\s+(?:template|planner|tracker)\s*$")
_INSIDE = re.compile(r"(?ims)^\s*(?:\*\*)?WHAT['’]?S INSIDE\s*:?\s*(?:\*\*)?\s*:?\s*(.*?)(?=^\s*(?:\*\*)?[A-Z][A-Z' ]{3,}:|\Z)")
_STOP = {"for", "and", "the", "a", "an", "with", "to", "of", "on", "in", "sold", "gumroad", "global", "buyers",
         "give", "product", "contents", "structure", "listing", "title", "description", "search", "tags",
         "google", "sheets", "printable", "notion", "template", "who", "that", "by", "their", "your", "5"}


MIN_MATCH = 2

# ---- proven specs -------------------------------------------------------------------------------------
# Contents are written in the shapes product_builder parses (fallback_spec), so a Pack built from a rules
# Draft has exactly these tabs / pages / databases even when the AI is down at build time too.
def _sheet(job, keys, problem, tabs, angles, tags, how=None):
    return {"kind": "sheets", "job": job, "keys": set(keys), "word": "Spreadsheet", "file": "XLSX (opens in Google Sheets and Excel)",
            "unit": "tabs", "count": len(tabs) + 1, "orientation": "Landscape", "problem": problem,
            "inside": [f"Tab {i} {t}" for i, t in enumerate(tabs, 1)]
                      + ["Instructions tab with the how-to steps", "Example rows on every tab to replace with your own entries"],
            "how": how or ["Make a copy of the workbook in Google Sheets or open it in Excel.",
                           "Read the Instructions tab first.",
                           "Replace the example rows with your own entries.",
                           "Check the totals once a week and update the status column."],
            "angles": angles, "tags": tags}


def _planner(kind, job, keys, problem, pages, angles, tags, extra_inside=()):
    return {"kind": kind, "job": job, "keys": set(keys), "word": "Planner", "file": "PDF (A4 and US Letter)",
            "unit": "pages", "count": len(pages) + len(extra_inside), "orientation": "Portrait", "problem": problem,
            "inside": list(extra_inside) + [f"Page {i} {p}" for i, p in enumerate(pages, 1)],
            "how": ["Download the PDF in the paper size you use (A4 or US Letter).",
                    "Print the pages you need, or write on them in a PDF app.",
                    "Fill in one page at a time; start with the first page.",
                    "Review the pages at the end of each week."],
            "angles": angles, "tags": tags}


def _notion(job, keys, problem, parts, angles, tags):
    return {"kind": "notion", "job": job, "keys": set(keys), "word": "Notion Template", "file": "Markdown and CSV files to import into Notion",
            "unit": "pages", "count": len(parts), "orientation": "screen layout", "problem": problem,
            "inside": [", ".join(parts)], "one_line": True,
            "how": ["Import the Markdown and CSV files into your own Notion workspace.",
                    "Open the Start Here page first.",
                    "Replace the example rows with your own items.",
                    "Review open items once a week and set the next step."],
            "angles": angles, "tags": tags}


PROVEN = [
    _sheet("Irregular Income Budget", ("irregular", "income", "freelancers", "gig", "uneven", "freelancer"),
           "Uneven months make it hard to plan bills, savings and tax money from one place.",
           ["Income Log (Columns: Date, Source, Amount, Notes)", "Bills (Columns: Bill, Due Date, Amount, Status)",
            "Tax Set Aside (Columns: Month, Income, Set Aside Amount, Notes)",
            "Monthly Summary (Columns: Month, Income, Bills Total, Balance)"],
           [("Freelancers", "freelancers whose income changes every month"),
            ("Gig Workers", "gig workers who get paid by different platforms"),
            ("Creators", "independent creators with uneven monthly income")],
           ["irregular income budget", "freelancer budget", "google sheets budget", "budget spreadsheet", "tax set aside"]),
    _sheet("Shared Bills Budget", ("couples", "shared", "split", "joint", "partners", "bills"),
           "Shared bills get confusing when two people pay from different accounts.",
           ["Shared Bills (Columns: Bill, Due Date, Amount, Paid By, Status)",
            "Joint Goals (Columns: Goal, Target Amount, Saved Amount, Notes)",
            "Who Paid What (Columns: Date, Item, Amount, Paid By, Notes)"],
           [("Couples", "couples who split shared bills and save for joint goals"),
            ("Roommates", "roommates who share rent and utility bills")],
           ["couples budget", "shared bills", "joint budget", "budget spreadsheet", "google sheets budget"]),
    _sheet("Debt Payoff Tracker", ("debt", "snowball", "payoff", "debts", "avalanche", "loan"),
           "Paying several debts at once makes it hard to know which one to focus on next.",
           ["Debt List (Columns: Debt, Balance, Minimum Payment, Due Date, Status)",
            "Payment Log (Columns: Date, Debt, Payment Amount, Notes)",
            "Payoff Order (Columns: Debt, Balance, Order, Notes)"],
           [("Families", "families paying off several debts one at a time"),
            ("Graduates", "graduates paying off student loans and cards"),
            ("Couples", "couples paying off shared debts together")],
           ["debt payoff tracker", "debt snowball", "google sheets", "payoff planner", "budget spreadsheet"],
           how=["Make a copy of the workbook in Google Sheets or open it in Excel.",
                "List each debt with its balance and due date on the Debt List tab.",
                "Log every payment on the Payment Log tab.",
                "Choose your own payoff order; this is a record-keeping tool, not financial advice."]),
    _sheet("Invoice Follow-Up Tracker", ("invoice", "invoices", "overdue", "follow", "client", "payment", "clients"),
           "Unpaid invoices are easy to miss when they live in emails and separate notes.",
           ["Invoices (Columns: Invoice, Client, Amount, Due Date, Status)",
            "Follow-Ups (Columns: Date, Client, Invoice, Next Step)",
            "Monthly Totals (Columns: Month, Invoiced Amount, Paid Amount, Notes)"],
           [("Freelancers", "freelancers who send invoices to several clients"),
            ("Consultants", "independent consultants who bill clients every month")],
           ["invoice tracker", "freelancer tracker", "overdue invoices", "google sheets template", "client payments"]),
    _sheet("Shop Fee And Profit Calculator", ("profit", "etsy", "handmade", "fee", "fees", "shop", "seller"),
           "Listing, transaction and payment fees make it hard to see what each sale really leaves you.",
           ["Products (Columns: Product, Material Cost, Price, Notes)",
            "Sales Log (Columns: Date, Product, Sale Amount, Fees Amount, Shipping Cost)",
            "Monthly Profit (Columns: Month, Sales Total, Fees Total, Balance)"],
           [("Handmade Sellers", "handmade shop owners who sell online"),
            ("Shop Owners", "small online shop owners who sell on marketplaces")],
           ["profit calculator", "etsy seller tracker", "shop fees", "small business sheet", "google sheets template"]),
    _sheet("Inventory And Order Tracker", ("inventory", "stock", "order", "orders", "low"),
           "Stock counts and open orders drift apart when they are kept in separate lists.",
           ["Inventory (Columns: Item, In Stock, Reorder Level, Notes)",
            "Orders (Columns: Order, Customer, Item, Order Date, Status)",
            "Restock Log (Columns: Date, Item, Quantity, Supplier, Notes)"],
           [("Shop Owners", "small online shop owners who pack their own orders"),
            ("Makers", "makers who sell small batches online")],
           ["inventory tracker", "order tracker", "small business sheet", "stock list", "google sheets template"]),
    _sheet("Monthly Budget And Bills", ("budget", "monthly", "family", "families", "household", "bills"),
           "Bills and spending are hard to follow when every family member keeps their own notes.",
           ["Monthly Budget (Columns: Category, Planned Amount, Actual Amount, Difference)",
            "Bills (Columns: Bill, Due Date, Amount, Status)",
            "Spending Log (Columns: Date, Item, Category, Amount)"],
           [("Families", "families who plan monthly bills together"),
            ("Adults", "adults setting a fresh monthly money plan"),
            ("Students", "students on a small monthly budget")],
           ["monthly budget", "budget spreadsheet", "bill tracker", "google sheets budget", "family budget"]),
    _sheet("Yearly Expense And Receipt Tracker", ("expense", "expenses", "receipt", "receipts", "tax", "yearly", "category"),
           "Receipts and bills from a whole year are hard to sort when tax time comes.",
           ["Expenses (Columns: Date, Item, Category, Amount, Receipt Kept)",
            "Category Totals (Columns: Category, Total Amount, Notes)",
            "Monthly Totals (Columns: Month, Expenses Total, Notes)",
            "Documents Checklist (Columns: Document, Status, Notes)"],
           [("Freelancers", "freelancers getting a year of receipts in order"),
            ("Families", "families sorting household bills and receipts by category")],
           ["expense tracker", "receipt tracker", "yearly expenses", "budget spreadsheet", "google sheets"],
           how=["Make a copy of the workbook in Google Sheets or open it in Excel.",
                "Log each expense with its category and note whether you kept the receipt.",
                "Check the Category Totals and Monthly Totals tabs.",
                "Tick off documents on the checklist; this is a record-keeping tool, not tax advice."]),
    _planner("planner", "Energy Based Daily", ("energy", "level", "levels", "adhd", "neurodivergent", "daily"),
             "Busy days are hard to plan when every task looks equally urgent.",
             ["Energy Check-In (Sections: Energy Level Today, Tasks For High Energy, Tasks For Low Energy)",
              "Daily Plan (Sections: Top 3 Tasks, Task Checklist, Notes)",
              "Weekly Review (Sections: What Worked, What To Change, Next Week Focus)"],
             [("Adults", "neurodivergent adults who plan tasks around their energy"),
              ("Students", "students who plan study tasks around their energy")],
             ["adhd planner", "energy planner", "printable planner", "daily planner", "routine planner"]),
    _planner("planner", "Visual Time Block Routine", ("time", "blindness", "blocks", "routine", "visual", "checklists"),
             "It is hard to see where the day goes without a simple visual plan.",
             ["Time Blocks (Sections: Morning Block, Afternoon Block, Evening Block)",
              "Routine Checklist (Sections: Morning Routine, Evening Routine, Notes)",
              "Weekly Plan (Sections: Fixed Appointments, Main Tasks, Notes)"],
             [("Adults", "ADHD adults who plan the day in visual time blocks"),
              ("Parents", "parents who plan family routines in time blocks")],
             ["time block planner", "routine planner", "adhd planner", "printable planner", "visual schedule"]),
    _planner("planner", "Focus Sheets", ("focus", "brain", "dump", "body", "doubling", "one-task", "sheets"),
             "A crowded to-do list can make it hard to choose your next step.",
             ["Brain Dump (Sections: Everything On My Mind, Sort Later, Notes)",
              "One Task Focus (Sections: The One Task, First Small Step, Done Checklist)",
              "Session Log (Sections: Session Date, What I Worked On, Next Session)"],
             [("Adults", "neurodivergent adults who work on one task at a time"),
              ("Writers", "writers who plan focused work sessions")],
             ["focus planner", "brain dump", "adhd planner", "printable planner", "work session log"]),
    _planner("dated_planner", "2027 Monthly Lesson", ("teachers", "teacher", "lesson", "classroom", "school"),
             "Lesson goals and school dates are hard to follow across separate notes.",
             ["Monthly Goals (Sections: Lesson Goals, Key School Dates, Notes)",
              "Weekly Lesson Plan (Sections: Lessons This Week, Materials To Prepare, Notes)",
              "Term Review (Sections: What Worked, What To Change, Next Term Focus)"],
             [("Teachers", "classroom teachers planning the 2027 school year"),
              ("Tutors", "tutors planning 2027 lessons month by month")],
             ["2027 planner", "teacher planner", "monthly planner", "2027 calendar", "dated planner"],
             extra_inside=["12 monthly calendar pages, January to December 2027"]),
    _planner("dated_planner", "2027 Monthly Business", ("business", "owners", "launches", "deadlines", "money", "check-ins"),
             "Launch dates and deadlines slip when they are spread across different lists.",
             ["Monthly Goals (Sections: Launches And Deadlines, Monthly Money Check-In, Notes)",
              "Launch Plan (Sections: Launch Name, Steps Before Launch, Launch Day Checklist)",
              "Quarter Review (Sections: What Worked, What To Change, Next Quarter Focus)"],
             [("Business Owners", "small business owners planning 2027 launches and deadlines"),
              ("Freelancers", "freelancers planning 2027 client deadlines")],
             ["2027 planner", "business planner", "monthly planner", "2027 calendar", "dated planner"],
             extra_inside=["12 monthly calendar pages, January to December 2027"]),
    _planner("dated_planner", "2027 Monthly Exam And Assignment", ("students", "university", "exams", "assignment", "study", "exam"),
             "Exam dates and assignment deadlines are easy to miss in a long term.",
             ["Monthly Goals (Sections: Exams And Deadlines, Study Goals, Notes)",
              "Weekly Study Plan (Sections: Subjects This Week, Assignments Due, Notes)",
              "Exam Checklist (Sections: Topics To Review, Practice Done, Exam Day Checklist)"],
             [("Students", "university students tracking 2027 exams and deadlines"),
              ("Parents", "parents tracking 2027 school dates for their children")],
             ["2027 planner", "student planner", "monthly planner", "2027 calendar", "dated planner"],
             extra_inside=["12 monthly calendar pages, January to December 2027"]),
    _planner("dated_planner", "2027 Goals And Monthly Routine", ("goal", "goals", "routines", "routine", "new-year", "restarting", "adults"),
             "New routines fade quickly when goals are not checked month by month.",
             ["Year Goals (Sections: Three Main Goals, Why They Matter, First Steps)",
              "Monthly Goals (Sections: Goals This Month, Routine To Keep, Notes)",
              "Monthly Review (Sections: What Worked, What To Change, Next Month Focus)"],
             [("Adults", "adults restarting their routines in January 2027"),
              ("Students", "students setting study goals for 2027")],
             ["2027 planner", "goal planner", "monthly planner", "new year planner", "dated planner"],
             extra_inside=["12 monthly calendar pages, January to December 2027"]),
    _notion("Semester And Assignment", ("semester", "courses", "assignments", "grade", "university", "student", "students"),
            "Courses, assignments and exam dates are hard to follow when they live in separate files.",
            ["Start Here page", "Courses database", "Assignments database", "Exam Dates database", "Weekly Review page"],
            [("Students", "university students planning a semester"),
             ("Learners", "adult learners taking part-time classes")],
            ["notion template", "student planner", "semester planner", "notion dashboard", "assignment tracker"]),
    _notion("Client Tracker", ("crm", "client", "clients", "leads", "projects", "freelancers"),
            "Client notes and follow-ups can disappear across different documents.",
            ["Start Here page", "Leads database", "Clients database", "Projects database", "Follow-Ups page"],
            [("Freelancers", "freelancers who manage leads and client projects"),
             ("Consultants", "independent consultants with several clients")],
            ["notion template", "client tracker", "freelancer crm", "notion dashboard", "project tracker"]),
    _notion("Content Calendar", ("content", "calendar", "creators", "posting", "platform", "repurposing", "idea"),
            "Post ideas and publishing dates get lost when they are spread across apps.",
            ["Start Here page", "Idea Bank database", "Posting Schedule database", "Repurposing Checklist page"],
            [("Creators", "solo creators who post on several platforms"),
             ("Small Business Owners", "small business owners who post their own social content")],
            ["notion template", "content calendar", "creator planner", "notion dashboard", "social media planner"]),
    {"kind": "resume", "job": "Resume And Job Application", "keys": {"resume", "ats", "cover", "letter", "job", "application", "tracker", "seekers"},
     "word": "Template Bundle", "file": "DOCX (Word and Google Docs) and XLSX", "unit": "pages", "count": 2,
     "orientation": "Portrait", "problem": "Starting each job application from scattered documents takes extra effort.",
     "inside": ["Resume template (DOCX): Professional Summary, Experience, Skills and Education sections",
                "Cover letter template (DOCX): greeting, why this role, one matching example, sign-off",
                "Job application tracker (XLSX): Company, Role, Date Applied, Status, Follow-up Date, Notes"],
     "how": ["Open the resume template in Word or Google Docs.", "Replace every bracketed line with your own details.",
             "Edit the cover letter for each role you apply to.", "Log each application in the tracker and update the status."],
     "angles": [("Job Seekers", "job seekers who apply to several roles at once"),
                ("Graduates", "recent graduates applying for a first full-time role"),
                ("Career Changers", "career changers applying in a new field")],
     "tags": ["ats resume", "resume template", "cover letter template", "job tracker", "word resume"]},
]
for _spec in PROVEN:
    _spec["keys"] = {k.lower() for k in _spec["keys"]}
try:   # P1-A-2: more proven specs (January products) so the no-AI writer does not run dry
    import sys as _sys
    import proven_specs_p1
    proven_specs_p1.install(_sys.modules[__name__])
except ImportError:
    pass


# ---- format first -------------------------------------------------------------------------------------
def plan_format(topic, text=""):
    """The registered, buildable format for a topic (and Draft text), or None. Never an app/physical/course."""
    import format_registry
    import product_builder
    if UNBUILDABLE.search(str(topic or "")) or UNBUILDABLE.search(str(text or "")):
        return None
    fid = product_builder.draft_format(str(topic or ""), str(text or ""))
    return fid if fid and format_registry.can_build({"kind": fid}) else None


def _title_key(title):
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"(?i)^\s*draft:\s*(\[[^\]]*\]\s*)?", "", str(title)).casefold()))


def taken_titles(db_path=None, products_dir=None, exclude_id=None):
    """Titles already used by a Draft, a Pack or a live listing (normalised)."""
    import guardrails
    import product_builder
    seen = set()
    with guardrails.connect(db_path) as conn:
        for aid, payload in conn.execute("SELECT id,payload FROM approvals WHERE kind IN ('public_draft','scout_idea')"):
            if aid == exclude_id:
                continue
            for label in ("PRODUCT NAME", "LISTING TITLE"):
                value = draft_uniqueness.field(payload, (label,))
                if value:
                    seen.add(_title_key(value))
        for table, column in (("gumroad_attempts", "title"), ("listing_retitles", "new_title")):
            try:
                seen.update(_title_key(row[0]) for row in conn.execute(f"SELECT {column} FROM {table}") if row[0])
            except Exception:
                pass   # table not made yet on a new robot
    root = Path(products_dir or product_builder.PRODUCTS_DIR)
    if root.is_dir():
        for path in root.rglob("listing.txt"):
            if path.is_symlink():
                continue
            if exclude_id is not None and path.parent.name.startswith(f"{exclude_id}-"):
                continue
            match = re.search(r"(?im)^\s*(?:TITLE|LISTING TITLE|PRODUCT NAME)\s*:\s*(.+)$", path.read_text(errors="replace"))
            if match:
                seen.add(_title_key(match.group(1)))
    seen.discard("")
    return seen


def prompt_block(fid, taken=()):
    import format_registry
    used = "; ".join(sorted(taken)[:25])
    if fid:
        info = format_registry.get_format_info(fid) or {}
        fmt = f"- FORMAT: {fid} ({info.get('description', 'registered builder')}). Write this line exactly as the last line.\n"
    else:
        fmt = ("- FORMAT: one of " + ", ".join(format_registry.list_registered_formats())
               + ". Write 'FORMAT: <one id>' as the last line.\n")
    import buyer_use
    return (buyer_use.PROMPT + "\n\nDRAFT RULES (the Draft is rejected without them):\n" + fmt +
            "- Never an app, software, physical product or course: only files this builder makes.\n"
            "- BUYER: one named buyer group (for example freelancers, couples, teachers) and their problem.\n"
            "- WHAT'S INSIDE: the exact list of at least 3 named tabs, pages or sections with their columns or fields.\n"
            "- PRODUCT NAME and LISTING TITLE: buyer + the job + the format; never 'Organizing Daily Records', "
            "'Bundle Pack' or another filler ending.\n"
            + (f"- These titles are already used; choose a different one: {used}\n" if used else ""))


def inside_items(text):
    """The named parts every WHAT'S INSIDE section lists (bullet lines, or one comma / semicolon line)."""
    found = []
    for match in _INSIDE.finditer(str(text or "")):
        body = match.group(1).strip()
        lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip() for line in body.splitlines() if line.strip()]
        if len(lines) == 1:   # one line: "Start Here page, Clients database; Projects database"
            lines = [part.strip() for part in re.split(r"[;,]", lines[0]) if part.strip()]
        found += [line for line in lines if len(line) >= 3 and line not in found]
    return found


def add_known_lines(text, fid):
    """S1-A-2: page direction, license and delivery are facts of the builder, not ideas of the AI. When an otherwise
    finished AI Draft leaves such a line out, the robot writes its own known value (never over a line that is there)."""
    text = str(text or "")
    if not text.strip() or not fid:
        return text
    directions = {spec["orientation"] for spec in PROVEN if spec["kind"] == fid}
    lines = []
    if len(directions) == 1 and not re.search(r"(?i)\b(?:portrait|landscape|screen layout)\b", text):
        lines.append(f"ORIENTATION: {directions.pop()}")
    if not re.search(r"(?i)personal[- ]use", text):
        lines.append("LICENSE: Personal use only")
    if not re.search(r"(?i)instant download", text):
        lines.append("DELIVERY: Instant download")
    if not lines:
        return text
    added = "\n".join(lines) + "\n"
    named = re.search(r"(?im)^\s*FORMAT\s*:", text)
    return text[:named.start()] + added + text[named.start():] if named else text.rstrip() + "\n" + added


def completeness_reasons(text, topic="", taken=None):
    """What a Draft still misses: named buyer, exact contents, job, buildable format, a new non-filler title."""
    reasons = []
    text = str(text or "")
    buyer = draft_uniqueness.field(text, ("BUYER",))
    if not buyer or not (draft_titles.BUYER.search(buyer) or draft_titles._buyer_words(text)):
        reasons.append("missing named buyer")
    if len(inside_items(text)) < 3:
        reasons.append("contents list needs 3+ named tabs, pages or sections")
    title = draft_uniqueness.field(text, ("PRODUCT NAME",)) or draft_uniqueness.field(text, ("LISTING TITLE",))
    if not draft_titles.JOB.search(title or ""):
        reasons.append("title must name the job it does")
    if not draft_uniqueness.field(text, ("HOW TO USE",)) and not re.search(r"(?im)^\s*HOW TO USE\s*:", text):
        reasons.append("missing how-to steps")
    if UNBUILDABLE.search(text) or not plan_format(topic, text):
        reasons.append("Format the builder cannot make (app/physical/course)")
    for label in ("PRODUCT NAME", "LISTING TITLE"):
        value = draft_uniqueness.field(text, (label,))
        if value and GENERIC_TITLE.search(value):
            reasons.append("generic filler title")
            break
    if taken is not None:
        for label in ("PRODUCT NAME", "LISTING TITLE"):
            value = draft_uniqueness.field(text, (label,))
            if value and _title_key(value) in taken:
                reasons.append("title already used by a Draft, Pack or live listing")
                break
    return list(dict.fromkeys(reasons))


# ---- the rules writer (AI down, or an AI Draft that still fails after its one rewrite) -----------------
def _words(text):
    text = re.sub(r"^\s*\[[^\]]*\]\s*", "", str(text or ""))   # the "[Budget Sheets Agent]" label is not the topic
    return {w for w in re.findall(r"[a-z0-9-]+", text.lower()) if w not in _STOP}


def candidates(topic, fid):
    """Proven specs that can be built as this format, best topic match first; only real matches.

    Only niche-agent topics ("[Budget Sheets Agent] ..."): the proven specs are those agents' products."""
    import product_builder
    if not fid or not product_builder.niche_of(topic):
        return []
    base = {fid}
    for kind, specific in product_builder.SPECIFIC_FORMATS.items():
        if fid in specific:
            base.add(kind)
    words = _words(topic)
    scored = []
    for index, spec in enumerate(PROVEN):
        if spec["kind"] not in base:
            continue
        score = len(words & spec["keys"])
        if score >= MIN_MATCH:   # one shared word ("students") is not the same product
            scored.append((-score, index, spec))
    return [spec for _, _, spec in sorted(scored, key=lambda row: row[:2])]


def _angle_order(spec, topic):
    words = _words(topic)
    return sorted(spec["angles"], key=lambda a: -len(words & _words(a[0] + " " + a[1])))


def compose(spec, angle):
    buyer, who = angle
    fid = spec["kind"]
    job = spec.get("say") or spec["job"]        # "job" is also the key of a recipe; two editions of one planner need two keys but one name
    title = f"{buyer} {job} {spec['word']}"
    file_word = spec["file"]
    if spec.get("one_line"):   # Notion: product_builder reads the names from this one line
        details = []
        for part in [p.strip() for p in spec["inside"][0].split(",")]:
            if part.lower().endswith(" database"):
                details.append(f"- {part}: CSV with Name, Status, Next Step, Date and Notes columns and 5 example rows")
            else:
                details.append(f"- {part}: a guide page with how-to steps and a simple weekly routine")
        inside = " " + spec["inside"][0] + "\n" + "\n".join(details)
    else:
        inside = "\n" + "\n".join(f"- {line}" for line in spec["inside"])
    how = "\n".join(f"{i}. {step}" for i, step in enumerate(spec["how"], 1))
    parts = [re.sub(r"^(?:Tab|Page) \d+ ", "", re.sub(r"\s*\(.*?\)", "", line)) for line in spec["inside"]]
    if spec.get("one_line"):
        parts = [p.strip() for p in spec["inside"][0].split(",")]
    description = (f"{spec['problem']} This {spec['word'].lower()} is made specifically for {who}, "
                   f"so everything stays together in one place instead of a blank free template.\n\n"
                   f"Inside you get: " + "; ".join(parts) + ".\n\n"
                   f"Every part is editable, so you can rename anything to match your own words. "
                   f"Delivered as {file_word}; personal use only, instant download.")
    import buyer_use
    description += buyer_use.draft_value(spec)
    return (f"PRODUCT NAME: {title}\n"
            f"BUYER: {who[:1].upper() + who[1:]}. {spec['problem']} Use it to track {job.lower()} details in one place.\n"
            "PRICE: [amount] (owner decides)\n"
            "PLATFORM: Gumroad\n"
            f"WHAT'S INSIDE:{inside}\n"
            f"HOW TO USE:\n{how}\n"
            f"LISTING TITLE: {title} - {file_word.split(' (')[0]}\n"
            f"LISTING DESCRIPTION: {description}\n"
            f"SEARCH TAGS: {', '.join(spec['tags'][:5])}\n"
            f"FILE FORMAT: {file_word}\n"
            f"PAGES: {spec['count']} {spec['unit']}\n"
            f"ORIENTATION: {spec['orientation']}\n"
            "LICENSE: Personal use only\n"
            "DELIVERY: Instant download\n"
            f"FORMAT: {fid}\n")


def too_similar(text, db_path=None, now=None, days=30):
    """auto_approve's 'similar' rule, also against Drafts still waiting: such a Draft would be rejected at 24h."""
    import datetime
    import auto_approve
    import guardrails
    mine = auto_approve._shingles(text)
    if not mine:
        return False
    now = now or datetime.datetime.now(datetime.timezone.utc)
    now = now if now.tzinfo else now.replace(tzinfo=datetime.timezone.utc)
    cutoff = now - datetime.timedelta(days=days)
    with guardrails.connect(db_path) as conn:
        rows = conn.execute("SELECT title,payload,ts FROM approvals WHERE kind='public_draft' "
                            "AND status IN ('pending','approved','rejected')").fetchall()
    for title, payload, ts in rows:
        when = auto_approve._parse_item_time(ts)
        if when and when < cutoff:
            continue
        if auto_approve.jaccard_similarity(mine, auto_approve._shingles(f"{title or ''} {payload or ''}")) \
                > auto_approve.MAX_SHINGLE_SIMILARITY:
            return True
    return False


def write_rules_draft(topic, db_path=None, products_dir=None, now=None):
    """(text, why): a complete Draft from a proven spec, or (None, why) when none is new and unique."""
    import draft_quality
    fid = plan_format(topic)
    if not fid:
        return None, "format the builder cannot make"
    specs = candidates(topic, fid)
    if not specs:
        return None, f"no proven {fid} spec matches this topic"
    taken = taken_titles(db_path, products_dir)
    for spec in specs:
        for angle in _angle_order(spec, topic):
            text = compose(spec, angle)
            if completeness_reasons(text, topic, taken) or draft_quality.validate(text) or draft_titles.validate(text):
                continue
            if draft_uniqueness.validate(text, db_path, products_dir):
                continue
            if too_similar(text, db_path, now):
                continue
            return text, f"rules writer: {spec['job']} for {angle[0]}"
    return None, "every proven angle for this topic is already used"


def spare_draft(db_path=None, products_dir=None, now=None):
    """(topic, text, why) from any proven recipe nobody used yet, or (None, None, why). For days without an AI, when the waiting ideas have no
    free recipe of their own. The file kind that was written least in the last Drafts comes first, so the shop does not get ten planners in a row."""
    import brain_judges
    import checker
    import draft_quality
    import guardrails
    import product_builder
    import workforce
    agents = {row["kind"]: name for name, row in product_builder.NICHES.items()}
    with guardrails.connect(db_path) as conn:
        recent = " ".join(r[0] or "" for r in conn.execute("SELECT title FROM approvals WHERE kind='public_draft' ORDER BY id DESC LIMIT 12"))
    taken, before = taken_titles(db_path, products_dir), checker._get_recent_drafts(db_path)
    specs = sorted((s for s in PROVEN if s["kind"] in agents), key=lambda s: recent.count(agents[s["kind"]]))   # stable: best recipes stay first
    import season
    this = season.planner_year(now)
    for spec in specs:
        if any(int(year) < this for year in re.findall(r"\b20\d\d\b", spec["job"] + ' ' + ' '.join(a[0] for a in spec["angles"]))):
            continue                    # a planner of a year that is nearly over
        for angle in spec["angles"]:
            topic = f"[{agents[spec['kind']]}] {spec['job']} for {angle[1] if len(angle) > 1 else angle[0]}"
            if spec not in candidates(topic, plan_format(topic)):
                topic = f"[{agents[spec['kind']]}] {spec['job']} {spec['word']} {' '.join(sorted(spec['keys'])[:3])} for {angle[0]}"
            topic += ", sold on Gumroad to global buyers"
            text = compose(spec, angle)
            if workforce.off_limits(topic):
                continue                    # the research step would skip it on every run
            if (UNBUILDABLE.search(topic) or completeness_reasons(text, topic, taken) or draft_quality.validate(text) or draft_titles.validate(text)
                    or draft_uniqueness.validate(text, db_path, products_dir) or too_similar(text, db_path, now)
                    or brain_judges.rules(text, topic)):
                continue
            if not checker.rule_based_fallback(text, topic, recent_drafts=before)["passed"]:
                continue                    # nobody can rewrite it while the AI is silent: it would go round four times
            return topic, text, f"spare recipe: {spec['job']} for {angle[0]}"
    return None, None, "every proven recipe is used"
