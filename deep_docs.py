"""deep_docs.py — the resume kit a buyer would recommend (T2-C).

build_resume(folder, spec) is the plug point of product_builder: it returns (files, how-to steps). A kit holds
  * 4 resume layouts, each as a filled EXAMPLE and as an empty version with a hint in every bracket,
  * 6 complete cover letters and the same 6 as empty versions, short emails, a word bank,
  * a help guide (PDF, A4 and Letter) with checks, a keyword sheet, 30 interview questions, a reference page and a
    first-90-days plan, and the deep job tracker of builder_job_application.
The main folder stays small (guide, blank resume, cover letter, job tracker); <base>-layouts.zip holds every Word file
in a US-Letter and an A4 folder. The listing title is made from the names in the main folder, so keep them few.
Which people, letters, word families and pages a kit has comes from resume_profiles.
"""
import os
import re
import shutil
import tempfile
import zipfile

import resume_examples
import resume_help
import resume_letters
import resume_words
import pdf_design
from docx_writer import LOOKS, Doc, plain_sheet_names, steady_zip
from pdf_design import BOTTOM

LAYOUTS = {"classic": "classic", "modern": "modern", "first job": "fresh", "career change": "bridge"}
WHO = {"classic": "steady work history, traditional firms", "modern": "service, technology and creative firms",
       "first job": "school leavers and graduates: education and projects first",
       "career change": "a new field: transferable skills first"}
EXAMPLE = "EXAMPLE - invented person. Use it as a pattern, not as text about you."
CONTACT = "[Phone] | [Email] | [City, region] | [Profile or portfolio link]"
PERSONAL = "Personal use only. Do not resell or share the files."


def _contact(place):
    return f"{place} | 555-0142 | name@example.com"


# ---- Word files -------------------------------------------------------------------------------------------
def resume_doc(person, paper):
    layout, name, headline, place, sections = person
    doc = Doc(paper, LOOKS[LAYOUTS[layout]], f"Resume example: {headline}", header=EXAMPLE)
    doc.para(name, "Title")
    doc.para(headline, "Subtitle")
    doc.para(_contact(place), "Contact")
    for kind, heading, content in sections:
        doc.heading(heading)
        if kind == "text":
            doc.para(content)
        elif kind == "list":
            doc.para(" | ".join(content))
        elif kind == "bullets":
            for item in content:
                doc.bullet(item)
        elif kind == "facts":
            for left, right, note in content:
                doc.split(left, right, bold=True)
                if note:
                    doc.para(note)
        elif kind == "jobs":
            for role, place_, dates, bullets in content:
                doc.split(f"**{role}**, {place_}", dates)
                for item in bullets:
                    doc.bullet(item)
    return doc


_JOB_HINTS = [
    ["[Action word] [what you did] for [whom], about [number] times a [day or week].",
     "[A result: what became faster, safer, cheaper or friendlier, with a number].",
     "[Something you built, wrote or set up that others still use].",
     "[A task you were trusted with: money, keys, new colleagues, difficult clients]."],
    ["[Your main task in one line, with the size: people, orders, rooms or files].",
     "[A problem you noticed, what you did about it and what changed]."],
    ["[One line is enough for an older role: the task that fits the new job best]."]]
_TEXT_HINT = {
    "classic": "[Job title] with [number] years in [field]. Known for [strength with proof]. [What you do for a team like theirs, in one line].",
    "modern": "[What you do] for [kind of customer or firm]. [Number] years, [strongest result]. [What people come to you for].",
    "first job": "[School leaver or graduate] in [subject] with practice in [club, project or side job]. [Two habits that others confirm]. Looking for a first role in [field].",
    "career change": "[Present job] with [number] years of [skill the new field needs], now trained in [new skill]. Brings [strength] to [new field]."}


# Two names for one section: a draft's "Professional Summary" is the "Summary" that is already there.
_SAME_SECTION = (("summary", "profile", "objective", "about me"), ("experience", "work history", "employment"),
                 ("education",), ("skills", "strengths"), ("contact", "summary"))


