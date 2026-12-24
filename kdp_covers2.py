"""kdp_covers2.py - eight more front pictures (U1-K), drawn with the same Pen as kdp_covers. One idea each; no people, no logos."""
from kdp_pdf import circle, curve, round_rect, spin


def _rings(p, b):
    ink, gold, dark = "#4a2236", "#d9a441", "#a87421"
    y = p.title(50, p.H - 9, [("Our Wedding", 15.4), ("Planning Book", 13.4)], ink, 86, "center")
    p.small(50, y - 2.5, b["subtitle"], 2.7, ink, 78, "center")
    cy = 37
    for side in (-1, 1):                                             # two twigs that hold the rings
        for i in range(8):
            a = 200 + i * 17 if side < 0 else 340 - i * 17
            x0, y0 = circle(50, cy + 3, 37, a=a, b=a + 1)[0]
            leaf = curve((x0, y0), (x0 - 4, y0 + 5), (x0, y0 + 11)) + curve((x0, y0 + 11), (x0 + 4, y0 + 5), (x0, y0))
            p.poly(spin(leaf, x0, y0, side * -58 + (a - 270)), "#7f9c79" if i % 2 else "#a3bb98")
    def ring(x, a, b_):
        p.path(circle(x, cy, 17, a=a, b=b_), dark, 5.4)
        p.path(circle(x, cy, 17, a=a, b=b_), gold, 4.2)
        p.path(circle(x, cy, 18, a=a, b=b_), "#f1cf82", 0.8)
    ring(40, 0, 360)
    ring(60, 0, 360)
    ring(40, 10, 80)                                                 # the left ring passes over the right one at the top
    p.poly([(60, cy + 18), (54.5, cy + 25), (57, cy + 28.5), (63, cy + 28.5), (65.5, cy + 25)], "#ffffff")
    p.path([(60, cy + 18), (54.5, cy + 25), (57, cy + 28.5), (63, cy + 28.5), (65.5, cy + 25), (60, cy + 18)], ink, 0.7)
    p.path([(54.5, cy + 25), (65.5, cy + 25)], ink, 0.6)


def _pencil(p, b):
    white, ink = "#ffffff", "#3a1210"
    y = p.title(8, p.H - 8, [("Undated Teacher", 11, "#ffe9a8"), ("Lesson", 23), ("Planner", 21.6)], white, 88)
    p.small(8, y - 2, b["subtitle"], 2.8, white, 80)
    def turn(pts):
        return spin(pts, 50, 30, -14)
    y0, h = 21, 17
    p.poly(turn([(-20, y0 - 2.4), (84, y0 - 2.4), (101, y0 + h / 2 - 2.4), (84, y0 + h - 2.4), (-20, y0 + h - 2.4)]), "#c33d23")
    for i, color in enumerate(("#f2b51d", "#ffcf3f", "#e09c0f")):
        p.poly(turn([(8, y0 + i * h / 3), (78, y0 + i * h / 3), (78, y0 + (i + 1) * h / 3), (8, y0 + (i + 1) * h / 3)]), color)
    p.poly(turn([(78, y0), (96, y0 + h / 2), (78, y0 + h)]), "#f3d9b1")
    p.poly(turn([(90, y0 + h / 3), (96, y0 + h / 2), (90, y0 + 2 * h / 3)]), ink)
    p.poly(turn([(-1, y0), (8, y0), (8, y0 + h), (-1, y0 + h)]), "#cfd5da")
    for x in (1.5, 4.5):
        p.path(turn([(x, y0), (x, y0 + h)]), "#8d979f", 0.8)
    p.poly(turn([(-14, y0), (-1, y0), (-1, y0 + h), (-14, y0 + h)]), "#f7a7b0")
    p.path(curve((97, 17), (80, 6), (62, 12), (40, 7)) + curve((40, 7), (30, 5), (18, 9), (8, 7)), white, 1.3)


def _bottle(p, b):
    ink, blue, pink = "#123a4a", "#1c8fb3", "#ef476f"
    y = p.title(8, p.H - 8, [("Cleaning", 18), ("Business", 18), ("Client Log", 16, pink)], ink, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, ink, 82)
    p.fill(-5, -5, 110, 14, "#ffffff")
    x, y0 = 56, 7
    p.soft(x, y0, 30, 38, 6, blue)
    p.poly([(x + 4, y0 + 36), (x + 26, y0 + 36), (x + 19, y0 + 47), (x + 11, y0 + 47)], blue)
    p.soft(x + 4, y0 + 8, 22, 18, 2, "#ffffff")
    for i, w in enumerate((15, 15, 9)):
        p.soft(x + 7.5, y0 + 20 - i * 4.6, w, 1.7, 0.8, blue)
    p.fill(x + 10, y0 + 46, 10, 5, ink)
    p.soft(x - 2, y0 + 50, 28, 9, 2.5, pink)
    p.soft(x - 7, y0 + 53, 8, 4, 1, ink)
    p.path(curve((x + 5, y0 + 51), (x + 5, y0 + 46), (x + 1, y0 + 43)), pink, 2.6)
    for cx, cy, r in ((38, 56, 5), (25, 60, 3.4), (30, 47, 3), (17, 51, 4.6), (40, 45, 1.8), (10, 61, 2)):
        p.disc(cx, cy, r, "#ffffff")
        p.path(circle(cx, cy, r), blue, 0.6)
        p.path(circle(cx, cy, r * 0.62, a=110, b=165), blue, 0.6)
    p.soft(8, 7, 38, 11, 3, "#ffd166")
    p.fill(8, 14.5, 38, 4.6, "#3f9c5a")


