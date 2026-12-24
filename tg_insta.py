"""T5-D-1: /insta N - a ready Instagram set in the owner's chat: 5 pictures (1080x1350) + caption, one album.

Order: the tip, how to do it, two real pages, the product last. The robot posts nothing: the owner saves the album and
posts it by hand. Newer approved art of the pack (design_review) is used when it exists.
"""
import os
import re
import tempfile
from pathlib import Path

COMMANDS = [{'cmd': '/insta', 'category': 'Posts', 'words': ['insta'],
             'help_en': '/insta week - 7 ready Instagram sets; /insta N - 5 pictures + caption for product N (you post them by hand)',
             'help_te': '/insta week - 7 rojula Instagram sets; /insta 12 - Pack 12 ki 5 pictures + caption'}]
TEXT = re.compile(r'/?insta(?:@\w+)?(?:\s+(week|#?\d{1,9}))?', re.I)
SIZE = (1080, 1350)


def tip_for(title, aid):
    """(tip text, the three small steps, hashtags) for the product's topic; another set for another product."""
    import channel_art
    import channel_queue
    import short_scripts
    topic = next((name for name, words in short_scripts.TOPIC_WORDS if re.search(words, title.lower())), None)
    rows = [r for r in short_scripts.january() if r['topic'] == topic and not re.search(r'january|new year|new term|last year', str(r), re.I)]
    row = short_scripts.gate({k: v for k, v in rows[aid % len(rows)].items() if k in ('hook', 'on_screen', 'caption', 'hashtags')}) if rows else None
    if row and row['hook'] and len(row['on_screen']) == 3:
        return row['hook'] + ' ' + row['caption'], row['on_screen'], row['hashtags']
    key = channel_art.topic_key(title)
    posts = [p['text'] for p in channel_queue.load() if not p['codes'] and channel_queue.truth_ok(p['text'])
             and channel_art.topic_key(p['text']) == key and not re.search(r'\d{4}|year', p['text'])]
    return re.sub(r'^Tip \d+:\s*', '', posts[aid % len(posts)] if posts else 'Keep notes short. One line per item is enough.'), [], []


def build(aid, folder, db_path=None, products_dir=None):
    """([5 picture paths], caption). ValueError when the product is not listed or has too few pictures."""
    import channel_art
    import channel_plan
    import design_review
    import pin_ready
    import reel_frames
    import tg_shorts
    from tools import short_video
    pack = design_review.pack_folder(aid, products_dir)
    if pack is None or not tg_shorts.link(aid, db_path):
        raise ValueError('not listed')
    art = channel_plan.pictures(aid, products_dir, db_path)
    if len(art) < 2:
        raise ValueError('too few pictures')
    title = short_video.short_title(reel_frames.sanitize_text(pin_ready.read_listing(pack).get('title') or pack.name))
    tip, steps, tags = tip_for(title, int(aid))
    folder, out = Path(folder), []
    name = lambda: folder / f'insta-{len(out) + 1}.png'  # noqa: E731
    out.append(channel_art.tip_card(tip, name(), SIZE, 'Swipe for the steps' if steps else 'Swipe to look inside'))
    if steps:
        out.append(channel_art.steps_card('How to do it', steps, name(), SIZE, about=title))
    pages = (art[1:] * 3)[:4 - len(out)]
    for number, page in enumerate(pages, 1):
        out.append(channel_art.page_card('A real page from the file' if number == 1 else 'What it looks like inside', page, name(), SIZE,
                                         'LOOK INSIDE', title))
    out.append(channel_art.page_card(title, art[0], name(), SIZE, 'READY TO USE', title, 'Link in bio'))
    if len(out) != 5 or not all(out):
        raise ValueError('pictures not ready')
    script = {'caption': tip, 'on_screen': steps, 'hashtags': tags}
    words = short_video.caption_text([tip] + (steps or ['the real pages of the file']) + ['Link in bio'], script, title,
                                     'Ready-made file: ' + title + '. Link in bio.')
    return [str(p) for p in out], words


def handle(text, ctx):
    match = TEXT.fullmatch(' '.join(str(text or '').split()))
    if not match:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    if not match[1]:
        return {'text': 'Instagram ki 5 pictures + caption chestanu; meere post cheyali.\nNext: /insta 12 (mee Pack number)'}
    if match[1].lower() == 'week':                           # U4-F-1: the next seven of thirty sets
        import social_sets
        sent, left = social_sets.send_week(ctx)
        if not sent:
            return {'text': ('30 sets anni pampanu.' if not left else 'Sets pampadam kudaraledu.') + '\nNext: /insta 12 (mee Pack number)'}
        return {'text': f'{len(sent)} Instagram sets paina unnayi ✅ (okkoti 5 pictures + caption); inka {left} migilayi.\n'
                        'Rojuki okati: pictures save → Instagram → + → Post; caption copy.\nNext: /insta week (vachhe vaaram)'}
    aid = int(match[1].lstrip('#'))
    with tempfile.TemporaryDirectory() as folder:
        try:
            paths, caption = build(aid, folder, ctx.get('db_path'), ctx.get('products_dir'))
        except (OSError, ValueError, KeyError):
            return {'text': f'#{aid} ki set cheyalenu: listed kaadu leda page pictures levu.\nNext: /listed'}
        sent = ctx['send_media_group'](paths, caption=caption)
    if sent is False:
        return {'text': f'#{aid} set pampadam kudaraledu.\nNext: /insta {aid}'}
    return {'text': f'#{aid} Instagram set paina undi ✅ (5 pictures + caption).\nPictures save chesi Instagram → + → Post lo pettandi; '
                    f'caption copy cheyandi.\nNext: /shorts {aid} now (video kavali ante)'}
