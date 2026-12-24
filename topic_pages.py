"""Topic pages of the public site: /budget/ /debt-payoff/ /job-search/ /small-business/ /students/ /planners-2027/,
and /guides/. Each topic has its own text (300-500 words), then the free tools, free pages, packs and guides that
really belong to it. A topic with less than MIN_THINGS real things is not made: a thin page helps nobody.
"""
import re
from pathlib import Path

import site_extras as sx

MIN_THINGS = 3
MIN_WORDS, MAX_WORDS = 300, 500

PAGES = {
    "budget": dict(
        title="Budget Templates, Free Calculators and Printables",
        desc="Plan a month of money on one page: free budget tools, printable sheets and spreadsheets, with a simple way to begin.",
        intro="A budget is a plan for money you already have or expect. It does not have to be clever. It has to be short enough that you look at it again next week.",
        parts=(("Start with one normal month",
                "Take the bank list of last month and sort every line into three groups: bills that stay the same, spending that changes, and money put aside. "
                "Do not try to improve anything yet. Most people are surprised by one or two groups, and those are the only ones worth changing first.",
                "Then write the same groups for the coming month. Use the lowest income of the last few months if your pay changes. A plan that works in a weak month also works in a good one."),
               ("Make room for the bills that come once a year",
                "Insurance, school costs, gifts and repairs break many budgets because they are not in a normal month. Write them in a list with the month they are due, "
                "divide each by the months that are left, and set that part aside. The sinking fund calculator on this page does the sum for a whole list."),
               ("Check it for five minutes a week",
                "A weekly look is easier than a long evening at the end of the month. Write the real numbers next to the plan. If one group is already used up, "
                "decide where the rest comes from while there is still time to choose.",
                "After two or three months the plan gets quieter: the fixed part no longer changes, and only a few lines need attention."),
               ("Paper or spreadsheet?",
                "Paper is good for starting and for a shared kitchen wall. A spreadsheet is better when you want totals by themselves, several months side by side, or a list "
                "with many lines. You can begin with a free page here and move on when it gets too small. The files do not connect to a bank, and nothing here is financial advice."))),
    "debt-payoff": dict(
        title="Debt Payoff: Free Calculator, Chart and Trackers",
        desc="List every debt, compare two payoff orders and colour your progress: a free calculator, a printable chart and tracker files.",
        intro="Paying off debt is mostly a question of order and patience. A clear list helps with both, because it turns a worry into a few lines with numbers.",
        parts=(("Write one honest list",
                "For each debt write the name, the balance, the yearly rate and the smallest payment you must make. Take the numbers from the last statement, not from memory. "
                "Keep the list in one place and give it a date, so that you can compare it later.",
                "If you are behind with a payment, talk to the lender early. A list like this makes that call shorter, because every number is in front of you."),
               ("Choose an order and stay with it",
                "There are two common ways. In the first you pay the smallest debt first and move its payment to the next one when it is gone. You see a result early. "
                "In the second you pay the highest rate first, which normally costs less interest in total. Both keep the smallest payment on every other debt.",
                "The calculator on this page runs both orders with your own numbers and shows the months and the interest side by side. The difference is sometimes large and "
                "sometimes very small. When it is small, take the order you are more likely to keep."),
               ("Make progress visible",
                "A long payoff has quiet months in which nothing seems to happen. A chart with twenty steps helps, because each step is only a small part of the balance. "
                "Hang it where you see it, and colour a step when the statement shows it, not when the payment leaves your account."),
               ("When the plan changes",
                "A repair or a weak month is not the end of a plan. Pay the smallest amounts, write down what happened and go on with the same order next month. "
                "If the rate or a payment changes, run the calculator again. The tools here only do sums. They do not promise a date and are not financial advice."))),
    "job-search": dict(
        title="Job Search: Resume Check, Tracker and Templates",
        desc="Keep every application in one list, compare your resume with the job ad and prepare for the interview, with free tools and pages.",
        intro="A job search is many small tasks with long pauses between them. The work gets easier when nothing depends on your memory.",
        parts=(("Read the ad like a list",
                "Before you change your resume, mark the words in the ad that describe real tasks: the tools, the kind of work, the people you would work with. "
                "The resume keyword match on this page does this for you and shows which of those words are not in your resume yet.",
                "Add a word only when it is true for you, and best together with an example. “Planned the monthly stock count for two stores” says more than the word “planning” alone."),
               ("Keep the layout plain",
                "Many companies read a resume with software first. One column, normal headings such as Experience and Education, and a common file type are easy for software and for people. "
                "Text inside pictures or boxes can get lost. No layout can promise an interview, but a plain one takes away a reason to be missed."),
               ("Write every application down",
                "Use one line for each: date, company, role, where you saw it, and the day you want to follow up. Save a copy of the ad as well, because it is often taken down "
                "before the first call. When the phone rings you know at once which role it is about.",
                "Once a week go through the open lines. Send the follow-ups that are due and close the ones that ended."),
               ("Prepare three short stories",
                "Most interview questions ask about the same few things: a problem you solved, a time something went wrong, and how you work with others. "
                "Prepare one real story for each, with what you did and what came out of it. Add two questions of your own about the daily work. "
                "Then you can listen in the interview instead of searching for words."))),
    "small-business": dict(
        title="Small Business Templates, Invoice Tools and Trackers",
        desc="Free invoice and hourly rate tools and simple spreadsheets for freelancers and small shops: orders, clients, stock and costs.",
        intro="Running a small business alone or with a few people means that the office work happens in the gaps. Short lists that are always up to date are worth more than a big system nobody opens.",
        parts=(("Know what an hour has to bring in",
                "An hourly rate has to pay for more than the hour itself. There are costs, free weeks, and all the time that no client pays for: offers, emails, bookkeeping. "
                "The hourly rate tool begins with the income you need and works back to a rate for the hours you can really bill.",
                "See the result as a lowest line, not as a price list. What you ask for also depends on the work, the client and your market."),
               ("Send the invoice on the day the work is done",
                "The payment time starts with the invoice, so a late invoice is a late payment. Write the due date as a full date and not only as a number of days. "
                "The due date tool gives you the day, moves it off a weekend if you like, and writes three friendly reminder texts.",
                "Late fees depend on your contract and on the law where you are. Agree on them before the work begins. The late fee tool only does the sum."),
               ("One line for each order",
                "Whether you sell cakes or design work, the same columns help: date, client, what was ordered, price, paid or open, and the next step. "
                "Fill in the line when the order comes in. At the end of the month the list already shows what is open and which work brought in the most."),
               ("Count stock before it runs out",
                "Write a smallest amount next to every item you use often. When the count reaches that number, it goes on the shopping list. "
                "Ten minutes on a fixed day are enough for a small shop. These files are for your own records; for tax and legal questions ask someone who knows the rules where you live."))),
    "students": dict(
        title="Student Planners: Study Timetable and Free Tools",
        desc="Plan a study week that you can keep: free study hours planner, timetable maker, printable pages and trackers for students.",
        intro="Most study plans fail because they are too full. A good one starts with the time you really have and leaves some of it empty.",
        parts=(("Count backwards from the exam",
                "Write the topics of the exam in a list and guess the hours for each. The guess can be rough. Then count the days that are left and take away the days on which "
                "you cannot study. The study hours planner on this page turns this into a number for each study day.",
                "If the number is too high, you have learned it early. You can start sooner, cut a topic down to the main points, or ask the teacher what matters most."),
               ("Put fixed things in first",
                "Lessons, work, sport and travel are already decided. Put them in the timetable first and look at what is left. Two or three study blocks a day are plenty for "
                "most weeks. Give each block one subject and one topic, so that you do not spend its first ten minutes choosing.",
                "Change the subject between blocks. The timetable maker spreads your subjects evenly over the week, and you can move them around afterwards."),
               ("Test yourself more than you read",
                "Reading a chapter again feels easy, because the text is right there. Closing the book and writing down what you remember is harder, and it shows what is missing. "
                "Use a part of every block for questions, old exams or explaining the topic aloud."),
               ("Keep track of the rest of student life",
                "Deadlines, books to give back and money for the month need a place too. One list for deadlines and one for costs is enough. Look at both on the same day each week, "
                "for example on Sunday evening, when you plan the next timetable. A plan is only a tool and does not promise a grade. If a week goes wrong, start a new page."))),
    "planners-2027": dict(
        title="2027 Planners, Calendars and Habit Trackers",
        desc="Set up 2027 in an hour: a free calendar maker, one-page printables for weeks, goals and habits, and dated planners.",
        intro="A new year is a good reason for a fresh page, but a planner is only useful in the weeks after January. Choose a small set of pages and use them often.",
        parts=(("Set up the year in one hour",
                "Print the year on one page and mark what is already fixed: birthdays, school breaks, renewals, trips. 2027 starts on a Friday, so the first full week begins on "
                "Monday, 4 January. After that write down one to three things you want to finish by the summer.",
                "Stop there. The details of August do not have to be decided in January."),
               ("Plan by the week, not by the hour",
                "A plan by the hour breaks with the first phone call. A week has more room. Choose three things that count, give each of them a day, and leave at least one evening empty. "
                "The one-page week planner has a box for everything that can wait until later, which helps to keep the days short."),
               ("Begin with two habits",
                "A grid with twelve lines invites you to fill all of them. Start with two. Choose habits you can answer with yes or no, and join them to something you already do, "
                "such as stretching while the coffee runs. When they no longer need attention, add the next one.",
                "Empty boxes will happen. They show which weeks were hard, and that is useful to know when you plan the next month."),
               ("Dated or undated?",
                "A dated planner is ready to use and easy to look back at, but skipped weeks stay empty. Undated pages can be printed whenever you need them. Many people use both: a dated "
                "calendar for appointments and loose pages for weeks, goals and habits. A4 and US Letter pages also fit into a simple ring binder, so you can take out what you no longer need."))),
}


