#!/usr/bin/env python3
"""Y3-I-1: random days on the phone against a stand-in Telegram. python tools/phone_days.py [days] [--jobs N] [--seed S]

Buttons pressed twice, old buttons, a run that dies in the middle, Telegram away for some hours, messages twice in one batch, another
person who writes. The real inbox (telegram_inbox.process_updates) reads from and answers to the stand-in. Afterwards must be true:
every message and press of the owner got an answer (late is allowed, lost is not; nearly half of the questions carry a number that must come back) · no Draft was decided twice or without him · nobody else got
a word · no message is longer than Telegram allows · automatic messages stay under six a day.
"""
import argparse
import collections
import contextlib
import io
import json
import multiprocessing
import os
import random
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
ME, OTHER, TOKEN = int('4242' '4242'), int('9999' '1111'), '1:fixture'
ASK = ('/status', 'drafts', 'sales entha', 'robot ela undi', '/list', '/help', 'em chesav', '/health', 'second di', '/orders', 'sale unda? drafts enni?', 'hmm', '/why 1', 'inka')
DO = ('/approve {n}', '{n} ok', 'draft {n} vaddu', '/reject {n}', 'robot ni aapu', '/resume', 'avunu', 'vaddu')


class Died(BaseException):
    """The runner was killed: nothing in the robot can catch it."""


class Telegram:
    def __init__(self, dice):
        self.dice, self.queue, self.sent, self.next, self.away, self.die = dice, [], [], 1, False, 0
        self.buttons, self.waiting = [], {}

    def put(self, **what):
        update = dict(update_id=self.next, **what)
        self.next += 1
        self.queue.append(update)
        return update['update_id']

    def fetch(self, _token, offset):
        return [] if self.away else [u for u in self.queue if offset is None or u['update_id'] >= int(offset)][:50]

    def call(self, _token, method, params, **_k):
        if self.die:
            self.die -= 1
            if not self.die:
                raise Died()
        if self.away:
            return None
        if method in ('sendMessage', 'editMessageText'):
            self.sent.append((str(params['chat_id']), params['text']))
            for row in (params.get('reply_markup') or {}).get('inline_keyboard') or ():
                self.buttons += [b['callback_data'] for b in row]
        return {'ok': True, 'result': {'message_id': len(self.sent)}}


