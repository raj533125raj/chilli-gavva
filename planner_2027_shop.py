"""V1-E: the year planner editions in the shop: which edition a Draft means, its six files, its words, its free sample.

Only a Draft that names an edition ("2027 Student Daily And Weekly Planner") gets the new engine here; every other
dated planner is built as before, so packs that are already in the shop stay what they are.
"""
import functools
import os
import re

import planner_2027
import planner_drawn
from planner_2027_editions import EDITIONS, ORDER
from planner_2027_groups import GROUPS_SHOP
from planner_2027_life import LIFE_SHOP
from planner_2027_more import SHOP
from planner_2027_skills import SKILLS_SHOP

WORD = "Daily And Weekly"
MADE_FOR = {"everyday": "adults", "student": "students", "teacher": "teachers", "freelancer": "freelancers", "family": "families",
            "wedding": "couples", "shop": "small shop owners", "job": "job seekers"}
KEYS = {     # only words of this edition: a shared word like "daily" would offer the student planner to a wedding
    "everyday": ("everyday", "adults", "errands", "book", "daily"), "student": ("student", "students", "courses", "exams", "daily"),
    "teacher": ("teacher", "teachers", "lessons", "class", "daily"), "freelancer": ("freelancer", "freelancers", "clients", "invoices", "daily"),
    "family": ("family", "families", "children", "household", "daily"), "wedding": ("wedding", "couples", "guests", "bride", "daily"),
    "shop": ("shop", "makers", "orders", "markets", "daily"), "job": ("job", "seekers", "applications", "interviews", "daily"),
}
PROBLEM = {
    "everyday": "Appointments, errands and home jobs end up on loose notes when no book has room for all of them.",
    "student": "Hand-in dates, exams and shifts are easy to mix up when they stand in different places.",
    "teacher": "Lessons, notes about the class and school dates pile up in several folders during a school year.",
    "freelancer": "Client dates, working hours and open invoices are easy to lose between messages and loose notes.",
    "family": "Everybody in a family has dates, and one forgotten school note can turn a morning upside down.",
    "wedding": "A wedding has a hundred small decisions, and most of them are made months before the day.",
    "shop": "Orders, material and market days get mixed up when a small shop is run by one or two people.",
    "job": "After ten applications it is hard to remember where you applied, what was said and what comes next.",
}
TAGS = {
    "everyday": ["2027 planner", "daily planner 2027", "weekly planner", "planner with links", "printable planner"],
    "student": ["student planner", "2027 planner", "study planner", "exam planner", "printable planner"],
    "teacher": ["teacher planner", "2027 planner", "lesson planner", "class planner", "printable planner"],
    "freelancer": ["freelancer planner", "2027 planner", "client planner", "project planner", "printable planner"],
    "family": ["family planner", "2027 planner", "family calendar", "household planner", "printable planner"],
    "wedding": ["wedding planner", "2027 planner", "wedding checklist", "guest list", "printable planner"],
    "shop": ["small shop planner", "2027 planner", "order planner", "craft business", "printable planner"],
    "job": ["job search planner", "2027 planner", "job tracker", "interview planner", "printable planner"],
}


MORE_WORDS = {**SHOP, **LIFE_SHOP, **SKILLS_SHOP, **GROUPS_SHOP}
SHOP_NAMES = {"everyday": "Busy Adults", "wedding": "Couples Wedding", "job": "Job Seekers"}   # a shop title names its buyer
for _key, _words in MORE_WORDS.items():                    # the further editions bring their own shop words
    SHOP_NAMES[_key], MADE_FOR[_key], KEYS[_key] = _words["name"], _words["made_for"], _words["keys"] + ("daily",)
    TAGS[_key], PROBLEM[_key] = _words["tags"], _words["problem"]


SCHOOL = [f"{e}+school" for e in ("teacher", "student", "family")]          # August 2027 to July 2028, offered from April 2027
UNDATED = [f"{e}+undated" for e in ORDER]
ALL = ORDER + UNDATED + SCHOOL


def split(key):
    """('teacher', 'school') from 'teacher+school'; a plain edition is the dated one of 2027."""
    name, _plus, kind = key.partition("+")
    return name, kind


def short(key):
    """'Small Shop' from '2027 Small Shop Planner'."""
    edition = split(key)[0]
    return SHOP_NAMES.get(edition) or re.sub(r"^2027 | Planner$", "", EDITIONS[edition]["name"])


