import ast
import datetime as dt
import glob
import importlib
import os
import re
import sqlite3
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

import brain_duty as duty
import brain_roster as roster
import brain_trace as trace
import guardrails

NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)
ROOT = Path(__file__).resolve().parents[1]
COMING = {'feedback', 'prompts', 'buyer_parent', 'buyer_books', 'buyer_phone', 'compliance', 'last_gate', 'manager', 'board'}   # built in Y4-C to Y4-H


class RosterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')
        guardrails.connect(self.db).close()

    def test_the_plan_has_84_roles_in_five_teams(self):
        self.assertEqual(len(roster.BY_ID), 84)
        for team, _name, size in roster.TEAMS:
            self.assertEqual(sum(r[1] == team for r in roster.ROLES), size)

    def test_every_worker_is_real_code_with_a_checker_from_the_plan(self):
        for row in roster.ROLES:
            if not row[3]:
                self.assertTrue(row[7] and not row[7][0][0], row[0] + ' has no code and no decision')
                continue
            module, name = row[3].rsplit('.', 1)
            if row[0] in COMING and not (ROOT / (module + '.py')).exists():
                continue
            self.assertTrue(callable(getattr(importlib.import_module(module), name)), row[3])
            self.assertIn(row[4], roster.BY_ID, row[0])
            self.assertNotEqual(row[4], row[0], 'nobody checks himself')

    def test_every_diary_proof_is_written_by_some_code(self):
        needed = {m for r in roster.ROLES for sql in r[6] for m in re.findall(r"FROM brain_trace WHERE role='(\w+)'", sql)}
        text = '\n'.join(Path(f).read_text(encoding='utf-8') for f in glob.glob(str(ROOT / '*.py')) if not f.endswith('brain_roster.py'))
        duties = {name for name, _f in duty.DUTIES}
        for name in needed - duties - COMING:
            self.assertTrue(re.search(r"(?:note|step|role)\(\s*(?:f?['\"])" + name, text), name)

    def test_empty_robot_is_honest(self):
        found = {r[0]: s for r, s in roster.look(self.db, NOW)}
        self.assertEqual(found['writer']['group'], 'problem')
        self.assertEqual(found['refunds'], {'last': None, 'group': 'reason', 'reason': 'inka sale ledu'})
        roster.measure(self.db, NOW)
        self.assertFalse(roster.gate(self.db, NOW)['ok'])
        self.assertIsNone(roster.gate(self.db, NOW + dt.timedelta(days=3)), 'an old count is not a measurement')

    def test_a_reason_ends_when_it_is_no_longer_true(self):
        conn = sqlite3.connect(self.db)
        conn.execute('CREATE TABLE gumroad_sales(sale_id TEXT, aid INTEGER, ts TEXT, day TEXT, ledger_id INTEGER, active INTEGER, notified INTEGER)')
        conn.execute("INSERT INTO gumroad_sales VALUES('x',1,'2026-12-27','2026-12-27',1,1,1)")
        conn.commit()
        self.assertEqual(roster.state(roster.BY_ID['ledger'], conn, NOW)['group'], 'problem')
        self.assertEqual(roster.state(roster.BY_ID['refunds'], conn, NOW)['reason'], 'refund ledu')
        conn.close()

    def test_owner_switch_off_is_a_reason_and_on_is_not(self):
        conn = sqlite3.connect(self.db)
        conn.execute('CREATE TABLE gumroad_success(day TEXT, aid INTEGER)')
        conn.execute("INSERT INTO gumroad_success VALUES('2026-12-01',1)")
        conn.execute('CREATE TABLE marketing_switches(cube TEXT, on_flag INTEGER, ts TEXT)')
        role = roster.BY_ID['channel']
        self.assertEqual(roster.state(role, conn, NOW)['group'], 'problem')
        conn.execute("INSERT INTO marketing_switches VALUES('telegram_channel',1,'')")
        self.assertEqual(roster.state(role, conn, NOW)['group'], 'problem')
        conn.execute('UPDATE marketing_switches SET on_flag=0')
        self.assertEqual(roster.state(role, conn, NOW)['reason'], 'meeru OFF chesaru')
        conn.close()

    def test_old_and_future_results_do_not_count(self):
        trace.note('season', True, db_path=self.db, now=NOW - dt.timedelta(days=15))
        trace.note('season', True, db_path=self.db, now=NOW + dt.timedelta(days=5))
        found = {r[0]: s for r, s in roster.look(self.db, NOW)}
        self.assertEqual(found['season']['group'], 'problem')


def png(path, noisy, size=600):
    rows = b''.join(b'\0' + (os.urandom(size) if noisy else b'\xff' * size) for _ in range(size))
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


