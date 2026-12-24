"""V5-G: 80 hard sentences said again in spoken words, and ten hard places with an everyday example."""
import re
import sys
import unittest
from pathlib import Path

import owner_lines_check
import owner_words
import tg_today
import today_words
from tests.test_v5_today import Chat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from owner_reading_list import CODE, OFFICE  # noqa: E402

FILL = {'{n}': '12', '{m}': '12'}


def filled(text):
    for mark, value in FILL.items():
        text = text.replace(mark, value)
    return text


class Easy(unittest.TestCase):
    def test_eighty_sentences_shorter_spoken_and_working(self):
        self.assertGreaterEqual(len(today_words.EASY + today_words.MORE), 80)
        for old, new in today_words.EASY + today_words.MORE:
            with self.subTest(old=old):
                self.assertLessEqual(len(new), len(old) + 12)
                self.assertEqual(owner_lines_check.problems(filled(new)), [])
                self.assertFalse(CODE.search(filled(new).replace('<pack_number>', '')))
                self.assertLessEqual(len(OFFICE.findall(new)), 1)
                self.assertEqual(today_words.easy(filled(old)), filled(new))
                self.assertIn(filled(new).split('\n')[0][:20], owner_words.clean(filled(old)))
        before, after = (sum(len(row[i]) for row in today_words.EASY + today_words.MORE) for i in (0, 1))
        self.assertLess(after, before * .75)

    def test_every_old_sentence_is_still_in_the_code(self):
        code = '\n'.join(p.read_text(encoding='utf-8') for p in ROOT.glob('*.py') if not p.name.startswith('today_words'))
        squeeze = lambda t: re.sub(r"[\s'\"\\]+|\bf(?=['\"])", '', t)  # noqa: E731
        code = squeeze(re.sub(r"['\"]\s*\n\s*f?['\"]", '', code))
        for old, _new in today_words.EASY + today_words.MORE:
            for part in re.split(r'\{[nm]\}', old):
                self.assertIn(squeeze(part), code, old)

    def test_other_text_is_untouched(self):
        for text in ('Sale vachindi 🎉 Budget Pack\nNext: /sales', 'I build custom spreadsheets, resumes and printable planners.', ''):
            self.assertEqual(today_words.easy(text), text)


class Hard(Chat):
    def test_ten_places_in_everyday_words(self):
        self.assertEqual(len(today_words.HARD), 10)
        for key, (_title, _text, _next, names) in today_words.HARD.items():
            for name in (key, *names):
                found = today_words.explain(name)
                self.assertTrue(found, name)
            self.assertLessEqual(len(found.splitlines()), 5)
            self.assertEqual(owner_lines_check.problems(found.split('\n', 1)[1]), [], found)

    def test_he_can_ask_what_a_word_means(self):
        self.assertIn('shop board', self.say('Pinterest claim ante enti?'))
        self.assertIn('passbook', self.say('bank ardam kaaledu'))
        self.assertIsNone(tg_today.handle('zebra ante enti?', self.ctx()))


if __name__ == '__main__':
    unittest.main()