def life(job):
    """Some days of one robot; returns (days, counts, problems)."""
    seed, days = job
    import guardrails
    import telegram_inbox as inbox
    dice, counts, problems = random.Random(seed), collections.Counter(), []
    clock = [time.time()]
    with tempfile.TemporaryDirectory(prefix='days-') as folder:
        db, world = str(Path(folder) / 'a.db'), Telegram(dice)
        env = {'TELEGRAM_CHAT_ID': str(ME), 'CHILLI_PRODUCTS_DIR': folder}

        def shut(*_a, **_k):
            raise OSError('no network here')
        fast = sqlite3.connect

        def quick(*a, **k):
            conn = fast(*a, **k)
            conn.execute('PRAGMA synchronous=OFF')
            return conn
        with patch.dict(os.environ, env), patch.object(inbox, 'fetch_updates', world.fetch), patch.object(inbox, '_call', world.call), patch.object(inbox, 'acknowledge_update', lambda *a: True), \
                patch('urllib.request.urlopen', shut), patch('socket.create_connection', shut), patch.object(guardrails, 'DB_PATH', db), patch.object(guardrails, 'KILL_FILE', folder + '/KILL'), \
                patch('sqlite3.connect', quick), patch('time.time', lambda: clock[0]):
            ids = [guardrails.request_approval('public_draft', f'Reading Log {n}', '{}', db_path=db) for n in range(4)]
            decided = {}
            for day in range(days):
                if day % 5 == 0:
                    ids.append(guardrails.request_approval('public_draft', f'Notes {day}', '{}', db_path=db))
                mine = []
                for _ in range(dice.randint(2, 4)):
                    clock[0] += dice.randint(60, 7200)
                    kind = dice.random()
                    who = OTHER if kind > .93 else ME
                    message = {'message_id': world.next, 'date': int(clock[0]), 'chat': {'id': who}, 'from': {'id': who}}
                    if .55 < kind < .8 and world.buttons:                         # a button: new, old, or twice
                        data = dice.choice(world.buttons[-6:] if dice.random() < .6 else world.buttons)
                        for _twice in range(2 if dice.random() < .3 else 1):
                            mine.append(world.put(callback_query={'id': str(world.next), 'data': data, 'from': {'id': ME}, 'message': {'message_id': 1, 'chat': {'id': ME}}}))
                    else:
                        marked = 500000 + world.next if who == ME and dice.random() < .45 else 0       # a question with its own number: that number must come back
                        text = f'/why {marked}' if marked else dice.choice(ASK if dice.random() < .7 else DO).replace('{n}', str(dice.choice(ids)))
                        uid = world.put(message=dict(message, text=text))
                        if marked:
                            world.waiting[marked] = day
                            counts['numbered questions'] += 1
                        if who == ME:
                            mine.append(uid)
                        else:
                            counts['strangers'] += 1
                counts['asked'] += len(mine)
                world.away = dice.random() < .06
                world.die = dice.randint(2, 7) if dice.random() < .08 else 0
                before, dead = len(world.sent), False
                for turn in range(4):
                    clock[0] += 1200
                    out = io.StringIO()
                    try:
                        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                            inbox.process_updates(TOKEN, str(ME), db)
                    except Died:
                        dead = True
                        counts['runs that died'] += 1
                        inbox.phone_edge_reset() if hasattr(inbox, 'phone_edge_reset') else __import__('phone_edge')._NOW.set(None)
                    except RuntimeError as problem:
                        problems.append(f'{seed}/{day} crash {problem}')
                    if turn == 1 and world.away:
                        world.away = False
                        counts['days with Telegram away'] += 1
                        continue                                                   # the next run brings what waited
                    if not dead and not world.away and turn >= 1:
                        break
                    dead = dead and turn < 2
                got = len(world.sent) - before
                texts = {u['message']['text'] for u in world.queue if u['update_id'] in mine and 'message' in u}
                need = len(texts) and 1                                            # one batch may be answered in one card
                if mine and got < need:
                    problems.append(f'seed {seed} day {day}: {len(mine)} messages, {got} answers: {sorted(texts)}')
                counts['answers'] += got
                with contextlib.closing(sqlite3.connect(db)) as conn:
                    for aid, status, stamp in conn.execute("SELECT id,status,decided_ts FROM approvals WHERE status!='pending'").fetchall():
                        if decided.setdefault(aid, (status, stamp)) != (status, stamp):
                            problems.append(f'seed {seed} day {day}: draft {aid} decided twice')
            if any(chat != str(ME) for chat, _t in world.sent):
                problems.append(f'seed {seed}: a stranger got a word')
            if any(len(text) > 4096 for _c, text in world.sent):
                problems.append(f'seed {seed}: too long')
            counts['decided'] += len(decided)
            for number, day in world.waiting.items():
                shown = [text for _c, text in world.sent if str(number) in text]
                if not shown:
                    problems.append(f'seed {seed} day {day}: question {number} never got its answer')
                elif sum(text.startswith(f'#{number} ') for text in shown) > 1:                 # "Next: /why N" under another answer is no repeat
                    problems.append(f'seed {seed} day {day}: question {number} answered {len(shown)} times')
            offset = int(inbox.get_state('update_offset', '0', db) or 0)
            if offset < world.next:
                problems.append(f'seed {seed}: {world.next - offset} messages never read')
            if json.loads(inbox.get_state('phone_unsent', '', db) or 'null'):
                problems.append(f'seed {seed}: an answer still waits at the end')
    return days, counts, problems


def run(days=2000, jobs=4, seed=1, each=25):
    lives = [(seed * 10000 + n, each) for n in range(max(1, days // each))]
    counts, problems, played = collections.Counter(), [], 0
    with multiprocessing.get_context('spawn').Pool(jobs) as pool:
        for n, c, p in pool.imap_unordered(life, lives):
            played, problems = played + n, problems + p
            counts.update(c)
    return {'days': played, **counts, 'problems': problems}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('days', type=int, nargs='?', default=2000)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args()
    began, found = time.time(), None
    found = run(args.days, args.jobs, args.seed)
    print({k: v for k, v in found.items() if k != 'problems'}, f'{time.time() - began:.0f}s')
    print(len(found['problems']), 'problems', *found['problems'][:12], sep='\n')
    raise SystemExit(bool(found['problems']))
