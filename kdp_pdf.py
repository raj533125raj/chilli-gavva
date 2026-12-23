"""kdp_pdf.py - one small drawing model for paperback insides and covers (U1).

A Canvas keeps filled shapes, text and pictures. The same drawing goes two ways: write() makes a print PDF (vector shapes,
embedded Inter font, black ink for insides, CMYK for covers, no links and no metadata, as KDP asks) and render() makes a
picture with Pillow, so previews always show the real page. Deterministic: same drawing, same bytes. No network.
"""
import math
import zlib
from functools import lru_cache
from pathlib import Path

import builder_digital_planner as bdp

FONT_NAMES = {"F1": "Inter-Regular", "F2": "Inter-Bold"}


def rgb(color):
    c = color.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def cmyk(color):
    r, g, b = (v / 255 for v in rgb(color))
    k = 1 - max(r, g, b)
    if k > 0.999:
        return 0.0, 0.0, 0.0, 1.0
    return tuple(round((1 - v - k) / (1 - k), 3) for v in (r, g, b)) + (round(k, 3),)


def width(text, size, bold=False):
    return bdp.fonts().width(text, size, "F2" if bold else "F1")


def wrap(text, size, room, bold=False):
    """Words into lines that fit `room` points; one word that is too long raises."""
    lines, line = [], ""
    for word in str(text).split():
        if width(word, size, bold) > room:
            raise ValueError(f"word too long for {room:.0f} pt: {word!r}")
        test = (line + " " + word).strip()
        if width(test, size, bold) <= room:
            line = test
        else:
            lines.append(line)
            line = word
    return lines + ([line] if line else [])


def fit(text, room, size, bold=False, smallest=7.0):
    """The largest size up to `size` at which the text fits in `room`."""
    while size > smallest and width(text, size, bold) > room:
        size -= 0.25
    if width(text, size, bold) > room + 0.01:
        raise ValueError(f"text does not fit: {text!r}")
    return size


def circle(cx, cy, r, ry=None, a=0.0, b=360.0, n=72):
    ry = r if ry is None else ry
    steps = max(8, int(n * abs(b - a) / 360))
    return [(cx + r * math.cos(math.radians(a + (b - a) * i / steps)),
             cy + ry * math.sin(math.radians(a + (b - a) * i / steps))) for i in range(steps + 1)]


def round_rect(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        pts += circle(cx, cy, r, a=a, b=a + 90, n=48)
    return pts


def curve(*points, n=24):
    """Bezier curve through control points (any number)."""
    out = []
    for i in range(n + 1):
        t, pts = i / n, list(points)
        while len(pts) > 1:
            pts = [((1 - t) * ax + t * bx, (1 - t) * ay + t * by) for (ax, ay), (bx, by) in zip(pts, pts[1:])]
        out.append(pts[0])
    return out


def spin(points, cx, cy, degrees, scale=1.0):
    s, c = math.sin(math.radians(degrees)) * scale, math.cos(math.radians(degrees)) * scale
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in points]


def _clip(points, box):
    x0, y0, x1, y1 = box
    for axis, limit, keep in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for a, b in zip(points, points[1:] + points[:1]):
            ia, ib = (a[axis] - limit) * keep >= 0, (b[axis] - limit) * keep >= 0
            if ia:
                out.append(a)
            if ia != ib:
                t = (limit - a[axis]) / (b[axis] - a[axis])
                p = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]
                p[axis] = limit
                out.append(tuple(p))
        points = out
        if not points:
            return []
    return points


