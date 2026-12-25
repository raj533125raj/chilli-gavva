"""V6: the random-text tool counts a fault as found only when the fault itself was found."""
import unittest
from unittest import mock

from tools import word_check


class WordCheck(unittest.TestCase):
    def test_the_same_seed_gives_the_same_table(self):
        self.assertEqual(word_check.table(word_check.play(60, seed=3)), word_check.table(word_check.play(60, seed=3)))

    def test_a_stopped_honest_sentence_is_no_catch(self):
        with mock.patch.object(word_check, 'judge', return_value=['always unhappy']):
            result = word_check.play(40)
        self.assertEqual(len(result['wrong no']['always unhappy']), 20)
        self.assertEqual(sum(result['missed'].values()), 20)

    def test_a_found_fault_is_a_catch(self):
        lorem = 'Lorem ipsum dolor sit amet.'
        with mock.patch.object(word_check, 'judge', side_effect=lambda _n, _t, text: ['found'] if lorem in text else []):
            result = word_check.play(400)
        self.assertEqual(dict(result['wrong no']), {})
        self.assertTrue(result['planted']['broken text', lorem])
        self.assertNotIn(('broken text', lorem), result['missed'])
        self.assertEqual(sum(result['missed'].values()), 200 - result['planted']['broken text', lorem])

    def test_money_counts_and_missing_formats_are_always_found_today(self):
        result = word_check.play(700)
        self.assertFalse({fault for fault, _form in result['missed']} & {'money amount', 'wrong number of files', 'format not inside', 'bonus not inside', 'store name'})


if __name__ == '__main__':
    unittest.main()
