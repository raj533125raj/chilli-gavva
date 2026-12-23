"""kdp_covers.py - full paperback covers (U1-D): back, spine and front on one CMYK page, all pictures drawn by this code.

Every front has one picture idea and a title that can be read at 120 pixels. No people, no logos, no brand names. The back
has five points taken from the finished pages, two real inside pages as a picture and an empty barcode area. Sizes come
from kdp_rules; kdp_rules.check_cover reads the finished file back.
"""
import kdp_covers2
import kdp_pdf
import kdp_rules
from kdp_pdf import circle, curve, round_rect, spin

IN = 72.0


class Pen:
    """Draws on the front in units of 1/100 of its width; (0, 0) is the lower left corner of the trimmed front."""
    def __init__(self, c, box):
        self.c, self.x, self.y = c, box[0], box[1]
        self.u = (box[2] - box[0]) / 100
        self.H = (box[3] - box[1]) / self.u

    def _p(self, pts):
        return [(self.x + x * self.u, self.y + y * self.u) for x, y in pts]

    def poly(self, pts, color):
        self.c.poly(self._p(pts), color)

    def fill(self, x, y, w, h, color):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color)

    def disc(self, x, y, r, color, ry=None):
        self.poly(circle(x, y, r, ry, n=96), color)

    def soft(self, x, y, w, h, r, color):
        self.poly(round_rect(x, y, w, h, r), color)

    def path(self, pts, color, w, close=False):
        self.c.path(self._p(pts), color, w * self.u, close)

    def text(self, x, y, s, size, color, align="left", bold=True):
        put = {"left": self.c.text, "center": self.c.center, "right": self.c.right}[align]
        put(self.x + x * self.u, self.y + y * self.u, s, size * self.u, bold, color)

    def wide(self, s, size, bold=True):
        return kdp_pdf.width(s, size, bold)

    def title(self, x, top, lines, color, room=88, align="left", lead=1.02):
        """Lines of (words, size[, colour]) downwards from `top`; a line that is too wide gets smaller. Returns the lowest edge."""
        y = top
        for line in lines:
            s, size = line[0], line[1]
            size = min(size, room / self.wide(s, 1))
            y -= size * 0.76
            self.text(x, y, s, size, line[2] if len(line) > 2 else color, align)
            y -= size * (lead - 0.76)
        return y

    def small(self, x, top, s, size, color, room=88, align="left"):
        """The subtitle; never under 8 pt."""
        size = max(size, 8 / self.u)
        for line in kdp_pdf.wrap(s, size, room):
            top -= size
            self.text(x, top, line, size, color, align, False)
            top -= size * 0.38
        return top


# ---- twelve fronts, one idea each ------------------------------------------------------------------------

def _glasses(p, b):
    navy, red = "#16324f", "#d8432b"
    p.title(50, p.H - 9, [("Large Print", 17)], navy, 86, "center")
    y = p.H * 0.50
    for x, s in ((27, str(b["year"])[:2]), (73, str(b["year"])[2:])):
        p.disc(x, y, 23, navy)
        p.disc(x, y, 18.6, "#ffffff")
        p.text(x, y - 8.6, s, 24, red, "center")
    p.path(curve((46, y + 5), (50, y + 11), (54, y + 5)), navy, 4)
    p.path([(5, y + 8), (-6, y + 14)], navy, 4.5)
    p.path([(95, y + 8), (106, y + 14)], navy, 4.5)
    p.title(50, 37, [("Planner", 22)], navy, 88, "center")
    p.small(50, 15, b["subtitle"], 2.9, navy, 80, "center")


