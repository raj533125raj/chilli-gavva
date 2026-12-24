"""U4-F and U4-G: the same real pages and drawings as in the videos, as picture sets, 6-second loops and pin stills.

A set has five pictures (1080x1350) for Instagram and Facebook: the hook, three steps, the last card. Thirty sets, one a day; every
seventh one shows a listed product (tg_insta.build), and becomes a normal set when no product is ready.
"""
import tempfile
from pathlib import Path

import gumroad_autolist as auto
import social_plan as plan

SENT = 'social_sets_sent'
SIZE, PIN = (1080, 1350), (1000, 1500)
AT = {'page': (0, 5.2, 11.2, 0), 'before': (0, 5.9, 11.0, 0), 'tips': (0, 5.1, 9.1, 13.1)}   # moments of the video
LOOP_MAX = 2 * 1024 * 1024
PRODUCT_DAYS = (4, 11, 18, 25)


def order():
    """[(set number, plan entry or None for the product set)]: not the topic of the same day's video, no topic twice in a row."""
    left = [n for n in range(1, plan.DAYS + 1) if plan.PLAN[n - 1]['kind'] != 'sheet']
    left = left[13:] + left[:13]
    spare = [n for n in range(1, plan.DAYS + 1) if plan.PLAN[n - 1]['kind'] == 'sheet']
    out, last = [], ''
    for number in range(1, plan.DAYS + 1):
        if number in PRODUCT_DAYS:
            out.append((number, spare.pop(0), True))
            last = plan.PLAN[out[-1][1] - 1]['topic']
            continue
        video = plan.PLAN[number - 1]['topic']
        after = plan.PLAN[spare[0] - 1]['topic'] if number + 1 in PRODUCT_DAYS else ''
        pick = min(left, key=lambda n: ((plan.PLAN[n - 1]['topic'] in (last, after)) * 2 + (plan.PLAN[n - 1]['topic'] == video), left.index(n)))
        left.remove(pick)
        out.append((number, pick, False))
        last = plan.PLAN[pick - 1]['topic']
    return out


# ---- one picture ---------------------------------------------------------------------------------

def _board(clip, words, stage, size, foot='', number=0, count=5):
    """Big words on top, the picture below, a small line at the bottom. Nothing is ever cut."""
    import short_kinds as k
    Image, _chops, ImageDraw, _art, rf = k._kit()
    wide, high = size
    image = Image.new('RGB', size, clip.dark)
    draw = ImageDraw.Draw(image)
    bottom = high - 76
    ratio = (wide - 64) / stage.width
    art = stage.resize((wide - 64, int(stage.height * ratio)), Image.LANCZOS)
    top = bottom - art.height
    room = top - 40
    for px in range(118, 51, -2):
        font = rf.get_font('bold', px)
        rows = k.even_rows(rf, words, font, wide - 104)
        if len(rows) * px * 1.13 <= room - 24 and max(rf.text_w(r, font) for r in rows) <= wide - 104:
            break
    else:
        raise ValueError('words too long: ' + words)
    y = 28 + (room - len(rows) * px * 1.13) / 2
    for n, row in enumerate(rows):
        draw.text((52, y), row, font=font, fill=k.YELLOW if n and n == len(rows) - 1 else k.WHITE)
        y += px * 1.13
    image.paste(art, (32, top))
    small = rf.get_font('semibold', 36)
    if number:
        for i in range(count):
            x = 52 + i * 34
            draw.ellipse((x, high - 50, x + 20, high - 30), fill=k.YELLOW if i < number else clip.dark, outline=k.YELLOW, width=2)
    if foot:
        draw.text((wide - 52 - rf.text_w(foot, small), high - 60), foot, font=small, fill=k.WHITE)
    return image


def _stage(clip, t):
    """Only the drawn part of a video picture."""
    import short_kinds as k
    x0, y0, x1, y1 = k.STAGE
    heads, plain = clip._heads, k._kit()[0].new('RGB', k.SIZE, clip.dark)
    clip._heads = dict.fromkeys(heads, plain)                # no background shapes around the card
    try:
        picture = clip.frame(t)
    finally:
        clip._heads = heads
    high = 44 if isinstance(clip, k.TipsClip) and t else 12  # the yellow number stands above the card
    return picture.crop((x0 - 12, y0 - high, x1 + 12, y1 + 12))


