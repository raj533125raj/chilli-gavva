"""E-2: the rules that keep the database small: what goes, what stays for ever, undo, OFF by default."""
import contextlib
import datetime as dt
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import guardrails
import memory_small as small
import niche_topics
import tg_dbcare

NOW = dt.datetime(2027, 6, 1, 12, tzinfo=dt.timezone.utc)


def ago(days):
    return (NOW - dt.timedelta(days=days)).isoformat()


class Small(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        import workforce
        import marketing_agency
        import product_council
        for module in (workforce, marketing_agency, product_council):
            for name in ('connect', 'ensure_tables', 'init_db', '_ensure'):
                if hasattr(module, name):
                    made = getattr(module, name)(self.db)
                    if hasattr(made, 'close'):
                        made.close()
                    break
        topic = json.dumps({'topic': 'budget sheets: a monthly plan for two', 'notes': 'x' * 900, 'approval_id': 5})
        rows = [(d, kind, status) for d in (1, 29, 45, 200) for kind in ('draft', 'review') for status in ('done', 'failed')]
        self.sql('INSERT INTO tasks (ts, kind, payload, status, result, finished_ts) VALUES (?,?,?,?,?,?)',
                 [(ago(d), kind, topic, status, '{"released": true, "text": "' + 'y' * 700 + '"}', ago(d)) for d, kind, status in rows])
        self.sql('INSERT INTO tasks (ts, kind, payload, status) VALUES (?,?,?,?)', [(ago(300), 'draft', topic, 'queued')])
        self.sql('CREATE TABLE IF NOT EXISTS council_debates (id INTEGER PRIMARY KEY, approval_id, round_num, stage, verdict, reasons, conviction, top_fix, ts)')
        self.sql('INSERT INTO council_debates (approval_id, round_num, stage, verdict, reasons, conviction, top_fix, ts) VALUES (5,1,?,?,?,1,?,?)',
                 [(stage, verdict, 'r' * 400, 'f' * 10, ago(200)) for stage in ('one', 'council_summary') for verdict in ('RETRY', 'PASS', 'PASS')])
        self.sql("INSERT INTO approvals (ts, kind, title, payload, status) VALUES (?, 'public_draft', 'T', ?, 'rejected')", [(ago(900), 'p' * 5000)])

    def sql(self, text, rows=None):
        with contextlib.closing(guardrails.connect(self.db)) as conn, conn:
            return conn.executemany(text, rows) if rows is not None else conn.execute(text).fetchall()

    def everything(self):
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            names = [n for (n,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'") if n not in ('memory_undo', 'control', 'sqlite_sequence')]
            return {n: sorted(map(repr, conn.execute(f'SELECT rowid, * FROM "{n}"'))) for n in names}

    def test_off_by_default_and_the_dry_run_changes_nothing(self):
        before = self.everything()
        self.assertEqual(small.run(self.db, NOW), {})
        plan = small.plan(self.db, NOW)
        self.assertEqual(self.everything(), before)
        self.assertEqual((plan['tasks', 'removed'][0], plan['tasks', 'shorter'][0]), (4, 8))
        text = tg_dbcare.handle('/dbcare small on', {'db_path': self.db, 'now': NOW})['text']
        self.assertTrue(small.is_on(self.db))
        self.assertLessEqual(len(text.split('\n')), 5)
        self.assertEqual((text.count('Next:'), text.split('\n')[-1][:5]), (1, 'Next:'))
        self.assertEqual(self.everything(), before)

    def test_what_the_robot_still_asks_for_stays(self):
        with contextlib.closing(guardrails.connect(self.db)) as conn:
            used = set(niche_topics._history(conn, 'budget sheets'))
        small.switch(True, self.db)
        small.run(self.db, NOW)
        with contextlib.closing(guardrails.connect(self.db)) as conn:
            self.assertEqual(set(niche_topics._history(conn, 'budget sheets')), used)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks WHERE kind='draft'"), [(7,)])          # the two of 200 days ago: a later step of the same idea says it
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks WHERE status='queued' AND LENGTH(payload)>900"), [(1,)])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks WHERE LENGTH(payload)>900"), [(9,)])        # the last 30 days and the waiting one
        self.assertEqual(self.sql('SELECT LENGTH(payload) FROM approvals'), [(5000,)])
        self.assertEqual(self.sql("SELECT stage, verdict, LENGTH(reasons) FROM council_debates ORDER BY id"),
                         [('one', 'RETRY', 160), ('one', 'PASS', 160), ('council_summary', 'RETRY', 160), ('council_summary', 'PASS', 400)])
        self.assertEqual(self.sql('PRAGMA page_size'), [(small.PAGE,)])
        self.assertEqual(small.run(self.db, NOW), {})                           # a second time there is nothing to do

    def test_the_dry_run_tells_exactly_what_the_real_run_does(self):
        small.switch(True, self.db)
        plan = small.plan(self.db, NOW)
        self.assertEqual(small.run(self.db, NOW), plan)

    def test_undo_brings_the_day_back(self):
        before = self.everything()
        small.switch(True, self.db)
        found = small.run(self.db, NOW)
        self.assertNotEqual(self.everything(), before)
        self.assertEqual(small.undo('2027-06-01', self.db), sum(rows for rows, _letters in found.values()))
        self.assertEqual(self.everything(), before)
        self.assertEqual(small.undo('2027-06-01', self.db), 0)

    def test_undo_copies_go_after_two_weeks_and_new_work_is_not_overwritten(self):
        small.switch(True, self.db)
        small.run(self.db, NOW)
        self.sql("UPDATE council_debates SET reasons='new words' WHERE id=1")
        small.undo('2027-06-01', self.db)
        self.assertEqual(self.sql('SELECT reasons FROM council_debates WHERE id=1'), [('new words',)])
        small.run(self.db, NOW)
        small.run(self.db, NOW + dt.timedelta(days=15))
        self.assertEqual(self.sql("SELECT COUNT(*) FROM memory_undo WHERE day='2027-06-01'"), [(0,)])

    def test_a_long_order_becomes_the_idea_the_robot_reads(self):
        whole = '[Budget Sheets Agent] Google Sheets budget for freelancers, sold on Gumroad to global buyers. Give the product contents and 5 tags'
        short = json.loads(small.only_topic(json.dumps({'topic': whole, 'research': 'x' * 99})))
        self.assertEqual(niche_topics.split_topic(short['topic'])[:2], niche_topics.split_topic(whole)[:2])
        self.assertLess(len(short['topic']), 90)
        free = json.dumps({'topic': 'a topic without any form. Give all'})
        self.assertEqual(json.loads(small.only_topic(free))['topic'], 'a topic without any form. Give all')

    def test_no_rule_touches_what_stays_for_ever(self):
        self.assertFalse({rule[0] for rule in small.RULES} & small.NEVER)
        self.assertFalse([rule[0] for rule in small.RULES if 'sale' in rule[0] or 'listing' in rule[0]])


if __name__ == '__main__':
    unittest.main()
