"""deep_planner.py — planners with real depth (T2-E).

build_planner(folder, spec) is the plug point of product_builder. Every page of the approved draft stays, with its own
name and sections; around it grows the set it belongs to (a "Daily Plan" also gets a filled example, a page with hours,
one without hours ...). Weeks and months come with a Monday and a Sunday start. The rest is filled up with the sets a
planner of this topic needs, to at least MIN_PAGES different pages. Four PDFs: A4 and US Letter, each also as an
ink-saving copy. extend(pdf, ...) adds the same sets to the packs that have their own builder (habit, study, recipe).
"""
import calendar
import os
import re

import pdf_design
import planner_pages as pp
from pdf_book import Book

MIN_PAGES = 28
MAX_PAGES = 44
# topic: (words that show it, sets in the order of use)
TOPICS = [
    ("study", r"\bstud(?:y|ies|ent|ents)\b|\bexams?\b|\bsemesters?\b|\bcollege\b|\bschool\b|\bclass(?:es)?\b|\bhomework\b",
     ["study", "week", "month", "goal", "day", "review", "notes"]),
    ("meeting", r"\bmeetings?\b|\bproject notes?\b|\bminutes of\b|\bagenda\b", ["meeting", "week", "day", "month", "review", "notes"]),
    ("home", r"\bcleaning\b|\bhome routines?\b|\bhousehold\b|\bchores?\b|\bhousekeeping\b", ["home", "week", "month", "habit", "day", "notes"]),
    ("goal", r"\bgoals?\b|\bvision\b|\bresolutions?\b", ["goal", "habit", "week", "month", "day", "review", "year", "notes"]),
    ("habit", r"\bhabits?\b|\bstreaks?\b", ["habit", "goal", "week", "day", "month", "review", "notes"]),
    ("general", r"", ["day", "week", "month", "goal", "habit", "review", "year", "notes"]),
]
# kind of a draft page, by its title
KINDS = [("review", r"\breviews?\b|\breflect\w*|\blook back\b"), ("goal", r"\bgoals?\b|\bvision\b"), ("habit", r"\bhabits?\b|\bstreaks?\b"),
         ("month", r"\bmonth\w*"), ("week", r"\bweek\w*"), ("day", r"\bdaily\b|\btoday\b|\bday\b"), ("year", r"\byear\w*|\bannual\b"),
         ("meeting", r"\bmeetings?\b"), ("home", r"\bclean\w*|\bchores?\b"), ("study", r"\bstudy\b|\bassignments?\b|\bexams?\b"),
         ("notes", r"\bnotes?\b|\bdump\b")]


def topic_for(spec):
    listing = spec.get("listing") or {}
    text = " ".join([str(spec.get("name") or ""), str(listing.get("title") or "")]).lower()
    return next(name for name, words, _sets in TOPICS if re.search(words, text))


def year_of(spec):
    """2027 when the pack carries that year in its name, else None."""
    found = re.search(r"\b(20[2-9]\d)\b", str(spec.get("name") or ""))
    return int(found.group(1)) if found else None


def _kind(title):
    return next((kind for kind, words in KINDS if re.search(words, title.lower())), None)


# ---- pages of the approved draft --------------------------------------------------------------------------
def _section(sec):
    """One section of a draft as a layout box; its words are never changed, headings stand in capitals."""
    heading, items = str(sec.get("heading") or "").upper(), [str(item) for item in sec.get("items") or []]
    kind, count = str(sec.get("type") or "lines"), int(sec.get("count") or 0)
    if kind in ("checklist", "checkboxes"):
        return max(2.2, .8 * max(len(items), count) + 1.2), ("checks", heading, items, "", ())
    if kind == "schedule" and items:
        return max(2.5, 1.0 * len(items) + 1.2), ("table", heading, ["When", "Plan"], [1.4, 4], [], 18, items)
    if kind == "table" and (sec.get("columns") or items):
        return max(4.0, .9 * count + 1.5), ("table", heading, [str(c) for c in sec.get("columns") or items], None, [], 20, [])
    if items:                                            # printed prompts, each with room to answer
        return max(2.5, 1.1 * len(items) + 1.2), ("table", heading, ["Question", "My answer"], [1.6, 3], [], 22, items)
    return max(2.0, .9 * count + 1.0), ("lines", heading)


