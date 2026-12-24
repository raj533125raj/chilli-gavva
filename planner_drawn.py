"""planner_drawn.py — drawn pages for the year planners (second look): a bookshelf to colour, a year wheel, music staves, a field map.

Every drawing fills the box it gets, on all four papers, with thin lines: made for pens and colour pencils, cheap to print.
A node is ("drawn", heading, name, options, hint); pdf_book.Book calls paint(). EXTRA puts the pages into the editions.
"""
import math

from planner_pages import K, L, R

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MIN = 8.0


def D(name, heading="", hint="", **options):
    return ("drawn", heading, name, options, hint)


# ---- small tools ------------------------------------------------------------------------------------------------------
def _poly(pdf, points, fill=None, stroke=None, width=0.8, close=True):
    path = " ".join(f"{x:.1f} {y:.1f} {'l' if n else 'm'}" for n, (x, y) in enumerate(points)) + (" h" if close else "")
    pdf._paint(path, fill, stroke, width)


def _curve(pdf, start, *curves, fill=None, stroke=None, width=0.8):
    """start and then (x1, y1, x2, y2, x, y) pieces."""
    pdf._paint(f"{start[0]:.1f} {start[1]:.1f} m " + " ".join("%.1f %.1f %.1f %.1f %.1f %.1f c" % c for c in curves) + " h", fill, stroke, width)


def _ring(cx, cy, r, a):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def _number(pdf, st, x, y, text, size=MIN):
    pdf.text_center(x, y - size * .35, str(text), size, False, st["muted"])


# ---- shapes to colour, one for each step of a path ----------------------------------------------------------------------
def _shape(pdf, st, name, x, y, r, soft=None):
    edge = st["accent"]
    if name == "drop":
        _curve(pdf, (x, y + r * 1.25), (x + r * .3, y + r * .55, x + r * .95, y + r * .2, x + r * .95, y - r * .25), (x + r * .95, y - r * 1.1, x - r * .95, y - r * 1.1, x - r * .95, y - r * .25),
               (x - r * .95, y + r * .2, x - r * .3, y + r * .55, x, y + r * 1.25), fill=soft, stroke=edge)
    elif name == "leaf":
        _curve(pdf, (x - r, y - r * .8), (x - r * 1.1, y + r * .7, x + r * .2, y + r * 1.1, x + r, y + r * .9), (x + r * 1.1, y - r * .5, x + r * .2, y - r * 1.1, x - r, y - r * .8), fill=soft, stroke=edge)
    elif name == "paw":
        pdf.round_rect(x - r * .72, y - r * .95, r * 1.44, r * 1.25, r * .6, fill=soft, stroke=edge)
        for dx, dy in ((-.85, .42), (-.32, .78), (.32, .78), (.85, .42)):
            pdf.circle(x + dx * r, y + dy * r, r * .24, fill=soft, stroke=edge)
    elif name == "egg":
        _curve(pdf, (x, y + r * 1.15), (x + r * .6, y + r * 1.15, x + r * .9, y + r * .2, x + r * .9, y - r * .15), (x + r * .9, y - r * 1.2, x - r * .9, y - r * 1.2, x - r * .9, y - r * .15),
               (x - r * .9, y + r * .2, x - r * .6, y + r * 1.15, x, y + r * 1.15), fill=soft, stroke=edge)
    elif name == "star":
        _poly(pdf, [_ring(x, y, r * (1.2 if n % 2 == 0 else .72), math.pi / 2 + n * math.pi / 5) for n in range(10)], fill=soft, stroke=edge)
    elif name == "house":
        _poly(pdf, [(x - r, y - r * .9), (x + r, y - r * .9), (x + r, y + r * .3), (x, y + r * 1.15), (x - r, y + r * .3)], fill=soft, stroke=edge)
    elif name == "box":
        pdf.round_rect(x - r, y - r * .8, 2 * r, 1.6 * r, 2, fill=soft, stroke=edge)
        pdf.line(x - r, y + r * .45, x + r, y + r * .45, color=edge, width=.6)
    elif name == "heart":
        _curve(pdf, (x, y - r), (x + r * 1.5, y + r * .1, x + r * .8, y + r * 1.25, x, y + r * .55), (x - r * .8, y + r * 1.25, x - r * 1.5, y + r * .1, x, y - r), fill=soft, stroke=edge)
    else:
        pdf.circle(x, y, r, fill=soft, stroke=edge)