class Canvas:
    def __init__(self, w, h):
        self.w, self.h, self.ops, self.clip = float(w), float(h), [], None

    def poly(self, points, color):
        points = [(float(x), float(y)) for x, y in points]
        if self.clip:
            points = _clip(points, self.clip)
        if len(points) > 2:
            self.ops.append(("poly", points, color))

    def fill(self, x, y, w, h, color):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color)

    def disc(self, cx, cy, r, color, ry=None):
        self.poly(circle(cx, cy, r, ry, n=int(max(16, min(96, r * 6)))), color)

    def line(self, x1, y1, x2, y2, color="#8c8c8c", w=0.75):
        if self.clip:
            return self.path([(x1, y1), (x2, y2)], color, w, round_ends=False)
        self.ops.append(("line", float(x1), float(y1), float(x2), float(y2), color, w))

    def rect(self, x, y, w, h, color="#8c8c8c", lw=0.75):
        for a, b, c, d in ((x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)):
            self.line(a, b, c, d, color, lw)

    def path(self, points, color, w, close=False, round_ends=True):
        """A thick line made of filled shapes (prints the same everywhere, can be clipped)."""
        pts = list(points) + ([points[0]] if close else [])
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            d = math.hypot(x2 - x1, y2 - y1)
            if d < 1e-6:
                continue
            nx, ny = -(y2 - y1) / d * w / 2, (x2 - x1) / d * w / 2
            self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        if round_ends and w > 1.2:
            for x, y in pts:
                self.poly(circle(x, y, w / 2, n=20), color)

    def outline(self, points, color, w):
        self.path(points, color, w, close=True)

    def text(self, x, y, s, size=10.0, bold=False, color="#111111", angle=0):
        s = bdp._ascii(s)
        if s.strip():
            self.ops.append(("text", float(x), float(y), s, float(size), "F2" if bold else "F1", color, angle))

    def center(self, cx, y, s, size=10.0, bold=False, color="#111111"):
        self.text(cx - width(s, size, bold) / 2, y, s, size, bold, color)

    def right(self, x, y, s, size=10.0, bold=False, color="#111111"):
        self.text(x - width(s, size, bold), y, s, size, bold, color)

    def image(self, x, y, w, h, picture):
        self.ops.append(("image", float(x), float(y), float(w), float(h), picture.convert("L")))


def op_box(op):
    if op[0] == "poly":
        xs, ys = [p[0] for p in op[1]], [p[1] for p in op[1]]
        return min(xs), min(ys), max(xs), max(ys)
    if op[0] == "line":
        return min(op[1], op[3]), min(op[2], op[4]), max(op[1], op[3]), max(op[2], op[4])
    if op[0] == "image":
        return op[1], op[2], op[1] + op[3], op[2] + op[4]
    _, x, y, s, size, font, _, angle = op
    w = width(s, size, font == "F2")
    if angle == -90:                       # spine text reads from top to bottom
        return x - size * 0.25, y - w, x + size * 0.8, y
    return x, y - size * 0.25, x + w, y + size * 0.8


def _n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _stream(canvas, colour, images):
    out, last = [], {}

    def ink(color, stroke):
        if last.get(stroke) == color:
            return
        last[stroke] = color
        if colour:
            out.append(" ".join(_n(v) for v in cmyk(color)) + (" K" if stroke else " k"))
        else:
            r, g, b = rgb(color)
            out.append(_n((0.299 * r + 0.587 * g + 0.114 * b) / 255) + (" G" if stroke else " g"))

    for op in canvas.ops:
        if op[0] == "poly":
            ink(op[2], False)
            pts = op[1]
            out.append(f"{_n(pts[0][0])} {_n(pts[0][1])} m " + " ".join(f"{_n(x)} {_n(y)} l" for x, y in pts[1:]) + " h f")
        elif op[0] == "line":
            ink(op[5], True)
            out.append(f"{_n(op[6])} w {_n(op[1])} {_n(op[2])} m {_n(op[3])} {_n(op[4])} l S")
        elif op[0] == "text":
            _, x, y, s, size, font, color, angle = op
            ink(color, False)
            place = f"{x:.2f} {y:.2f} Td" if not angle else f"0 -1 1 0 {x:.2f} {y:.2f} Tm"
            out.append(f"BT /{font} {size:.2f} Tf {place} ({bdp._pdf_escape(s)}) Tj ET")
        else:
            _, x, y, w, h, picture = op
            images.append(picture)
            out.append(f"q {_n(w)} 0 0 {_n(h)} {_n(x)} {_n(y)} cm /Im{len(images)} Do Q")
    return "\n".join(out).encode("latin-1", "replace")


@lru_cache(maxsize=4)
def _font(key):
    raw = (bdp.FONT_DIR / bdp.FONT_FILES[key]).read_bytes()
    return raw, zlib.compress(raw, 9)


