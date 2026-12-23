"""T5-F/H: /receipt (words after buying) and /refund (one refund rule, chosen by the owner)."""
import os
import re

COMMANDS = [{'cmd': '/receipt', 'category': 'Sell', 'words': ['receipt'],
             'help_en': '/receipt on|off - thank-you and how-to-open words after buying; /receipt undo N',
             'help_te': '/receipt on - konna tarvata thank-you + files ela open cheyali; /receipt undo 12'},
            {'cmd': '/refund', 'category': 'Sell', 'words': ['refund'],
             'help_en': '/refund no|14|30 - choose one refund rule for the shop',
             'help_te': '/refund - 3 choices; mee choice lekunda emi maaradu'}]
RECEIPT = re.compile(r'/?receipt(?:@\w+)?(?:\s+(?:(on|off|status)|undo\s+#?(\d{1,9})))?', re.I)
REFUND = re.compile(r'/?refund(?:@\w+)?(?:\s+(no|none|14|30|stop|status))?', re.I)


def handle(text, ctx):
    words = ' '.join(str(text or '').split())
    receipt, refund = RECEIPT.fullmatch(words), REFUND.fullmatch(words)
    if not receipt and not refund:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db, now = ctx.get('db_path'), ctx.get('now')
    if refund:
        import refund_choice
        word = {'no': 'none'}.get((refund[1] or '').lower(), (refund[1] or '').lower())
        if word == 'stop':
            refund_choice.forget(db)
            return {'text': 'Refund choice teesesanu; robot inka emi marchadu. Store lo unnadi alage untundi.\nNext: /refund'}
        if word in refund_choice.CHOICES:
            refund_choice.choose(word, db, now)
        return {'text': refund_choice.card_text(db)}
    import gumroad_autolist as auto
    import receipts
    word = (receipt[1] or '').lower()
    if receipt[2]:
        ok = receipts.undo(receipt[2], db)
        return {'text': (f'#{receipt[2]} paata words next run lo malli pedatanu ✅' if ok else f'#{receipt[2]} lo robot words levu.') + '\nNext: /receipt'}
    if word in ('on', 'off'):
        auto.put(receipts.SWITCH, word == 'on', db)
    rows = receipts.rows(db)
    live = sum(r['state'] == 'live' for r in rows.values())
    on = receipts.is_on(db)
    blocked = auto.get('receipts_blocked', '', db)
    return {'text': ('Thank-you words: ' + ('ON' if on else 'OFF') + f'; {live} products lo unnayi, rojuki max 3.'
                     + ('\nAagindi: ' + blocked if blocked else '')
                     + '\nIdi pedatanu: thank you, files ela open cheyali, help, honest rating. Mee sontha words unte marchanu.'
                     + '\nNext: ' + ('/receipt off (aapali ante)' if on else '/receipt on'))}
