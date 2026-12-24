"""ebook_covers.py - covers of the how-to books (V3-C-3): one picture idea each, drawn by this code, readable at stamp size.

front(book) is the eBook front (ratio 1.6), paper(book, pages, insides) the full paperback cover through kdp_covers and
kdp_rules. No people, no logos, no brand, no picture generator.
"""
import io

import ebook_covers_two
import kdp_covers
import kdp_pdf
import kdp_rules
from kdp_covers import Pen
from kdp_pdf import Canvas, circle, curve, round_rect, spin

EBOOK_PX = (1600, 2560)


class _Small:
    """The same pen, smaller: around the middle of the page, standing on y = 8.6."""
    def __init__(self, pen, k):
        self.pen, self.k, self.u = pen, k, pen.u

    def _t(self, pts):
        return [(50 + (x - 50) * self.k, 8.6 + (y - 10) * self.k) for x, y in pts]

    def poly(self, pts, color):
        self.pen.poly(self._t(pts), color)

    def fill(self, x, y, w, h, color):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color)

    def disc(self, x, y, r, color):
        self.poly(circle(x, y, r, n=60), color)

    def soft(self, x, y, w, h, r, color):
        self.poly(round_rect(x, y, w, h, r), color)

    def path(self, pts, color, w, close=False):
        self.pen.path(self._t(pts), color, w * self.k, close)


def _months(p, b, ink, hot):
    """Twelve small envelopes, one for each month; one of them is open and full."""
    for n in range(12):
        col, row = n % 3, n // 3
        x, y = 9 + col * 28.4, 57.5 - row * 17.2
        full = n == 4
        p.soft(x, y, 25, 14.4, 1.6, hot if full else "#ffffff")
        if full:
            p.fill(x + 4.5, y + 7, 16, 9.6, "#ffffff")
            for i in range(3):
                p.fill(x + 7, y + 14 - i * 2.3, 11 - i * 3, .9, ink)
            p.poly([(x, y + 1), (x + 12.5, y + 10), (x + 25, y + 1), (x + 25, y + 12.5), (x + 12.5, y + 5), (x, y + 12.5)], "#e39a2c")
            p.soft(x, y, 25, 8.6, 1.2, hot)
            p.path([(x + 1, y + 1.2), (x + 10, y + 7), (x + 15, y + 7), (x + 24, y + 1.2)], ink, 0.7)
        else:
            p.path([(x + 1.4, y + 13), (x + 12.5, y + 6), (x + 23.6, y + 13)], ink, 0.8)


def _plane(p, b, ink, hot):
    """A paper plane on a long, quiet line."""
    line = curve((-3, 12), (30, 4), (58, 10), (52, 34), n=40) + curve((52, 34), (44, 62), (14, 52), (26, 34), n=40) + curve((26, 34), (36, 20), (56, 34), (68, 56), n=40)
    for i in range(0, len(line) - 3, 4):
        p.path(line[i:i + 3], "#ffffff", 0.9)
    x, y = 66, 54
    def t(pts):
        return spin([(x + a, y + c) for a, c in pts], x, y, 8)
    p.poly(t([(0, 4), (32, 28), (7, -4)]), "#ffffff")
    p.poly(t([(7, -4), (32, 28), (13, -9)]), hot)
    p.poly(t([(13, -9), (32, 28), (25, 1)]), "#f7ead9")


def _folder(p, b, ink, hot):
    """An open folder with three papers, each with its own mark."""
    p.soft(12, 10, 76, 54, 3, "#c98a1b")
    p.soft(12, 58, 30, 11, 3, "#c98a1b")
    for x, y, turn, colour in ((20, 34, 5, "#ffffff"), (30, 30, -3, "#fdf6e6"), (42, 27, -9, "#ffffff")):
        page = spin([(x, y), (x + 36, y), (x + 36, y + 48), (x, y + 48)], x + 18, y + 24, turn)
        p.poly(page, colour)
        for i in range(5):
            wide = (28, 24, 28, 16, 22)[i]
            p.poly(spin([(x + 4, y + 39 - i * 6), (x + 4 + wide, y + 39 - i * 6), (x + 4 + wide, y + 40.6 - i * 6), (x + 4, y + 40.6 - i * 6)], x + 18, y + 24, turn), "#b9c4c4")
    tick = spin([(50, 58), (56, 51), (68, 66)], 60, 51, -9)
    p.path(tick, hot, 2.6)
    p.poly([(8, 8), (92, 8), (86, 49), (14, 49)], "#f0b13c")
    p.soft(34, 23, 32, 11, 1.5, "#ffffff")
    p.fill(38, 27.4, 24, 2, ink)


