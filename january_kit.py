"""/january-kit/: five free printables in one ZIP, made to be shared (job U3-H).

The two ZIP files (A4 and US Letter) and the pictures are committed in site_assets/january-kit; python tools/make_u3_assets.py kit
makes them again from the PDFs of the free printables. The shop's free product (job U6) uses the same ZIP files.
"""
import free_printables

ROOT = "january-kit"
SIZES = ("Letter", "A4")
# (printable, file stem, what to do with it in the first week)
PAGES = (("calendar-2027", "calendar-2027-sunday", "Mark birthdays, school breaks and renewals."),
         ("monthly-budget", "monthly-budget", "Write the plan for January, then the real numbers next to it."),
         ("habit-grid", "habit-grid", "Choose two habits, not twelve."),
         ("bill-list", "bill-list", "Write every bill once with its due day."),
         ("goal-page", "goal-page", "One goal, the first small step and a date to look again."))
TITLE = "Free January Kit: 5 Printables in One Download"
DESC = "Five free one-page printables for January in one ZIP: 2027 calendar, monthly budget, habit grid, bill list and goal page. A4 or US Letter."
LINK_TEXT = "Free January kit: 2027 calendar, budget sheet, habit grid, bill list and goal page to print"
README = ("CHILLI GAVVA - FREE JANUARY KIT\n\nFive pages to print:\n{list}\n\nHow to begin: print the calendar and one other page today. Leave the rest for next week.\n"
          "Print at 100 %. The pages are {size}.\n\nFree for personal use. Print as many copies as you like for your home, your class or your desk.\n"
          "Please do not sell the files and do not upload them somewhere else. Share the page instead, so that people get the newest files.\n"
          "The pages are for your own notes. They give no money, health or legal advice.\n")
FAQ = (("Do I have to sign up?", "No. The download starts at once, and we do not ask for an e-mail address."),
       ("Which ZIP should I take?", "US Letter is usual in the United States and Canada. Almost everywhere else the paper in the printer is A4."),
       ("May I share the kit?", "Yes, please share this page. Do not sell the files and do not put them on another site."),
       ("Can I use it after January?", "Yes. Only the calendar has dates. The other four pages work in any month."))


def zip_name(size):
    return f"january-kit-{size}.zip"


def readme(size):
    short = {p["slug"]: p["short"] for p in free_printables.PRINTABLES}
    return README.format(list="\n".join(f"- {short[slug]}: {line}" for slug, _stem, line in PAGES), size="US Letter" if size == "Letter" else size)


def build_pages(ctx):
    import site_extras as sx
    if ROOT in ctx["skip"]:
        return []
    base, url = ctx["base"], f"{ctx['base']}/{ROOT}/"
    picture = sx.copy_asset(ctx, f"{ROOT}/kit.jpg", f"{ROOT}/kit.jpg")
    links = [sx.copy_asset(ctx, f"{ROOT}/{zip_name(s)}", f"{ROOT}/{zip_name(s)}") for s in SIZES]
    if not picture or not all(links):
        raise sx.PageProblem(ROOT, "kit files missing")
    items = {i["slug"]: i for i in ctx["items"] if i["kind"] == "printable"}
    rows = [(items[slug]["link"], items[slug]["title"].split(" (")[0], line, items[slug]["picture"]) for slug, _s, line in PAGES if slug in items]
    code = f'<a href="{url}">{LINK_TEXT}</a>'
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="800" height="800" alt="The five pages of the January kit"><div>'
            "<p><strong>Five pages, one download.</strong> Print them today and the new year has a place for dates, money, habits, bills and one goal.</p>"
            f'<p class="acts"><a class="button" href="{sx.e(links[0])}" download>Download, US Letter</a><a class="button second" href="{sx.e(links[1])}" download>Download, A4</a></p>'
            "<p><small>ZIP file with 5 PDFs. Free for personal use. No sign-up.</small></p></div></div>"
            "<h2>What is inside</h2>" + sx.tiles(rows).replace("<h2>", "<h3>").replace("</h2>", "</h3>")
            + '<section class="about-tool"><h2>Your first evening with the kit</h2><ol><li>Print the calendar and hang it where everybody passes.</li>'
              "<li>Write the fixed dates first: birthdays, school breaks, renewals.</li><li>Fill in the bill list from the bank records of the last two months.</li>"
              "<li>Copy the bills into the budget page and add the income of January.</li><li>Choose two habits and one goal. Leave everything else empty.</li></ol>"
              "<p>You do not need all five pages. If one of them is not for you, leave it in the folder. A page that you use every week is worth more than a full binder.</p></section>"
            + '<section class="about-tool"><h2>Share it</h2><p>You have a blog, a class or a group? You may use the picture above and this text:</p>'
            + f'<p><strong>{sx.e(LINK_TEXT)}</strong><br>{sx.e(url)}</p><p>For a web page, copy this line:</p><p class="pre"><code>{sx.e(code)}</code></p></section>')
    body += sx.product_card(sx.pick_product(ctx["models"], ("2027", "planner", "budget"), "planners-2027"), "printable", ROOT, "When five pages are not enough")
    body += sx.faq_html(FAQ)
    image = sx.copy_asset(ctx, "share/january-kit.jpg", f"{ROOT}/share.jpg")
    work = {"@context": "https://schema.org", "@type": "CreativeWork", "name": TITLE, "url": url, "description": DESC, "image": picture,
            "encodingFormat": "application/zip", "isAccessibleForFree": True}
    sx.write_page(ctx, ROOT, TITLE, DESC, body, [("January kit", url)], image, (work, sx.faq_schema(FAQ)))
    ctx["items"].append(dict(kind="kit", slug=ROOT, title=TITLE, line="Calendar, budget, habits, bills and one goal, ready to print.", topic="planners-2027", picture=image, link=url))
    return [url]
