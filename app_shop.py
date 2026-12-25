"""app_shop.py: the offline apps in the shop (V1-J-2): true words, shop pictures, one waiting Draft a day.

Works like planner_2027_shop: app_for(title) finds the app, apply(spec, key) gives the pack its words, pictures() draws the
shop pictures from real screenshots (site_assets/apps, taken from the finished apps with the built-in example).
"""
import os
import re
from pathlib import Path

import app_shop_more
import app_specs

APPS = app_specs.APPS
SHOTS = Path(__file__).resolve().parent / "site_assets" / "apps"
WORD = "Offline App"
FORMAT = "offline_app"
# key: (lead word, job, who it is for, problem, what it does, tags, search keys, the pictures' words)
PACKS = {
    "invoice-desk": dict(
        lead="Freelancer", job="Invoice and Quote Tracker", who="freelancers and small shops who write a few invoices a month",
        problem="Quotes and invoices end up in five different documents, and nobody knows which one was paid.",
        does="Write your clients and the things you sell once. Make a quote, turn it into an invoice with one press, and print it or save it as a PDF. "
             "Numbers count up on their own, late invoices stand at the top, and the months page adds up what was paid. Discount and tax are typed by you in percent.",
        tags=["invoice template", "quote template", "freelance invoice", "offline invoice", "client tracker"], keys=("invoice", "quote", "freelancer", "client"),
        shots=[("A clean page for your client", ["Your details and theirs", "Lines, discount, tax, total", "Print or save as a PDF"]),
               ("Every quote and invoice in one list", ["Draft, sent, accepted, paid", "Late ones are marked", "Search and sort"]),
               ("What is open today", ["Invoices not paid yet", "Quotes waiting for a yes", "The next 14 days"])],
        paper=["job", "calls"]),
    "year-budget": dict(
        lead="Family", job="Budget Planner", who="families who want to see where the money went",
        problem="The bank shows a long list of lines, but not what the month really cost.",
        does="Write your groups with a plan for one month. Open the CSV file of your bank or type lines by hand, and see plan and reality side by side. "
             "You check the first lines before they are taken over, lines that are here already are left out, and the app learns which shop belongs to which group. The year page shows all twelve months.",
        tags=["budget planner", "household budget", "bank csv budget", "offline budget", "monthly budget"], keys=("budget", "household", "bank", "year"),
        shots=[("Plan and reality, month by month", ["What came in, what went out", "A bar for every group", "What is left this month"]),
               ("The whole year on one page", ["Twelve months, all groups", "A sum for every line", "Print it for the kitchen table"]),
               ("Every line in one list", ["Open the CSV file of your bank", "Or type lines by hand", "Search and sort"])],
        paper=["groups", "bills"]),
    "week-board": dict(
        lead="Busy Family", job="Week and Habit Planner", who="families and busy adults who plan their week in one look",
        problem="Tasks are on three lists and the good habit is forgotten by Wednesday.",
        does="Write a task under a day and move it with one press when life happens. Tick your habits on a month page that counts the days in a row, "
             "and give every habit a small version for a bad day. Today shows what is late, what is now and what comes next.",
        tags=["weekly planner", "habit tracker", "task board", "offline planner", "to do list"], keys=("week", "habit", "task", "weekly"),
        shots=[("Seven days in one look", ["Type a task under its day", "Move it with one press", "A place for no day yet"]),
               ("Habits with days in a row", ["One tick a day", "Your goal for the week", "A small version for bad days"]),
               ("All tasks in one list", ["Home, work, family, me", "Late ones are marked", "Search and sort"])],
        paper=["week", "habits"]),
    "order-desk": dict(
        lead="Craft Seller", job="Order Tracker", who="craft sellers who make things by hand",
        problem="Orders come from the shop, the market and messages, and one of them is always nearly forgotten.",
        does="Write every order once and move it over the board: new, making, packed, sent, done. The going-out page shows what must leave this week, "
             "the material list tells you what runs low, and the months page shows sales and what is left after material and postage.",
        tags=["order tracker", "handmade business", "craft order form", "small business", "material inventory"], keys=("order", "maker", "handmade", "craft"),
        shots=[("Every order on one board", ["New, making, packed, sent", "Late parcels are marked", "Wishes stand on the card"]),
               ("What must go out this week", ["Late parcels first", "Then the next seven days", "Open orders and their value"]),
               ("All orders in one list", ["Price, status, paid or not", "Parcel number and address", "Search and sort"])],
        paper=["order", "stock"]),
    "job-board": dict(
        lead="Job Seeker", job="Application Tracker", who="job seekers who send more than a few applications",
        problem="After ten applications nobody remembers which company asked for what, and when to call.",
        does="Put every advert on the board, move it when something happens, and write the next step with a date. Next steps shows what is due today and in the next ten days. "
             "Your best answers to interview questions have their own page, and the months page counts your applications.",
        tags=["job search tracker", "application tracker", "interview prep", "job hunt planner", "career planner"], keys=("job", "application", "interview", "career"),
        shots=[("Your job search on one board", ["Interesting, applied, interview", "The next step on every card", "Move a card with one press"]),
               ("What to do next", ["Today and the next ten days", "Applications this month", "Nothing is forgotten"]),
               ("Your answers, ready to read", ["One question, four sentences", "Read them before the talk", "Search them in a second"])],
        paper=["advert", "talk"]),
    "study-plan": dict(
        lead="Student", job="Exam Study Planner", who="students with more than one exam",
        problem="The exam dates are known, but nobody knows what to learn on Tuesday.",
        does="Write your exams and the topics with their minutes. The plan spreads the topics over the days before each exam, looks at how many minutes you have on each weekday, "
             "and makes itself new when a day goes wrong. Topics you have done come back for a short repeat.",
        tags=["study planner", "exam planner", "revision timetable", "student planner", "study schedule"], keys=("study", "exam", "student", "revision"),
        shots=[("A plan for every day until the exam", ["Topics spread over your days", "Your minutes for each weekday", "Short repeats of old topics"]),
               ("All topics with their minutes", ["Which exam, how hard", "Tick what is done", "Search and sort"]),
               ("Every exam with date and room", ["More than one exam", "What to bring along", "The plan follows the dates"])],
        paper=["topics", "mistakes"]),
}
PACKS.update(app_shop_more.PACKS)
ORDER = ["invoice-desk", "year-budget", "study-plan", "week-board", "job-board", "order-desk", *app_shop_more.PACKS]
COMMON = ("It is one file that opens in the web browser of your computer. There is no account, no subscription and no internet needed, and your entries stay in your browser. "
          "Save everything as a backup file whenever you like and open it again on another computer. "
          "An example with invented names shows how it looks when it is filled, and one press takes it away. "
          "A short printable guide in A4 and US Letter shows how to start and has two sheets to fill in by hand. "
          "It is made for a computer with a current browser; a phone can show the pages, but does not always keep what you type into a file.")


