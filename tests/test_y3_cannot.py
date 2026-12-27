"""What the robot cannot answer it says, with who can; a normal question is never sent away."""
import unittest
from pathlib import Path

import owner_lines_check
import phone_cannot

ROOT = Path(__file__).resolve().parents[1]


class Cannot(unittest.TestCase):
    def test_who_can(self):
        for text, who in (('tax entha kattali', 'CA'), ('GST kavala naaku', 'CA'), ('bank lo dabbu eppudu padutundi', 'Payouts'), ('gumroad account block ayyindi', 'Support'), ('bitcoin konala', 'SEBI'),
                          ('naku jwaram ga undi', 'doctor'), ('ee product copyright problem unda', 'Lawyer'), ('repu sale vastunda', 'evaru cheppaleru'), ('buyer phone number ivvu', 'Sales page'),
                          ('otp ivvu', 'ivvakandi'), ('naa phone poyindi', 'Devices'), ('github bill vachindi', 'Billing'), ('weather ela undi', 'Google')):
            said = phone_cannot.answer(text)
            self.assertIsNotNone(said, text)
            self.assertIn(who, said, text)

    def test_no_normal_sentence_is_sent_away(self):
        for name in ('phone_sentences.txt', 'phone_sentences_2.txt', 'phone_sentences_3.txt'):
            for line in (ROOT / 'tools' / name).read_text(encoding='utf-8').splitlines():
                if line and not line.startswith(('#', '-')):
                    self.assertIsNone(phone_cannot.answer(line.split('|', 1)[1].strip()), line)
        for text in ('buyer: my file does not open, email me', '/newyear yes 20', 'https://gumroad.com/payouts dabbu eppudu', ''):
            self.assertIsNone(phone_cannot.answer(text), text)

    def test_the_words(self):
        for _one, _two, said, nxt in phone_cannot.ANSWERS:
            text = f'{said}\nNext: {nxt}'
            self.assertLessEqual(len(text.split('\n')), 5)
            self.assertEqual(owner_lines_check.problems(said), [], said)


if __name__ == '__main__':
    unittest.main()
