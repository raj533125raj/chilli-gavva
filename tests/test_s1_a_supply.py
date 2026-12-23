"""S1-A: enough new products - ideas are spread over the days, finished packs are not lost to our own text."""
import datetime as dt
import json
import random
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import auto_approve
import checker
import claim_check
import draft_titles
import draft_writer
import guardrails
import gumroad_bundles
import listing_truth
import niche_topics
import recipe_runner
import scheduler
import seasonal_queue
import stage_gate
import supply
import title_safety
import workforce

NOW = dt.datetime(2026, 12, 23, 21, 17, tzinfo=dt.timezone.utc)
TOPIC = '[Budget Sheets Agent] Trip Spending Log spreadsheet for travelers who share costs, sold on Gumroad as a digital download'
PASS = 'score 82/100 (checklist v2) | Checker: 86/100 | CHECKER: PASS (AI 86)'


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / 'robot.db')
        workforce.connect(self.db).close()

    def draft(self, text, review=PASS, when=NOW, status='pending'):
        aid = guardrails.request_approval('public_draft', 'Draft: ' + text, text, review, self.db)
        with guardrails.connect(self.db) as conn:
            conn.execute('UPDATE approvals SET ts=?,status=?,decided_ts=? WHERE id=?',
                         (when.isoformat(), status, None if status == 'pending' else when.isoformat(), aid))
        return aid

    def topic(self, idea, niche='niche_budget_sheets', status='used'):
        with niche_topics.connect(self.db) as conn:
            conn.execute("INSERT INTO niche_topics VALUES(?,?,?,'ai','2026-12-01',NULL)", (niche, idea, status))

    def status(self, idea):
        with niche_topics.connect(self.db) as conn:
            return conn.execute('SELECT status FROM niche_topics WHERE idea=?', (idea,)).fetchone()[0]


WORDS = ('apple river stone cloud', 'metal paper garden lamp', 'ocean train pencil window', 'forest candle bridge mirror')