def _blank_line(text, number):
    """The hint for a bullet list: keeps the pattern of the example (bold start, columns) with brackets."""
    if " | " in text and text.startswith("**"):
        return "**[Skill]** | [level, how long or how often] | [proof: where it can be seen]"
    if text.startswith("**"):
        return "**[Name of the skill or work]:** [one sentence that proves it, with a place, a date or a number]."
    return ["[Name, date and why it matters for this role].", "[Second point: keep it short].",
            "[Third point, or delete this line]."][min(number, 2)]


def blank_doc(person, paper, extra_sections=()):
    """The empty version of the same layout: the same sections, every fact replaced by a hint."""
    layout, _name, _headline, _place, sections = person
    doc = Doc(paper, LOOKS[LAYOUTS[layout]], f"Resume, {layout} layout")
    doc.para("[Your Name]", "Title")
    doc.para("[Job title from the notice, if it is true for you]", "Subtitle")
    doc.para(CONTACT, "Contact")
    used = set()
    jobs = 0
    for kind, heading, content in sections:
        used.add(heading.lower())
        longer = next((s["heading"] for s in extra_sections if s["heading"].lower().split()[-1:] == [heading.lower()]), heading)
        used.add(longer.lower())
        doc.heading(longer)                              # "Professional Summary" of the draft stays the name of "Summary"
        if kind == "text":
            doc.para(_TEXT_HINT[layout])
        elif kind == "list":
            doc.para(" | ".join(["[Skill from the notice]", "[Skill you use daily]", "[Tool or system]", "[Language, level]",
                                 "[Skill others praise]", "[Licence or certificate]"]))
        elif kind == "bullets":
            for number, item in enumerate(content):
                doc.bullet(_blank_line(item, number))
        elif kind == "facts":
            for number, _fact in enumerate(content):
                doc.split(["[Degree, certificate or course], [school]", "[Further course], [school]"][min(number, 1)], "[Year]", bold=True)
                doc.para("[Subjects, grade or project, only if it helps for this role]")
        elif kind == "jobs":
            for role, _firm, _dates, _bullets in content:
                doc.split("**[Your role]**, [Firm or project], [City]", "[Year] - [Year]")
                for hint in _JOB_HINTS[min(jobs, 2)]:
                    doc.bullet(hint)
                jobs += 1
    for section in extra_sections:                       # sections the approved draft names are never lost
        heading = section["heading"]
        same = [group for group in _SAME_SECTION if any(word in heading.lower() for word in group)]
        if heading.lower() in used or any(word in name for group in same for word in group for name in used):
            continue
        doc.heading(heading)
        for item in section.get("bullets") or ["[Your entry]"]:
            doc.bullet(item)
    return doc


def letters_doc(letters, paper, name):
    doc = Doc(paper, dict(LOOKS["guide"], title=36), "Six complete cover letters", header=EXAMPLE, footer=name[:60])
    for number, (kind, sender, line, role, firm, greeting, paragraphs) in enumerate(letters):
        if number:
            doc.page_break()
        doc.heading(f"Letter {number + 1}: {kind}")
        doc.para(f"{sender} | {line} | 555-0142 | name@example.com", "Contact")
        doc.para("12 January 2027")
        doc.para(f"{firm}")
        doc.para(f"Application for the position: {role}", bold=True)
        doc.para(greeting)
        for text in paragraphs:
            doc.para(text)
        doc.para("Sincerely,", keep_next=True)
        doc.para(sender)
    return doc


def blank_letters_doc(paper, name, draft=()):
    """Six empty letters; the letter of the approved draft stands before them."""
    doc = Doc(paper, dict(LOOKS["guide"], title=36), "Six empty cover letters", footer=name[:60])
    if draft:
        doc.heading("Your short letter")
        doc.para("[Your Name] | [City] | [Phone] | [Email]", "Contact")
        doc.para("[Date]")
        for line in draft:
            doc.para(str(line))
    for number, (kind, hints) in enumerate(resume_letters.BLANKS.items()):
        if number or draft:
            doc.page_break()
        doc.heading(f"Letter {number + 1}: {kind}")
        doc.para("[Your name] | [City] | [Phone] | [Email]", "Contact")
        doc.para("[Date]")
        doc.para("[Firm, name of the person, address]")
        doc.para("Application for the position: [exact title from the notice]", bold=True)
        doc.para("Dear [Ms or Mr, last name],")
        for hint in hints:
            doc.para(hint)
        doc.para("Sincerely,", keep_next=True)
        doc.para("[Your name]")
        doc.heading("Before you send it", 2)
        for check in ("The firm and the person are spelled correctly.", "One page, three or four short paragraphs.",
                      "At least one number or name that only you could write.", "No [bracket] is left."):
            doc.check(check)
    return doc


