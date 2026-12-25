"""app_pages.py: /apps/ of the public site (V1-J-3): every offline app free in a small edition, with a picture and own words.

/apps/<app>/          what it does, what the free edition holds, questions
/apps/<app>/app.html  the free edition itself; it loads nothing and sends nothing
The full pack is named only when it is really for sale.
"""
import app_kit
import app_shop
import app_shop_more
import site_extras as sx

# slug on the site, topic, page title, description, what the free one holds, own words, questions
PAGES = {
    "invoice-desk": dict(
        slug="invoice-and-quote-maker", topic="small-business", title="Free Invoice and Quote Maker, Works Offline",
        desc="Write a quote, turn it into an invoice and print it or save it as a PDF. Free, without an account, and nothing leaves your browser.",
        line="Write a quote, turn it into an invoice and print it.", free="five quotes and invoices, and as many clients as you like",
        words=("Many small jobs begin with a quote that is typed into an old document. Then the price changes, the job is done, and the same text is copied again for the invoice. "
               "This page keeps both in one place. You write the client once and the things you sell once. The quote takes the lines from there, and one press makes the invoice from it.",
               "Every quote and every invoice has a status: draft, sent, accepted, paid or declined. The first screen shows which invoices are not paid yet and which are late, so you know whom to call. "
               "Discount and tax are percentages that you type yourself, because they depend on where you live and what you sell. Leave them empty when you do not need them.",
               "Printing uses the print window of your browser. Choose a printer there, or choose to save the page as a PDF and send that file to your client."),
        ask=(("Is the invoice correct for my country?", "The page does the sums and the layout. Which words and numbers must stand on an invoice depends on your country, so check that once and put them into your details or into the text below the lines."),
             ("Does the number count up by itself?", "Yes. It takes your newest number and adds one, and you can change it at any time."))),
    "year-budget": dict(
        slug="budget-with-bank-file", topic="budget", title="Free Budget App for Your Bank's CSV File",
        desc="Open the CSV file of your bank in your own browser, give the lines a group and see plan and reality. Free, no account, no upload.",
        line="Open your bank's CSV file and see plan and reality.", free="60 lines, which is about one month",
        words=("Most banks let you save your account list as a CSV file. It has everything in it, but it is hard to read: hundreds of lines and no answer to the simple question where the money went. "
               "This page opens the file on your own computer. It finds the columns for date, text and amount, shows you the first lines, and waits for your yes before it takes them over.",
               "Then you give each line a group, such as rent, groceries or going out. The app remembers the choice, so the next file is quicker. For every group you write a plan for one month. "
               "The month page puts both next to each other: planned, spent and left. The year page shows all twelve months in one table.",
               "You can also type lines by hand and leave the bank out of it. A line that is here already is not taken over a second time, so you can open the same file again without a mess."),
        ask=(("Is my bank file sent anywhere?", "No. The page is not allowed to make any connection. The file is read in your browser and stays there."),
             ("My bank writes dates and commas in another way. Does it work?", "Dates with the day first or the month first and amounts with a comma or a point are both read. You see the first lines and can change the order of the date before you take them over."))),
    "week-board": dict(
        slug="week-and-habit-board", topic="planners-2027", title="Free Week Planner and Habit Tracker, Offline",
        desc="Seven days in one look, tasks you can move with one press, and habits with days in a row. Free, without an account or an app store.",
        line="Seven days in one look and habits with days in a row.", free="25 tasks and three habits",
        words=("A day list is too short and a month is too far away. A week is the size most people can plan. This board shows Monday to Sunday next to each other and has one more box for things without a day. "
               "You type a task under a day and press Enter. When the day goes differently, one press moves the task to the next day. Nothing has to be written again.",
               "Next to the week there is a page for habits. Each habit has one line for the month and one box for each day. The page counts how many days in a row you did it. "
               "Every habit also has a small version for a bad day, such as one page instead of ten. That is often the difference between a pause and the end.",
               "The page called Today puts late things first, then today, then the next days. If nothing is planned, it says so, and that is fine too."),
        ask=(("Can the week begin on Sunday?", "Yes. Under Backup and settings you choose Monday or Sunday."),
             ("Can I print my week?", "Yes. Press Print, and the buttons are left out on paper."))),
    "order-desk": dict(
        slug="order-tracker", topic="small-business", title="Free Order Tracker for Handmade Shops",
        desc="A board for custom orders: new, making, packed, sent. With dates, wishes and material. Free, no account, works offline.",
        line="A board for custom orders, from new to sent.", free="five orders, and as many materials as you like",
        words=("When you sell things you make by hand, orders arrive in many ways: in a shop, at a market, in a message from a friend. The work itself is clear. The hard part is to know what has to leave the house on Friday. "
               "This board has one card for every order. The card shows what was ordered, for whom, the wishes and the date, and it moves from new to making, packed, sent and done.",
               "The page Going out lists the orders of the next days with the late ones first. When you move a card to sent, the date is written for you. "
               "You can add the price and what you spent on material and postage, and the months page shows what was left.",
               "A second list holds your material: how much is on the shelf, when to buy again and where. Count the shelf once a month and you will not run out of boxes in December."),
        ask=(("Does it connect to my online shop?", "No. You type the order in, which takes about a minute. In return nothing about your customers leaves your computer."),
             ("Can I use it for cakes, prints or repairs?", "Yes. Anything that is ordered, made and handed over fits on the board."))),
    "job-board": dict(
        slug="job-search-board", topic="job-search", title="Free Job Application Tracker, Works Offline",
        desc="Put every advert on a board, write the next step with a date and keep your best answers. Free, private and without an account.",
        line="Every advert on a board, with the next step and its date.", free="five jobs, and as many answers as you like",
        words=("After the tenth application the details begin to mix. Which company wanted the certificate, who promised to call back, and what did you write about yourself? "
               "This board keeps one card for each job. It moves from interesting to applied, interview, offer or closed, and it always shows the next step with a date.",
               "Before you write a letter, read the advert slowly and copy three words from it into the field Why I fit. A letter that answers those three words is easier to write and easier to read. "
               "Save the contact and what the advert said about pay as well, because adverts disappear.",
               "A second list is for your answers. Write one hard question and your answer in four sentences, and read the list again before a talk. Short sentences are easier to say than long ones. The months page counts how many applications you sent and what became of them."),
        ask=(("Can my employer see it?", "The entries stay in the browser you use. On a computer that belongs to your employer other people may have access, so use your own."),
             ("Can I take my list to another computer?", "Yes. Save a backup file here and open it there with the same app."))),
    "study-plan": dict(
        slug="exam-study-planner", topic="students", title="Free Exam Study Planner That Plans the Days",
        desc="Write your exams and topics, set your minutes for each weekday and get a plan for every day. Free, offline and without an account.",
        line="Exams and topics in, a plan for every day out.", free="one exam with twelve topics",
        words=("A list of topics is not a plan. A plan says what to do on Tuesday. Here you write the date of the exam and cut the material into topics of 30 to 90 minutes. "
               "For each weekday you set the minutes you really have, for example none on Monday and sixty on Saturday. The page spreads the topics over the days before the exam.",
               "Topics you have done come back later for a short repeat, because reading something once is rarely enough. Hard topics can be marked, so that they are planned early. "
               "When you miss a day, you do not have to move anything. The plan is made new from today on, and it tells you when the time is no longer enough.",
               "Cut topics small. “Chapter 4” is hard to begin; “four questions about cells” is not. Put one old exam into the list for the last days."),
        ask=(("What if there is not enough time?", "The page says so and shows how many minutes do not fit. Then you can shorten topics or give the days more minutes."),
             ("Can I plan several exams?", "The full app plans several exams side by side. The free edition holds one."))),
}

