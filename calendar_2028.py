"""/calendar-2028/: the next year, online by itself from 1 July 2027 (job U3-J). Before that day nothing is shown.

No public holidays yet: the official lists for 2028 were not read. The PDFs are committed in site_assets/calendar-2028 and made by
python tools/make_u3_assets.py next (same drawing as 2027).
"""
import calendar
from datetime import date

import calendar_pages as cp

YEAR, ROOT, FROM_DAY = 2028, "calendar-2028", "2027-07-01"
TITLE = "Free Printable 2028 Calendar: One Page or 12 Pages"
DESC = "Free 2028 calendar to print: the whole year on one page or one month a page. Sunday or Monday start, A4 and US Letter, no sign-up."
FAQ = (("Are public holidays marked?", "Not yet. We add holidays only after we have read the official lists of each country."),) + cp.FAQ[:2] + cp.FAQ[3:]


def _next_year(draw):
    """The 2027 drawing with the year 2028. One at a time: the year is a setting of calendar_pages."""
    def run():
        old, cp.YEAR = cp.YEAR, YEAR
        try:
            return draw()
        finally:
            cp.YEAR = old
    return run


def files():
    """{file name without .pdf: (pages, draw)}"""
    out = {}
    for start, first in cp.STARTS.items():
        for size in cp.SIZES:
            out[f"2028-year-{start}-{size}"] = (1, _next_year(lambda s=size, f=first: cp.draw_year(s, f)))
            out[f"2028-12-months-{start}-{size}"] = (12, _next_year(lambda s=size, f=first: cp.draw_book(s, f)))
    return out


def facts():
    days = 366 if calendar.isleap(YEAR) else 365
    return (f"{YEAR} has {days} days, because it is a leap year. It starts on a {date(YEAR, 1, 1):%A} and ends on a {date(YEAR, 12, 31):%A}. "
            f"The extra day, 29 February, is a {date(YEAR, 2, 29):%A}.")


def build_pages(ctx):
    import gumroad_autolist as auto
    import site_extras as sx
    if auto.local_day(None) < FROM_DAY or ROOT in ctx["skip"]:
        return []
    url = f"{ctx['base']}/{ROOT}/"

    def copy(name):
        link = sx.copy_asset(ctx, f"{ROOT}/{name}", f"{ROOT}/{name}")
        if not link:
            raise sx.PageProblem(ROOT, name + " missing")
        return link

    def buttons(stem):
        rows = [(f"{stem}-{start}-{size}.pdf", cp._label(start, size)) for start in cp.STARTS for size in reversed(cp.SIZES)]
        return '<p class="acts">' + "".join(f'<a class="button{" second" if n else ""}" href="{sx.e(copy(f))}" download>{sx.e(t)}</a>' for n, (f, t) in enumerate(rows)) + "</p>"
    picture = copy("2028-year.jpg")
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="600" height="776" alt="The year 2028 on one page"><div><p><strong>The whole year on one page.</strong></p>'
            + buttons("2028-year") + f"<p>{sx.e(facts())}</p><p>Free for personal use, with no sign-up.</p></div></div>"
            + "<h2>One month on each page</h2>" + buttons("2028-12-months")
            + '<section class="about-tool"><h2>What to write in first</h2><p>Start with the dates that are already fixed: birthdays, weddings, school breaks, the end of a contract. '
              "Then add the bills that come once a year. Leave everything else for the month in which it happens.</p>"
              f"<p>{sx.e(cp.PRINT)}</p></section>")
    body += sx.product_card(sx.pick_product(ctx["models"], ("planner", "habit", "budget"), "planners-2027"), "printable", "calendar-2028", "When you want more than a calendar")
    body += sx.faq_html(FAQ)
    image = sx.copy_asset(ctx, "share/calendar-2028.jpg", f"{ROOT}/share.jpg")
    work = {"@context": "https://schema.org", "@type": "CreativeWork", "name": TITLE, "url": url, "description": DESC, "image": picture,
            "encodingFormat": "application/pdf", "isAccessibleForFree": True}
    sx.write_page(ctx, ROOT, TITLE, DESC, body, [("2028 calendar", url)], image, (work, sx.faq_schema(FAQ)))
    ctx["items"].append(dict(kind="calendar", slug="next-year", title=TITLE, line="The next year on one page, or one month a page.", topic="planners-2027", picture=image, link=url))
    return [url]
