"""U4-A: what the pen writes on the free one-page printables of our site (free_printables.py, A4), item by item.

The page itself is the real PDF a visitor can download; only the pen writing is added, with made-up entries.
fill(slug) -> [item] in PDF points (y from the bottom): ('write', x, y, text, size) · ('colour', x, y, w, h) · ('tick', x, y, size)
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGES = ROOT / 'site_assets' / 'printables'
W, H, M = 595.28, 842.0, 42
WIDE = W - 2 * M
TOP = 726.0                                    # first line under the coloured title band (pdf_design._header, one-line title)


def path(slug):
    return PAGES / (('calendar-2027-monday' if slug == 'calendar-2027' else slug) + '-A4.pdf')


def _write(x, y, text, size=6.6):
    return ('write', x, y, text, size)


def _table(top, bottom, rows, shares):
    """(row height, left edges) of a free_printables table."""
    edges, x = [], M
    for share in shares:
        edges.append(x)
        x += WIDE * share / sum(shares)
    return (top - 20 - bottom) / rows, edges


def habit_grid():
    line, cell = (674 - 190) / 12, (WIDE - 118) / 31
    out = [_write(M + 42, TOP - 11, 'January')]
    done = {'Walk 10 min': '1111011110110', 'Read 5 pages': '1011101111011', 'Water first': '1101111011111', 'Bed by 11': '0110111101101'}
    for r, (name, days) in enumerate(done.items()):
        out.append(_write(M + 3, 674 - r * line - 25, name, 7.6))
        out += [('colour', M + 118 + d * cell + 1, 674 - (r + 1) * line + 2, cell - 2, line - 4) for d, on in enumerate(days) if on == '1']
    return out


def monthly_budget():
    top, out = TOP - 30, [_write(M + 42, TOP - 11, 'January')]
    row, e = _table(top, top - 20 - 84, 4, (4, 2, 2))
    base = lambda t, r, h: t - 20 - (r + 1) * h + 6
    for r, (name, plan, real) in enumerate((('Pay day', '2,150', '2,150'), ('Weekend job', '180', '205'))):
        out += [_write(e[0] + 8, base(top, r, row), name), _write(e[1] + 10, base(top, r, row), plan), _write(e[2] + 10, base(top, r, row), real)]
    top = top - 20 - 84 - 14
    row, e = _table(top, top - 20 - 168, 8, (3, 1, 2, 2))
    for r, (due, plan, real) in enumerate((('1', '850', '850'), ('5', '70', '64'), ('8', '35', '35'), ('12', '55', '55'))):
        out += [_write(e[1] + 10, base(top, r, row), due), _write(e[2] + 10, base(top, r, row), plan), _write(e[3] + 10, base(top, r, row), real)]
    return out


def week_planner():
    out = [_write(M + 48, TOP - 11, '4 January')]
    top = TOP - 30
    out += [('tick', M + 1, top - 20 - 21 * (n + 1) + 4, 8) for n in range(1)]
    for n, text in enumerate(('Send the report', 'Call the dentist', 'Two evening walks')):
        out.append(_write(M + 22, top - 20 - 21 * (n + 1) + 4, text, 7))
    top -= 100
    bw, bh = (WIDE - 12) / 2, (top - 48 - 36) / 4
    for n, lines in enumerate((('Report: first page', 'Buy milk'), ('Gym 18:00',), ('Report: finish it',), ('Dentist call', 'Walk with Sam'))):
        x, y = M + (n % 2) * (bw + 12), top - (n // 2) * (bh + 12)
        out += [_write(x + 14, y - 22 - 21 * (k + 1) + 4, text, 7) for k, text in enumerate(lines)]
    return out


def bill_list():
    rows = int((TOP - 70) // 26)
    row, e = _table(TOP, 50, rows, [7, 3, 3.4] + [1.15] * 12)
    out = []
    for r, (name, day, amount, paid) in enumerate((('Rent', '1', '850', 3), ('Phone', '8', '35', 3), ('Electricity', '12', '64', 2), ('Internet', '15', '40', 2),
                                                   ('Insurance', '20', '48', 2), ('Bus pass', '28', '52', 2))):
        y = TOP - 20 - (r + 1) * row + 7
        out += [_write(e[0] + 8, y, name, 7.6), _write(e[1] + 16, y, day, 7.6), _write(e[2] + 12, y, amount, 7.6)]
        out += [('tick', e[3 + m] + 3, y, 9) for m in range(paid)]
    return out


def debt_chart():
    top = TOP - 60
    step, x = (top - 70) / 20, M + 34
    wide = WIDE * .4 - 34
    out = [_write(M + 34, TOP - 11, 'Blue card'), _write(M + 367, TOP - 11, '2,000')]
    left = M + WIDE * .4 + 22
    share = (WIDE - WIDE * .4 - 22) / 7
    rows = int((top - 8 - 20 - 50) // 21)
    row = (top - 8 - 20 - 50) / rows
    paid = [('4 Jan', '100', '1,900', 1), ('18 Jan', '200', '1,700', 2), ('1 Feb', '100', '1,600', 1), ('15 Feb', '300', '1,300', 3), ('1 Mar', '200', '1,100', 2)]
    n = 0
    for r, (day, amount, rest, steps) in enumerate(paid):
        y = top - 28 - (r + 1) * row + 6
        out += [_write(left + 5, y, day, 6.6), _write(left + 2 * share + 8, y, amount, 6.6), _write(left + 4 * share + 8, y, rest, 6.6)]
        n += steps
    return out + [('colour', x + 2, 50 + k * step + 2, wide - 4, step - 4) for k in range(n)]      # first the list, then the colours: the camera moves once


def goal_page():
    out = [_write(M + 4, TOP - 44 + 5, 'Play three songs on the guitar', 8)]
    top, half = TOP - 86, (WIDE - 20) / 2
    out += [_write(M + 4, top - 44 + 5, 'Music calms me', 7.2), _write(M + half + 24, top - 44 + 5, 'I play for Mum in May', 7.2)]
    top -= 112
    row, e = _table(top, 190, int((top - 210) // 27), (6, 2, 2))
    for r, (what, day, done) in enumerate((('New strings', '6 Jan', '✓'), ('Four chords, ten minutes a day', '31 Jan', '✓'), ('First song, slowly', '20 Feb', ''), ('Second song', '20 Mar', ''))):
        y = top - 20 - (r + 1) * row + 8
        out += [_write(e[0] + 8, y, what, 7.4), _write(e[1] + 10, y, day, 7.4)] + ([_write(e[2] + 24, y, done, 8)] if done else [])
    return out


def study_timetable():
    top = TOP - 30
    row, e = _table(top, 170, 14, [1.2] + [2] * 7)
    out = [_write(M + 36, TOP - 11, 'Spring')]
    for day, hour, text in ((0, 0, 'Maths'), (0, 1, 'Maths'), (1, 0, 'English'), (2, 1, 'Biology'), (3, 0, 'Maths'), (4, 2, 'History'), (0, 4, 'Study'), (2, 4, 'Study'), (4, 4, 'Study'), (1, 3, 'Lunch')):
        x, y = e[day + 1], top - 20 - (hour + 1) * row
        if text == 'Study':
            out.append(('colour', x + 1, y + 1, e[2] - e[1] - 2, row - 2))
        out.append(_write(x + 5, y + 10, text, 6.8))
    return out


def job_list():
    row, e = _table(TOP, 170, int((TOP - 190) // 27), (1.5, 3, 3, 2.4, 2, 2))
    out = []
    for r, line in enumerate((('4 Jan', 'Hill Books', 'Shop help', 'Window', '11 Jan', 'Sent'), ('6 Jan', 'City Library', 'Assistant', 'Website', '13 Jan', 'Call'),
                              ('9 Jan', 'Green Cafe', 'Barista', 'A friend', '16 Jan', 'Sent'))):
        y = TOP - 20 - (r + 1) * row + 9
        out += [_write(e[k] + 4, y, text, 6.0) for k, text in enumerate(line)]
    return out


def cleaning_list():
    step = min(32, (TOP - 94) / 18.4)
    x2 = M + (WIDE - 24) / 2 + 24
    y = lambda n: TOP - 20 - step * (n + 1) + 4
    out = [('tick', M + 1, y(n), 11) for n in range(4)] + [_write(M + 20, y(5), 'Feed the cat', 7.4)]
    return out + [('tick', x2 + 1, y(n), 11) for n in range(2)] + [_write(x2 + 20, y(5), 'Sort the post', 7.4)]


def savings_chart():
    top = TOP - 30
    cw, ch = WIDE / 6, (top - 112) / 9
    out = [_write(M + 64, TOP - 11, 'Summer trip')]
    for n in range(22):
        out.append(('colour', M + n % 6 * cw + 5, top - (n // 6 + 1) * ch + 5, cw - 10, ch - 10))
    return out


FILLS = {'habit-grid': habit_grid, 'monthly-budget': monthly_budget, 'week-planner': week_planner, 'bill-list': bill_list, 'debt-payoff-chart': debt_chart,
         'goal-page': goal_page, 'study-timetable': study_timetable, 'job-application-list': job_list, 'cleaning-list': cleaning_list,
         '52-week-savings-chart': savings_chart}


WHOLE = ('debt-payoff-chart',)                             # its colours are at the bottom: the first picture shows the whole page
CLOSE = {'debt-payoff-chart': (256, 88)}               # where the close look of a finished page begins (points from the left and the top)


def close(slug):
    return CLOSE.get(slug, (30, 84))


def fill(slug):
    return FILLS[slug]()