def title(key):
    return f"{PACKS[key]['lead']} {PACKS[key]['job']} {WORD}"


def file_name(key):
    return re.sub(r"[^a-z0-9]+", "-", title(key).lower())


def app_for(text):
    """The app a Draft or a pack name means, or None."""
    line = re.sub(r"[^a-z0-9]+", " ", str(text or "").lower())
    return next((key for key in PACKS if title(key).lower() in line), None)


def screens(key):
    return [page["title"] for page in APPS[key]["pages"]]


def description(key):
    pack = PACKS[key]
    return f"{pack['problem']} This app is made for {pack['who']}. {pack['does']} {COMMON}"


def steps(key):
    return ["Unzip the pack and put the HTML file in a folder where it can stay.",
            "Open it with a double click; it opens in your web browser, also without internet.",
            "Press Show me an example, look around, then take the example away and write your own entries.",
            "Press Save a backup once a week and keep the backup file in a safe place."]


def specs(module):
    """One proven spec for every app."""
    out = []
    for key in ORDER:
        pack = PACKS[key]
        spec = module._planner(FORMAT, pack["job"], pack["keys"], pack["problem"], [f"{name} (Sections: {name}, print)" for name in screens(key)],
                               [(pack["lead"], pack["who"])], list(pack["tags"]))
        spec.update(word=WORD, file="HTML (opens in a web browser) and PDF (A4 and US Letter)", unit="pages in the guide", count=8, orientation="Screen and portrait", how=steps(key))
        out.append(spec)
    return out


def apply(spec, key):
    """Give a spec the true words of its app."""
    spec["app"] = key
    spec["listing"] = dict(spec["listing"], title=title(key), description=description(key), tags=list(PACKS[key]["tags"]), buyer=PACKS[key]["who"])
    spec["name"] = spec["title"] = title(key)
    spec["short_name"] = file_name(key)
    spec["instructions"] = steps(key)
    return spec


def shot(key, number):
    return SHOTS / f"{key}-{number}.jpg"


def _framed(path):
    """A screenshot in a plain browser frame."""
    from PIL import Image, ImageDraw
    picture = Image.open(path).convert("RGB")
    w, h = picture.size
    frame = Image.new("RGB", (w + 8, h + 40), "#c9ced6")
    frame.paste(picture, (4, 36))
    draw = ImageDraw.Draw(frame)
    for n in range(3):
        draw.ellipse([14 + 22 * n, 12, 26 + 22 * n, 24], fill="#8d95a1")
    return frame


def _canvas(key, size):
    from PIL import Image
    dark = APPS[key]["accent"].lstrip("#")
    red, green, blue = (int(dark[i:i + 2], 16) for i in (0, 2, 4))
    soft = tuple(int(c + (255 - c) * .88) for c in (red, green, blue))
    return Image.new("RGB", size, soft), (red, green, blue)