def emails_doc(profile, paper, name):
    doc = Doc(paper, LOOKS["guide"], "Short emails", footer=name[:60])
    doc.para("Short emails for every step", "Title")
    doc.para("Copy one, replace each [bracket], read it aloud, send it.", "Subtitle")
    rows = [(title, subject, body) for title, (subject, body) in resume_letters.EMAILS.items()]
    rows.append(resume_letters.EXTRA_EMAIL[profile])
    for number, (title, subject, body) in enumerate(rows, 1):
        doc.heading(f"{number}. {title}")
        doc.para(f"**Subject:** {subject}", keep_next=True)
        for line in body.split("\n"):
            doc.para(line)
    return doc


def bank_doc(families, paper, name, intro):
    doc = Doc(paper, LOOKS["guide"], "Word bank", footer=name[:60])
    doc.para("Word bank", "Title")
    doc.para(intro, "Subtitle")
    doc.para("Use a line only when it is true for you, and put your own fact into every [bracket]. A smaller true number is better than a big round one.")
    doc.heading("Action words")
    for group, words in resume_words.ACTION_WORDS.items():
        doc.bullet(f"**{group}:** {', '.join(words)}")
    for family in families:
        doc.page_break()
        doc.heading(family["title"])
        doc.heading("Three opening lines", 2)
        for line in family["summaries"]:
            doc.bullet(line)
        doc.heading("Twelve result lines", 2)
        for line in family["bullets"]:
            doc.bullet(line)
        doc.heading("Skills", 2)
        doc.para(" | ".join(family["skills"]))
    return doc


# ---- the help guide ------------------------------------------------------------------------------------------
def _example_page(book, person, number):
    """One filled resume drawn as a printed page inside the guide, with an EXAMPLE stamp. The letters are as big as
    the page allows while about 110 pt stay free for the notes below. Returns the y under the drawing."""
    layout = person[0]
    book.page(f"Example {number}: {layout} layout", f"Good for: {WHO[layout]}.", "Filled examples", group="Filled examples")
    start = len(book.pdf.pages[-1])
    for size in (10.6, 10.2, 9.8, 9.4, 9.0, 8.6):
        del book.pdf.pages[-1][start:]
        low = _draw_resume(book, person, size)
        if low > BOTTOM + 112:
            break
    return low


