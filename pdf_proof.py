"""pdf_proof.py — print proof of a finished PDF (T2-G): text size, margins, room between writing lines, grey print.

measure(path) reads only what is really drawn. problems(path) names what a buyer would see as badly made.
"""
import re

import pdf_design
import truth_check

MIN_TEXT = 8.0                  # points
MIN_MARGIN = 10 * 72 / 25.4     # 10 mm
MIN_LINES = 6 * 72 / 25.4       # 6 mm between two writing lines
MIN_GREY = 3.0                  # contrast of text and its ground when both are printed in grey

_NUM = r"(-?[\d.]+)"
_TEXT = re.compile(rf"BT /(F1|F2) {_NUM} Tf {_NUM} {_NUM} Td \((.*)\) Tj ET")
_LINE = re.compile(rf"(?:{_NUM} {_NUM} {_NUM} RG|{_NUM} G)? ?{_NUM} w {_NUM} {_NUM} m {_NUM} {_NUM} l S")
_RECT = re.compile(rf"{_NUM} {_NUM} {_NUM} {_NUM} re (S|f|B)")
_FILL = re.compile(rf"{_NUM} {_NUM} {_NUM} rg")


def _grey(rgb):
    """Relative luminance: what a grey printer makes of a colour."""
    parts = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
    return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]


def _contrast(a, b):
    high, low = sorted((a, b), reverse=True)
    return (high + .05) / (low + .05)


def pages(path):
    """[(width, height, texts, lines, boxes)] of a factory PDF."""
    with open(path, "rb") as handle:
        data = handle.read().decode("latin-1")
    sizes = [(float(w), float(h)) for w, h in re.findall(r"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", data)]
    out = []
    for (width, height), stream in zip(sizes, truth_check._content_streams(data)):
        texts, lines, boxes, areas = [], [], [], []
        color = (0.0, 0.0, 0.0)
        for op in stream.splitlines():
            fill = _FILL.search(op)
            if fill:
                color = tuple(float(v) for v in fill.groups())
            found = _TEXT.search(op)
            if found:
                bold, size, x, y = found[1] == "F2", float(found[2]), float(found[3]), float(found[4])
                text = re.sub(r"\\([()\\])", r"\1", found[5]).encode("latin-1", "replace").decode("cp1252", "replace")
                ground = next((c for ax, ay, aw, ah, c in reversed(areas) if ax <= x + 1 <= ax + aw and ay <= y + size / 3 <= ay + ah), 1.0)
                texts.append((size, x, y, x + pdf_design.text_width(text, size, bold), text, _contrast(_grey(color), ground)))
                continue
            if op.endswith("0 g") and not fill:
                color = (0.0, 0.0, 0.0)
            for part in _LINE.finditer(op):
                x1, y1, x2, y2 = (float(v) for v in part.groups()[5:9])
                lines.append((min(x1, x2), max(x1, x2), y1, y2))
            for part in _RECT.finditer(op):
                x, y, w, h = (float(v) for v in part.groups()[:4])
                boxes.append((x, y, w, h, part[5]))
                if part[5] in "fB" and fill:
                    areas.append((x, y, w, h, _grey(color)))
            if fill and re.search(r"\bh? ?(?:f|B)\b", op) and " c " in op:      # a box with round corners
                points = [(float(a), float(b)) for a, b in re.findall(rf"{_NUM} {_NUM} (?:m|l|c)\b", op)]
                if points:
                    xs, ys = [p[0] for p in points], [p[1] for p in points]
                    areas.append((min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), _grey(color)))
            if fill and re.search(r"\b0 g(?: 0 G)?$", op):          # shapes set the colour back, plain text does not
                color = (0.0, 0.0, 0.0)
        out.append((width, height, texts, lines, boxes))
    return out


def writing_gaps(lines):
    """Distances between neighbouring lines of one writing block (three or more equal lines at one place)."""
    blocks = {}
    for x1, x2, y1, y2 in lines:
        if y1 == y2 and x2 - x1 >= 90:
            blocks.setdefault((round(x1), round(x2)), []).append(y1)
    gaps = []
    for ys in blocks.values():
        ys = sorted(set(ys), reverse=True)
        steps = [round(a - b, 1) for a, b in zip(ys, ys[1:])]
        gaps += [a for a, b in zip(steps, steps[1:]) if abs(a - b) <= .2]
    return gaps


def measure(path):
    got = {"text": 99.0, "margin": 999.0, "lines": 999.0, "grey": 99.0}
    where = {}

    def low(key, value, page, note):
        if value < got[key]:
            got[key], where[key] = round(value, 2), (page, note)

    found = pages(path)
    for number, (width, height, texts, lines, _boxes) in enumerate(found, 1):
        for size, x, y, end, text, contrast in texts:
            if not text.strip():
                continue
            low("text", size, number, text)
            low("margin", min(x, width - end, y, height - y - size * .75), number, text)
            low("grey", contrast, number, text)
        for gap in writing_gaps(lines):
            low("lines", gap, number, "")
    return dict(got, pages=len(found), where=where, screen=bool(found) and 1194.0 in found[0][:2])


def problems(path):
    got = measure(path)
    out = []
    margin = 5 * 72 / 25.4 if got["screen"] else MIN_MARGIN        # a tablet page is not printed: 5 mm to the glass
    for key, limit, words in (("text", MIN_TEXT, "text of {} pt"), ("margin", margin, "only {} pt margin"),
                              ("lines", MIN_LINES, "writing lines {} pt apart"), ("grey", MIN_GREY, "contrast {} in grey")):
        if got[key] < limit - .06:
            page, note = got["where"][key]
            out.append(f"page {page}: {words.format(got[key])} {note[:40]!r}")
    return out
