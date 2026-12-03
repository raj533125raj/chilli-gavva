"""Real council/build hooks, actual repair routing and bounded discussion rounds."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import agent_board as board
import guardrails


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / 'fixture.db')
        self.now = dt.datetime(2026, 12, 3, 15, tzinfo=dt.timezone.utc)
        self.aid = guardrails.request_approval('public_draft', 'Specific draft', 'Private draft payload', db_path=self.db)

    def question(self, number, stage='draft'):
        return board.post(self.aid, 'council' if stage == 'draft' else 'builder',
                          'private spec pages need a buyer job', 'fixture:' + str(self.aid) + ':' + str(number), self.db, stage, self.now)

    def exhaust(self, stage='draft'):
        item = stage + ':' + str(self.aid)
        for number in range(1, 4):
            self.assertEqual(self.question(number, stage), item)
            board.answer(item, 'writer' if stage == 'draft' else 'builder', 'Actual repair result ' + str(number), self.db, self.now)
        self.assertIsNone(self.question(4, stage))
        return item

    def test_real_council_and_builder_events_reach_board_without_source_file_edits(self):
        import product_council
        import product_builder
        board.install_hooks(self.db)
        product_council.log_debate(self.aid, 1, 'council_summary', 'NEEDS YOU', 'buyer too broad', db_path=self.db)
        other = guardrails.request_approval('public_draft', 'Pack draft', 'Pack content', db_path=self.db)
        guardrails.decide(other, True, self.db)
        product_builder._record(self.db, other, 'failed', note='spec missing pages')
        counts = board.run(self.db, self.now, take_actions=False)
        self.assertEqual(counts['questions'], 2)
        with board.connect(self.db) as conn:
            texts = [r[0] for r in conn.execute('SELECT text FROM agent_board_posts')]
        self.assertIn('buyer too broad', texts)
        self.assertIn('spec missing pages', texts)
        self.assertEqual(board.run(self.db, self.now, take_actions=False)['questions'], 2)

    def test_only_item_owner_can_answer_and_question_replay_is_deduplicated(self):
        item = self.question(1)
        self.assertIsNone(self.question(1))
        with self.assertRaises(ValueError):
            board.answer(item, 'other-agent', 'Answer', self.db)
        self.assertTrue(board.answer(item, 'writer', 'Repaired the draft', self.db))
        self.assertEqual(board.counts(self.db)['questions'], 1)

    def test_three_answered_rounds_then_orchestrator_rejects_pending_bad_draft(self):
        self.exhaust()
        self.assertEqual(board.run(self.db, self.now, take_actions=False)['questions'], 3)
        self.assertEqual(guardrails.get_approval(self.aid, self.db)['status'], 'rejected')
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT state FROM agent_board_threads').fetchone()[0], 'decided')

    def test_approved_pack_gets_only_one_owner_card_event_after_three_rounds(self):
        guardrails.decide(self.aid, True, self.db)
        self.exhaust('pack')
        board.run(self.db, self.now, take_actions=False)
        board.run(self.db, self.now, take_actions=False)
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM message_events WHERE category='Agent board: owner choice kavali'").fetchone()[0], 1)
        self.assertEqual(board.counts(self.db)['needs_owner'], 1)
        with board.connect(self.db) as conn:
            text = conn.execute("SELECT text FROM message_events WHERE category='Agent board: owner choice kavali'").fetchone()[0]
        self.assertIn('/view ' + str(self.aid), text)
        self.assertIn('#' + str(self.aid), text)

    def test_escalated_pack_closes_when_real_delivery_is_repaired(self):
        import product_pipeline
        guardrails.decide(self.aid, True, self.db)
        self.exhaust('pack')
        board.run(self.db, self.now, take_actions=False)
        self.assertEqual(board.counts(self.db)['needs_owner'], 1)
        with product_pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries(approval_id,status) VALUES(?,'prepared')", (self.aid,))
        board.run(self.db, self.now, take_actions=False)
        self.assertEqual(board.counts(self.db)['needs_owner'], 0)

    def test_bulk_owner_choices_only_mark_identified_items_as_notified(self):
        for number in range(4):
            if number:
                self.aid = guardrails.request_approval('public_draft', 'Pack draft', 'Pack brief', db_path=self.db)
            guardrails.decide(self.aid, True, self.db)
            self.exhaust('pack')
        board.run(self.db, self.now, take_actions=False)
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT SUM(notified) FROM agent_board_threads').fetchone()[0], 3)
        board.run(self.db, self.now, take_actions=False)
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT SUM(notified) FROM agent_board_threads').fetchone()[0], 4)

    def test_writer_routes_real_rewrite_and_builder_requests_existing_guarded_fallback(self):
        self.question(1)
        board.run(self.db, self.now)
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT kind FROM tasks').fetchone()[0], 'rewrite')
        other = guardrails.request_approval('public_draft', 'Pack draft', 'Pack content', db_path=self.db)
        guardrails.decide(other, True, self.db)
        board.post(other, 'builder', 'spec missing pages', 'builder-fixture', self.db, 'pack', self.now)
        board.run(self.db, self.now)
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT force_fallback FROM product_deliveries WHERE approval_id=?', (other,)).fetchone()[0], 1)
            conn.execute("UPDATE product_deliveries SET status='prepared' WHERE approval_id=?", (other,))
        board.run(self.db, self.now)
        with board.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT state FROM agent_board_threads WHERE item=?', ('pack:' + str(other),)).fetchone()[0], 'resolved')

    def test_public_card_contains_counts_only(self):
        import status_card
        self.question(1)
        card = status_card.snapshot(self.db, self.now, Path(self.temp.name), Path(self.temp.name) / 'health.json')
        self.assertEqual(card['agent_counts']['questions'], 1)
        self.assertNotIn('private spec', str(card))
