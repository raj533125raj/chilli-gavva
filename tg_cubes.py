"""Owner-only robot cube controls; no deletion interface."""
import os
import re
import robot_cubes

COMMANDS = [{'cmd': '/cubes', 'words': ['cubes'], 'help_en': 'Real robot teams and switches', 'help_te': 'Nijamaina teams on/off'},
            {'cmd': '/cube', 'words': ['cube'], 'help_en': 'Switch a team on/off/undo', 'help_te': 'Team on/off/undo'}]


def handle(text, ctx):
    value = str(text).strip()
    match = re.fullmatch(r'/?(cubes|cube)(?:@\w+)?(?:\s+(.*))?', value, re.I)
    if not match:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db = ctx.get('db_path')
    if match[1].lower() == 'cubes':
        for page in robot_cubes.pages(db):
            ctx['send_text'](page)
        return {'handled': True}
    args = (match[2] or '').rsplit(None, 1)
    if len(args) != 2 or args[1].lower() not in ('on', 'off', 'undo') or not value.startswith('/'):
        return {'text': 'Cube marchalante owner command pampandi.\nNext: /cube <name> off|on|undo'}
    try:
        return {'text': robot_cubes.change(args[0], args[1].lower(), owner, db)}
    except ValueError as exc:
        return {'text': str(exc)}