def _layers(p, b):
    white, orange = "#ffffff", "#ff7a1a"
    y = p.title(8, p.H - 8, [("3D Print", 19.5), ("Log", 19.5, orange)], white, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, white, 80)
    p.fill(-5, -5, 110, 13, "#3b3f48")
    p.fill(10, 8, 80, 2.2, "#8f97a3")
    n, step = 15, 2.35
    shape = (15, 16.5, 18, 19.2, 20, 20.3, 20, 19, 17.6, 15.8, 14, 12.4, 11.4, 11, 11.4)
    top = 10.2
    for i in range(n):
        w = shape[i]
        p.soft(50 - w, top, w * 2, step * 0.88, step * 0.42, orange if i % 2 else "#ffa257")
        top += step
    p.soft(50, top, 11.6, step * 0.88, step * 0.42, "#ffa257")        # the layer that is being printed right now
    tip = top + step
    p.poly([(48.4, tip), (51.6, tip), (56, tip + 6), (44, tip + 6)], "#d9b25f")
    p.soft(41, tip + 6, 18, 9, 1.4, "#c7ccd4")
    for i in range(3):
        p.fill(43, tip + 7.8 + i * 2.2, 14, 0.8, "#6d747f")
    p.path([(59, tip + 10.5), (106, tip + 10.5)], "#6d747f", 1.6)
    p.path([(41, tip + 10.5), (-6, tip + 10.5)], "#6d747f", 1.6)


def _vase(p, b):
    ink, clay, glaze = "#40261b", "#b9653f", "#1f7a78"
    y = p.title(50, p.H - 9, [("Pottery", 23), ("Project Log", 14.6, clay)], ink, 86, "center")
    p.small(50, y - 2, b["subtitle"], 2.8, ink, 78, "center")
    p.soft(12, 3, 76, 5, 2.4, "#8b7768")
    p.fill(44, -5, 12, 9, "#8b7768")
    base, top = 8, 72
    left = curve((36, base), (8, base + 20), (22, base + 44), (40, base + 48)) + curve((40, base + 48), (44, base + 53), (41, base + 58), (37, top - 3))
    body = left + [(100 - x, yy) for x, yy in reversed(left)]
    p.poly(body, clay)
    k = next(i for i, (_, yy) in enumerate(left) if yy > base + 27)   # the glaze follows the wall from here to the rim
    a, z = left[k], (100 - left[k][0], left[k][1])
    n, drops = 6, (6, 13, 4, 10, 15, 5)
    wide = (z[0] - a[0]) / n
    run = []
    for i, d in enumerate(drops):
        x = z[0] - i * wide
        run += curve((x, a[1]), (x - wide * 0.05, a[1] - d * 1.3), (x - wide * 0.95, a[1] - d * 1.3), (x - wide, a[1]))
    p.poly(left[k:] + [(100 - x, yy) for x, yy in reversed(left[k:])] + run, glaze)
    p.path(curve((29, base + 30), (28, base + 38), (34, base + 44)), "#6db8b3", 2)
    p.disc(50, top - 3, 13, "#155856", 2.6)
    p.disc(50, top - 3, 10.4, "#0d3d3c", 1.7)


def _tent(p, b):
    ink, cream = "#3b1d2e", "#fff3dc"
    y = p.title(8, p.H - 8, [("Camping", 21), ("and RV", 17), ("Trip Log", 17)], ink, 84)
    p.small(8, y - 2, b["subtitle"], 2.8, ink, 82)
    p.disc(73, 52, 13, "#ffd35c")
    p.poly([(-5, 26), (-5, 40), (14, 58), (30, 42), (42, 50), (66, 30), (82, 43), (105, 28), (105, 20), (-5, 20)], "#a63d40")
    p.poly([(9, 53.3), (14, 58), (19.6, 52.4), (16, 50.6), (13.4, 53)], cream)
    p.poly([(-5, -5), (105, -5), (105, 27)] + curve((105, 27), (72, 33), (34, 22), (-5, 29)), "#3f6b4f")
    p.poly([(-5, -5), (105, -5), (105, 11)] + curve((105, 11), (70, 17), (30, 9), (-5, 13)), "#2c4f3a")
    for x, base, h in ((8, 24, 21), (17, 21, 15), (93, 23, 24), (83, 21, 16)):
        p.fill(x - 0.8, base - 3, 1.6, 4, ink)
        for i in range(3):
            w = h * (0.32 - i * 0.075)
            p.poly([(x - w, base + i * h * 0.26), (x + w, base + i * h * 0.26), (x, base + h * (0.5 + i * 0.25))], "#1e3a2b")
    p.poly([(26, 9), (50, 38), (74, 9)], cream)
    p.poly([(50, 38), (74, 9), (83, 13), (57, 38)], "#e3c79a")
    p.poly([(41, 9), (50, 29), (59, 9)], ink)
    p.poly([(41, 9), (50, 29), (46, 9)], "#d98e4a")
    p.path([(50, 38), (48.4, 41)], ink, 0.9)
    p.path([(50, 38), (51.6, 41)], ink, 0.9)


