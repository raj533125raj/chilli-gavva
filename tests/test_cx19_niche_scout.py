"""Sunday claims, private-free brainstorming and real inbox approval/rotation."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import guardrails
import niche_scout as scout


def proposal(number=1):
    return dict(buyer='freelance illustrators', job='organize project milestones ' + str(number), format='sheets',
                why='Focused reusable planning task', first_product_idea='Illustrator milestone tracker ' + str(number))


class ScoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / 'fixture.db')
        self.products = Path(self.temp.name) / 'products'; self.products.mkdir()
        self.sunday = dt.datetime(2026, 12, 6, 7, tzinfo=dt.timezone.utc)

    def run_scout(self, **kwargs):
        with patch('guardrails.can_call_llm', return_value=False):
            return scout.run(self.db, self.products, kwargs.pop('now', self.sunday), **kwargs)

    def test_once_per_sunday_one_generic_prompt_max_three_and_no_private_input(self):
        private = 'private customer project details'
        guardrails.request_approval('public_draft', private, private, db_path=self.db)
        prompts = []
        brainstorm = lambda prompt: prompts.append(prompt) or json.dumps([proposal(n) for n in range(5)])
        result = self.run_scout(brainstorm=brainstorm)
        self.assertEqual(result['proposed'], 3)
        self.assertEqual(self.run_scout(brainstorm=brainstorm)['proposed'], 0)
        self.assertEqual(len(prompts), 1)
        self.assertNotIn(private, prompts[0])
        self.assertEqual(prompts[0], scout.PROMPT)

    def test_weekday_skips_brainstorm_but_owner_decisions_activate(self):
        self.assertEqual(self.run_scout(now=self.sunday - dt.timedelta(days=1), brainstorm=lambda p: self.fail('weekday AI'))['proposed'], 0)
        self.run_scout(brainstorm=lambda p: [proposal()])
        with scout.connect(self.db) as conn:
            aid = conn.execute('SELECT approval_id FROM niche_scout_proposals').fetchone()[0]
        guardrails.decide(aid, True, self.db)
        result = self.run_scout(now=self.sunday + dt.timedelta(days=1))
        self.assertEqual(result['activated'], 1)
        with scout.connect(self.db) as conn:
            row = conn.execute("SELECT niche,idea FROM niche_topics WHERE source='owner-niche'").fetchone()
        self.assertEqual(row[0], 'niche_freelancer_trackers')
        self.assertIn('Illustrator milestone tracker', row[1])
        import niche_topics
        recipe = {'name': row[0], 'tasks': [{'kind': 'research', 'payload': {'agent': 'Freelancer Trackers Agent',
                  'topic': '[Freelancer Trackers Agent] Monthly project overview for independent creators, sold on Gumroad with clear instructions'}}]}
        tasks = niche_topics.fresh_tasks(recipe, self.db, now=self.sunday + dt.timedelta(days=1))
        self.assertTrue(any('Illustrator milestone tracker' in task['payload']['topic'] for task in tasks))
        self.assertEqual(self.run_scout(now=self.sunday + dt.timedelta(days=1))['activated'], 0)

    def test_real_owner_inbox_buttons_approve_and_reject_without_new_plugin(self):
        import telegram_inbox as inbox
        self.run_scout(brainstorm=lambda p: [proposal(1), proposal(2)])
        with scout.connect(self.db) as conn:
            ids = [r[0] for r in conn.execute('SELECT approval_id FROM niche_scout_proposals ORDER BY approval_id')]
        self.assertEqual({p['id'] for p in scout.pending_cards(self.db)}, set(ids))
        owner = int('1234' '5678')
        updates = [{'update_id': n + 1, 'callback_query': {'id': 'fixture-' + str(n),
                    'message': {'chat': {'id': owner}}, 'data': ('a:' if n == 0 else 'r:') + str(aid)}} for n, aid in enumerate(ids)]
        with patch.object(inbox, 'fetch_updates', return_value=updates), patch.object(inbox, 'send_text', return_value=True), \
                patch.object(inbox, '_call', return_value={'ok': True}):
            inbox.process_updates('sample-bot', owner, self.db)
        self.assertEqual(guardrails.get_approval(ids[0], self.db)['status'], 'approved')
        self.assertEqual(guardrails.get_approval(ids[1], self.db)['status'], 'rejected')
        self.assertEqual(scout.activate(self.db, self.sunday), 1)
        self.assertEqual(scout.pending_cards(self.db), [])

    def test_local_metrics_rejects_keyword_gap_and_season_produce_real_evidence(self):
        aid = guardrails.request_approval('public_draft', '[Freelancer Trackers Agent] annual project tracker',
                                         json.dumps({'buyer': 'freelance illustrators', 'kind': 'sheets'}), db_path=self.db)
        with scout.connect(self.db) as conn:
            conn.executescript('CREATE TABLE pack_numbers(aid INTEGER,views INTEGER,sales INTEGER);'
                               'CREATE TABLE council_debates(approval_id INTEGER,verdict TEXT);')
            conn.execute('INSERT INTO pack_numbers VALUES(?,20,2)', (aid,))
            conn.execute("INSERT INTO council_debates VALUES(?,'RETRY')", (aid,))
        with patch('keyword_bank.build_keyword_bank', return_value={'keywords': [{'keyword': 'client milestones'}]}):
            candidates = scout.local_candidates(self.db, self.products, self.sunday)
        self.assertTrue(candidates)
        self.assertIn('20 views, 2 sales, 1 council objections', candidates[0]['why'])
        self.assertIn('client milestones', candidates[0]['job'])

    def test_invalid_or_unsupported_ai_proposals_are_not_queued(self):
        bad = proposal(); bad['format'] = 'physical-course'
        self.assertEqual(self.run_scout(brainstorm=lambda p: [bad, {'buyer': 'unknown'}])['proposed'], 0)
        self.assertIsNone(scout.clean({**proposal(), 'why': 'Visit https://example.com/private'}))
        self.assertIsNone(scout.clean({**proposal(), 'why': 'Suggested price ' + chr(36) + str(9)}))
        text = scout.owner_text(proposal())
        self.assertEqual(len(text.splitlines()), 5)
        self.assertEqual(text.count('Next:'), 1)

    def test_absent_metrics_remain_unknown_instead_of_claiming_zero_views_or_sales(self):
        guardrails.request_approval('public_draft', '[Freelancer Trackers Agent] project tracker',
                                    json.dumps({'buyer': 'freelance illustrators'}), db_path=self.db)
        with patch('keyword_bank.build_keyword_bank', return_value={'keywords': [{'keyword': 'client milestones'}]}):
            candidates = scout.local_candidates(self.db, self.products, self.sunday)
        self.assertTrue(candidates)
        self.assertIn('unknown views, unknown sales', candidates[0]['why'])
