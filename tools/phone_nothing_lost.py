#!/usr/bin/env python3
"""Y3, endless list 2: is every word a part of the robot wrote on the card or behind "Inka"?   python tools/phone_nothing_lost.py [world ...]"""
import os
import re
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import phone_answers as pa  # noqa: E402
import phone_edge  # noqa: E402

MARKS = re.compile(r'[*`]')
WORD = re.compile(r'[\w/#@.:-]*\w')


def easier(text):
    """What both word lists make of it (another wording is not a lost fact)."""
    import phone_easy
    import today_words
    return today_words.easy(phone_easy.say(today_words.easy(str(text))))


def words(text):
    return {w.lower().strip('.:') for w in WORD.findall(str(text))}


def commands():
    import tg_menu
    return sorted({str(entry['cmd']) for entry in tg_menu.collect_all_commands()})


def missing(world, home):
    """[(command, words that are nowhere)]; Next lines are not counted, there is one per answer by design."""
    out = []
    with pa.Phone(world, home) as phone:
        import telegram_inbox  # noqa: F401
        for command in commands():
            phone.fresh()
            written = []
            original = phone_edge.Answer.text

            def keep(self, value, *rest, **more):
                written.append(str(value))
                return original(self, value, *rest, **more)
            with mock.patch.object(phone_edge.Answer, 'text', keep):
                got = phone.go_on(command)
            shown = '\n'.join(m[1] for m in got['messages']) + '\n' + phone_edge.waiting(phone.db)
            seen = words(shown) | words(easier(shown))
            ways = []                                      # the word lists may read a text with or without its bold marks
            for clean in (lambda text: MARKS.sub('', text), str):
                ways.append(words('\n'.join(line for text in written for line in easier(clean(text)).split('\n') if not line.startswith('Next:'))) - seen)
            lost = sorted(min(ways, key=len))
            if lost:
                out.append((command, lost))
    return out


def main(argv):
    total = 0
    for world in argv or ['normal']:
        rows = missing(world, Path(os.environ['HOME']) / 'phone-worlds')
        total += len(rows)
        for command, lost in rows:
            print(world, command, lost[:14])
    print(f'{total} answers lose a word')
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
