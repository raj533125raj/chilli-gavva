"""Lead push139: /golive - ONE card and ONE yes for everything that is built but still OFF.

The owner said "natho kavadam ledhu": eight separate commands are eight reasons why nothing ever goes out. Every part is
still switched by its own owner command (same checks, same daily limits, same undo); this file only asks once and shows
the pictures first. Prices, names, links and the refund rule are never touched here.

/golive            the pictures, what is ON or OFF, one button
/golive yes        every part that is still OFF goes ON (/golive yes 2 5 = only these)
/golive no 3       this part stays OFF and is not asked again
/golive off        every part of this card goes OFF again
"""
import importlib
import os
from pathlib import Path

import gumroad_autolist as auto

ROOT = Path(__file__).resolve().parent
KEY = 'golive'                       # {'no': [keys], 'answered': day, 'shown': day, 'reminded': day}
BUTTON = '✅ Anni ON cheyyi'
KEYBOARD = [[BUTTON], ['/golive']]
COVERS = ('autofiles', 'articles')   # /todo rows that ask for a part of this card
REMIND_DAYS = 3
PICTURES = ('docs/t3-pictures/1-shop-computer-before-after.png', 'docs/t4-pictures/3-home-computer.jpg',
            'docs/t5-pictures/02-channel-first-7.png', 'docs/t3-pictures/5-own-shop-page-computer.png')


def _files(db):
    import file_upgrade
    return 'on' if file_upgrade.enabled(db) else 'off'


def _photos(db):
    import design_review
    state = design_review.style_state(db)
    return 'on' if state == 'approved' else 'off' if state else 'wait'     # wait = no sheet yet: tomorrow's round asks


def _site(db):
    import site_look
    return 'on' if site_look.is_on(db) else 'off'


def _shop(db):
    import shop_page
    info = shop_page.saved(db)
    return 'on' if info.get('wish') == 'on' else 'off' if info.get('rows') else 'wait'


def _channel(db):
    import public_channel
    return 'on' if public_channel.username(db) else 'off'


def _video(db):
    import tg_shorts
    return 'on' if tg_shorts.is_on(db) else 'off'


def _receipt(db):
    import receipts
    return 'on' if receipts.is_on(db) else 'off'


def _articles(db):
    import site_articles
    if site_articles.plan(db) == 'yes':
        return 'on'
    return 'off' if int((auto.get(site_articles.STATE_KEY, {}, db) or {}).get('ready') or 0) else 'wait'


# key, words for the owner, state, plug-in, command for ON, command for OFF
PARTS = (
    ('files', 'Live products lo kotha pedda files (rojuki 3)', _files, 'tg_autofiles', '/autofiles on', '/autofiles off'),
    ('photos', 'Shop photos kotha look (rojuki 3)', _photos, 'tg_pictures', '/pics sheet approve', '/pics sheet reject'),
    ('site', 'Website kotha shop look', _site, 'tg_sitelook', '/sitelook on', '/sitelook off'),
    ('shop', 'Gumroad shop home page kotha look', _shop, 'tg_shoppage', '/shoppage on', '/shoppage off'),
    ('channel', 'Telegram channel posts (roju 1)', _channel, 'tg_channel', '/channel on', '/channel off'),
    ('video', 'Roju 1 short video mee chat ki', _video, 'tg_shorts', '/shorts daily on', '/shorts daily off'),
    ('receipt', 'Konna vallaki thank-you words', _receipt, 'tg_buyer', '/receipt on', '/receipt off'),
    ('articles', 'Website articles (rojuki 3)', _articles, 'tg_todo', 'Todo yes articles', 'Todo no articles'),
)