def lead(key):
    return {"": "2027", "school": "Academic Year 2027-28", "undated": "Undated"}[split(key)[1]]


def title(key):
    return f"{lead(key)} {short(key)} {WORD} Planner"


# What only this planner has, in two or three words of its own page names: (2027, undated, school year). "2027 Teacher Daily and Weekly
# Planner" and "2027 Student Daily and Weekly Planner" differ in one word, so the shop door took the second one for a copy of the first and only
# one of 57 planners could ever be live. With these words every one is its own product, and says why.
OWN_WORDS = {
    "everyday": ("Home Projects and Errands", "Repairs and Gift Lists"),
    "student": ("Timetables and Exam Plans", "Course Notes and Paper Plans", "Hand-In Dates and Books"),
    "teacher": ("Class Lists and Seating Plans", "Lesson Plans and Parent Talks", "Timetable and Duties"),
    "freelancer": ("Client Pages and Invoices", "Project Pages and Offers"),
    "family": ("School Timetables and Star Charts", "Pocket Money and Babysitter Sheet", "Afternoon Plan and Pets"),
    "wedding": ("Guest Lists and Tables", "Suppliers and Room Drawing"),
    "shop": ("Orders and Market Days", "Product Pages and Suppliers"),
    "job": ("Applications and Interviews", "Strong Words and Answers"),
    "nurse": ("Handover and Sleep Notes", "Swaps and Extra Hours"),
    "gradebook": ("Homework Checks", "Term Marks and Test Plans"),
    "garden": ("Sowing Diary and Beds", "Watering Plan and Harvest"),
    "pet": ("Vet Visits and Walks", "Food and Training Diary"),
    "fitness": ("Training Plans and Goals", "Strength Diary and Rest"),
    "reading": ("Book Pages and Library", "Wish List and Sentences"),
    "travel": ("Bag Lists and Trip Days", "Weekend Trips and Savings"),
    "baby": ("Feeding and Night Notes", "First Foods and Check-Ups"),
    "renovation": ("Room Pages and Offers", "Workers and Deliveries"),
    "sidejob": ("First Customers", "Order Sheets and Hours"),
    "cleaning": ("Turns and Big Jobs", "Washing Plan and Boxes"),
    "music": ("Piece Pages and Scales", "Chords and Own Melodies"),
    "language": ("Verbs and Real-Life Sentences", "Talks and Songs"),
    "exam": ("Subject and Repeat Pages", "Old Exams and Formulas"),
    "volunteer": ("Rota and Events", "Helpers and Visits"),
    "vehicle": ("Service Book and Trip Log", "Tyres and Costs"),
    "moving": ("Box Lists and Viewings", "Contracts and Room Plan"),
    "party": ("Guest Lists and Games", "Gift Ideas and Tables"),
    "farm": ("Fields and Animals", "Harvest and Egg Days"),
}
TITLE_LONGEST = 70


def shop_title(key):
    """"2027 Teacher Daily Planner with Class Lists and Seating Plans": the name on the shop page (the pack keeps title())."""
    edition, kind = split(key)
    own = OWN_WORDS[edition][{"": 0, "undated": 1, "school": 2}[kind]]
    start = f"{lead(key)} {short(key).replace(' And ', ' and ')} Daily Planner"
    whole = f"{start} with {own}"
    return whole if len(whole) <= TITLE_LONGEST else f"{start} with {own.split(' and ')[0]}"


def written(facts):
    """{'title'} for the facts of a pack that really is one of these planners (its name and its page number say so), else {}."""
    name = str(facts.get("product_name") or "")
    edition = edition_for(name) if "planner" in name.lower() else None
    return {"title": shop_title(edition)} if edition and pages_of(edition) in (facts.get("pages") or {}).values() else {}


@functools.lru_cache(maxsize=None)
def pages_of(edition):
    return page_count(edition)


def words_of(key):
    """The edition's words; the year in them follows the variant."""
    edition, kind = split(key)
    ed = EDITIONS[edition]
    if not kind:
        return ed
    from planner_2027_undated import replace
    if kind == "undated":
        return replace(replace(ed, " in 2027", ""), "2027", "the year")
    return replace(ed, "2027", "2027-28")


