"""/cubes: the AI firm (84 workers, brain_roster.py) and its switches (robot_cubes.py). Owner only; no deletion interface."""
import os
import re

import brain_roster
import robot_cubes

COMMANDS = [{'cmd': '/cubes', 'words': ['cubes'], 'help_en': 'The AI firm: 84 workers, who worked, who sleeps', 'help_te': 'AI firm: 84 workers, evaru pani chesaru'},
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
    db, now, rest = ctx.get('db_path'), ctx.get('now'), (match[2] or '').strip().lower()
    show = re.fullmatch(r'([1-5]|problem)(?:\s+(\d{1,2}))?|switch(?:es)?|', rest)
    if match[1].lower() == 'cubes' or show and value.startswith('/'):
        if rest in ('switches', 'switch'):
            for page in robot_cubes.pages(db):
                ctx['send_text'](page)
            return {'handled': True}
        answer, keys = (brain_roster.page(show[1], int(show[2] or 1), db, now) if show and show[1] else brain_roster.overview(db, now))
        ctx['send_text'](answer, keyboard=keys)
        return {'handled': True}
    why = re.fullmatch(r'why\s+#?(\d{1,6})', rest)
    if why:
        import brain_trace
        return {'text': brain_trace.story(why[1], db)}
    talk = re.fullmatch(r'talk\s+#?(\d{1,6})', rest)
    if talk:
        import brain_board
        rows = brain_board.talk(talk[1], db)[-3:]
        lines = [f'{a} → {b}: {text[:90]}' for _, a, b, _, _, text in rows] or ['Ee pack gurinchi matalu levu.']
        return {'text': '\n'.join([f'#{talk[1]} gurinchi:', *lines, f'Next: /cube why {talk[1]}'])}
    if rest in ('ready', 'ready on', 'ready off'):
        import brain_gate
        if rest != 'ready':
            brain_gate.switch(rest.endswith('on'), db)
        on = brain_gate.is_on(db)
        return {'text': f"AI lenappudu ready-made Drafts {'ON' if on else 'OFF'}.\nProof anni unte matrame pass; meeru /list lo aapavachu.\nNext: " + ('/list' if on else '/cube ready on')}
    if rest in ('better', 'better on', 'better off'):
        import brain_better
        if rest != 'better':
            brain_better.switch(rest.endswith('on'), db)
        count, on = brain_better.status(db), brain_better.is_on(db)
        return {'text': '\n'.join([f"Team nerchukovadam {'ON' if on else 'OFF'}.", f"Try lo: {count.get('trying', 0)}, unchinavi: {count.get('kept', 0)}, teesesinavi: {count.get('dropped', 0)}.",
                                   'Next: ' + ('/cubes' if on else '/cube better on')])}
    if rest in ('exam', 'exam on', 'exam off'):
        import brain_exam
        if rest != 'exam':
            brain_exam.switch(rest.endswith('on'), db)
        best = sorted(((k['all'][0], f'{m}: {round(k["all"][0] * 100)} / 100 ({k["all"][1]} prashnalu)') for (_, m), k in brain_exam.marks(db).items()), reverse=True)
        return {'text': '\n'.join([f"AI exam {'ON' if brain_exam.is_on(db) else 'OFF'}.", *([line for _, line in best[:3]] or ['Inka marks levu.']),
                                   'Next: ' + ('/cubes' if brain_exam.is_on(db) else '/cube exam on')])}
    args = rest.rsplit(None, 1)
    if len(args) != 2 or args[1] not in ('on', 'off', 'undo') or not value.startswith('/'):
        return {'text': 'Cube marchalante owner command pampandi.\nNext: /cube <name> off|on|undo'}
    name = args[0]
    if name in brain_roster.BY_ID and name not in {row['id'] for row in robot_cubes.roster(db)}:
        name = brain_roster.switch_of(name)
        if not name:
            return {'text': f'{brain_roster.BY_ID[args[0]][2]} okkadine aapaleru: robot ki eppudu kavali.\nNext: /cubes'}
    try:
        return {'text': robot_cubes.change(name, args[1], owner, db)}
    except ValueError as exc:
        return {'text': str(exc)}
