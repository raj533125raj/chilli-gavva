"""Four live council rejection shapes cannot escape the writer validation gate."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import draft_quality as quality
import guardrails
import product_council as council

GOOD = """PRODUCT NAME: Adults Weekly Focus Planner – PDF
BUYER: Adults who need one place to organize weekly tasks
PRICE: [amount]
PLATFORM: Gumroad
FILE FORMAT: PDF
PAGES: 6 pages
ORIENTATION: Portrait
WHAT'S INSIDE: Weekly priorities, daily task spaces, reflection prompts and instructions
HOW TO USE: Download, print a page, write your three tasks, review the week.
LICENSE: Personal use only
DELIVERY: Instant download
LISTING TITLE: Adults Weekly Focus Planner – PDF
LISTING DESCRIPTION: A printable step-by-step weekly workflow with ready-made writing spaces.
SEARCH TAGS: weekly planner, focus, printable, tasks, reflection
FORMAT: planner
"""
REJECTIONS = (
    "EDITOR NOTE: Draft contains meta-commentary and explicit edit notes instead of clean product copy; QA score 5/100",
    "Designed by educators and habit-formation experts.",
    "Print this at 2,400 dpi.",
    "This printable syncs with your calendar.",
)


class HonestDrafts(unittest.TestCase):
    def test_four_real_rejected_shapes_pass_after_clean_or_one_rewrite(self):
        for rejection in REJECTIONS:
            with self.subTest(rejection=rejection):
                bad = rejection + '\n' + GOOD
                self.assertTrue(quality.validate(bad))
                asks = []
                result = quality.prepare(bad, 'Weekly Planner', lambda p: asks.append(p) or GOOD)
                self.assertEqual(quality.validate(result), [])
                self.assertLessEqual(len(asks), 1)
                self.assertNotIn(rejection, result)

    def test_missing_delivery_license_count_orientation_format_each_rejected(self):
        for line in ('FILE FORMAT: PDF\n', 'PAGES: 6 pages\n', 'ORIENTATION: Portrait\n',
                     'LICENSE: Personal use only\n', 'DELIVERY: Instant download\n'):
            # Remove other incidental format/orientation mentions too.
            text = GOOD.replace(line, '')
            if line.startswith('FILE'):text = text.replace('PDF', '').replace('printable', 'paper')
            self.assertTrue(quality.validate(text), line)

    def test_failed_rewrite_never_passes_and_only_one_call_is_made(self):
        asks = []
        with self.assertRaisesRegex(quality.DraftRejected, 'authority'):
            quality.prepare(REJECTIONS[1] + GOOD, 'Planner', lambda p: asks.append(p) or REJECTIONS[1] + GOOD)
        self.assertEqual(len(asks), 1)

    def test_fences_and_amounts_are_cleaned_before_storage(self):
        text='```markdown\n'+GOOD.replace('[amount]',str(7)+' USD')+'\n```'
        self.assertEqual(quality.clean(text),GOOD.strip())

    def test_form_fields_are_preserved_when_edit_notes_are_removed(self):
        result = quality.clean('Here is the revised draft:\nName: [Name]\n[EDIT: fix this]\n' + GOOD)
        self.assertIn('[Name]', result)
        self.assertNotIn('[EDIT:', result)

    def test_council_ai_pass_cannot_override_invalid_claims(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            db = str(Path(temp) / 'test.db')
            def llm(prompt, **kwargs):
                if "Critic agent" in prompt:return json.dumps({'weaknesses': [], 'verdict': 'OK'})
                if "Buyer's Voice" in prompt:return json.dumps({'answer': 'Clear buyer use', 'conviction': 9})
                return json.dumps({'verdict': 'PASS', 'reasons': ['Clear'], 'top_fix': 'None'})
            with patch.object(council.guardrails, 'is_killed', return_value=False), \
                 patch.object(council.guardrails, 'can_call_llm', return_value=True), \
                 patch.object(council.rest_window, 'in_rest_window', return_value=False), \
                 patch.object(council.cubes, 'is_kind_enabled', return_value=True):
                result = council.run_council(None, REJECTIONS[1] + GOOD, 'Planner', {'llm': llm}, db,
                                             max_rounds=1, rewrite=False)
            self.assertEqual(result['verdict'], 'NEEDS YOU')
            self.assertIn('authority', '; '.join(result['reasons']))