PAGES.update(app_shop_more.PAGES)


def _own(key, base, model):
    page = PAGES[key]
    url = f"{base}/apps/{page['slug']}/"
    body = ("<p>" + sx.e(page["words"][0]) + "</p>"
            f'<p><a class="button" href="{sx.e(url)}app.html">Open the free app</a> <a class="button" download="{sx.e(page["slug"])}.html" href="{sx.e(url)}app.html">Save it to your computer</a></p>'
            f'<p><img src="{sx.e(url)}screen.jpg" width="1200" height="800" loading="lazy" style="width:100%;height:auto;aspect-ratio:3/2;max-width:60rem;border:1px solid #cdd6d3" alt="{sx.e(app_shop.APPS[key]["title"])} with an invented example"></p>'
            "<h2>How it works</h2><p>" + "</p><p>".join(sx.e(w) for w in page["words"][1:]) + "</p>"
            "<h2>What is free</h2><p>" + sx.e(f"The free edition is the same app and holds {page['free']}. There is no time limit, no account and no advertising in it. "
                                               "An example with invented names shows how it looks when it is filled.") + "</p>"
            "<h2>Where your entries stay</h2><p>" + sx.e("In your browser, on your computer. The app loads nothing and sends nothing, so it also works without internet once you have saved the file. "
                                                          "When the browser is cleaned, the entries are gone. For that reason there is a button that saves a backup file, and another one that opens it again. "
                                                          "A computer is the best place for it; some phones do not keep entries in a saved file.") + "</p>")
    if model:
        body += (f'<h2>The full app</h2><p>It has no limit, opens the backup file of the free edition, and comes with a printable guide in A4 and US Letter.</p>'
                 f'<p><a class="button" rel="noopener" href="{sx.e(sx.shop_link(model, "tool", page["slug"]))}">See the full app</a></p>')
    return url, body + sx.faq_html(page["ask"])


