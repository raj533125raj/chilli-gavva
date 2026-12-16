"""B12-G: /pins today — Pinterest without a token: ONE ready pin a day for hand upload.

Every day the next live product gets its turn (the product list rotates; each product's own pins rotate too):
the pin image, its title, its description and the product link with the shared utm.py 'pins' tag. The same day
always gives the same pin. With a Pinterest token the robot already posts by itself (pinterest_api); then this
command only says so. Owner chat only; read-only (nothing is posted or changed).
"""
import json
from pathlib import Path

# Reached through tg_files (which owns /pins): '/pins today' / 'pins today'.
STATE_KEY = 'pins_today'
WORDS = ('/pins today', 'pins today', 'ee roju pin', 'today pin')


def _token(env=None):
    import os
    env = os.environ if env is None else env
    return bool(str(env.get('PINTEREST_ACCESS_TOKEN', '')).strip() and str(env.get('PINTEREST_BOARD_ID', '')).strip())


def _pins(aid, ctx):
    """[(image path, pin dict)] of pack aid's checked pins (pins.json next to the images)."""
    import tg_files
    folder = tg_files.find_marketing_pack_dir(aid, ctx)
    if folder is None:
        return []
    for sub in ('pinterest', 'pins'):
        meta = folder / sub / 'pins.json'
        if not meta.is_file():
            continue
        try:
            data = json.loads(meta.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        out = []
        for pin in data.get('pins') or []:
            image = folder / sub / str(pin.get('file') or '')
            if pin.get('file') and Path(pin['file']).name == pin['file'] and image.is_file():
                out.append((image, pin))
        if out:
            return out
    return []


def pick(db_path=None, ctx=None, now=None):
    """Today's (aid, image, pin, link) or None. The choice is saved, so the same day gives the same pin."""
    import gumroad_autolist as auto
    import tg_listed
    import utm
    ctx = ctx or {}
    day = auto.local_day(now)
    state = auto.get(STATE_KEY, {}, db_path) or {}
    listed = [item for item in tg_listed.all_listed(db_path) if _pins(item['id'], ctx)]
    if not listed:
        return None
    ids = [item['id'] for item in listed]
    if state.get('day') == day and state.get('aid') in ids:
        aid = state['aid']
    else:   # the next product after yesterday's
        last = state.get('aid')
        aid = ids[(ids.index(last) + 1) % len(ids)] if last in ids else ids[0]
        shown = dict(state.get('shown') or {})
        shown[str(aid)] = int(shown.get(str(aid), -1)) + 1
        state = {'day': day, 'aid': aid, 'shown': shown}
        auto.put(STATE_KEY, state, db_path)
    pins = _pins(aid, ctx)
    image, pin = pins[int((state.get('shown') or {}).get(str(aid), 0)) % len(pins)]
    url = next(item['url'] for item in listed if item['id'] == aid)
    return aid, image, pin, utm.tag(url, 'pins')


def reply(db_path=None, ctx=None, now=None, env=None):
    if _token(env):
        return {'text': 'Pinterest token undi: robot pins auto ga post chestundi (rojuki limit tho).\n'
                        'Next: /channels lo Pinterest status chudandi.'}
    chosen = pick(db_path, ctx, now)
    if chosen is None:
        return {'text': 'Ee roju pin ledu: live product ki ready pins inka levu.\nNext: /listed chudandi.'}
    aid, image, pin, link = chosen
    send_photo = (ctx or {}).get('send_photo')
    if send_photo:
        send_photo(str(image), caption=f'Pack #{aid} — ee roju pin')
    title = ' '.join(str(pin.get('title') or '').split())[:100]
    description = ' '.join(str(pin.get('description') or '').split())[:500]
    return {'text': '\n'.join([f'Ee roju pin (Pack #{aid}): image paina pampanu.',
                               f'Title: {title}', f'Description: {description}', f'Link: {link}',
                               'Next: Pinterest lo Create Pin → image + ee 3 copy chesi Publish cheyandi.'])}


def wants(text):
    """True for '/pins today' and its spoken forms."""
    return ' '.join(str(text or '').strip().lower().split('@')[0].split()) in WORDS
