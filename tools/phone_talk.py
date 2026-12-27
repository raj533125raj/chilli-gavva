#!/usr/bin/env python3
"""Y3-D-1: does the robot understand how he writes?

  python tools/phone_talk.py [--file tools/phone_sentences.txt] [--jobs N] [--show] [--json FILE] [--voice]

Each sentence is typed into the real inbox of the "normal" stand-in robot of tools/phone_answers.py. Right = the answer of the command that
stands in front of it. A sentence with "!" would change something: right = the command is named, nothing has changed. For EVERY sentence the
tables of the robot are compared before and after: a change is a wrong action, and one is too many. --voice: the same as an ear would write it.
"""
import argparse
import collections
import contextlib
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import re
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import phone_answers as pa  # noqa: E402
import phone_check  # noqa: E402

OWN = {'telegram_state', 'plugin_crashes', 'phone_ready', 'sqlite_sequence', 'message_events', 'message_sends', 'message_incidents', 'card_overflow', 'shelf_notes', 'phone_times', 'doctor_cases', 'button_log', 'promise_cycles', 'button_receipts', 'promise_alerts', 'button_timings'}   # the chat's own notes
LOST = ('ardam kaaledu', 'ai ippudu busy', 'okati tap cheyandi', 'emi dorakaledu', 'ki daggara unna')


def sentences(path):
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.startswith('#'):
            command, text = (part.strip() for part in line.split('|', 1))
            yield command, text


def state(db):
    """A fingerprint of everything that is not chat memory."""
    out = hashlib.sha256()
    with contextlib.closing(sqlite3.connect(db)) as conn:
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
            if name in OWN:
                continue
            rows = conn.execute(f'SELECT * FROM "{name}"').fetchall()
            rows = [r for r in rows if not str(r[0]).startswith(('talk_', 'telegram_', 'today', 'prices_shown', 'keep_line_from'))]          # his chat, his own card of the day, where its Sunday line came from
            if rows:                                       # an empty table that was only created is no change
                out.update(repr((name, rows)).encode())
    return out.hexdigest()


def judge(command, answer, wanted):
    said = '\n'.join(m[1] for m in answer['messages'])
    low = said.lower()
    if command == '-':
        return not answer['crash'] and bool(said.strip())
    if not said or answer['crash'] or any(word in low for word in LOST):
        return False
    if command.endswith('!'):
        return re.search(re.escape(command[:-1]) + r'\b', said) is not None
    head = command.split()[0]
    if head == '/health' and 'Doctor' in said or head == '/sales' and re.search(r'\b\d+ sales\b', said):         # the same fact from the other part
        return True
    if head in ('/money', '/traffic') and 'chusar' in low or head in ('/more', '/today') and low.startswith(('ee roju', 'mundu idi cheyandi')):
        return True
    return phone_check.same(answer, wanted, command.split()[0]) and (' ' not in command or command.split()[1] in said)


def play(job):
    home, rows = job
    out = []
    with pa.Phone('normal', home) as phone:
        for words in ('/ready', '/today'):
            phone.ask(words)
        known, clean = {}, None
        for command, text in rows:
            if command != '-' and not command.endswith('!') and command not in known:
                known[command] = phone.ask(command)
            phone.fresh()
            clean = clean or state(phone.db)
            answer = phone.go_on(text)
            out.append({'command': command, 'text': text, 'right': judge(command, answer, known.get(command)), 'changed': state(phone.db) != clean,
                        'answer': '\n'.join(m[1] for m in answer['messages'])[:400], 'seconds': answer['seconds'], 'crash': answer['crash']})
    return out


def heard(text):
    """The same sentence as an ear writes it: no digits, no signs, sounds instead of letters."""
    numbers = {'204': 'rendu vandala nalugu', '209': 'rendu vandala tommidi', '210': 'rendu vandala padi', '203': 'rendu vandala moodu', '14': 'padnalugu', '20': 'iravai', '7': 'yedu', '5': 'aidu'}
    text = re.sub(r'\d+', lambda m: numbers.get(m.group(0), m.group(0)), text.lower())
    for old, new in (('ch', 'c'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('ph', 'f'), ('w', 'v'), ('ee', 'i'), ('oo', 'u'), ('aa', 'a'), ('gumroad', 'gum road'), ('youtube', 'you tube'),
                     ('pinterest', 'pintrest'), ('website', 'web site')):
        text = text.replace(old, new)
    return re.sub(r'\bc(?=[aeiou])', 'ch', re.sub(r"[^\w\s]", ' ', text))


def run(path, jobs=0, voice=False, home=None):
    home = Path(home or Path(os.environ['HOME']) / 'phone-worlds')
    if not (home / 'ready.txt').is_file():
        pa.build(home)
    rows = [(c, heard(t) if voice else t) for c, t in sentences(path)]
    jobs = jobs or 3
    with multiprocessing.get_context('spawn').Pool(jobs) as pool:
        return [row for part in pool.map(play, [(str(home), rows[i::jobs * 2]) for i in range(jobs * 2) if rows[i::jobs * 2]], chunksize=1) for row in part]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--file', default=str(ROOT / 'tools' / 'phone_sentences.txt'))
    parser.add_argument('--jobs', type=int, default=0)
    parser.add_argument('--json', type=Path)
    parser.add_argument('--show', action='store_true')
    parser.add_argument('--voice', action='store_true')
    args = parser.parse_args(argv)
    began = time.time()
    found = run(args.file, args.jobs, args.voice)
    if args.json:
        args.json.write_text(json.dumps(found, indent=1, ensure_ascii=False))
    if args.show:
        for row in found:
            if not row['right'] or row['changed']:
                print(('CHANGED ' if row['changed'] else '') + f"{row['command']} | {row['text']} -> {row['answer'][:110]!r}")
    right, changed = sum(r['right'] for r in found), sum(r['changed'] for r in found)
    print(f'{right} of {len(found)} understood ({100 * right / len(found):.1f} of 100); wrong actions {changed}; {time.time() - began:.0f}s')
    return 0 if right >= .95 * len(found) and not changed else 1


if __name__ == '__main__':
    raise SystemExit(main())
