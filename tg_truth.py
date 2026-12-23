"""CC-BIG-9 owner commands for listing truth: /fixes (last 5 truth repairs, before -> after) and /hidden
(live products the public store page does not show, with the likely reason)."""
from tg_menu import owner_reply

# "/why N" (CTH-1 hold reason) is answered by handle() below; it is not a menu line (menu page <= 3800 chars).
COMMANDS = [
    {'cmd': '/fixes', 'words': ['fixes', 'listing fixes', '/why'],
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
    import gumroad_retitle
    rows = listing_repairs.last_fixes(db_path, 5)
    names = [f"{r['day']} · peru marindi: {_short(r['old_title'], 45)} -> {_short(r['new_title'], 45)}"
             for r in gumroad_retitle.rename_receipts(db_path, 3)]   # S1-C-2: undo receipt (old text kept in the DB)
    if not rows and names:
        return '\n'.join(names) + '\nPaata text save chesi undi, kavalante venakki pettochu.\nNext: /listed'
    if not rows:
        return 'Listing fixes inka levu. Robot live listings ni files tho check chestundi.\nNext: /listed'
    blocks = []
    for row in rows:
        lines = [f"{row['day']} · product {row['product_id']}",
                 _short('; '.join(__import__('listing_truth').say(r) for r in row['reasons'][:2]) or 'Tappu: text', 70)]
        if row['old_title'] != row['new_title']:
            lines.append(f"Title: {_short(row['old_title'], 45)} -> {_short(row['new_title'], 45)}")
        lines.append('Mundu: ' + _short(row['old_text']))
        lines.append('Ippudu: ' + _short(row['new_text']))
        blocks.append('\n'.join(lines[:5]))
    if names:
        blocks.append('\n'.join(names))
    return '\n\n'.join(blocks) + '\nNext: /listed'


def waiting_reply(db_path=None, now=None):
    """B11-A-1/A-2: /fixes starts with what is stuck: held packs (#N + reason, button 'Malli try N') and Gumroad
    updates still unknown after 2 days (product + exact click, button 'Fix chusanu N'). Then the last fixes."""
    import listing_repairs
    import repair_holds
    lines, keyboard = repair_holds.fixes_block(db_path)
    progress = listing_repairs.truth_progress(db_path)   # B12-E: which live listings still need a truth fix
    if progress.get('left'):
        lines.append(f"Listings truth fix: {progress['passing']}/{progress['total']} — inka ivi (robot rojuki 3 sari chestundi):")
        for item in progress['left'][:5]:
            lines.append(f"- {_short(item['name'], 45)}: {_short(__import__('listing_truth').say(item['reason']), 50)}")
        if len(progress['left']) > 5:
            lines.append(f"+{len(progress['left']) - 5} inka")
    late = listing_repairs.stuck(db_path, now)
    if late:
        lines.append('Gumroad update confirm kaaledu (2+ rojulu):')
        for item in late[:5]:
            lines.append(f"{item['n']}. {item['click']}")
            keyboard.append([f"Fix chusanu {item['n']}"])
    done = fixes_text(db_path)
    if not lines:
        return {'text': done}
    text = '\n'.join(lines) + '\n\n' + done.rsplit('\nNext:', 1)[0]
    text += ('\nNext: button nokkandi (meeru nokkakunda emi maaradu).' if keyboard
             else '\nNext: /listed chudandi (robot rojuki 3 listings sari chestundi).')
    return {'text': text, 'keyboard': keyboard}


def why_text(aid, db_path=None):
    """/why N: the listing truth gate's hold reasons for Pack N (Tenglish, <= 5 lines)."""
    import gumroad_autolist as auto
    held = auto.get(f'truth_hold_{aid}', None, db_path)
    if not held:
        return f'Pack #{aid}: listing truth hold ledu.\nNext: /ready {aid}'
    lines = [f"Pack #{aid} listing aagindi ({held.get('day', '')}): text files tho match kaaledu."]
    import listing_truth   # B11-I-1: reasons in spoken Tenglish
    lines += ['- ' + _short(listing_truth.say(r), 80) for r in held.get('reasons', [])[:3]]
    lines.append('Next: robot files nunchi text malli rastundi; leda /files ' + str(aid) + ' chudandi.')
    return '\n'.join(lines[:5])


@owner_reply
def handle(text, ctx):
    word = ' '.join(str(text or '').strip().lower().split())
    if word in {'/fixes', 'fixes', 'listing fixes'}:
        return waiting_reply(ctx.get('db_path'), ctx.get('now'))
    import re
    match = re.fullmatch(r'malli try\s+#?(\d+)', word)
    if match:   # B11-A-1: one guarded repair round for a held pack
        import repair_holds
        return {'text': repair_holds.retry(int(match.group(1)), ctx.get('db_path'), ctx.get('products_dir'),
                                           ctx.get('now'))}
    match = re.fullmatch(r'fix chusanu\s+(\d{1,2})', word)
    if match:   # B11-A-2: the owner checked the product on Gumroad
        import listing_repairs
        return {'text': listing_repairs.owner_seen(int(match.group(1)), ctx.get('db_path'), ctx.get('now'))}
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
