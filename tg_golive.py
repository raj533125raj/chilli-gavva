"""/golive: one card, one yes for everything that is ready but still OFF (golive.py)."""
import os
import re

from tg_menu import owner_reply

COMMANDS = [{'cmd': '/golive', 'category': 'Sell', 'words': ['golive', 'anni on cheyyi'],
             'help_en': '/golive - pictures and one yes for photos, website, channel, videos; /golive off undoes it; /golive doors - every outside channel; /golive rest',
             'help_te': '/golive - ready ga unnavi anni okka OK tho ON; /golive off tho malli OFF'}]
TEXT = re.compile(r'/?golive(?:@\w+)?(?:\s+(yes|no|off)((?:[\s,]+#?\d{1,2})*))?', re.I)
PRIORITY = 5


def handle(text, ctx):
    door = re.fullmatch(r'/golive(?:@\w+)?\s+doors?(?:\s+([1-9])(?:\s+(on|off))?)?', ' '.join(str(text or '').split()), re.I)
    if not door:
        return _golive(text, ctx)
    import notify                                                                # Y6-D: nine doors on ONE page, so not cut into five-line pages
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import switch_board
    if door[2]:
        (switch_board.open_door if door[2].lower() == 'on' else switch_board.close)(list(switch_board.DOORS)[int(door[1]) - 1], ctx.get('db_path'))
    return {'text': switch_board.door_text(int(door[1]), ctx.get('db_path'), ctx.get('now')) if door[1] else switch_board.card(ctx.get('db_path'), ctx.get('now'))}


@owner_reply
def _golive(text, ctx):
    import golive
    words = ' '.join(str(text or '').split())
    rest = re.fullmatch(r'/golive(?:@\w+)?\s+rest(?:\s+(on|off))?', words, re.I)      # Y6-C-3: its own yes, never part of the one yes for all: its own yes, never part of the one yes for all
    button = words == golive.BUTTON or words.lower() in ('anni on cheyyi', 'anni on')
    match = TEXT.fullmatch(words)
    if not match and not button and not rest:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    if rest:
        import shelf_rest
        if rest[1]:
            shelf_rest.switch(rest[1].lower() == 'on', ctx.get('db_path'))
        return {'text': shelf_rest.card(ctx.get('db_path'), ctx.get('now'))}
    answer = 'yes' if button else (match[1] or '').lower()
    numbers = tuple(int(n) for n in re.findall(r'\d+', match[2] or '')) if match else ()
    if any(not 1 <= n <= len(golive.PARTS) for n in numbers):
        return {'text': f'Number 1 nunchi {len(golive.PARTS)} varaku ivvandi.\nNext: /golive'}
    if answer == 'yes':
        return {'text': golive.result_text(golive.apply(ctx, True, numbers))}
    if answer == 'off':
        return {'text': golive.result_text(golive.apply(ctx, False, numbers), on=False)}
    if answer == 'no':
        if not numbers:
            return {'text': 'Edi vaddo number ivvandi. Ila: /golive no 4\nNext: /golive'}
        golive.refuse(ctx, numbers)
        return {'text': 'Sari, idi OFF lone untundi, malli adaganu: ' + ', '.join(map(str, numbers)) + '.\nNext: /golive'}
    paths = golive.pictures(ctx.get('db_path'), ctx.get('products_dir'))
    if paths and callable(ctx.get('send_media_group')):
        ctx['send_media_group'](paths, caption='Left = ippudu, right = kotha (sample packs)')
    ctx['send_text'](golive.card_text(ctx.get('db_path')), keyboard=golive.KEYBOARD)
    return {'handled': True}
