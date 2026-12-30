"""Y2: a word that only contains "ok" or "no" is no approval and no rejection (needs docs/Y2-HANDOFF-words.patch)."""
import unittest

import chat_brain


class LooseWords(unittest.TestCase):
    def test_only_a_whole_word_decides_about_a_draft(self):
        for text, right in (('5 ok', ('approve', {'ids': [5]})), ('okay 5', ('approve', {'ids': [5]})), ('no 7', ('reject', {'ids': [7]})), ('7 bad', ('reject', {'ids': [7]})),
                            ('5 books', ('capabilities', {})), ('12 notes', ('capabilities', {})), ('2027 notebook', ('capabilities', {}))):
            self.assertEqual(chat_brain.rule_based_classify(text), right, text)


if __name__ == '__main__':
    unittest.main()
