"""Y6-D: the board of the nine doors, its five habits and the gate G4."""
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import gumroad_autolist as auto
import money_watch
import switch_board
import tg_golive
from tools import sell_doors

NOW = dt.datetime(2027, 2, 3, 7, tzinfo=dt.timezone.utc)


class Board(unittest.TestCase):
    def setUp(self):
        self.db = str(Path(self.enterContext(tempfile.TemporaryDirectory())) / 'robot.db')
        self.said = []
        self.enterContext(mock.patch.object(switch_board, '_say', lambda text, *_a: self.said.append(text)))
        self.enterContext(mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': '12345'}))
        self.ctx = {'chat_id': '12345', 'db_path': self.db, 'now': NOW}
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)

    def run_board(self, day=0, env=None):
        with mock.patch.object(switch_board, 'measure', lambda *a, **k: 0):
            return switch_board.run(self.db, NOW + dt.timedelta(days=day), env or {})

    def test_everything_is_off_and_every_page_is_short(self):
        self.run_board()
        self.assertFalse([d for d in switch_board.DOORS if switch_board.is_on(d, self.db)])
        card = tg_golive.handle('/golive doors', self.ctx)['text']
        self.assertEqual(sell_doors.lines_wrong(card, 10), [])
        self.assertEqual(len(card.splitlines()), 10)
        for n in range(1, 10):
            self.assertEqual(sell_doors.lines_wrong(tg_golive.handle(f'/golive door {n}', self.ctx)['text'], 5), [])
        self.assertIsNone(tg_golive.handle('/golive doors', dict(self.ctx, chat_id='9')))
        self.assertEqual(self.said, [])

    def test_only_whether_a_key_is_there_is_kept(self):
        env = {name: 'very-secret-value' for name in switch_board.SECRETS['pinterest']}
        self.run_board(env=env)
        self.assertNotIn('very-secret', json.dumps(switch_board.saved(self.db)))
        self.assertTrue(switch_board.is_on('pinterest', self.db))
        self.assertIn('/golive door 1 on', tg_golive.handle('/golive door 1 off', self.ctx)['text'])
        self.assertFalse(switch_board.is_on('pinterest', self.db))
        self.assertIn('✅', tg_golive.handle('/golive door 1 on', self.ctx)['text'])
        self.assertTrue(switch_board.is_on('pinterest', self.db))
        for n in range(2, 10):                                               # nothing is ready: a yes opens nothing
            tg_golive.handle(f'/golive door {n} on', self.ctx)
        self.assertEqual([d for d in switch_board.DOORS if switch_board.is_on(d, self.db)], ['pinterest'])

    def test_three_bad_days_close_a_door_and_a_yes_opens_it(self):
        import meme_channel
        meme_channel.put('channel', '@my_memes', self.db)
        self.run_board()
        for day in range(3):
            switch_board.note('memes', f'a{day}', 'fail', 'x', self.db, NOW + dt.timedelta(days=day))
            self.assertEqual(switch_board.room('memes', 3, self.db, NOW + dt.timedelta(days=day)), 0)
            closed = self.run_board(day)
        self.assertEqual(closed, ['memes'])
        self.assertFalse(meme_channel.is_on(self.db))
        self.assertEqual(self.run_board(3), [])
        self.assertEqual(len(self.said), 1)
        meme_channel.put('on', True, self.db)
        self.assertEqual(self.run_board(3), [])
        self.assertEqual(switch_board.fails('memes', self.db), 0)
        self.assertEqual(switch_board.room('memes', 3, self.db, NOW + dt.timedelta(days=3)), 1)

    def test_no_board_yet_means_the_old_limits(self):
        self.assertEqual(switch_board.room('pinterest', 5, self.db, NOW), 5)

    def test_gate_needs_all_nine(self):
        play = lambda todo: {door: [] for door in todo}
        for _run in range(9):
            switch_board.measure(self.db, NOW, play)
        gate = next(g for g in money_watch.gates(self.db, NOW) if g['id'] == 'G4')
        self.assertEqual((gate['now'], gate['ok']), ('9 / 9', True))
        switch_board.measure(self.db, NOW + dt.timedelta(days=3), lambda todo: {door: ['x'] for door in todo})
        gate = next(g for g in money_watch.gates(self.db, NOW + dt.timedelta(days=3)) if g['id'] == 'G4')
        self.assertFalse(gate['ok'])

    def test_doors_against_their_stand_ins(self):
        self.assertEqual(sell_doors.rehearse(['memes', 'instagram'], ('lost', 'key', 'again')), {'memes': [], 'instagram': []})
        self.assertEqual(sell_doors.rehearse(['partners', 'books']), {'partners': [], 'books': []})

    def test_a_dead_instagram_container_is_made_again(self):
        old = sell_doors.Service.open
        state = {'dead': 0}

        def expired(net, request, timeout=None):
            url = request if isinstance(request, str) else request.full_url
            if 'status_code' in url and url.split('/')[-1][0] != '9' and net.day <= 2:
                state['dead'] += 1
                return type('A', (__import__('io').BytesIO,), {})(json.dumps({'status_code': 'EXPIRED' if net.day == 2 else 'IN_PROGRESS'}).encode())
            return old(net, request, timeout)
        with mock.patch.object(sell_doors.Service, 'open', expired):
            faults = sell_doors.posting('instagram', 'lost')
        self.assertEqual(faults, [])
        self.assertGreater(state['dead'], 0)


if __name__ == '__main__':
    unittest.main()
