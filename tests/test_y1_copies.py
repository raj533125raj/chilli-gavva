"""Path F: copies outside GitHub: on the Mac, in the owner's chat, and the key that opens them."""
import datetime as dt
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import memory_chat
import memory_watch
import state_store as store
import tg_dbcare
from scripts import db_crypt
from tests.test_y1_database_release import DAY, World
from tools import memory_copy, memory_key_check
from tools.memory_world import FakeGitHub

KEY = 'sample key only for this test'


class Base(World):
    def setUp(self):
        super().setUp()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.side = Path(temp.name)
        self.hub = FakeGitHub(self.side / 'hub', repo=self.root)
        self.client = store.GitHub('owner/repo', 'sample-token', self.hub)
        self.public = store.GitHub('owner/repo', '', self.hub, reader=True)
        self.db = str(self.side / 'live.db')
        (self.root / 'robot.py').write_text('print(1)\n')
        self.git('add', 'robot.py')
        self.git('commit', '-qm', 'code')


class Mac(Base):
    def take(self, hours=0, keep=8):
        return memory_copy.take(self.public, self.side / 'backup', keep, DAY + dt.timedelta(hours=hours))

    def test_newest_pair_from_git_and_from_the_release(self):
        self.save(mode='git')
        folder, new = self.take()
        self.assertTrue(new)
        self.assertEqual((folder / store.DATABASE).read_bytes(), b'database 1')
        self.assertEqual(self.take(1), (folder, False))                         # nothing new: nothing fetched
        for _ in range(7):
            self.save(products='same')
        folder, _new = self.take(2)
        self.assertEqual((folder / store.DATABASE).read_bytes(), b'database 8')
        self.assertEqual((folder / store.ARCHIVE).read_bytes(), b'products same')
        self.assertIn(': good', memory_copy.line(folder))
        self.save(products='same')
        later, _new = self.take(3)
        self.assertEqual((later / store.ARCHIVE).stat().st_ino, (folder / store.ARCHIVE).stat().st_ino)     # no second place on the disk

    def test_the_last_eight_stay_and_a_damaged_copy_is_noticed(self):
        for hour in range(10):
            self.save(mode='git', products='p%d' % (hour // 4))
            self.take(hour)
        here = memory_copy.copies(self.side / 'backup')
        self.assertEqual(len(here), 8)
        self.assertEqual([memory_copy.whole(p) for p in here], [''] * 8)
        (here[-1] / store.DATABASE).write_bytes(b'database X')
        self.assertIn('NOT good', memory_copy.line(here[-1]))
        folder, new = self.take(11)                                             # a damaged newest copy is fetched again
        self.assertEqual((new, memory_copy.whole(folder)), (True, ''))

    def test_a_broken_line_leaves_the_old_copies_and_no_half_one(self):
        self.save(mode='git')
        folder, _new = self.take()
        self.save(mode='git')
        for trouble in ({'break_after': 5}, {'away': True}):
            with mock.patch.multiple(self.hub, **trouble), self.assertRaises(store.StoreError):
                self.take(1)
            self.assertEqual([p.name for p in (self.side / 'backup').iterdir()], [folder.name])

    def test_the_key(self):
        live = self.side / 'plain.db'
        with sqlite3.connect(live) as conn:
            conn.execute('CREATE TABLE t (n)')
        self.save(mode='git')
        db_crypt.encrypt(str(live), str(self.database), environ={'DB_KEY': KEY, 'DB_SQUEEZE': '1'})
        self.git('commit', '-qam', 'real one')
        home = self.side / 'backup'
        self.assertIn('copy ledu', memory_key_check.check(home, lambda name: KEY)[1])
        self.take()
        good, words = memory_key_check.check(home, lambda name: KEY)
        self.assertEqual((good, 'Key correct' in words), (True, True))
        for value, part in (('another key', 'Key tappu'), ('', 'Keychain lo DB_KEY ledu')):
            good, words = memory_key_check.check(home, lambda name: value)
            self.assertEqual((good, part in words), (False, True))
            self.assertNotIn(KEY, words)


class Chat(Base):
    def setUp(self):
        super().setUp()
        self.files, self.answer = [], True
        for _ in range(8):
            self.save(products='x' * 300)
        memory_chat.switch(True, self.db)

    def send(self, day=DAY, **more):
        def telegram(path, name, caption):
            self.files.append((name, Path(path).read_bytes()))
            return self.answer(name) if callable(self.answer) else self.answer
        with mock.patch.object(memory_chat, 'PIECE', 100):
            return memory_chat.send_due(telegram, self.root, self.db, day, self.client, sleep=lambda s: None, **more)

    def test_off_until_the_owner_says_so(self):
        memory_chat.switch(False, self.db)
        self.assertEqual((self.send(), self.files), ([], []))
        self.assertIn('OFF', tg_dbcare.handle('/dbcare chat', {'db_path': self.db})['text'])
        words = tg_dbcare.handle('/dbcare chat on', {'db_path': self.db})['text']
        self.assertTrue(memory_chat.is_on(self.db))
        self.assertLessEqual(len(words.split('\n')), 5)
        self.assertEqual(words.count('Next:'), 1)

    def test_a_month_a_week_and_nothing_twice(self):
        first = self.send()
        code = sum(' code ' in part for part in first)
        self.assertEqual((len(first), code > 0), (2 + 4 + code, True))          # paper, database, four product pieces, the code
        pieces = sorted((n, d) for n, d in self.files if n.startswith(store.ARCHIVE))
        self.assertEqual(b''.join(d for _n, d in pieces), self.archive.read_bytes())
        self.assertEqual(self.send(DAY + dt.timedelta(hours=1)), [])
        self.assertEqual(self.send(DAY + dt.timedelta(days=7)), ['2027-W02 database'])
        self.assertEqual(memory_watch.gates(self.db, DAY + dt.timedelta(days=8))[0]['id'], 'M3')
        self.assertEqual(len(self.send(dt.datetime(2027, 2, 1, tzinfo=dt.timezone.utc))), 6 + code)

    def test_no_answer_goes_on_where_it_stopped(self):
        self.answer = lambda name: not (name.startswith(store.ARCHIVE) and 'part-002' in name)
        before = len(self.send())
        self.assertEqual(memory_watch.gates(self.db, DAY), [])                  # half a set is no copy
        self.answer = True
        self.assertEqual(len(self.send(DAY + dt.timedelta(minutes=30))), 3)
        names = [name for name, _data in self.files]
        names = [name for name in names if name.startswith(store.ARCHIVE)]
        self.assertEqual(sum('part-002' in name for name in names), 2)          # sent twice, never missing
        self.assertEqual(sum('part-001' in name for name in names), 1)
        self.answer = False
        week = DAY + dt.timedelta(days=7)
        for _ in range(6):
            self.send(week)
        self.assertEqual(len(self.files), before + 4 + 3)                                # three tries a day, then quiet

    def test_only_files_of_the_last_save(self):
        self.archive.write_bytes(b'newer products of this run')
        self.send()
        pieces = sorted((n, d) for n, d in self.files if n.startswith(store.ARCHIVE))
        self.assertEqual(b''.join(d for _n, d in pieces), b'products ' + b'x' * 300)
        self.database.write_bytes(b'already packed again')
        with self.assertRaises(store.StoreError):
            self.send(DAY + dt.timedelta(days=7))

    def test_time_is_limited(self):
        ticks = iter(range(0, 10000, 90))
        self.assertLess(len(self.send(clock=lambda: next(ticks))), 6)


if __name__ == '__main__':
    unittest.main()
