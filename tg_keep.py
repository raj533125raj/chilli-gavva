"""U6-H-1: /keep - this week's one decision per product."""
import os
import re

COMMANDS = [{'cmd': '/keep', 'category': 'Sell', 'words': ['keep or stop'],
             'help_en': '/keep - weekly decision per product; /keep 12 views 40 checkouts 2; /keep line 12; /keep undo 12',
             'help_te': '/keep - prathi product: unchala, baagu cheyala, aapala; oka step matrame'}]
TEXT = re.compile(r'(?:/keep|keep or stop)(?:@\w+)?(?:\s+(?:(line|undo)\s+#?(\d{1,9})|#?(\d{1,9})\s+views\s+(\d{1,7})(?:\s+checkouts\s+(\d{1,6}))?))?', re.I)


def handle(text, ctx):
    found = TEXT.fullmatch(' '.join(str(text or '').split()))
    if not found:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import gumroad_autolist as auto
    import keep_or_stop as keep
    db, now, products = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    if found[1]:
        undo = found[1].lower() == 'undo'
        line = keep.ask_line(found[2], undo, db, now, products)
        if not line:
            return {'text': f'#{found[2]} ki idi cheyalenu (files leda live product ledu).\nNext: /keep'}
        return {'text': (f'#{found[2]}: aa line teesestanu ✅' if undo else f'#{found[2]} page modati line next run lo:\n"{line}"') +
                ('\nNext: /keep' if undo else f'\nNext: /keep undo {found[2]} (vaddu ante)')}
    if found[3]:
        aid = int(found[3])
        if aid and (auto.records(db).get(aid) or {}).get('state') != 'listed':
            return {'text': f'#{aid} live product kaadu.\nNext: /keep'}
        keep.paste(aid, found[4], int(found[5]) if found[5] else None, db, now)
        return {'text': f'#{aid}: {found[4]} visits save ayyindi ✅ Aadivaram decision lo vadatanu.\nNext: /keep'}
    rows = keep.rows(db)
    if not rows:
        return {'text': 'Modati weekly decision ee aadivaram vastundi.\nNext: /money'}
    act = [r for r in rows if r['action'] not in ('early', 'keep')]
    early, good = (sum(r['action'] == a for r in rows) for a in ('early', 'keep'))
    lines = [f'{len(rows)} products: {len(act)} ki pani undi, {early} too early, {good} ammayi (alage unchandi).']
    for row in act[:2]:
        lines.append(f"#{row['aid']} {row['title'][:30]}: {'?' if row['opened'] is None else row['opened']} visits, "
                     f"{'?' if row['checkouts'] is None else row['checkouts']} checkout, 0 sale → {keep.step(row)[0]}")
    if not act and early:
        least = min((r for r in rows if r['action'] == 'early'), key=lambda r: r['need'])
        lines.append(f"Daggaraga unnadi #{least['aid']}: inka {least['need']} real visits kavali.")
    return {'text': '\n'.join(lines) + '\nNext: ' + (keep.step(act[0])[1] if act and act[0]['action'] != 'bundle' else '/money')}
