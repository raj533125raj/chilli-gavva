"""deep_social.py — the social-media toolkit that pack 57 really is (T2-D-2).

30-day content calendar (workbook + PDF), 60 caption frames, 50 opening lines, hashtag worksheet, planning pages and a
results log. No platform names, no promise of reach or followers.
"""
import os

from docx_writer import LOOKS, Doc, plain_sheet_names, steady_zip

# day: (goal, post idea, form, frame group)
DAYS = [
    ("Introduce", "Who you are and whom you help, in three sentences", "Photo", "Story"),
    ("Teach", "The first step of something you do every day", "Picture row", "How-to"),
    ("Talk", "Ask which of two options people prefer", "Photo", "Question"),
    ("Show", "Your desk, table or workshop this morning", "Short video", "Behind the scenes"),
    ("Teach", "A mistake beginners make and the fix", "Picture row", "Mistake"),
    ("Prove", "Before and after of one piece of work", "Two photos", "Result"),
    ("Rest", "A quiet picture and one line about your week", "Photo", "Story"),
    ("Teach", "Three tools you use and what for", "Picture row", "List"),
    ("Talk", "Answer a question you hear often", "Short video", "Question"),
    ("Introduce", "Why you started, with an old photo", "Photo", "Story"),
    ("Offer", "One thing you sell and the person it suits", "Photo", "Offer"),
    ("Show", "How a piece of work grows, in five pictures", "Picture row", "Behind the scenes"),
    ("Teach", "A checklist people can save", "Text picture", "List"),
    ("Rest", "Thank three people or places you like", "Photo", "Story"),
    ("Prove", "Words of a customer, with permission", "Text picture", "Result"),
    ("Teach", "Explain one word of your trade simply", "Short video", "How-to"),
    ("Talk", "Let people finish a sentence", "Text picture", "Question"),
    ("Show", "What you pack, prepare or clean before work", "Short video", "Behind the scenes"),
    ("Teach", "Cheap and good ways to begin", "Picture row", "List"),
    ("Introduce", "A belief about your work that you changed", "Photo", "Opinion"),
    ("Rest", "Something from outside work that gives you energy", "Photo", "Story"),
    ("Teach", "Do this, not that: two pictures side by side", "Two photos", "Mistake"),
    ("Offer", "Answer the three questions people ask before buying", "Picture row", "Offer"),
    ("Talk", "Ask what people want to learn next", "Photo", "Question"),
    ("Show", "One hour of work in thirty seconds", "Short video", "Behind the scenes"),
    ("Teach", "Your best tip of the month again, in a new form", "Text picture", "How-to"),
    ("Prove", "A number you are proud of and how it came about", "Photo", "Result"),
    ("Rest", "A look back in four small pictures", "Picture row", "Story"),
    ("Offer", "An invitation: visit, write, book or download", "Photo", "Offer"),
    ("Talk", "Ask for the favourite post of the month", "Photo", "Question"),
]

