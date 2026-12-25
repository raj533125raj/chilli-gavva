"""system_gates.py - the finish line of the robot (owner, 25 December 2026: "finish the whole system first").

"Finished" is not a feeling here. It is 24 gates, each with a goal that can be measured. Six parts of the robot measure four gates each:
part.gates(db_path, now) -> [{'id': 'M1', 'now': '12 MB', 'ok': True}]. A part that does not exist yet, fails or leaves a gate out counts as
"not measured", never as done: the list below is fixed, so nobody can make the finish line shorter by staying silent.
"""
import importlib
import importlib.util

PARTS = (('memory_watch', 'Gnapakam (save, copy)'), ('code_watch', 'Kotha code check'), ('owner_watch', 'Mee phone (Telegram)'),
         ('brain_watch', 'AI team'), ('safety_watch', 'Aagakunda nadavadam'), ('money_watch', 'Shop, sale'))
# id, part, what is measured, goal
GATES = (
    ('M1', 'memory_watch', 'GitHub lo roju perige size', '5 MB lopu'),
    ('M2', 'memory_watch', 'Kotha save open avutunda (roju check)', 'avunu'),
    ('M3', 'memory_watch', 'GitHub bayata oka copy', '7 rojula lopu'),
    ('M4', 'memory_watch', 'Sunna nunchi robot ni malli lepadam', '30 nimushala lopu'),
    ('C1', 'code_watch', 'Kotha code check time', '15 nimushala lopu'),
    ('C2', 'code_watch', 'Check appudu robot aagina time', '10 nimushala lopu'),
    ('C3', 'code_watch', 'Robot oka round time', '4 nimushala lopu'),
    ('C4', 'code_watch', 'Adrushtam valla fail ayina tests', '14 rojulu 0'),
    ('O1', 'owner_watch', 'Commands ki sari aina answer', 'anni'),
    ('O2', 'owner_watch', 'Roju messages', '6 lopu'),
    ('O3', 'owner_watch', 'Mee message ki answer time', '10 seconds lopu'),
    ('O4', 'owner_watch', 'Meeru lekunda 30 rojulu (rehearsal)', 'pass'),
    ('B1', 'brain_watch', '84 panulu: evaru, last result', 'anni'),
    ('B2', 'brain_watch', 'Ee roju pani chesina free AI companies', '2 leda ekkuva'),
    ('B3', 'brain_watch', 'Abaddhapu matalu pattukunnavi (exam)', '100 lo 95'),
    ('B4', 'brain_watch', 'Manchi/chedu Draft sariga cheppinavi (exam)', '100 lo 90'),
    ('S1', 'safety_watch', 'Prati step ni virichi chusinappudu lechindi', 'anni'),
    ('S2', 'safety_watch', 'Fail aina runs', '7 rojulu 0'),
    ('S3', 'safety_watch', 'Keys: expiry date telusu, 21 rojulu undi', 'anni'),
    ('S4', 'safety_watch', 'GitHub aagite Mac pani cheyyadam (rehearsal)', '30 rojula lopu pass'),
    ('G1', 'money_watch', 'First sale rehearsal', '40 lo 40'),
    ('G2', 'money_watch', 'Shop, robot book madhya theda', '0'),
    ('G3', 'money_watch', 'Pack ready unte roju 2 listings', '14 rojulu'),
    ('G4', 'money_watch', 'Bayata channels rehearsal', '9 lo 9'),
)


def rows(db_path=None, now=None):
    """All 24 gates in order: {'id', 'part', 'name', 'goal', 'now', 'ok'}; ok is True, False or None (not measured)."""
    answers = {}
    for part, _name in PARTS:
        try:
            if importlib.util.find_spec(part) is None:
                continue
            for row in importlib.import_module(part).gates(db_path, now) or ():
                if row.get('ok') in (True, False):
                    answers[part, str(row['id'])] = (str(row.get('now') or '').replace('\n', ' ')[:60], row['ok'])
        except Exception as exc:                 # one broken part never hides the others
            print(f'system gate part {part} skipped: {type(exc).__name__}', flush=True)
    return [dict(id=key, part=part, name=name, goal=goal, now=answers.get((part, key), ('', None))[0], ok=answers.get((part, key), ('', None))[1])
            for key, part, name, goal in GATES]


def _line(row):
    if row['ok'] is None:
        return f"⬜ {row['name']}: inka kolavaledu (kavalsindi {row['goal']})"
    return f"{'✅' if row['ok'] else '🟡'} {row['name']}: {row['now'] or 'ok'} (kavalsindi {row['goal']})"


def text(db_path=None, now=None, part=None):
    """The answer of /system: the whole list in five lines, or one part (1-6)."""
    found = rows(db_path, now)
    if part:
        name = PARTS[part - 1][0]
        return '\n'.join([_line(r) for r in found if r['part'] == name] + [f'Next: /system {part + 1}' if part < len(PARTS) else 'Next: /system'])
    done, open_ = sum(r['ok'] is True for r in found), [r for r in found if r['ok'] is False]
    unknown = sum(r['ok'] is None for r in found)
    lines = [f'System finish line: {len(found)} lo {done} ✅ ({round(100 * done / len(found))}%).',
             f'Inka sari cheyalsinavi {len(open_)}, inka kolavalsinavi {unknown}.']
    if open_:
        lines.append('Mundu: ' + _line(open_[0])[2:])
    lines += [' · '.join(f'{number} {name.split(" (")[0]}' for number, (_part, name) in enumerate(PARTS, 1)), 'Next: /system 1']
    return '\n'.join(lines)
