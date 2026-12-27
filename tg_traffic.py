"""CC-BIG-11 H-1: /traffic — the four free traffic switches (website live, channel, Pinterest, Search Console)
with ✅/❌ and the exact one step for each ❌ (traffic_switches.card_text). Read-only."""
from tg_menu import owner_reply

# The /menu entry is shared with /site (tg_site) so the one-page /menu stays under its 3800-character limit.
COMMANDS = [{'cmd': '/traffic', 'words': ['traffic'], 'help_en': 'The 4 traffic switches', 'help_te': '4 switches'}]


@owner_reply
def handle(text, ctx):
    word = ' '.join(str(text or '').strip().lower().split('@')[0].split())
    if word in ('/traffic week', 'traffic week'):   # S1-J-1
        from marketing import traffic_report
        return {'text': traffic_report.visitors_line(ctx.get('db_path'), ctx.get('now')) + '\nNext: /traffic'}
    if word not in ('/traffic', 'traffic', 'traffic status'):
        return None
    import traffic_switches
    lines = traffic_switches.card_text(ctx.get('db_path')).split('\n')
    open_ones = any(line.startswith('❌') for line in lines)
    last = lines[-1].removeprefix('Next:').strip()
    count = last.split(';')[0].strip() + '.' if 'ON' in last else last
    return {'text': '\n'.join([count] + lines[:-1] + ['Next: ' + ('/setup' if open_ones else '/traffic week')])}