def build_pages(ctx):
    """The links of /apps/ and its pages."""
    base, links, rows = ctx["base"], [], []
    for key in app_shop.ORDER:
        page = PAGES[key]
        model = next((m for m in ctx["models"] if app_shop.app_for(m.get("title")) == key), None)
        url, body = _own(key, base, model)
        image = sx.copy_asset(ctx, f"apps/{key}-1.jpg", f"apps/{page['slug']}/screen.jpg")
        schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": app_shop.APPS[key]["title"], "url": url, "description": page["desc"],
                  "applicationCategory": "BusinessApplication" if page["topic"] in ("small-business", "job-search") else "LifestyleApplication", "operatingSystem": "Any, in a web browser", "isAccessibleForFree": True}
        try:
            sx.write_page(ctx, f"apps/{page['slug']}", page["title"], page["desc"], body, [("Apps", f"{base}/apps/"), (app_shop.APPS[key]["title"], url)], image, (schema, sx.faq_schema(page["ask"])))
        except sx.PageProblem as problem:
            sx.LOG.warning("app page left out: %s", problem)
            continue
        text = app_kit.make(key, small=True, address=url + "app.html", about=f"The free edition of {app_shop.APPS[key]['title']}. {page['line']}")
        sx.selltest_site.public_check(text)
        sx.selltest_site.safe_path(ctx["site"], f"apps/{page['slug']}/app.html").write_text(text, encoding="utf-8")
        links.append(url)
        rows.append((url, app_shop.APPS[key]["title"], page["line"], image))
        ctx["items"].append(dict(kind="app", slug=page["slug"], title=page["title"], line=page["line"], topic=page["topic"], picture=image, link=url))
    if not rows:
        return []
    hub = f"{base}/apps/"
    body = ("<p>Small apps for one job each. They open in your browser, work without internet and need no account. Your entries stay on your computer, and a backup file takes them to the next one.</p>"
            + sx.tiles(rows).replace('height="315"', 'height="400" style="height:auto;aspect-ratio:3/2;object-fit:cover"')
            + "<h2>How they work</h2><p>Each app is one file. You can use it here or save it to your computer and open it with a double click. Nothing is installed, and nothing you type is sent to us or to anyone else. "
              "The free editions have a small number of entries and no end date.</p>"
              "<h2>One thing to know</h2><p>Entries live in the browser you use. Save a backup file once a week, and before you clean the browser or change to another one.</p>")
    schema = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": n, "name": r[1], "url": r[0]} for n, r in enumerate(rows, 1)]}
    sx.write_page(ctx, "apps", "Free Offline Apps: Invoices, Budget, Study and More", "Small apps that work in your browser without internet and without an account: invoices, budget, hours, rent, study, wedding tables and more.",
                  body, [("Apps", hub)], rows[0][3], (schema,))
    return [hub] + links
