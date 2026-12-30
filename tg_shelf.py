"""U6-F-1: /shelf - the first 8 products for a stranger, and ONE question about products that say the same."""
import os
import re

OFF, KEEP = '🗑 Avi store nunchi teeyi', '✋ Anni unchu'
SHOWN = 'shelf_shown'
COMMANDS = [{'cmd': '/shelf', 'category': 'Sell', 'words': ['shelf'],
             'help_en': '/shelf - the 8 products to show first, and doubles to keep or take off',
             'help_te': 'mundu 8'}]
TEXT = re.compile(r'/?shelf(?:@\w+)?', re.I)


def handle(text, ctx):
    words = ' '.join(str(text or '').split())
    if not TEXT.fullmatch(words) and words not in (OFF, KEEP):
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import gumroad_autolist as auto
    import shelf
    db, now, products = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    if words in (OFF, KEEP):
        shown = auto.get(SHOWN, [], db) or []
        auto.put(SHOWN, [], db)
        if not shown:
            return {'text': 'Mundu list chudandi.\nNext: /shelf'}
        shelf.answer(words == OFF, shown, db)
        names = ', '.join(f'#{a}' for a in shown)
        return {'text': (f'{names} next robot runs lo teestanu (rojuki max 3) ✅ Tirigi kavali ante /relist N.' if words == OFF
                         else f'Sari, {names} untayi. Malli adaganu.') + '\nNext: /shelf'}
    everything = shelf._rows(db, products, now)           # read once: both questions below look at the same products
    rows = shelf.first(db, products, now, everything)
    if not rows:
        return {'text': 'Store lo listed products inka levu.\nNext: /autolist status'}
    lines = [f'Mundu {len(rows)}: ' + ', '.join(f"#{r['aid']} {r['title'][:22].strip()}" for r in rows)]
    grey = sum(r['picture'] is False for r in rows)
    if grey:
        lines.append(f'{grey} ki picture inka ledu; robot rojuki 3 pedutundi.')
    found = shelf.doubles(db, products, now, everything)
    if not found:
        return {'text': '\n'.join(lines) + '\nNext: Gumroad profile lo ee order pettandi'}
    keep, off = found
    auto.put(SHOWN, [r['aid'] for r in off], db)
    lines.append(f"Okate laaga unnayi: #{keep['aid']} {keep['title'][:34]} = " + ', '.join(f"#{r['aid']}" for r in off) + '.')
    lines.append(f"#{keep['aid']} unchi, migilinavi teeyala?")
    message = '\n'.join(lines) + f'\nNext: "{OFF}" leda "{KEEP}" nokkandi'
    if callable(ctx.get('send_text')):
        ctx['send_text'](message, keyboard=[[OFF], [KEEP]])
        return {'handled': True}
    return {'text': message}