def _scissors(p, b):
    white, coral, dark = "#ffffff", "#ff7a59", "#0a3f42"
    y = p.title(8, p.H - 8, [(str(b["year"]), 22, "#ffd27a"), ("Appointment", 14.6), ("Book", 14.6)], white, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, white, 84)
    cx, cy, r = 50, 26.5, 29
    p.disc(cx, cy, r + 3, dark)
    p.disc(cx, cy, r, white)
    for i in range(12):
        long = 6 if i % 3 == 0 else 3.4
        p.poly(spin([(cx - 0.9, cy + r - 3), (cx + 0.9, cy + r - 3), (cx + 0.9, cy + r - 3 - long), (cx - 0.9, cy + r - 3 - long)], cx, cy, -30 * i), dark)
    for turn, long in ((-38, 26), (28, 20)):
        blade = [(cx - 2.6, cy - 6), (cx - 2.6, cy + long * 0.5), (cx, cy + long), (cx + 2.6, cy + long * 0.5), (cx + 2.6, cy - 6)]
        p.poly(spin(blade, cx, cy, turn), dark)
        p.path(spin([(cx, cy - 4), (cx, cy - 10)], cx, cy, turn), coral, 4)
        p.path(spin(circle(cx, cy - 16.5, 5.6, 6.8), cx, cy, turn), coral, 3.2, True)
    p.disc(cx, cy, 2, "#ffd27a")


def _boots(p, b):
    ink = "#3b2a1a"
    y = p.title(8, p.H - 8, [(str(b["year"]), 20, "#c8371f"), ("Family", 22), ("Planner", 21)], ink, 84, lead=0.98)
    p.small(8, y - 2, b["subtitle"], 2.8, ink, 80)
    p.fill(-5, -5, 110, 16, "#c98a1b")
    p.fill(-5, 10.4, 110, 1.2, "#a56f12")

    def boot(x, y, h, color, band):
        p.soft(x - 0.02 * h, y - 0.05 * h, 0.90 * h, 0.16 * h, 0.05 * h, ink)
        p.soft(x, y, 0.84 * h, 0.40 * h, 0.19 * h, color)
        p.soft(x, y, 0.45 * h, h, 0.07 * h, color)
        p.soft(x - 0.015 * h, y + 0.86 * h, 0.48 * h, 0.14 * h, 0.04 * h, band)
    x = 4
    for h, color, back, band in ((33, "#1f5f8b", "#174766", "#f4f1e8"), (26.5, "#c8371f", "#962815", "#f4f1e8"),
                                 (17, "#2f7d4f", "#235d3b", "#f4f1e8"), (11.5, "#7a3e8c", "#5b2d69", "#f4f1e8")):
        boot(x + 0.17 * h, 9.5 + 0.05 * h, h, back, band)
        boot(x, 6.5, h, color, band)
        x += 1.0 * h + 0.8


def _receipt(p, b):
    ink, green = "#1d2b24", "#16905a"
    left, right, low = 11, 89, 9
    n = 13
    zig = [(right - (right - left) * i / (2 * n), low + (3 if i % 2 else 0)) for i in range(2 * n + 1)]
    p.poly([(left + 2, p.H + 9), (right + 2, p.H + 9)] + [(x + 2, y - 1.6) for x, y in zig], "#0c4a2f")
    p.poly([(left, p.H + 9), (right, p.H + 9)] + zig, "#ffffff")
    y = p.title(18, p.H - 8, [(str(b["year"]), 20, green), ("Bill and", 13), ("Budget", 13), ("Planner", 13)], ink, 64)
    y = p.small(18, y - 1.5, b["subtitle"], 2.8, ink, 62) - 4.5
    step = (y - 15.5) / 5
    for i, w in enumerate((30, 22, 34, 18)):
        yy = y - i * step
        p.fill(18, yy - 2, w, 2.4, "#c9d3cd")
        p.path([(71, yy - 0.8), (73.6, yy - 3), (79.5, yy + 2.4)], green, 1.7)
    p.fill(18, y - 4 * step + 1.6, 64, 0.8, ink)
    p.fill(18, y - 4 * step - 4, 20, 3, ink)
    p.fill(62, y - 4 * step - 4, 20, 3, ink)


