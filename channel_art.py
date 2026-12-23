"""T5-B: the pictures of the buyer channel, drawn by the robot (Pillow, our own fonts and shapes only).

  tip_card(text, path)          one useful tip: big first sentence, the rest smaller, a small drawing per topic
  tool_card(title, line, path)  a free tool or printable without its own picture
  channel_picture(path)         the round channel picture (everything important inside the circle)
No photos, no logos, no money amounts. Without Pillow every function returns None and the post goes out as text.
"""
import re

INK, WHITE = (27, 34, 48), (255, 255, 255)
# topic -> (label, dark, light, words); the first match wins
TOPICS = [
    ('work', 'FREELANCE', (20, 96, 100), (222, 243, 243), r'invoice|client|freelanc|business'),
    ('job', 'JOB SEARCH', (28, 74, 120), (226, 237, 248), r'resume|job|application|interview|cover letter|recruiter|signature'),
    ('pet', 'PET CARE', (122, 72, 34), (250, 238, 226), r'\bpets?\b|\bvet\b|\bdog|\bcat\b'),
    ('event', 'EVENTS', (126, 40, 92), (250, 230, 242), r'\bevent|vendor|wedding|party'),
    ('study', 'STUDY', (78, 56, 140), (237, 232, 250), r'student|study|class|course|\bterm\b|exam|textbook|school|project into'),
    ('money', 'MONEY', (24, 98, 66), (225, 244, 234),
     r'budget|spend|cost|debt|money|receipt|fund|bank|subscription|recurring|total|service|plan with the monthly|free trial|yearly'),
    ('plan', 'PLANNING', (156, 62, 30), (252, 234, 224), r'.'),
]


def topic(text):
    low = str(text or '').lower()
    return next(row for row in TOPICS if re.search(row[4], low))


def topic_key(text):
    return topic(text)[0]


def _kit():
    try:
        from PIL import Image, ImageDraw
        import reel_frames
    except ImportError:
        return None
    return Image, ImageDraw, reel_frames


def split(text):
    """(headline, rest): the first sentence is the headline."""
    text = ' '.join(str(text or '').split())
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"])', text, maxsplit=1)
    return parts[0], parts[1] if len(parts) > 1 else ''


