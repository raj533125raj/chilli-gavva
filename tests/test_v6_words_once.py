"""V6-G: the truth check cleans the text of every listing once, with the same answers."""
import unittest
from unittest import mock

import listing_crosssell
import listing_truth

FACTS = {'formats': ['pdf'], 'files': ['plan.pdf']}


def shop(count):
    return [{'name': f'Plan number {n} for topic{n}', 'description': f'<p>A plan about topic{n} &amp; more.</p><p>Word{n} here.</p>'}
            for n in range(count)]


class WordsOnce(unittest.TestCase):
    def setUp(self):
        listing_truth._plain_text.cache_clear()
        listing_truth._token_set.cache_clear()

    def test_a_text_is_cleaned_once_for_a_whole_shop(self):
        rows = shop(12)
        with mock.patch.object(listing_crosssell, 'strip', side_effect=listing_crosssell.strip) as strip:
            for row in rows:
                listing_truth.check(row['name'], row['description'], FACTS, [other for other in rows if other is not row])
        self.assertEqual(sum(call.args[0] in {row['description'] for row in rows} for call in strip.call_args_list), 12)

    def test_kept_answers_are_the_fresh_answers(self):
        for value in (None, '', '<p>A &amp; B</p>  <b>c</b>', 'Plain. Second.', 5, 0):
            fresh = listing_truth._plain_text.__wrapped__(value)
            self.assertEqual((listing_truth._plain(value), listing_truth._plain(value)), (fresh, fresh))
        self.assertEqual(listing_truth._tokens('The Plan for a Week 2'), {'plan', 'week', '2'})
        self.assertEqual(listing_truth._tokens(None), {'none'})

    def test_doubles_are_still_found(self):
        rows = shop(4) + [{'name': 'Another name entirely', 'description': shop(1)[0]['description']}]
        found = listing_truth.check(rows[0]['name'], rows[0]['description'], FACTS, rows[1:])
        self.assertIn('same first sentence as another listing', found)


if __name__ == '__main__':
    unittest.main()