def _bars(p, b):
    ink, blue, orange = "#151515", "#1f4fd1", "#f2641c"
    y = p.title(8, p.H - 8, [("Income", 20, blue), ("and Expense", 14), ("Log", 20, orange)], ink, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, ink, 80)
    mid = 25
    up = (10, 14, 12, 19, 17, 24, 21, 28, 25, 33, 30, 38)
    down = (8, 15, 9, 13, 20, 12, 17, 13, 21, 15, 18, 14)
    for i, (a, d) in enumerate(zip(up, down)):
        a, d = a * 0.76, d * 0.9
        x = 8 + i * 7.1
        p.fill(x, mid + 0.9, 5.4, a - 2.7, blue)
        p.poly(circle(x + 2.7, mid + a - 1.9, 2.7, a=0, b=180), blue)
        p.fill(x, mid - 0.9 - d + 2.7, 5.4, d - 2.7, orange)
        p.poly(circle(x + 2.7, mid - 0.9 - d + 2.7, 2.7, a=180, b=360), orange)


def _parcel(p, b):
    ink, red, dark = "#2b2118", "#c22f2f", "#b3854f"
    for x in (20, 47, 81):                                 # soft folds in the paper
        p.path([(x, -5), (x + 3, p.H + 5)], dark, 0.35)
    cx, cy = 66, 33
    p.fill(cx - 1.7, -5, 3.4, p.H + 10, red)
    p.fill(-5, cy - 1.7, 110, 3.4, red)
    top, low = p.H - 9, 60
    p.soft(9.2, low - 1.2, 84, top - low, 3, "#8f6532")
    p.soft(8, low, 84, top - low, 3, "#fffaf0")
    p.path(round_rect(10.4, low + 2.4, 79.2, top - low - 4.8, 2), ink, 0.6, True)
    y = p.title(15, top - 7, [("Order Book", 14), ("for Small", 14), ("Shops", 14)], ink, 70)
    p.small(15, y - 1.5, b["subtitle"], 2.7, ink, 70)
    for side in (-1, 1):
        loop = curve((cx, cy), (cx + side * 25, cy + 27), (cx + side * 33, cy - 9), (cx, cy))
        p.poly(loop, red)
        p.poly(spin(loop, cx + side * 9.5, cy + 3.6, 0, 0.5), "#8f1f1f")
        p.poly([(cx, cy), (cx + side * 11, cy - 24), (cx + side * 15.5, cy - 20), (cx + side * 19, cy - 23), (cx + side * 4, cy)], red)
    p.soft(cx - 4, cy - 4, 8, 8, 2.4, "#a32626")


def _blueprint(p, b):
    w, thin = "#ffffff", "#2f639a"
    for i in range(-1, 21):
        p.fill(i * 5 - 0.1, -5, 0.2, p.H + 10, thin)
    for i in range(-1, int(p.H / 5) + 2):
        p.fill(-5, i * 5 - 0.1, 110, 0.2, thin)
    y = p.title(8, p.H - 8, [("Home", 22, "#ffd166"), ("Maintenance", 14), ("Log", 14)], w, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, w, 80)
    L = lambda pts, k=1.1, close=False, col=w: p.path([(x, 1 + y * 0.87) for x, y in pts], col, k, close)
    L([(18, 8), (82, 8), (82, 40), (18, 40)], 1.6, True)
    L([(11, 38), (50, 64), (89, 38)], 2.4)
    L([(68, 52), (68, 62), (75, 62), (75, 47.4)], 1.4)
    L([(18, 24), (82, 24)])
    L([(50, 8), (50, 40)])
    L([(24, 8), (24, 20), (32, 20), (32, 8)])                       # door
    p.disc(30.2, 12.8, 0.8, "#ffd166")
    L([(38, 13), (46, 13), (46, 20), (38, 20)], 1.1, True)           # window
    L([(42, 13), (42, 20)], 0.7)
    L([(54 + 0, 8), (54, 12), (59, 12), (59, 16), (64, 16), (64, 20), (69, 20), (69, 24)], 1.3)   # stairs
    L([(24, 27), (24, 33), (28, 33)]), L([(24, 29.5), (43, 29.5), (43, 27)])                      # bed
    L(circle(66, 32, 4.6), 1.1, True, "#ffd166"), L([(66, 40), (66, 36.6)], 0.8, col="#ffd166")   # lamp
    L([(78, 24), (78, 11), (73, 11)], 1.3, col="#ffd166"), L(circle(71.4, 11, 1.6), 1, True, "#ffd166")
    L([(18, 3.4), (82, 3.4)], 0.6), L([(18, 1.8), (18, 5)], 0.6), L([(82, 1.8), (82, 5)], 0.6)
    L(circle(50, 48, 4), 1.1, True), L([(46, 48), (54, 48)], 0.7), L([(50, 44), (50, 52)], 0.7)


