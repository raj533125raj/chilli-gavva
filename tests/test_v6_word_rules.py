"""V6: promises no file can prove go out, honest sentences that look like them stay."""
import unittest

import claim_check
import listing_truth
import title_safety
from tools import word_check

BUDGET, TITLE, _LINES = word_check.PACKS['budget sheet']


class WordRules(unittest.TestCase):
    def test_the_usual_promises_are_taken_out_whole(self):
        for line in ('It guarantees interviews.', 'Approved by tax experts.', 'It lowers your taxes.', 'Loved by thousands of buyers.', 'Only 3 left.',
                     'Offer ends tonight.', 'It cures anxiety.', 'It doubles your sales.', 'We answer every e-mail within a day.', 'Hello [Your Name], welcome.'):
            kept, removed = claim_check.check('You get one Excel workbook. ' + line, BUDGET)
            self.assertEqual(kept, 'You get one Excel workbook.', line)
            self.assertEqual([sentence for sentence, _why in removed], [line])
            self.assertIn('promise without proof', removed[0][1])

    def test_honest_sentences_stay(self):
        for line in ('It does not lower your taxes.', 'Note the day a job offer ends.', 'Rate each day with 1 to 5 stars.', 'Keep the letters your lawyer checked.',
                     'Track how much you save each month.', 'Plan which hours you earn more.', 'A box for the last chance to change a booking.',
                     'Write down when you got hired.', 'Print one page a day.'):
            self.assertEqual(claim_check.check(line, BUDGET), (line, []))

    def test_a_wrong_number_of_pages_is_still_found(self):
        self.assertTrue(claim_check.check('It has one page a buyer can print.', word_check.PACKS['daily planner'][0])[1])

    def test_the_cleaner_leaves_an_honest_no_whole(self):
        for line in ('It is not a treatment or medical advice.', 'This is not medical advice or a treatment.'):
            self.assertEqual(title_safety.sanitize_claim_text(line), line)
        self.assertNotIn('treatment', title_safety.sanitize_claim_text('It is a treatment or medical advice.'))

    def test_no_subscription_is_not_a_page_about_subscriptions(self):
        self.assertEqual(listing_truth.topic_mismatch('No subscription is needed.', BUDGET), [])
        self.assertEqual(listing_truth.topic_mismatch('Cancel a subscription. See every renewal.', BUDGET), ['subscription'])

    def test_random_texts(self):
        result = word_check.play(600)
        self.assertEqual(dict(result['wrong no']), {})
        self.assertEqual({fault for fault, _form in result['missed']} - {'other topic'}, set())


if __name__ == '__main__':
    unittest.main()
