"""ebook_covers_two.py - picture ideas for the second row of how-to books, drawn with the same pen as ebook_covers.py."""
import math

from kdp_pdf import circle, curve, spin


def _key(p, b, ink, hot):
    """A door key; its head is a small house."""
    def t(pts):
        return [(x + 2, y - 6) for x, y in spin(pts, 50, 40, -38)]
    p.poly(t([(44, -2), (56, -2), (56, 44), (44, 44)]), "#ffffff")
    for y, w in ((-2, 17), (9, 12), (20, 15)):
        p.poly(t([(56, y), (56 + w, y), (56 + w, y + 6.5), (56, y + 6.5)]), "#ffffff")
    p.poly(t([(28, 44), (72, 44), (72, 68), (50, 87), (28, 68)]), "#ffffff")
    p.poly(t([(24, 65), (50, 88), (76, 65), (76, 72), (50, 95), (24, 72)]), hot)
    for x in (39.5, 51.5):
        for y in (52, 62):
            p.poly(t([(x, y), (x + 9, y), (x + 9, y + 8), (x, y + 8)]), "#ffd166" if (x, y) == (51.5, 62) else ink)


def _cartons(p, b, ink, hot):
    """Three boxes with numbers and a plant that nobody packed."""
    p.fill(-5, -5, 110, 13, "#dfe7ea")
    def carton(x, y, w, h, n):
        p.fill(x, y, w, h, "#d99a5b")
        p.fill(x, y + h - 5, w, 5, "#c4843f")
        p.fill(x + w / 2 - 3, y + h - 13, 6, 13, "#f3d9b8")
        p.soft(x + 4, y + 4, 15, 13, 1, "#ffffff")
        p.text(x + 11.5, y + 7, str(n), 9.5, ink, "center")
        for i in range(2):
            p.fill(x + 22, y + 11 - i * 4.4, w - 28 - i * 5, 1.8, "#a86a2c")
    carton(8, 8, 44, 32, 1)
    carton(54, 8, 38, 27, 2)
    carton(17, 40, 36, 25, 3)
    p.poly([(65, 35), (81, 35), (83.5, 49), (62.5, 49)], hot)
    p.fill(61.5, 47, 23, 4, hot)
    for turn, high in ((-52, 19), (-24, 24), (0, 27), (24, 24), (52, 19)):
        p.poly(spin(curve((73, 51), (67, 51 + high / 2), (73, 51 + high)) + curve((73, 51 + high), (79, 51 + high / 2), (73, 51)), 73, 51, turn), "#4f9d69")


def _paws(p, b, ink, hot):
    """Big and small prints walk across the cover beside each other."""
    def paw(x, y, size, turn, colour):
        def t(pts):
            return spin([(x + a * size, y + c * size) for a, c in pts], x, y, turn)
        p.poly(t(curve((0, 8), (7, 8), (8, 0), (12, -4), n=20) + curve((12, -4), (17, -11), (7, -15), (0, -11), n=20) + curve((0, -11), (-7, -15), (-17, -11), (-12, -4), n=20) + curve((-12, -4), (-8, 0), (-7, 8), (0, 8), n=20)), colour)
        for a, c, r, tall in ((-14, 9, 4, 5.4), (-5.4, 17, 4.3, 6), (5.4, 17, 4.3, 6), (14, 9, 4, 5.4)):
            p.poly(t([(a + px * r, c + py * tall) for px, py in ((math.cos(k * math.pi / 15), math.sin(k * math.pi / 15)) for k in range(30))]), colour)
    for x, y in ((24, 13), (47, 32), (30, 57)):
        paw(x, y, .78, -14, "#ffffff")
    for x, y in ((68, 10), (83, 29), (68, 49), (84, 66)):
        paw(x, y, .46, 10, hot)


