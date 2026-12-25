"""tg_apps.py (V1-J-4): /apps: the offline apps, what is ready and what waits; /apps on|off for one app Draft a day (default OFF)."""
import re

COMMANDS = [{'cmd': '/apps', 'category': 'Create', 'words': ['apps', 'app status'],
             'help_en': '/apps on|off - one offline app Draft a day; the free app pages',
             'help_te': '/apps on - rojuki oka app Draft; free app pages status'}]
_SLASH = re.compile(r'^(?:/apps(?:@\w+)?(?:\s+(\S+))?|apps|app status)\s*$', re.I)


def status_text(db_path=None):
    import app_desk
    import app_pages
    import app_shop
    import gumroad_autolist as auto
    on = auto.get(app_shop.SWITCH, False, db_path) is True
    done = app_desk.app_drafts(db_path)
    left = [k for k in app_shop.ORDER if k not in done]
    lines = [f'Apps: {len(app_shop.ORDER)} ready, {len(app_pages.PAGES)} free pages website kosam ready.',
             f'Drafts: {len(done)} chesanu, inka {len(left)} unnayi. Roju oka Draft: {"ON" if on else "OFF"}.']
    if on and left:
        lines.append(f'Tarvatha: {app_shop.title(left[0])}.')
    lines.append('Next: ' + ('/list lo Draft choodandi' if done else '/apps on' if not on else 'repu choodandi, Draft vastundi'))
    return '\n'.join(lines)


def handle(text, ctx):
    match = _SLASH.match(str(text or '').strip())
    if not match:
        return None
    import app_shop
    import gumroad_autolist as auto
    db, word = ctx.get('db_path'), (match.group(1) or '').lower()
    if word in ('on', 'off'):
        auto.put(app_shop.SWITCH, word == 'on', db)
        return {'text': 'ON. Rojuki oka app Draft chestanu; mee OK lekunda emi publish avvadu.\nNext: repu /list choodandi' if word == 'on'
                else 'OFF. Kotha app Drafts aagipoyayi.\nNext: malli kavali ante /apps on'}
    return {'text': status_text(db)}
