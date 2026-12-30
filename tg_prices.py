"""U6-B-2: /prices - one private table: today, suggested, why. Nothing changes before the owner's yes."""
import os
import re
import tempfile
from pathlib import Path

from owner_private import OwnerPrivateText

YES, KEEP = '✅ Ee prices pettu', '✋ Prices ilage unchu'
KEYBOARD = [[YES], [KEEP]]
SHOWN = 'prices_shown'
SHOW = 20                          # rows of the picture; the yes is only for the rows he saw
COMMANDS = [{'cmd': '/prices', 'category': 'Sell', 'words': ['prices', 'dharalu'],
             'help_en': '/prices - today and suggested price of every product; /prices undo; /prices min 5',
             'help_te': 'price table'}]
TEXT = re.compile(r'(?:/?prices|dharalu)(?:@\w+)?(?:\s+(yes|keep|undo|status|min\s+(\d{1,3}(?:\.\d{1,2})?)))?', re.I)


def money(cents):
    return '-' if cents is None else str(cents // 100) if cents % 100 == 0 else f'{cents / 100:.2f}'


def picture(rows, path):
    """The whole table as one phone picture (private: made in a temporary folder, sent, deleted)."""
    from PIL import Image, ImageDraw, ImageFont
    fonts = Path(__file__).resolve().parent / 'fonts'
    def font(size, name='Regular'): return ImageFont.truetype(str(fonts / f'Inter-{name}.ttf'), size)
    height = 190 + 74 * len(rows)
    image = Image.new('RGB', (1080, height), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((40, 34), 'Prices (USD)', font=font(44, 'Bold'), fill='#111')
    for x, words in ((40, 'Product'), (590, 'Ippudu'), (710, 'Kotha'), (820, 'Enduku')):
        draw.text((x, 118), words, font=font(26, 'SemiBold'), fill='#666')
    def cut(words, face, room):
        while draw.textlength(words, font=face) > room:
            words = words[:-2].rstrip() + '…'
        return words
    for n, row in enumerate(rows):
        y = 170 + 74 * n
        if n % 2 == 0:
            draw.rectangle((20, y - 8, 1060, y + 62), fill='#f4f6f5')
        colour = {'go': '#0a7a3b', 'wait': '#9a6200'}.get(row['state'], '#777')
        draw.text((40, y + 8), cut(f"#{row['aid']} {row['title']}", font(27), 530), font=font(27), fill='#111')
        draw.text((600, y + 6), money(row['today']), font=font(32), fill='#444')
        draw.text((720, y + 4), money(row['want']) if row['state'] in ('go', 'wait') else '=', font=font(36, 'Bold'), fill=colour)
        words = row['why'] + (' *' if row['state'] == 'wait' else '')
        draw.text((820, y + 12), cut(words, font(23), 230), font=font(23), fill='#444')
    image.save(path)
    return path


def card(rows, floor):
    go, wait = (sum(r['state'] == s for r in rows) for s in ('go', 'wait'))
    unknown = sum(r['state'] == 'unknown' for r in rows)
    if not go + wait:
        return OwnerPrivateText(f'Prices: {len(rows)} products chusanu, marchalsindi emi ledu'
                                + (f' ({unknown} ki files/price data ledu)' if unknown else '') + '.\nNext: /money')
    return OwnerPrivateText(
        f'Prices: {go + wait} marchavachu, {len(rows) - go - wait} alage. Table picture lo undi.\n'
        + (f'* {wait}: kotha file live ayyaka matrame price marutundi.\n' if wait else '')
        + f'Rojuki max 3; {money(floor)} kinda eppudu pettanu; /prices undo tho paata price.\n'
        + f'Next: "{YES}" leda "{KEEP}" nokkandi')


def handle(text, ctx):
    import gumroad_autolist as auto
    import notify
    import price_advice
    import price_writer
    words = ' '.join(str(text or '').split())
    match = TEXT.fullmatch(words)
    if not match and words not in (YES, KEEP):
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db, now = ctx.get('db_path'), ctx.get('now')
    word = 'yes' if words == YES else 'keep' if words == KEEP else (match[1] or '').lower()
    if word.startswith('min'):
        cents = round(float(match[2]) * 100)
        if not 100 <= cents <= 50000:
            return {'text': OwnerPrivateText('1 nunchi 500 madhya ivvandi.\nNext: /prices min 5')}
        auto.put(price_advice.FLOOR_KEY, cents, db)
        auto.put(SHOWN, {}, db)
        return {'text': OwnerPrivateText(f'Sari: {money(cents)} kinda eppudu pettanu.\nNext: /prices')}
    if word == 'keep':
        auto.put(SHOWN, {}, db)
        return {'text': 'Sari, prices emi marchaledu.\nNext: /prices (malli chudali ante)'}
    if word == 'undo':
        gone, back = price_writer.undo(db, now)
        auto.put(SHOWN, {}, db)
        return {'text': (f'{gone} aapesanu, {back} products ki paata price malli pedatanu (rojuki max 3).' if gone + back
                         else 'Venakki tippadaniki emi ledu.') + '\nNext: /prices status'}
    if word == 'status':
        states = [r['state'] for r in price_writer.rows(db).values()]
        yours = states.count('owner')
        return {'text': f"Prices: {states.count('live')} marayi ✅, {sum(s in price_writer.OPEN for s in states)} line lo"
                        + (f', {yours} store lo meere chudandi' if yours else '') + '.\nNext: /prices'}
    if word == 'yes':
        shown = auto.get(SHOWN, {}, db) or {}
        if not shown:
            return {'text': 'Mundu table chudandi.\nNext: /prices'}
        count = price_writer.say_yes(shown, db, now)
        auto.put(SHOWN, {}, db)
        return {'text': f'{count} products ki yes ✅ Rojuki max 3 marustanu; kotha file live leni vatiki adi vachaka.\nNext: /prices status'}
    rows = price_advice.table(db, ctx.get('products_dir'))
    floor = price_advice.floor_cents(db)
    going = [r for r in rows if r['state'] in ('go', 'wait')][:SHOW]     # at most three a day: twenty are a week of work
    change = {str(r['aid']): [r['today'], r['want']] for r in going}
    message = card(rows, floor)
    if change and callable(ctx.get('send_photo')):
        with tempfile.TemporaryDirectory() as folder:
            shown = (going + [r for r in rows if r['state'] not in ('go', 'wait')])[:SHOW]
            if ctx['send_photo'](str(picture(shown, Path(folder) / 'prices.png')), caption='Prices: mee private table') is False:
                return {'text': 'Table picture vellaledu; emi marchaledu.\nNext: /prices'}
        auto.put(SHOWN, change, db)
        ctx['send_text'](message, keyboard=KEYBOARD)
        return {'handled': True}
    return {'text': message if not change else 'Table picture pampaleka poyanu; emi marchaledu.\nNext: /prices'}