def _table(p, b, ink, hot):
    """Lights over a laid table with one cake."""
    line = curve((-4, 82), (25, 68), (75, 68), (104, 82), n=120)
    p.path(line, "#ffffff", .8)
    for i in range(9):
        x, y = line[int((i + .5) / 9 * 120)]
        p.fill(x - 1.1, y - 3, 2.2, 3, "#ffffff")
        p.disc(x, y - 5.4, 3.3, (hot, "#ffd166", "#ffffff")[i % 3])
    p.fill(6, 22, 88, 5, "#ffffff")
    p.poly([(9, 22), (91, 22), (88, 8), (12, 8)], "#f4e4da")
    for i in range(8):
        p.poly([(11 + i * 9.9, 22), (20.9 + i * 9.9, 22), (15.9 + i * 9.9, 16)], hot if i % 2 else "#ffffff")
    p.fill(36, 27, 28, 2, ink)
    p.fill(38, 29, 24, 10, "#ffffff")
    p.fill(38, 32.6, 24, 2.6, hot)
    p.fill(42, 39, 16, 8, "#ffffff")
    p.fill(42, 41.6, 16, 2.2, "#ffd166")
    p.fill(49.2, 47, 1.6, 5, ink)
    p.poly(curve((50, 51), (47.4, 54), (50, 57)) + curve((50, 57), (52.6, 54), (50, 51)), "#ffd166")
    for x in (14, 25, 71, 82):
        p.poly([(x - 1.4, 34), (x + 5.4, 34), (x + 2.7, 29.6), (x + 1.3, 29.6)], "#ffffff")
        p.fill(x + 1.6, 27, .9, 3, "#ffffff")


def _clock(p, b, ink, hot):
    """A day's clock; only the slice after work is coloured."""
    cx, cy, r = 50, 41, 34
    p.disc(cx, cy, r, "#ffffff")
    p.poly([(cx, cy)] + circle(cx, cy, r - 5, a=-90, b=-180, n=40) + [(cx, cy)], hot)
    for n in range(12):
        a, c = circle(cx, cy, r - 3.4, a=90 - n * 30, b=91 - n * 30)[0], circle(cx, cy, r - (9 if n % 3 == 0 else 6.5), a=90 - n * 30, b=91 - n * 30)[0]
        p.path([a, c], ink, 1.8 if n % 3 == 0 else .9)
    p.path([(cx, cy), (cx - 5, cy - 17)], ink, 3.6)
    p.path([(cx, cy), (cx, cy - 26)], ink, 2.2)
    p.disc(cx, cy, 3, ink)
    for i, (a, w) in enumerate(((9, 5), (7, 6))):
        p.soft(cx - 25 + i * 4, cy - 9 - i * 5.4, a, 1.8, .8, "#ffffff")
        p.soft(cx - 9 - w + i, cy - 9 - i * 5.4, w - 1, 1.8, .8, "#ffffff")


def _jar(p, b, ink, hot):
    """A jar that is two thirds full, with a mark for every month and one star on its label."""
    p.soft(20, 6, 60, 58, 9, "#ffffff")
    p.fill(29, 60, 42, 9, "#ffffff")
    p.soft(23, 9, 54, 52, 7, "#d9ebf0")
    p.fill(32, 58, 36, 11, "#d9ebf0")
    p.soft(26, 68, 48, 8, 2, "#ffd98a")
    for r in range(6):
        for c in range(6):
            if r == 5 and c in (0, 4, 5):
                continue
            x = 29.5 + c * 8 + (r % 2) * 1.2
            p.disc(x, 13.6 + r * 6.1, 4.2, "#e39a2c")
            p.disc(x - .5, 14.1 + r * 6.1, 3.4, "#ffc94d")
    p.disc(50, 31, 15.5, "#ffffff")
    p.poly([circle(50, 30.6, 12 if k % 2 == 0 else 5, a=90 + k * 36, b=91 + k * 36)[0] for k in range(10)], hot)


def _hundred(p, b, ink, hot):
    """A hundred cells; the coloured ones climb like stairs, and the last one is chosen."""
    w, h, x0, y0 = 8.4, 5.3, 8, 4
    for c in range(10):
        for r in range(10):
            x, y = x0 + c * w, y0 + r * h
            p.fill(x + .35, y + .35, w - .7, h - .7, ("#ffd166" if r == c else hot) if r <= c else "#ffffff")
            if r == c and c < 9:
                p.path([(x + 2.6, y + 2.6), (x + 3.8, y + 1.4), (x + 6, y + 4)], ink, .9)
    x, y = x0 + 9 * w, y0 + 9 * h
    p.path([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y - .5)], "#ffffff", 1.4)
    p.fill(x + w - 1.4, y - 1.4, 2.8, 2.8, "#ffffff")


