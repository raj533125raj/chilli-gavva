"""Path A: the database goes to the release, stays one pair with its products, and git catches every failure."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import save_check
import state_store as store
from scripts import db_crypt
from tests.test_cxfa_state_store import API

DAY = dt.datetime(2027, 1, 4, 6, tzinfo=dt.timezone.utc)       # a Monday


class World(unittest.TestCase):
    """The commands of the Save state step, on a small repository and a stand-in GitHub."""
    mode = 'release'

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.api = API()
        self.client = store.GitHub('owner/repo', 'sample-token', self.api)
        self.archive, self.database, self.told, self.saves = self.root / store.ARCHIVE, self.root / store.DATABASE, [], 0
        self.git('init', '-q')
        with open(self.root / '.git/config', 'a') as config:
            config.write('[user]\n\tname = Test\n\temail = name@example.com\n[gc]\n\tauto = 0\n[maintenance]\n\tauto = false\n')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.DEVNULL).decode().strip()

    def save(self, products=None, now=DAY, mode=None):
        self.saves += 1
        self.archive.write_bytes(b'products %s' % str(products or self.saves).encode())
        self.database.write_bytes(b'database %d' % self.saves)
        pointer = store.prepare_save(self.root, self.client)
        in_git = store.save_database(self.root, self.client, lambda text: self.told.append(text) or True, mode or self.mode, now)
        self.git('add', '-f', store.POINTER, *([store.ARCHIVE + '.parts'] if pointer['dual'] else []), *([store.DATABASE] if in_git else []))
        if not in_git:
            self.git('rm', '-q', '--cached', '--ignore-unmatch', store.DATABASE)
        self.git('commit', '-qm', f'save {self.saves}')
        return in_git

    def fresh(self):
        """A new machine: only what is committed."""
        self.archive.unlink(missing_ok=True)
        self.database.unlink(missing_ok=True)
        self.git('checkout', '-q', '-f', 'HEAD')

    def back(self):
        self.fresh()
        return store.restore_archive(self.root, self.client)

    def pair(self):
        return self.archive.read_bytes(), self.database.read_bytes()

    def lose(self, start):
        """Take the newest release file of that kind away."""
        row = [a for a in self.api.rows if a['name'].startswith(start)][-1]
        self.api.rows.remove(row)


class Release(World):
    def test_six_saves_in_both_places_then_one_copy_a_week_in_git(self):
        self.assertEqual([self.save() for _ in range(6)], [True] * 5 + [False])
        self.assertFalse(store.tracked_database(self.root))
        self.assertEqual(self.back(), 'release')
        self.assertEqual(self.pair(), (b'products 6', b'database 6'))
        week = [self.save(now=DAY + dt.timedelta(days=d)) for d in range(1, 15)]
        self.assertEqual(week.count(True), 2)                       # two new weeks began
        self.assertEqual(self.back(), 'release')
        self.assertEqual(self.pair(), (b'products 20', b'database 20'))

    def test_git_mode_writes_the_same_as_before(self):
        self.assertTrue(self.save(mode='git'))
        pointer = json.loads((self.root / store.POINTER).read_text())
        self.assertFalse({'database', 'database_saves'} & set(pointer))
        self.assertEqual([a['name'][:5] for a in self.api.rows], ['produ'])

    def test_the_way_back_to_git_is_one_word(self):
        for _ in range(8):
            self.save()
        self.assertTrue(self.save(mode='git'))
        self.assertEqual(self.back(), 'release')
        self.assertEqual(self.pair(), (b'products 9', b'database 9'))

    def test_no_answer_goes_to_git_says_it_once_and_returns(self):
        for _ in range(7):
            self.save()
        self.api.outage = True
        self.assertEqual([self.save(), self.save()], [True, True])
        self.assertEqual(len(self.told), 1)
        self.api.outage = False
        self.assertFalse(self.save())
        self.api.outage = True
        self.save()
        self.assertEqual(len(self.told), 2)                         # a new trouble is told again
        self.api.outage = False
        self.back()
        self.assertEqual(self.database.read_bytes(), b'database 11')

    def test_a_later_save_that_only_wrote_git_wins(self):
        """deploy_worker and the owner-button job commit just the database file; the pointer still names the older one."""
        for _ in range(7):
            self.save()
        self.database.write_bytes(b'newer, only in git')
        self.git('add', store.DATABASE)
        self.git('commit', '-qm', 'owner inbox state')
        self.back()
        self.assertEqual(self.pair(), (b'products 7', b'newer, only in git'))

    def test_old_file_that_git_does_not_know_never_wins(self):
        for _ in range(7):
            self.save()
        self.database.write_bytes(b'left over from last week')
        store.restore_archive(self.root, self.client)
        self.assertEqual(self.database.read_bytes(), b'database 7')

    def test_lost_or_damaged_database_brings_the_last_whole_pair(self):
        for _ in range(9):
            self.save(products='same')
        self.lose('state-')
        self.assertEqual(self.back(), 'previous paired snapshot')
        self.assertEqual(self.database.read_bytes(), b'database 8')
        last = [a for a in self.api.rows if a['name'].startswith('state-')][-1]
        self.api.data[last['id']] = b'x' * last['size']
        self.assertEqual(self.back(), 'previous paired snapshot')
        self.assertEqual(self.database.read_bytes(), b'database 7')

    def test_lost_products_never_meet_todays_database(self):
        for _ in range(9):
            self.save()
        self.lose('products-')
        self.assertEqual(self.back(), 'previous paired snapshot')
        self.assertEqual(self.pair(), (b'products 8', b'database 8'))

    def test_no_answer_changes_nothing(self):
        for _ in range(8):
            self.save()
        self.fresh()
        self.api.outage = True
        for client in (self.client, None):
            with self.assertRaises(store.StoreAway):
                store.restore_archive(self.root, client)
            self.assertFalse(self.database.exists() or self.archive.exists())

    def test_products_that_did_not_change_need_no_parts_in_an_outage(self):
        for _ in range(8):
            self.save(products='same')
        self.assertFalse(json.loads((self.root / store.POINTER).read_text())['dual'])     # parts retire although the database left git
        parts = self.git('rev-parse', 'HEAD:' + store.ARCHIVE + '.parts')
        self.api.outage = True
        self.save(products='same')
        pointer = json.loads((self.root / store.POINTER).read_text())
        self.assertEqual((pointer['mode'], pointer['dual'], pointer['release_ok']), ('release', False, False))
        self.save(products='new ones')
        self.assertNotEqual(parts, self.git('rev-parse', 'HEAD:' + store.ARCHIVE + '.parts'))
        self.assertEqual(self.back(), 'parts')
        self.assertEqual(self.pair(), (b'products new ones', b'database 10'))

    def test_not_now_is_no_proof_that_a_file_is_gone(self):
        from urllib.error import HTTPError
        for _ in range(8):
            self.save()
        self.fresh()
        for code in (401, 403, 429, 500, 503):
            def refuse(request, timeout):
                raise HTTPError(request.full_url, code, 'x', {}, None)
            with self.assertRaises(store.StoreAway):
                store.restore_archive(self.root, store.GitHub('owner/repo', 'sample-token', refuse))
            self.assertFalse(self.database.exists() or self.archive.exists())

    def test_an_older_pair_comes_back_without_its_history(self):
        for _ in range(9):
            self.save()
        tree = self.git('rev-parse', 'HEAD^{tree}')
        self.git('reset', '-q', '--hard', self.git('commit-tree', tree, '-m', 'new short history'))
        self.git('reflog', 'expire', '--expire=now', '--all')
        self.git('gc', '-q', '--prune=now')
        self.lose('products-')
        self.assertEqual(self.back(), 'previous paired snapshot')
        self.assertEqual(self.pair(), (b'products 8', b'database 8'))

    def test_retained_parts_open_after_they_left_the_newest_tree(self):
        for _ in range(8):
            self.save()
        self.git('rm', '-r', '-q', '--cached', store.ARCHIVE + '.parts')
        self.git('commit', '-qm', 'light')
        __import__('shutil').rmtree(self.root / (store.ARCHIVE + '.parts'))
        last = json.loads((self.root / store.POINTER).read_text())['last_parts']['database']['asset']
        self.api.rows = [a for a in self.api.rows if a['name'] == last]
        self.assertEqual(self.back(), 'last parts paired snapshot')
        self.assertEqual(self.pair(), (b'products 6', b'database 6'))

    def test_half_and_wrong_uploads_are_refused(self):
        self.save()
        real = self.client.download
        with mock.patch.object(self.client, 'download', lambda asset, path: (real(asset, path), Path(path).write_bytes(b'other'))):
            self.assertTrue(self.save())
        self.assertNotIn('database', json.loads((self.root / store.POINTER).read_text()))
        self.assertEqual(sum(a['name'].startswith('state-') for a in self.api.rows), 1)     # the wrong one is gone again
        self.api.incomplete = True
        self.assertTrue(self.save())
        self.assertEqual(json.loads((self.root / store.POINTER).read_text())['database_saves']['good'], 0)

    def test_broken_pointer_is_refused(self):
        for _ in range(7):
            self.save()
        for bad in ({'asset': '../x'}, {'sha256': 'A' * 64}, {'size': -1}, {'size': True}, {'asset': 'products-0.tar.gz.enc'}):
            pointer = json.loads((self.root / store.POINTER).read_text())
            with self.assertRaises(store.StoreError):
                store.validate_database(dict(pointer['database'], **bad))
        self.assertEqual(store.database_mode({'DATABASE_MODE': 'everything'}), 'git')
        self.assertEqual(store.DATABASE_MODE, 'both')               # git keeps its copy until the release has proved itself

    def test_save_check_compares_with_the_copy_of_the_release(self):
        key = {'DB_KEY': 'sample key only for this test'}
        import sqlite3
        live = self.root / 'agent_data.db'
        with sqlite3.connect(live) as conn:
            conn.execute('CREATE TABLE t (n)')
        for _ in range(7):
            self.save()
        (self.root / 'scripts').mkdir()
        (self.root / 'scripts/db_crypt.py').write_bytes(Path(db_crypt.__file__).read_bytes())
        with mock.patch.dict('os.environ', key):
            self.archive.write_bytes(b'products x')
            db_crypt.encrypt(str(live), str(self.database), environ=dict(key, DB_SQUEEZE='1'))
            store.prepare_save(self.root, self.client)
            self.assertFalse(store.save_database(self.root, self.client, mode='release', now=DAY))
            self.git('rm', '-q', '--cached', '--ignore-unmatch', store.DATABASE)
            self.git('add', store.POINTER)
            self.git('commit', '-qm', 'real database')
            self.assertFalse(save_check.db_changed(str(self.root)))
            with sqlite3.connect(live) as conn:
                conn.execute('INSERT INTO t VALUES (1)')
            self.assertTrue(save_check.db_changed(str(self.root)))
            self.database.write_bytes(b'somebody changed it')
            self.assertIn('database rows (could not compare: ValueError)', save_check.real_changes(str(self.root)))

    def test_the_reading_tools_know_the_new_place(self):
        from tools import room, saved_state_check
        for _ in range(7):
            self.save()
        answer = saved_state_check.look(self.git('rev-parse', 'HEAD'), self.root)
        self.assertEqual(answer['database'][0], None)
        self.assertIn('state-', answer['database'][1])
        day, saves, database, packs = room.history(self.root)[-1]
        self.assertEqual((saves, database is not None, packs), (7, True, 10))


if __name__ == '__main__':
    unittest.main()