def _draw_resume(book, person, size):
    layout, name, headline, place, sections = person
    pdf, st = book.pdf, book.st
    x, top, width = book.left, book.y, book.width
    left, room = x + 22, width - 44
    y = top - 30
    accent = "#" + LOOKS[LAYOUTS[layout]]["accent"] if not st.get("saver") else st["ink"]
    step = size * 1.36

    def write(text, indent=0, right="", bold=False):
        nonlocal y
        plain = text.replace("**", "")
        lines = pdf_design.wrap_text(plain, size, room - indent - (90 if right else 0), bold)
        lead = re.match(r"\*\*(.+?)\*\*", text)
        for n, line in enumerate(lines):
            y -= step
            at = left + indent
            if lead and not n and line.startswith(lead.group(1)):
                pdf.text(at, y, lead.group(1), size, True, st["ink"])
                at += pdf_design.text_width(lead.group(1), size, True)
                rest = line[len(lead.group(1)):]
                at += pdf_design.text_width(" ", size) if rest.startswith(" ") else 0
                if rest.strip():
                    pdf.text(at, y, rest.strip(), size, False, st["ink"])
            else:
                pdf.text(at, y, line, size, bold, st["ink"])
            if right and not n:
                pdf.text_right(left + room, y, right, size, False, st["muted"])

    pdf.text(left, y, name, 17, True, accent)
    y -= 17
    pdf.text(left, y, headline, 10, False, accent)
    y -= 12
    pdf.text(left, y, _contact(place), 8, False, st["muted"])
    for kind, heading, content in sections:
        y -= size + 9
        pdf.text(left, y, heading.upper() if LOOKS[LAYOUTS[layout]]["caps"] else heading, size + 1, True, accent)
        pdf.line(left, y - 3.5, left + room, y - 3.5, color=accent, width=0.7)
        y -= 3
        if kind == "text":
            write(content)
        elif kind == "list":
            write(" | ".join(content))
        elif kind == "bullets":
            for item in content:
                pdf.circle(left + 4, y - step + 3, 1.2, fill=accent)
                write(item, 11)
        elif kind == "facts":
            for a, b, note in content:
                write(a, right=b, bold=True)
                if note:
                    write(note)
        else:
            for role, firm, dates, bullets in content:
                write(f"**{role}**, {firm}", right=dates)
                for item in bullets:
                    pdf.circle(left + 4, y - step + 3, 1.2, fill=accent)
                    write(item, 11)
                y -= 2
    low = y - 14
    pdf.rect(x, low, width, top - low, color=st["cell"], width=1)
    pdf.round_rect(x + width - 96, top - 30, 78, 20, 4, stroke=accent, width=1.2)
    pdf.text_center(x + width - 57, top - 23.5, "EXAMPLE", 10, True, accent, 1)
    return low


_WHY = {
    "classic": ["The newest role gets the most lines.", "Every point ends with a result or a purpose.", "Skills follow the words of the notice."],
    "modern": ["The profile says who gets helped.", "Numbers are small and believable.", "One line for each older role is enough."],
    "first job": ["Education and practice come before paid work.", "Projects have a place, a date and a task.", "Habits are shown, not claimed."],
    "career change": ["The new goal stands at the top.", "Old work proves new skills.", "The latest training is easy to find."]}