def path(pdf, st, x, top, w, bottom, shape="circle", steps=100, every=10):
    """A winding path of numbered shapes; every tenth one is tinted."""
    h, best = top - bottom, None
    for cols in range(4, 21):
        rows = -(-steps // cols)
        r = min(w / cols, h / rows) / 2 * (.74 if steps % cols == 0 else .66)
        if best is None or r > best[0]:
            best = (r, cols, rows)
    r, cols, rows = best
    r = min(r, 24) * (.86 if shape == "paw" else 1)
    if r < 7.4:
        raise ValueError(f"{steps} steps are too many for this box")
    cw, ch = w / cols, h / rows
    spots = [(x + cw * ((c if row % 2 == 0 else cols - 1 - c) + .5), top - ch * (row + .5)) for row in range(rows) for c in range(cols)][:steps]
    for (x1, y1), (x2, y2) in zip(spots, spots[1:]):
        pdf.line(x1, y1, x2, y2, color=st["line"], width=2.2)
    for n, (px, py) in enumerate(spots, 1):
        _shape(pdf, st, shape, px, py, r, (st.get("soft") or "#eeeeee") if n % every == 0 else "#ffffff")
        _number(pdf, st, px, py - (r * .25 if shape == "paw" else r * .15 if shape in ("drop", "box", "house") else -r * .12 if shape == "heart" else 0), n)


def shelf(pdf, st, x, top, w, bottom, rows=5):
    """Shelves full of empty books: write the title on the back and colour it."""
    h, wides, highs = (top - bottom) / rows, (17, 22, 19, 26, 18, 21, 17, 24, 20, 18, 23), (.93, .8, .88, .74, .96, .84, .9, .78, .86, .95, .82)
    n = 0
    for row in range(rows):
        base, at = top - h * (row + 1) + 9, x + 4
        while at + wides[n % 11] <= x + w - 4:
            bw, bh = wides[n % 11], (h - 15) * highs[(n * 3 + row) % 11]
            pdf.round_rect(at, base, bw, bh, 1.6, fill="#ffffff", stroke=st["accent"], width=.7)
            for up in ((.1, .14) if n % 3 == 0 else (.9,) if n % 3 == 1 else (.08, .92)):
                pdf.line(at, base + bh * up, at + bw, base + bh * up, color=st["cell"], width=.7)
            at += bw + 1.5
            n += 1
        pdf.round_rect(x, base - 7, w, 6.4, 1.5, fill=st.get("soft") or "#eeeeee", stroke=st["accent"], width=.7)


def wheel(pdf, st, x, top, w, bottom, names=None, rings=5, numbers=False):
    """A wheel with one slice for each name and rings to colour from the inside to the outside."""
    names = list(names or [m[:3] for m in MONTHS])
    long = max(pdf_width(name) for name in names)
    r = min(w / 2 - (long + 7 if len(names) < 20 else 14), (top - bottom) / 2 - 16)
    cx, cy, inner = x + w / 2, (top + bottom) / 2, r * (.3 if len(names) > 20 else .12)
    for ring in range(rings + 1):
        pdf.circle(cx, cy, inner + (r - inner) * ring / rings, stroke=st["accent"] if ring in (0, rings) else st["cell"], width=.9 if ring in (0, rings) else .6)
    for n, name in enumerate(names):
        a = math.pi / 2 - 2 * math.pi * n / len(names)
        pdf.line(*_ring(cx, cy, inner, a), *_ring(cx, cy, r, a), color=st["cell"], width=.6)
        mid = a - math.pi / len(names)
        tx, ty = _ring(cx, cy, r + 9, mid)
        if abs(math.cos(mid)) < .3 or len(names) > 20:
            pdf.text_center(tx, ty - 3, name, MIN, True, st["ink"])
        elif math.cos(mid) > 0:
            pdf.text(tx - 3, ty - 3, name, MIN, True, st["ink"])
        else:
            pdf.text_right(tx + 3, ty - 3, name, MIN, True, st["ink"])
    if numbers:
        for ring in range(rings):
            pdf.text(cx + 2, cy + inner + (r - inner) * (ring + .5) / rings - 3, str(ring + 1), MIN, False, st["muted"])


def pdf_width(text, size=MIN):
    from pdf_design import text_width
    return text_width(text, size, True)


def clocks(pdf, st, x, top, w, bottom, names=("On a normal day", "On a free day")):
    """Round days of 24 hours: draw a line from the middle for every change and colour the slices."""
    upright = (top - bottom) > w
    for n, name in enumerate(names):
        share = ((top - bottom) if upright else w) / len(names)
        cx, cy = (x + w / 2, top - share * (n + .5)) if upright else (x + share * (n + .5), (top + bottom) / 2)
        r = min(w if upright else share, share if upright else top - bottom) / 2 - 27
        cy += 5
        pdf.circle(cx, cy, r, stroke=st["accent"], width=1)
        for hour in range(24):
            a = math.pi / 2 - 2 * math.pi * hour / 24
            pdf.line(*_ring(cx, cy, r - (9 if hour % 3 == 0 else 5), a), *_ring(cx, cy, r, a), color=st["accent"], width=.8)
            if hour % 3 == 0:
                tx, ty = _ring(cx, cy, r + 10, a)
                pdf.text_center(tx, ty - 3, str(hour or 24), MIN, True, st["ink"])
        pdf.circle(cx, cy, 2, fill=st["accent"])
        pdf.text_center(cx, cy - r - 25, name, 9, True, st["accent"])


def bubbles(pdf, st, x, top, w, bottom, says=()):
    """A talk in speech bubbles, left and right, with lines to write on."""
    step = (top - bottom) / len(says)
    for n, words in enumerate(says):
        left, y = n % 2 == 0, top - step * (n + 1)
        bw, bh = w * .8, step - 13
        bx = x if left else x + w - bw
        pdf.round_rect(bx, y + 9, bw, bh, 9, fill="#ffffff", stroke=st["accent"], width=.9)
        tail = bx + 26 if left else bx + bw - 26
        side = -1 if left else 1
        _poly(pdf, [(tail - side * 7, y + 9.6), (tail + side * 5, y + 1), (tail + side * 5, y + 9.6)], fill="#ffffff", stroke=st["accent"], width=.9)
        pdf.fill(min(tail - side * 6.4, tail + side * 4.4), y + 9.1, 10.8, 1.6, "#ffffff")
        pdf.text(bx + 11, y + bh - 4, words, 9, True, st["accent"])
        for line in range(1, int((bh - 14) / 18) + 1):
            ly = y + bh - 6 - 18 * line
            if ly > y + 13:
                pdf.line(bx + 11, ly, bx + bw - 11, ly, color=st["line"], width=.5)


def staves(pdf, st, x, top, w, bottom, bars=4):
    """Music staves, bars marked at top and bottom of the five lines."""
    count = max(3, int((top - bottom) / 62))
    step, gap = (top - bottom) / count, 6.4
    for n in range(count):
        base = top - step * (n + 1) + (step - 4 * gap) / 2
        for line in range(5):
            pdf.line(x, base + line * gap, x + w, base + line * gap, color=st["muted"], width=.55)
        for bar in range(bars + 1):
            bx = x + w * bar / bars
            pdf.line(bx, base, bx, base + 4 * gap, color=st["muted"], width=.8 if bar in (0, bars) else .5)


def keys(pdf, st, x, top, w, bottom, rows=5):
    """Two octaves of a keyboard in every row, with a line for the name of the chord or scale."""
    step = (top - bottom) / rows
    for n in range(rows):
        y, h, kw = top - step * (n + 1) + 10, step - 34, w / 14
        pdf.text(x, y + h + 8, "Name", MIN, True, st["muted"])
        pdf.line(x + 30, y + h + 6, x + w * .6, y + h + 6, color=st["line"], width=.5)
        for key in range(14):
            pdf.rect(x + key * kw, y, kw, h, color=st["accent"], width=.7)
        for key in range(13):
            if key % 7 not in (2, 6):
                pdf.round_rect(x + (key + 1) * kw - kw * .28, y + h * .4, kw * .56, h * .6, .8, fill=st["muted"])


def chart(pdf, st, x, top, w, bottom, columns=None, lines=10, side="Write your numbers here", line=False):
    """An empty chart: the buyer writes the numbers at the side and draws the curve."""
    columns = list(columns or [m[:3] for m in MONTHS])
    left, low = x + 40, bottom + 16
    cw, rh = (x + w - left) / len(columns), (top - 14 - low) / lines
    for n in range(lines + 1):
        pdf.line(left, low + n * rh, x + w, low + n * rh, color=st["accent"] if n == 0 else st["cell"], width=1 if n == 0 else .5)
        if n:
            pdf.line(x, low + n * rh, left - 6, low + n * rh, color=st["line"], width=.5)
    for n, name in enumerate(columns):
        pdf.line(left + n * cw, low, left + n * cw, top - 14, color=st["accent"] if n == 0 else st["cell"], width=1 if n == 0 else .5)
        pdf.text_center(left + (n + .5) * cw, low - 12, name, MIN, True, st["ink"])
    pdf.text(x, top - 7, side, MIN, False, st["muted"])


def field(pdf, st, x, top, w, bottom, signs=()):
    """Squared paper with a compass and a row of signs: a plan seen from above."""
    low = bottom + (30 if signs else 0)
    step = 17.01                                             # 6 mm
    cols, rows = int(w / step), int((top - 4 - low) / step)
    x0, y0 = x + (w - cols * step) / 2, top - 4 - rows * step
    for c in range(cols + 1):
        pdf.line(x0 + c * step, y0, x0 + c * step, y0 + rows * step, color=st["cell"], width=.7 if c % 5 == 0 else .3)
    for r in range(rows + 1):
        pdf.line(x0, y0 + r * step, x0 + cols * step, y0 + r * step, color=st["cell"], width=.7 if r % 5 == 0 else .3)
    cx, cy, r = x0 + cols * step - 32, y0 + rows * step - 32, 17
    pdf.circle(cx, cy, r + 11, fill="#ffffff", stroke=st["cell"])
    for n in range(4):
        a = math.pi / 2 - n * math.pi / 2
        _poly(pdf, [_ring(cx, cy, r, a), _ring(cx, cy, 5, a - .7), _ring(cx, cy, 5, a + .7)], fill=st["accent"] if n == 0 else "#ffffff", stroke=st["accent"], width=.7)
    pdf.text_center(cx + 12, cy + 11, "N", MIN, True, st["accent"])
    for n, name in enumerate(signs):
        sx = x + w * n / len(signs)
        pdf.rect(sx, bottom + 6, 13, 13, color=st["accent"], width=.8)
        pdf.text(sx + 18, bottom + 9.5, name, MIN, False, st["ink"])


def stairs(pdf, st, x, top, w, bottom, names=()):
    """Steps from the lower left to the upper right, with room to write, and a flag on the last one."""
    n = len(names)
    top -= 34
    step, bw = (top - bottom) / n, w * .62
    for i, name in enumerate(names):
        sx, sy = x + (w - bw) * i / (n - 1), bottom + step * i
        pdf.round_rect(sx, sy, bw, step - 5, 4, fill="#ffffff", stroke=st["accent"], width=.9)
        size = 9 if pdf_width(name, 9) <= bw - 14 else MIN
        if pdf_width(name, size) > bw - 14:
            raise ValueError(f"step does not fit: {name}")
        pdf.text(sx + 9, sy + step - 18, name, size, True, st["accent"])
        for line in range(1, int((step - 24) / 17) + 1):
            pdf.line(sx + 9, sy + step - 21 - 17 * line, sx + bw - 9, sy + step - 21 - 17 * line, color=st["line"], width=.5)
    fx = x + w - bw / 2
    pdf.line(fx, top - 5, fx, top + 30, color=st["accent"], width=1.4)
    _poly(pdf, [(fx, top + 30), (fx + 34, top + 22), (fx, top + 13)], fill=st.get("soft") or "#eeeeee", stroke=st["accent"])


def tubes(pdf, st, x, top, w, bottom, count=5, ticks=10, foot="What for"):
    """Glass tubes to fill with colour from the bottom to the top."""
    share, low = w / count, bottom + 50
    tw = min(46, share * .5)
    for n in range(count):
        cx = x + share * (n + .5)
        pdf.round_rect(cx - tw / 2, low, tw, top - 8 - low, tw / 2.2, fill="#ffffff", stroke=st["accent"], width=1)
        for tick in range(1, ticks):
            y = low + (top - 8 - low) * tick / ticks
            pdf.line(cx + tw / 2 - (13 if tick % 5 == 0 else 8), y, cx + tw / 2, y, color=st["accent"], width=.7)
        pdf.text_center(cx, low - 14, foot, MIN, True, st["muted"])
        for line in (30, 46):
            pdf.line(cx - share * .42, low - line, cx + share * .42, low - line, color=st["line"], width=.5)


def web(pdf, st, x, top, w, bottom, centre="", around=6, words=()):
    """One circle in the middle and circles around it, joined by lines."""
    cx, cy = x + w / 2, (top + bottom) / 2
    r = min(w * .165, (top - bottom) * .125, 62)
    while True:                                          # smaller until no two circles touch
        ex, ey = w / 2 - r - 2, (top - bottom) / 2 - r - 3
        spots = [(cx + ex * math.cos(a), cy + ey * math.sin(a)) for a in (math.pi / 2 - 2 * math.pi * n / around for n in range(around))]
        near = min([math.dist(spots[n], spots[n - 1]) - 2 * r for n in range(around)] + [math.dist(spot, (cx, cy)) - 2.15 * r for spot in spots])
        if near >= 5:
            break
        r -= 1
    for sx, sy in spots:
        pdf.line(cx, cy, sx, sy, color=st["cell"], width=1.4)
    for n, (sx, sy) in enumerate(spots):
        pdf.circle(sx, sy, r, fill="#ffffff", stroke=st["accent"], width=.9)
        if n < len(words):
            pdf.text_center(sx, sy + r * .52, words[n], MIN, True, st["accent"])
        for line in (.1, -.3):
            half = r * math.cos(math.asin(abs(line))) - 9
            pdf.line(sx - half, sy + r * line, sx + half, sy + r * line, color=st["line"], width=.5)
    pdf.circle(cx, cy, r * 1.15, fill=st.get("soft") or "#ffffff", stroke=st["accent"], width=1.2)
    pdf.text_center(cx, cy - 3, centre, 10, True, st["accent"])


def paint(pdf, st, area, name, options):
    DRAW[name](pdf, st, *area, **options)


DRAW = {f.__name__: f for f in (path, shelf, wheel, clocks, bubbles, staves, keys, chart, field, stairs, tubes, web)}


# ---- which planner gets which drawings: (group it stands in, title, node, line under the title) ---------------------------------
def _wheel(title, sub, group, *foot, **options):
    return group, title, R((3.6, D("wheel", **options)), (1, K(*[L(name) for name in foot]))), sub


BALANCE = dict(rings=10, numbers=True)
EXTRA = {
    "everyday": [
        _wheel("How round is my year", "Colour each slice from the middle: 1 is empty, 10 is full. Do it again in July with another colour.", "Home", "What I want more of", "What I want less of",
               names=("Home", "Work", "Friends", "Body", "Rest", "Money", "Fun", "Family"), **BALANCE),
        ("Free time", "Shelf of the year", R((5, D("shelf", rows=5)), (.8, L("Best book, best film, best game"))), "One back for every book, film or game. Write the title on it and colour it."),
        ("Order in the head", "Three cans to fill", R((5, D("tubes", count=3, foot="I save for")), (.8, L("Colour a piece each time something goes in"))), "Small steps look bigger when you can see them.")],
    "student": [
        ("Courses", "A normal day and a free day", R((5, D("clocks", names=("A day with classes", "A day without classes"))), (.8, K(L("Sleep, food, way"), L("Hours that are really free")))), "Draw a line from the middle for every change, then colour the slices."),
        ("Exams", "Steps to the exam", D("stairs", names=("First: what will be asked", "Read everything once", "Summary on one page", "Old questions", "Mistakes again", "The last evening: rest")), "From the bottom to the flag. Write dates on the steps."),
        ("Study life", "One hundred good hours", D("path", shape="star", steps=100), "One star for each hour without the phone.")],
    "reading": [
        ("My list", "My bookshelf to colour", D("shelf", rows=5), "One back for every book you finish: write the title on it, then colour it."),
        ("Reading time", "One hundred evenings with a book", D("path", shape="circle", steps=100), "Colour one for each evening, even if it was only two pages."),
        ("Together", "Who gave me which book", D("web", centre="Me", around=6, words=("Name",) * 6), "Books travel between people. Write the name and the title.")],
    "language": [
        ("Plan", "One hundred days of ten minutes", D("path", shape="circle", steps=100), "Colour one for each day. After a pause you just go on with the next number."),
        ("Hear, speak, read, write", "A talk in pictures", D("bubbles", says=("Hello and how are you", "Where I come from", "What I like", "Can you say that again, please", "What we could do on Saturday", "Thank you and goodbye")), "Write both sides of the talk, then read it aloud."),
        ("Words", "Words that belong together", D("web", centre="Topic", around=8), "Put one topic in the middle and eight words around it. Copy the page.")],
    "music": [
        ("Plan", "One hundred short practices", D("path", shape="circle", steps=100), "Ten minutes count. Every tenth circle: play something only for fun."),
        ("Craft", "Empty staves", D("staves"), "For ideas, exercises and the four bars that never work. Print it as often as you like."),
        ("Craft", "Keyboard to colour", D("keys"), "Colour the keys of a chord or a scale and write its name above.")],
    "pet": [
        ("Our animals", "Weight as a line", D("chart", side="Write the weights at the side"), "One point a month, then join the points. Each animal gets its own colour."),
        ("Every day", "One hundred walks or games", D("path", shape="paw", steps=100), "Colour one paw each time you had time for each other."),
        ("When we are away", "Who knows our animals", D("web", centre="Our animals", around=6, words=("Name",) * 6), "Neighbours, friends, the vet: people who can help.")],
    "farm": [
        ("The farm", "The farm from above", D("field", signs=("House", "Water", "Fence", "Gate")), "Choose what one square means and draw fields, paths and water. Print one for each field too."),
        ("Animals", "One hundred egg days", D("path", shape="egg", steps=100), "Write the number of eggs next to the day, or only colour it."),
        _wheel("The farm year in a circle", "One ring for each field or crop: sown, grown, cut, resting.", "Fields", "Rings from the inside: field or crop", "What must not fall into the same month", rings=6)],
    "exam": [
        ("Overview", "One hundred steps", D("path", shape="circle", steps=100), "One circle for each part of an hour you really worked."),
        ("Revision", "Up the stairs, topic by topic", D("stairs", names=("I have read it", "I can explain it", "I can do it with help", "I can do it alone", "I can do it in time", "I can still do it a week later")), "Write topics on the step where they are today. They move up with a pencil and an eraser."),
        ("Me", "My day as a circle", R((5, D("clocks", names=("A learning day", "A day off"))), (.8, L("Where a pause is missing"))), "Sleep first, then food and fresh air, then learning.")],
    "sidejob": [
        ("Is it worth it", "Where my hours go", R((5, D("clocks", names=("A working day", "Saturday or Sunday"))), (.8, K(L("Hours for the side job"), L("Hours that stay free")))), "Draw it honestly before you promise anything."),
        ("What I sell", "Steps to the first order", D("stairs", names=("What I can do well", "Who needs it", "One small offer", "Show it to three people", "The first yes", "Ask: what was good")), "One step at a time, with a date on each."),
        ("Orders", "One box for each order", D("path", shape="box", steps=60), "Colour a box when an order is finished and thanked for.")],
    "volunteer": [
        ("People", "Who knows whom", D("web", centre="Our group", around=8, words=("Name",) * 8), "Who can ask whom for help? Draw lines between the circles."),
        _wheel("Our year in a circle", "Each ring is one group or one kind of event. Colour the months in which something happens.", "Rotas", "Rings from the inside: group or event", "Months that are too full", rings=6),
        ("Events", "Steps to the event", D("stairs", names=("The idea and the date", "Place and permission", "Helpers have said yes", "Everybody has heard of it", "Lists are ready", "The day before")), "Write who does it on each step.")],
    "teacher": [
        ("Classes", "Room from above", D("field", signs=("Desk", "Board", "Door", "Window")), "Draw the tables as they stand. Print one for each class."),
        _wheel("The school year in a circle", "One ring for each class: tests, trips, holidays, reports.", "School year", "Rings from the inside: class", "Weeks to keep free", rings=5)],
    "freelancer": [
        ("Clients", "The way my work finds me", D("web", centre="My work", around=8, words=("Client",) * 8), "Two names in one circle mean: one client brought the other. Thank that person."),
        ("Time", "A year of work as a line", D("chart", side="Write hours or orders at the side"), "One line for hours, another colour for orders. The gaps show when to look for new work.")],
    "family": [
        ("Our family", "Our family in circles", D("web", centre="Our home", around=8, words=("Name",) * 8), "Everybody who belongs to us, with birthday and phone."),
        ("Children", "One hundred good things", D("path", shape="heart", steps=100), "Somebody helped, shared or said something kind: colour a heart together.")],
    "wedding": [
        ("First things", "Steps to the big day", D("stairs", names=("Date and place", "Guests are invited", "Food, music, photos", "Clothes and rings", "Tables and plan of the day", "The evening before: rest")), "Write the month on each step."),
        ("Place and suppliers", "The room from above", D("field", signs=("Table", "Music", "Food", "Door")), "Choose what one square means, then draw tables, music and the way for the chairs.")],
    "shop": [
        ("Products", "What belongs together", D("web", centre="One product", around=6, words=("Goes with",) * 6), "Six things a buyer of this product also needs."),
        ("Orders and customers", "One hundred orders", D("path", shape="box", steps=100), "Colour a box for each parcel that left the house.")],
    "job": [
        ("What I want", "People who can tell me more", D("web", centre="My search", around=8, words=("Name",) * 8), "People know about open jobs before the paper does. Write who asked whom."),
        ("Applications", "Fifty small steps", D("path", shape="circle", steps=50), "A letter, a call, a visit, a question: each one is a step, whatever the answer.")],
    "nurse": [
        ("Shifts", "Day shift, night shift", R((5, D("clocks", names=("A day with early shift", "A day with night shift"))), (.8, K(L("Best time to sleep"), L("Best time to eat")))), "Colour work, way, sleep and the hours that are really yours."),
        ("Rest and own time", "Fifty good breaks", D("path", shape="heart", steps=50), "A real break, a walk, a talk with a friend: colour a heart.")],
    "gradebook": [
        ("Marks", "One test as a picture", R((3, D("chart", columns=[str(n) for n in range(1, 11)], side="How many pupils")), (1, K(L("Test, date, group"), L("What I explain again")))), "Draw a column for each mark or for each group of points. Copy the page for every test."),
        ("Homework and tests", "Steps through a pile", D("stairs", names=("Read three, write nothing", "Fix the points", "First half", "A real break", "Second half", "Note three common mistakes")), "Marking has an end when it has steps.")],
    "garden": [
        ("Plan", "The garden from above", D("field", signs=("Bed", "Tree", "Water", "Path")), "Choose what one square means. Draw what stays, print it four times, plan each season."),
        _wheel("The garden year in a circle", "One ring for each plant: sow, plant out, flower, harvest in four colours.", "Seeds and plants", "Rings from the inside: plant", "Months without flowers", rings=7)],
    "fitness": [
        ("Where I start", "One hundred times moved", D("path", shape="circle", steps=100), "Walking counts, stairs count, dancing in the kitchen counts."),
        ("Training plans", "The year as a line", D("chart", side="Write minutes, metres or kilos at the side"), "One colour for each thing you want to follow.")],
    "travel": [
        ("The year", "Places in circles", D("web", centre="Home", around=8, words=("Place",) * 8), "How far is it, and with whom? Near places are trips too."),
        ("Money and way", "Three jars for three trips", R((5, D("tubes", count=3, foot="Trip")), (.8, L("Colour a piece each time something goes in"))), "Write the goal at the top and one tenth at each mark.")],
    "baby": [
        ("Good to know", "People around the baby", D("web", centre="The baby", around=8, words=("Name",) * 8), "Who may come at night, who cooks, who only wants to look?"),
        ("Every day", "Your day and mine", R((5, D("clocks", names=("The baby's day", "My day"))), (.8, K(L("When both sleep"), L("When somebody can help")))), "Draw it once a month and see how it changes."),
        ("First times", "One heart for each week", D("path", shape="heart", steps=52, every=4), "Colour it and write one word next to it: smiled, rolled, laughed.")],
    "renovation": [
        ("Before", "The room as it will be", D("field", signs=("Door", "Window", "Socket", "Water")), "Choose what one square means. Print one page for each room."),
        ("The end", "Room by room to the end", D("stairs", names=("Cleared out", "Walls open, pipes and cables", "Walls closed", "Floor", "Paint", "Doors, lamps, moved in")), "Write the rooms on the step where they are today.")],
    "cleaning": [
        ("Begin", "One hundred tidy corners", D("path", shape="house", steps=100), "One drawer is a corner, and so is one shelf. Colour a house each time."),
        _wheel("The big jobs in a circle", "One ring for each job: windows, oven, curtains, cellar. Colour the month in which it was done.", "Special days", "Rings from the inside: job", "Who helps", rings=6)],
    "moving": [
        ("Find", "The new home from above", D("field", signs=("Door", "Window", "Bed", "Table")), "Choose what one square means and see if the sofa fits. Print one page for each room."),
        ("Boxes", "One hundred boxes", D("path", shape="box", steps=100), "Colour a box when it is packed, cross it out when it is empty again.")],
    "party": [
        _wheel("The year of parties in a circle", "Birthdays, holidays, small reasons: write them into the months.", "The year", "Whose party is it", "Who helps", rings=3),
        ("One big party", "The room and the garden from above", D("field", signs=("Table", "Music", "Food", "Way out")), "Where do people stand, eat and dance?")],
    "vehicle": [
        ("Our vehicles", "Fuel or charging as a line", D("chart", side="Write what one hundred kilometres or miles need"), "One point a month. A line that climbs is a reason to ask the workshop."),
        ("Trips and costs", "Fifty trips without the car", D("path", shape="leaf", steps=50), "On foot, by bike, by train: colour a leaf.")],
}


def add(editions):
    """Put the drawings into the editions: the first one becomes the second own page, the others close their group."""
    for edition, extra in EXTRA.items():
        pages = list(editions[edition]["pages"])
        for number, page in enumerate(extra):
            groups = [p[0] for p in pages]
            at = groups.index(page[0]) + 1 if number == 0 else len(groups) - groups[::-1].index(page[0])
            pages.insert(at, page)
        editions[edition]["pages"] = pages
