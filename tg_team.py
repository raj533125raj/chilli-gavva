"""CXLA-1: /team — the owner's view and on/off switch of the marketing team cubes.

  /team | /team status      every cube ON/OFF and today's progress
  /team plan                today's Captain plan and results
  /team hands               this week's right-hand proposal + left-hand dry run (P4-H-1)
  /team on <cube>           switch a cube on   (/team off captain stops the whole marketing team)
  /team off <cube>          switch a cube off
  /team <cube>              what that cube does (its brief), its daily limit and switch
"""
import os
import re

COMMANDS = [{'cmd': '/team', 'category': 'Posts', 'words': ['marketing team', 'team plan'],
             'help_en': '/team - marketing team cubes; /team plan; /team on|off <cube>',
             'help_te': '/team - Marketing team cubes ON/OFF, ee roju plan; /team off pinterest'}]
PRIORITY = 2
_SLASH = re.compile(r'^/team(?:@\w+)?(?:\s+(.*))?$', re.I)


def _owner(ctx):
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not owner:
        import notify
        owner = notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id')) == str(owner)


def handle(text, ctx):
    text = str(text or '').strip()
    match = _SLASH.match(text)
    words = text.lower()
    if not match and words not in ('marketing team', 'team plan'):
        return None
    if not _owner(ctx):
        return None
    from marketing import captain, team
    db, now = ctx.get('db_path'), ctx.get('now')
    args = (match[1] or '').split() if match else (['plan'] if words == 'team plan' else [])
    if not args or args == ['status']:
        return {'text': status(db, now)}
    if args == ['plan']:
        return {'text': captain.plan_text(db, now)}
    if args == ['hands']:   # P4-H-1: this week's right-hand proposal + left-hand dry run
        from marketing import hands
        return {'text': hands.text(db)}
    if len(args) == 2 and args[0].lower() in ('on', 'off'):
        cube = team.resolve(args[1])
        if cube is None:
            return {'text': f"'{args[1][:30]}' ane cube ledu.\nNext: /team status lo names chudandi"}
        on = team.set_on(cube, args[0].lower() == 'on', db, now)
        if cube == 'captain':
            body = 'Marketing team motham ' + ('ON ✅' if on else 'OFF; kotha jobs plan cheyanu')
        else:
            body = f"{team.load_card(cube)['name']} cube {'ON ✅' if on else 'OFF'}"
        return {'text': body + f"\nNext: /team {'off' if on else 'on'} {cube} (undo)"}
    if len(args) == 1 and team.resolve(args[0]):
        card = team.load_card(team.resolve(args[0]))
        intro = next((line for line in card['brief'].splitlines()[1:] if line.strip()), '')
        return {'text': f"{card['name']} ({card['role']}) — {'ON' if team.is_on(card['id'], db) else 'OFF'}, "
                        f"max {card['daily_limit']}/day" + (f" (best channel aithe {card['max_limit']})"
                                                             if card['max_limit'] > card['daily_limit'] else '')
                        + f"\n{intro[:300]}\n"
                        f"Output: {card['output_card'][0][:120]}\nNext: /team off {card['id']} leda /team plan"}
    return {'text': 'Team commands ivi: /team, /team plan, /team on <cube>, /team off <cube>.\nNext: /team status'}


NAMES = {'captain': 'plan', 'site_seo': 'website', 'telegram_channel': 'channel', 'short_video': 'videos', 'free_sample_funnel': 'free samples',
         'community_drafts': 'answers', 'email_followers': 'emails', 'affiliate': 'partners', 'analytics': 'lekkalu'}


def status(db_path=None, now=None):
    """At most 5 lines: ON list, OFF list, today's progress, Next."""
    from marketing import captain, team
    on = [c for c in team.ORDER if team.is_on(c, db_path)]
    off = [c for c in team.ORDER if c not in on]
    say = lambda names: ', '.join(NAMES.get(name, name.replace('_', ' ')) for name in names)
    lines = ['Marketing lo pani chestunnavi: ' + (say(on) or 'emi levu')]
    if off:
        lines.append('OFF: ' + say(off))
    line = captain.evening_line(db_path, now)
    lines.append(line or 'Ee roju plan inka ledu.')
    lines.append('Next: /team plan leda /team off <cube>')
    return '\n'.join(lines)
