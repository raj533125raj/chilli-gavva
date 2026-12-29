"""/salesfile: two private table files for the owner's accountant (money_accountant.py)."""
import os
import re
import tempfile

COMMANDS = []      # the menu line waits in docs/Y6-HANDOFF-today_menu.patch (today_menu.py belongs to another chat)
TEXT = re.compile(r'/salesfile(?:@\w+)?', re.I)


def handle(text, ctx):
    if not TEXT.fullmatch(' '.join(str(text or '').split())):
        return None
    import money_accountant
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    with tempfile.TemporaryDirectory(prefix='sales-file-') as folder:
        paths = money_accountant.write(folder, ctx.get('db_path'))
        if not paths:
            return {'text': 'Inka okka sale kuda ledu; file lo pettadaniki emi ledu.\nNext: /money'}
        sent = sum(bool(ctx['send_document'](path, 'Private: mee accountant ki matrame')) for path in paths)
    if sent < len(paths):
        return {'text': 'File vellaledu; malli okasari try cheyandi.\nNext: /salesfile'}
    return {'text': 'Rendu files paina unnayi: nela vaariga, prathi sale.\nShop list lo unnade undi; "not known" ante shop cheppaledu.\n'
                    'Buyer perlu levu. Tax gurinchi accountant ni adagandi.\nNext: file ni accountant ki meere pampandi'}
