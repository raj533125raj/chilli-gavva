"""Every reason in the source has a plain sentence; the sentences are spoken, short and never blame him."""
import ast
import re
import unittest
from pathlib import Path

import owner_lines_check
import phone_reasons

ROOT = Path(__file__).resolve().parents[1]
SHOP = ('gumroad_api', 'gumroad_autolist', 'gumroad_samples', 'gumroad_bundles', 'listing_builder', 'gumroad_images')


def raised(name):
    """The fixed words of every APIError / ValueError this module can raise."""
    for node in ast.walk(ast.parse((ROOT / f'{name}.py').read_text(encoding='utf-8'))):
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and getattr(node.exc.func, 'id', '') in ('APIError', 'ValueError') and node.exc.args:
            words = ' '.join(part.value for part in ast.walk(node.exc.args[0]) if isinstance(part, ast.Constant) and isinstance(part.value, str))
            if len(words) > 7:
                yield node.lineno, words


class Reasons(unittest.TestCase):
    def test_every_reason_of_the_shop_code_has_a_sentence(self):
        found = [(name, line, words) for name in SHOP for line, words in raised(name)]
        self.assertGreater(len(found), 60)
        self.assertEqual([row for row in found if phone_reasons.group(row[2]) is None], [])

    def test_every_other_saved_reason_has_a_sentence(self):
        import ready_queue
        import run_failure
        words = [*ready_queue.BLOCK_WORDS.values(), *run_failure.ERRORS.values(), run_failure.PENDING, run_failure.UNKNOWN, *run_failure.SETUP_PROBLEMS,
                 'Owner hold: NOT FOR SALE', 'waiting_ai', 'awaiting private encryption', 'Daily AI call cap', 'no reply from the model', 'Council malli no',
                 'Unsupported product niche', 'needs fix: Promises 12 pages, the files have only 3', 'not started', 'ee roju 2 slots vadesam',
                 'list step madhyalo aagindi; next run malli chestundi', 'ee roju list step inka run avvaledu', 'Gumroad list chadavaledu; next run malli chestundi']
        self.assertEqual([w for w in words if phone_reasons.group(w) is None], [])

    def test_the_sentences_are_spoken_and_calm(self):
        for _pattern, what, then in phone_reasons.GROUPS:
            text = f'{what} {then}'
            self.assertEqual(owner_lines_check.problems(text), [], text)
            self.assertLess(len(text), 110)
            self.assertIsNone(re.search(r'\b(?:API|token|log|error|HTTP|JSON|file_url|meeru tappu)\b', text, re.I), text)

    def test_the_right_group_speaks(self):
        for reason, word in (('API timeout leda network ledu', 'daari'), ('token ledu: GitHub secret X pettandi', '/gumroad'), ('Title safety fail: x', 'peru'),
                             ('Buyer ZIP lo private data undi', 'bayataki'), ('Upload file ledu', 'details'), ('something nobody knows', 'rasukundi'), ('', 'rasukundi')):
            self.assertIn(word, phone_reasons.say(reason), reason)


class Spoken(unittest.TestCase):
    def test_every_pair_is_in_the_code_spoken_short_and_works(self):
        import sys

        import phone_easy
        sys.path.insert(0, str(ROOT / 'tools'))
        from owner_reading_list import CODE, OFFICE
        squeeze = lambda t: re.sub(r"[\s'\"\\]+|\bf(?=['\"])", '', t)  # noqa: E731
        code = '\n'.join(p.read_text(encoding='utf-8') for p in ROOT.glob('*.py') if not p.name.startswith(('today_words', 'phone_'))
                         or p.name in ('phone_base.py', 'phone_drafts.py', 'phone_status.py', 'phone_packs.py'))   # cut out of telegram_inbox
        code = squeeze(re.sub(r"['\"]\s*\n\s*f?['\"]", '', code))
        for old, new in phone_easy.LINES:
            with self.subTest(old=old):
                self.assertEqual([part for part in re.split(r'\{[nm]\}', old) if squeeze(part) not in code], [])
                said = new.replace('{n}', '12').replace('{m}', '12')
                self.assertEqual(phone_easy.say(old.replace('{n}', '12').replace('{m}', '12')), said)
                self.assertEqual(owner_lines_check.problems(said), [])
                self.assertLessEqual(len(new), len(old) + 12)
                self.assertFalse(CODE.search(said))
                self.assertLessEqual(len(OFFICE.findall(new)), 1)


if __name__ == '__main__':
    unittest.main()
