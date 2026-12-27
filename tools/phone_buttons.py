#!/usr/bin/env python3
"""Y3, endless list 3: press every button under every answer and write down what really happens.

  python tools/phone_buttons.py [--table docs/Y3-BUTTONS.md]        # the "sale" stand-in robot of tools/phone_answers.py

Flags: DEAD (no answer, or "time is over" on a fresh button), CHANGES (tables of the robot differ afterwards), UNCLEAR (it changes something
but its words do not say so).
"""
import multiprocessing
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import phone_answers as pa  # noqa: E402
import phone_talk  # noqa: E402

SAYS = re.compile(r'✅|❌|➕|\b(?:ON|OFF|OK|Approve|Reject|Yes|No|Avunu|Vaddu|percent|pettu|unchu|teeyi|cheyyi|chey|marchu|Ayyindi|Tarvata|adagoddu|Start|chusanu|/\w+ (?:on|off|yes|no|done|go|\d+))\b', re.I)
QUIET = re.compile(r'ardam kaaledu|time ayipoyindi|teliyadu|command ledu', re.I)


def labels(markup):
    """[(what he reads, what is sent, inline?)] of one keyboard, whatever its form."""
    if isinstance(markup, dict):
        return [x for key in ('inline_keyboard', 'keyboard') for x in labels(markup.get(key) or [])]
    out = []
    for row in markup if isinstance(markup, list) else []:
        for item in row if isinstance(row, (list, tuple)) else [row]:
            if isinstance(item, dict):
                if 'url' in item:                          # opens a page, nothing reaches the robot
                    continue
                out.append((item.get('text', ''), item.get('callback_data') or item.get('text', ''), 'callback_data' in item))
            elif isinstance(item, (list, tuple)):
                out.append((item[0], item[1], True))
            elif isinstance(item, str):
                out.append((item, item, False))
    return out


def press(phone, data):
    """Press an inline button in the same robot."""
    import contextlib
    import io

    import telegram_inbox as inbox
    phone.sent, phone.part = [], ''
    phone.count += 1
    noise = io.StringIO()
    with contextlib.redirect_stdout(noise), contextlib.redirect_stderr(noise):
        inbox.process_updates(pa.TOKEN, pa.CHAT, phone.db, _worker_update={'update_id': phone.count, 'callback_query': {
            'id': 'q', 'data': data, 'from': {'id': int(pa.CHAT)}, 'message': {'message_id': 1, 'chat': {'id': int(pa.CHAT)}}}})
    return [m[1] for m in phone.sent]


def play(job):
    home, commands = job
    rows, seen = [], set()
    with pa.Phone('sale', home) as phone:
        phone.ask('/ready')
        for command in commands:
            for label, data, inline in {(x[0], x[1], x[2]) for m in phone.ask(command)['messages'] for x in labels(m[2])}:
                key = re.sub(r'\d+', '#', label)
                if key in seen:
                    continue
                seen.add(key)
                again = {x[0]: x[1] for m in phone.ask(command)['messages'] for x in labels(m[2])}        # a fresh robot has fresh marks in its buttons
                before = phone_talk.state(phone.db)
                texts = press(phone, again.get(label, data)) if inline else [m[1] for m in phone.go_on(label)['messages']]
                said, changed = '\n'.join(texts), phone_talk.state(phone.db) != before
                flags = (['DEAD'] if not said.strip() or QUIET.search(said) else []) + (['CHANGES'] if changed else []) + (['UNCLEAR'] if changed and not SAYS.search(label) else [])
                rows.append((command, label, said.strip().split('\n')[0][:90], flags))
    return rows


def main(argv):
    import tg_menu
    commands = [e['cmd'] for e in tg_menu.collect_all_commands()]
    home = str(Path(os.environ['HOME']) / 'phone-worlds')
    with multiprocessing.get_context('spawn').Pool(3) as pool:
        found = [row for part in pool.map(play, [(home, commands[i::6]) for i in range(6)], chunksize=1) for row in part]
    rows, seen = [], set()
    for row in sorted(found):
        key = re.sub(r'\d+', '#', row[1])
        if key not in seen:
            seen.add(key)
            rows.append(row)
    bad = [r for r in rows if set(r[3]) & {'DEAD', 'UNCLEAR'}]
    if '--table' in argv:
        lines = ['# Every button and what it does', '', f'{len(rows)} different buttons pressed in a stand-in robot; dead or unclear: {len(bad)}.', '', '| Under | Button | What he reads after the press | |', '|---|---|---|---|']
        lines += ['| ' + ' | '.join(str(x).replace('|', '/') for x in (c, label, said, ', '.join(flags).lower())) + ' |' for c, label, said, flags in rows]
        Path(argv[argv.index('--table') + 1]).write_text('\n'.join(lines) + '\n')
    for row in bad if '--all' not in argv else rows:
        print(*row, sep=' | ')
    print(f'{len(rows)} buttons, {len(bad)} dead or unclear')


if __name__ == '__main__':
    main(sys.argv[1:])
