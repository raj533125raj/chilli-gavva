"""V4-C-3: the picture guide of an Indian workbook: one A4 file in English, Hindi and Telugu, one Letter file in English.

Two files with exactly these names, because the robot knows "<workbook>-guide-A4.pdf" as the guide of a workbook
(file_facts.workbook_guides); any other PDF would make the pack look like a printable.

Hindi and Telugu letters need a browser, and the robot's computer has none. So the guides are drawn once on a Mac
(python india_guide.py [keys]) and kept in specs/india/guides/; write() only copies them to the buyer files.
guides.json holds a fingerprint of the text each guide was drawn from: a changed workbook needs a new guide (tested).
"""
from __future__ import annotations

import hashlib
import html
import json
import shutil
import sys
import tempfile
from pathlib import Path

import india_draw
import india_kit as kit

STORE = Path(__file__).resolve().parent / 'specs' / 'india' / 'guides'
EDITIONS = ((('en', 'hi', 'te'), 'A4', 'guide-A4'), (('en',), 'Letter', 'guide-Letter'))
PAPER = {'A4': (794, 1122), 'Letter': (816, 1055)}
OWN = {'Quick guide': ('छोटी गाइड', 'చిన్న గైడ్'),
       'The pictures show invented rows. Your file starts empty.': ('चित्रों में बनाई हुई पंक्तियाँ हैं। आपकी फ़ाइल खाली शुरू होती है।', 'బొమ్మల్లో ఉన్నవి కల్పిత వరుసలు. మీ ఫైల్ ఖాళీగా మొదలవుతుంది.'),
       'Column': ('कॉलम', 'కాలమ్'), 'What it is for': ('किस काम का', 'దేనికి')}
CSS = '''@page{size:%s;margin:0}.p{width:%dpx;height:%dpx;padding:0 44px;position:relative;overflow:hidden;page-break-after:always;break-after:page}
.b{margin:0 -44px 18px;padding:20px 44px 16px;background:%s;color:#fff}.b h1{font-size:27px;margin:0;line-height:1.35}.b p{margin:2px 0 0;font-size:14.5px}
h2{font-size:18px;margin:16px 0 5px}p,li{font-size:14.5px;line-height:1.5;margin:3px 0}ol,ul{margin:4px 0;padding-left:24px}
.s{border:1px solid #C9D1D8;margin:7px 0 0;overflow:hidden}table{border-collapse:collapse;width:100%%;margin:0 0 12px}
td,th{font-size:12.5px;line-height:1.42;text-align:left;border-bottom:1px solid #E1E6EA;padding:3.5px 7px;vertical-align:top}th{background:#EEF1F4}
td:nth-child(1){width:26%%;font-weight:700}td:nth-child(2){width:23%%}.f{position:absolute;bottom:16px;left:44px;right:44px;font-size:11px;color:#66727C}'''


def says(text, language):
    if text in OWN:
        return dict(zip(('hi', 'te'), OWN[text])).get(language, text)
    return kit.translate(text, language) or text


def shown_tabs(book):
    """Up to four tabs that explain the workbook: the example log, a list, another log, a calculated tab."""
    first = kit.example_tab_of(book)
    logs = [t for t in book.tabs if t.kind == 'log' and t is not first]
    others = [t for t in book.tabs if t.kind == 'list'][:1] + logs[:1] + [t for t in book.tabs if t.kind in ('months', 'by_month', 'slip')][:1]
    return [first] + others