def _books(p, b, ink, hot):
    """Seven books for seven days; one has fallen over, the others stand."""
    p.fill(-5, 10, 110, 3.2, "#ffffff")
    spines = [(8, 50, 10, "#f4c542"), (18.6, 43, 11, "#ffffff"), (30.2, 54, 9, hot), None, (62, 47, 10, "#ffffff"), (72.6, 55, 10, "#f4c542"), (83.2, 42, 9, hot)]
    for s in spines:
        if s:
            x, high, wide, colour = s
            p.soft(x, 13.2, wide, high, 0.8, colour)
            p.fill(x, 13.2 + high - 9, wide, 1.8, ink)
            p.fill(x, 18, wide, 1.8, ink)
    book = spin([(41, 13.2), (51, 13.2), (51, 62), (41, 62)], 51, 13.2, -13)
    book = [(x - 1.5, y) for x, y in book]
    p.poly(book, "#7fd1c7")
    for low in (18, 53):
        p.poly([(x - 1.5, y) for x, y in spin([(41, low), (51, low), (51, low + 1.8), (41, low + 1.8)], 51, 13.2, -13)], ink)


def _awning(p, b, ink, hot):
    """A sheet of cells whose first rows are the awning of a shop."""
    x0, wide, cell = 10, 80, 13.333
    p.fill(x0, 9, wide, 50, "#ffffff")
    for r in range(5):
        for c in range(6):
            x, y = x0 + c * cell, 9 + r * 10
            if (r, c) in ((3, 1), (2, 1), (1, 1), (0, 1)):
                p.fill(x, y, cell, 10, "#dcefe9")
            if (r, c) == (0, 4):
                p.fill(x, y, cell, 10, hot)
    for r in range(6):
        p.fill(x0, 9 + r * 10 - .25, wide, .5, "#9db7b0")
    for c in range(7):
        p.fill(x0 + c * cell - .25, 9, .5, 50, "#9db7b0")
    for r, widths in enumerate(((8, 5, 7, 4, 6), (6, 8, 4, 7, 5), (9, 4, 6, 5, 7), (7, 6, 5, 8, 4))):
        for c, w in enumerate(widths):
            if (r, c) != (0, 4):
                p.soft(x0 + c * cell + 2, 9 + r * 10 + 4, w, 2, 0.8, "#6e8c86")
    p.text(x0 + 4.5 * cell, 11.6, "+", 9, "#ffffff", "center")
    for c in range(6):
        colour = hot if c % 2 else "#ffffff"
        x = x0 + c * cell
        p.poly([(x0 + 4 + c * 12, 76), (x0 + 4 + (c + 1) * 12, 76), (x + cell, 61), (x, 61)], colour)
        p.poly([(x, 61)] + circle(x + cell / 2, 61, cell / 2, a=180, b=360) + [(x + cell, 61)], colour)


