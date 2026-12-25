"""planner_free.py (V1-N-5): /free-planners/ of the public site: January 2027 of every year planner as a free PDF.

/free-planners/<reader>/   what is inside, a picture of two real pages, the PDF in A4 and US Letter, own words, questions
The files are made by the planner itself while the site is built. The full planner is named only when it is really for sale.
"""
import re

import planner_2027_shop as shop
import site_extras as sx

FOLDER = "free-planners"
SIZES = (("A4", 0, "A4", "Monday"), ("Letter", 6, "US Letter", "Sunday"))

# edition: (slug, the reader in the title, topic of the site, two own paragraphs, one own question)
PAGES = {
    "everyday": ("everyday", "Daily", "planners-2027",
                 ("Most planners are given up in the third week of January. Often the reason is simple: too many boxes, and a bad feeling about the empty ones. Here you choose. Use the month for dates, the week for jobs, and take a copy of the day page only for full days.",
                  "The circle called How round is my year is a good start. Give home, work, rest and friends a number from one to ten and colour it. It takes five minutes and shows quickly which part needs a place in your week."),
                 ("Do I need a page for every day?", "No. Many people use the week and copy the day page only when a day is full.")),
    "student": ("student", "Student", "students",
                ("January is the month in which two things meet: the last exams of one term and the first dates of the next. Write all hand-in dates into the month first, then count back a week from each one and write down when the first draft should be ready.",
                 "The two round clocks are for honest planning. Draw one day with classes and one day without, with sleep, food and the way there. What is left is the time you really have for studying, and it is usually less than people think."),
                ("Can I use it for school as well?", "Yes. It works for school, college and evening classes, because you write the courses in yourself.")),
    "teacher": ("teacher", "Teacher", "students",
                ("After the winter break a class needs a few days to find its way back. A new seating plan helps, and that is what the page Room from above is for: one square is a piece of floor, and you draw the tables as they really stand.",
                 "In the week pages there is room for lessons, copies to make and parents to call. Plan only three days in full detail. The other two will change anyway, because of an assembly, a sick colleague or snow."),
                ("Does the planner begin in January or in August?", "This one follows the calendar year. The day page and the drawing have no date, so they work in any month.")),
    "freelancer": ("freelancer", "Freelancer", "small-business",
                   ("Freelance work rarely fails because of the work. It fails in the gap between two projects. Write into January which project ends when, and put one hour a week next to it for looking for the next one.",
                    "The page The way my work finds me makes a good evening with a cup of tea: every client gets a circle, and you write down who brought whom. Most people find two or three names that brought half of their year."),
                   ("Is there a page for hours?", "Yes, the day page has a table for clients and hours. The full planner also has hours by month and a list of invoices.")),
    "family": ("family", "Family", "planners-2027",
               ("In a family one person often carries the calendar in their head. A month on the kitchen wall takes that weight off. Print it in the size you like, give each person a colour, and let everybody write their own dates.",
                "Ten minutes on Sunday evening are enough for the week: who brings whom, who cooks, which evening stays free. Children like to help when they may tick something, so leave the small boxes to them."),
               ("Is it made for parents with small children only?", "No. It also works for teenagers, grandparents and flat shares; you write in the names.")),
    "wedding": ("wedding", "Wedding", "planners-2027",
                ("A wedding has more small decisions than big ones, and they all seem urgent. The staircase in this file puts them in order: date and place first, guests second, then everything that depends on the number of people.",
                 "Write the month on each step together, with a pencil. After that you can put most questions aside, because each has its place. If somebody asks about napkins in January, you know the answer: later. And on the days when nothing about the wedding is planned, enjoy that."),
                ("Our wedding is in autumn. Is January too early?", "No. The date, the place and the list of guests are good jobs for a quiet month.")),
    "shop": ("small-shop", "Small Shop", "small-business",
             ("January is quiet in many small shops, and that is its value. Count what is on the shelf, look at what was asked for in December, and write down the three products you want to make better instead of ten new ones.",
              "One page has a circle in the middle for one product and six around it. Fill in what a buyer of this product also needs. It is the quickest way to find a set that you can already make from what you have."),
             ("Is it only for online shops?", "No. It fits market stalls and small rooms with a door as well.")),
    "job": ("job-search", "Job Search", "job-search",
            ("Looking for a job is tiring because the answers are not in your hands. The steps are. So count steps: a letter, a call, a question to a friend. Each one goes into the week with a tick, whatever the reply says.",
             "Put the applications on two mornings a week and keep the other days for people. In the circle page you write who knows somebody in the places you like. Many jobs are talked about before they are advertised."),
            ("Does it help with my resume?", "No. It keeps your steps, dates and talks in order. The letters you write yourself.")),
    "nurse": ("nurse-shift", "Nurse Shift", "planners-2027",
              ("Shift work breaks the usual planner, because Monday is not the start of anything. Write your shifts into the month first, in one colour for early, late and night. Then mark the days on which you really can meet people.",
               "The two round clocks show a day with an early shift and a day with a night shift. Colour the sleep first. Many people see here for the first time where their quiet hours are, and stop promising things in between."),
              ("May I write patient names into it?", "Better not. Use it for your own shifts, notes and rest, and keep patient details at work.")),
    "gradebook": ("grade-book", "Teacher Grade Book", "students",
                  ("Marks are quicker to write than to explain. A small chart after each test helps with both: you draw how many pupils reached which mark, and see at once whether the test was too hard or one topic was not clear.",
                   "The week pages have room for tests, homework and talks with parents. Write the day on which you give a test back next to the day on which it is written. This one small note keeps the pile from growing."),
                  ("Which marks can I use?", "Any. Numbers, letters or points: the pages leave that open.")),
    "garden": ("garden", "Garden", "planners-2027",
               ("Nothing grows in January, so it is the best month to plan. Draw your garden from above on the squared page: first the things that stay, such as trees, paths and water, then the beds. Print the page again for each season.",
                "Then open your seed box. Old packets go into one pile, and what you really want to eat or look at goes into the other. Write the sowing week straight into the month, before spring gets busy."),
               ("Are there sowing dates for my region?", "No. They depend on your weather, so you copy them from the seed packets.")),
    "pet": ("pet-care", "Pet Care", "planners-2027",
            ("Animals cannot say that something has changed, but their habits show it. Short notes help: what was eaten, how the walk was, what looked different. In a few weeks you have a picture that is worth more than a guess.",
             "The chart in this file is for weight. Weigh once a month, set a point and join the points with a line; each animal gets its own colour. Take the page with you when you visit the vet."),
            ("Can it replace a visit to the vet?", "No. It only keeps your notes together. When an animal seems ill, please ask a vet.")),
    "fitness": ("fitness", "Fitness", "planners-2027",
                ("The first week of January is too full of plans, and the fourth week is empty. So begin smaller than you want to. There is one page with a hundred circles, and each circle is one time you moved: stairs count, and so does dancing in the kitchen.",
                 "In the week you write two fixed times and one spare time for the week that goes wrong. When a day is lost, you do not start again from the beginning. You go on with the next number."),
                ("Does it have training plans from a coach?", "No. The pages are empty plans for your own exercises. If you have a health problem, ask a doctor first.")),
    "reading": ("reading", "Reading", "planners-2027",
                ("People who read a lot rarely have more time. They have a book within reach. Write three titles into January, put the first one next to the bed and the second one in your bag, and see what happens to the evening.",
                 "The bookshelf in this file has empty backs. For each book you finish you write the title on one and colour it. By summer it looks like a real shelf, and it is a nicer record than any list."),
                ("Do audio books count?", "That is up to you. Many people colour them in a second colour.")),
    "travel": ("travel", "Travel", "planners-2027",
               ("A trip begins long before the train. In January you can look at the whole year: school breaks, long weekends, the birthday of somebody far away. Mark them in the month, then see which trips fit in between without a rush.",
                "The page with circles puts home in the middle and places around it, with the hours it takes to get there. You will probably find two that are closer than you thought. Small trips need less planning and are often the ones people remember."),
               ("Is it for one long trip or for many small ones?", "For both. The full planner has packing lists and pages for three trips.")),
    "baby": ("baby-first-year", "Baby First Year", "planners-2027",
             ("In the first months days and nights run into each other. A few words on paper help: when the baby slept, when it drank, and what was new. Not for a perfect record, but so that the next person who takes over knows where things are.",
              "One page is about the people around the baby. Who may come at night? Who cooks something? Who only wants to look? Write the names before you need them. It is easier to ask when the answer is already on paper."),
             ("Is it only for births in January?", "No. The weeks are dated for 2027, but you can start on any day of the year.")),
    "renovation": ("home-renovation", "Home Renovation", "planners-2027",
                   ("Renovation has one rule that saves more trouble than all others: from the ceiling to the floor, and wet work before dry work. Write it at the top of the month, and in the week pages note which room is on which step.",
                    "Start with the squared page. Draw one room from above with doors, windows and sockets, then the furniture you already own. Many expensive ideas end here in a friendly way, before anybody has bought anything."),
                   ("Does it tell me what I may do myself?", "No. Electricity, gas and walls that carry weight are jobs for people who are trained for them.")),
    "sidejob": ("side-job", "Side Job", "small-business",
                ("A side job takes its hours from somewhere, mostly from sleep or from Sunday. Draw your working day on the round clock before you promise anything to anybody. What is left between supper and bed is your real opening time.",
                 "Then choose one small offer and show it to three people you know. Write what they ask, because their questions are the text for your first note about it. A name and a logo can wait."),
                ("Does it say how much I can earn?", "No, nobody can say that in advance. It helps you to see your hours, your orders and your costs.")),
    "cleaning": ("cleaning", "Cleaning", "planners-2027",
                 ("A clean home is made of small jobs that come back, so the plan should be small as well. Choose one corner a day: a drawer, a shelf, the place under the sink. There are a hundred little houses to colour, one for each corner.",
                  "The big jobs, such as windows, oven and curtains, do not belong into January all at once. Write each into a month of its own. Then you know that they have a place and can stop thinking about them."),
                 ("How long does it take each day?", "One corner takes about as long as making tea. If it takes longer, it was two corners.")),
    "music": ("music-practice", "Music Practice", "planners-2027",
              ("Ten minutes every day do more than an hour on Sunday, and everybody who plays knows it. The hard part is to begin. Leave the instrument out of its case, and write into the plan only the first thing: one scale, or the four bars that never work.",
               "The page with one hundred circles counts short practices. Every tenth one is for playing something only because you like it. After a break you just go on with the next number."),
              ("Which instrument is it for?", "For all of them, and for singing. The full planner also has empty staves and a keyboard to colour.")),
    "language": ("language-learning", "Language Learning", "planners-2027",
                 ("A language is learned in pieces that are almost too small to notice. Ten minutes a day are enough: five for words, five for hearing or speaking. Colour a circle for each day and leave the difficult grammar for the days on which you feel awake.",
                  "Write whole sentences instead of single words, best of all sentences you need yourself: how you order, how you say that you did not understand, how you talk about your work. They stay longer, because they belong to you."),
                 ("Which languages is it for?", "For every language. The pages have empty lines, so other alphabets work as well.")),
    "exam": ("exam", "Exam Study", "students",
             ("Before an exam the question is not how much you study but whether you studied the right thing. So collect first: old questions, the list of topics, what the teacher repeated. Then give each topic a place in January.",
              "One hundred circles stand for a hundred short parts of real work, without the phone. It is a good feeling to see them fill up, and an honest one, because a day at the desk with the phone in hand gets no colour."),
             ("How early should I begin?", "When you know the date, count back. Most people are glad about every week they have, and about one free day in each of them.")),
    "volunteer": ("church-and-volunteer", "Church and Volunteer", "planners-2027",
                  ("In a group of volunteers the same three people often do everything. A drawing shows it better than a complaint: put the group in the middle, write the names around it, and draw lines between people who already help each other.",
                   "Then plan the rota for January with two names for each date, one who does it and one who can step in. Send it round before the month begins. People say yes more easily when they can see where it ends."),
                  ("Is it made for one church or faith?", "No. It fits every community, club or helping group; there are no religious texts in it.")),
    "vehicle": ("car-and-bike-care", "Car and Bike Care", "planners-2027",
                ("Cars and bikes give small signs before something breaks: a sound, a warning light, a little more fuel each month. Written down, such signs are useful for the workshop. Said from memory, they are only a feeling.",
                 "The chart is for fuel or charging. Set one point a month and join them. If the line climbs although you drive as before, ask why. In January also write in the dates for inspection, insurance and winter tyres."),
                ("Can I use it for more than one vehicle?", "Yes. Give each its own colour, or print the pages twice.")),
    "moving": ("moving-house", "Moving House", "planners-2027",
               ("Moving feels heavy because it is one big word for about a hundred small things. Draw the new rooms from above first and put your furniture in with a pencil. You will see what does not fit, and that you do not have to carry it.",
                "Pack one box a day from the things you do not use now: books, summer clothes, the good glasses. Write the room on two sides of the box. In the last week you will only have the things left that you really need."),
               ("When do I tell people about my new address?", "Make the list now and send it two or three weeks before the day. Post, bank, work and doctor come first.")),
    "party": ("party-and-event", "Party and Event", "planners-2027",
              ("Good parties are planned backwards. Take the date, go back a week for shopping, two weeks for the last questions, and six for the invitations. Write these dates into the month, and the work spreads out by itself.",
               "The page with the year in a circle collects all reasons to meet: birthdays, holidays, the last day of school. Colour the months. An empty part of the circle is a nice place for a party without any reason."),
              ("How many guests is it made for?", "For six people at a table as well as for a room full of them. You use as many pages as you need.")),
    "farm": ("small-farm", "Small Farm", "planners-2027",
             ("On a small farm the days are full from March on, so January is for thinking. Walk around once with paper in your hand: which fence, which roof, which gate? Then draw the farm from above and write the repairs where they belong.",
              "In the weeks you plan what the weather allows and keep one line for what the weather decided. After a year these lines are the most useful part, because they tell you when the ground was really dry."),
             ("Is it for animals or for fields?", "For both. The full planner has pages for animals, eggs, fields, stores and sales.")),
}


