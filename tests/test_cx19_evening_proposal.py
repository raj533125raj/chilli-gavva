"""Review-only renderer proposal; the unowned production file stays unchanged."""
import contextlib
import datetime as dt
from pathlib import Path
import re
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def proposed_renderer(source=None):
    source = (ROOT / 'message_diet.py').read_text() if source is None else source
    if "EVENING_ONLY = 'Agent board: owner choice kavali'" in source:
        return load_renderer(source)
    original = source.splitlines(True)
    changes = (ROOT / 'docs/old/BIG-19-EVENING-CARD.patch').read_text().splitlines(True)
    output, cursor, index = [], 0, 2
    while index < len(changes):
        match = re.match(r'@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@', changes[index])
        if not match:
            raise AssertionError('Invalid review patch')
        start = int(match.group(1)) - 1
        output.extend(original[cursor:start]); cursor = start; index += 1
        while index < len(changes) and not changes[index].startswith('@@'):
            line = changes[index]
            if line.startswith(' '):
                assert original[cursor] == line[1:]
                output.append(original[cursor]); cursor += 1
            elif line.startswith('-'):
                assert original[cursor] == line[1:]
                cursor += 1
            elif line.startswith('+'):
                output.append(line[1:])
            else:
                raise AssertionError('Invalid review patch line')
            index += 1
    output.extend(original[cursor:])
    return load_renderer(''.join(output))


def load_renderer(source):
    module = types.ModuleType('review_only_evening_renderer')
    module.__file__ = str(ROOT / 'message_diet.py')
    module.__source__ = source
    exec(compile(source, module.__file__ + ' [REVIEW ONLY]', 'exec'), module.__dict__)
    return module


class EveningProposalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / 'fixture.db')
        self.app = proposed_renderer(); self.sent = []
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.dict('os.environ', {'RUNNER_TEMP': self.temp.name}))
        facts = dict(drafts_waiting=0, built=0, council_rejected=0, rule_proposals=0)
        for name, value in (
            ('daily_report.product_path', facts), ('gumroad_autolist.listed_today', 0),
            ('gumroad_sales.counts', []), ('council_learning.pass_rate', None),
            ('product_council.precheck_counts', (0, 0)), ('product_repair.last_daily_summary', {}),
            ('product_repair.daily_report_line', ''), ('ready_queue.line', ''),
            ('marketing.captain.card_line', ''), ('marketing.first_week.owner_line', ''),
            ('robot_health.snapshot', {'score': 100}), ('optional_steps.summary', ''),
            ('marketing.pack_numbers.sunday_line', ''), ('season.line', ''),
        ):
            self.stack.enter_context(patch(name, return_value=value))

    def seed(self, day):
        self.morning = dt.datetime(2026, 12, day, 3, tzinfo=dt.timezone.utc)
        self.evening = dt.datetime(2026, 12, day, 14, 30, tzinfo=dt.timezone.utc)
        self.app.enqueue('Pack #1 ki owner choice kavali. Next: /view 1 pampandi.',
                         self.db, self.morning, group=self.app.EVENING_ONLY)

    def sender(self, text):
        self.sent.append(text)
        return True

    def test_morning_leaves_owner_choice_unconsumed_for_evening(self):
        self.seed(3)
        self.assertTrue(self.app.scheduled(self.sender, self.db, self.morning))
        self.assertNotIn(self.app.EVENING_ONLY, self.sent[0]); self.assertNotIn('Owner choice (/todo)', self.sent[0])
        with self.app.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT carded FROM message_events').fetchone()[0], 0)
        self.assertTrue(self.app.scheduled(self.sender, self.db, self.evening))
        self.assertTrue(self.app.EVENING_ONLY in self.sent[1] or 'Owner choice (/todo)' in self.sent[1])  # CC-BIG-11 E-1 short card wording
        self.assertLessEqual(len(self.sent[1].splitlines()), 5)
        self.assertEqual(self.sent[1].count('Next:'), 1)
        with self.app.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT carded FROM message_events').fetchone()[0], 1)

    def test_existing_evening_budget_prevents_a_duplicate_card(self):
        self.seed(3)
        self.assertTrue(self.app.scheduled(self.sender, self.db, self.evening))
        self.assertFalse(self.app.scheduled(self.sender, self.db, self.evening))
        self.assertEqual(len(self.sent), 1)

    def test_can_validate_the_renderer_after_the_proposal_is_applied(self):
        self.app = proposed_renderer(self.app.__source__)
        self.test_morning_leaves_owner_choice_unconsumed_for_evening()

    def test_sunday_morning_also_preserves_the_evening_only_event(self):
        self.seed(6)
        self.assertTrue(self.app.scheduled(self.sender, self.db, self.morning))
        self.assertNotIn(self.app.EVENING_ONLY, self.sent[0]); self.assertNotIn('Owner choice (/todo)', self.sent[0])
        with self.app.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT carded FROM message_events').fetchone()[0], 0)
        self.assertTrue(self.app.scheduled(self.sender, self.db, self.evening))
        self.assertTrue(self.app.EVENING_ONLY in self.sent[1] or 'Owner choice (/todo)' in self.sent[1])  # CC-BIG-11 E-1 short card wording