def help_guide(path, size, spec, profile):
    """The PDF guide. Returns its page count."""
    from pdf_book import Book
    import pdf_themes
    pdf_themes.register_themes_in_pdf_design()
    name = spec["name"]
    book = Book(size, f"{profile['guide_title']}", pdf_themes.get_theme_for_spec(spec)["slug"])   # as the cover and the pictures
    # 1. start
    book.page("Start here", profile["intro"], "How to use this kit", group="Start")
    book.steps([
        "Choose the layout: classic, modern, first job or career change. The four examples on the next pages help you decide.",
        "Open the empty Word file of that layout. Keep the example file beside it.",
        "Read the notice you apply for and fill in the keyword sheet of this guide.",
        "Write your result lines. The word bank gives you patterns for each kind of work.",
        "Replace every [bracket], delete what you do not need and run the check on the page Will a program read it?",
        "Choose the letter that fits your situation, then write the application into the job tracker."])
    book.h2("Which file for what")
    for row in profile["file_words"]:
        book.para(row, after=3)
    book.fill("My goal: role, place, start date")
    # 2. examples
    for number, person in enumerate(profile["people"], 1):
        low = _example_page(book, person, number)
        book.y = low - 12
        if book.y - BOTTOM > 70:
            book.draw(("cols", [(1, ("text", "Why it works", ["- " + line for line in _WHY[person[0]]], 9.5)),
                                (1, ("lines", "What I will copy from it"))]), book.left, book.y, book.width, BOTTOM)
    # 3. checks
    book.page("Will a program read it?", "Many firms use an applicant tracking system: a program that stores and searches resumes. These points help it to read yours.", "Check", group="Before you send")
    for heading, items in resume_help.ATS_CHECKS.items():
        book.h2(heading)
        book.bullets(items, box=True, after=5)
    book.fill("Points I still have to fix")
    book.layout("Keyword matching sheet", ("rows", [
        (1, ("lines", "Role and firm")),
        (7, ("table", "", ["Word or phrase in the notice", "How often", "True for me?", "Where it stands in my resume"], [3, 1, 1.2, 3.4], [profile["keyword_example"]], 26))]),
        "Read the notice twice and collect the words that name tasks, tools and skills. The first row is an example.", "Check", group="Before you send")
    for title, subtitle, node in resume_help.SPECIAL_PAGES[profile["key"]]:
        book.layout(title, node, subtitle, profile["special_group"], group=profile["special_group"])
    # 4. interview
    questions = resume_help.COMMON_QUESTIONS + resume_help.SPECIAL_QUESTIONS[profile["key"]]
    per = 5
    parts = [questions[i:i + per] for i in range(0, len(questions), per)]
    for number, part in enumerate(parts, 1):
        first = (number - 1) * per + 1
        book.layout(f"Interview questions {first} to {first + len(part) - 1}",
                    ("rows", [(1, ("lines", f"{first + i}. {question}", "Frame: " + frame)) for i, (question, frame) in enumerate(part)]),
                    "Write key words, not whole sentences. Say each answer aloud once.", "Interview", group="Interview")
    book.layout("Interview day", ("rows", [
        (3, ("cols", [(1, ("checks", "The day before", ["Read the notice and my letter again", "Look up the way or test the video link", "Lay out clothes, papers and pen", "Prepare two questions", "Sleep"])),
                      (1, ("checks", "On the day", ["Arrive ten minutes early", "Phone off", "Note the names of the people", "Ask what happens next", "Send a thank-you mail the same day"]))])),
        (2, ("table", "Who I met", ["Name", "Role", "What we talked about"], [2, 2, 4], [], 24)),
        (2, ("lines", "What went well, what I will prepare better"))]), "", "Interview", group="Interview")
    # 5. references, plan
    book.layout("Reference page", ("rows", [
        (1, ("table", "", ["", f"Reference {n}"], [1.3, 4], [], 24, ["Name", "Firm and role", "Phone and email", "How we worked together", "Asked on, answer"])) for n in (1, 2, 3)]),
        "Ask each person first and tell them which role you apply for. Give the page only when a firm asks for it.", "After the interview", group="After the interview")
    for number, (title, items) in enumerate(resume_help.NINETY_DAYS):
        book.layout(title, ("rows", [
            (3, ("checks", "Steps", items)),
            (2, ("cols", [(1, ("lines", "People to talk to")), (1, ("lines", "Questions for my manager"))])),
            (2.4, ("table", "Week by week", ["Week", "Focus", "Result I can show"], [.8, 3, 3], [], 22, [str(number * 4 + i) for i in (1, 2, 3, 4)]))]),
            "", "First 90 days", group="After the interview")
    book.layout("How the job tracker works", ("rows", [
        (2.3, ("text", "The tabs", [
            "- Job Applications tab: one row for each application, with date, firm, role and status.",
            "- The follow-up date is set to seven days after you applied. Type your own date in the override column to change it.",
            "- Due turns red when a follow-up date has passed and the status is still Applied.",
            "- Interview Notes tab: what was said and the next step. Summary tab: how many applications are in which stage.",
            "- The tracker sends nothing and contacts nobody. It only keeps your notes in order."])),
        (5, ("table", "Paper version for days without a computer", ["Date", "Firm and role", "Status", "Follow-up"], [1, 3.4, 1.4, 1.2], [["12 Jan", "Cedar Dental, administrator", "Applied", "19 Jan"]], 24))]),
        "", "Job tracker", group="Job tracker")
    facts = [f"{len(profile['people'])} filled example resumes with notes", "Checks for tracking systems and a keyword sheet",
             f"{len(questions)} interview questions with answer frames", profile["special_fact"],
             "Reference page and a first-90-days plan"]
    return book.save(path, "Help guide", profile["tagline"], facts, subject=f"Help guide for {name}")


