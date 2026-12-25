"""V4-Z-1: shop pictures of the Indian workbooks show their own invented rows (a kirana shop sells rice, not candles).

book_of(tabs, year)     the workbook that has exactly these tabs, or None
example(book)           {(tab, cell): value} for cover_sheet (the approved shop look); also sets the day of the example
pages(folder, facts)    real tabs for mockups (the plain look), [] for every other product
Both are asked by the two drawing files through docs/V4-HANDOFF-shop-pictures.patch. Pillow is enough, no browser.
"""
import datetime as dt
from pathlib import Path


def book_of(tabs, year=None):
    import india_books
    import india_kit
    for spec in india_books.all_books():
        names = {t.name for t in spec['tabs']} | {'Start Here', 'Dashboard', 'Settings', 'Example', 'Instructions', 'Words'}
        if set(tabs) - {'Holidays'} == names:
            first = spec.get('first_month', 4)
            month = (first + 7) % 12 + 1                                 # the ninth month of the book: the year is well filled
            start = int(year or dt.date.today().year)
            return india_kit.Book(spec, dt.date(start + (month < first), month, 20))
    return None


def example(sheet_book):
    """sheet_book: an open sheet_check.Book. {} when it is not one of ours."""
    import india_kit
    year = sheet_book.cells.get(('Settings', 'B4'), {}).get('value')
    book = book_of(list(sheet_book.sheets), year if isinstance(year, (int, float)) and 2000 < year < 2200 else None)
    if book is None:
        return {}
    sheet_book.today = book.today
    return {(tab, cell): (value - sheet_book.epoch).days if isinstance(value, dt.date) else value for tab, cell, value in india_kit.typed(book)}


def pages(folder, facts):
    """Dashboard, the example log, a list and another log, filled with invented rows."""
    import india_guide
    import india_kit
    import mockups
    import sheet_check
    import sheet_picture
    found = facts.get('xlsx') or []
    if len(found) != 1:
        return []
    path = Path(folder) / found[0]
    try:
        file = sheet_check.Book(path)
    except (KeyError, ValueError, OSError):      # not one of ours: the other picture makers decide about such a file
        return []
    year = file.cells.get(('Settings', 'B4'), {}).get('value')
    book = book_of(list(file.sheets), year)
    if book is None:
        return []
    filled = india_kit.open_filled(path, book)

    def picture(parts):
        """An upright white page with one or two tabs below each other, each with its name."""
        from PIL import Image
        paper, y = Image.new('RGB', (850, 1100), '#FFFFFF'), 26
        for name, rows in parts:
            y = _name(paper, name, y)
            shot = sheet_picture.render(filled, name, rows=rows, cols=6 if name == 'Dashboard' else sum(c.name not in india_kit.HELPERS for c in book.tab(name).columns) or None, scale=1.5, charts=False, tab_bar=False, headings=False)
            shot = shot.convert('RGB').resize((798, round(shot.height * 798 / shot.width)))
            paper.paste(shot, (26, y))
            y += shot.height + 26
        return paper

    def page(parts, lines):
        name = parts[0][0]
        return {'number': None, 'title': f'{name} tab', 'kind': 'sheet', 'bullets': lines, 'picture': lambda h: mockups._fit_height(picture(parts), h)}
    out = [page([('Dashboard', india_kit.dashboard_layout(book)['months'] + 14)], ['The month you choose, added up', 'English, Hindi and Telugu', 'Example with invented rows'])]
    tabs = india_guide.shown_tabs(book)
    for tab, below in ((tabs[0], tabs[1]), (tabs[2 % len(tabs)], tabs[-1])):
        names = [c.name for c in tab.columns if not c.formula][:3]
        out.append(page([(tab.name, 16), (below.name, 14)], [f'You type: {", ".join(names)}', 'Grey columns fill in by themselves', 'Example with invented rows']))
    return out


def _name(paper, name, y):
    import mockups
    from PIL import ImageDraw
    ImageDraw.Draw(paper).text((26, y), name, font=mockups.font('bold', 27), fill='#1F2933')
    return y + 42