def _car(p, b):
    ink = "#3a2015"
    y = p.title(8, p.H - 9, [("Car Service", 18), ("and Mileage", 14), ("Log", 24, "#c8401f")], ink, 84)
    p.small(8, y - 2, b["subtitle"], 3.2, ink, 80)
    cy = 24
    for r, col in ((50, "#7a2e1d"), (44, "#c8401f"), (36, "#ec7a26"), (28, "#f6b63c"), (20, "#f4e3c1")):
        p.poly(circle(50, cy, r, a=0, b=180, n=120), col)
    p.fill(-5, -5, 110, 29.4, ink)
    for x in (-2, 22, 46, 70, 94):
        p.fill(x, 9, 13, 1.8, "#f6b63c")
    base = 25
    p.poly(curve((25, base + 13), (31, base + 29), (45, base + 27)) + curve((60, base + 27), (66, base + 27), (76, base + 13)), "#1c6e7d")
    p.soft(14, base + 1, 73, 14.5, 6, "#1c6e7d")
    p.poly(curve((31, base + 14.5), (35, base + 25), (45, base + 24)) + [(47.5, base + 24), (47.5, base + 14.5)], "#dff1ee")
    p.poly([(50.5, base + 14.5), (50.5, base + 24)] + curve((58, base + 24), (64, base + 23), (70, base + 14.5)), "#dff1ee")
    p.fill(14.6, base + 6.2, 71.8, 1.2, "#f4e3c1")
    p.soft(12, base + 1.4, 77, 3.2, 1.6, "#d9d2c3")
    p.disc(84, base + 10.4, 2.1, "#fff3c4")
    p.fill(49.6, base + 9, 4.4, 1, "#d9d2c3")
    for x in (30, 70):
        p.disc(x, base + 1, 8.2, "#221510")
        p.disc(x, base + 1, 4, "#d9d2c3")


def _door(p, b):
    light, white = "#ffd35c", "#ffffff"
    p.poly([(44, 40), (78, 40), (62, -5), (-5, -5), (-5, 2)], "#4a4a5e")
    p.poly([(48, 40), (76, 40), (54, -5), (4, -5)], light)
    p.fill(44, 38.5, 36, 60, "#0f1226")
    p.fill(47, 40, 30, 55.5, light)
    p.poly([(77, 40), (77, 95.5), (95, 101), (95, 32)], "#e2603c")
    p.poly([(80.5, 45), (80.5, 64), (91.5, 63), (91.5, 41)], "#c44d2d")
    p.poly([(80.5, 70), (80.5, 90), (91.5, 93.4), (91.5, 70)], "#c44d2d")
    p.disc(80, 66.6, 1.7, white)
    p.title(8, p.H - 9, [("Job Search", 17.5)], white, 84)
    p.title(8, p.H - 27, [("Log", 25, light)], white, 34)
    p.small(8, p.H - 56, b["subtitle"], 3.2, white, 32)


