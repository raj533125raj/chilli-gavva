#!/usr/bin/env python3
"""Y3, endless list 9: /help for every part as one picture, drawn from phone_family.HEADS (so it can never name a command that is gone).

  python tools/phone_help_picture.py      # docs/y3-pictures/help-parts.png
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]

OUT = ROOT / 'docs' / 'y3-pictures' / 'help-parts.png'
TILE, HIGH, GAP = 600, 268, 20


def plain(text):
    return re.sub(r'[^\w\s/,?.:-]', '', text).strip()


def draw(out=OUT):
    from PIL import Image, ImageDraw

    import phone_family
    from today_pictures import _font
    parts = list(phone_family.HEADS.items())
    rows = (len(parts) + 2) // 2                          # one more tile: how to use it
    image = Image.new('RGB', (2 * TILE + 3 * GAP, rows * (HIGH + GAP) + GAP), '#e9eef0')
    pen, big, mid = ImageDraw.Draw(image), _font(38), _font(29)
    tiles = [('Ela vadali', 'Peddha peru pampandi', [('kindavi buttons ga vastayi', ''), ('emaina vethakali ante', '/find'), ('ee roju pani', '/today')])]
    tiles += [(job, head, [(plain(label), command) for label, command in relatives]) for head, (job, relatives) in parts]
    for number, (job, head, relatives) in enumerate(tiles):
        x, y = GAP + number % 2 * (TILE + GAP), GAP + number // 2 * (HIGH + GAP)
        pen.rounded_rectangle((x, y, x + TILE, y + HIGH), 18, fill='#ffffff')
        pen.text((x + 22, y + 16), job, font=mid, fill='#31454f')
        pen.text((x + 22, y + 56), head, font=big if head.startswith('/') else mid, fill='#0b6b50')
        for line, (label, command) in enumerate(relatives):
            top = y + 122 + line * 44
            pen.text((x + 22, top), label, font=mid, fill='#1c2529')
            wide = pen.textlength(command, font=mid)
            if pen.textlength(label, font=mid) + wide + 60 > TILE:
                raise ValueError(f'too long for the tile: {label} {command}')
            pen.text((x + TILE - 22 - wide, top), command, font=mid, fill='#0b6b50')
    out.parent.mkdir(parents=True, exist_ok=True)
    image.quantize(32).save(out, optimize=True)
    return out


if __name__ == '__main__':
    made = draw()
    print(made.name, made.stat().st_size // 1024, 'KB')