class PaceTests(Base):
    def test_room_counts_only_todays_drafts_that_can_still_be_approved(self):
        self.assertEqual(supply.room_today(self.db, NOW), 2)
        self.draft(WORDS[0])
        self.draft(WORDS[1], review='')                                          # not reviewed yet: can still pass
        self.draft(WORDS[2], review=PASS.replace('86/100', '40/100'))            # low score
        self.draft(WORDS[3], review=PASS.replace('PASS', 'REVISE'))              # refused by the checker
        self.draft('older ' + WORDS[3], when=NOW - dt.timedelta(days=1))         # decided on another day
        self.assertEqual(supply.good_today(self.db, NOW), 2)
        self.assertEqual(supply.room_today(self.db, NOW), 0)

    def test_an_edition_of_a_decided_draft_holds_no_place(self):
        text = ' '.join(f'word{i}' for i in range(60))
        self.draft(text, status='approved', when=NOW - dt.timedelta(days=3))
        self.draft(text + ' dark edition')
        self.assertEqual(supply.good_today(self.db, NOW), 0)

    def test_an_idea_not_needed_today_waits_for_the_next_day(self):
        for words in WORDS[:3]:
            self.draft(words)
        task = {'kind': 'research', 'payload': {'topic': TOPIC}}
        with mock.patch.object(supply, '_utc', side_effect=lambda now=None, real=supply._utc: real(now or NOW)):
            result = workforce.step_research(task, {'db_path': self.db, 'llm': lambda p: self.fail('no AI call')})
            self.assertIsNone(supply.tomorrow({'kind': 'draft', 'payload': {'topic': TOPIC, 'buffer': True}}, self.db))
            follow = result['next'][0]
            self.assertEqual((follow['kind'], follow['payload']['not_before']), ('research', '2026-12-24T00:00:00+00:00'))
            workforce.enqueue(follow['kind'], follow['payload'], 5, self.db)
            self.assertIsNone(workforce.claim_next(self.db))
            self.assertEqual(supply.waiting_ideas(self.db), 1)
        with mock.patch.object(supply, '_utc', side_effect=lambda now=None, real=supply._utc: real(now or NOW + dt.timedelta(hours=8))):
            self.assertEqual(workforce.claim_next(self.db)['payload']['topic'], TOPIC)

    def test_an_idea_with_no_ai_answer_goes_back_to_its_pool(self):
        idea = niche_topics.split_topic(TOPIC)[1]
        self.topic(idea)
        self.assertTrue(niche_topics.release(TOPIC, self.db, later=True))
        self.assertEqual(self.status(idea), 'new')
        with workforce.connect(self.db) as conn:
            for kind, res in (('research', '{}'), ('draft', '{"released": true}')):
                conn.execute("INSERT INTO tasks(kind,payload,status,result) VALUES(?,?,'done',?)", (kind, json.dumps({'topic': TOPIC}), res))
            self.assertEqual(niche_topics._history(conn, 'Budget Sheets Agent'), [])
            conn.execute("INSERT INTO tasks(kind,payload,status,result) VALUES('draft',?,'done','{}')", (json.dumps({'topic': TOPIC}),))
            self.assertEqual(niche_topics._history(conn, 'Budget Sheets Agent'), [idea])   # written later: done for good

    def test_with_room_the_idea_runs(self):
        self.topic(niche_topics.split_topic(TOPIC)[1])
        self.assertIsNone(supply.tomorrow({'kind': 'draft', 'payload': {'topic': TOPIC}}, self.db, NOW))

    def test_the_approval_limit_itself_is_unchanged(self):
        self.assertEqual(auto_approve.DEFAULT_DAILY_LIMIT, 2)
        self.assertEqual(supply.daily_limit(self.db), 2)

    def test_the_january_queue_comes_two_a_day_and_none_is_lost(self):
        with mock.patch('product_pipeline._allowed', return_value=True):
            made = [len(seasonal_queue.run(self.db, NOW + dt.timedelta(days=n))) for n in range(4)]
        self.assertEqual(made, [2, 2, 0, 0])


class NightTests(Base):
    SLOT = {'name': 'night', 'rotate': 'niche_budget_sheets, niche_freelancer_trackers, niche_adhd_planners'}

    def run_night(self, short, found, off=()):
        calls = []

        def run(path, db_path=None, dry_run=False, llm=None, pick=None):
            name = Path(path).stem
            calls.append((name, pick))
            return {'enqueued': [{'id': 1}] * min(found.get(name, 0), pick or 3)}
        with mock.patch.object(supply, 'tonight', return_value=6 if short else None), mock.patch.object(recipe_runner, 'run_recipe', run), \
                mock.patch('tg_settings.is_niche_enabled', lambda name, ctx_or_db=None: name not in off):
            result = scheduler.run_slot(self.SLOT, db_path=self.db, today=dt.date(2026, 12, 21))   # Monday: first niche
        return calls, result

    def test_a_full_shelf_keeps_the_usual_three(self):
        self.assertEqual(self.run_night(False, {})[0], [('niche_budget_sheets', None)])

    def test_a_short_shelf_tops_up_from_the_next_niche(self):
        calls, result = self.run_night(True, {'niche_budget_sheets': 2, 'niche_freelancer_trackers': 6})
        self.assertEqual(calls, [('niche_budget_sheets', 6), ('niche_freelancer_trackers', 4)])
        self.assertEqual(len(result['enqueued']), 6)

    def test_the_night_starts_only_what_the_queue_lacks(self):
        with mock.patch.object(supply, 'short', return_value=True):
            self.assertEqual(supply.tonight(self.db), 6)
            for _ in range(4):
                workforce.enqueue('research', {'topic': TOPIC}, 5, self.db)
            self.assertEqual(supply.tonight(self.db), 2)
        with mock.patch.object(supply, 'short', return_value=False):
            self.assertIsNone(supply.tonight(self.db))

    def test_a_niche_the_owner_switched_off_is_never_used(self):
        calls, _ = self.run_night(True, {'niche_adhd_planners': 6}, off=('niche_freelancer_trackers',))
        self.assertEqual([name for name, _pick in calls], ['niche_budget_sheets', 'niche_adhd_planners'])


