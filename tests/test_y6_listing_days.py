"""Y6-C: the way of a pack as one map, how long it may stand, and the gate 'two listings when a good pack waits'."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest

import gumroad_autolist as auto
import listing_days
import money_watch
import product_pipeline

NOW = dt.datetime(2027, 2, 1, 15, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


class Way(unittest.TestCase):
    def setUp(self):
        self.db = str(Path(self.enterContext(tempfile.TemporaryDirectory())) / 'robot.db')
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        product_pipeline.connect(self.db).close()
        with auto.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS product_builds (approval_id INTEGER PRIMARY KEY, status TEXT, note TEXT)')

    def pack(self, status='approved', build='', sent='', attempt=None, why=''):
        aid = auto.guardrails.request_approval('public_draft', 'Calm Budget Spreadsheet for Students', '[Budget Sheets Agent] A budget spreadsheet, sold on Gumroad as a digital download', db_path=self.db)
        with auto.connect(self.db) as conn:
            conn.execute('UPDATE approvals SET status=? WHERE id=?', (status, aid))
            if build:
                conn.execute('INSERT INTO product_builds(approval_id,status,note) VALUES(?,?,?)', (aid, build, why))
            if sent:
                columns = {r[1]: r[2] for r in conn.execute('PRAGMA table_info(product_deliveries)')}
                values = {name: 0 if kind == 'INTEGER' else '' for name, kind in columns.items()}
                values.update(approval_id=aid, status=sent, reason=why)
                conn.execute(f"INSERT INTO product_deliveries({','.join(values)}) VALUES({','.join('?' * len(values))})", tuple(values.values()))
            if attempt:
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,'2027-01-31',?,NULL,NULL,'x','x')", (aid, attempt[1], attempt[0]))
        return aid

    def state(self, *args, **more):
        aid = self.pack(*args, **more)
        return listing_days.ways(self.db)[aid][0]

    def test_every_state_is_found_and_has_words(self):
        found = {self.state('pending'), self.state('rejected'), self.state(), self.state(build='needs_fix', why='x'), self.state(sent='retry'),
                 self.state(sent='parked'), self.state(sent='waiting_ai'), self.state(build='ready', sent='ready'),
                 self.state(sent='ready', attempt=('failed', 1)), self.state(sent='ready', attempt=('failed', 2)),
                 self.state(sent='ready', attempt=('uncertain', 1)), self.state(sent='ready', attempt=('listed', 1)), self.state(sent='ready', attempt=('disabled', 1))}
        aid = self.pack(sent='ready')
        auto.put(f'retitle_needed_{aid}', True, self.db)
        found.add(listing_days.ways(self.db)[aid][0])
        auto.put(f'retitle_needed_{aid}', False, self.db)
        auto.put(f'truth_hold_{aid}', {'reasons': ['buyer word not in the pack: Adults']}, self.db)
        found.add(listing_days.ways(self.db)[aid][0])
        self.assertEqual(found, set(listing_days.MAP) - {'approval'})
        import owner_lines_check
        self.assertEqual([p for _d, _w, say in listing_days.MAP.values() for p in owner_lines_check.problems(say)], [])
        self.assertTrue(all(set(after) <= set(listing_days.MAP) for after in listing_days.STEPS.values()))

    def test_standing_still_is_counted_from_the_first_day(self):
        aid = self.pack(sent='retry', why='files broken')
        for day in range(6):
            still = listing_days.run(self.db, NOW + day * DAY)
            self.assertEqual(bool(still), day > 3)
        self.assertEqual(still, [(aid, 'repair', 5, 'files broken')])

    def test_the_gate_counts_only_days_it_knows(self):
        aid = self.pack(sent='ready')
        for day in range(16):
            now = NOW + day * DAY
            if day == 7:
                continue                                                     # the robot did not run: this day and the next are not known
            with auto.connect(self.db) as conn:
                for n in range(2 if day < 10 else 1):
                    conn.execute('INSERT INTO gumroad_success VALUES(?,?)', (auto.local_day(now), 1000 + day * 10 + n))
            listing_days.run(self.db, now)
        good, total = listing_days.measured(self.db, NOW + 15 * DAY)
        self.assertEqual((good, total), (7, 12))                             # days 1-6, 9: two listed; 10-14: one, while a pack waited; 7, 8 not known
        gate = next(g for g in money_watch.gates(self.db, NOW + 15 * DAY) if g['id'] == 'G3')
        self.assertFalse(gate['ok'])
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE listing_day_book SET ready='[]'")
        self.assertEqual(listing_days.measured(self.db, NOW + 15 * DAY), (12, 12))   # nothing waited: a quiet day is no fault
        self.assertEqual(listing_days.stock(self.db), 1)
        self.assertTrue(aid)

    def test_a_pack_with_pictures_of_another_size_costs_no_listing_day(self):
        from PIL import Image
        import shop_pictures
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / 'pack'
            pack.mkdir()
            for n, name in enumerate(('cover.png', 'preview_1.png', 'preview_2.png', 'preview_3.png')):
                Image.new('RGB', (1600, 1200), (40 + 50 * n, 90, 120)).save(pack / name)
            made = shop_pictures.picture_set(pack, 'Undated Week Planner', Path(tmp) / 'out', self.db, tmp, 1)
            self.assertEqual({Image.open(p).size for p in made['covers']}, {shop_pictures.COVER})
            self.assertEqual(len(made['covers']), 4)
            (pack / 'preview_3.png').unlink()                                  # three pictures are not enough: nothing is invented
            with self.assertRaises(ValueError):
                shop_pictures.picture_set(pack, 'Undated Week Planner', Path(tmp) / 'two', self.db, tmp, 1)


class LivePages(unittest.TestCase):
    def test_words_a_buyer_saw_on_30_december_are_caught(self):
        import listing_lint
        import listing_truth
        self.assertIn('title starts in the middle of a sentence', listing_truth.title_shape('and Small Online Shop Owners Pack Spreadsheet for Freelancers'))
        for title in ('To Do List Planner Spreadsheet', 'To-Do List Tracker Workbook'):
            self.assertNotIn('title starts in the middle of a sentence', listing_truth.title_shape(title))
        for text in ('An and small online shop owners pack spreadsheet with 2 tabs.', 'A freelancers yearly expense and receipt t spreadsheet with 5 tabs.'):
            self.assertTrue(listing_lint.garble_issues(text), text)
        for text in ('Sort the columns A to J by date.', 'Type an A and a B in column C.', 'Helpers see the To do tab.', 'Plan B planner for trips.'):
            self.assertEqual(listing_lint.garble_issues(text), [], text)



class Names(unittest.TestCase):
    def test_a_name_the_shop_step_refuses_is_known_before_the_build(self):
        import owner_lines_check
        for name in ('Seniors Prescription And Clinic Receipt Log Spreadsheet', 'Small Business Owners 2027 Holiday Sale Launch Planner'):
            why = product_pipeline.unsellable_name(f'PRODUCT NAME: {name}\nBUYER: someone')
            self.assertTrue(why, name)
            self.assertEqual(owner_lines_check.problems(why), [])
        for text in ('PRODUCT NAME: Students Homework Focus Planner\nBUYER: students', 'a draft without a name line, on sale', '', None):
            self.assertEqual(product_pipeline.unsellable_name(text), '')

    def test_a_resume_kit_is_never_sold_under_another_name(self):
        """Live on 31 December: "Project Proposal Template for Consultants" with four resumes inside (pack 170)."""
        import listing_truth
        import owner_lines_check
        title = 'Draft: [Resume Bundle Agent] {} (v1, llm)'
        why = product_pipeline.unsellable_name('PRODUCT NAME: Freelance Project Proposal Builder\nBUYER: consultants', title.format('Freelance Project Proposal Builder'))
        self.assertIn('resume', why)
        self.assertEqual(owner_lines_check.problems(why), [])
        for name in ('Entry-Level Internship Bundle', 'ATS-Friendly Application Kit', 'Nurse CV and Cover Letter Set', 'Career Change Pack', 'Social Media Content Planner'):
            self.assertEqual(product_pipeline.unsellable_name(f'PRODUCT NAME: {name}\nBUYER: someone', title.format(name)), '', name)
        self.assertEqual(product_pipeline.unsellable_name('PRODUCT NAME: Freelance Project Proposal Tracker\nBUYER: x', 'Draft: [Freelancer Trackers Agent] y'), '')
        files = ['a-proposal-builder-resume.docx', 'a-proposal-builder-cover-letter.docx', 'a-proposal-builder-job-tracker.xlsx']
        reason = 'title names something else, the files are a resume kit'
        self.assertIn(reason, listing_truth.wrong_words('Project Proposal Template for Consultants', {'files': files}))
        self.assertNotIn(reason, listing_truth.wrong_words('Remote Job Resume and Cover Letter Set', {'files': files}))
        self.assertNotIn(reason, listing_truth.wrong_words('Project Proposal Template for Consultants', {'files': ['proposal.docx']}))
        self.assertNotEqual(listing_truth.say(reason), reason)

    def test_an_approved_draft_with_a_refused_name_is_never_built(self):
        way = Way()
        self.addCleanup(way.doCleanups)
        way.setUp()
        aid = way.pack()
        with auto.connect(way.db) as conn:
            conn.execute('DROP TABLE product_builds')                   # the robot makes the full one itself
            conn.execute("UPDATE approvals SET payload='PRODUCT NAME: Small Business Owners 2027 Holiday Sale Launch Planner\nBUYER: shop owners\nA printable PDF planner' WHERE id=?", (aid,))
        with tempfile.TemporaryDirectory() as out:
            product_pipeline.run_pending(way.db, out_dir=out, day='2027-02-01', llm=lambda *a, **k: None)
            self.assertEqual([p for p in Path(out).rglob('*') if p.is_file()], [])
        with auto.connect(way.db) as conn:
            status, reason = conn.execute('SELECT status,reason FROM approvals WHERE id=?', (aid,)).fetchone()
        self.assertEqual((status, reason), ('rejected', product_pipeline.unsellable_name('PRODUCT NAME: Holiday Sale Planner')))

    def test_a_refused_listing_text_is_shown_and_is_not_stock(self):
        way = Way()
        self.addCleanup(way.doCleanups)
        way.setUp()
        aid = way.pack(build='ready', sent='ready')
        self.assertEqual(listing_days.stock(way.db), 1)
        auto._text_hold(aid, 'Title safety fail: x', way.db)
        self.assertEqual((listing_days.stock(way.db), listing_days.ways(way.db)[aid]), (0, ('words', 'Title safety fail: x')))
        auto._text_hold(aid, '', way.db)
        self.assertEqual(listing_days.stock(way.db), 1)


if __name__ == '__main__':
    unittest.main()