# ---- the kit ---------------------------------------------------------------------------------------------------
def _named_tab(value, old, new):
    """The same design with one tab renamed, also inside formulas, lists and previews that point to it."""
    if isinstance(value, dict):
        return {key: _named_tab(item, old, new) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(_named_tab(item, old, new) for item in value)
    if isinstance(value, str):
        return new if value == old else re.sub(rf"(?<![\w ])'?{re.escape(old)}'?!", f"'{new}'!", value)
    return value


def _tracker(folder, base, spec):
    """The deep tracker of job T1: built in its own place, only the workbook is taken. Our listings promise a
    "Job Applications" tab, so its main tab carries that name here."""
    import builder_job_application
    import money_sheets
    design = builder_job_application.design(None)
    tabs = [tab["name"] for tab in design["tabs"]]
    if "Applications" in tabs and "Job Applications" not in tabs:
        design = _named_tab(design, "Applications", "Job Applications")
    plain_sheet_names()
    with tempfile.TemporaryDirectory() as temp:
        money_sheets.build(design, temp, spec={"locale": spec.get("locale", "us")})
        shutil.copyfile(os.path.join(temp, f"{design['format']}.xlsx"), os.path.join(folder, f"{base}-job-tracker.xlsx"))
    steady_zip(os.path.join(folder, f"{base}-job-tracker.xlsx"))
    return f"{base}-job-tracker.xlsx"


def word_files(spec, profile, paper):
    """[(file name, Doc)] of one paper size, as they lie in the layouts ZIP."""
    out = []
    extra = spec.get("resume") or []
    for person in profile["people"]:
        slug = person[0].replace(" ", "-")
        out.append((f"resume-{slug}-example.docx", resume_doc(person, paper)))
        out.append((f"resume-{slug}-blank.docx", blank_doc(person, paper, extra if person[0] == "classic" else ())))
    out.append(("cover-letters-examples.docx", letters_doc(profile["letters"], paper, spec["name"])))
    out.append(("cover-letters-blank.docx", blank_letters_doc(paper, spec["name"], spec.get("cover_letter") or ())))
    out.append(("emails.docx", emails_doc(profile["key"], paper, spec["name"])))
    out.append(("word-bank.docx", bank_doc(profile["families"], paper, spec["name"], profile["bank_intro"])))
    return out


FIRST = {"resume-classic-blank.docx": "resume", "cover-letters-blank.docx": "cover-letter"}


def build_resume(folder, spec):
    import resume_profiles
    profile = resume_profiles.for_spec(spec)
    if profile.get("build"):                             # pack 57 is a social-media toolkit, not a resume
        return profile["build"](folder, spec)
    base = spec["short_name"]
    files = []
    layouts = f"{base}-layouts.zip"
    with tempfile.TemporaryDirectory() as temp, zipfile.ZipFile(os.path.join(folder, layouts), "w", zipfile.ZIP_DEFLATED) as archive:
        for paper, place in (("Letter", "US-Letter"), ("A4", "A4")):
            for name, doc in word_files(spec, profile, paper):
                path = doc.save(os.path.join(temp, name))
                info = zipfile.ZipInfo(f"{place}/{name}", (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                with open(path, "rb") as handle:
                    archive.writestr(info, handle.read())
                if paper == "Letter" and name in FIRST:  # the two files everybody needs, ready to open
                    files.append(f"{base}-{FIRST[name]}.docx")
                    shutil.copyfile(path, os.path.join(folder, files[-1]))
    files.append(layouts)
    for size in ("A4", "Letter"):
        name = f"{base}-guide-{size}.pdf"
        help_guide(os.path.join(folder, name), size, spec, profile)
        files.append(name)
    files.append(_tracker(folder, base, spec))
    return files, [
        "Open the guide first: page 3 shows the way from the notice to the finished application.",
        "In a hurry? Write in the blank resume (its name ends with -resume) and the cover letter that lie beside the guide.",
        "Open the layouts ZIP for all four resume layouts with filled examples, six letters, emails and the word bank, in US Letter and in A4.",
        "Replace every [bracket], delete lines you do not need and log each application in the job tracker."]


PEOPLE = {"general": resume_examples.GENERAL, "professional": resume_examples.PROFESSIONAL,
          "builder": resume_examples.BUILDER, "showcase": resume_examples.SHOWCASE, "remote": resume_examples.REMOTE}