def write(path, pages, colour=False):
    """Write the canvases as one PDF: single pages, fonts inside the file, no links, no metadata."""
    fonts = bdp.fonts()
    if not fonts.embedded:
        raise ValueError("Inter font files or Pillow are missing: a print PDF needs embedded fonts")
    objects = [b"", b""]

    def add(body):
        objects.append(body)
        return len(objects)

    ids = {}
    for key, name in FONT_NAMES.items():
        raw, packed = _font(key)
        file_id = add(b"<< /Length %d /Length1 %d /Filter /FlateDecode >>\nstream\n" % (len(packed), len(raw)) + packed + b"\nendstream")
        up, down = fonts.metrics[key]
        desc = add(f"<< /Type /FontDescriptor /FontName /{name} /Flags 32 /FontBBox [-200 -{down} 1200 {up}] /ItalicAngle 0 "
                   f"/Ascent {up} /Descent -{down} /CapHeight 727 /StemV {80 if key == 'F1' else 140} /FontFile2 {file_id} 0 R >>".encode())
        ids[key] = add(f"<< /Type /Font /Subtype /TrueType /BaseFont /{name} /FirstChar 32 /LastChar 126 "
                       f"/Widths [{' '.join(map(str, fonts.widths[key]))}] /FontDescriptor {desc} 0 R /Encoding /WinAnsiEncoding >>".encode())
    kids = []
    for page in pages:
        images = []
        stream = zlib.compress(_stream(page, colour, images), 9)
        content = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream) + stream + b"\nendstream")
        refs = []
        for i, picture in enumerate(images, 1):
            if colour:                     # a grey picture as pure black ink on a CMYK cover
                from PIL import Image, ImageChops
                none = Image.new("L", picture.size, 0)
                data = Image.merge("CMYK", (none, none, none, ImageChops.invert(picture))).tobytes()
                space = "DeviceCMYK"
            else:
                data, space = picture.tobytes(), "DeviceGray"
            data = zlib.compress(data, 9)
            head = (f"<< /Type /XObject /Subtype /Image /Width {picture.width} /Height {picture.height} /ColorSpace /{space} "
                    f"/BitsPerComponent 8 /Filter /FlateDecode /Length {len(data)} >>")
            number = add(head.encode() + b"\nstream\n" + data + b"\nendstream")
            refs.append(f"/Im{i} {number} 0 R")
        xobj = f" /XObject << {' '.join(refs)} >>" if refs else ""
        kids.append(add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page.w:.2f} {page.h:.2f}] "
                        f"/Resources << /Font << /F1 {ids['F1']} 0 R /F2 {ids['F2']} 0 R >>{xobj} >> /Contents {content} 0 R >>".encode()))
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()
    out, offsets = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(path).write_bytes(bytes(out))
    return len(kids)


def render(canvas, dpi=72, box=None, smooth=2):
    """The drawing as a Pillow picture; box=(x0, y0, x1, y1) in points cuts out one part."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box or (0, 0, canvas.w, canvas.h)
    k = dpi / 72 * smooth
    img = Image.new("RGB", (max(1, round((x1 - x0) * k)), max(1, round((y1 - y0) * k))), "white")
    d = ImageDraw.Draw(img)

    def at(x, y):
        return (x - x0) * k, (y1 - y) * k

    for op in canvas.ops:
        a, b, c, e = op_box(op)
        if c < x0 or a > x1 or e < y0 or b > y1:
            continue
        if op[0] == "poly":
            d.polygon([at(*p) for p in op[1]], fill=rgb(op[2]))
        elif op[0] == "line":
            d.line([at(op[1], op[2]), at(op[3], op[4])], fill=rgb(op[5]), width=max(1, round(op[6] * k)))
        elif op[0] == "image":
            w, h = max(1, round(op[3] * k)), max(1, round(op[4] * k))
            img.paste(op[5].resize((w, h), Image.LANCZOS).convert("RGB"), tuple(round(v) for v in at(op[1], op[2] + op[4])))
        else:
            _, x, y, s, size, font, color, angle = op
            face = bdp.fonts().pil(font, size * k)
            if angle:
                w, h = int(face.getlength(s)) + 4, int(size * k * 1.4)
                mask = Image.new("L", (w, h), 0)
                ImageDraw.Draw(mask).text((0, size * k), s, font=face, fill=255, anchor="ls")
                mask = mask.rotate(-90, expand=True)
                px, py = at(x, y)
                img.paste(Image.new("RGB", mask.size, rgb(color)), (round(px - (h - size * k)), round(py)), mask)
            else:
                d.text(at(x, y), s, font=face, fill=rgb(color), anchor="ls")
    return img.resize((max(1, img.width // smooth), max(1, img.height // smooth)), Image.LANCZOS) if smooth > 1 else img