def _rocket(p, b):
    white, sun = "#ffffff", "#ffd23f"
    for x, y, r in ((12, 62, .7), (88, 92, .9), (20, 84, .6), (80, 60, .6), (92, 72, .8), (8, 95, .8), (30, 70, .5), (70, 98, .6), (94, 47, .6), (6, 45, .7)):
        p.disc(x, y, r, white)
    p.title(50, p.H - 9, [("My", 14, white), ("Reading", 22, sun), ("Log", 19, white)], white, 86, "center", 0.98)
    p.disc(83, 77, 7.5, "#ff7d6b")
    p.path(spin(circle(83, 77, 12, 3), 83, 77, 18), "#ffc2b8", 1.1, True)
    p.y += 2.8 * p.u                       # the scene stands a little higher than the words under it
    # the open book
    for side, page, edge in ((-1, "#fff6e0", "#f2dfb4"), (1, "#ffffff", "#f2dfb4")):
        top = curve((50, 21), (50 + side * 14, 31), (50 + side * 41, 25))
        p.poly(curve((50, 9), (50 + side * 14, 19), (50 + side * 44, 12)) + [(50 + side * 44, 23)] + top[::-1], "#e94f64")
        p.poly(curve((50, 13), (50 + side * 14, 23), (50 + side * 41, 16)) + top[::-1], page)
        for k in (0, 1):
            p.path(curve((50 + side * 6, 18.7 + k * 3.0), (50 + side * 16, 24 + k * 3), (50 + side * 35, 20 + k * 2.4)), edge, 0.8)
    # smoke and rocket
    for x, y, r in ((42, 30, 6), (57, 29, 7), (50, 33, 7), (37, 25.5, 4), (64, 25.5, 4.4)):
        p.disc(x, y, r, "#cfd6ff")
    p.poly(curve((44, 46), (46, 34), (50, 30), (54, 34), (56, 46)), "#ff9f1c")
    p.poly(curve((47, 46), (48, 38), (50, 36), (52, 38), (53, 46)), sun)
    for side in (-1, 1):
        p.poly([(50 + side * 8, 58), (50 + side * 17, 46), (50 + side * 16, 42), (50 + side * 7, 47)], "#e94f64")
    body = curve((50, 84), (39, 73), (39, 56), (43.5, 45)) + curve((56.5, 45), (61, 56), (61, 73), (50, 84))
    p.poly(body, white)
    p.poly(curve((50, 84), (45.2, 79), (43.1, 74)) + curve((56.9, 74), (54.8, 79), (50, 84)), "#e94f64")
    p.disc(50, 63, 5.4, "#2b2f77")
    p.disc(50, 63, 3.8, "#8fd3ff")
    p.fill(43.6, 44.4, 12.8, 2.2, "#2b2f77")
    p.y -= 2.8 * p.u
    p.small(50, 11.4, b["subtitle"], 2.9, white, 88, "center")


def _roots(p, b):
    ink, leaf, soil = "#23402a", "#3f8a45", "#5a3a25"
    y = p.title(8, p.H - 8, [("Garden", 22, leaf), ("Planner", 16), ("and Log", 16)], ink, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, ink, 82)
    p.poly([(-5, -5), (105, -5), (105, 37)] + curve((105, 37), (75, 41), (40, 34), (-5, 38)), soil)
    for x, yy, r in ((8, 8, 1.6), (30, 5, 1.1), (47, 12, 1.4), (68, 6, 1.7), (92, 10, 1.2), (24, 16, .9), (75, 20, 1), (95, 25, 1.3), (4, 24, 1)):
        p.disc(x, yy, r, "#7d5638")

    def leaves(x, y0, high, n, spread, col):
        for i in range(n):
            a = -spread + 2 * spread * i / (n - 1)
            blade = curve((x, y0), (x - high * 0.20, y0 + high * 0.55), (x, y0 + high)) + curve((x, y0 + high), (x + high * 0.20, y0 + high * 0.55), (x, y0))
            p.poly(spin(blade, x, y0, a), col if i % 2 else "#5aa85a")
    for x, top, low, half, col, line in ((15, 37, 6, 6.2, "#f07f22", "#cf6413"), (85, 38, 9, 5.6, "#f07f22", "#cf6413")):
        leaves(x, top - 1, 17, 5, 42, leaf)
        p.poly(curve((x - half, top - 3), (x - half * 0.9, (top + low) / 2), (x, low)) + curve((x, low), (x + half * 0.9, (top + low) / 2), (x + half, top - 3)) + curve((x + half, top - 3), (x, top + 4), (x - half, top - 3)), col)
        for k in (0.22, 0.42, 0.6):
            yy = top - (top - low) * k
            p.path([(x - half * (0.9 - k), yy), (x, yy - 0.8)], line, 0.7)
    leaves(39, 35, 19, 5, 36, "#7a2f55")
    p.disc(39, 25, 10.5, "#9b2450")
    p.poly([(37, 16), (39, 4), (41, 16)], "#9b2450")
    p.path(circle(39, 25, 6.4, a=110, b=200), "#c2557b", 0.9)
    leaves(63, 35, 16, 4, 34, leaf)
    p.disc(63, 28.4, 7.6, "#e8415a")
    p.poly(circle(63, 28.4, 7.6, a=215, b=325), "#ffffff")
    p.poly([(61.8, 22), (63, 11), (64.2, 22)], "#ffffff")