def year_of(key, size="A4", first_weekday=0, look=None, days=True):
    edition, kind = split(key)
    if kind == "undated":
        from planner_2027_undated import Undated
        return Undated(edition, size, first_weekday, look, days)
    return planner_2027.Year(edition, size, first_weekday, look, days, start_month=8 if kind == "school" else 1)


def edition_for(text):
    """The edition a Draft or a pack name means, or None (then the old builder makes it)."""
    line = re.sub(r"[^a-z0-9]+", " ", str(text or "").lower())
    return next((e for e in list(EDITIONS) + UNDATED + SCHOOL if re.sub(r"[^a-z0-9]+", " ", title(e).lower()) in line), None)


def own_pages(edition):
    return [(group, name) for group, name, *_ in words_of(edition)["pages"]]


def groups(edition):
    out = {}
    for group, name in own_pages(edition):
        out.setdefault(group, []).append(name)
    return out


def _page_line(name, node):
    """'Page N Client list (Sections: ...)' wants 2 or more words of the page: its headings or its columns."""
    found = []

    def walk(part):
        if isinstance(part, tuple):
            if part and part[0] in ("lines", "checks", "text") and len(part) > 1 and part[1]:
                found.append(part[1])
            elif part and part[0] == "table" and len(part) > 2:
                found.extend(part[2] if not part[1] else [part[1]])
            else:
                for item in part:
                    walk(item)
        elif isinstance(part, list):
            for item in part:
                walk(item)
    walk(node)
    words = [re.sub(r"[,()]+", " and", w).strip() for w in dict.fromkeys(found) if w][:4]
    return f"{re.sub(r'[,()]+', '', name)} (Sections: {', '.join(words or ['Notes'])})"


DAY_LINE = {"": "365 day pages with real dates, 1 January to 31 December 2027",
            "school": "366 day pages with real dates, 1 August 2027 to 31 July 2028",
            "undated": "366 day pages with day and month printed, the weekday to circle"}


def tags(key):
    edition, kind = split(key)
    own = TAGS[edition]
    if not kind:
        return list(own)
    first = {"school": ["academic year", "academic planner"], "undated": ["undated planner", "daily planner"]}[kind]
    return first + [t for t in own if "2027" not in t][:3]


def specs(module):
    """One proven spec for every edition, in the order the shop offers them."""
    out = []
    for edition in ALL:
        ed, (base, kind) = words_of(edition), split(edition)
        pages = [_page_line(name, node) for _group, name, node, *_ in ed["pages"]][:6]
        spec = module._planner(
            "dated_planner", f"{short(edition)} {WORD}" + ({"school": " Academic", "undated": " Undated"}.get(kind, "")),
            KEYS[base] + ({"school": ("academic", "2027-28"), "undated": ("undated",)}[kind] if kind else ()),
            PROBLEM[base], pages, [(lead(edition), ed["who"])], tags(edition),
            extra_inside=(DAY_LINE[kind], "53 week pages and 12 month pages",
                          f"{len(ed['pages'])} extra pages only for {ed['short_who']}"))
        spec["file"] = "PDF (A4, US Letter, A5 and Half Letter)"
        spec["count"] = page_count(edition)
        spec["say"] = f"{short(edition)} {WORD}"        # what stands in the name; the job above is the key ("... Undated")
        spec["how"] = steps(edition)
        out.append(spec)
    return out


def page_count(edition):
    return len(year_of(edition).items)


def steps(edition):
    return ["Unzip the pack and open the file in your paper size: A4, US Letter, A5 or Half Letter.",
            "Read the page Start here; it shows which pages belong to each month.",
            words_of(edition)["first_step"],
            "On paper, print one month at a time at 100 percent. On a tablet, open the PDF in an app that can write on PDF files and tap the tabs."]


