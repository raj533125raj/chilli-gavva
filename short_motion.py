"""T5-C-1: the look of the short video: big words on a strong colour, the real pages moving slowly under them.

scenes(...)      -> what is on screen, in order (hook, real pages, end card)
still(scene)     -> one finished 1080x1920 picture of a scene (also the preview pictures without ffmpeg)
write_motion()   -> the numbered pictures ffmpeg turns into the video (slow sideways / zoom move, soft change)
Only the pack's own cover and preview pages, our own fonts and shapes; no sound of any kind.
"""
from pathlib import Path

SIZE = (1080, 1920)
FPS = 24
PAD = 64
TOP, BOTTOM = 190, 330          # phone apps cover these strips with their own buttons and captions
FADE = 0.25                     # seconds of soft change between two scenes


def _tools():
    from PIL import Image, ImageDraw
    import channel_art
    import reel_frames
    return Image, ImageDraw, channel_art, reel_frames


def scenes(title, hook, cover, pages, lines, end, seconds):
    """[{kind, text, sub, picture, seconds}] with the pack's pictures (paths)."""
    out = [dict(kind='hook', text=hook or title, sub=title if hook and hook != title else '', picture=str(cover))]
    out += [dict(kind='page', text=line, sub='', picture=str(page)) for page, line in zip(pages, lines)]
    out.append(dict(kind='end', text=end, sub=title, picture=''))
    for scene, length in zip(out, seconds):
        scene['seconds'] = length
    return out


def _rows(rf, text, weight, big, small, width, lines):
    rows, font = rf.fit_text(text, weight, big, small, width, lines)
    if ' '.join(rows) != ' '.join(str(text).split()):
        raise ValueError('text does not fit on the video')
    return rows, font


def prepare(scene, theme, number, total):
    """Draw everything that stands still once; the moving picture is put into scene['box'] later."""
    Image, ImageDraw, art, rf = _tools()
    _key, label, dark, light, _words = theme
    width, height = SIZE
    base = Image.new('RGB', SIZE, dark)
    draw = ImageDraw.Draw(base)
    draw.ellipse((width * .45, -height * .16, width * 1.45, height * .40), fill=tuple(min(255, c + 16) for c in dark))
    for i in range(total):                                      # where we are in the video
        step = (width - 2 * PAD - (total - 1) * 14) / total
        x = PAD + i * (step + 14)
        draw.rounded_rectangle((x, 120, x + step, 130), 5, fill=light if i <= number else tuple((c + d) // 3 for c, d in zip(dark, light)))
    wide = width - 2 * PAD
    end = scene['kind'] == 'end'
    rows, font = _rows(rf, scene['text'], 'bold', 116 if scene['kind'] != 'page' else 96, 52, wide, 5)
    text_h = len(rows) * rf.line_h(font)
    sub, sub_font = _rows(rf, scene['sub'], 'semibold', 46, 30, wide, 3) if scene['sub'] else ([], None)
    sub_h = (len(sub) * rf.line_h(sub_font) + 34) if sub else 0
    picture = None
    room = height - TOP - BOTTOM - text_h - sub_h - 60
    if scene['picture']:
        with Image.open(scene['picture']) as source:
            picture = source.convert('RGB')
        if scene['kind'] == 'hook':
            box_h = min(room, int(wide * picture.height / picture.width))
        else:
            box_h = min(room, 940)
    else:
        box_h = min(room, 620)
    block = text_h + sub_h + 60 + box_h
    y = TOP + max(0, (height - TOP - BOTTOM - block) // 2)
    for row in rows:
        draw.text((PAD, y), row, font=font, fill=art.WHITE)
        y += rf.line_h(font)
    if sub:
        y += 34
        for row in sub:
            draw.text((PAD, y), row, font=sub_font, fill=light)
            y += rf.line_h(sub_font)
    y += 60
    box = (PAD, y, PAD + wide, y + box_h)
    if end:
        size = min(box_h, 600)
        art._sheet(draw, (PAD + (wide - size) // 2, y, PAD + (wide + size) // 2 - 40, y + size - 40), dark, light, theme[0])
        return dict(scene, base=base, picture=None, box=box, mask=None)
    mask = Image.new('L', (wide, box_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, wide - 1, box_h - 1), 28, fill=255)
    draw.rounded_rectangle((box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6), 34, fill=light)
    return dict(scene, base=base, picture=picture, box=box, mask=mask)


def frame(ready, part):
    """The picture at `part` (0..1) of the scene."""
    Image, _draw, _art, _rf = _tools()
    out = ready['base'].copy()
    picture = ready['picture']
    if picture is None:
        return out
    ease = part * part * (3 - 2 * part)
    left, top, right, bottom = ready['box']
    wide, high = right - left, bottom - top
    if ready['kind'] == 'hook':                                 # the whole cover, coming closer a little
        cut = .025 * ease
        window = (picture.width * cut, picture.height * cut, picture.width * (1 - cut), picture.height * (1 - cut))
        if abs(picture.width / picture.height - wide / high) > .02:
            window = _middle(picture, wide / high, cut)
    else:                                                       # a big look at the page, moving slowly sideways
        ratio = wide / high
        view = min(picture.width, picture.height * ratio)
        tall = view / ratio
        x = (picture.width - view) * ease
        y = (picture.height - tall) * ease
        window = (x, y, x + view, y + tall)
    moved = picture.resize((wide, high), Image.BICUBIC, box=window)
    out.paste(moved, (left, top), ready['mask'])
    return out


def _middle(picture, ratio, cut):
    view = min(picture.width, picture.height * ratio) * (1 - 2 * cut)
    tall = view / ratio
    x, y = (picture.width - view) / 2, (picture.height - tall) / 2
    return x, y, x + view, y + tall


def still(ready):
    return frame(ready, 1.0 if ready['kind'] == 'page' else 0.0)


def write_motion(ready, folder, fps=FPS):
    """m-0001.jpg ... for ffmpeg. Returns how many pictures were written."""
    Image, _draw, _art, _rf = _tools()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    count, before = 0, None
    fade = max(1, int(FADE * fps))
    for scene in ready:
        frames = max(2, round(scene['seconds'] * fps))
        for i in range(frames):
            now = frame(scene, i / (frames - 1))
            if before is not None and i < fade:
                now = Image.blend(before, now, (i + 1) / (fade + 1))
            count += 1
            now.save(folder / f'm-{count:04d}.jpg', quality=90)
        before = frame(scene, 1.0)
    return count