def draft_layout(page):
    """All sections of one draft page: one below the other, short pairs side by side."""
    boxes = [_section(sec) for sec in page.get("sections") or [] if isinstance(sec, dict)]
    if not boxes:
        return ("lines", "")
    if len(boxes) >= 4 and all(node[0] != "table" for _w, node in boxes[-2:]):
        (wa, a), (wb, b) = boxes[-2:]
        boxes[-2:] = [(max(wa, wb), ("cols", [(1, a), (1, b)]))]
    return ("rows", boxes)


# ---- the plan of a planner ----------------------------------------------------------------------------------
def plan(spec, topic=None, skip=()):
    """[(group, title, layout, line under the title)]: the draft's pages first, each with its set, then the topic's sets."""
    topic = topic or topic_for(spec)
    order = next(sets for name, _words, sets in TOPICS if name == topic)
    out, used, seen = [], set(skip), set()

    def add(group, title, node, sub):
        if title.lower() not in seen:
            seen.add(title.lower())
            out.append((group, title, node, sub))

    def family(kind, name, group):
        used.add(kind)
        for title, node, sub in pp.SETS[kind]:
            if topic == "home" and kind == "week" and "filled example" in title:
                node, sub = pp.HOME_WEEK, "EXAMPLE of an invented household of two. The next page is yours."
            add(group, title.replace("{t}", name), node, sub)

    for page in spec.get("pages") or []:
        title = " ".join(str(page.get("title") or "").split())
        if not title:
            continue
        add(title, title, draft_layout(page), str(page.get("subtitle") or ""))
        kind = _kind(title)
        if kind and kind not in used:
            family(kind, title if len(title) <= 32 else pp.NAMES[kind], title)
    year = year_of(spec)
    if year:                                               # a year in the name is a promise: its real dates are inside
        used.add("month")
        for number in range(1, 13):
            add(f"{year} month by month", f"{calendar.month_name[number]} {year}",
                pp.R((5, ("month", 0, (year, number))), (1.2, pp.K(pp.L("Important dates"), pp.L("Main goal"), pp.L("Notes")))), "The week begins on Monday.")
    for kind in order:
        if kind not in used and (len(out) < MIN_PAGES or kind in order[:3]):
            if len(out) + len(pp.SETS[kind]) <= MAX_PAGES:
                family(kind, pp.NAMES[kind], pp.NAMES[kind])
    return out


START = {
    "study": ["Write all fixed dates of the term on the term page.", "Plan the week on Sunday: classes first, then study rounds, then free time.",
              "Break every project into steps, from the last day back to today.", "Use the repeat plan for things you must know by heart.", "Look at the month once: what worked, what comes next."],
    "meeting": ["Send the agenda a day before.", "Write on the notes page while people talk; decisions and next steps get their own boxes.", "Move open points to the one list for all meetings.",
                "Give every project one page with its goal, dates and risks.", "At the end, write down two lessons."],
    "home": ["Go through your rooms once and write down what each needs.", "Give every day one small job.", "Agree who does what and when you talk about it again.", "Put rare jobs on the season page.",
             "Skip without guilt. The list waits."],
    "goal": ["Collect ideas for the year and choose three.", "Write one page for each goal: sentence, reason, steps.", "Every week, take one step of each goal to the page This week.",
             "Track one or two habits that carry the goal.", "Review once a month and write one line on the year page."],
    "habit": ["Choose one or two habits and their smallest version.", "Write a cue card: after I do this, I will do that.", "Fill one box a day on the month grid.", "After a gap, use the start again plan.", "At the end of the month, keep, change or drop."],
    "general": ["Begin with one page: today's plan.", "On Sunday, plan the week with the page that starts on your first day.", "At the start of a month, print the month page and write in fixed dates.",
                "Take one step of a goal into every week.", "Review for fifteen minutes on Friday."]}