def _words(draw, x, y, width, label, head, lines, color, big):
    import mockups
    ink = (28, 32, 40)
    mockups.draw_text(draw, (x, y), label, mockups.font("semibold", 20), color, 3)
    y += 44
    rows, face = mockups.fit(head, "bold", big, 30, width, 4)
    for row in rows:
        mockups.draw_text(draw, (x, y), row, face, ink)
        y += mockups._line_h(face)
    y += 20
    for text in lines:
        rows, face = mockups.fit(text, "regular", 25, 18, width - 24, 2)
        draw.ellipse([x + 2, y + 11, x + 10, y + 19], fill=color)
        for row in rows:
            mockups.draw_text(draw, (x + 24, y), row, face, ink)
            y += mockups._line_h(face)
        y += 12
    return y


def _picture(key, size, number, label, head, lines, wide=True):
    from PIL import Image, ImageDraw
    canvas, color = _canvas(key, size)
    draw, frame = ImageDraw.Draw(canvas), _framed(shot(key, number))
    w, h = size
    if wide:                                            # words left, the screen right
        room = int(w * .62)
        frame = frame.resize((room, round(frame.height * room / frame.width)), Image.LANCZOS)
        canvas.paste(frame, (w - room - 36, (h - frame.height) // 2))
        _words(draw, 44, max(40, h // 2 - 190), w - room - 104, label, head, lines, color, 46)
    else:                                               # words on top, two screens below
        end = _words(draw, 70, 80, w - 140, label, head, lines, color, 74)
        for n in (number, number % 3 + 1):
            part = _framed(shot(key, n))
            part = part.resize((w - 140, round(part.height * (w - 140) / part.width)), Image.LANCZOS)
            canvas.paste(part, (70, end + 30))
            end += part.height + 34
    return canvas


def pictures(folder, key):
    """cover, three previews, pin and thumbnail from the real screenshots; the same names as mockups.write_mockups."""
    import mockups
    pack = PACKS[key]
    head = APPS[key]["title"]
    chips = ["Works without internet", "No account, no subscription", "One file for your browser"]
    images = {"cover.png": _picture(key, mockups.COVER_SIZE, 1, "OFFLINE APP", head, chips),
              "pinterest.png": _picture(key, mockups.PIN_SIZE, 1, "OFFLINE APP", head, chips, wide=False)}
    for number, (words, lines) in enumerate(pack["shots"], 1):
        images[f"preview-{number}.png"] = _picture(key, mockups.PREVIEW_SIZE, number, f"SCREEN {number} OF 3", words, lines)
    canvas, _color = _canvas(key, (600, 600))
    from PIL import ImageDraw
    frame = _framed(shot(key, 1))
    frame = frame.resize((760, round(frame.height * 760 / frame.width)))
    canvas.paste(frame, (40, 210))
    draw, y = ImageDraw.Draw(canvas), 34
    rows, face = mockups.fit(head, "bold", 60, 34, 520, 2)
    for row in rows:
        mockups.draw_text(draw, (40, y), row, face, (28, 32, 40))
        y += mockups._line_h(face)
    images["thumbnail.png"] = canvas
    for name, image in images.items():
        image.convert("RGB").save(os.path.join(folder, name), "PNG", optimize=True)
    return ["cover.png", "preview-1.png", "preview-2.png", "preview-3.png", "pinterest.png", "thumbnail.png"]


# ---- one new app a day: a Draft that waits for the owner like every other Draft ---------------------------------
SWITCH = "offline_app_drafts"           # OFF until the owner turns it on; stored with the other shop settings


def draft(key):
    import draft_writer
    spec = next(s for s in draft_writer.PROVEN if s["kind"] == FORMAT and s["job"] == PACKS[key]["job"])
    text = draft_writer.compose(spec, spec["angles"][0])
    return re.sub(r"(?ms)^LISTING DESCRIPTION:.*?(?=^SEARCH TAGS:)", lambda _m: f"LISTING DESCRIPTION: {description(key)}\n", text)


def queue(db_path=None, now=None):
    """Put the next app into the owner's list as a waiting Draft: at most one a day, each app once. The id or None."""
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
        conn.execute("CREATE TABLE IF NOT EXISTS offline_app_drafts(app TEXT PRIMARY KEY, day TEXT NOT NULL, approval_id INTEGER)")
        conn.execute("BEGIN IMMEDIATE")
        done = dict(conn.execute("SELECT app, day FROM offline_app_drafts"))
        if day in done.values():
            return None
        key = next((k for k in ORDER if k not in done and draft_writer._title_key(title(k)) not in taken), None)
        if key is None:
            return None
        cur = conn.execute("INSERT INTO approvals(ts,kind,title,payload,status) VALUES(?,'public_draft',?,?,'pending')",
                           (now.isoformat(), f"Draft: [Offline App Agent] {title(key)}", draft(key)))
        conn.execute("INSERT INTO offline_app_drafts VALUES(?,?,?)", (key, day, cur.lastrowid))
        conn.execute("INSERT INTO tasks(ts,kind,payload,priority) VALUES(?,'review',?,1)",
                     (now.isoformat(), json.dumps({"approval_id": cur.lastrowid, "topic": title(key), "version_id": None})))
    return cur.lastrowid
