"""Two pins for each free template and each short spreadsheet answer (job V2, path H).

The first shows the whole filled page, the second a large part of it (template) or the three steps (answer). All words come from the
page itself; sentences with a program's name are left out, because pins carry no brand names.
"""
import re

# The pin rules keep the word that names what something costs out of a pin, also in a file name.
OTHER = {'price-comparison': 'Shop Comparison by Unit Cost', 'price-list': 'Cost and Markup List', 'discount': 'Take a Percent Off', 'lookup-function': 'Which Lookup Function Should I Use'}


def _safe(text):
    import pin_ready
    import pin_words
    return ' '.join(s for s in pin_words.sentences(text) if not pin_ready.text_problems(s, 'x', 400))


def _plain(title):
    """Without a program's name; a # at the very beginning would be read as a heading mark."""
    if title.startswith('#'):
        title = 'The sign ' + title.replace(' in a Cell', ' in a cell') if title.startswith('##') else 'The ' + title.replace('Error', 'error')
    return re.sub(r'\bExcel (\w)', lambda m: m[1].upper(), title)


def _first(rows, used, low=14, high=62):
    """The first whole sentence that fits as a headline and is not used yet."""
    import pin_words
    for row in rows:
        s = (pin_words.sentences(_safe(row)) or [''])[0]
        if low <= len(s) <= high and s.lower() not in used:
            return s.rstrip('.')
    return ''


def _head(used, *rows):
    found = next(r for r in rows if r and r.lower() not in used)
    used.add(found.lower())
    used.add(found.lower() + '.')
    return found


def entries():
    import answer_pages as ap
    import pin_words as pw
    import template_pages as tp
    out, used = [], set()
    for i in tp.everything():
        sheet, text, tick = 'blocks' in i, i['page'], i['group'] == 'lists'
        board, title = pw.board_of(i['topic'], i['title'] + ' ' + ' '.join(i['words'])), OTHER.get(i['slug'], i['title'])
        kind = 'Free spreadsheet with an empty tab and the same tab filled with an example.' if sheet else 'Free checklist to print, and a Word file to change it.' if tick else 'Free letter for Word and as a PDF.'
        out.append(pw._pin(f"tpl-{i['slug']}-1", 'templates/' + i['slug'], board, 'v2-page:' + i['slug'], _head(used, title), 'Free spreadsheet, no sign-up' if sheet else 'Free page to print' if tick else 'Free Word file and PDF',
                           title + (': free spreadsheet template with an example' if sheet else ' to print: free PDF and Word file' if tick else ' template: free Word file and PDF'), pw.join(_safe(text['line']), _safe(text['intro']), _safe(text['fill'][0]) if len(_safe(text['line'] + ' ' + text['intro'])) < 60 else '', kind)))
        head = _head(used, _first(text['mistakes'], used), _first(text['fill'], used), 'Three mistakes with a ' + title.lower())
        out.append(pw._pin(f"tpl-{i['slug']}-2", 'templates/' + i['slug'], board, 'v2-large:' + i['slug'], head, 'A mistake to avoid' if any(head in m for m in text['mistakes']) else 'How to begin',
                           f'How to fill in the {title.lower()}, and what to avoid', pw.join(_safe(' '.join(text['fill'])), 'Avoid: ' + _safe(text['mistakes'][0]), _safe(' '.join(text['mistakes'][1:])), 'Print it for free.' if tick else 'Get the template for free.')))
    for a in ap.load():
        title, page = _plain(OTHER.get(a['slug'], a['title'])), 'spreadsheet-help/' + a['slug']
        board = pw.board_of(ap.SHOP[a['topic']], a['title'])
        out.append(pw._pin(f"ans-{a['slug']}-1", page, board, 'v2-grid:' + a['slug'], _head(used, title, 'Spreadsheet: ' + title), 'The formula with an example' if a['copy'] else 'Shown with an example',
                           title + ': short spreadsheet answer', pw.join(_safe(a['first'] + ' ' + a['second']), _safe(a['say']), _safe(a['steps'][0]), 'The page has a small table and a sample file to download.',
                                                                              '' if len(_safe(a['first'] + ' ' + a['second'])) > 50 else 'It shows the formula to copy, each step in order and the mistake that happens most often.')))
        sign, remedy = a['error']
        head = _head(used, sign if len(sign) > 14 and not re.fullmatch(r'If you see \S+', sign) and _safe(sign) else '', _first(a['steps'], used, high=80), f'{title}: 3 steps')
        out.append(pw._pin(f"ans-{a['slug']}-2", page, board, 'v2-steps:' + a['slug'], head, 'The steps and the usual mistake', f'{title}, step by step in a spreadsheet',
                           pw.join(_safe(' '.join(a['steps'])), _safe(sign + ': ' + remedy), '' if len(_safe(' '.join(a['steps']))) > 70 else 'The page shows every step with a small table, the result to compare with and the usual mistake.', 'Free answer with a sample file.')))
    import which_pages
    for i in which_pages.load():
        title, ask = _plain(OTHER.get(i['slug'], i['title'])), i['kind'] == 'ask'
        more = ' '.join(take + ': ' + why for take, why, _l in list(i['results'].values())[:3]) if ask else ' '.join(f'{p}: {a} or {b}.' for p, a, b in i['rows']).replace('?.', '?')
        out.append(pw._pin(f"which-{i['slug']}-1", 'which/' + i['slug'], pw.board_of(i['topic'], i['title'] + ' ' + ' '.join(i['words'])), 'v2-which:' + i['slug'], _head(used, title, title + ', in short'),
                           'Two or three questions, one answer' if ask else 'Side by side, with an example', title + (': a short quiz' if ask else ': side by side with an example'),
                           pw.join(_safe(i['first'] + ' ' + i['second']), _safe(more), _safe(i['mistake'][0] + ': ' + i['mistake'][1]), 'The free page has the whole answer.')))
    return out