class DraftTests(Base):
    def test_a_draft_without_any_review_gets_one(self):
        aid = self.draft(WORDS[0], review=None)
        self.draft(WORDS[1])
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, NOW), [aid])
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, NOW), [])      # one waiting review is enough

    def test_reviews_run_before_new_drafts_and_research(self):
        for kind in ('research', 'draft', 'review'):
            workforce.enqueue(kind, {'topic': 'x'}, workforce.FOLLOW_PRIORITY.get(kind, 5), self.db)
        self.assertEqual([workforce.claim_next(self.db)['kind'] for _ in range(3)], ['review', 'draft', 'research'])

    def test_a_failed_rewrite_keeps_the_score(self):
        aid = self.draft('PRODUCT NAME: Travelers Trip Spending Log Spreadsheet')
        workforce.step_rewrite({'payload': {'approval_id': aid, 'topic': 'trip'}},
                               {'db_path': self.db, 'llm': lambda p, size=None: 'no product here'})
        saved = guardrails.get_approval(aid, self.db)
        self.assertIn('original kept', saved['review'])
        self.assertEqual(auto_approve.get_draft_score(saved, self.db), 86)

    def test_known_builder_facts_are_added_but_never_over_existing_ones(self):
        text = 'PRODUCT NAME: X\nFORMAT: sheets\n'
        done = draft_writer.add_known_lines(text, 'sheets')
        for line in ('ORIENTATION: Landscape', 'LICENSE: Personal use only', 'DELIVERY: Instant download'):
            self.assertIn(line, done)
        self.assertTrue(done.rstrip().endswith('FORMAT: sheets'))
        self.assertEqual(draft_writer.add_known_lines(done, 'sheets'), done)
        self.assertNotIn('Landscape', draft_writer.add_known_lines('ORIENTATION: Portrait\n', 'sheets'))

    def test_shop_words_change_only_title_lines(self):
        text = draft_titles.shop_words('PRODUCT NAME: Etsy Sellers Craft Cost Log\nBUYER: Etsy sellers who track cost\n')
        self.assertEqual(text, 'PRODUCT NAME: Online Sellers Craft Spending Log\nBUYER: Etsy sellers who track cost\n')

    def test_concrete_jobs_pass_and_filler_still_fails(self):
        for title in ('Photographers Shoot And Booking Tracker', 'Teachers Class Prep Checklist'):
            self.assertNotIn('title must name a concrete job', draft_titles.title_reasons(title, 'BUYER: x'))
        self.assertIn('title must name a concrete job', draft_titles.title_reasons('Teachers Lovely Thing Tracker'))

    def test_a_use_phrase_is_not_an_audience(self):
        self.assertFalse(any('personal use' in p for p in checker._extract_audience_phrases('Made for personal use. For nurses.')))


class GateReasonTests(Base):
    def test_a_parked_kit_says_which_gate_refused_it(self):
        def refused():
            raise ValueError('Listing gate: Virigina vaakyalu sari cheyandi.')
        stage_gate.gate(9, 'kit', refused, lambda out: (True, []), lambda out, why: refused(), self.db)
        self.assertIn('Listing gate: Virigina', stage_gate.parked(9, self.db)[1])

    def test_any_other_error_shows_only_its_type(self):
        self.assertEqual(stage_gate._error_words(OSError('/private/path')), 'OSError')
        self.assertEqual(stage_gate._error_words(ValueError('/private/path')), 'ValueError')

    def test_words_the_shop_gate_refuses_are_refused_in_the_draft(self):
        seen = []
        with mock.patch('draft_quality.prepare', lambda text, product, ask, checks: seen.extend(checks(text)) or text):
            workforce.step_draft({'payload': {'topic': TOPIC}}, {'db_path': self.db, 'rng': random.Random(1), 'llm': lambda p, size=None: (
                'PRODUCT NAME: Travelers Trip Spending Log Spreadsheet\nPROBLEM: Fuel sits in one app and the rest in ,, notes.')})
        self.assertTrue(any('unfinished words' in reason for reason in seen), seen)