def _ribbon(p, b, ink, hot):
    """A long list tied with a ribbon."""
    p.fill(24, -4, 52, 84, "#ffffff")
    p.soft(17, 76.6, 66, 5.8, 2.9, ink)
    for x in (13, 82):
        p.soft(x, 77.4, 5, 4.2, 1.6, "#d9a441")
    for i, w in enumerate((26, 20, 28, 17)):
        y = 67 - i * 8.4
        p.path([(30, y), (34, y), (34, y + 4), (30, y + 4)], ink, 0.7, True)
        if i < 3:
            p.path([(30.6, y + 2.2), (32, y + .6), (35.6, y + 5.4)], hot, 1.3)
        p.soft(38.5, y + 1, w, 2, .9, "#c4b2b7")
    for i, w in enumerate((24, 28)):
        y = 9 - i * 8.4
        p.path([(30, y), (34, y), (34, y + 4), (30, y + 4)], ink, 0.7, True)
        p.soft(38.5, y + 1, w, 2, .9, "#c4b2b7")
    p.fill(24, 24, 52, 7, hot)
    for side in (-1, 1):
        loop = curve((50, 27.5), (50 + side * 14, 44), (50 + side * 32, 40), (50 + side * 25, 27), n=30) + curve((50 + side * 25, 27), (50 + side * 20, 19), (50 + side * 9, 22), (50, 27.5), n=30)
        p.poly(loop, hot)
        hole = curve((50 + side * 5, 28), (50 + side * 14, 37), (50 + side * 25, 35), (50 + side * 20, 28), n=20)
        p.poly(hole, "#9c2f49")
        p.poly([(50, 27), (50 + side * 10, 8), (50 + side * 15, 13), (50 + side * 19, 10), (50 + side * 6, 28)], hot)
    p.soft(45, 23, 10, 9.4, 2.6, "#e0607c")


def _round(p, b, ink, hot):
    """A bill in the middle of a circle of twelve dots: it comes back every month."""
    cx, cy, r = 50, 43, 35
    for n in range(12):
        x, y = circle(cx, cy, r, a=90 - n * 30, b=91 - n * 30)[0]
        p.disc(x, y, 4.6 if n == 2 else 3.2, hot if n == 2 else "#ffffff")
    p.path(circle(cx, cy, r, a=72, b=48, n=12), hot, 1.6)
    p.poly(spin([(-1, 0), (5, 2.6), (5, -2.6)], 0, 0, 0) and [(cx + 24.6, cy + 24.5), (cx + 19.4, cy + 27.2), (cx + 24.6, cy + 30.6)], hot)
    p.fill(33, 20, 34, 45, "#ffffff")
    for i in range(6):
        p.poly([(33 + i * 34 / 6, 20.2), (33 + (i + .5) * 34 / 6, 17), (33 + (i + 1) * 34 / 6, 20.2)], "#ffffff")
    for i, (a, w) in enumerate(((14, 7), (18, 6), (11, 8), (16, 5))):
        y = 55 - i * 6.4
        p.soft(37, y, a, 2.1, 1, "#93a6b8")
        p.soft(63 - w, y, w, 2.1, 1, "#93a6b8")
    p.fill(37, 32, 26, .7, ink)
    p.soft(37, 26, 11, 2.8, 1, ink)
    p.soft(52, 25.4, 11, 4, 1, hot)


def _boxes(p, b, ink, hot):
    """Big boxes, ticked, one missed, and ticked again."""
    size, step = 16.4, 18.6
    for r in range(4):
        for c in range(4):
            n = r * 4 + c
            x, y = 13.8 + c * step, 58 - r * step
            if n > 10:
                p.soft(x, y, size, size, 2.6, "#35806c")
                continue
            p.soft(x, y, size, size, 2.6, "#ffffff")
            if n == 6:
                p.path(circle(x + size / 2, y + size / 2, 1.7), "#b9cfc6", 1.4)
            else:
                p.path([(x + 3.8, y + 8.1), (x + 7.1, y + 4.3), (x + 12.9, y + 12.4)], hot if n > 6 else ink, 2.7)