def own_words(slug):
    page = PAGES[slug]
    text = " ".join([page["intro"]] + [" ".join(part) for part in page["parts"]])
    return len(re.findall(r"[A-Za-z0-9’'-]+", text))


def _things(ctx, slug):
    """(tools, printables, packs, guides) that belong to the topic."""
    items = [i for i in ctx["items"] if i["topic"] == slug]
    packs = [m for m in ctx["models"] if sx.model_topic(m) == slug]
    guides = [g for g in sx.guides(ctx) if sx.topic_of(g[1]) == slug]
    return ([i for i in items if i["kind"] == "tool"], [i for i in items if i["kind"] in ("kit", "printable") or (i["kind"] == "calendar" and i["slug"] in ("year", "next-year"))], packs, guides)


def _tiles(items):
    return sx.tiles([(i["link"], i["title"].split(":")[0], i["line"], i["picture"]) for i in items])


def topic_page(ctx, slug):
    """The page, or None when there is too little to show."""
    page, base = PAGES[slug], ctx["base"]
    tools, printables, packs, guides = _things(ctx, slug)
    if len(tools) + len(printables) + len(packs) < MIN_THINGS or not (tools or printables):
        return None
    name, url = sx.TOPICS[slug][0], f"{base}/{slug}/"
    parts = page["parts"]

    def text(rows):
        return "".join("<h2>" + sx.e(r[0]) + "</h2>" + "".join("<p>" + sx.e(p) + "</p>" for p in r[1:]) for r in rows)
    body = "<p>" + sx.e(page["intro"]) + "</p>"
    if tools or printables:
        body += "<h2>Free to use</h2>" + _tiles(tools + printables).replace("<h2>", "<h3>").replace("</h2>", "</h3>")
    body += '<section class="about-tool">' + text(parts[:2]) + "</section>"
    if packs:
        body += ('<h2>Packs for this</h2><section class="cards tiles">' + "".join(
            '<article><a href="' + sx.e(m["url"]) + '"><img src="' + sx.e(m["url"] + "cover.png") + '" width="640" height="360" loading="lazy" alt="'
            + sx.e(m["title"] + " cover") + '"><h3>' + sx.e(m["title"]) + "</h3></a><p>" + sx.e(sx.file_line(m)) + '</p><p><a class="button" rel="noopener" href="'
            + sx.e(sx.shop_link(m, "topic", slug)) + '">See the full pack</a></p></article>' for m in packs[:8]) + "</section>")
    body += '<section class="about-tool">' + text(parts[2:]) + "</section>"
    if guides:
        body += "<h2>Guides</h2><ul>" + "".join('<li><a href="' + sx.e(u) + '">' + sx.e(t) + "</a></li>" for u, t in guides[:12]) + "</ul>"
    links = [i["link"] for i in tools + printables] + [m["url"] for m in packs[:8]]
    schema = {"@context": "https://schema.org", "@type": "CollectionPage", "name": page["title"], "url": url, "description": page["desc"],
              "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": n, "url": u} for n, u in enumerate(links, 1)]}}
    image = sx.copy_asset(ctx, f"share/topic-{slug}.jpg", f"{slug}/share.jpg")
    sx.write_page(ctx, slug, page["title"], page["desc"], body, [(name, url)], image, (schema,))
    ctx["items"].append(dict(kind="topic", slug=slug, title=page["title"], line=page["intro"].split(". ")[0].rstrip(".") + ".", topic=slug,
                             picture=image, link=url))
    return url


