"""/away 14: the robot goes on alone, only what cannot wait is sent, one card when he is back (away_mode)."""
import re

COMMANDS = [{'cmd': '/away', 'category': 'Settings', 'words': ['away', 'bayataki veltunna'],
             'help_en': '/away 14 - away for 14 days; /away off - back again', 'help_te': '/away 14: 14 rojulu nene chusukunta; /away off: vachesaru'}]
_ASKED = re.compile(r'^(?:/away(?:@\w+)?|away|bayataki velt?h?unna)(?:\s+(\d{1,3}|off|stop))?\s*$', re.I)
_SAID = re.compile(r'^(?:nenu\s+)?(\d{1,2})\s+(?:rojulu|days)\s+(?:nenu\s+)?(?:undanu|undalenu|raanu|ranu|lenu|bayata\s+unta(?:nu)?|holiday|leave)\s*[.!]*$', re.I)
_BACK = re.compile(r'^(?:nenu\s+)?(?:vach?esanu|vach?anu|tirigi vach?anu|back)\s*[.!]*$', re.I)


def handle(text, ctx):
    said = ' '.join(str(text or '').split())
    match, days = _ASKED.match(said), _SAID.match(said)
    import away_mode
    db, now = ctx.get('db_path'), ctx.get('now')
    row = away_mode.state(db)
    if _BACK.match(said) and row or match and (match.group(1) or '').lower() in ('off', 'stop'):
        if not row:
            return {'text': 'Meeru ikkade unnaru ani telusu 🙂\nNext: /today'}
        answer = away_mode.card(db, now, ctx.get('products_dir'))
        away_mode.stop(db)
        return {'text': answer}
    number = int((match and match.group(1)) or (days and days.group(1)) or 0)
    if not number:
        if not match:
            return None
        if row:
            return {'text': 'Meeru bayata unnaru' + (f" ({row['until']} varaku)" if row.get('until') else '') + '; anni nene chusukuntunna.\nNext: /away off (vachesaka)'}
        return {'text': 'Konni rojulu undara? Enni rojulo cheppandi, ila: /away 14\nAppati varaku sale lanti pedda vishayam matrame cheptanu.\nNext: /away 14'}
    if number > away_mode.MOST:
        return {'text': f'{away_mode.MOST} rojula varaku cheppochu.\nNext: /away {away_mode.MOST}'}
    until = away_mode.start(number, db, now)
    return {'text': f'Sari, {number} rojulu ({until} varaku) anni nene chusukuntanu ✅\nRoju messages raavu. Sale, robot aagipovadam, buyer wait cheyadam: ivi matrame cheptanu.\n'
                    'Drafts, listings, repairs maamuluga nadustayi. Vachaka okka card lo anni cheptanu.\nNext: emi cheyakkarledu; mundu vasthe /away off'}
