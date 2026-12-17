"""Test helper (Q2-A): the 21 named live products as their PUBLIC pages showed them on 17 Dec 2026 (plain GET, no
login): pack number, product name, shown on the store page, cover pictures on the product page. The store link
host is replaced by example.gumroad.com; no prices. 9 of 25 were on the store page (Gumroad 'load more' list)."""
import html
import json

HOST = "https://example.gumroad.com"

# (aid, name on the public page, on store page, covers)
ROWS = [
    (12, "Adults Debt Payoff Tracker Template", False, 1),
    (13, "Freelancers Invoice Tracker Template", False, 1),
    (15, "Entrepreneurs Order Tracker Template", False, 1),
    (16, "Families Budget Spreadsheet Organizing Daily Records", False, 1),
    (17, "Families Budget Spreadsheet Organizing Daily Records", False, 1),
    (22, "Students Goal-Tracking Planner Template", False, 1),
    (30, "Applicants Resume Bundle Organizing Job Applications", False, 1),
    (31, "Owners Expense Tracker Spreadsheet", True, 1),
    (32, "Families Budget Spreadsheet Template", False, 0),
    (35, "Freelancers Budget Spreadsheet Template", True, 0),
    (36, "Saas Revenue Tracker Spreadsheet for Managers", True, 1),
    (37, "Families Gear Budget Spreadsheet", True, 1),
    (39, "College Student Rent Utilities Kit with College Rent Tracker", True, 1),
    (56, "Applicants Resume Bundle Organizing Job Applications", False, 1),
    (57, "Applicants Resume Bundle Pack", False, 0),
    (58, "Applicants Resume Bundle Organizing Job Applications", False, 1),
    (89, "Applicants Resume Bundle Pack", False, 0),
    (90, "Applicants Resume Bundle Pack", True, 0),
    (110, "Freelancers Small Online Spreadsheet for Freelancers", True, 1),
    (165, "Budget Bundle: 4 Packs in One Download", True, 0),
    (167, "Student Bundle: 3 Packs in One Download", True, 0),
]
NO_COVER = {aid for aid, _n, _v, covers in ROWS if not covers}
SAME_TITLE = {16, 17, 30, 56, 58, 57, 89, 90}


def url(aid):
    return f"{HOST}/l/pack-{aid}"


def product_page(name, covers=1, links=(), published=True, summary="A tidy template."):
    """A product page shaped like Gumroad's public page data (Inertia data-page), only the parts we read."""
    body = "<p>Track your records in one place.</p>" + "".join(f'<p><a href="{link}">link</a></p>' for link in links)
    data = {"component": "Products/Show", "props": {"product": {
        "name": name, "summary": summary, "description_html": body, "is_published": published,
        "covers": [{"id": f"c{i}", "type": "image"} for i in range(covers)]}}}
    return f'<html><body><div id="app" data-page="{html.escape(json.dumps(data), quote=True)}"></div></body></html>'


def api_rows():
    return [{"id": f"id{aid}", "name": name, "short_url": url(aid), "custom_permalink": f"pack-{aid}",
             "published": True} for aid, name, _v, _c in ROWS]


def pages(extra_links=None):
    extra_links = extra_links or {}
    return {url(aid): product_page(name, covers, extra_links.get(aid, ())) for aid, name, _v, covers in ROWS}