def _booth(p, b):
    ink, red, cream = "#26303a", "#d93a32", "#fff8ea"
    for x in (6, 91):
        p.fill(x, -5, 3, p.H - 20, "#a9743d")
    n, w = 8, 110 / 8
    for i in range(n):
        x, col = -5 + i * w, red if i % 2 == 0 else cream
        p.fill(x, p.H - 20, w, 26, col)
        p.poly(circle(x + w / 2, p.H - 20, w / 2, 7, a=180, b=360), col)
    p.fill(-5, p.H - 7.6, 110, 1.2, "#a82720")
    y = p.title(50, p.H - 32, [("Craft Fair", 17), ("and Market", 14), ("Log", 17, red)], ink, 80, "center")
    p.small(50, y - 1.5, b["subtitle"], 2.8, ink, 80, "center")
    p.fill(0, 16, 100, 4, "#a9743d")
    p.fill(4, -5, 92, 21, "#2f7f86")
    for i in range(8):
        p.poly([(4 + i * 11.5, 16), (15.5 + i * 11.5, 16), (9.75 + i * 11.5, 8.5)], "#f3bf45" if i % 2 else cream)
    k = lambda pts: [(x, 20 + (y - 20) * 0.6) for x, y in pts]      # everything on the table, a little lower than drawn
    p.poly(k(curve((14, 20), (9, 32), (18, 34), (17.5, 40)) + curve((22.5, 40), (22, 34), (31, 32), (26, 20))), "#e08a3c")     # vase
    for a in (-24, 0, 24):
        p.path(k(spin([(20, 40), (20, 50)], 20, 40, a)), "#3d8b4f", 0.9)
        x, yy = k(spin([(20, 51)], 20, 40, a))[0]
        p.disc(x, yy, 2.5, red if a else "#f3bf45")
    p.fill(38, 20, 8, 12, "#e9c98d"), p.path([(42, 32), (42, 33.4)], ink, 0.6)                                               # candle
    p.poly(curve((42, 39), (39.4, 35), (42, 33)) + curve((42, 33), (44.6, 35), (42, 39)), "#f39a26")
    p.poly(circle(60, 29.4, 9.5, 8.4, a=180, b=360), "#3b5fa8"), p.fill(56, 20, 8, 1.8, "#3b5fa8")                           # bowl
    p.fill(50.5, 28.6, 19, 1.8, "#f3bf45")
    p.fill(75, 20, 13, 10, "#9b5fa5"), p.fill(80.4, 20, 2.2, 10, "#f3bf45"), p.fill(74, 29, 15, 2.4, "#7e4a88")             # box


