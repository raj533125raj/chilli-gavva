"""U4-A: four kinds of short video that people watch to the end, drawn picture by picture from REAL sheets and pages.

  sheet(...)   "it fills itself": rows are typed into the real workbook, its total and a chart move with every row
  before(...)  before | after: a messy note, then the finished tab or page
  tips(...)    three tips, each with a drawn example
  page(...)    the pen fills one real printable page

Every clip starts and ends with the finished result, so the last second leads into the first. 1080x1920, 30 pictures a
second, no sound of any kind. Big words stay between y=220 and y=1500: the phone apps cover the rest.
A clip has .seconds and .frame(t); encode(clip, file, ffmpeg) pipes the pictures straight into ffmpeg (no picture files).
Entries on the sheets and pages are made up; caption texts say so.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import short_hand as hand

SIZE = (1080, 1920)
FPS = 30
PAD, TOP, BOTTOM = 40, 220, 1500             # words stay inside TOP..BOTTOM
STAGE = (PAD, 500, SIZE[0] - PAD, 1490)      # where the sheet or page is
MIN_WORDS = 64                               # smallest words on the video (pixels)
MIN_SECONDS, MAX_SECONDS = 12, 22
MAX_BYTES = 15 * 1024 * 1024
PEN, MARKER, YELLOW = (28, 62, 150), (255, 205, 92), (255, 214, 82)
COLOURS = {'budget': ((20, 96, 66), (225, 244, 234)), 'debt': ((26, 70, 122), (226, 237, 248)), 'calendar': ((150, 56, 30), (252, 234, 224)),
           'habits': ((116, 44, 104), (248, 232, 244)), 'resume': ((22, 84, 104), (224, 240, 245)), 'study': ((74, 54, 138), (237, 232, 250)),
           'shop': ((122, 66, 22), (250, 238, 226))}                  # one strong colour per topic: seven videos side by side look different
WHITE, INK, SOFT = (255, 255, 255), (27, 34, 48), (226, 232, 236)


def _kit():
    from PIL import Image, ImageChops, ImageDraw
    import channel_art
    import reel_frames
    return Image, ImageChops, ImageDraw, channel_art, reel_frames


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, start, end):
    """0 before start, 1 after end, soft in between."""
    return ease((t - start) / (end - start)) if end > start else float(t >= end)


def even_rows(rf, text, font, width):
    """The same number of rows as normal wrapping, but no single short word alone in the last row."""
    rows = rf.wrap_text(text, font, width)
    if len(rows) < 2:
        return rows
    narrow = width
    while narrow > width * .45:
        tried = rf.wrap_text(text, font, narrow - 20)
        if len(tried) != len(rows) or max(rf.text_w(r, font) for r in tried) > width:
            break
        rows, narrow = tried, narrow - 20
    return rows


class Clip:
    """The background and the big words; a kind draws its stage into it."""
    seconds = 15.0

    def __init__(self, about, words):
        Image, _chops, ImageDraw, art, rf = _kit()
        _key, _label, self.dark, self.light, _rx = art.topic(about)
        self.dark, self.light = COLOURS.get(about, (self.dark, self.light))
        self.words = words                                   # [(start second, text)], first one from 0
        base = Image.new('RGB', SIZE, self.dark)
        draw = ImageDraw.Draw(base)
        glow = tuple(min(255, c + 18) for c in self.dark)
        draw.ellipse((SIZE[0] * .35, -420, SIZE[0] * 1.5, 760), fill=glow)
        draw.ellipse((-420, 1330, 620, 2300), fill=glow)
        self.back = base
        self._heads = {text: self._head(text) for _start, text in words}

    def _head(self, text):
        """The background with one headline: as big as fits, never under MIN_WORDS, never cut."""
        _Image, _chops, ImageDraw, _art, rf = _kit()
        room = STAGE[1] - TOP - 28
        for size in range(112, MIN_WORDS - 1, -4):
            font = rf.get_font('bold', size)
            rows = even_rows(rf, text, font, SIZE[0] - 2 * 56)
            if len(rows) * size * 1.14 <= room and max(rf.text_w(r, font) for r in rows) <= SIZE[0] - 2 * 56:
                break
        else:
            raise ValueError('headline too long: ' + text)
        image = self.back.copy()
        draw = ImageDraw.Draw(image)
        y = TOP + (room - len(rows) * size * 1.14) / 2
        for n, row in enumerate(rows):
            draw.text((56, y), row, font=font, fill=YELLOW if n == len(rows) - 1 and len(rows) > 1 else WHITE)
            y += size * 1.14
        return image

    def text_at(self, t):
        return [text for start, text in self.words if t >= start][-1]

    def canvas(self, t):
        return self._heads[self.text_at(t)].copy()

    def key(self, t):
        """Two moments with the same key look the same (the picture is drawn only once)."""
        return t

    def texts(self):
        return [text for _start, text in self.words]


def _card(image, box, fill=WHITE, radius=26):
    _Image, _chops, ImageDraw, _art, _rf = _kit()
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((box[0] + 8, box[1] + 12, box[2] + 8, box[3] + 12), radius, fill=tuple(int(c * .55) for c in image.getpixel((4, 1000))))
    draw.rounded_rectangle(box, radius, fill=fill)
    return draw


def _pen(draw, x, y, grow=1.0):
    """A simple pen whose tip is at (x, y)."""
    at = lambda px, py: (x + px * grow, y + py * grow)
    draw.polygon([at(16, -30), at(34, -16), at(150, -176), at(124, -196)], fill=(38, 46, 62))
    draw.polygon([at(124, -196), at(150, -176), at(166, -198), at(140, -218)], fill=YELLOW)
    draw.polygon([at(0, 0), at(16, -30), at(34, -16)], fill=(240, 208, 160))
    draw.polygon([at(0, 0), at(5, -10), at(11, -5)], fill=PEN)


# ---- real workbooks ------------------------------------------------------------------------------------------
class Sheet:
    """The first rows of one tab of a real .xlsx (our deep workbooks). The made-up rows come from the workbook's own Example tab."""
    ROWS = 6

    def __init__(self, path, wide=1000, rows=None):
        import sheet_check
        import sheet_picture
        self.sp, self.sc = sheet_picture, sheet_check
        self.book = sheet_picture.Workbook(path)
        if 'Example' not in self.book.tabs:
            raise ValueError('no Example tab')
        self.tab = str(self.book.value('Example', 'A1') or '').partition('Example: ')[2]
        if self.tab not in self.book.tabs:
            raise ValueError('Example tab names no tab')
        cells = self.book.book.cells
        heads = lambda sheet, row: {str(c['value']): self.sc.split_ref(ref)[0] for (s, ref), c in cells.items()
                                    if s == sheet and self.sc.split_ref(ref)[1] == row and c['value']}
        shown, real = heads('Example', 3), heads(self.tab, 1)
        self.names = {c: n for n, c in real.items()}
        typed = [n for n in shown if n in real and not (cells.get((self.tab, self.sc.column(real[n]) + '2')) or {}).get('formula')]
        self.count = rows or self.ROWS
        self.rows = []
        for r in range(4, 4 + self.count):
            row = {real[n]: cells.get(('Example', self.sc.column(shown[n]) + str(r)), {}).get('value') for n in typed}
            if not any(v not in (None, '') for v in row.values()):
                break
            if any(re.match(r'Rent\b', str(v)) for v in row.values()):      # made-up rows: the rent is never the smallest bill
                row = {c: 280 if isinstance(v, (int, float)) and re.search(r'(?i)amount', self.names[c]) else v for c, v in row.items()}
            self.rows.append(row)
        if len(self.rows) < 5:
            raise ValueError('too few example rows')
        self.count = len(self.rows)
        self._choose()
        self.wide = wide
        self._entities()
        self.states = [self._state(k) for k in range(self.count + 1)]

    @staticmethod
    def tabs(path):
        import xml.etree.ElementTree as ET
        import zipfile
        with zipfile.ZipFile(path) as archive:
            return [node.get('name') for node in ET.fromstring(archive.read('xl/workbook.xml')).iter() if node.tag.endswith('}sheet')]

    def _choose(self):
        """The columns the phone shows: what it is (one or two), its number, and the running total when there is one."""
        number = [c for c in self.rows[0] if all(isinstance(r.get(c), (int, float)) for r in self.rows)
                  and not re.search(r'(?i)date|week|\bday\b|month|rate|deadline', self.names[c])]
        if not number:
            raise ValueError('no number column')
        self.amount = next((c for c in number if re.search(r'(?i)amount|paid|saved|minutes|total', self.names[c])), number[0])
        words = [c for c in self.rows[0] if all(isinstance(r.get(c), str) and r[c] for r in self.rows)
                 and not re.search(r'(?i)note|status|link|yes|person|receipt', self.names[c])]
        if not words:
            raise ValueError('no word column')
        groups = lambda c: len({r[c] for r in self.rows})
        self.group = next((c for c in words if re.search(r'(?i)categ|card|debt|habit|course|client|customer|jar|platform', self.names[c])), min(words, key=groups))
        first = next((c for c in words if c != self.group), None)
        self.shown = sorted({c for c in (first, self.group, self.amount) if c})

    def name(self, row):
        """The bar a row belongs to: "Rent Jan" and "Rent Mar" are both Rent."""
        return re.sub(r' (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)$', '', row[self.group])

    def _entities(self):
        """A debt workbook also has a list of debts: give each one a start balance so that its balance can go down."""
        self.down = None
        cells, names = self.book.book.cells, sorted({r[self.group] for r in self.rows})
        for tab in self.book.tabs:
            heads = {str(c['value']): self.sc.split_ref(ref)[0] for (s, ref), c in cells.items() if s == tab and ref.endswith('1') and self.sc.split_ref(ref)[1] == 1 and c['value']}
            start = next((heads[n] for n in heads if re.search(r'(?i)start\w* balance|balance at start|original balance', n)), None)
            left = next((heads[n] for n in heads if re.search(r'(?i)balance left|left to pay', n)), None)
            if tab == self.tab or not start or not left or list(heads.values())[0] != 1:
                continue
            for r, name in enumerate(names, 2):
                paid = sum(row[self.amount] for row in self.rows if row[self.group] == name)
                self.book.type(tab, f'A{r}', name)
                self.book.type(tab, self.sc.column(start) + str(r), round(paid * (1.25 + .3 * (r % 3)), -1))
            self.down = (tab, left, names)
            return

    def _state(self, k):
        """Picture and numbers after k typed rows, all calculated by the workbook's own formulas."""
        for r in range(self.count):
            for c, value in self.rows[r].items():
                ref = self.sc.column(c) + str(r + 2)
                if r < k and value not in (None, ''):
                    self.book.overrides[self.tab, ref] = value
                else:
                    self.book.overrides.pop((self.tab, ref), None)
        xml = self.book.book.sheets[self.tab]
        widths = {}
        for col in xml.iter(self.sp.NS + 'col'):
            for c in range(int(col.get('min')), int(col.get('max')) + 1):
                widths[c] = float(col.get('width'))
        native = {c: widths.get(c, 9.5) * 7.1 + 5 for c in range(1, max(self.shown) + 1)}
        scale = min(3.3, self.wide / sum(native[c] for c in self.shown))
        image = self.sp.render(self.book, self.tab, rows=self.count + 1, cols=max(self.shown), scale=scale, tab_bar=False, charts=False, headings=False)
        Image = _kit()[0]
        edges, x = {}, 0
        for c in sorted(native):
            step = int(round(native[c] * scale))
            edges[c] = (x, x + step)
            x += step
        cut = Image.new('RGB', (sum(b - a for c, (a, b) in edges.items() if c in self.shown), image.height), WHITE)
        x = 0
        for c in self.shown:
            a, b = edges[c]
            cut.paste(image.crop((a, 0, b, image.height)), (x, 0))
            x += b - a
        self.scale = scale
        if self.down:
            tab, left, names = self.down
            values = {}
            for r, name in enumerate(names, 2):
                value = self.book.value(tab, self.sc.column(left) + str(r))
                values[name] = float(value) if isinstance(value, (int, float)) else 0.0
            total = sum(values.values())
        else:
            values = {}
            for row in self.rows:
                values.setdefault(self.name(row), 0.0)
            for r in range(k):
                value = self.book.value(self.tab, self.sc.column(self.amount) + str(r + 2))
                values[self.name(self.rows[r])] += float(value or 0)
            total = sum(values.values())
        return dict(image=cut, values=values, total=total)

    def row_box(self, k):
        """(y0, y1) of typed row k (0-based) in the picture: measured, every data row has the same height."""
        height = int(round(15.5 * 1.33 * self.scale))
        image = self.states[0]['image']
        top = image.height - self.count * height - 1
        return top + k * height, top + (k + 1) * height