def _beds(p, b, ink, hot):
    """Three rows in the earth, each with a label stick; the notebook of the garden is the soil."""
    p.fill(-5, -5, 110, 35, "#5a3b28")
    p.fill(-5, 27.5, 110, 2.5, "#7a5338")
    def leaf(x, y, turn, long, colour, fat=.32):
        p.poly(spin(curve((x, y), (x - long * fat, y + long * .5), (x, y + long)) + curve((x, y + long), (x + long * fat, y + long * .5), (x, y)), x, y, turn), colour)
    for turn, long in ((-58, 20), (-30, 27), (0, 31), (30, 27), (58, 20)):      # lettuce
        leaf(18, 29, turn, long, "#7cc36a", .42)
    p.path([(50, 29), (50, 70)], "#2f7a46", 1.8)                               # bean with red flowers
    for y, side in ((37, 1), (45, -1), (53, 1), (61, -1)):
        leaf(50, y, -62 * side, 15, "#4f9d58", .4)
    for x, y in ((45.4, 55), (55, 65), (50, 72)):
        p.disc(x, y, 3.4, hot)
        p.disc(x, y, 1.3, "#ffd166")
    p.poly(curve((74, 28), (75, 14), (80.6, 1)) + curve((80.6, 1), (86, 14), (86, 28)) + curve((86, 28), (80, 34), (74, 28)), hot)   # a whole carrot in the earth
    for y, x0, x1 in ((22.5, 75.4, 79.4), (16.5, 80.6, 84.2), (10.5, 77.6, 80.4)):
        p.path([(x0, y), (x1, y)], "#a8391f", .8)
    for x, y in ((9, 18), (23, 9), (36, 20), (52, 8), (62, 17), (94, 11), (42, 3), (12, 2)):
        p.disc(x, y, 1.1, "#7a5338")
    for turn in (-32, -11, 11, 32):
        leaf(80, 30, turn, 29, "#4f9d58", .16)
    for x, n in ((33.5, 3), (65, 2), (93, 3)):
        p.fill(x - .8, 23, 1.6, 14, "#e9d8b4")
        p.soft(x - 5, 35, 10, 9, 1, "#ffffff")
        for i in range(n):
            p.fill(x - 3.4, 41 - i * 2.4, 6.8 - i * 1.6, .9, ink)


def _kitchen(p, b, ink, hot):
    """A kitchen table that is a school in the morning: book, pencil, apple, mug, under a lamp."""
    p.path([(50, 70), (50, 67)], "#ffffff", 1)
    p.poly([(44, 67), (56, 67), (63, 57), (37, 57)], hot)
    p.poly(curve((45, 57), (50, 51.6), (55, 57)), "#ffe7a8")
    p.fill(4, 20, 92, 5, "#ffffff")
    for x in (12, 83):
        p.fill(x, -5, 5, 25, "#ffffff")
    p.poly([(50, 27), (50, 44), (28, 47), (28, 30)], "#ffffff")                 # open book, standing towards us
    p.poly([(50, 27), (50, 44), (72, 47), (72, 30)], "#eef3ea")
    p.path([(50, 26.6), (50, 44)], ink, .9)
    for i in range(4):
        p.path([(32, 42.6 - i * 3.3), (46.5, 40.6 - i * 3.3)], ink, .9)
    p.poly([(56, 33), (67, 34.4), (61.5, 42)], hot)
    p.fill(28, 25, 44, 2, ink)
    p.disc(83, 31, 6, "#d9523c")                                               # apple
    p.disc(80.6, 31.6, 5.4, "#d9523c")
    p.path([(82, 36), (83.4, 40)], "#7a4a2a", 1.2)
    p.poly(curve((83.2, 38), (87, 42), (90, 39)) + curve((90, 39), (87, 36.6), (83.2, 38)), "#8fce7b")
    p.soft(9, 25, 12, 13, 1.6, "#ffd166")                                      # mug with pencils
    for x, top, colour in ((11.4, 49, hot), (14.6, 53, "#ffffff"), (17.6, 47, "#8fce7b")):
        p.fill(x - 1.1, 38, 2.2, top - 38, colour)
        p.poly([(x - 1.1, top), (x + 1.1, top), (x, top + 3)], "#f3d9b8")