ART = {   # make: (style name, background, spine and back ink, accent, front)
    "planner": ("big letters", "#f8ecd4", "#16324f", "#d8432b", _glasses),
    "appointments": ("flat object", "#12706f", "#ffffff", "#ffd27a", _scissors),
    "family": ("paper cut", "#f7c948", "#3b2a1a", "#c8371f", _boots),
    "bills": ("receipt", "#136b45", "#ffffff", "#ffe08a", _receipt),
    "income_expense": ("geometry", "#f4f0e6", "#151515", "#f2641c", _bars),
    "order_book": ("parcel", "#cd9f68", "#2b2118", "#a32626", _parcel),
    "home_care": ("blueprint", "#174a80", "#ffffff", "#ffd166", _blueprint),
    "car_log": ("seventies", "#f4e3c1", "#3a2015", "#c8401f", _car),
    "job_search": ("night light", "#232848", "#ffffff", "#ffd35c", _door),
    "kids_reading": ("story", "#3a3f9e", "#ffffff", "#ffd23f", _rocket),
    "garden_log": ("under the ground", "#eef4dd", "#23402a", "#3f8a45", _roots),
    "market_days": ("market stripes", "#fdf1d8", "#26303a", "#d93a32", _booth),
}
ART.update(kdp_covers2.ART)


# ---- back, spine and the whole sheet -------------------------------------------------------------------------

def _back(c, box, part, ink, accent, heading, points, insides):
    x0, y0, x1, y1 = box
    small = x1 - x0 < 6.2 * IN
    pad = (0.5 if small else 0.7) * IN
    left, room = x0 + pad, x1 - x0 - 2 * pad
    size = 12 if small else 16.5
    top = y1 - pad - size
    c.text(left, top, heading, kdp_pdf.fit(heading, room, size * 1.65, True), True, accent)
    y = top - size * 1.5
    for point in points:
        y -= size * 0.55
        for i, line in enumerate(kdp_pdf.wrap(point, size, room - size * 1.7)):
            y -= size * 1.3
            if i == 0:
                c.disc(left + size * 0.32, y + size * 0.36, size * 0.3, accent)
            c.text(left + size * 1.5, y, line, size, False, ink)
    # two real pages, above the barcode area
    pw, ph = insides[0].w, insides[0].h
    low = part["barcode"][3] + 0.22 * IN
    high = min(y - 0.35 * IN - low, (room - 0.3 * IN) / 2 * ph / pw)
    wide = high * pw / ph
    start = left + (room - 2 * wide - 0.3 * IN) / 2
    for i, page in enumerate(insides[:2]):
        x = start + i * (wide + 0.3 * IN)
        c.fill(x + 3.5, low - 3.5, wide, high, "#000000" if ink == "#ffffff" else "#8a8172")
        c.image(x, low, wide, high, kdp_pdf.render(page, 304 * wide / pw, smooth=2))
        c.rect(x, low, wide, high, "#8c8c8c", 0.6)
    if high < 1.6 * IN:
        raise ValueError("the back cover has no room for the inside pages")


def draw(book, pages, points, insides, paper="white"):
    """The whole cover as one canvas. insides: canvases of two real pages of this book."""
    trim = book["trim"]
    w, h = (v * IN for v in kdp_rules.cover_in(trim, pages, paper))
    part = kdp_rules.cover_parts(trim, pages, paper)
    _, ground, ink, accent, front = ART[book["make"]]
    c = kdp_pdf.Canvas(w, h)
    c.fill(0, 0, w, h, ground)
    f = part["front"]
    c.clip = (f[0], 0, w, h)
    front(Pen(c, f), book)
    c.clip = None
    _back(c, part["back"], part, ink, accent, "What is inside", points, insides)
    s = part["spine"]
    if pages >= kdp_rules.SPINE_TEXT_MIN_PAGES:
        size = min(15, (s[2] - s[0] - 2 * kdp_rules.SPINE_SIDE_IN * IN) / 1.06)
        long = kdp_pdf.width(book["title"], size, True)
        c.text((s[0] + s[2]) / 2 - 0.275 * size, (s[1] + s[3] + long) / 2, book["title"], size, True, ink, -90)
    return c


def front_box(trim, pages, paper="white"):
    return kdp_rules.cover_parts(trim, pages, paper)["front"]


def front_picture(canvas, trim, pages, wide=120, paper="white"):
    """The trimmed front as a picture `wide` pixels wide: what a buyer sees in a list of results."""
    box = front_box(trim, pages, paper)
    return kdp_pdf.render(canvas, wide / (box[2] - box[0]) * 72, box, 3 if wide < 500 else 2)