def guides_page(ctx):
    """/guides/: every guide and article that is online, sorted by topic."""
    guides = sx.guides(ctx)
    if len(guides) < MIN_THINGS or "guides" in ctx["skip"]:
        return None
    base, groups = ctx["base"], {}
    for url, title in guides:
        groups.setdefault(sx.topic_of(title), []).append((url, title))
    body = "<p>Short guides about money, work, study and planning. Each one can be read in a few minutes.</p>"
    for slug in list(sx.TOPICS) + [""]:
        if groups.get(slug):
            head = sx.TOPICS[slug][0] if slug else "More guides"
            body += "<h2>" + sx.e(head) + "</h2><ul>" + "".join(
                '<li><a href="' + sx.e(u) + '">' + sx.e(t) + "</a></li>" for u, t in sorted(groups[slug], key=lambda g: g[1])) + "</ul>"
    url = f"{base}/guides/"
    schema = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": t, "url": u} for n, (u, t) in enumerate(guides, 1)]}
    return sx.write_page(ctx, "guides", "Guides for Money, Work, Study and Planning",
                         "Short, practical guides about budgets, debt, job search, small business, study and planning, sorted by topic.",
                         body, [("Guides", url)], sx.copy_asset(ctx, "share/guides.jpg", "guides/share.jpg"), (schema,))


def build_pages(ctx):
    urls = [topic_page(ctx, slug) for slug in PAGES if slug not in ctx["skip"]]
    return [u for u in urls + [guides_page(ctx)] if u]
