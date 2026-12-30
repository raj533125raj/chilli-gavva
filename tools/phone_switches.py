#!/usr/bin/env python3
"""Y3, endless list 4: can he take back every setting? Switch it, switch it back, compare the robot with the one before.

  python tools/phone_switches.py [--table docs/Y3-SWITCHES.md]
"""
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import phone_answers as pa  # noqa: E402
import phone_talk  # noqa: E402

# (what he sends, what takes it back)
PAIRS = [('/pause', '/resume'), ('/autolist off', '/autolist on'), ('/autoapprove off', '/autoapprove on'), ('/autoapprove limit 5', '/autoapprove limit 2'), ('/autoapprove 90', '/autoapprove 75'),
         ('/samples on', '/samples off'), ('/receipt on', '/receipt off'), ('/second on', '/second off'), ('/extras facts on', '/extras facts off'), ('/extras auto on', '/extras auto off'),
         ('/buyerready on', '/buyerready off'), ('/autofiles on', '/autofiles off'), ('/sitelook on', '/sitelook off'), ('/site auto on', '/site auto off'), ('/shorts daily on', '/shorts daily off'),
         ('/youtube on', '/youtube off'), ('/instagram on', '/instagram off'), ('/channel off', '/channel on'), ('/memes off', '/memes on'), ('/voice off', '/voice on'),
         ('/apps on', '/apps off'), ('/yearplanners on', '/yearplanners off'), ('/rd off', '/rd on'), ('/paper on', '/paper off'), ('/refund 14', '/refund no'), ('/newyear yes 10', '/newyear stop'),
         ('/today on', '/today off'), ('/away 5', '/away off'), ('/cube pinterest off', '/cube pinterest on'), ('/team off pinterest', '/team on pinterest'), ('/selltest auto off', '/selltest auto on'),
         ('/prices min 5', '/prices min 2'), ('/shoppage on', '/shoppage off'), ('/instant on', '/instant off')]


def values(db):
    """{(table, key): value} of everything that is a setting (tables with a key and a value)."""
    out = {}
    with sqlite3.connect(db) as conn:
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            columns = [r[1] for r in conn.execute(f'PRAGMA table_info("{name}")')]
            if len(columns) == 2 and columns[0] in ('key', 'name', 'cube', 'id') and name not in phone_talk.OWN:
                out.update({(name, str(k)): str(v) for k, v in conn.execute(f'SELECT * FROM "{name}"') if not str(k).startswith(('talk_', 'telegram_'))})
    return out


def try_all(home):
    rows = []
    with pa.Phone('normal', home) as phone:
        for there, back in PAIRS:
            phone.fresh()
            before = values(phone.db)
            one = phone.go_on(there)
            said, changed = ' / '.join(m[1] for m in one['messages']).replace('\n', ' / ')[:110], values(phone.db) != before
            two = phone.go_on(back)
            after = values(phone.db)
            left = sorted({k[1] for k in set(before) | set(after) if before.get(k) != after.get(k) and after.get(k) not in (None, 'false', 'null', '0', '', '{}', '"off"')})
            answered = ' / '.join(m[1] for m in two['messages']).replace('\n', ' / ')[:110]
            named = any(back.split()[0] in m[1].replace(there, '') for m in one['messages'])
            rows.append((there, back, said, answered, changed, left, named))
    return rows


def main(argv):
    rows = try_all(Path(os.environ['HOME']) / 'phone-worlds')
    for there, back, said, answered, changed, left, named in rows:
        print(f"{'  ' if changed else '? '}{there} | {said}\n     {back} | {answered}\n     left over: {left} | way back is named: {named}")
    if '--table' in argv:
        lines = ['# Every switch and the way back', '', 'Each one was really switched and switched back in a stand-in robot.', '', '| He sends | Takes it back | Is anything left | Does the first answer name the way back |', '|---|---|---|---|']
        lines += [f"| {a} | {b} | {', '.join(left) or 'nothing'} | {'yes' if named else 'no'} |" for a, b, _s, _t, _c, left, named in rows]
        Path(argv[argv.index('--table') + 1]).write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
