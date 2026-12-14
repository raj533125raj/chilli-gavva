"""CC-BIG-9 owner commands for listing truth: /fixes (last 5 truth repairs, before -> after) and /hidden
(live products the public store page does not show, with the likely reason)."""
from tg_menu import owner_reply

# "/why N" (CTH-1 hold reason) is answered by handle() below; it is not a menu line (menu page <= 3800 chars).
COMMANDS = [
    {'cmd': '/fixes', 'words': ['fixes', 'listing fixes'],
     'help_en': 'Last listing text fixes', 'help_te': 'Fixes, /why N'},
    {'cmd': '/hidden', 'words': ['hidden', 'hidden products'],
     'help_en': 'Products hidden on the public page', 'help_te': 'Hidden'},
]


def _short(text, limit=60):
    text = ' '.join(str(text or '').split())
    return text if len(text) <= limit else text[:limit - 1].rsplit(' ', 1)[0] + '…'


def fixes_text(db_path=None):
    """Tenglish, at most 5 lines per fix: what was wrong, old title -> new title, new first line."""
    import listing_repairs
    rows = listing_repairs.last_fixes(db_path, 5)
    if not rows:
        return 'Listing fixes inka levu. Robot live listings ni files tho check chestundi.\nNext: /listed'
    blocks = []
    for row in rows:
        lines = [f"{row['day']} · product {row['product_id']}",
                 'Tappu: ' + _short('; '.join(row['reasons'][:2]) or 'text', 70)]
        if row['old_title'] != row['new_title']:
            lines.append(f"Title: {_short(row['old_title'], 45)} -> {_short(row['new_title'], 45)}")
        lines.append('Mundu: ' + _short(row['old_text']))
        lines.append('Ippudu: ' + _short(row['new_text']))
        blocks.append('\n'.join(lines[:5]))
    return '\n\n'.join(blocks) + '\nNext: /listed'


def why_text(aid, db_path=None):
    """/why N: the listing truth gate's hold reasons for Pack N (Tenglish, <= 5 lines)."""
    import gumroad_autolist as auto
    held = auto.get(f'truth_hold_{aid}', None, db_path)
    if not held:
        return f'Pack #{aid}: listing truth hold ledu.\nNext: /ready {aid}'
    lines = [f"Pack #{aid} listing aagindi ({held.get('day', '')}): text files tho match kaaledu."]
    lines += ['- ' + _short(r, 80) for r in held.get('reasons', [])[:3]]
    lines.append('Next: robot files nunchi text malli rastundi; leda /files ' + str(aid) + ' chudandi.')
    return '\n'.join(lines[:5])


@owner_reply
def handle(text, ctx):
    word = ' '.join(str(text or '').strip().lower().split())
    if word in {'/fixes', 'fixes', 'listing fixes'}:
        return {'text': fixes_text(ctx.get('db_path'))}
    import re
    match = re.fullmatch(r'/?why\s+#?(\d+)', word)
    if match:
        return {'text': why_text(int(match.group(1)), ctx.get('db_path'))}
    if word in {'/why', 'why'}:
        return {'text': 'Pack number tho pampandi: /why 31 (listing enduku aagindo chupistundi).\nNext: /ready'}
    if word in {'/hidden', 'hidden', 'hidden products'}:
        import hidden_actions   # CUG-1: two owner buttons per hidden product
        return hidden_actions.list_reply(ctx.get('db_path'))
    match = re.fullmatch(r'(store lo chupinchu|hidden unlist)\s+(\d{1,2})', word)
    if match:   # CUG-1: nothing changes without the owner's button
        import hidden_actions
        n = int(match.group(2))
        if match.group(1) == 'hidden unlist':
            return {'text': hidden_actions.unlist(n, ctx.get('db_path'), ctx.get('products_dir'))}
        return {'text': hidden_actions.show(n, ctx.get('db_path'))}
    return None