FRAMES = {
    "Story": ["[Number] years ago I [did this]. Today I [do that]. What changed: [one thing].",
              "This picture shows [scene]. What you cannot see: [detail].",
              "I nearly gave up on [thing] when [event]. Then [turn].",
              "Nobody told me that [truth about your work]. Now I tell you.",
              "The best advice I ever got came from [person]: [sentence].",
              "Today was [feeling] because [reason]. Tomorrow I will [plan]."],
    "How-to": ["How to [result] in [number] steps: 1. [step] 2. [step] 3. [step]",
               "If you want [result], begin with [first step]. Everything else can wait.",
               "You need: [thing], [thing] and [time]. Then: [steps].",
               "The easy way to [task]: [one sentence]. Save this for later.",
               "I do this every [day]: [routine]. It keeps [thing] in order.",
               "[Word of your trade] means: [plain words]. Example: [example]."],
    "Question": ["[Option A] or [option B]? I say [choice] because [reason]. And you?",
                 "What is the hardest part of [task] for you?",
                 "Finish the sentence: [beginning of a sentence] ...",
                 "People often ask me: [question] My answer: [short answer].",
                 "Which of these would you try first? 1. [a] 2. [b] 3. [c]",
                 "Tell me one thing about [topic] that you wish were easier."],
    "Behind the scenes": ["Before [result] comes this: [preparation].",
                          "[Time] in the [place]: [what is happening].",
                          "Three things that are always on my table: [a], [b], [c].",
                          "This step takes [time] and nobody sees it: [step].",
                          "Today I am working on [project]. First problem: [problem].",
                          "From [raw material] to [result]. Swipe to follow."],
    "Mistake": ["I made this mistake too: [mistake]. Now I [better way].",
                "If your [thing] looks like this, check [cause] first.",
                "Not [wrong way]. Better: [right way]. The reason: [reason].",
                "[Number] signs that [problem]: [a], [b], [c].",
                "Stop [habit] for a week and look at [effect].",
                "Many people think [belief]. In my work I see [fact]."],
    "List": ["[Number] things I would buy again for [purpose]: [list].",
             "My checklist for [event]: [a], [b], [c], [d]. Save it.",
             "Small budget? Begin with [a]. Add [b] later. Skip [c].",
             "Three questions before you [decision]: [a]? [b]? [c]?",
             "What I check before [step]: [list].",
             "Good, better, best: [a], [b], [c]. It depends on [point]."],
    "Result": ["Before: [state]. After: [state]. In between: [work].",
               "[Name, with permission] wanted [goal]. We did [work]. Now: [result].",
               "In the words of a customer: \"[quote]\"",
               "[Number] [things] finished this month. My favourite: [one].",
               "It took [number] tries. Number [last] works: [reason].",
               "What I would do differently next time: [point]."],
    "Offer": ["New: [product]. For people who [need]. More: [where].",
              "[Product] is right for you if [a] or [b]. It is not for you if [c].",
              "You asked, here it is: [product]. Inside: [three parts].",
              "Three questions about [product]: [a] [b] [c]. Ask me the fourth.",
              "I have [number] places free in [month]. Write to me if [need].",
              "How it works: 1. [step] 2. [step] 3. [step]. Questions? I answer today."],
    "Opinion": ["An opinion that not everybody shares: [opinion]. My reason: [reason].",
                "I used to believe [old view]. Then I [experience].",
                "[Trend] is everywhere. I use it when [case], not when [case].",
                "Good [work] is not about [thing]. It is about [thing].",
                "I say no to [thing], because [reason].",
                "If I had only one hour for [task], I would [choice]."],
    "Season": ["[Month] means: [typical task]. My tip: [tip].",
               "Only [number] weeks until [date]. Begin now with [step].",
               "What I leave behind this year: [thing]. What I take along: [thing].",
               "Rainy day? Good time for [task].",
               "The first [thing] of the season. How to notice it: [sign].",
               "Thank you for [period]. The best moment: [moment]."],
}

OPENERS = {
    "Curious": ["You can see the mistake in this picture. Can you find it?", "This took five minutes. The idea took five years.",
                "I had to redo this three times.", "Nobody asks me about this part.", "Look at the left corner first.",
                "This is what my work looks like at 6 in the morning.", "The cheapest thing in this picture is the most important.",
                "I kept this for myself until today.", "It looks finished. It is not.", "Here is what was in the box."],
    "Useful": ["Save this before you need it.", "Do this before you buy anything.", "Three minutes now, one hour less on Friday.",
               "You already have everything for this at home.", "Begin with the last step.", "One list, four points, no excuses.",
               "If you only change one thing, change this.", "This works on small budgets too.", "The short version: do less, but daily.",
               "Read this once, use it all year."],
    "Honest": ["I was wrong about this.", "This did not work. Here is why.", "I am still learning this part.", "My first try was terrible.",
               "I charge for this, and here is what you get.", "Not everyone needs this.", "I do not have an answer yet.",
               "It was a slow week, and that is fine.", "This is the boring part. It matters most.", "I said no to a job today."],
    "Question": ["Which one would you choose?", "What do you do first in the morning?", "Has this ever happened to you?",
                 "How long would you wait?", "Would you throw this away?", "Who taught you your trade?",
                 "What would you ask an expert?", "Tidy desk or creative chaos?", "What is on your list today?", "Is it just me?"],
    "Direct": ["For everyone who starts on Monday.", "Dear beginners, this one is for you.", "If you work alone, read on.",
               "You asked for it.", "This is for people with little time.", "Write this on a note and put it on the wall.",
               "Send this to a friend who needs it.", "New here? Start with this post.", "Come with me for one minute.",
               "Before the week ends, try this."],
}