def _tree(p, b):
    cream, gold = "#fbeedd", "#e9b44c"
    y = p.title(8, p.H - 8, [("Family", 22), ("History", 20), ("Research Log", 11.4, gold)], cream, 84)
    p.small(8, y - 2, b["subtitle"], 2.7, cream, 82)
    lines = {0: [(50, 13.5)], 1: [(30, 30.5), (70, 30.5)], 2: [(17, 46.5), (39, 46.5), (61, 46.5), (83, 46.5)]}
    for g in (0, 1):
        for i, (x, yy) in enumerate(lines[g]):
            for nx, ny in lines[g + 1][i * 2:i * 2 + 2]:
                p.path(curve((x, yy + 5), (x, yy + 13), (nx, ny - 13), (nx, ny - 5)), gold, 1.5)
    faces = ("#d9694f", "#5f9ea0", "#e9b44c", "#8fae5d", "#c77fa0", "#6f86c4", "#dba06a")
    k = 0
    for g, size in ((0, 8.6), (1, 7.6), (2, 6.8)):
        for x, yy in lines[g]:
            p.soft(x - size, yy - size, size * 2, size * 2, 1.4, gold)
            p.soft(x - size + 1.1, yy - size + 1.1, size * 2 - 2.2, size * 2 - 2.2, 0.8, cream)
            leaf = curve((x, yy - size * 0.55), (x - size * 0.7, yy), (x, yy + size * 0.65)) + curve((x, yy + size * 0.65), (x + size * 0.7, yy), (x, yy - size * 0.55))
            p.poly(leaf, faces[k])
            p.path([(x, yy - size * 0.66), (x, yy + size * 0.3)], "#4b2142", 0.6)
            k += 1


def _table(p, b):
    ink, red = "#22303c", "#c8452f"
    y = p.title(8, p.H - 8, [("Meeting", 17.5), ("Minutes", 17.5), ("Book", 17.5, red)], ink, 84, lead=0.98)
    p.small(8, y - 2, b["subtitle"], 2.7, ink, 84)
    cx, cy, r = 50, 30, 17
    for i, color in enumerate(("#c8452f", "#e8a33d", "#3f7f6b", "#3d6ea8", "#7c5aa0", "#d9785f", "#5f8f3f", "#2f8fa0")):
        a = i * 45 + 22.5
        p.poly(spin(round_rect(cx - 5.4, cy + r + 1.8, 10.8, 8, 3), cx, cy, a), color)
        p.poly(spin(round_rect(cx - 5.4, cy + r + 7.6, 10.8, 2.6, 1.2), cx, cy, a), ink)
    p.disc(cx, cy, r, "#a8703f")
    p.disc(cx, cy, r - 1.4, "#c58a54")
    for i in range(8):
        a = i * 45 + 22.5
        p.poly(spin([(cx - 2.4, cy + 7.6), (cx + 2.4, cy + 7.6), (cx + 2.4, cy + 14), (cx - 2.4, cy + 14)], cx, cy, a), "#ffffff")
        for j in range(3):
            p.path(spin([(cx - 1.5, cy + 9.3 + j * 1.6), (cx + 1.5, cy + 9.3 + j * 1.6)], cx, cy, a), "#9aa5ae", 0.4)
    p.disc(cx, cy, 4.2, "#3f7f6b")
    p.disc(cx, cy, 2.4, "#7fb59f")


ART = {   # make: (style name, background, spine and back ink, accent, front)
    "wedding": ("rings", "#f7dfdf", "#4a2236", "#a8485f", _rings),
    "lesson_plans": ("big pencil", "#e2553a", "#ffffff", "#ffe9a8", _pencil),
    "cleaning_clients": ("fresh shapes", "#bfe6f2", "#123a4a", "#c92b54", _bottle),
    "print_3d": ("layers", "#17191e", "#ffffff", "#ff7a1a", _layers),
    "pottery": ("glaze", "#eadfd3", "#40261b", "#b0552f", _vase),
    "camping": ("sunset", "#f59b4c", "#3b1d2e", "#8a2430", _tent),
    "family_history": ("frames", "#4b2142", "#fbeedd", "#e9b44c", _tree),
    "minutes_book": ("from above", "#dde4ea", "#22303c", "#c8452f", _table),
}