HIGHLIGHTS = {     # written by hand from the real page names; test_v1_planner_2027 checks that every named page exists
    "everyday": "For home there are pages for repairs, seasonal jobs and things you lent to others. Errands have a gift list, sizes and parcels. "
                "Free time has day trips, books and films, and a brain-dump sheet takes everything that is on your mind.",
    "student": "Your courses, two timetables and all hand-in dates stand together. Every paper is planned backwards from its date, exams get a "
               "plan for the last weeks, and there is room for a reading list and for mistakes worth keeping.",
    "teacher": "You get a timetable, class lists, seating plans and pages for marks and absences. Lesson plan, test plan and a lesson for a "
               "stand-in help with preparation, and parent talks have their own notes.",
    "freelancer": "Clients have a list, a client page and follow-ups. Projects stand side by side for the whole year, offers and invoices are "
                  "written down in order, and hours by month show where your time went.",
    "family": "Important phone numbers, school timetables and a sheet for the babysitter are easy to find. Jobs at home are shared on paper, and "
              "there are pages for holidays, pets, pocket money, birthday parties and the things your children said.",
    "wedding": "Plan guests, tables, addresses and thank-you cards. Compare places and suppliers, write down payments, and use the plan of the day, "
               "the photo list and the pages for music and decoration when the date comes near.",
    "shop": "Every product can have its own sheet with material and working time. Orders, custom work and returns are written down in one place, "
            "and there are pages for the material shelf, market days, count day and the Christmas season.",
    "job": "Collect your wishes, your strengths and the places you would like to work. Follow every application, prepare for each interview, note what was said "
           "afterwards, and compare offers side by side before you decide.",
}
HIGHLIGHTS.update({key: words["more"] for key, words in MORE_WORDS.items()})


def description(edition):
    ed, (base, kind) = words_of(edition), split(edition)
    extra = f"{len(ed['pages'])} extra pages are made only for {ed['short_who']}. {HIGHLIGHTS[base]} "
    drawn = [title for _group, title, *_ in planner_drawn.EXTRA[base]]
    extra += f"There are drawings to colour or to write into, too: {', '.join(drawn[:-1])} and {drawn[-1]}. "
    if kind == "undated":
        return (f"{PROBLEM[base]} This undated planner is made for {ed['who']}. Start on any day and in any year: "
                f"every day has its own page with day and month printed, and you circle the weekday. {extra}"
                "The month pages have empty boxes for the numbers, and 53 week pages wait for your dates. Print it again next year, nothing gets old. "
                "Tabs on the side of every page are hyperlinks, and every month page has a row of numbers that leads to its days. "
                "Three filled example pages show how a month, a plan and a week can look. "
                "The A4 and A5 files start the week on Monday, the US Letter and Half Letter files on Sunday. "
                "Two paper-saving copies without day pages use little ink and have the other week start. "
                "There is room for a punch hole on both sides.")
    span = "from 1 August 2027 to 31 July 2028" if kind else "of 2027"
    return (f"{PROBLEM[base]} This planner is made for {ed['who']}. "
            f"Every day {span} has its own page, every week and every month too, and {extra}"
            "Tabs on the side of every page and every date in the calendars are hyperlinks, so a day is one tap away. "
            "Three filled example pages show how a month, a plan and a week can look. "
            "The A4 and A5 files start the week on Monday, the US Letter and Half Letter files on Sunday. "
            "Two paper-saving copies without day pages use little ink and have the other week start. "
            "There is room for a punch hole on both sides.")


def file_name(edition):
    """Whole words only: the shop reads the product name from the file name."""
    return re.sub(r"[^a-z0-9]+", "-", title(edition).lower())


def files_for(edition):
    """[(file name end, size, first weekday, look, day pages)]; the first two are the ones a buyer opens first."""
    return [("A4", "A4", 0, None, True), ("Letter", "Letter", 6, None, True), ("A5", "A5", 0, None, True), ("HalfLetter", "HalfLetter", 6, None, True),
            ("ink-saving-sunday-start-A4", "A4", 6, "ink", False), ("ink-saving-monday-start-Letter", "Letter", 0, "ink", False)]


def apply(spec, edition):
    """Give a spec the true words of its edition."""
    spec["year_edition"] = edition
    spec["listing"] = dict(spec["listing"], title=title(edition) + ", Printable PDF", description=description(edition), tags=tags(edition),
                           buyer=words_of(edition)["who"])
    spec["name"], spec["short_name"] = title(edition), file_name(edition)
    spec["instructions"] = steps(edition)
    spec["calendar_variants"] = False
    spec["pages"] = [{"title": name, "sections": [{"heading": group, "type": "lines", "count": 5}]} for group, name in own_pages(edition)]
    spec["theme"] = EDITIONS[split(edition)[0]]["theme"]
    return spec


def build(folder, spec):
    """(files, how-to steps) for product_builder."""
    edition = spec["year_edition"]
    files = []
    for end, size, first, look, days in files_for(edition):
        name = f"{spec['short_name']}-{end}.pdf"
        year_of(edition, size, first, look, days).build(os.path.join(folder, name))
        files.append(name)
    return files, steps(edition) + ["The two files with ink-saving in the name have no day pages; use them when you want a thin book."]


