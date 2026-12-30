"""Path B: how long old copies stay, and a kept day comes back."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest

import state_store as store
from tests.test_y1_database_release import World
from tools import memory_back
from tools.memory_world import FakeGitHub

NOW = dt.datetime(2027, 6, 15, 12, tzinfo=dt.timezone.utc)
STORE_AWAY = store.StoreAway


def names(number):
    mark = hashlib.sha256(str(number).encode()).hexdigest()
    return f'state-{mark[:16]}.db.enc', f'products-{mark[:16]}.tar.gz.enc', mark


def history(days=400, a_day=4, new_products=3):
    """Release files of `days` days: `a_day` databases a day, new products every third day."""
    rows, products, number = [], '', 0
    for back in range(days, -1, -1):
        for turn in range(a_day):
            at = (NOW - dt.timedelta(days=back, hours=turn * -1 + a_day)).strftime('%Y-%m-%dT%H:%M:%SZ')
            number += 1
            state, archive, mark = names(number)
            if turn == 0 and back % new_products == 0:
                products = archive
                rows.append({'id': len(rows) + 1, 'name': archive, 'label': 'sha256:' + mark, 'state': 'uploaded', 'created_at': at})
            if products:
                rows.append({'id': len(rows) + 1, 'name': state, 'label': f'sha256:{mark} {products}', 'state': 'uploaded', 'created_at': at})
    return rows


class Rule(unittest.TestCase):
    def test_400_days(self):
        rows = history()
        newest = rows[-1]
        belongs = newest['label'].split()[1]
        gone = {a['name'] for a in store.removable(rows, {newest['name'], belongs}, NOW)}
        kept = [a for a in rows if a['name'] not in gone]
        states = [a for a in kept if a['name'].startswith('state-')]
        self.assertEqual(states[-30:], [a for a in rows if a['name'].startswith('state-')][-30:])
        days = {a['created_at'][:10] for a in states}
        for back in range(30):
            self.assertIn((NOW - dt.timedelta(days=back)).strftime('%Y-%m-%d'), days)
        self.assertEqual({a['created_at'][:7] for a in rows}, {a['created_at'][:7] for a in states})     # every month
        here = {a['name'] for a in kept}
        for state in states:
            self.assertIn(state['label'].split()[1], here)                                              # always a whole pair
        self.assertLess(len(kept), 100)
        self.assertGreater(len(rows), 1700)
        again = store.removable(kept, {newest['name'], belongs}, NOW)
        self.assertEqual(again, [])                                                                     # doing it twice changes nothing

    def test_strange_files_are_never_touched(self):
        rows = history(60)
        newest = rows[-1]
        odd = [{'id': 9001, 'name': 'owner-notes.txt', 'created_at': '2020-01-01T00:00:00Z'},
               {'id': 9002, 'name': 'state-XYZ.db.enc', 'created_at': '2020-01-01T00:00:00Z'},
               {'id': 9003, 'name': names(9003)[0], 'created_at': 'yesterday'}, {'id': 9004, 'name': names(9004)[0]},
               {'id': 9005, 'name': None, 'created_at': '2020-01-01T00:00:00Z'},
               {'id': 9006, 'name': 'monthly-' + names(9006)[1], 'created_at': '2020-01-01T00:00:00Z'}]
        gone = store.removable(rows + odd, {newest['name'], newest['label'].split()[1]}, NOW)
        self.assertFalse({a['id'] for a in gone} & {a['id'] for a in odd})

    def test_half_files_go_after_an_hour_and_never_count_as_a_copy(self):
        rows = history(40)
        named = {rows[-1]['name'], rows[-1]['label'].split()[1]}
        old = {'id': 9001, 'name': names('half')[0], 'state': 'starter', 'created_at': (NOW - dt.timedelta(hours=2)).isoformat()}
        fresh = {'id': 9002, 'name': names('now')[0], 'state': 'starter', 'created_at': (NOW - dt.timedelta(minutes=5)).isoformat()}
        gone = {a['id'] for a in store.removable(rows + [old, fresh], named, NOW)}
        self.assertIn(9001, gone)
        self.assertNotIn(9002, gone)

    def test_a_broken_list_removes_nothing(self):
        rows = history(40)
        for broken in (rows[:-5], [], [dict(rows[-1], state='starter')]):
            with self.assertRaises(store.StoreError):
                store.removable(broken, {rows[-1]['name']}, NOW)


class OnDisk(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.hub = FakeGitHub(Path(temp.name) / 'hub')
        (self.hub.folder / 'release.json').write_text('{}')
        for row in history(120, a_day=2):
            self.hub.write(dict(row, size=1))
            (self.hub.folder / f"files/{row['id']}.bin").write_bytes(b'x')
        self.last = self.hub.rows()[-1]
        self.pointer = {'asset': self.last['label'].split()[1], 'database': {'asset': self.last['name']}}
        self.client = store.GitHub('made/up', 'sample', self.hub)

    def test_dry_run_first(self):
        before = len(self.hub.rows())
        listed = store.prune_all(self.client, self.pointer, NOW, dry=True)
        self.assertEqual(len(self.hub.rows()), before)
        self.assertEqual(sorted(store.prune_all(self.client, self.pointer, NOW)), sorted(listed))
        self.assertEqual(len(self.hub.rows()), before - len(listed))

    def test_two_robots_at_once_and_a_line_that_breaks(self):
        wanted = len(self.hub.rows()) - len(store.prune_all(self.client, self.pointer, NOW, dry=True))
        problems = []

        def robot():
            try:
                store.prune_all(store.GitHub('made/up', 'sample', self.hub), self.pointer, NOW)
            except Exception as exc:
                problems.append(exc)
        robots = [threading.Thread(target=robot) for _ in range(2)]
        [r.start() for r in robots]
        [r.join() for r in robots]
        # While one robot removes, the other may read a list that just moved: then it must stop and remove nothing (seen 1 in about 30 plays).
        self.assertEqual([p for p in problems if not (isinstance(p, store.StoreError) and 'nothing is removed' in str(p))], [])
        store.prune_all(self.client, self.pointer, NOW)
        self.assertEqual(len(self.hub.rows()), wanted)
        self.hub.away = True
        with self.assertRaises(STORE_AWAY):
            store.prune_all(self.client, self.pointer, NOW)


class Back(World):
    def test_a_day_from_the_release_and_a_day_from_git(self):
        for _ in range(3):
            self.save(mode='git')
        for _ in range(8):
            self.save()
        today = dt.datetime.now(dt.timezone.utc)
        for age, row in enumerate(reversed([a for a in self.api.rows])):
            row['created_at'] = (today - dt.timedelta(days=age // 2)).strftime('%Y-%m-%dT%H:%M:%SZ')
        target = self.root.parent / (self.root.name + '-back')
        self.addCleanup(lambda: __import__('shutil').rmtree(target, ignore_errors=True))
        found, words = memory_back.bring_back(today.date(), target, self.client, self.root)
        self.assertEqual((found, 'release' in words), (today.date(), True))
        self.assertEqual(((target / store.ARCHIVE).read_bytes(), (target / store.DATABASE).read_bytes()), (b'products 11', b'database 11'))
        with self.assertRaisesRegex(store.StoreError, 'not empty'):
            memory_back.bring_back(today.date(), target, self.client, self.root)
        with self.assertRaisesRegex(store.StoreError, 'No save'):
            memory_back.bring_back(dt.date(2020, 1, 1), target / 'x', self.client, self.root)

    def test_from_git_alone_only_a_true_pair(self):
        for _ in range(3):
            self.save(mode='git')
        target = self.root / 'one'
        found, words = memory_back.bring_back(dt.date(2100, 1, 1), target, None, self.root)
        self.assertEqual((target / store.DATABASE).read_bytes(), b'database 3')
        self.assertEqual((target / store.ARCHIVE).read_bytes(), b'products 3')
        # A later save whose products are only in the release: parts of another save are not passed off as its products.
        pointer = json.loads((self.root / store.POINTER).read_text())
        pointer['sha256'] = '0' * 64
        (self.root / store.POINTER).write_text(json.dumps(pointer))
        self.database.write_bytes(b'database 4')
        self.git('add', store.POINTER, store.DATABASE)
        self.git('commit', '-qm', 'x')
        found, words = memory_back.bring_back(dt.date(2100, 1, 1), self.root / 'two', None, self.root)
        self.assertIn('NOT there', words)
        self.assertFalse((self.root / 'two' / store.ARCHIVE).exists())


if __name__ == '__main__':
    unittest.main()