class ListingTextTests(unittest.TestCase):
    FACTS = {'formats': ['xlsx', 'zip'], 'files': [], 'nested': {'tabs.zip': ['Income.csv']}, 'sheets': {}, 'pages': {}}

    def test_a_year_is_not_a_count_but_a_wrong_count_still_fails(self):
        self.assertEqual(claim_check.claims('A 2027 family budget spreadsheet.', self.FACTS, {}), [])
        self.assertTrue(claim_check.claims('You get 27 spreadsheets.', self.FACTS, {}))

    def test_csv_inside_the_packs_zip_is_real_and_a_missing_format_still_fails(self):
        self.assertEqual(claim_check.claims('Income as CSV.', self.FACTS, {}), [])
        self.assertTrue(claim_check.claims('Income as CSV.', dict(self.FACTS, nested={}), {}))
        self.assertTrue(claim_check.claims('A DOCX letter.', self.FACTS, {}))

    def test_word_count_is_not_a_brand(self):
        self.assertNotIn('Word', [m.group(1) for m in title_safety.ANY_BRAND_RX.finditer('Word Count Log') if title_safety._is_brand_match(m)])
        self.assertTrue(any(title_safety._is_brand_match(m) for m in title_safety.ANY_BRAND_RX.finditer('Word Resume Template')))

    def test_titles_in_the_order_a_person_writes(self):
        for old, new in (('Writers Chapter Draft Planner', 'Chapter Draft Planner for Writers'),
                         ('Families 2027 Family Monthly Budget Spreadsheet', '2027 Family Monthly Budget Spreadsheet'),
                         ('Remote Workers Work From Home Day Planner', 'Work From Home Day Planner for Remote Workers'),
                         ('Wedding Budget for Couples', 'Wedding Budget for Couples')):
            self.assertEqual(listing_truth.natural_title(old), new)

    def test_full_name_only_when_the_file_name_is_that_name_cut_short(self):
        sheet = {'product_name': 'Families Pet Care Expense Tracker', 'formats': ['xlsx'], 'buyer_files': ['families-pet-care-expense.xlsx']}
        self.assertEqual(listing_truth.natural_title(listing_truth.full_name(sheet)), 'Pet Care Expense Tracker Spreadsheet for Families')
        facts = {'product_name': 'Homeowners Room By Room Declutter Planner',
                 'buyer_files': ['homeowners-room-by-room-declutter-A4.pdf', 'homeowners-room-by-room-declutter-Letter.pdf']}
        self.assertEqual(listing_truth.full_name(facts), 'Homeowners Room By Room Declutter Planner')
        self.assertEqual(listing_truth.full_name(dict(facts, buyer_files=['social-media-resume.docx'])), '')

    def test_two_buyer_bundles_never_share_a_title(self):
        pack = lambda name: types.SimpleNamespace(name=name)
        one = gumroad_bundles.title_for('Budget', [pack('Wedding Budget Spreadsheet for Couples'), pack('Sinking Funds Tracker for Families'), pack('Debt Payoff Tracker')])
        two = gumroad_bundles.title_for('Planner', [pack('Chapter Draft Planner for Writers'), pack('Class Prep Planner for Teachers'), pack('Homework Focus Planner')])
        self.assertLess(listing_truth.title_overlap(one, two), 0.8)
        self.assertLessEqual(max(len(one), len(two)), 70)
        self.assertIn('Wedding Budget', one)


if __name__ == '__main__':
    unittest.main()