class SheetClip(Clip):
    """Rows appear, the total and the bars follow."""
    def __init__(self, path, about, hook, lines, end):
        self.sheet = Sheet(path)
        n = self.sheet.count
        self.first, self.step = 1.5, 1.35
        done = self.first + n * self.step
        self.seconds = round(done + 3.0, 1)
        lines = (list(lines) + ['', ''])[:2]
        middle = self.first + self.step * (n // 2)
        words = [(0, hook), (1.2, lines[0] or hook), (middle, lines[1] or lines[0] or hook), (done, end), (self.seconds - .9, hook)]
        super().__init__(about, words)
        labels = list(self.sheet.states[-1]['values'])
        last = self.sheet.states[0 if self.sheet.down else -1]['values']
        self.labels = sorted(labels, key=lambda k: -last[k])[:4]
        self.high = max(last.values()) or 1

    def at(self, t):
        """(finished rows, how far the next row is) at second t."""
        n = self.sheet.count
        if t < 1.0 or t >= self.first + n * self.step:
            return n, 0.0
        if t < self.first:                                   # everything runs back to empty
            return max(0, round(n * (1 - ramp(t, 1.0, self.first - .1)))), 0.0
        k = int((t - self.first) / self.step)
        return k, (t - self.first - k * self.step) / self.step

    def key(self, t):
        k, part = self.at(t)
        return self.text_at(t), k, round(min(part, .86), 4)

    def frame(self, t):
        Image, _chops, ImageDraw, _art, rf = _kit()
        k, part = self.at(t)
        states, out = self.sheet.states, self.canvas(t)
        typed, moved = ramp(part, 0, .5), ramp(part, .42, .85)
        now, after = states[k], states[min(k + 1, self.sheet.count)]
        x, y = (SIZE[0] - now['image'].width) // 2, STAGE[1]
        draw = _card(out, (x - 10, y - 10, x + now['image'].width + 9, y + now['image'].height + 9), radius=18)
        out.paste(now['image'], (x, y))
        if part:
            y0, y1 = self.sheet.row_box(k)
            reach = int(now['image'].width * typed)
            if reach:
                out.paste(after['image'].crop((0, y0, reach, y1)), (x, y + y0))
            draw.rounded_rectangle((x + 1, y + y0, x + now['image'].width - 2, y + y1), 4, outline=(235, 150, 20), width=5)
        top = y + now['image'].height + 40
        box = (PAD, top, SIZE[0] - PAD, BOTTOM - 4)
        draw = _card(out, box)
        blend = lambda a, b: a + (b - a) * moved
        total = f"{blend(now['total'], after['total']):,.0f}"
        big, small = rf.get_font('bold', 88), rf.get_font('semibold', 64)
        label = 'Left to pay' if self.sheet.down else 'Total'
        draw.text((box[0] + 30, top + 30), label, font=small, fill=self.dark)
        draw.text((box[2] - 30 - rf.text_w(total, big), top + 12), total, font=big, fill=self.dark)
        y, room = top + 128, box[3] - top - 128 - 20
        each = room / len(self.labels)
        for name in self.labels:
            value = blend(now['values'][name], after['values'][name])
            font = rf.get_font('semibold', 40)
            shown = name if rf.text_w(name, font) < 270 else self.sheet.sp._cut(draw, name, font, 270)
            mid, thick = y + each / 2, min(52, each * .7)
            draw.text((box[0] + 30, mid - 25), shown, font=font, fill=INK)
            left, right = box[0] + 320, box[2] - 30
            draw.rounded_rectangle((left, mid - thick / 2, right, mid + thick / 2), 12, fill=SOFT)
            reach = left + (right - left) * min(1, value / self.high)
            if reach - left > 6:
                draw.rounded_rectangle((left, mid - thick / 2, max(left + 14, reach), mid + thick / 2), 12, fill=self.dark)
            y += each
        return out


# ---- a page and a pen ----------------------------------------------------------------------------------------
class Page:
    """One real printable and the pen writing on it. picture(i, part) = i finished items and a part of the next one."""
    SCALE = 3.6                                              # pixels per PDF point

    def __init__(self, slug):
        import mockups
        import short_pages
        Image = _kit()[0]
        self.items, self.close, self.whole = short_pages.fill(slug), short_pages.close(slug), slug in short_pages.WHOLE
        self.high = short_pages.H
        self.blank = mockups.render_pdf_page(str(short_pages.path(slug)), 1, int(self.high * self.SCALE)).convert('RGB')
        self.wide = self.blank.width / self.SCALE
        self.lines = [self._lines(item, n) for n, item in enumerate(self.items)]
        self.cost = [max(.34, min(1.2, hand.length(l) / self.SCALE / 170)) if l else .16 for l in self.lines]      # seconds with the pen
        self._count, self._ready = 0, self.blank.copy()
        full = self.blank.copy()
        for n in range(len(self.items)):
            self._put(full, n, 1.0)
        self.full = full

    def _lines(self, item, n):
        if item[0] == 'colour':
            return None
        text, size = (item[3], item[4]) if item[0] == 'write' else ('✓', item[3] / 1.5)
        return hand.strokes(text, item[1] * self.SCALE, (self.high - item[2]) * self.SCALE, size * self.SCALE, n + 1)

    def _put(self, image, n, part):
        """Draw item n into image. Returns the pen's place in page pixels."""
        Image, chops, ImageDraw, _art, _rf = _kit()
        item, s = self.items[n], self.SCALE
        if item[0] != 'colour':
            size = item[4] if item[0] == 'write' else item[3] / 1.5
            return hand.draw(ImageDraw.Draw(image), self.lines[n], PEN, max(4, size * s * .15), part)
        _kind, x, y, w, h = item
        box = [round(v) for v in (x * s, (self.high - y - h) * s, (x + w) * s, (self.high - y) * s)]
        if w >= h * 1.2:                                     # the marker goes the long way
            box[2] = max(box[0] + 1, round(box[0] + (box[2] - box[0]) * part))
            pen = box[2], (box[1] + box[3]) / 2
        else:
            box[3] = max(box[1] + 1, round(box[1] + (box[3] - box[1]) * part))
            pen = (box[0] + box[2]) / 2, box[3]
        area = image.crop(box)
        image.paste(chops.multiply(area, Image.new('RGB', area.size, MARKER)), box[:2])
        return pen

    def picture(self, count, part=0.0):
        """(page picture, pen place). The finished items are kept, so moving forward is quick."""
        if count < self._count:
            self._count, self._ready = 0, self.blank.copy()
        while self._count < count:
            self._put(self._ready, self._count, 1.0)
            self._count += 1
        if part <= 0 or count >= len(self.items):
            return self._ready, None
        image = self._ready.copy()
        return image, self._put(image, count, part)

    def middle(self, n):
        """Where item n is (page pixels)."""
        item, s = self.items[n], self.SCALE
        if item[0] == 'write':
            return (item[1] + hand.width(item[3], item[4]) / 2) * s, (self.high - item[2]) * s
        w, h = (item[3], item[4]) if item[0] == 'colour' else (item[3], item[3])
        return (item[1] + w / 2) * s, (self.high - item[2] - h / 2) * s


class PageClip(Clip):
    """Full page, then close to the pen, then the full page again."""
    WRITE = 10.2                                             # seconds with the pen on the paper

    def __init__(self, slug, about, hook, lines, end):
        self.page = Page(slug)
        cost = sum(self.page.cost)
        self.starts, at = [], 0.0
        for c in self.page.cost:
            self.starts.append(1.7 + at * self.WRITE / cost)
            at += c
        self.stop = 1.7 + self.WRITE
        self.seconds = self.stop + 3.4
        lines = (list(lines) + ['', ''])[:2]
        words = [(0, hook), (1.4, lines[0] or hook), (1.7 + self.WRITE * .52, lines[1] or lines[0] or hook), (self.stop + .6, end), (self.seconds - .9, hook)]
        super().__init__(about, words)
        self._path()

    def _path(self):
        """The camera follows the pen softly: a slow average of where the pen is."""
        w, h = self.page.blank.size
        view = 312 * self.page.SCALE                         # width of the close look, in page pixels
        self.view = min(w, view)
        tall = self.view * (STAGE[3] - STAGE[1]) / (STAGE[2] - STAGE[0])
        self.track, place = [], None
        steps = int(self.WRITE * FPS) + 1
        for i in range(steps):
            n, part = self.at(1.7 + i / FPS)
            n = min(n, len(self.page.items) - 1)
            x, y = self.page.middle(n)
            goal = min(max(x, self.view / 2), w - self.view / 2), min(max(y, tall / 2), h - tall / 2)
            place = goal if place is None else (place[0] + (goal[0] - place[0]) * .075, place[1] + (goal[1] - place[1]) * .075)
            self.track.append(place)

    def at(self, t):
        if t < 1.25 or t >= self.stop:
            return len(self.page.items), 0.0
        if t < 1.7:
            return 0, 0.0
        n = max(i for i, s in enumerate(self.starts) if t >= s - 1e-9)
        end = self.starts[n + 1] if n + 1 < len(self.starts) else self.stop
        return n, min(1.0, (t - self.starts[n]) / max(.01, (end - self.starts[n]) * .88))

    def key(self, t):
        return (self.text_at(t), 'full') if t < .9 or t >= self.stop + 1.0 else t

    def frame(self, t):
        Image, _chops, ImageDraw, _art, _rf = _kit()
        out = self.canvas(t)
        n, part = self.at(t)
        page, pen = (self.page.full, None) if n >= len(self.page.items) else self.page.picture(n, part)
        near = ramp(t, .95, 1.75) if t < self.stop else 1 - ramp(t, self.stop + .1, self.stop + 1.0)
        w, h = page.size
        x0, y0, x1, y1 = STAGE
        whole = self.page.whole                              # else the upper part, as wide as the stage: that is where the writing is
        far_w = (y1 - y0) * w / h if whole else x1 - x0
        shown_w = far_w + ((x1 - x0) - far_w) * near         # card width on the video
        spot = self.track[min(len(self.track) - 1, max(0, int((t - 1.7) * FPS)))]
        view_w = w + (self.view - w) * near
        view_h = view_w * (y1 - y0) / shown_w
        if view_h > h:
            view_h, view_w = h, h * shown_w / (y1 - y0)
        cx = w / 2 + (spot[0] - w / 2) * near
        rest = h / 2 if whole else w * (y1 - y0) / (x1 - x0) / 2
        cy = rest + (spot[1] - rest) * near
        left, top = min(max(0, cx - view_w / 2), w - view_w), min(max(0, cy - view_h / 2), h - view_h)
        size = int(shown_w), y1 - y0
        px, py = (SIZE[0] - size[0]) // 2, y0
        _card(out, (px - 8, py - 8, px + size[0] + 7, py + size[1] + 7), self.light, 16)
        out.paste(page.resize(size, Image.BILINEAR, box=(left, top, left + view_w, top + view_h), reducing_gap=1.6), (px, py))
        if pen:
            x, y = px + (pen[0] - left) * size[0] / view_w, py + (pen[1] - top) * size[1] / view_h
            if px < x < px + size[0] and py < y < py + size[1]:
                _pen(ImageDraw.Draw(out), x, y, 1.15)
        return out


# ---- before | after ------------------------------------------------------------------------------------------
class BeforeClip(Clip):
    """A messy note on the left, the finished sheet or page on the right; the line between them moves."""
    seconds = 14.0

    def __init__(self, after, mess, about, hook, lines, end):
        """after = a Sheet, or a Page; mess = short handwritten notes (a leading '-' means crossed out)."""
        lines = (list(lines) + ['', ''])[:2]
        super().__init__(about, [(0, hook), (1.3, lines[0] or hook), (6.6, lines[1] or hook), (11.2, end), (13.1, hook)])
        self.size = STAGE[2] - STAGE[0], STAGE[3] - STAGE[1]
        self.after, self.mess = after, []
        spots = ((40, 140, 50, -4), (430, 245, 42, 3), (60, 350, 52, 2), (330, 480, 44, -5), (50, 580, 48, 3), (450, 700, 48, -3), (60, 790, 46, 2), (400, 900, 44, -2))
        for n, text in enumerate(mess[:len(spots)]):
            x, y, size, turn = spots[n]
            words = text.lstrip('-')
            size = min(size, (self.size[0] - x - 40) / hand.width(words, 1))
            lines_ = hand.strokes(words, x, y, size, n + 2)
            lines_ = [[self._turn(p, (x, y), turn) for p in line] for line in lines_]
            if text.startswith('-'):
                wide = hand.width(words, size)
                lines_.append([self._turn(p, (x, y), turn) for p in ((x - 8, y - size * .3), (x + wide * .5, y - size * .75), (x + wide + 8, y - size * .35))])
            self.mess.append((lines_, size))
        self.note = self._note()
        self.finished = self._after(None)

    @staticmethod
    def _turn(point, middle, degrees):
        import math
        a = math.radians(degrees)
        dx, dy = point[0] - middle[0], point[1] - middle[1]
        return middle[0] + dx * math.cos(a) - dy * math.sin(a), middle[1] + dx * math.sin(a) + dy * math.cos(a)

    def _note(self):
        Image, _chops, ImageDraw, _art, _rf = _kit()
        image = Image.new('RGB', self.size, (250, 243, 220))
        draw = ImageDraw.Draw(image)
        for y in range(90, self.size[1], 74):
            draw.line((0, y, self.size[0], y + 6), fill=(222, 212, 186), width=3)
        draw.ellipse((640, 40, 900, 300), outline=(226, 200, 160), width=16)              # the ring of a cup
        return image

    def _messy(self, part):
        """Two notes stand from the start, the others are written one after the other."""
        _Image, _chops, ImageDraw, _art, _rf = _kit()
        image = self.note.copy()
        draw, pen = ImageDraw.Draw(image), None
        count = len(self.mess)
        at = 2 + part * (count - 2)
        for n, (lines, size) in enumerate(self.mess):
            share = min(1.0, at - n)
            if share <= 0:
                break
            place = hand.draw(draw, lines, (72, 74, 92) if n % 3 else (170, 52, 60), size * .15, share)
            pen = place if share < 1 else None
        return image, pen

    def _after(self, part):
        """The tidy side; part None = finished, else 0..1 of its rows or lines."""
        Image, _chops, ImageDraw, _art, rf = _kit()
        image = Image.new('RGB', self.size, WHITE)
        if isinstance(self.after, Sheet):
            count = self.after.count
            at = count if part is None else part * count
            k = min(count, int(at))
            state, nxt = self.after.states[k], self.after.states[min(count, k + 1)]
            pic = state['image']
            image.paste(pic, ((self.size[0] - pic.width) // 2, 0))
            if k < count:
                y0, y1 = self.after.row_box(k)
                reach = int(pic.width * (at - k))
                if reach:
                    image.paste(nxt['image'].crop((0, y0, reach, y1)), ((self.size[0] - pic.width) // 2, y0))
            draw = ImageDraw.Draw(image)
            top = pic.height + 40
            total = state['total'] + (nxt['total'] - state['total']) * (at - k)
            big, small = rf.get_font('bold', 150), rf.get_font('semibold', 72)
            draw.rounded_rectangle((30, top, self.size[0] - 30, self.size[1] - 30), 26, fill=self.light)
            words = f'{total:,.0f}'
            y = (top + self.size[1] - 30) / 2
            draw.text((70, y - 45), 'Left to pay' if self.after.down else 'Total', font=small, fill=self.dark)
            draw.text((self.size[0] - 70 - rf.text_w(words, big), y - 92), words, font=big, fill=self.dark)
            return image
        n = len(self.after.items)
        at = n if part is None else part * n
        page = self.after.full if at >= n else self.after.picture(int(at), at - int(at))[0]
        w = int(page.width * .52)                            # close enough to read the writing on a phone
        tall = int(w * self.size[1] / self.size[0])
        left, top = (int(v * self.after.SCALE) for v in self.after.close)
        return page.resize(self.size, Image.BILINEAR, box=(left, top, left + w, top + tall), reducing_gap=1.6)

    def split(self, t):
        """Where the line stands: 0 = all after, 1 = all before."""
        if t < 1.0 or t >= 13.1:
            return .5
        if t < 6.0:
            return .5 + .5 * ramp(t, 1.0, 1.6)
        if t < 12.4:
            return 1 - ramp(t, 6.0, 7.0)
        return .5 * ramp(t, 12.4, 13.0)

    def key(self, t):
        still = t < 1.0 or t >= 13.0 or 11.0 <= t < 12.4
        return (self.text_at(t), round(self.split(t), 3)) if still else t

    def frame(self, t):
        _Image, _chops, ImageDraw, _art, rf = _kit()
        out, x0, y0 = self.canvas(t), STAGE[0], STAGE[1]
        wide, high = self.size
        cut = int(wide * self.split(t))
        _card(out, (x0 - 8, y0 - 8, x0 + wide + 7, y0 + high + 7), self.light, 16)
        tidy = self.finished if t < 1.0 or t >= 11.0 else self._after(ramp(t, 6.6, 10.8) if t > 6.0 else 0.0)
        if isinstance(self.after, Page):                     # a page is pushed in from the right: its written side shows first
            out.paste(tidy.crop((0, 0, wide - cut, high)), (x0 + cut, y0))
        else:
            out.paste(tidy, (x0, y0))
        pen = None
        if cut:
            part = 1.0 if t < 1.0 or t > 5.6 else (t - 1.5) / 4.0
            messy, pen = self._messy(max(0.0, min(1.0, part)))
            out.paste(messy.crop((0, 0, cut, high)), (x0, y0))
        draw = ImageDraw.Draw(out)
        if 0 < cut < wide:
            draw.rectangle((x0 + cut - 6, y0 - 8, x0 + cut + 5, y0 + high + 7), fill=YELLOW)
        if pen and pen[0] < cut:
            _pen(draw, x0 + pen[0], y0 + pen[1], 1.1)
        font = rf.get_font('bold', MIN_WORDS)
        for word, shown, left in (('Before', cut > 330, True), ('After', wide - cut > 300, False)):
            if shown:
                w = rf.text_w(word, font)
                x = x0 + 24 if left else x0 + wide - 24 - w - 48
                draw.rounded_rectangle((x, y0 + high - 116, x + w + 48, y0 + high - 22), 24, fill=(170, 52, 60) if left else (24, 120, 74))
                draw.text((x + 24, y0 + high - 108), word, font=font, fill=WHITE)
        return out


# ---- three tips ----------------------------------------------------------------------------------------------
class TipsClip(Clip):
    """Overview with all three tips, then each one with its drawn example, then the overview again."""
    EACH = 4.0

    def __init__(self, rows, about, hook, end):
        """rows = [(tip, [lines of the drawn example])], three of them; lines: see drawing()."""
        self.rows = [(tip, fit(drawing(parts))) for tip, parts in rows]
        self.seconds = 1.6 + 3 * self.EACH + 3.0
        words = [(0, hook)] + [(1.6 + n * self.EACH, tip) for n, (tip, _parts) in enumerate(rows)]
        super().__init__(about, words + [(self.seconds - 3.0, end), (self.seconds - 1.0, hook)])
        self.overview = self._overview()

    def _overview(self):
        Image, _chops, ImageDraw, _art, rf = _kit()
        image = Image.new('RGB', (STAGE[2] - STAGE[0], STAGE[3] - STAGE[1]), self.dark)
        draw = ImageDraw.Draw(image)
        high = image.height // 3
        for n, (tip, _parts) in enumerate(self.rows):
            y = n * high
            draw.rounded_rectangle((0, y, image.width - 1, y + high - 24), 30, fill=WHITE)
            draw.ellipse((30, y + high / 2 - 80, 166, y + high / 2 + 56), fill=self.dark)
            number = rf.get_font('bold', 96)
            draw.text((98 - rf.text_w(str(n + 1), number) / 2, y + high / 2 - 72), str(n + 1), font=number, fill=YELLOW)
            for size in range(84, MIN_WORDS - 1, -2):
                font = rf.get_font('bold', size)
                rows = even_rows(rf, tip, font, image.width - 240)
                if len(rows) * size * 1.15 <= high - 50:
                    break
            else:
                raise ValueError('tip too long: ' + tip)
            top = y + (high - 24 - len(rows) * size * 1.15) / 2
            for row in rows:
                draw.text((205, top), row, font=font, fill=INK)
                top += size * 1.15
        return image

    def key(self, t):
        if t < 1.6 or t >= self.seconds - 3.0:
            return self.text_at(t), 'all'
        inside = (t - 1.6) % self.EACH
        return (min(2, int((t - 1.6) / self.EACH)), 'done') if inside > 3.0 else t

    def frame(self, t):
        _Image, _chops, ImageDraw, _art, rf = _kit()
        out = self.canvas(t)
        if t < 1.6 or t >= self.seconds - 3.0:
            out.paste(self.overview, STAGE[:2])
            return out
        n = min(2, int((t - 1.6) / self.EACH))
        inside = t - 1.6 - n * self.EACH
        draw = _card(out, STAGE)
        for y in range(STAGE[1] + 90, STAGE[3] - 20, 90):
            draw.line((STAGE[0] + 24, y, STAGE[2] - 24, y), fill=(236, 240, 242), width=3)
        draw.ellipse((STAGE[2] - 150, STAGE[1] - 40, STAGE[2] - 14, STAGE[1] + 96), fill=YELLOW)
        number = rf.get_font('bold', 96)
        draw.text((STAGE[2] - 82 - rf.text_w(str(n + 1), number) / 2, STAGE[1] - 32), str(n + 1), font=number, fill=self.dark)
        pen = short_draw(draw, self.rows[n][1], STAGE[0], STAGE[1], max(0.0, min(1.0, inside / 3.0)), self.dark, n)
        if pen and inside < 3.0:
            _pen(draw, *pen, 1.25)
        return out


def drawing(lines, size=60):
    """Drawing parts from plain lines; every mark is as wide as its words.
    'words' · '- words' crossed out · 'o words' ringed · '+ words' with a tick behind · '= words' big and green · '[] words' an open box ·
    '[x] words' a ticked box · '> words' an arrow from the line above · '# 1 2 3 4' growing columns, the last one green
    """
    parts, y = [], 0
    for line in lines:
        mark, _space, words = line.partition(' ')
        if mark not in ('-', 'o', '+', '=', '[]', '[x]', '>', '#'):
            mark, words = '', line
        if mark == '#':
            values = [float(v) for v in words.split()]
            y += 420
            parts += [('col', n * 130, y, 96, 400 * v / max(values)) + (('green',) if n == len(values) - 1 else ()) for n, v in enumerate(values)]
            y += 40
            continue
        if mark == '>':
            parts.append(('arrow', 70, y + 14, 70, y + 104))
            y += 110
        big = size * 1.5 if mark in ('=', '>') else size
        y += big * 2.5
        x = 95 if mark in ('[]', '[x]') else 0
        if x:
            parts.append(('box', 0, y - 62, 66))
        parts.append(('write', x, y, words, big) + (('green',) if mark in ('=', '>') else ()))
        wide = hand.width(words, big)
        if mark == '-':
            parts.append(('strike', -10, y - size * .42, wide + 10))
        elif mark == 'o':
            parts.append(('ring', -38, y - big * 2.05, wide + 60, big * 2.75))
            y += 14
        elif mark == '+':
            parts.append(('tick', wide + 30, y, 90))
        elif mark == '[x]':
            parts.append(('tick', 6, y - 4, 74))
    return parts


def fit(parts, wide=1000, high=990):
    """The drawing made as large as the card allows, and put in its middle."""
    boxes = []
    for p in parts:
        x, y = p[1], p[2]
        boxes.append({'write': lambda: (x, y - 1.8 * p[4], x + hand.width(p[3], p[4]), y + .5 * p[4]), 'strike': lambda: (x, y - 16, x + p[3], y),
                      'tick': lambda: (x, y - p[3], x + p[3], y), 'box': lambda: (x, y, x + p[3], y + p[3]), 'col': lambda: (x, y - p[4], x + p[3], y),
                      'line': lambda: (min(x, p[3]), min(y, p[4]), max(x, p[3]), max(y, p[4]))}.get('line' if p[0] == 'arrow' else p[0], lambda: (x, y, x + p[3], y + p[4]))())
    x0, y0, x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
    grow = min(2.4, (wide - 130) / (x1 - x0), (high - 240) / (y1 - y0))
    dx, dy = (wide - (x1 - x0) * grow) / 2 - x0 * grow, 40 + (high - (y1 - y0) * grow) / 2 - y0 * grow
    out = []
    for p in parts:
        sizes = [v * grow if isinstance(v, (int, float)) else v for v in p[3:]]
        if p[0] in ('line', 'arrow'):
            sizes = [p[3] * grow + dx, p[4] * grow + dy]
        out.append((p[0], p[1] * grow + dx, p[2] * grow + dy, *sizes))
    return out


def short_draw(draw, parts, x0, y0, share, dark, salt=0):
    """Draw the first `share` of a list of parts, in a field of 1000 x 990. Returns the pen's place.

    ('write', x, y, text, size[, colour]) · ('strike', x, y, w) · ('ring', x, y, w, h) · ('tick', x, y, size) · ('box', x, y, size)
    ('bar', x, y, w, h) grows to the right · ('col', x, y, w, h) grows up from y · ('line', x1, y1, x2, y2) · ('arrow', x1, y1, x2, y2)
    """
    colours = {'red': (190, 50, 60), 'green': (24, 120, 74), 'dark': dark}
    cost = {'write': lambda p: .5 + len(p[3]) * .09, 'ring': lambda p: .9}
    costs = [cost.get(p[0], lambda p: .55)(p) for p in parts]
    left, pen = share * sum(costs), None
    for n, (part, need) in enumerate(zip(parts, costs)):
        if left <= 0:
            break
        do = min(1.0, left / need)
        left -= need
        kind, x, y = part[0], x0 + part[1], y0 + part[2]
        if kind == 'write':
            colour = colours.get(part[5], PEN) if len(part) > 5 else PEN
            pen = hand.draw(draw, hand.strokes(part[3], x, y, part[4], salt + n), colour, part[4] * .16, do)
        elif kind == 'tick':
            pen = hand.draw(draw, hand.strokes('✓', x, y, part[3] / 1.5), colours['green'], part[3] * .13, do)
        elif kind == 'strike':
            pen = hand.draw(draw, [[(x, y), (x + part[3] * .5, y - 14), (x + part[3], y - 4)]], colours['red'], 11, do)
        elif kind == 'ring':
            pen = hand.draw(draw, [hand._arc(x + part[3] / 2, y + part[4] / 2, part[3] / 2, -part[4] / 2, 110, 480, 34)], colours['red'], 10, do)
        elif kind == 'box':
            draw.rounded_rectangle((x, y, x + part[3], y + part[3]), 10, outline=dark, width=7)
        elif kind == 'bar':
            draw.rounded_rectangle((x, y, x + max(20, part[3] * ease(do)), y + part[4]), 10, fill=dark if len(part) < 6 else colours.get(part[5], YELLOW))
        elif kind == 'col':
            draw.rounded_rectangle((x, y - max(20, part[4] * ease(do)), x + part[3], y), 10, fill=dark if len(part) < 6 else colours.get(part[5], YELLOW))
        elif kind in ('line', 'arrow'):
            x2, y2 = x0 + part[3], y0 + part[4]
            lines = [[(x, y), (x2, y2)]]
            if kind == 'arrow':
                dx, dy = x2 - x, y2 - y
                long = max(1, (dx * dx + dy * dy) ** .5)
                ux, uy = dx / long * 34, dy / long * 34
                lines += [[(x2 - ux - uy * .7, y2 - uy + ux * .7), (x2, y2), (x2 - ux + uy * .7, y2 - uy - ux * .7)]]
            pen = hand.draw(draw, lines, dark, 9, do)
        else:
            raise ValueError('unknown drawing part ' + str(kind))
        if do < 1:
            break
    return pen


# ---- a product's own workbook ---------------------------------------------------------------------------------
WORDS = {                                                    # topic -> (hook, two lines) when a product has no words of its own
    'budget': ('Type it once. The total follows.', ('One line at a time', 'The bars move by themselves')),
    'debt': ('Watch the debt line go down', ('One line for each payment', 'The balance follows')),
    'resume': ('Every application in one list', ('One line for each one', 'The count moves along')),
    'study': ('See where the study time goes', ('One line for each round', 'The bars move by themselves')),
    'business': ('One line per job. One clear total.', ('Write it the same day', 'The bars move by themselves')),
    'habits': ('Small entries, one clear picture', ('One line a day is enough', 'The bars move by themselves'))}
COLOUR_OF = {'business': 'shop'}
END = 'Link is on our page'


def workbook_of(folder):
    """The first .xlsx of a pack that has an Example tab the video can use, or None."""
    import zipfile
    for path in sorted(Path(folder).glob('*.xlsx')):
        try:
            if 'Example' in Sheet.tabs(path):
                return path
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            continue
    return None


def for_pack(folder, title, hook='', lines=()):
    """The "it fills itself" clip from the product's OWN workbook, or None (then the page video is used)."""
    import short_scripts
    path = workbook_of(folder)
    if path is None:
        return None
    topic = next((name for name, words in short_scripts.TOPIC_WORDS if re.search(words, str(title).lower())), 'budget')
    own_hook, own_lines = WORDS[topic]
    try:
        return SheetClip(path, COLOUR_OF.get(topic, topic), hook or own_hook, list(lines)[:2] or own_lines, END)
    except (ValueError, KeyError, IndexError, StopIteration):
        return None                                          # a tab the video cannot show well


# ---- the file ------------------------------------------------------------------------------------------------
def frames(clip, fps=FPS):
    """Raw RGB bytes of every picture; a picture that does not change is drawn once."""
    before, data = None, b''
    for i in range(int(round(clip.seconds * fps))):
        t = i / fps
        key = clip.key(t)
        if key != before or not data:
            data, before = clip.frame(t).tobytes(), key
        yield data


def encode(clip, target, ffmpeg, fps=FPS, popen=subprocess.Popen):
    """Pipe the pictures into ffmpeg: H.264, no sound track. Returns the finished file; a half file never stays."""
    if not MIN_SECONDS <= clip.seconds <= MAX_SECONDS:
        raise ValueError(f'{clip.seconds} seconds: a short has {MIN_SECONDS} to {MAX_SECONDS}')
    import tempfile
    target = Path(target)
    temp = target.with_name('.tmp-' + target.name)
    command = [ffmpeg, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{SIZE[0]}x{SIZE[1]}', '-framerate', str(fps),
               '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-maxrate', '6M', '-bufsize', '12M',
               '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-threads', '3', '-f', 'mp4', str(temp)]
    try:
        with tempfile.TemporaryFile() as errors:
            process = popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors)
            try:
                for data in frames(clip, fps):
                    process.stdin.write(data)
                process.stdin.close()
            except BrokenPipeError:
                pass                                         # ffmpeg stopped: its own words come below
            except BaseException:
                process.kill()
                process.wait()
                raise
            code = process.wait(timeout=300)
            errors.seek(0)
            words = errors.read().decode('utf-8', 'replace')
        if code or not temp.is_file() or temp.stat().st_size < 1024:
            raise RuntimeError('ffmpeg failed: ' + words[-200:])
        if temp.stat().st_size > MAX_BYTES:
            raise RuntimeError('video is over 15 MB')
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def stills(clip, count=10):
    """`count` pictures spread over the clip, to look at."""
    return [clip.frame(clip.seconds * (n + .5) / count) for n in range(count)]
