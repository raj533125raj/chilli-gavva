"""Owner's evidence-based make-next memo; no draft or publishing side effect."""
import os
import re
COMMANDS = [{'cmd': '/next', 'words': ['next'], 'help_en': 'Three next product ideas from saved evidence',
             'help_te': 'Next 3 ideas, nijamaina numbers batti'}]


def handle(text, ctx):
    if not re.fullmatch(r'/?next(?:@\w+)?', str(text).strip(), re.I):
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import make_next
    return {'text': make_next.text(ctx.get('db_path'), ctx.get('now'))}
