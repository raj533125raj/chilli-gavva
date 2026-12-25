"""V5-B-2: our own drawing of the way through a menu, for clicks that are hard to find. It is a drawing, not a photo of the site, and says so."""
from pathlib import Path

FONTS = Path(__file__).resolve().parent / 'fonts'
INK, GREY, LINE, GREEN, PALE = '#17231d', '#5d6b63', '#d5ddd8', '#0a7a3b', '#e9f6ee'


def _font(size, name='Regular'):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTS / f'Inter-{name}.ttf'), size)


def _wrap(draw, text, font, width):
    lines, line = [], ''
    for word in text.split():
        if line and draw.textlength(line + ' ' + word, font=font) > width:
            lines.append(line)
            line = word
        else:
            line = (line + ' ' + word).strip()
    return lines + [line]


def taps(names, folder, title=''):
    """One phone-wide picture: the taps in order, the last one is the goal."""
    from PIL import Image, ImageDraw
    names = [str(n) for n in names][:6]
    height = 210 + 150 * len(names) + 70
    image = Image.new('RGB', (1000, height), 'white')
    draw = ImageDraw.Draw(image)
    head = _font(40, 'Bold')
    for i, line in enumerate(_wrap(draw, title or 'Ekkada nokkali', head, 900)[:2]):
        draw.text((50, 40 + 50 * i), line, font=head, fill=INK)
    draw.text((50, 145), 'Ee order lo nokkandi:', font=_font(28), fill=GREY)
    for n, name in enumerate(names):
        y, last = 200 + 150 * n, n == len(names) - 1
        draw.rounded_rectangle((50, y, 950, y + 108), 22, fill=PALE if last else 'white', outline=GREEN if last else LINE, width=5 if last else 3)
        draw.ellipse((74, y + 24, 134, y + 84), fill=GREEN if last else INK)
        number = _font(32, 'Bold')
        draw.text((104, y + 54), str(n + 1), font=number, fill='white', anchor='mm')
        size = 38
        while draw.textlength(name, font=_font(size, 'SemiBold')) > 770 and size > 22:
            size -= 2
        draw.text((160, y + 54), name, font=_font(size, 'SemiBold'), fill=INK, anchor='lm')
        if not last:
            draw.polygon([(488, y + 116), (512, y + 116), (500, y + 138)], fill=GREY)
    draw.text((50, height - 58), 'Mana drawing, site photo kaadu. Perlu konchem vere undochu.', font=_font(26), fill=GREY)
    path = Path(folder) / 'taps.png'
    image.save(path)
    return str(path)