class ViewTest(unittest.TestCase):
    setUp = RosterTest.setUp

    def ask(self, text):
        import tg_cubes
        from unittest import mock
        sent = []
        with mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': '77'}):
            answer = tg_cubes.handle(text, dict(db_path=self.db, chat_id='77', now=NOW, send_text=lambda t, keyboard=None: sent.append((t, keyboard))))
        return sent, answer

    def test_every_page_has_five_lines_and_one_next(self):
        texts = [self.ask('/cubes')[0][0][0], self.ask('/cubes problem')[0][0][0]]
        texts += [self.ask(f'/cubes {team} {n}')[0][0][0] for team in range(1, 6) for n in range(1, 13)]
        for text in texts:
            self.assertLessEqual(len(text.split('\n')), 5, text)
            self.assertEqual(text.count('Next:'), 1)
            self.assertTrue(text.split('\n')[-1].startswith('Next:'))
        self.assertTrue(all(role[2] in '\n'.join(texts) for role in roster.ROLES), 'every worker can be reached')

    def test_a_worker_is_switched_through_its_real_switch_and_undone(self):
        import cubes
        self.assertIn('qa OFF', self.ask('/cube critic off')[1]['text'])
        self.assertFalse(cubes.is_kind_enabled('review', self.db))
        self.assertIn('⏸ Debate critic', self.ask('/cubes 3 3')[0][0][0])
        self.ask('/cube critic undo')
        self.assertTrue(cubes.is_kind_enabled('review', self.db))
        self.assertIn('aapaleru', self.ask('/cube secrets off')[1]['text'])

    def test_a_stranger_gets_nothing(self):
        import tg_cubes
        self.assertIsNone(tg_cubes.handle('/cubes', dict(db_path=self.db, chat_id='78', send_text=None)))


class DutyTest(unittest.TestCase):
    setUp = RosterTest.setUp

    def test_spelling_is_repaired_and_good_words_stay(self):
        self.assertEqual(duty.fix_spelling('Teh calender for the the family. RECIEVE it'), 'The calendar for the family. RECEIVE it')
        good = 'The planner has 12 pages. Had had, that that and New York stay as they are.'
        self.assertEqual(duty.fix_spelling(good), good)
        self.assertEqual([w for w in duty.WRONG.values() if w in duty.WRONG], [])

    def test_drafts_are_cleaned_on_the_way_in(self):
        import draft_quality
        self.assertIn('separate', draft_quality.clean('PRODUCT NAME: A seperate list'))

    def test_guards_pass_their_drill_and_a_broken_guard_fails(self):
        self.assertTrue(duty.secrets()[0])
        self.assertTrue(duty.rest(now=NOW)[0])
        from unittest import mock
        with mock.patch('secret_guard.scrub_text', lambda text, **k: text):
            self.assertFalse(duty.secrets()[0])

    def test_the_fixed_news_list_is_no_result(self):
        import trend
        from unittest import mock
        conn = trend.connect(self.db)
        for source in ('github', 'rss'):
            conn.execute("INSERT INTO trend_items(day,title,source) VALUES('2026-12-28',?,?)", (trend.FALLBACK_TREND_ITEMS[0]['title'], source))
        conn.commit()
        self.assertFalse(duty.sources(self.db, NOW)[0])
        for source in ('github', 'rss'):
            conn.execute("INSERT INTO trend_items(day,title,source) VALUES('2026-12-28','Fresh ' || ?,?)", (source, source))
        conn.commit(); conn.close()
        self.assertTrue(duty.sources(self.db, NOW)[0])
        with mock.patch.object(trend, 'fetch_all_raw_trends', return_value=list(trend.FALLBACK_TREND_ITEMS)), mock.patch.object(trend, 'send_telegram_digest'):
            trend.run_trend(self.db, llm=lambda p, **k: None)
        self.assertEqual(trace._ask("SELECT ok FROM brain_trace WHERE role='trends'", (), self.db), [(0,)])

    def test_clock_sees_a_long_gap(self):
        for hours in (9, 8, 7, 6, 2, 1, 0):
            duty.beat(self.db, NOW - dt.timedelta(hours=hours))
        self.assertFalse(duty.clock(self.db, NOW)[0])
        self.assertIsNone(duty.clock(self.db, NOW + dt.timedelta(days=3)))

    def test_pictures_find_an_empty_one(self):
        root = Path(self.tmp.name) / 'p' / '1-pack'
        root.mkdir(parents=True)
        conn = sqlite3.connect(self.db)
        conn.execute('CREATE TABLE product_builds(approval_id INTEGER, folder TEXT, ts TEXT)')
        conn.execute('CREATE TABLE product_deliveries(approval_id INTEGER, status TEXT)')
        conn.execute("INSERT INTO product_builds VALUES(1,'1-pack','2026-12-27')")
        conn.execute("INSERT INTO product_deliveries VALUES(1,'ready')")
        conn.commit(); conn.close()
        for name in ('cover.png', 'thumbnail.png', 'preview-1.png', 'preview-2.png', 'preview-3.png'):
            png(root / name, True)
        self.assertTrue(duty.pictures(self.db, NOW, root.parent)[0])
        png(root / 'preview-2.png', False)
        self.assertFalse(duty.pictures(self.db, NOW, root.parent)[0])
        self.assertEqual(trace.load('pictures', self.db), {'1': ['preview-2.png']})
        (root / 'listing.md').write_text('A seperate page', encoding='utf-8')
        self.assertFalse(duty.spelling(self.db, NOW, root.parent)[0])

    def test_one_broken_duty_never_stops_the_others(self):
        from unittest import mock
        with mock.patch.object(duty, 'DUTIES', (('rest', lambda *a: 1 / 0), ('season', duty.season))):
            self.assertEqual(duty.run(self.db, NOW), {'rest': False, 'season': True})


if __name__ == '__main__':
    unittest.main()