EXAMPLE_ROW = ["1", "Mon 4 Jan", "Introduce", "Who I am: baker, 12 years, wedding cakes", "Photo", "ready"]


def problems():
    out = []
    if len(DAYS) != 30 or len({idea for _g, idea, _f, _r in DAYS}) != 30:
        out.append("30 different days")
    if sum(map(len, FRAMES.values())) != 60 or len({f for v in FRAMES.values() for f in v}) != 60:
        out.append("60 different frames")
    if sum(map(len, OPENERS.values())) != 50 or len({f for v in OPENERS.values() for f in v}) != 50:
        out.append("50 different openers")
    return out


def workbook(path, spec):
    """Start Here, Content Calendar (30 filled ideas), Caption Frames, Opening Lines, Hashtags, Results, Summary."""
    import money_sheets as ms
    wb = ms.Workbook(spec["name"], locale=spec.get("locale", "us"))
    put = wb.put

    def sheet(name, columns, rows=()):
        made = wb.add_sheet(name, widths=[w for _n, w in columns], freeze=True)
        for i, (label, _w) in enumerate(columns):
            put(made, 1, i, label, ms.S_HEADER)
        for r, row in enumerate(rows, 2):
            for i, value in enumerate(row):
                if value != "":
                    put(made, r, i, value, ms.S_WRAP)
        return made

    start = wb.add_sheet("Start Here", widths=[100], freeze=True)
    put(start, 1, 0, "Social media toolkit: start here", ms.S_TITLE)
    for r, line in enumerate([
            "1. Content Calendar: type the date of day 1. The other dates follow by formula.",
            "2. Read the idea of the day, pick a caption frame and an opening line, and write your own text.",
            "3. Set the status to Ready, then Posted. The Summary tab counts for you.",
            "4. Hashtags: collect words in three sizes and note where you used them.",
            "5. Results: type the numbers of a post seven days after posting. Compare posts with each other, not with other people.",
            "Pale blue cells are for you. Grey cells hold formulas.",
            "This toolkit plans and records. It does not post for you and promises no reach or followers."], 2):
        put(start, r, 0, line, ms.S_WRAP)

    calendar = sheet("Content Calendar", [("Day", 6), ("Date", 13), ("Goal", 12), ("Post idea", 46), ("Form", 14), ("Caption frame", 18),
                                          ("My text", 46), ("Where", 16), ("Status", 12)])
    for i, (goal, idea, form, frame) in enumerate(DAYS):
        r = i + 2
        put(calendar, r, 0, i + 1)
        if i:
            put(calendar, r, 1, None, ms.S_DATE, f'=IF($B$2="","",$B$2+{i})')
        else:
            wb.input(calendar, r, 1, ms.S_DATE)
        for c, value in ((2, goal), (3, idea), (4, form), (5, frame)):
            put(calendar, r, c, value, ms.S_WRAP)
        for c in (6, 7, 8):
            wb.input(calendar, r, c, 0)
    calendar["validations"].append(("I2:I31", ["Idea", "Ready", "Posted", "Skipped"]))

    sheet("Caption Frames", [("No", 6), ("Kind", 20), ("Frame", 90)],
          [(n, kind, text) for n, (kind, text) in enumerate(((k, t) for k, v in FRAMES.items() for t in v), 1)])
    sheet("Opening Lines", [("No", 6), ("Kind", 16), ("Opening line", 80)],
          [(n, kind, text) for n, (kind, text) in enumerate(((k, t) for k, v in OPENERS.items() for t in v), 1)])
    tags = sheet("Hashtags", [("Word", 28), ("Size", 12), ("Topic", 24), ("Used on day", 14), ("Keep?", 10)])
    results = sheet("Results", [("Day", 8), ("Goal", 14), ("Seen", 12), ("Likes", 12), ("Comments", 12), ("Saved", 12), ("Answers per 100 seen", 20)])
    for r in range(2, 122):
        for c in range(5):
            wb.input(tags, r, c, 0)
        for c in (0, 2, 3, 4, 5):
            wb.input(results, r, c, 0)
        put(results, r, 1, None, 0, f"=IF(A{r}=\"\",\"\",IFERROR(INDEX('Content Calendar'!$C$2:$C$31,A{r}),\"\"))")
        put(results, r, 6, None, 0, f'=IF(N(C{r})=0,"",ROUND((N(D{r})+N(E{r})+N(F{r}))/C{r}*100,1))')
    tags["validations"].append(("B2:B121", ["Small", "Middle", "Large"]))
    tags["validations"].append(("E2:E121", ["Yes", "No"]))

    summary = sheet("Summary", [("My month", 34), ("Count", 14)])
    r = 2
    for label, formula in [(f"Posts: {s}", f"=COUNTIF('Content Calendar'!$I$2:$I$31,\"{s}\")") for s in ("Idea", "Ready", "Posted", "Skipped")] + \
            [("Posts measured", "=COUNT(Results!$C$2:$C$121)"),
             ("Average answers per 100 seen", '=IF(COUNT(Results!$G$2:$G$121)=0,"",ROUND(AVERAGE(Results!$G$2:$G$121),1))'),
             ("Hashtags to keep", '=COUNTIF(Hashtags!$E$2:$E$121,"Yes")')]:
        put(summary, r, 0, label, ms.S_BOLD)
        put(summary, r, 1, None, 0, formula)
        r += 1
    put(summary, r + 1, 0, "Goal", ms.S_HEADER)
    put(summary, r + 1, 1, "Answers per 100", ms.S_HEADER)
    for i, goal in enumerate(dict.fromkeys(day[0] for day in DAYS), r + 2):
        put(summary, i, 0, goal, ms.S_BOLD)
        put(summary, i, 1, None, 0, f'=IFERROR(ROUND(AVERAGEIF(Results!$B$2:$B$121,A{i},Results!$G$2:$G$121),1),"")')
    wb.save(path)


