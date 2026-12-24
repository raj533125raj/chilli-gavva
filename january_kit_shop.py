"""U6-E-1: the "Free January Kit": five ready pages (2027 calendar, goal page, budget, habit grid, week plan) in A4 and US Letter.

It is the ONE free sample of a listed budget, planner or habit pack, so it uses the same guarded way, the same daily places and
the same checks as every other sample. Only with /samples on, only from 10 December to 31 January, only once per year.
The pages come from the free printables of our own site; no page of a paid pack is given away.
"""
import datetime as dt
import re

import pdf_design

PAGES = ('2027 calendar', 'Goal page', 'Monthly budget', 'Habit grid', 'Week planner')
LETTER = 'sample-letter.pdf'
FITS = r'budget|bills|planner|habit|goal|saving|debt'


def year(now=None):
    import gumroad_autolist as auto
    day = dt.date.fromisoformat(auto.local_day(now))
    made = day.year + 1 if day.month == 12 and day.day >= 10 else day.year if day.month == 1 else None
    return made if made == 2027 else None           # the calendar page is drawn for 2027 only


def niche(made):
    return f'january-kit-{made}'


def is_kit(aid, db_path=None):
    import gumroad_samples
    return any(r['aid'] == aid and r['niche'].startswith('january-kit-') for r in gumroad_samples.rows(db_path))


def parent_for(db_path=None, now=None):
    """The pack number the kit leads to (a listed pack without a sample), or None."""
    import gumroad_autolist as auto
    import sample_plan
    if auto.get(sample_plan.SWITCH, False, db_path) is not True or not year(now):
        return None
    import gumroad_samples
    taken = {r['parent'] for r in gumroad_samples.rows(db_path)}
    return next((aid for aid, title in sample_plan.missing(db_path, now) if aid not in taken and re.search(FITS, title, re.I) and 'bundle' not in title.lower()), None)


def live_url(db_path=None):
    """For the website page of the kit: its public address once it is listed, else ''."""
    import gumroad_autolist as auto
    import gumroad_samples
    records = auto.records(db_path)
    return next((str(records[r['aid']].get('url') or '') for r in gumroad_samples.rows(db_path) if r['niche'].startswith('january-kit-')
                 and (records.get(r['aid']) or {}).get('state') == 'listed'), '')


def make(path, size, full_title, link):
    """Five pages and one closing page. Returns the page names."""
    import free_printables as fp
    pdf = fp.draw_calendar(size)
    for draw in (fp.draw_goal, fp.draw_budget, fp.draw_habit, fp.draw_week):
        pdf.pages.append(draw(size).pages[0])
    pdf.auto_notes = False
    pdf.new_page()
    pdf.fill(0, pdf.h - 105, pdf.w, 105, '#264b49')
    pdf.text(42, pdf.h - 65, 'WHEN JANUARY IS FULL', 22, bold=True, color='#ffffff')
    y = pdf.h - 150
    for text in ('Print the pages again for February. They are yours for personal use.', 'If you want to go further, this is the full pack:'):
        pdf.text(42, y, text, 12)
        y -= 24
    y -= 10
    for line in pdf_design.wrap_text(full_title, 20, pdf.w - 84, bold=True):
        pdf.text(42, y, line, 20, bold=True, color='#264b49')
        y -= 28
    if link:
        pdf.text(42, y - 4, link, pdf_design.fit_text(link, 12, pdf.w - 84, min_size=5)[1])
        y -= 30
    pdf.save(str(path), title='Free January 2027 Kit')
    return list(PAGES)


def title():
    return 'Free January 2027 Kit: Printable PDF Pages, A4 and US Letter'


OPENING = 'Start January with clean pages: a 2027 calendar, a goal page, a monthly budget, a habit grid and a week planner.'


def description():
    return (OPENING + ' It is a PDF: the kit pages, and a last page that names a full pack. '
            'Print the whole kit, or only the page you need today, and print it again every month. '
            'sample.pdf is for A4 paper and ' + LETTER + ' is for US Letter paper. PDF page count: 6. '
            'No sign-up is needed beyond the normal checkout of this shop. Personal use only; do not resell or share.')