def picture(name):
    """The real page behind a pin."""
    from pathlib import Path
    from PIL import Image
    import answer_pages as ap
    import mockups
    import pin_factory
    kind, _, slug = name.partition(':')
    if kind in ('v2-page', 'v2-large'):
        with Image.open(Path(__file__).resolve().parent / 'site_assets' / 'templates' / slug / 'picture.jpg') as opened:
            page = opened.convert('RGB')
        if kind == 'v2-large':
            wide = page.width > page.height
            page = page.crop((0, 0, round(page.width * (.6 if wide else .8)), round(page.height * (.94 if wide else .62))))
            page = page.resize((page.width * 3 // 2, page.height * 3 // 2), Image.Resampling.LANCZOS)
        return page
    if kind == 'v2-which':
        import which_pages
        return which_pages.drawing(which_pages.get(slug))
    a = ap.get(slug)
    if kind == 'v2-steps':
        page = pin_factory.Sheet(900, 1250)
        page.text(_plain(a['title']), 50, 'bold', '#' + ap.COLORS[a['topic']], gap=20)
        page.rule()
        for n, row in enumerate(a['steps'], 1):
            page.text(row, 38, mark=f'{n}.', gap=18)
        page.pair(a['error'][0], a['error'][1], 36)
        return page.done()
    table = ap.cells(a)['Answer']
    page = pin_factory.Sheet(1000, 1250)
    page.text(_plain(a['title']), 50, 'bold', '#' + ap.COLORS[a['topic']], gap=20)
    for ref, formula in ap.formulas(a)[:2]:
        page.text(f'{ref}:  {formula}', 38, 'semibold', gap=14)
    page.y += 10
    columns = [c for c in range(max(c for _r, c in table) + 1)]
    if len(columns) > 5:      # a wide table: the part with the results
        columns = columns[-4:]
    wide, high = 896 / (len(columns) + .5), 74
    draw = page.draw
    for r in range(max(r for r, _c in table) + 1):
        if page.y + high > page.h - 40:
            break
        for n, c in enumerate([-1] + columns):
            x = 52 if c < 0 else 52 + wide * (n - .5)
            value, formula, k, expected = table.get((r, c), (None, None, 't', None))
            side, head = r == 0 or c < 0, k == 'head'
            draw.rectangle((x, page.y, x + (wide / 2 if c < 0 else wide), page.y + high), fill='#e6eae7' if side else '#' + ap.COLORS[a['topic']] if head else '#fff0c2' if formula else '#ffffff', outline='#b9c4be', width=2)
            words = (ap.letter(c) if c >= 0 else '') if r == 0 else str(r) if c < 0 else ap.shown(ap.stored(expected if formula else value, k), k).replace('\n', ', ')
            size = 34
            while size > 20 and mockups.font('semibold', size).getlength(words) > wide - 22:
                size -= 1
            while words and mockups.font('semibold', size).getlength(words) > (wide / 2 if c < 0 else wide) - 14:
                words = words[:-1]
            draw.text((x + 10, page.y + high / 2 - size * .62), words, font=mockups.font('semibold', size), fill='#ffffff' if head else '#1d2b2a')
        page.y += high
    page.y += 26
    page.text(a['second'], 34)
    return page.done()
