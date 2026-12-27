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

    def test_his_own_day(self):
        for text, said in (('ee roju pandaga', 'Subhakankshalu'), ('happy sankranti', 'Subhakankshalu'), ('Happy Diwali!', 'Subhakankshalu'), ('repu messages vaddu', 'Next: /away 2'),
                           ('ee roju nenu pani cheyalenu', 'Next: /away 3'), ('ee vaaram time ledu', 'Next: /away 3')):
            self.assertIn(said, phone_cannot.answer(text) or '', text)
        for text in ('diwali pack undi?', 'christmas planner ready aa', 'ee roju', 'maa shop undi', 'new year offer enti'):      # about products, not about his day
            self.assertIsNone(phone_cannot.answer(text), text)

    def test_the_shop_does_not_open(self):
        import phone_reader
        for text in ('shop open avvatledu', 'gumroad pani cheyatledu', 'store open kaavatledu'):
            self.assertEqual(phone_reader.read(text), ('ask', '/doctor'), text)
        for text in ('enduku pani cheyatledu', 'robot pani cheyatledu'):          # not his own work list
            self.assertEqual(phone_reader.read(text), ('ask', '/doctor'), text)
        self.assertEqual(phone_reader.read('pani jarugutonda'), ('ask', '/status'))
        self.assertIn('Next: /away', phone_cannot.answer('nenu ooru veltunna 4 rojulu'))
        self.assertNotEqual(phone_reader.read('shop lo emi unnayi'), ('ask', '/doctor'))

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


class Numbers(unittest.TestCase):
    def test_lakh_and_veyyi(self):
        import phone_numbers
        for number, said in ((999, ''), (1000, '1 veyyi'), (25_300, '25 velu 300'), (125_000, '1 lakh 25 velu'), (10_000_000, '1 koti'), (23_456_789, '2 kotlu 34 lakhs 56 velu 789')):
            self.assertEqual(phone_numbers.words(number), said)

    def test_only_private_texts_and_only_amounts(self):
        import tempfile

        import phone_edge
        from owner_private import OwnerPrivateText
        sent = []
        with tempfile.TemporaryDirectory() as folder:
            for text in (OwnerPrivateText('Total INR 125,000; 1200 views\nNext: /sales'), 'Pack 1200 pages\nNext: /listed'):
                phone_edge.begin('/sales', lambda said, buttons, keyboard: sent.append(said) or True, folder + '/a.db')
                phone_edge.current().text(text)
                phone_edge.end()
        self.assertIn('INR 125,000 (1 lakh 25 velu); 1200 views', sent[0])
        self.assertIsInstance(sent[0], OwnerPrivateText)
        self.assertEqual(sent[1], 'Pack 1200 pages\nNext: /listed')


if __name__ == '__main__':
    unittest.main()
