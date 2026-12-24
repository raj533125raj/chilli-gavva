"""free-templates/README.md: the shelf of the free files on GitHub (job V2, path G).

Every picture downloads the file from this repository, so it works from the first day. A page of our site is linked only when it is
online (state of template_plan), never before. Refresh:  python3 template_readme.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / 'free-templates' / 'README.md'
SITE = 'https://raj533125raj.github.io/chilli-gavva'
COLUMNS = 3


def _cell(item, online):
    slug = item['slug']
    end = '.xlsx' if 'blocks' in item else '.docx'
    folder = f'../site_assets/templates/{slug}'
    more = [f'[Excel]({folder}/{slug}.xlsx?raw=true)'] if end == '.xlsx' else [f'[Word]({folder}/{slug}.docx?raw=true)', f'[PDF A4]({folder}/{slug}-A4.pdf)', f'[PDF Letter]({folder}/{slug}-Letter.pdf)']
    if 'templates/' + slug in online:
        more.insert(0, f'[How to use it]({SITE}/templates/{slug}/)')
    return (f'<a href="{folder}/{slug}{end}?raw=true"><img src="{folder}/card.jpg" width="240" alt="{item["title"]}"></a><br>**{item["title"]}**<br>'
            + item['page']['line'].replace('|', '/') + '<br>' + ' · '.join(more))


def text(online=()):
    import answer_pages
    import template_pages as tp
    items = tp.everything()
    sheets, letters = sum('blocks' in i for i in items), sum('blocks' not in i for i in items)
    names = {g: n for g, n in tp.GROUPS}
    order = [g for g in ('money', 'work', 'school', 'home', 'events', 'letters', 'lists') if g in names]
    out = ['# Free templates for Excel, LibreOffice, Google Sheets and Word', '',
           f'{sheets} spreadsheets and {letters} letters, forms and checklists, free for personal use. Each spreadsheet has an empty tab and the same tab filled with an example. '
           'Each letter comes as a Word file and as a PDF in A4 and US Letter. No sign-up, no macros, no locked cells.', '',
           'Click on a picture to download the file.' + (f' The newest ones, with short instructions, are on [our template page]({SITE}/templates/).' if 'templates' in online else ''), '',
           ' · '.join(f'[{names[g]}](#{re.sub(r"[^a-z -]", "", names[g].lower()).replace(" ", "-")})' for g in order), '']
    for group in order:
        rows = [i for i in items if i['group'] == group]
        out += [f'## {names[group]}', '', '| ' + ' | '.join([' '] * COLUMNS) + ' |', '|' + ' :---: |' * COLUMNS]
        for n in range(0, len(rows), COLUMNS):
            cells = [_cell(i, online) for i in rows[n:n + COLUMNS]]
            out.append('| ' + ' | '.join(cells + [' '] * (COLUMNS - len(cells))) + ' |')
        out.append('')
    help_rows = [a for a in answer_pages.load() if 'spreadsheet-help/' + a['slug'] in online]
    if help_rows:
        out += ['## Short spreadsheet answers', ''] + [f'- [{a["title"]}]({SITE}/spreadsheet-help/{a["slug"]}/)' for a in help_rows] + ['']
    import es_pages
    out += ['## Plantillas en español', '', 'Las mismas hojas con todo en español: títulos, menús y ejemplo.', '']
    out += [f'- [{i["title"]}](../site_assets/es/{i["slug"]}/{i["slug"]}.xlsx?raw=true): {i["page"]["line"]}' for i in es_pages.load()] + ['']
    out += ['## Open them in Google Sheets', '', 'Download the file, open Google Drive, and drag the file into the window. Then open it with Google Sheets.', '',
            '## Licence', '', 'Use the files for yourself, your family, your class, your club or your own small business. You may change them and print them as often as you like. '
            'Please do not sell them and do not upload them somewhere else as your own; a link to this page is welcome.', '',
            'The letters are simple patterns, not legal advice. All names and numbers in the examples are made up.', '',
            f'Made by [Chilli Gavva]({SITE}/).', '']
    return '\n'.join(out)


def write(db_path=None):
    import gumroad_autolist as auto
    import template_plan as plan
    new = text(auto.get(plan.STATE_KEY, {}, db_path) or {})
    if not TARGET.is_file() or TARGET.read_text(encoding='utf-8') != new:
        TARGET.parent.mkdir(exist_ok=True)
        TARGET.write_text(new, encoding='utf-8')
        return True
    return False


if __name__ == '__main__':
    print('new list written' if write() else 'nothing new', file=sys.stderr)