def _start(book, spec, topic, groups):
    book.page("Start here", "Five steps, then the planner carries you.", "How to use", group="Start")
    book.steps(START[topic])
    if spec.get("pages"):
        import buyer_use
        use = buyer_use.guide(spec)
        book.para(f"Who it is for: {use['buyer']}.".replace("..", "."))
        book.para(f"Filled example: on {use['part']}, write {use['example']}.")
    book.h2("Printing")
    book.bullets(["Print at 100 % (actual size). One copy for A4 paper and one for US Letter are in the pack.",
                  "Print only the pages you use, as often as you like, for yourself.",
                  "The ink-saving copy has the same pages without coloured areas.",
                  "On a tablet, open the PDF in an app that can write on PDFs. The contents page and the bookmarks jump to every page."])
    book.y -= 8
    book.block(min(300, 34 + 17 * min(len(groups), 12)), ("links", "Go to", groups[:12]))
    book.fill("My first week with this planner")


def draw(book, pages, eyebrow=""):
    for group, title, node, sub in pages:
        book.layout(title, node, sub, group if group != title else eyebrow, group=group)


def build_pdf(path, spec, size, saver=False):
    import pdf_themes
    pdf_themes.register_themes_in_pdf_design()
    topic = topic_for(spec)
    pages = plan(spec, topic)
    wanted = spec.get("style")                           # an old pack may ask for its old colours
    theme = wanted if wanted in pdf_design.STYLES else pdf_themes.get_theme_for_spec(spec)["slug"]
    book = Book(size, spec["name"], theme, saver=saver)
    firsts = {}
    for group, title, _node, _sub in pages:
        firsts.setdefault(group, title)
    _start(book, spec, topic, list(firsts.values()))
    draw(book, pages)
    groups = list(firsts)
    facts = [", ".join(groups[i:i + 3]) for i in range(0, min(len(groups), 9), 3)]
    facts += ["Weeks and months with a Monday and a Sunday start" if any("Sunday start" in p[1] for p in pages) else "Undated: begin on any day",
              "Filled examples next to empty pages"]
    year = year_of(spec)
    if year:
        facts[-2] = f"Twelve month pages with the dates of {year}"
    return book.save(path, "Ink-saving copy" if saver else f"Planner {year}" if year else "Undated planner", "Print what you need. Start on any day.", facts, subject=f"Planner pages: {spec['name']}")


def build_planner(folder, spec):
    import india_study                                   # V4-D-1: a draft that names the pages of an exam planner gets that planner
    ready = india_study.build(folder, spec)
    if ready:
        return ready
    dated = spec.get("dated_pages") or {}
    no_year = dated.get("year_overview") and not year_of(spec)     # with a year in the name its real months are inside
    if spec.get("bundle_of") or dated.get("daily") or dated.get("weekly") or no_year:
        return None                                      # exact pages or real dates are promised: the older builder makes them
    base = spec["short_name"]
    files = []
    for saver in (False, True):
        for size in ("A4", "Letter"):
            files.append(f"{base}{'-ink-saving' if saver else ''}-{size}.pdf")
            count = build_pdf(os.path.join(folder, files[-1]), spec, size, saver)
    return files, [
        "Open the PDF for your paper: A4 or US Letter. The file with ink-saving in its name has the same pages without coloured areas.",
        "Read the page Start here, then print one day page and one week page at 100% scale.",
        f"Use the contents page or the bookmarks to jump to any of the {count} pages.",
        "Print as many copies as you need for personal use."]


# ---- packs with their own builder -----------------------------------------------------------------------------
def extend(pdf, name, theme, kinds, skip_titles=()):
    """Add whole sets behind the pages a builder has drawn. Returns the bookmarks and links for pdf.save."""
    import planner_kinds
    book = Book(pdf.size, name, theme, footer=pdf.footer)
    for role in ("line", "cell"):                        # V1-H-1: a home printer must still show the writing lines
        book.st[role] = planner_kinds.darker(book.st[role])
    pages = [(pp.NAMES[kind], title.replace("{t}", pp.NAMES[kind]), node, sub) for kind in kinds for title, node, sub in pp.SETS[kind]]
    draw(book, [p for p in pages if p[1] not in skip_titles])
    import planner_ideas
    for kind in kinds:                                   # V1-I-1: pages that solve one problem
        for group, title, node, sub in planner_ideas.pages(kind):
            book.page(title, sub, group, group=group)
            planner_ideas.draw(book, node)
    planner_kinds.settle_notes(pdf)
    before = pdf.headings()
    more, links = book.append_to(pdf)
    return before + more, links