def pages(book, workbook, language, paper):
    """The guide as a list of page bodies."""
    e, t = html.escape, lambda text: html.escape(says(text, language))
    wide = PAPER[paper][0] - 88

    def shot(name, rows, limit):
        body, w, h = india_draw.sheet(workbook, name, rows=rows, tabs=False)
        scale = min(wide / w, limit / h, 1.15)
        return f'<div class="s" style="width:{w * scale:.0f}px;height:{h * scale:.0f}px"><div style="zoom:{scale:.4f}">{body}</div></div>', h * scale

    def bullets(lines, tag='ul'):
        return f'<{tag}>' + ''.join(f'<li>{t(x)}</li>' for x in lines) + f'</{tag}>'

    def band(title, sub=''):
        return f'<div class="b"><h1>{title}</h1>' + (f'<p>{sub}</p>' if sub else '') + '</div>'
    dash = max(kit.dashboard_layout(book).values()) + 9
    out = [band(t(book.title), t('Quick guide') + ' · ' + t(book.spec['who'])) + f'<h2>{t("How to start")}</h2>' + bullets(kit.GENERAL_STEPS + list(book.spec['steps']), 'ol')
           + f'<h2>{t("On a phone")}</h2>' + bullets(kit.PHONE_STEPS) + f'<h2>{t("Good to know")}</h2>' + bullets(kit.GOOD_TO_KNOW)
           + f'<h2>{t("The tabs of this workbook")}</h2><ul>' + ''.join(f'<li><b>{e(x.name)}</b>: {t(x.about)}</li>' for x in book.tabs) + '</ul>']
    note = t('The pictures show invented rows. Your file starts empty.')
    out.append(band('Dashboard', t('Choose the month in the yellow cell. Everything else fills in by itself.'))
               + f'<p>{note}</p>' + shot('Dashboard', dash, PAPER[paper][1] - 190)[0])
    tabs = shown_tabs(book)
    for pair in (tabs[:2], tabs[2:4]):
        if not pair:
            continue
        body = band(e(' · '.join(x.name for x in pair)), note)
        for tab in pair:
            body += f'<h2>{e(tab.name)}</h2><p>{t(tab.about)}</p>' + shot(tab.name, 26 if tab.kind == 'slip' else 14, 395)[0]
        out.append(body)
    out.append(band('Settings', t('Change the yellow cells first. Every heading, menu and total follows this tab.')) + shot('Settings', 32, PAPER[paper][1] - 170)[0])
    room, body = 0, ''
    for tab in book.tabs:                                  # what every column does
        rows = [(c.name, bool(c.formula), c.help or book.spec.get('help', {}).get(c.name) or ('Fills in by itself.' if c.formula else kit.HELP[c.kind]))
                for c in tab.columns if c.name not in kit.HELPERS]
        if not rows:
            continue
        need = 62 + sum(8 + 18 * max(kit.lines_needed(says(h, language), 50), kit.lines_needed(says(n, language), 24)) for n, _c, h in rows)
        if room < need:
            if body:
                out.append(body)
            body, room = band(t('What every column does')), PAPER[paper][1] - 130
        body += (f'<h2>{e(tab.name)}</h2><table><tr><th>{t("Column")}</th><th></th><th>{t("What it is for")}</th></tr>'
                 + ''.join(f'<tr><td>{t(n)}</td><td>{t("Fills in by itself" if c else "You type")}</td><td>{t(h)}</td></tr>' for n, c, h in rows) + '</table>')
        room -= need
    return out + [body]


def print_of(book):
    """Changes when a word, a column or a tab of the workbook changes."""
    said = [book.title, *book.order] + [says(w, code) for w in book.order for code in ('hi', 'te')]
    return hashlib.sha256('\n'.join(said).encode()).hexdigest()[:16]


def draw(book, folder):
    """Draw the two guides of one workbook (needs a browser)."""
    folder, sizes = Path(folder), []
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='india-guide-') as temp:
        kit.build(book, temp, book.key, guide=False, csv_copies=False)
        books = {code: kit.open_filled(Path(temp) / f'{book.key}.xlsx', book, code) for code, _name in kit.LANGUAGES}
        for languages, paper, ending in EDITIONS:
            body, count = '', 0
            for language in languages:
                bodies = pages(book, books[language], language, paper)
                foot = f'{html.escape(says(book.title, language))} · {paper} · '
                body += ''.join(f'<section class="p">{b}<div class="f">{foot}{n}/{len(bodies)}</div></section>' for n, b in enumerate(bodies, 1))
                count += len(bodies)
            css = CSS % (paper, *(PAPER[paper][0], PAPER[paper][1] - 1), book.accent) + india_draw.SHEET_CSS
            path = india_draw.pdf(india_draw.page(body, css), folder / f'{book.key}-{ending}.pdf')
            sizes.append((path.name, count, path.stat().st_size))
    return sizes


def write(folder, book, name):
    """Copy the stored guides of this workbook next to its file. Returns the file names."""
    folder, base, out = Path(folder), Path(name).stem, []
    for _language, _paper, ending in EDITIONS:
        stored = STORE / f'{book.key}-{ending}.pdf'
        if stored.is_file():
            shutil.copyfile(stored, folder / f'{base}-{ending}.pdf')
            out.append(f'{base}-{ending}.pdf')
    if not out:
        raise RuntimeError(f'no guide is stored for {book.key}: run india_guide.py on a computer with a browser')
    return out


def _one(key):
    import india_books
    book = india_books.book(key, kit.dt.date(2026, 12, 24))
    return key, draw(book, STORE), print_of(book)


def main(keys):
    import os
    from multiprocessing import Pool

    import india_books
    marks = STORE / 'guides.json'
    known = json.loads(marks.read_text()) if marks.is_file() else {}
    todo = [s['key'] for s in india_books.all_books() if not keys or s['key'] in keys]
    with Pool(1 if os.getloadavg()[0] > 40 else 2 if os.getloadavg()[0] > 15 else 3) as pool:
        for key, sizes, mark in pool.imap_unordered(_one, todo):
            known[key] = mark
            print(key, *[f'{pages} pages {size // 1024} KB' for _n, pages, size in sizes], flush=True)
    marks.write_text(json.dumps(dict(sorted(known.items())), indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