def two_pages(front, back, height):
    """Two real pages as one picture: the second one looks out behind the first, nothing is drawn by hand."""
    from PIL import Image, ImageFilter
    step = round(front.width * .42)
    picture = Image.new("RGBA", (front.width + step, height), (0, 0, 0, 0))
    picture.paste(back.convert("RGBA"), (step, 0))
    shade = Image.new("L", picture.size, 0)
    shade.paste(105, (0, height - front.height, front.width + 5, height))
    shade = shade.filter(ImageFilter.GaussianBlur(9))
    dark = Image.composite(Image.new("RGBA", picture.size, (20, 30, 35, 255)), picture, shade)
    dark.putalpha(picture.split()[3])                                                 # the shadow falls on the page behind only
    dark.paste(front.convert("RGBA"), (0, height - front.height))
    return dark


def small_picture(info, numbers, pdf):
    """600x600 for the shop's list: the name once, big enough to read, and three real pages below it."""
    import mockups
    from PIL import Image, ImageDraw, ImageFilter
    theme = info["theme"]
    canvas = Image.new("RGB", mockups.THUMB_SIZE, theme["bg"])
    draw, wide = ImageDraw.Draw(canvas), canvas.width
    draw.ellipse((-90, 230, wide + 90, 1000), fill=theme["accent"])
    rows, face = mockups.fit(info["name"], "bold", 50, 30, wide - 50, 3)
    y = 26
    for row in rows:
        mockups.draw_text(draw, ((wide - mockups.text_w(row, face)) / 2, y), row, face, theme["ink"])
        y += mockups._line_h(face)
    top = y + 22
    pages = [mockups.render_pdf_page(pdf, number, height) for number, height in zip(numbers, (430, 430, 480))]
    for picture, x, down in zip(pages, (18, wide - 18 - pages[1].width, (wide - pages[2].width) // 2), (34, 34, 0)):
        shade = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(shade).rectangle((x, top + down + 5, x + picture.width, top + down + picture.height), fill=95)
        canvas.paste((20, 26, 32), (0, 0), shade.filter(ImageFilter.GaussianBlur(9)))
        canvas.paste(picture.convert("RGB"), (x, top + down))
    return canvas


def pictures(folder, spec, edition):
    """The shop pictures: real pages of the A4 file, the ones a buyer wants to see. Same names as mockups.write_mockups."""
    import mockups
    pdf = os.path.join(folder, next(n for n in sorted(os.listdir(folder)) if n.endswith("-A4.pdf") and "ink-saving" not in n))
    year, info = year_of(edition), mockups.product_info(folder, spec)
    ed, kind = words_of(edition), split(edition)[1]
    own_names = own_pages(edition)
    names = [name for _group, name in own_names]
    drawn = [title for _group, title, *_ in planner_drawn.EXTRA[split(edition)[0]]]
    plain = [name for group, name in own_names[2:] if group != own_names[1][0] and name not in drawn and not re.search(r"\d", name)]

    def page(key, words, bullets, behind=None):
        number = year.at[key]
        real = lambda n, h: mockups.render_pdf_page(pdf, n, h)
        return {"number": number, "title": words, "bullets": bullets, "kind": "page",
                "picture": (lambda h: two_pages(real(number, round(h * .87)), real(year.at[behind], round(h * .87)), h)) if behind else lambda h: real(number, h)}

    week = [key for key in year.at if key.startswith("w")][1]
    if kind == "undated":
        day = page("d1-4", "A page for every day of any year", ["Day and month are printed", "You circle the weekday", "Tabs lead to every month"], week)
    elif kind:
        day = page("d2027-08-02", "A page for every day of the school year", ["Real dates, August to July", "Room for times and tasks", "Tabs lead to every month"], week)
    else:
        day = page("d2027-01-04", "A page for every day of 2027", ["Real dates, 365 day pages", "Room for times and tasks", "Tabs lead to every month"], week)
    own = page("own2", f"{len(names)} extra pages for {ed['short_who']}", [drawn[0], plain[0], drawn[1]], f"own{names.index(drawn[1]) + 1}")
    example = page("example2", "Filled examples show the way", ["A month, a plan and a week", "Clearly marked as example", "Your own pages stay empty"], "example1")
    month_key = {"": "m2027-1", "school": "m2027-8", "undated": "m2028-1"}[kind]
    key_of_day = {"": "d2027-01-04", "school": "d2027-08-02", "undated": "d1-4"}[kind]
    month = page(month_key, "Every month", ["Weeks with numbers", "Room for notes below", "Tap a day to open it"])
    info["name"] = title(edition)
    info["chips"] = [f"{len(year.items)} pages", "A4, A5, US Letter, Half Letter", {"": "Dated 2027", "school": "August 2027 to July 2028", "undated": "Start any day"}[kind], "Linked tabs"]
    info["label"] = {"": "PRINTABLE \u00b7 2027", "school": "PRINTABLE \u00b7 2027-28", "undated": "PRINTABLE \u00b7 UNDATED"}[kind]
    info["description"] = f"Days, weeks and months, with {len(names)} extra pages for {ed['short_who']}."
    info["pages"] = [month, day, own, example]
    cover = mockups.cover_image(info)
    images = {"cover.png": cover, "pinterest.png": mockups.pin_image(info), "thumbnail.png": small_picture(info, [year.at[k] for k in (key_of_day, month_key, "own2")], pdf)}
    images.update({f"preview-{n}.png": mockups.preview_image(info, p) for n, p in enumerate((day, own, example), 1)})
    for name, image in images.items():
        image.save(os.path.join(folder, name), "PNG")
    return ["cover.png", "preview-1.png", "preview-2.png", "preview-3.png", "pinterest.png", "thumbnail.png"]


def sample(path, edition, size="A4", first_weekday=0):
    """The free sample: 14 real pages, January only."""
    return planner_2027.build(path, edition, size, first_weekday, only_month=1)


# ---- one new planner a day: a Draft that waits for the owner like every other Draft ---------------------------------
SWITCH = "year_planner_drafts"          # OFF until the owner turns it on; stored with the other shop settings


def draft(edition):
    import draft_writer
    kind = split(edition)[1]
    job = f"{short(edition)} {WORD}" + ({"school": " Academic", "undated": " Undated"}.get(kind, ""))
    spec = dict(next(s for s in draft_writer.PROVEN if s["kind"] == "dated_planner" and s["job"] == job), job=f"{short(edition)} {WORD}")
    return draft_writer.compose(spec, spec["angles"][0])


def in_season(day):
    """What may be offered on a day: this year's planner until March, the school year from April, undated always."""
    return (ORDER if day <= "2027-03-31" else []) + (SCHOOL if "2027-04-01" <= day <= "2027-10-31" else []) + UNDATED


def queue(db_path=None, now=None):
    """Put the next edition into the owner's list as a waiting Draft: at most one a day, each edition once. The id or None."""
    import datetime as dt
    import json

    import draft_writer
    import gumroad_autolist as auto
    import guardrails
    import product_pipeline as pipeline
    import supply
    import workforce
    if auto.get(SWITCH, False, db_path) is not True or not pipeline._allowed(db_path):
        return None
    workforce.connect(db_path).close()
    if not supply.room_today(db_path, now, spare=0):
        return None
    now = now or dt.datetime.now(dt.timezone.utc)
    day, taken = auto.local_day(now), draft_writer.taken_titles(db_path)
    with guardrails.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS year_planner_drafts(edition TEXT PRIMARY KEY, day TEXT NOT NULL, approval_id INTEGER)")
        conn.execute("BEGIN IMMEDIATE")
        done = dict(conn.execute("SELECT edition, day FROM year_planner_drafts"))
        if day in done.values():
            return None
        edition = next((e for e in in_season(day) if e not in done and draft_writer._title_key(title(e)) not in taken), None)
        if edition is None:
            return None
        cur = conn.execute("INSERT INTO approvals(ts,kind,title,payload,status) VALUES(?,'public_draft',?,?,'pending')",
                           (now.isoformat(), f"Draft: [2027 Planners Agent] {title(edition)}", draft(edition)))
        conn.execute("INSERT INTO year_planner_drafts VALUES(?,?,?)", (edition, day, cur.lastrowid))
        conn.execute("INSERT INTO tasks(ts,kind,payload,priority) VALUES(?,'review',?,1)",
                     (now.isoformat(), json.dumps({"approval_id": cur.lastrowid, "topic": title(edition), "version_id": None})))
    return cur.lastrowid