def free_pages(edition):
    """The names of the pages that are in the free file, from the planner itself."""
    return [title for _group, title, *_ in shop.EDITIONS[edition]["pages"][:2]]


def _title(name):
    return f"Free {name} Planner for January 2027 (PDF)"


def _page(ctx, edition):
    slug, name, topic, words, own = PAGES[edition]
    folder, base = f"{FOLDER}/{slug}", ctx["base"]
    url, title = f"{base}/{folder}/", _title(name)
    picture = sx.copy_asset(ctx, f"planners/{edition}.jpg", f"{folder}/pages.jpg")
    if not picture:
        raise sx.PageProblem(folder, "picture missing")
    buttons = []
    for size, first, label, start in SIZES:
        file = f"january-2027-{slug}-planner-{size}.pdf"
        target = sx.selltest_site.safe_path(ctx["site"], f"{folder}/{file}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shop.sample(str(target), edition, size, first)
        buttons.append(f'<a class="button{" second" if buttons else ""}" href="{sx.e(url + file)}" download>{sx.e(label)} PDF, weeks start on {start}</a>')
    first_own, second_own = free_pages(edition)
    inside = ["the month of January 2027 with a page for plans and habits", "every week of January on its own page", "one day page without a date, to copy as often as you like",
              f"a page only for this planner: {first_own}", f"and one more: {second_own}", "one filled example, so that you can see how it is meant"]
    model = next((m for m in ctx["models"] if shop.edition_for(m.get("title")) == edition), None)
    words = [_say(p, model) for p in words]
    ask = ((own[0], _say(own[1], model)), ("Do I have to sign up?", "No. The buttons open the files. There is no account and no e-mail address to give."),
           ("Can I write in it on a tablet?", "Yes, in an app that can write on PDF files. The tabs at the side lead from page to page."))
    desc = f"January 2027 for free: month, weeks, a day page and two pages of the {name} Planner. PDF in A4 and US Letter, no sign-up."
    body = (f'<p>{sx.e(words[0])}</p><p><img src="{sx.e(picture)}" width="1200" height="630" style="width:100%;height:auto;aspect-ratio:1200/630;max-width:60rem;border:1px solid #cdd6d3" alt="Two pages of the {sx.e(name)} Planner: {sx.e(second_own)} and January 2027"></p>'
            f'<p class="acts">{"".join(buttons)}</p><p><small>Free for personal use.</small></p>'
            f"<h2>How to begin</h2><p>{sx.e(words[1])}</p>"
            "<h2>What is in the file</h2><ul>" + "".join(f"<li>{sx.e(line[0].upper() + line[1:])}</li>" for line in inside) + "</ul>"
            "<h2>How to print it</h2><p>Choose the file that has the size of your paper and print it at 100 percent. There is room for a punch hole on both sides. If you want to save ink, print only the month and the weeks.</p>")
    if model:
        body += (f"<h2>The whole year</h2><p>{sx.e(shop.HIGHLIGHTS[edition])} The full planner has every day of 2027, four paper sizes and {len(shop.own_pages(edition))} pages of this kind.</p>"
                 f'<p><a class="button" rel="noopener" href="{sx.e(sx.shop_link(model, "printable", slug))}">See the full planner</a></p>')
    others = [k for k in shop.ORDER if k != edition]
    at = shop.ORDER.index(edition)
    near = [others[(at + n) % len(others)] for n in range(4)]
    body += ("<h2>More free planners</h2><ul>" + "".join(f'<li><a href="{base}/{FOLDER}/{PAGES[k][0]}/">{sx.e(_title(PAGES[k][1]))}</a></li>' for k in near if f"{FOLDER}/{PAGES[k][0]}" not in ctx["skip"]) + "</ul>" + sx.faq_html(ask))
    schema = {"@context": "https://schema.org", "@type": "CreativeWork", "name": title, "url": url, "description": desc, "image": picture, "encodingFormat": "application/pdf", "isAccessibleForFree": True}
    sx.write_page(ctx, folder, title, desc, body, [("Free planners", f"{base}/{FOLDER}/"), (title, url)], picture, (schema, sx.faq_schema(ask)))
    line = f"{second_own}, the month, every week and a day page."
    ctx["items"].append(dict(kind="printable", slug=slug, title=title, line=line, topic=topic, picture=picture, link=url))
    return url, name + " planner", line, picture


def _say(text, for_sale):
    """The words as they are; as long as the full planner is not for sale nobody is told about it."""
    return text if for_sale else " ".join(s for s in re.split(r"(?<=[.?!]) ", text) if "full planner" not in s)


def draw_picture(edition, path):
    """Three real pages of the free file side by side, for the page and for sharing: run python planner_free.py after a change."""
    import os
    import tempfile

    import mockups
    import planner_2027
    from PIL import Image, ImageDraw, ImageFilter
    with tempfile.TemporaryDirectory() as temp:
        pdf = os.path.join(temp, "sample.pdf")
        year = planner_2027.Year(edition, "A4", 0, None, True, only_month=1)
        year.build(pdf)
        pages = [mockups.render_pdf_page(pdf, year.at[key], height) for key, height in ((f"d{year.first}", 520), ("m2027-1", 520), ("own2", 590))]
    import pdf_book
    look = pdf_book.look(shop.EDITIONS[edition]["theme"])
    canvas = Image.new("RGB", (1200, 630), look["soft"])
    for page, x in zip(pages, (28, 1200 - 28 - pages[1].width, (1200 - pages[2].width) // 2)):
        y = (630 - page.height) // 2
        shade = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(shade).rectangle((x + 2, y + 8, x + page.width + 2, y + page.height + 8), fill=80)
        canvas.paste((30, 34, 42), (0, 0), shade.filter(ImageFilter.GaussianBlur(10)))
        canvas.paste(page.convert("RGB"), (x, y))
    canvas.save(path, "JPEG", quality=80, optimize=True, progressive=True)


def build_pages(ctx):
    if FOLDER in ctx["skip"]:
        return []
    rows = [_page(ctx, edition) for edition in shop.ORDER if f"{FOLDER}/{PAGES[edition][0]}" not in ctx["skip"]]
    if not rows:
        return []
    hub = f"{ctx['base']}/{FOLDER}/"
    body = ("<p>January 2027 as a free PDF, made for the thing you want to plan. Each file has the month, every week, a day page and two pages that no other planner here has. Print it, or write in it on a tablet. There is no sign-up.</p>"
            + sx.tiles(rows).replace('height="315"', 'height="315" style="height:auto;aspect-ratio:1200/630;object-fit:cover"')
            + "<h2>Which one should I take?</h2><p>Take the one that has your problem in its name, not the prettiest one. If you are not sure, begin with the daily planner. You can also print two and mix the pages, because all of them have the same size and the same room for a punch hole.</p>"
              "<h2>What if January is over?</h2><p>The day page and the two special pages have no month in them that matters, so you can use them all year.</p>")
    schema = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": n, "name": _title(PAGES[k][1]), "url": r[0]} for n, (k, r) in enumerate(zip(shop.ORDER, rows), 1)]}
    sx.write_page(ctx, FOLDER, "Free January 2027 Planners to Print (PDF)", f"{len(rows)} free planners for January 2027: teachers, students, families, garden, music, travel and more. PDF in A4 and US Letter, no sign-up.",
                  body, [("Free planners", hub)], rows[0][3], (schema,))
    return [hub] + [r[0] for r in rows]


if __name__ == "__main__":
    (sx.ASSETS / "planners").mkdir(exist_ok=True)
    for key in shop.ORDER:
        draw_picture(key, sx.ASSETS / "planners" / f"{key}.jpg")
