"""U4: pictures for the owner's social accounts, drawn by our own code (the week table; more kit pictures below)."""
from pathlib import Path

INK, SOFT, PAPER, TEAL, YELLOW = (27, 34, 48), (96, 104, 118), (246, 248, 250), (31, 111, 107), (255, 214, 92)
GREEN = (24, 98, 66)                                         # the colour of the Telegram channel picture


def _tools():
    import reel_frames as rf
    from PIL import Image, ImageDraw
    return rf, Image, ImageDraw


def week_table(items, path, size=1080):
    """One picture: number, day, time and title of the week. items need 'no', 'title' and 'when' = (day, time)."""
    rf, Image, ImageDraw = _tools()
    big, mid, small = rf.get_font('bold', 40), rf.get_font('semibold', 34), rf.get_font('semibold', 28)
    left = 372
    wrapped = [rf.wrap_text(i['title'], mid, size - left - 50) for i in items]
    heights = [max(118, 44 * len(w) + 44) for w in wrapped]
    canvas = Image.new('RGB', (size, 170 + sum(heights) + 24), PAPER)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, size, 146), fill=TEAL)
    draw.text((50, 26), 'Ee vaaram videos', font=rf.get_font('bold', 54), fill='white')
    draw.text((50, 92), 'number  ·  roju, time  ·  title', font=small, fill=YELLOW)
    y = 170
    for item, lines, high in zip(items, wrapped, heights):
        draw.rounded_rectangle((24, y, size - 24, y + high - 14), 18, fill='white')
        middle = y + (high - 14) // 2
        draw.ellipse((44, middle - 34, 112, middle + 34), fill=TEAL)
        draw.text((78, middle), str(item['no']), font=big, fill='white', anchor='mm')
        day, hour = item['when']
        draw.text((134, middle - 19), day, font=mid, fill=INK, anchor='lm')
        draw.text((134, middle + 21), hour, font=small, fill=SOFT, anchor='lm')
        top = middle - 22 * (len(lines) - 1)
        for i, line in enumerate(lines):
            draw.text((left, top + 44 * i), line, font=mid, fill=INK, anchor='lm')
        y += high
    canvas.save(Path(path), optimize=True)
    return str(path)


STEPS = {
    'youtube': ('YouTube Studio (computer lo)', [
        'studio.youtube.com open cheyandi → CREATE → Upload videos', '7 videos okesari select cheyandi (max 15)',
        'Okko video pakkana Edit nokkandi', 'Title: Telegram lo 1va message paste', 'Description: 2va message paste',
        'Audience: "No, it\'s not made for kids"', 'SHOW MORE → Tags: 3va message paste', 'AI use: video nijam laga kanipisthe matrame Yes',
        'NEXT, NEXT, NEXT → Visibility', 'Schedule → table lo roju, time → SCHEDULE']),
    'meta': ('Instagram + Facebook (Business Suite)', [
        'business.facebook.com open cheyandi', 'Create reel nokkandi', 'Share to: mee Instagram, Facebook page',
        'Add video: okka video select cheyandi', 'Caption: 2va message paste (hashtags andulone unnayi)', 'Thumbnail: modati picture chaalu',
        'Next, Next', 'Schedule → table lo unna roju, time', 'Kinda kudi vaipu Schedule nokkandi', 'Migilina 6 videos ki 2 nundi malli cheyandi'])}


def steps_card(key, path, width=1080):
    """The clicks of one tool in order, as one phone picture (the same words as docs/WEEK-TENGLISH.md)."""
    rf, Image, ImageDraw = _tools()
    title, steps = STEPS[key]
    font = rf.get_font('semibold', 38)
    wrapped = [rf.wrap_text(s, font, width - 190) for s in steps]
    heights = [50 * len(w) + 42 for w in wrapped]
    canvas = Image.new('RGB', (width, 150 + sum(heights) + 20), PAPER)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, width, 126), fill=TEAL)
    draw.text((44, 63), title, font=rf.get_font('bold', 48), fill='white', anchor='lm')
    y = 150
    for n, (lines, high) in enumerate(zip(wrapped, heights), 1):
        draw.rounded_rectangle((24, y, width - 24, y + high - 12), 16, fill='white')
        middle = y + (high - 12) // 2
        draw.ellipse((42, middle - 30, 102, middle + 30), fill=YELLOW)
        draw.text((72, middle), str(n), font=rf.get_font('bold', 34), fill=INK, anchor='mm')
        for i, line in enumerate(lines):
            draw.text((128, middle - 25 * (len(lines) - 1) + 50 * i), line, font=font, fill=INK, anchor='lm')
        y += high
    canvas.save(Path(path), optimize=True)
    return str(path)