def _page(page, dark):
    """(words, picture) of the finished page: the whole of it, or the written part when the whole was the first picture."""
    import short_kinds as k
    Image = k._kit()[0]
    card, full = Image.new('RGB', (1024, 1014), dark), page.full
    if page.whole:
        left, top, wide = int(page.close[0] * page.SCALE), int(page.close[1] * page.SCALE), int(full.width * .52)
        card.paste(full.resize((1000, 990), Image.LANCZOS, box=(left, top, left + wide, top + int(wide * .99)), reducing_gap=2), (12, 12))
        return 'Close up', card
    wide = int(990 * full.width / full.height)
    card.paste(full.resize((wide, 990), Image.LANCZOS), ((1024 - wide) // 2, 12))
    return 'The whole page', card


def _last(clip, row, site):
    """The last card: the thought behind the set in full sentences, and where the page is."""
    import short_kinds as k
    Image, _chops, ImageDraw, _art, rf = k._kit()
    card = Image.new('RGB', (1024, 1014), clip.dark)
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((12, 12, 1011, 1001), 30, fill=k.WHITE)
    draw.rounded_rectangle((12, 760, 1011, 1001), 30, fill=clip.light)
    for px in range(72, 39, -2):
        font = rf.get_font('semibold', px)
        rows = rf.wrap_text(row['caption'], font, 860)
        if len(rows) * px * 1.32 <= 660:
            break
    y = 60 + (660 - len(rows) * px * 1.32) / 2
    for line in rows:
        draw.text((82, y), line, font=font, fill=k.INK)
        y += px * 1.32
    words = ('Free page: link in bio' if row['kind'] != 'tips' else 'Free help for this: link in bio') if site else 'Save it, use it this week'
    font = rf.get_font('bold', 66)
    draw.text((82, 842), words, font=font, fill=clip.dark)
    return card


def make_set(entry, folder, site=True):
    """([5 picture paths], caption) of one plan entry (a sheet entry uses its stand-in)."""
    import social_week
    row = plan.entry(entry)
    if row['kind'] == 'sheet':
        row = dict(row, **{k: v for k, v in row['other'].items() if k != 'other'})
    if not site:
        row = social_week._without_free(row)
    clip, kind = plan.clip(row), row['kind']
    steps = [tip for tip, _lines in row['show']] if kind == 'tips' else [*row['lines'][:2], '']
    heads = [row['hook'], *steps, plan.SAVE]
    pictures = [_stage(clip, t) for t in AT[kind]]
    if kind != 'tips':
        heads[3], pictures[3] = _page(clip.page if kind == 'page' else clip.after, clip.dark)
    pictures.append(_last(clip, row, site))
    out = []
    for n, (words, picture) in enumerate(zip(heads, pictures), 1):
        path = Path(folder) / f'set-{entry:02d}-{n}.jpg'
        _board(clip, words, picture, SIZE, '' if n == 5 else 'Swipe →', n).save(path, quality=90, optimize=True)
        out.append(str(path))
    lines = [row['hook'] + ('' if row['hook'][-1] in '.?!' else '.'), row['caption'], plan.MADE_UP if kind != 'tips' else '', 'Link in bio.' if site else '']
    return out, '\n'.join(x for x in lines if x) + '\n\n' + ' '.join(row['tags'])


def product_set(folder, db_path=None, products_dir=None, now=None, used=()):
    """The set of a listed product that was not shown yet, or None."""
    import tg_insta
    import tg_shorts
    for aid, _title in tg_shorts.products(db_path, products_dir, now):
        if aid in used:
            continue
        try:
            return (aid, *tg_insta.build(aid, folder, db_path, products_dir))
        except (OSError, ValueError, KeyError):
            continue
    return None


def sent(db_path=None):
    row = auto.get(SENT, {}, db_path)
    return row if isinstance(row, dict) else {}


def send_week(ctx, count=7):
    """The next seven sets, each one album with its caption. Returns (sent numbers, sets left)."""
    import social_week
    db, state = ctx.get('db_path'), sent(ctx.get('db_path'))
    done, products = list(state.get('sets', [])), list(state.get('products', []))
    site, now_sent = social_week.site_live(db), []
    for number, entry, product in [row for row in order() if row[0] not in done][:count]:
        with tempfile.TemporaryDirectory() as folder:
            made = product_set(folder, db, ctx.get('products_dir'), ctx.get('now'), products) if product else None
            paths, caption = made[1:] if made else make_set(entry, folder, site)
            done.append(number)                              # written first: an unclear delivery is never repeated by itself
            products += [made[0]] if made else []
            auto.put(SENT, {'sets': done, 'products': products}, db)
            if ctx['send_media_group'](paths, caption=caption) is False:
                break
            now_sent.append(number)
    return now_sent, plan.DAYS - len(done)


# ---- 6-second loop and the still for a video pin -------------------------------------------------

def loop(clip, path, seconds=6, fps=8, wide=440):
    """The whole video in six seconds, without the empty edges; the last picture leads to the first. GIF (chats) or WebP (website), under 2 MB."""
    import short_kinds as k
    Image = k._kit()[0]
    path = Path(path)
    box = (0, k.TOP - 10, k.SIZE[0], k.STAGE[3] + 40)
    high = int(wide * (box[3] - box[1]) / box[2])
    pictures = [clip.frame(clip.seconds * i / (seconds * fps)).crop(box).resize((wide, high), Image.LANCZOS) for i in range(seconds * fps)]
    for colours, quality in ((96, 62), (48, 45), (24, 30)):
        if path.suffix == '.webp':
            pictures[0].save(path, save_all=True, append_images=pictures[1:], duration=1000 // fps, loop=0, quality=quality, method=2)
        else:
            sample = Image.new('RGB', (wide * 3, high))
            for i in range(3):
                sample.paste(pictures[i * len(pictures) // 3], (i * wide, 0))
            palette = sample.quantize(colours)
            small = [p.quantize(palette=palette, dither=Image.Dither.NONE) for p in pictures]
            small[0].save(path, save_all=True, append_images=small[1:], duration=1000 // fps, loop=0, optimize=False, disposal=1)
        if path.stat().st_size <= LOOP_MAX:
            return str(path)
    path.unlink()
    raise ValueError('loop is over 2 MB')


def page_picture(page, topic, words, path):
    """One finished page under one line of words (1080x1350), for a channel post."""
    import short_kinds as k
    clip = k.Clip(topic, [(0, words)])
    Image = k._kit()[0]
    full = page.full
    if page.whole:
        stage = _page(page, clip.dark)[1]
    else:
        stage = Image.new('RGB', (1024, 1014), clip.dark)
        stage.paste(full.resize((1000, 990), Image.LANCZOS, box=(0, 0, full.width, int(full.width * .99)), reducing_gap=2), (12, 12))
    _board(clip, words, stage, SIZE, 'Free to print · entries are made up').save(Path(path), optimize=True)
    return str(path)


def pin_still(clip, path):
    """1000x1500 for a video pin: the hook and the finished picture."""
    _board(clip, clip.texts()[0], _stage(clip, 0), PIN, plan.OURS).save(Path(path), quality=90, optimize=True)
    return str(path)