def saved(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def _save(db_path=None, **fields):
    auto.put(KEY, dict(saved(db_path), **fields), db_path)


def states(db_path=None):
    """[(number, key, words, 'on' | 'off' | 'wait' | 'no' | 'problem')]; one broken part never hides the others."""
    refused = saved(db_path).get('no') or []
    out = []
    for number, (key, words, state, *_rest) in enumerate(PARTS, 1):
        try:
            now = state(db_path)
        except Exception:
            now = 'problem'
        out.append((number, key, words, 'no' if now != 'on' and key in refused else now))
    return out


def _reply(module, command, ctx):
    answer = importlib.import_module(module).handle(command, ctx)
    text = answer if isinstance(answer, str) else (answer or {}).get('text', '')
    return ' '.join(str(text).split('\nNext:')[0].split())


def _first(text, limit=110):
    text = text.split('. ')[0].strip()
    return text if len(text) <= limit else text[:limit - 1].rsplit(' ', 1)[0] + '…'


def _switch(row, ctx, on):
    """Run the part's own command. Returns (worked, short reason)."""
    key, _words, state, module, yes, no = row
    db = ctx.get('db_path')
    if key == 'channel' and on and not auto.get('connected_public_channel', '', db):
        note = _reply(module, '/channel check', ctx)            # Telegram itself says whether the bot may post
        if not auto.get('connected_public_channel', '', db):
            return False, _first(note)
    note = _reply(module, yes if on else no, ctx)
    return (state(db) == 'on') is on, _first(note)


def apply(ctx, on=True, numbers=()):
    """Switch the chosen parts (none chosen = all that can be switched). Returns [(number, words, result, reason)]."""
    db, done = ctx.get('db_path'), []
    refused = [k for k in saved(db).get('no') or []]
    for number, key, words, state in states(db):
        if numbers and number not in numbers:
            continue
        if not numbers and state == 'no' and on:
            continue
        if state == ('on' if on else 'off') or (not on and state in ('no', 'wait')):
            if numbers:
                done.append((number, words, 'same', ''))
            continue
        if on and state == 'wait':
            done.append((number, words, 'wait', 'robot inka tayaru chestondi; ready ayyaka adugutanu'))
            continue
        try:
            worked, reason = _switch(PARTS[number - 1], ctx, on)
        except Exception as exc:
            worked, reason = False, type(exc).__name__
        if on and worked and key in refused:
            refused.remove(key)
        done.append((number, words, 'done' if worked else 'problem', reason))
    _save(db, no=refused, answered=auto.local_day(ctx.get('now')))
    return done


def refuse(ctx, numbers):
    """These parts stay OFF and are not asked again."""
    db = ctx.get('db_path')
    chosen = [PARTS[n - 1][0] for n in numbers if 1 <= n <= len(PARTS)]
    if any(n in numbers and state == 'on' for n, _k, _w, state in states(db)):
        apply(ctx, on=False, numbers=numbers)
    _save(db, no=sorted(set(saved(db).get('no') or []) | set(chosen)), answered=auto.local_day(ctx.get('now')))
    return chosen


MARKS = {'on': '✅', 'off': '⬜', 'wait': '⏳', 'no': '✖️', 'problem': '⚠️'}


def card_text(db_path=None):
    rows = states(db_path)
    lines = ['Start 2027: okka OK tho anni ON 👇' if any(s == 'off' for *_x, s in rows) else 'Start 2027: anni set ✅']
    lines += [f'{number}. {MARKS[state]} {words}' for number, _key, words, state in rows]
    lines.append('✅ ON · ⬜ OFF · ⏳ robot tayaru chestondi. Peru, price, link maaravu; eppudaina OFF cheyochu.')
    if any(s == 'off' for *_x, s in rows):
        lines.append(f'Next: "{BUTTON}" nokkandi (okkati vaddu ante: /golive no 4)')
    else:
        lines.append('Next: /refund (refund rule okkati enchukondi)')
    return '\n'.join(lines)


SHORT = {1: 'files', 2: 'photos', 3: 'website', 4: 'shop page', 5: 'channel', 6: 'roju video', 7: 'thank-you words', 8: 'articles'}       # a number alone tells him nothing


def result_text(done, on=True):
    if not done:
        return 'Marchadaniki emi ledu; anni already ' + ('ON ✅' if on else 'OFF') + '.\nNext: /golive'
    good = [SHORT.get(n, str(n)) for n, _w, r, _why in done if r == 'done']
    same = [SHORT.get(n, str(n)) for n, _w, r, _why in done if r == 'same']
    lines = [('ON' if on else 'OFF') + ' ayyindi ✅: ' + ', '.join(good) if good else 'Kotha ga emi maaraledu.']
    if same:
        lines.append('Already ' + ('ON' if on else 'OFF') + ': ' + ', '.join(same))
    lines += [f'{n}. ⏳ {words}: {why}' for n, words, r, why in done if r == 'wait']
    lines += [f'{n}. ⚠️ {words}: {why}' for n, words, r, why in done if r == 'problem']
    lines.append('Next: ' + ('evening card lo result; list kosam /golive' if on else '/golive'))
    return '\n'.join(lines)


def pictures(db_path=None, products_dir=None):
    """The real shop sheet when it is ready, else the same look on sample packs; then website, channel, shop page."""
    paths = [ROOT / name for name in PICTURES]
    try:
        import design_review
        sheet = design_review.style_sheet(db_path, products_dir)[0] if design_review.style_state(db_path) else None
        if sheet:
            paths[0] = Path(sheet)
    except Exception:
        pass
    return [str(p) for p in paths if p.is_file()]


def _shop_runs(db_path=None):
    """Nothing to switch on while the robot does not sell yet."""
    return auto.enabled(db_path) and any(row['state'] == 'listed' for row in auto.records(db_path).values())


def _ask(db_path=None):
    """Numbers of the parts to ask for ([] = answered already, too few, or no shop yet)."""
    if saved(db_path).get('answered') or not _shop_runs(db_path):
        return []
    waiting = [n for n, _k, _w, state in states(db_path) if state == 'off']
    return waiting if len(waiting) >= 2 else []


def todo_rows(db_path=None):
    """ONE /todo row, on top, while two or more parts are OFF and the owner has not answered."""
    waiting = _ask(db_path)
    if not waiting:
        return []
    import owner_todo
    return [owner_todo._item('golive', 'all', 95, f'{len(waiting)} ready panulu inka OFF',
                             'photos, website, channel, video: okka OK chalu', '/golive yes',
                             'anni ON; rojuki konni matrame; price, link maaravu', '/golive', 'mundu pictures chupistanu')]


def morning_album(db_path=None, now=None):
    """Once with the morning card (and one reminder after 3 days) while nothing was answered."""
    row = saved(db_path)
    if not _ask(db_path):
        return None
    today = auto.local_day(now)
    if row.get('shown'):
        import datetime as dt
        age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(row['shown'])).days
        if row.get('reminded') or age < REMIND_DAYS:
            return None
    return {'kind': 'golive', 'paths': pictures(db_path, os.environ.get('CHILLI_PRODUCTS_DIR')) if not row.get('shown') else [],
            'caption': card_text(db_path), 'keyboard': KEYBOARD, 'keys': []}


def mark_album_sent(album, db_path=None, now=None):
    if album and album.get('kind') == 'golive':
        today = auto.local_day(now)
        _save(db_path, **({'reminded': today} if saved(db_path).get('shown') else {'shown': today}))
