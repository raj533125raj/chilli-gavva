"""The picture of tools/sell_peak.py: one box per day, which products change, when the New Year code works."""
import datetime as dt
from pathlib import Path

INK, SOFT, PAPER, BOX, CODE, DONE = '#1f2937', '#6b7280', '#ffffff', '#f3f4f6', '#0f766e', '#d1fae5'


def draw(out, target):
    from PIL import Image, ImageDraw
    import mockups
    font = lambda size, kind='regular': mockups.font(kind, size)
    days = [dict(r, day=dt.date.fromisoformat(r['day'])) for r in out['days']]
    first = days[0]['day'] - dt.timedelta(days=days[0]['day'].weekday())
    weeks = (days[-1]['day'] - first).days // 7 + 1
    wide, high, top = 200, 172, 150
    image = Image.new('RGB', (40 * 2 + wide * 7, top + high * weeks + 110), PAPER)
    pen = ImageDraw.Draw(image)
    pen.text((40, 28), 'New Year peak: 26 products, three a day', font=font(40, 'bold'), fill=INK)
    pen.text((40, 84), 'Stand-in shop. Every product here gets a new file, a true name, new pictures and the refund days on ONE day.', font=font(21), fill=SOFT)
    for n, name in enumerate(('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')):
        pen.text((48 + n * wide, top - 30), name, font=font(20, 'bold'), fill=SOFT)
    count, total = 0, len(out['done'])
    for row in days:
        week, place = divmod((row['day'] - first).days, 7)
        x, y = 40 + place * wide, top + week * high
        fresh = [a for a in row['changed'] if {'name', 'file', 'pictures'} <= set(row['changed'][a])]
        count += len(fresh)
        pen.rounded_rectangle((x + 4, y + 4, x + wide - 6, y + high - 8), 12, fill=DONE if fresh else BOX)
        pen.text((x + 16, y + 12), f"{row['day'].day} {row['day']:%b}", font=font(22, 'bold'), fill=INK)
        if fresh:
            pen.text((x + 16, y + 46), ' '.join(f'#{a}' for a in fresh), font=font(21), fill=INK)
            pen.text((x + 16, y + 76), f'{count} of {total} ready', font=font(19), fill=SOFT)
        if row['code']:
            pen.rounded_rectangle((x + 14, y + high - 50, x + wide - 16, y + high - 20), 8, fill=CODE)
            pen.text((x + 24, y + high - 46), 'code works', font=font(18, 'bold'), fill=PAPER)
    low = top + high * weeks + 14
    pen.text((40, low), 'The pages people open most come first. The code starts on 26 December and is ended by the shop on 11 January, 12:00 UTC.', font=font(21), fill=INK)
    pen.text((40, low + 34), 'The pack numbers are stand-ins. How many of the real 26 still need a change only the real shop can say.', font=font(21), fill=SOFT)
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    image.quantize(64).save(target, optimize=True)