def _sheet(draw, box, dark, light, key):
    """A small paper with ticked rows; the badge in the corner shows the topic."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rounded_rectangle((x0 + 12, y0 + 14, x1 + 12, y1 + 14), 26, fill=tuple(int(c * .82) for c in dark))
    draw.rounded_rectangle(box, 26, fill=WHITE)
    draw.rounded_rectangle((x0, y0, x1, y0 + h * .2), 26, fill=light)
    draw.rectangle((x0, y0 + h * .12, x1, y0 + h * .2), fill=light)
    draw.rounded_rectangle((x0 + w * .08, y0 + h * .075, x0 + w * .52, y0 + h * .125), 8, fill=dark)
    for row, length in enumerate((.60, .44, .54, .36)):
        y = y0 + h * (.31 + row * .165)
        s = h * .085
        draw.rounded_rectangle((x0 + w * .08, y, x0 + w * .08 + s, y + s), 7, outline=dark, width=5)
        if row < 2:
            a, b = x0 + w * .08, y
            draw.line([(a + s * .22, b + s * .52), (a + s * .45, b + s * .75), (a + s * .85, b + s * .2)], fill=dark,
                      width=6, joint='curve')
        left = x0 + w * .08 + s + w * .05
        draw.rounded_rectangle((left, y + s * .25, left + w * length, y + s * .75), 8, fill=light if row > 1 else tuple(
            int((a + b) / 2) for a, b in zip(dark, WHITE)))
    r = h * .19
    cx, cy = x1 - r * .2, y1 - r * .25
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=light, outline=dark, width=7)
    u = r / 10
    dot = lambda x, y, s: draw.ellipse((cx + (x - s) * u, cy + (y - s) * u, cx + (x + s) * u, cy + (y + s) * u), fill=dark)
    line = lambda pts, width=6: draw.line([(cx + x * u, cy + y * u) for x, y in pts], fill=dark, width=width, joint='curve')
    rect = lambda a, b, c, d, **k: draw.rounded_rectangle((cx + a * u, cy + b * u, cx + c * u, cy + d * u), 5, **k)
    if key == 'pet':
        dot(0, 2.4, 3); [dot(x, y, 1.45) for x, y in ((-4.2, -.6), (-1.6, -3.4), (1.6, -3.4), (4.2, -.6))]
    elif key == 'job':
        rect(-5, -2.4, 5, 4.4, fill=dark); rect(-2, -4.6, 2, -2, outline=dark, width=6)
    elif key == 'study':
        draw.polygon([(cx + x * u, cy + y * u) for x, y in ((0, -4.2), (6.4, -1.2), (0, 1.8), (-6.4, -1.2))], fill=dark)
        line([(-3.4, .8), (-3.4, 3.6), (0, 4.8), (3.4, 3.6), (3.4, .8)], 7)
    elif key == 'event':
        rect(-4.8, -3.6, 4.8, 4.8, outline=dark, width=6); line([(-4.8, -.8), (4.8, -.8)]); dot(0, 2, 1.4)
        line([(-2.4, -5.2), (-2.4, -2.6)]); line([(2.4, -5.2), (2.4, -2.6)])
    elif key in ('money', 'work'):
        for i, height in enumerate((3, 5.4, 8.2)):
            rect(-4.9 + i * 3.6, 4.4 - height, -2.3 + i * 3.6, 4.4, fill=dark)
    else:
        line([(-4.4, .4), (-1.2, 3.6), (4.8, -3.4)], 11)


def _text(draw, rf, text, weight, big, small, x, y, width, lines, color):
    rows, font = rf.fit_text(text, weight, big, small, width, lines)
    if ' '.join(rows) != ' '.join(str(text).split()):
        raise ValueError('text does not fit on the picture')       # never a cut-off sentence
    for row in rows:
        draw.text((x, y), row, font=font, fill=color)
        y += rf.line_h(font)
    return y


def _card(label, headline, rest, key, dark, light, path, size, foot):
    kit = _kit()
    if not kit:
        return None
    Image, ImageDraw, rf = kit
    width, height = size
    image = Image.new('RGB', size, dark)
    draw = ImageDraw.Draw(image)
    draw.ellipse((width * .62, -width * .30, width * 1.30, width * .38), fill=tuple(min(255, c + 16) for c in dark))
    font = rf.get_font('bold', 34)
    pad = 72
    wide = rf.text_w(label, font)
    draw.rounded_rectangle((pad, pad, pad + wide + 52, pad + 66), 33, fill=light)
    draw.text((pad + 26, pad + 12), label, font=font, fill=dark)
    y = _text(draw, rf, headline, 'bold', 88, 44, pad, pad + 118, width - 2 * pad, 6, WHITE)
    art = int(min(height * .30, 400))
    if rest:
        _text(draw, rf, rest, 'regular', 44, 30, pad, y + 26, width - 2 * pad, 6, light)
    _sheet(draw, (width - pad - art * 1.05, height - pad - art, width - pad - 24, height - pad - 24), dark, light, key)
    _text(draw, rf, foot, 'semibold', 32, 24, pad, height - pad - 92, width - 2 * pad - art * 1.2, 3, light)
    image.save(path, 'PNG', optimize=True)
    return path


def tip_card(text, path, size=(1080, 1350), foot='Save this for later'):
    key, label, dark, light, _words = topic(text)
    headline, rest = split(text)
    return _card(label + ' TIP', headline, rest, key, dark, light, path, size, foot)


def tool_card(title, line, path, size=(1080, 1350), label='FREE TOOL', foot='Free to use'):
    key, _label, dark, light, _words = topic(title + ' ' + line)
    return _card(label, title, line, key, dark, light, path, size, foot)


def steps_card(headline, steps, path, size=(1080, 1350), label='THREE STEPS', about='', foot='Save this for later'):
    """Numbered steps, one big row each."""
    kit = _kit()
    if not kit:
        return None
    Image, ImageDraw, rf = kit
    _key, _label, dark, light, _words = topic(about or headline)
    image = Image.new('RGB', size, dark)
    draw, pad = ImageDraw.Draw(image), 72
    draw.ellipse((size[0] * .62, -size[0] * .30, size[0] * 1.30, size[0] * .38), fill=tuple(min(255, c + 16) for c in dark))
    font = rf.get_font('bold', 34)
    draw.rounded_rectangle((pad, pad, pad + rf.text_w(label, font) + 52, pad + 66), 33, fill=light)
    draw.text((pad + 26, pad + 12), label, font=font, fill=dark)
    y = _text(draw, rf, headline, 'bold', 88, 44, pad, pad + 108, size[0] - 2 * pad, 2, WHITE) + 50
    row = min(250, int((size[1] - pad - 90 - y) / max(1, len(steps))))
    number = rf.get_font('bold', 72)
    for i, step in enumerate(steps, 1):
        draw.rounded_rectangle((pad, y, size[0] - pad, y + row - 30), 28, fill=WHITE)
        r = 54
        cy = y + (row - 30) / 2
        draw.ellipse((pad + 34, cy - r, pad + 34 + 2 * r, cy + r), fill=dark)
        draw.text((pad + 34 + r - rf.text_w(str(i), number) / 2, cy - 46), str(i), font=number, fill=WHITE)
        lines, _font = rf.fit_text(step, 'semibold', 58, 34, size[0] - 2 * pad - 230, 2)
        _text(draw, rf, step, 'semibold', 58, 34, pad + 180, cy - len(lines) * rf.line_h(_font) / 2, size[0] - 2 * pad - 230, 2, dark)
        y += row
    _text(draw, rf, foot, 'semibold', 32, 24, pad, size[1] - pad - 44, size[0] - 2 * pad, 1, light)
    image.save(path, 'PNG', optimize=True)
    return path


def page_card(headline, picture, path, size=(1080, 1350), label='INSIDE', about='', foot=''):
    """One real page or cover of a product, big, with a short line above it (never cropped)."""
    kit = _kit()
    if not kit:
        return None
    Image, ImageDraw, rf = kit
    _key, _label, dark, light, _words = topic(about or headline)
    width, height = size
    image = Image.new('RGB', size, dark)
    draw = ImageDraw.Draw(image)
    draw.ellipse((width * .62, -width * .30, width * 1.30, width * .38), fill=tuple(min(255, c + 16) for c in dark))
    font, pad = rf.get_font('bold', 34), 72
    draw.rounded_rectangle((pad, pad, pad + rf.text_w(label, font) + 52, pad + 66), 33, fill=light)
    draw.text((pad + 26, pad + 12), label, font=font, fill=dark)
    y = _text(draw, rf, headline, 'bold', 76, 40, pad, pad + 108, width - 2 * pad, 3, WHITE) + 36
    bottom = height - pad - (70 if foot else 0)
    with Image.open(picture) as source:
        art = source.convert('RGB')
    ratio = min((width - 2 * pad) / art.width, (bottom - y) / art.height)
    art = art.resize((int(art.width * ratio), int(art.height * ratio)), Image.LANCZOS)
    x, top = (width - art.width) // 2, int(y + (bottom - y - art.height) / 2)
    draw.rounded_rectangle((x - 8, top - 8, x + art.width + 8, top + art.height + 8), 18, fill=light)
    image.paste(art, (x, top))
    if foot:
        _text(draw, rf, foot, 'semibold', 36, 24, pad, height - pad - 44, width - 2 * pad, 1, light)
    image.save(path, 'PNG', optimize=True)
    return path


def channel_picture(path, size=640):
    kit = _kit()
    if not kit:
        return None
    Image, ImageDraw, _rf = kit
    big = size * 2
    dark, light = TOPICS[-2][2], TOPICS[-2][3]
    image = Image.new('RGB', (big, big), dark)
    draw = ImageDraw.Draw(image)
    _sheet(draw, (int(big * .27), int(big * .22), int(big * .70), int(big * .74)), dark, light, 'plan')
    image.resize((size, size), Image.LANCZOS).save(path, 'PNG', optimize=True)
    return path
