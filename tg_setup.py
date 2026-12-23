"""Owner's one-step setup guide, discovered by the normal plugin registry."""
import os
import re
import owner_setup

COMMANDS = [{'cmd': '/setup', 'words': ['setup'], 'help_en': 'Next one-time setup step', 'help_te': 'Next setup pani'}]
PRIORITY = 10


def handle(text, ctx):
    word = ' '.join(str(text).strip().lower().split())
    if not re.fullmatch(r'/?setup(?:@\w+)?|setup (?:done (?:bio|pins|bing|name)|skip name)|setup rss \d{1,3}', word):
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db = ctx.get('db_path')
    if word in ('setup done name', 'setup skip name'):   # S1-H-1: optional shop name, owner's own choice
        owner_setup.auto.put('setup_name_done', True, db)
    elif word.startswith('setup done '):
        key = word.rsplit(' ', 1)[1]
        row = next(r for r in owner_setup.steps(db) if r['key'] == key)
        if row['ready']:
            if key == 'bio':
                owner_setup.auto.put('setup_bio_done', True, db)
            elif key == 'bing':
                owner_setup.auto.put('setup_bing_done', True, db)
            else:
                import owner_todo
                owner_todo.mark_done('pinsrss', 'connect', db, ctx.get('now'))
    page = int(word.rsplit(' ', 1)[1]) if word.startswith('setup rss ') else 0
    return owner_setup.reply(db, page)
