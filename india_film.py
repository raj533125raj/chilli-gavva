"""V4-G: silent films for India, 1080x1920, words in Telugu or Hindi (python india_film.py [names]; needs a browser and ffmpeg).

The browser draws the real workbook before and after its last rows are typed; Pillow lets the rows appear one by one, then the
Dashboard change by itself; short_kinds.encode writes the file. FILMS lists them, STORE keeps the finished ones.
"""
from __future__ import annotations

import html
import sys
import tempfile
import time
from pathlib import Path

import india_art
import india_draw
import india_kit as kit
import short_kinds
from india_film_list import FILMS, STORE

ROWS = 5                                                    # rows typed in the film
OPEN, TYPE, SHOW, END = 2.6, 1.5, 5.2, 3.0                  # seconds: question, each row, dashboard, last card
CALL = {'te': ('ఉచిత ఫైల్', 'లింక్ మా పేజీలో ఉంది'), 'hi': ('मुफ़्त फ़ाइल', 'लिंक हमारे पेज पर है')}
SELF = {'te': 'లెక్క అదే వేసుకుంటుంది', 'hi': 'हिसाब अपने आप होता है'}
WIDE, LEFT, STAGE_TOP = 992, 44, 560


class Film:
    """A clip as short_kinds.encode wants it: .seconds, .frame(t), .key(t)."""

    def __init__(self, name, folder):
        import india_books
        from PIL import Image
        self.key_name, self.language, self.tab, self.cols, self.question, self.doing = FILMS[name]
        self.folder, self.Image = Path(folder), Image
        book = india_books.book(self.key_name, __import__('india_free').DAY)
        self.colour = india_books.spec_of(self.key_name).get('accent', '#0F766E')
        kit.build(book, folder, 'film', guide=False, csv_copies=False)
        count = len(kit.samples(book, book.tab(self.tab)))
        first = count - ROWS + 2                             # sheet row of the first typed row
        books = [kit.open_filled(self.folder / 'film.xlsx', book, self.language, hold=(self.tab, hold)) for hold in (ROWS, 0)]
        self.log = []
        shown = 3                                            # rows that are there already
        for workbook in books:
            body, w, h = india_draw.sheet(workbook, self.tab, rows=shown + ROWS, first_row=first - shown, cols=self.cols, headings=False, tabs=False)
            head, _w, h_head = india_draw.sheet(workbook, self.tab, rows=1, cols=self.cols, headings=False, tabs=False)
            h_log = h + h_head
            self.log.append(self._shot(f'<div style="height:{h_head}px">{head}</div>{body}', w, h_log, 'log'))
        ys = india_draw._geometry(books[1], self.tab, shown + ROWS, first - shown, self.cols)[2]
        self.board = []
        for workbook in books:
            body, w, h = india_draw.sheet(workbook, 'Dashboard', rows=21, cols=6, headings=False, tabs=False)
            self.board.append(self._shot(body, w, h, 'board'))
        self.edges = self._edges(ys, h_log)
        self.heads = {k: self._head(*words) for k, words in {
            'ask': (self.question, ''), 'type': (self.doing, ''), 'show': (SELF[self.language], ''), 'end': CALL[self.language]}.items()}
        self.seconds = OPEN + TYPE * ROWS + SHOW + END
        self._last = None

    def _shot(self, body, w, h, name):
        scale = min(WIDE / w, 960 / h)
        path = self.folder / f'{name}.png'
        india_draw.shoot(india_draw.page(f'<div style="zoom:{scale}">{body}</div>', india_draw.SHEET_CSS), path, w * scale, h * scale)
        return self.Image.open(path).convert('RGB').copy()

    def _edges(self, ys, whole):
        """Top and bottom of the typed rows in the picture: the last rows of the sheet."""
        scale = self.log[1].height / whole
        ends = [self.log[1].height - round((ys[-1] - y) * scale) for y in ys[-ROWS - 1:]]
        return list(zip(ends, ends[1:]))

    def _head(self, big, small):
        e, path = html.escape, self.folder / 'head.png'
        body = (f'<div style="width:1080px;height:1920px;background:{self.colour};color:#fff;position:relative;overflow:hidden"><div style="position:absolute;right:-240px;top:-420px;width:1100px;height:1000px;border-radius:50%;background:#ffffff14"></div>'
                f'<div style="position:absolute;left:52px;right:52px;top:232px;height:300px;display:flex;flex-direction:column;justify-content:center"><div style="font-size:{96 if small else 88}px;font-weight:800;line-height:1.3;text-wrap:balance">{e(big)}</div>'
                + (f'<div style="font-size:54px;font-weight:700;color:#FFD54A;line-height:1.4">{e(small)}</div>' if small else '')
                + f'</div><div style="position:absolute;left:52px;top:1530px;font-size:30px;opacity:.9">{e(india_art.EXAMPLE[self.language])}</div></div>')
        india_draw.shoot(india_draw.page(body), path, 1080, 1920)
        return self.Image.open(path).convert('RGB').copy()

    def texts(self):
        return [self.question, self.doing, SELF[self.language], *CALL[self.language]]

    def _stage(self, back, picture):
        out = back.copy()
        top = STAGE_TOP + max(0, (940 - picture.height) // 2)
        out.paste(self.Image.new('RGB', (picture.width + 16, picture.height + 16), (255, 255, 255)), (LEFT - 8, top - 8))
        out.paste(picture, (LEFT, top))
        return out, top

    def key(self, t):
        typing = t - OPEN
        if t < .5:
            return ('in', round(t, 2))
        if t < OPEN:
            return 'ask'
        if typing < TYPE * ROWS:
            row, part = divmod(typing / TYPE, 1)
            return ('type', int(row), min(1, round(part / .7, 2)))
        rest = typing - TYPE * ROWS
        if rest < SHOW:
            return ('show', round(max(0, min(1, (rest - 1.0) / .8)), 2))
        return ('end', round(min(1, (rest - SHOW) / .4), 2))

    def frame(self, t):
        from PIL import ImageDraw
        key = self.key(t)
        if key == 'ask' or key[0] == 'in':
            return self._stage(self.heads['ask'], self.board[1])[0]
        if key[0] == 'type':
            _k, row, part = key
            picture = self.log[0].copy()
            for n in range(row):
                top, bottom = self.edges[n]
                picture.paste(self.log[1].crop((0, top, picture.width, bottom)), (0, top))
            top, bottom = self.edges[row]
            wide = round(picture.width * part)
            if wide:
                picture.paste(self.log[1].crop((0, top, wide, bottom)), (0, top))
            ImageDraw.Draw(picture).rectangle((1, top, picture.width - 2, bottom - 1), outline=(255, 160, 0), width=5)
            return self._stage(self.heads['type'], picture)[0]
        if key[0] == 'show':
            return self._stage(self.heads['show'], self.Image.blend(self.board[0], self.board[1], key[1]))[0]
        return self.Image.blend(self._stage(self.heads['show'], self.board[1])[0], self._stage(self.heads['end'], self.board[1])[0], key[1])


def make(name, folder=STORE):
    """One film. Returns (file, seconds of film, seconds of work, bytes)."""
    from tools.short_video import ffmpeg_path
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError('no ffmpeg: name it in SHORT_VIDEO_FFMPEG')
    begin, folder = time.time(), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='india-film-') as temp:
        film = Film(name, temp)
        path = short_kinds.encode(film, folder / f'{name}.mp4', ffmpeg)
        look = short_kinds.stills(film, 6)
    return path, film.seconds, time.time() - begin, path.stat().st_size, look


if __name__ == '__main__':
    for wanted in sys.argv[1:] or FILMS:
        done, length, work, size, _look = make(wanted)
        print(f'{done.name}: {length:.1f} s long, made in {work:.0f} s, {size // 1024} KB', flush=True)