def text_doc(paper, spec):
    doc = Doc(paper, LOOKS["guide"], "Caption frames and opening lines", footer=spec["name"][:60])
    doc.para("60 caption frames and 50 opening lines", "Title")
    doc.para("Copy, replace each [bracket], shorten once.", "Subtitle")
    doc.heading("Caption frames")
    for kind, frames in FRAMES.items():
        doc.heading(kind, 2)
        for text in frames:
            doc.bullet(text)
    doc.page_break()
    doc.heading("Opening lines")
    for kind, lines in OPENERS.items():
        doc.heading(kind, 2)
        for text in lines:
            doc.bullet(text)
    return doc


def planner(path, size, spec):
    from pdf_book import Book
    import pdf_themes
    pdf_themes.register_themes_in_pdf_design()
    book = Book(size, spec["name"], pdf_themes.get_theme_for_spec(spec)["slug"])
    book.page("Start here", "Thirty days, one small post a day, and time to rest.", "How to use this toolkit", group="Start")
    book.steps(["Decide for whom you post and what these people should do in the end. Write it on the next page.",
                "Read the 30-day plan. Change what does not fit; an idea a day is a suggestion, not a duty.",
                "Prepare a week in one sitting: pick a caption frame and an opening line, write, take the picture.",
                "Post, answer comments on the same day and note the numbers after seven days.",
                "At the end of the month, repeat what your people liked and drop the rest."])
    book.h2("What is in which file")
    book.bullets(["Workbook: content calendar with dates by formula, frames, hashtags, results and a summary.",
                  "Word file: all frames and opening lines to copy.", "This PDF: the plan on paper, with pages to print again."])
    book.fill("What I want to reach in these 30 days")
    book.layout("My people and my topics", ("rows", [
        (2, ("cols", [(1, ("lines", "For whom I post", "One real person, not a group")), (1, ("lines", "What they often ask me"))])),
        (2, ("table", "My four topics", ["Topic", "Why it helps them", "Three post ideas"], [2, 3, 4], [["Wedding cakes", "They plan with little time", "Sizes, dates, transport"]], 40)),
        (1.2, ("cols", [(1, ("lines", "How I want to sound")), (1, ("lines", "What I never post"))]))]), "", "Plan", group="Plan")
    book.layout("Profile check", ("rows", [
        (3, ("checks", "Ten minutes, once", ["The name says who you are or what you do", "The picture is clear when it is small",
                                            "One line says whom you help", "There is one way to reach you", "The first three posts show your topics",
                                            "Old offers are gone", "The link works", "All pictures are yours or allowed"])),
        (2, ("cols", [(1, ("lines", "My new profile line")), (1, ("lines", "What a stranger understood after ten seconds"))]))]), "", "Plan", group="Plan")
    for start in (0, 10, 20):
        part = DAYS[start:start + 10]
        book.layout(f"30-day content calendar: days {start + 1} to {start + 10}",
                    ("table", "", ["Day", "Goal", "Post idea", "Form and frame", "My version", "Done"], [.6, 1.2, 3.6, 2, 3.4, .7],
                     [["", goal, idea, f"{form}; {frame}", "", ""] for goal, idea, form, frame in part], 18,
                     [str(start + i + 1) for i in range(len(part))]),
                    "Coloured words are suggestions. Write your version beside them.", "Calendar", group="30-day content calendar")
    for week in (1, 2, 3, 4):
        book.layout(f"Week {week}: prepare", ("rows", [
            (4, ("table", "", ["Day", "Post", "Picture or video", "Opening line", "Ready"], [1, 3, 2.4, 3.2, .8],
                 [["", "Who I am", "Me at the oven", "Come with me for one minute.", ""]] if week == 1 else [], 18, ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])),
            (2, ("cols", [(1, ("checks", "One sitting", ["Choose frames", "Write texts", "Take pictures", "Read aloud", "Set dates"])),
                          (1, ("lines", "Comments to answer"))])),
            (1.4, ("lines", "What I learned this week"))]), "", "Calendar", group="Weekly pages")
    book.layout("Post planner: filled example", ("rows", [
        (1, ("cols", [(1, ("lines", "Goal", "", ["Teach"])), (2, ("lines", "For whom", "", ["Couples who order a cake for the first time"]))])),
        (1, ("lines", "Opening line", "", ["Do this before you buy anything."])),
        (2.4, ("lines", "Text", "", ["Three questions before you order a wedding cake:", "How many guests? When will it be cut? How warm is the room?",
                                    "Write me your three answers and I will name a size."])),
        (1.4, ("cols", [(1, ("lines", "Picture", "", ["Three cakes, side by side", "Daylight, from above"])), (1, ("lines", "Hashtags", "", ["2 large, 3 middle, 3 small", "all about cakes and the town"]))])),
        (1.4, ("table", "After seven days", ["Seen", "Likes", "Comments", "Saved"], None, [["420", "31", "6", "12"]], 24))]),
        "EXAMPLE of an invented bakery", "Post planning", group="Post planning")
    book.layout("Post planner", ("rows", [
        (1, ("cols", [(1, ("lines", "Goal")), (2, ("lines", "For whom"))])), (1, ("lines", "Opening line")), (2.4, ("lines", "Text")),
        (1.4, ("cols", [(1, ("lines", "Picture")), (1, ("lines", "Hashtags"))])),
        (1.4, ("table", "After seven days", ["Seen", "Likes", "Comments", "Saved"], None, [], 24))]),
        "Print one page for each important post.", "Post planning", group="Post planning")
    book.layout("Short video planner", ("rows", [
        (1, ("lines", "One message in one sentence")),
        (4, ("table", "Scenes", ["Second", "What we see", "What we hear or read"], [1, 3, 3], [["0 to 3", "Hands open the oven", "I had to redo this three times."]], 40)),
        (1.4, ("checks", "Before filming", ["Lens clean", "Light from the side", "Phone upright", "Words on screen are large"]))]), "", "Post planning", group="Post planning")
    book.layout("Hashtag worksheet", ("rows", [
        (1.5, ("text", "How to choose", ["- Large words are used by everyone: take two at most.", "- Middle words name your topic.",
                                         "- Small words name your town, your group or your special thing. Here people find you.",
                                         "- Read the posts behind a word before you use it."])),
        (5, ("table", "", ["Large", "Middle", "Small", "Used on day"], [2, 2, 3, 1.2], [["#cake", "#weddingcake", "#bakery + name of my town", "11"]], 24))]),
        "Collect once, use all month.", "Hashtags", group="Post planning")
    groups = list(FRAMES.items())
    for i in range(0, 10, 4):
        part = groups[i:i + 4]
        title = f"Caption frames: {part[0][0]} to {part[-1][0]}"
        book.page(title, "Replace each [bracket] with your own words.", "Texts", group="Texts to use")
        for kind, frames in part:
            book.h2(kind)
            book.bullets(frames, after=4)
        book.fill("My own frames")
    for part, title in ((list(OPENERS.items())[:3], "Opening lines: curious, useful, honest"), (list(OPENERS.items())[3:], "Opening lines: question, direct")):
        book.page(title, "The first line decides if people read the second.", "Texts", group="Texts to use")
        for kind, lines in part:
            book.h2(kind)
            book.bullets(lines, after=2)
        book.fill("My own opening lines")
    book.layout("Results of the month", ("rows", [
        (4, ("table", "", ["Day", "Post", "Seen", "Likes", "Comments", "Saved"], [.8, 4, 1, 1, 1.2, 1], [], 24)),
        (2, ("cols", [(1, ("lines", "The three best posts and why")), (1, ("lines", "What I will stop"))])),
        (1.2, ("lines", "Topics for next month"))]), "Compare your posts with each other, not with other people.", "Review", group="Review")
    book.layout("Idea parking", ("cols", [(1, ("checks", "Ideas from questions")), (1, ("checks", "Ideas from my day"))]), "Write down every idea at once. Sort later.", "Review", group="Review")
    book.layout("Rules for calm posting", ("rows", [
        (3, ("checks", "I agree with myself", ["Fixed times for messages", "No answer when I am angry", "One free day a week", "Ask before I show people",
                                              "Name the source of pictures and quotes", "Mark advertising clearly", "Delete what I regret"])),
        (2, ("lines", "My own rules"))]), "", "Review", group="Review")
    return book.save(path, "Social media toolkit", "Plan, write and review thirty days of posts.", [
        "30-day content calendar on paper and as a workbook", "60 caption frames and 50 opening lines", "Hashtag worksheet and post planners",
        "Weekly pages, results page and a filled example"], subject="Planning pages for social media posts")


def build(folder, spec):
    base = spec["short_name"]
    files = []
    for size in ("A4", "Letter"):
        planner(os.path.join(folder, f"{base}-planner-{size}.pdf"), size, spec)
        files.append(f"{base}-planner-{size}.pdf")
    plain_sheet_names()
    workbook(os.path.join(folder, f"{base}-content-calendar.xlsx"), spec)
    steady_zip(os.path.join(folder, f"{base}-content-calendar.xlsx"))
    text_doc("Letter", spec).save(os.path.join(folder, f"{base}-caption-frames.docx"))
    return files + [f"{base}-content-calendar.xlsx", f"{base}-caption-frames.docx"], [
        "Open the planner PDF and fill in the page My people and my topics.",
        "Type the first date into the content calendar workbook; the other 29 dates follow.",
        "Pick a caption frame and an opening line for each post and write your own text.",
        "Note the numbers of each post after seven days and plan the next month from them."]
