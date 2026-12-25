"""G-2, G-3 and I: the list of what no copy holds, the small drill inside the robot, warnings before a limit."""
import datetime as dt
from pathlib import Path
import re
import sqlite3
import unittest
from unittest import mock

import memory_watch as watch
import state_store as store
from scripts import db_crypt
from tests.test_y1_copies import Base, DAY, KEY

ROOT = Path(__file__).resolve().parents[1]
ENV = {'DB_KEY': KEY, 'DB_SQUEEZE': '1'}


class NotInTheCopy(unittest.TestCase):
    def test_every_name_of_the_workflows_is_in_the_list_and_no_other(self):
        used = {'secrets': set(), 'vars': set()}
        for path in (ROOT / '.github/workflows').glob('*.yml'):
            for kind, name in re.findall(r'\b(secrets|vars)\.([A-Z][A-Z0-9_]+)', path.read_text()):
                used[kind].add(name)
        page = (ROOT / 'docs/Y1-NOT-IN-THE-COPY.md').read_text()
        self.assertEqual(set(re.findall(r'^\| ([A-Z][A-Z0-9_]+) \|', page, re.M)), used['secrets'])
        variables = page.split('Variables (', 1)[1].split('\n\n', 1)[0]
        self.assertEqual(set(re.findall(r'\b[A-Z]+(?:_[A-Z]+)+\b', variables)), used['vars'])
        self.assertIn('GITHUB_REPO', (ROOT / 'deploy/cloudflare_alarm_worker.js').read_text())


class Checks(Base):
    def setUp(self):
        super().setUp()
        workflow = self.root / '.github/workflows/agent.yml'
        workflow.parent.mkdir(parents=True)
        workflow.write_text('on: schedule\n')
        live = self.side / 'plain.db'
        with sqlite3.connect(live) as conn:
            conn.execute('CREATE TABLE approvals (id)')
        self.save(mode='git')
        db_crypt.encrypt(str(live), str(self.database), environ=ENV)
        self.git('add', '-Af')
        self.git('commit', '-qm', 'real one')

    def run_at(self, days=0, **more):
        return watch.run(self.db, DAY + dt.timedelta(days=days), root=self.root, client=self.client, environ=more.get('environ', ENV))

    def gates(self, days=0):
        return {row['id']: row['ok'] for row in watch.gates(self.db, DAY + dt.timedelta(days=days))}

    def test_a_normal_month(self):
        self.assertEqual(self.run_at(), ['git', 'newest', 'drill', 'small', 'sizes'])
        self.assertEqual(self.gates(), {'M2': True, 'M4': True})
        self.assertEqual(self.run_at(0.1), ['git'])                              # everything else once a day or once a month
        self.assertEqual(self.run_at(1), ['git', 'newest', 'small', 'sizes'])
        self.assertEqual(self.run_at(29), ['git', 'newest', 'drill', 'small', 'sizes'])
        self.assertEqual(watch.evening_line(self.db, DAY + dt.timedelta(days=29)), '')

    def test_growth_counts_only_what_is_new(self):
        self.run_at()
        self.database.write_bytes(bytes(i * 7919 % 251 for i in range(100000)) + b'new')
        self.git('commit', '-qam', 'next')
        self.run_at(1)
        first = watch.sizes(self.db)['git_added_mb'][-1][1]
        self.assertGreater(first, 0)
        self.run_at(1.1)                                                        # the same save again: nothing more
        self.assertEqual(watch.sizes(self.db)['git_added_mb'][-1][1], first)
        self.run_at(2)
        self.assertEqual(self.gates(2)['M1'], True)

    def test_a_save_that_does_not_open_is_told_once(self):
        self.run_at(environ={'DB_KEY': 'another key'})
        self.assertEqual((self.gates()['M2'], self.gates()['M4']), (False, False))
        lines = []
        for _ in range(3):
            lines.append(watch.evening_line(self.db, DAY))
            watch.mark_reported(self.db, DAY)
        self.assertEqual([bool(line) for line in lines], [True, True, False])
        self.assertIn('open avvaledu', lines[0])
        self.assertIn('drill', lines[1])
        self.run_at(1)
        self.assertEqual(self.gates(1), {'M2': True, 'M4': True})

    def test_without_key_or_repository_nothing_is_claimed(self):
        self.assertEqual(self.run_at(environ={}), ['git', 'small', 'sizes'])
        self.assertEqual(self.gates(), {})
        self.assertEqual(watch.run(self.db, DAY, root=self.side, environ=ENV), [])

    def test_warning_only_when_a_limit_is_near(self):
        def grow(first, daily):
            for day in range(0, 15, 7):
                watch._measure(self.db, DAY + dt.timedelta(days=day), {'release_files': first + daily * day})
        at = DAY + dt.timedelta(days=14)
        grow(100, 1)
        self.assertEqual(watch.nearest_limit(self.db, at)[0], 886)
        self.assertEqual(watch.evening_line(self.db, at), '')
        grow(500, 10)
        line = watch.evening_line(self.db, at)
        self.assertIn('36 rojullo', line)
        self.assertNotIn('\n', line)
        watch.mark_reported(self.db, at)
        self.assertEqual(watch.evening_line(self.db, at + dt.timedelta(days=2)), '')
        self.assertIn('rojullo', watch.evening_line(self.db, at + dt.timedelta(days=8)))

    def test_one_broken_part_stops_no_other(self):
        with mock.patch.object(watch, 'newest_opens', side_effect=OSError), mock.patch('builtins.print') as said:
            self.assertEqual(self.run_at(), ['git', 'drill', 'small', 'sizes'])
        self.assertIn('newest skipped', said.call_args_list[0].args[0])


if __name__ == '__main__':
    unittest.main()
