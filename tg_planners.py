"""tg_planners.py (V1-N-2): /yearplanners: the year planners, what is ready and what waits; on|off for one planner Draft a day (default OFF)."""
import re

COMMANDS = [{'cmd': '/yearplanners', 'category': 'Create', 'words': ['year planners'],
             'help_en': '/yearplanners on|off - one 2027 planner Draft a day',
             'help_te': '/yearplanners on - rojuki oka 2027 planner Draft'}]
_SLASH = re.compile(r'^(?:/yearplanners(?:@\w+)?(?:\s+(\S+))?|year planners)\s*$', re.I)


def status_text(db_path=None, now=None):
    import app_desk
    import gumroad_autolist as auto
    import planner_2027_shop as shop
    on = auto.get(shop.SWITCH, False, db_path) is True
    done = app_desk.planner_drafts(db_path)
    left = [k for k in shop.in_season(auto.local_day(now)) if k not in done]
    lines = [f'Year planners: {len(shop.ALL)} ready, ippudu {len(left)} Draft cheyyochu.',
             f'Drafts: {len(done)} chesanu. Roju oka Draft: {"ON" if on else "OFF"}.']
    if on and left:
        lines.append(f'Tarvatha: {shop.title(left[0])}.')
    lines.append('Next: ' + ('/yearplanners on' if not on else '/list lo Draft choodandi' if done else 'repu choodandi, Draft vastundi'))
    return '\n'.join(lines)


def handle(text, ctx):
    match = _SLASH.match(str(text or '').strip())
    if not match:
        return None
    import gumroad_autolist as auto
    import planner_2027_shop as shop
    db, word = ctx.get('db_path'), (match.group(1) or '').lower()
    if word in ('on', 'off'):
        auto.put(shop.SWITCH, word == 'on', db)
        return {'text': 'ON. Rojuki oka planner Draft chestanu; mee OK lekunda emi publish avvadu.\nNext: repu /list choodandi' if word == 'on'
                else 'OFF. Kotha planner Drafts aagipoyayi.\nNext: malli kavali ante /yearplanners on'}
    return {'text': status_text(db)}
