"""tg_system.py: /system - how far the robot is from its finish line (system_gates.py). Read only."""
import re

COMMANDS = [{'cmd': '/system', 'category': 'Reports', 'words': ['system', 'finish line'],
             'help_en': '/system - the 24 gates of the finish line, measured by the robot; /system 1-6 for one part',
             'help_te': '/system - system entha complete ayindo robot e kolichi cheptundi; /system 1 nunchi 6 okko part'}]
_ASKED = re.compile(r'^(?:/system(?:@\w+)?(?:\s+([1-6]))?|system|finish line|system entha (?:complete )?ayindi)\s*\??$', re.I)


def handle(text, ctx):
    match = _ASKED.match(str(text or '').strip())
    if not match:
        return None
    import system_gates
    return {'text': system_gates.text(ctx.get('db_path'), ctx.get('now'), int(match.group(1)) if match.group(1) else None)}
