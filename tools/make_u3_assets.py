"""Make the committed files of job U3 (site_assets/): calendar PDFs with their pictures. Needs Pillow and Poppler.

    python3 tools/make_u3_assets.py              # everything
    python3 tools/make_u3_assets.py calendars
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]

from PIL import Image, ImageDraw  # noqa: E402

import make_site_assets as base  # noqa: E402

OUT = base.OUT


def shot(pdf, page=1, dpi=150):
    """One page of a PDF as a picture."""
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / 'p'
        subprocess.run(['pdftoppm', '-png', '-singlefile', '-f', str(page), '-r', str(dpi), str(pdf), str(target)], check=True, timeout=60)
        with Image.open(str(target) + '.png') as opened:
            return opened.convert('RGB')


def framed(page, size, path):
    small = page.resize(size, Image.Resampling.LANCZOS)
    ImageDraw.Draw(small).rectangle((0, 0, size[0] - 1, size[1] - 1), outline='#cfd8d2')
    small.save(path, 'JPEG', quality=82, optimize=True, progressive=True)


def share_picture(name, kind, title, line, topic, page):
    """1200 x 630: the words on the left, the real page on the right."""
    image, draw = base.base_card(kind, title, line, topic)
    room = (570, 530)
    scale = min(room[0] / page.width, room[1] / page.height)
    sheet = page.resize((round(page.width * scale), round(page.height * scale)), Image.Resampling.LANCZOS)
    x, y = 590 + (room[0] - sheet.width) // 2, (630 - sheet.height) // 2
    draw.rectangle((x + 8, y + 8, x + sheet.width + 8, y + sheet.height + 8), fill='#101817')
    image.paste(sheet, (x, y))
    return base.save(image, name)


def make_calendars():
    import calendar_pages as cp
    folder = OUT / cp.ROOT
    folder.mkdir(parents=True, exist_ok=True)
    made = cp.files()
    with tempfile.TemporaryDirectory() as temp:
        def one(name):
            raw = Path(temp) / (name + '.pdf')
            made[name][1]().save(str(raw), title=name.replace('-', ' '))
            base.shrink_pdf(raw, folder / (name + '.pdf'), name)
        with ThreadPoolExecutor(4) as pool:   # the work is done by pdftocairo, so a few threads are enough
            list(pool.map(one, made))
    for old in folder.glob('*.pdf'):
        if old.stem not in made:
            old.unlink()
    page = shot(folder / '2027-year-sunday-Letter.pdf')
    framed(page, (600, 776), folder / '2027-year.jpg')
    share_picture('calendar-year', 'FREE PRINTABLE', '2027 calendars', 'Year, three months or one month a page. With holidays.', 'planners-2027', page)

    def pictures(slug, name):
        page = shot(folder / f'{slug}-2027-sunday-Letter.pdf')
        framed(page, (800, 618), folder / f'{slug}-2027.jpg')
        share_picture('calendar-' + slug, 'FREE PRINTABLE', name + ' 2027', 'One page with big boxes. Sunday or Monday start.', 'planners-2027', page)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(pictures, cp.SLUGS, cp.MONTHS))
    return list(made)


STEPS = {'calendars': make_calendars}


def main(argv):
    for name in argv or STEPS:
        print(name, len(STEPS[name]()), 'files', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
