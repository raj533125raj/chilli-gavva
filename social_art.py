"""U4: pictures for the owner's social accounts, drawn by our own code (the week table; more kit pictures below)."""
from pathlib import Path

INK, SOFT, PAPER, TEAL, YELLOW = (27, 34, 48), (96, 104, 118), (246, 248, 250), (31, 111, 107), (255, 214, 92)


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