def _house(p, b, ink, hot):
    """A house with every window busy."""
    p.fill(-5, -5, 110, 13.6, "#5b9a5f")
    k, whole = 0.86, p
    p = _Small(whole, k)
    p.fill(17, 10, 66, 47, "#fdf3df")
    p.poly([(10, 57), (50, 86), (90, 57)], hot)
    p.fill(68, 66, 8, 19, hot)
    for x, y, lit in ((24, 38, "#f6c445"), (43, 38, "#8ecae6"), (62, 38, "#f6c445"), (24, 17, "#8ecae6"), (62, 17, "#f6c445")):
        p.fill(x, y, 14, 14, lit)
        p.path([(x, y), (x + 14, y), (x + 14, y + 14), (x, y + 14)], ink, 1, True)
    p.soft(43, 10, 14, 23, 1, ink)
    p.disc(54, 21, 1, hot)
    p.path([(27, 45), (30.4, 41.6), (35, 48.6)], ink, 1.6)                               # done
    p.fill(47.2, 38.5, 5.6, 6.4, "#ffffff")                                               # a pot on the sill
    p.fill(46, 44.6, 8, 1.3, ink)
    p.path(curve((48.5, 47), (47.4, 48.6), (49.6, 49.4), (48.6, 51)), "#ffffff", .8)
    p.path(curve((51.5, 47), (50.4, 48.6), (52.6, 49.4), (51.6, 51)), "#ffffff", .8)
    for i in range(3):                                                                      # clothes on a line
        p.fill(63.8 + i * 3.8, 41 + (i == 1) * 1.2, 2.9, 6 - (i == 1) * 1.2, ("#ffffff", hot, "#ffffff")[i])
    p.path([(62.6, 47.4), (75.4, 47.4)], ink, .6)
    for i, h in enumerate((9, 11, 8, 10)):                                                  # school books
        p.fill(26 + i * 2.7, 17.6, 2.2, h, ("#ffffff", hot, ink, "#ffffff")[i])
    p.path([(69, 20), (69, 25)], ink, 1)                                                    # a plant
    for turn in (-40, 0, 40):
        p.poly(spin(curve((69, 24), (66.4, 27), (69, 30)) + curve((69, 30), (71.6, 27), (69, 24)), 69, 24, turn), "#3b7d4f")
    p.fill(67, 17.6, 4, 3, "#ffffff")


def _tag(p, b, ink, hot):
    """Bunting over one big price tag that waits for a number."""
    p.path(curve((-4, 72), (30, 59), (70, 59), (104, 72)), "#ffffff", .9)
    for i in range(7):
        t = (i + .5) / 7
        pts = curve((-4, 72), (30, 59), (70, 59), (104, 72), n=140)
        a, c = pts[int((t - .055) * 140)], pts[int((t + .055) * 140)]
        p.poly([a, c, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2 - 11)], (hot, "#ffffff", "#f6c445")[i % 3])
    def t(pts):
        return [(x, y - 7) for x, y in spin(pts, 50, 32, 10)]
    p.path(curve((25, 36), (14, 48), (28, 56), (38, 66)), "#ffffff", 1)
    p.poly(t([(14, 32), (28, 14), (88, 14), (88, 50), (28, 50)]), "#fffaf0")
    p.poly(t(circle(25, 32, 3.1)), "#5c2a1c")
    for i, w in enumerate((40, 30)):
        p.poly(t([(38, 41 - i * 6.4), (38 + w, 41 - i * 6.4), (38 + w, 43.4 - i * 6.4), (38, 43.4 - i * 6.4)]), "#d7b9a4")
    p.poly(t([(38, 19), (62, 19), (62, 31), (38, 31)]), "#f6c445")
    p.path(t([(68, 25.6), (72, 21), (80, 31)]), hot, 2.4)


# key: (paper colour, words, accent, picture, title lines, sub colour)
ART = {
    "small-budgets": ("#1f5a5c", "#ffffff", "#ffc145", _months, (("A Year of", 12), ("Small", 21.5, "#ffc145"), ("Budgets", 20)), "#cfe6e3"),
    "calm-job-search": ("#2f6f9f", "#ffffff", "#ff9b54", _plane, (("A Calm", 25), ("Job Search", 19.5)), "#dcebf5"),
    "freelance-records": ("#f6efe0", "#1f3a44", "#d1495b", _folder, (("Records for", 15), ("Freelancers", 18.5, "#d1495b")), "#43585f"),
    "study-plans": ("#24304f", "#ffffff", "#ef6f53", _books, (("Study Plans", 17.4), ("That Survive", 12.5, "#f4c542"), ("a Bad Week", 17)), "#d3daec"),
    "shop-spreadsheets": ("#12574a", "#ffffff", "#f08a4b", _awning, (("Spreadsheets", 14.8), ("for Small", 16), ("Shops", 23, "#f9c08f")), "#cfe5de"),
    "wedding-list": ("#f8e7e4", "#4a2236", "#c8405f", _ribbon, (("Plan a", 13), ("Wedding", 23, "#c8405f"), ("Without Losing the List", 8.6)), "#6b4557"),
    "bills-renewals": ("#1f3553", "#ffffff", "#ffb03b", _round, (("Bills,", 21, "#ffb03b"), ("Subscriptions", 14), ("and Renewals", 14)), "#cfd9e6"),
    "yes-or-no-habits": ("#1f6b57", "#ffffff", "#f2a541", _boxes, (("Habits with a", 13), ("Yes-or-No", 18.6, "#f7c97c"), ("Box", 21)), "#cde5dc"),
    "family-home": ("#8ecdd6", "#173b4d", "#d9523c", _house, (("Running", 20), ("a Home", 21), ("for Busy Families", 10.8, "#9c2f1c")), "#1f4a5c"),
    "small-markets": ("#a83c2a", "#ffffff", "#2a7f8e", _tag, (("Selling", 19.4), ("at Small", 16, "#ffd98a"), ("Markets", 18)), "#f8dccf"),
}
ART.update(ebook_covers_two.ART)