def _phone(rf, draw, box, dark, rows):
    """A small sheet: header, lines and bars; the same shapes as in the videos."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rounded_rectangle((x0 + 14, y0 + 16, x1 + 14, y1 + 16), 28, fill=(16, 74, 49))
    draw.rounded_rectangle(box, 28, fill='white')
    draw.rounded_rectangle((x0, y0, x1, y0 + h * .16), 28, fill=dark)
    draw.rectangle((x0, y0 + h * .09, x1, y0 + h * .16), fill=dark)
    draw.rounded_rectangle((x0 + w * .08, y0 + h * .055, x0 + w * .5, y0 + h * .095), 8, fill='white')
    for i, part in enumerate(rows):
        y = y0 + h * (.24 + i * .74 / len(rows))
        draw.rounded_rectangle((x0 + w * .08, y, x0 + w * .92, y + h * .062), 10, fill=(226, 236, 238))
        draw.rounded_rectangle((x0 + w * .08, y, x0 + w * (.08 + .84 * part), y + h * .062), 10, fill=YELLOW if i % 2 else dark)


def banner(path, name='Chilli Gavva Planners', line='Planners, budgets and lists that keep it simple',
           small='Pages to print  ·  Sheets that add up by themselves'):
    """2560x1440. Every word is inside the middle 1546x423, the only part a phone shows."""
    rf, Image, ImageDraw = _tools()
    canvas = Image.new('RGB', (2560, 1440), GREEN)
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((-560, 860, 480, 1900), fill=(33, 114, 78))
    draw.ellipse((2060, -460, 3100, 580), fill=(33, 114, 78))
    _phone(rf, draw, (70, 410, 440, 1030), (156, 62, 30), (.8, .55, .7, .35, .5))
    _phone(rf, draw, (2106, 410, 2476, 1030), (78, 56, 140), (.35, .6, .45, .8, .65))
    for x, colour in ((640, (156, 62, 30)), (980, TEAL), (1320, (28, 74, 120)), (1660, (126, 40, 92))):
        for y in (120, 1130):                                # only computers and TVs show this part
            draw.rounded_rectangle((x, y, x + 260, y + 190), 24, fill='white')
            draw.rounded_rectangle((x + 24, y + 26, x + 150, y + 50), 8, fill=colour)
            for i, share in enumerate((.86, .62, .74)):
                draw.rounded_rectangle((x + 24, y + 76 + 34 * i, x + 24 + 212 * share, y + 94 + 34 * i), 8, fill=(214, 226, 230) if i else YELLOW)
    middle, wide = 1280, 1500
    for text, weight, size, y, colour in ((name, 'bold', 128, 610, 'white'), (line, 'semibold', 60, 738, YELLOW), (small, 'semibold', 46, 838, 'white')):
        font = rf.get_font(weight, size)
        while rf.text_w(text, font) > wide:
            size -= 2
            font = rf.get_font(weight, size)
        draw.text((middle, y), text, font=font, fill=colour, anchor='mm')
    canvas.save(Path(path), optimize=True)
    return str(path)


def round_picture(path):
    """800x800: the mark of the Telegram channel, larger (YouTube shows it at 98 pixels), everything inside the circle."""
    import channel_art
    _rf, Image, ImageDraw = _tools()
    canvas = Image.new('RGB', (1600, 1600), GREEN)
    channel_art._sheet(ImageDraw.Draw(canvas), (390, 270, 1120, 1190), GREEN, (225, 244, 234), 'plan')
    canvas.resize((800, 800), Image.LANCZOS).save(Path(path), optimize=True)
    return str(path)


def facebook_cover(path, name='Chilli Gavva Planners', line='Planners, budgets and lists that keep it simple'):
    """1702x630 (twice 851x315). Words in the middle, nothing important left below, where the profile picture sits."""
    rf, Image, ImageDraw = _tools()
    canvas = Image.new('RGB', (1702, 630), GREEN)
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((1250, -420, 2000, 330), fill=(33, 114, 78))
    _phone(rf, draw, (1290, 120, 1550, 540), (156, 62, 30), (.8, .55, .7, .35))
    for text, weight, px, y, colour in ((name, 'bold', 84, 250, 'white'), (line, 'semibold', 40, 345, YELLOW)):
        draw.text((760, y), text, font=rf.get_font(weight, px), fill=colour, anchor='mm')
    canvas.save(Path(path), optimize=True)
    return str(path)