def _lamp_book(p, b, ink, hot):
    """An open book under the moon, with a bookmark; its pages are hills."""
    p.disc(74, 58, 12, "#ffe7a8")
    p.disc(79, 61, 10.5, "#3a2f5b")
    for x, y, r in ((16, 66, 1), (32, 55, .8), (52, 64, 1.1), (45, 49, .7), (90, 40, .9), (12, 46, .7)):
        p.disc(x, y, r, "#ffffff")
    for lift, colour in ((0, hot), (3, "#ffffff"), (5, "#eadfcf"), (7, "#ffffff")):
        p.poly([(50, 9 + lift)] + curve((50, 9 + lift), (30, 18 + lift), (6, 12 + lift)) + curve((6, 30 + lift), (30, 38 + lift), (50, 29 + lift)), colour)
        p.poly([(50, 9 + lift)] + curve((50, 9 + lift), (70, 18 + lift), (94, 12 + lift)) + curve((94, 30 + lift), (70, 38 + lift), (50, 29 + lift)), colour)
    p.path([(50, 16), (50, 36)], ink, .9)
    for i in range(4):
        y = 34 - i * 4.4
        p.path(curve((12, y), (30, y + 4), (45, y - 1.6)), "#b9ac9a", .9)
        if i != 1:
            p.path(curve((55, y - 1.6), (70, y + 4), (88, y)), "#b9ac9a", .9)
    p.poly([(60, 34), (65, 35.2), (65, 8), (62.5, 11), (60, 7.4)], hot)


def _letters(p, b, ink, hot):
    """Three envelopes; the open one shows a letter whose first line is already written."""
    def envelope(x, y, w, h, colour, flap):
        p.fill(x, y, w, h, colour)
        p.poly([(x, y + h), (x + w, y + h), (x + w / 2, y + h * .42)], flap)
        p.path([(x, y + h), (x + w / 2, y + h * .42), (x + w, y + h)], ink, .9)
    envelope(50, 36, 42, 26, "#ffffff", "#e8eef2")
    envelope(6, 30, 42, 26, "#ffd166", "#f2b93c")
    p.fill(25, 14, 54, 47, "#ffffff")
    p.path([(25, 14), (25, 61), (79, 61), (79, 14)], ink, .9)
    p.fill(30, 52, 20, 3.4, hot)
    for i, w in enumerate((43, 39, 43, 28)):
        p.fill(30, 45 - i * 4.4, w, 1.6, "#9fb0ba")
    x, y, w, h = 19, 3, 66, 30
    p.poly([(x, y), (x + w, y), (x + w, y + h), (x + w / 2, y + 10), (x, y + h)], hot)
    p.path([(x, y + h), (x + w / 2, y + 10), (x + w, y + h)], "#ffffff", 1.2)


# key: (paper colour, words, accent, picture, title lines, sub colour); the lines are the real title of the book
ART = {
    "first-flat": ("#2d4a7c", "#ffffff", "#ff8a5b", _key, (("Your First", 18), ("Flat", 27, "#ffd166")), "#d5dff0"),
    "moving-house": ("#f3efe4", "#22404d", "#d9523c", _cartons, (("Moving", 23, "#c8432e"), ("House", 23)), "#4b6470"),
    "pet-year": ("#2f7f79", "#ffffff", "#ffc86b", _paws, (("A Year", 22), ("with a Pet", 18, "#ffd98a")), "#d2ebe7"),
    "small-events": ("#5b2a55", "#ffffff", "#f27d72", _table, (("Small", 24), ("Events", 24, "#ffd166")), "#ecd9ea"),
    "side-job-records": ("#1d3b3f", "#ffffff", "#f29b38", _clock, (("Side Job", 21, "#ffc27a"), ("Records", 21)), "#cfe0e1"),
    "one-big-thing": ("#b23a48", "#ffffff", "#2b8a9e", _jar, (("One", 22), ("Big Thing", 18.5, "#ffd98a")), "#f8d9dc"),
    "spreadsheet-exercises": ("#23304f", "#ffffff", "#3fa58c", _hundred, (("100", 25, "#ffd166"), ("Spreadsheet", 15), ("Exercises", 17.5)), "#d3dcee"),
    "garden-notes": ("#dcebc9", "#234a2c", "#e2603f", _beds, (("A Garden", 20.5), ("in Notes", 22, "#c2472b")), "#3f5f44"),
    "teaching-at-home": ("#35608a", "#ffffff", "#f2934a", _kitchen, (("School at the", 13.4), ("Kitchen", 19.5, "#ffd98a"), ("Table", 19.5)), "#d6e4f1"),
    "reading-more": ("#3a2f5b", "#ffffff", "#e8705f", _lamp_book, (("Read", 27, "#ffd98a"), ("More Books", 17.6)), "#ddd6ee"),
    "work-letters": ("#7fb8b0", "#17383b", "#d1495b", _letters, (("60 Letters", 18.4, "#9c2338"), ("for Work", 21)), "#1f4a4d"),
}