def _front(p, book):
    ground, ink, hot, picture, lines, soft = ART[book["key"]]
    y = p.title(8, p.H - 9, list(lines), ink, 84)
    p.small(8, y - 2.4, book["meta"]["subtitle"], 3.5, soft, 82)
    dark = ink if ink != "#ffffff" else ground
    picture(p, book, dark, hot)


def _canvas(book):
    """The eBook front as a drawing: 6 x 9.6 inches."""
    w, h = 432.0, 691.2
    c = Canvas(w, h)
    c.fill(0, 0, w, h, ART[book["key"]][0])
    c.clip = (0, 0, w, h)
    _front(Pen(c, (0, 0, w, h)), book)
    c.clip = None
    return c


def crowded(book, high=160):
    """The words of the front that touch its picture ([] = good). high: height for a width of 100 (paper 6x9: 150)."""
    c = Canvas(432, 4.32 * high)
    pen = Pen(c, (0, 0, c.w, c.h))
    ground, ink, hot, picture, lines, soft = ART[book["key"]]
    _front(pen, book)
    boxes = [(op, kdp_pdf.op_box(op)) for op in c.ops]
    words = [(op[3], b) for op, b in boxes if op[0] == "text" and len(op[3]) > 1]
    shapes = [b for op, b in boxes if op[0] == "poly"]
    return sorted({w for w, a in words for b in shapes if a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]})


def front(book, wide=EBOOK_PX[0]):
    """The front as a picture `wide` pixels wide."""
    c = _canvas(book)
    image = kdp_pdf.render(c, wide / c.w * 72, None, 2 if wide > 500 else 3)
    return image.resize((wide, round(wide * 1.6))) if image.size != (wide, round(wide * 1.6)) else image


def front_jpg(book, wide=EBOOK_PX[0]):
    buffer = io.BytesIO()
    front(book, wide).save(buffer, "JPEG", quality=88, optimize=True)
    return buffer.getvalue()


def paper(book, pages, insides, points, trim="6x9"):
    """The whole paperback cover as one canvas (back, spine, front); same rules as the other paper books."""
    ground, ink, hot, _picture, _lines, _soft = ART[book["key"]]
    w, h = (v * 72 for v in kdp_rules.cover_in(trim, pages))
    part = kdp_rules.cover_parts(trim, pages)
    c = Canvas(w, h)
    c.fill(0, 0, w, h, ground)
    f = part["front"]
    c.clip = (f[0], 0, w, h)
    _front(Pen(c, f), book)
    c.clip = None
    accent = hot if ink != "#ffffff" else next((line[2] for line in ART[book["key"]][4] if len(line) > 2), "#ffd98a")
    kdp_covers._back(c, part["back"], part, ink, accent, "In this book", points, insides)
    s = part["spine"]
    if pages >= kdp_rules.SPINE_TEXT_MIN_PAGES:
        title = book["meta"]["title"]
        size = min(13, (s[2] - s[0] - 2 * kdp_rules.SPINE_SIDE_IN * 72) / 1.06)
        long = kdp_pdf.width(title, size, True)
        if size >= 7:                                    # a thin spine stays empty; smaller letters are not allowed in print
            c.text((s[0] + s[2]) / 2 - 0.275 * size, (s[1] + s[3] + long) / 2, title, size, True, ink, -90)
    return c
