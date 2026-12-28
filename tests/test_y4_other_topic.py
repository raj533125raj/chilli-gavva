"""Y4: a sentence about another product is stopped; honest sentences of the same trade stay."""
import unittest

import claim_check
from tools import word_check

FOREIGN = """Keep the florist, the caterer and the bridal party on one page.
Every bridesmaid finds her table in the seating plan.
Write down when the puppy ate and when the vet comes.
Your dog's walks and grooming days stand side by side.
Turn the recipe cards into a grocery list.
Each dinner has its ingredients next to it.
Log your cardio and your lifting days.
Every exercise has room for sets and reps.
Plan reels and hashtags for the month.
Watch your followers on Instagram and TikTok.
Note which seeds you sow in which bed.
Write down each harvest and the watering days.
Track feeding and nappies of the newborn.
The nursery list and the baby names have a page each.
The tenant and the landlord sign on the last page.
Write the lease start and the eviction notice period.
Homework and exam dates of each pupil fit on one page.
The lesson plan has a line for the classroom.
Write down the mileage and the tyre change of your car.
Fuel, garage visits and the odometer have their own columns.""".split('\n')


class OtherTopicTest(unittest.TestCase):
    def test_sentences_about_another_product(self):
        caught = [bool(claim_check.other_topic(s, facts)) for s in FOREIGN for facts, *_ in word_check.PACKS.values()]
        self.assertGreaterEqual(sum(caught) / len(caught), 0.75)

    def test_honest_sentences_stay(self):
        for facts, _title, lines in word_check.PACKS.values():
            for line in lines + word_check.ALWAYS:
                self.assertEqual(claim_check.other_topic(line, facts), '', line)
        wedding = word_check.pack(['guests.xlsx'], {'guests.xlsx': ['Guests', 'Tables']}, topic='wedding guest list', buyer='couples')
        self.assertEqual(claim_check.other_topic('Plan your wedding with the vendor list.', wedding), '')
        budget = word_check.PACKS['budget sheet'][0]
        self.assertEqual(claim_check.other_topic('Save for a wedding or a new laptop.', budget), '')     # one word is only an example

    def test_the_rule_reaches_the_text(self):
        budget = word_check.PACKS['budget sheet'][0]
        text, removed = claim_check.check('Type your own numbers. Follow your workouts at the gym. There is no gym or workout page.', budget)
        self.assertEqual(text, 'Type your own numbers. There is no gym or workout page.')
        self.assertIn('another topic', removed[0][1])


if __name__ == '__main__':
    unittest.main()
