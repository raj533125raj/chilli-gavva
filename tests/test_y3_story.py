"""/why N: one product from its records, with the one thing that is missing. /did: true numbers against before."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import gumroad_autolist as auto
import phone_reader
import phone_story
import tg_why

NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)


class Story(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'a.db')
        env = mock.patch.dict(os.environ, CHILLI_PRODUCTS_DIR=folder.name)
        env.start()
        self.addCleanup(env.stop)
        auto.put('enabled', True, self.db)
        import product_builder
        product_builder._record(self.db, 999, 'built', 'x')                    # makes the tables of the builder
        with guardrails.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS truth_checks (approval_id INTEGER PRIMARY KEY, verdict TEXT, score INTEGER, notified TEXT)')
            conn.execute('CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY, pack_id TEXT, store TEXT, count INTEGER, ts TEXT)')
            conn.execute('DELETE FROM product_builds')

    def draft(self, status='approved', reason='auto-approved', built='', note='', truth=''):
        aid = guardrails.request_approval('public_draft', 'Garden Planner', '{}', db_path=self.db)
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET ts='2026-12-20T05:00:00',status=?,reason=?,review='score 82/100',decided_ts=? WHERE id=?",
                         (status, reason, None if status == 'pending' else '2026-12-21T05:00:00', aid))
            if built:
                conn.execute("INSERT INTO product_builds(approval_id,status,folder,note,ts) VALUES(?,?,'x',?,'2026-12-22T05:00:00')", (aid, built, note))
            if truth:
                conn.execute('INSERT INTO truth_checks VALUES(?,?,90,NULL)', (aid, truth))
        return aid

    def told(self, aid):
        text = phone_story.product(aid, self.db, NOW)
        lines = text.split('\n')
        self.assertLessEqual(len(lines), 5, text)
        self.assertTrue(lines[-1].startswith('Next: /'), text)
        return text

    def test_every_station_names_the_one_missing_thing(self):
        self.assertIn('Migilindi: mee OK', self.told(self.draft('pending', None)))
        self.assertIn('Enduku: AI team ki idi nachaledu', self.told(self.draft('rejected', 'Low score (auto)')))
        self.assertIn('files tayaru cheyadam', self.told(self.draft()))
        self.assertIn('AI ippudu answer ivvatledu', self.told(self.draft(built='waiting_ai', note='no reply from the model')))
        self.assertIn('Page lo cheppinadi file lo ledu', self.told(self.draft(built='built', truth='needs fix')))
        ready = self.draft(built='built', truth='ready')
        self.assertIn('Migilindi: turn', self.told(ready))
        auto.put('autolist_run', {'blocks': {str(ready): 'title'}}, self.db)
        self.assertIn('Product peru sariga ledu', self.told(ready))
        auto.put('autolist_run', {}, self.db)
        auto.put('enabled', False, self.db)
        self.assertIn('Robot listing OFF', self.told(ready))
        self.assertIn('dorakaledu', self.told(4000).split('\n')[0])

    def test_for_sale_with_its_sales(self):
        aid = self.draft(built='built', truth='ready')
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-23','listed','p','https://gumroad.com/l/p','sheets','Garden Planner')", (aid,))
        said = self.told(aid)
        self.assertIn('20 Dec na Draft vachindi; 21 Dec nenu OK cheppanu (82 marks)', said)
        self.assertIn('23 Dec nunchi shop lo undi', said)
        self.assertIn('Migilindi: janam chudali', said)
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO sales(pack_id,count,ts) VALUES(?,2,'2026-12-27T20:00:00')", (str(aid),))
        self.assertIn('Sales 2', self.told(aid))
        # 20:00 UTC on the 27th is already the 28th in India: today, not yesterday
        self.assertIn('sales 2 (ninna 0)', phone_story.did(1, self.db, NOW))
        with guardrails.connect(self.db) as conn:                              # the raw Gumroad line alone is no proof: it may be refunded or a test
            conn.execute("INSERT INTO sales(pack_id,store,count,ts) VALUES(?,'Gumroad',9,'2026-12-27T20:00:00')", (str(aid),))
        self.assertIn('Sales 2', self.told(aid))
        with mock.patch('gumroad_sales.counts', return_value=[{'id': aid, 'day': '2026-12-28', 'sales': 1}]):
            self.assertIn('Sales 3', self.told(aid))

    def test_today_and_week_against_before(self):
        for day, count in (('2026-12-28', 2), ('2026-12-27', 1), ('2026-12-18', 3)):
            with auto.connect(self.db) as conn:
                conn.executemany('INSERT INTO gumroad_success VALUES(?,?)', [(day, hash((day, n)) % 9999) for n in range(count)])
        self.assertIn('shop lo pettinavi 2 (ninna 1)', phone_story.did(1, self.db, NOW))
        self.assertIn('shop lo pettinavi 3 (mundu 7 rojullo 3)', phone_story.did(7, self.db, NOW))
        for days in (1, 7):
            self.assertLessEqual(len(phone_story.did(days, self.db, NOW).split('\n')), 5)

    def test_the_words(self):
        ctx = {'db_path': self.db, 'now': NOW}
        aid = self.draft()
        for text in (f'/why {aid}', f'why {aid}?', f'pack {aid} enduku shop lo ledu', f'enduku {aid} pettaledu', f'product {aid} em ayyindi'):
            self.assertIn('Garden Planner', tg_why.handle(text, ctx)['text'], text)
        for text in ('/did', 'em chesav', 'what did you do today?'):
            self.assertTrue(tg_why.handle(text, ctx)['text'].startswith('Ee roju:'), text)
        self.assertTrue(tg_why.handle('/did week', ctx)['text'].startswith('Ee 7 rojullo'))
        self.assertIn('Ye product?', tg_why.handle('adi enduku pettaledu', ctx)['text'])
        self.assertIsNone(tg_why.handle('enduku sales levu', ctx))
        self.assertEqual(phone_reader.read('pack 57 enduku shop lo ledu'), ('ask', '/why 57'))
        import phone_ask
        phone_ask.remember('/pack', [f'#{aid}'], self.db)
        self.assertIn('Garden Planner', tg_why.handle('why is this not listed?', ctx)['text'])


if __name__ == '__main__':
    unittest.main()
