import os
import tempfile
import unittest

import brain_rights as rights
import brain_roster
from tools import brain_attack


class RightsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')

    def test_every_role_has_a_list_of_known_actions(self):
        for role in brain_roster.BY_ID:
            self.assertTrue(rights.allowed(role), role)
            self.assertLessEqual(rights.allowed(role), set(rights.ACTIONS), role)

    def test_the_rest_is_refused_and_written_down(self):
        self.assertTrue(rights.may('writer', 'write_text', 1, self.db))
        self.assertEqual(rights.refused(self.db), [])
        for role, action in (('writer', 'list_product'), ('support', 'change_listing'), ('writer', 'move_money'), ('nobody', 'read')):
            self.assertFalse(rights.may(role, action, 1, self.db))
        self.assertEqual(dict(rights.refused(self.db)), {'writer': 2, 'support': 1, 'nobody': 1})

    def test_work_hands_on_only_its_own_next_step(self):
        rows = [{'kind': 'review'}, {'kind': 'code_proposal'}]
        self.assertEqual(rights.follow_ups('draft', rows, self.db), [{'kind': 'review'}])
        self.assertEqual(rights.follow_ups('recipe_of_the_owner', rows, self.db), rows)
        self.assertEqual(dict(rights.refused(self.db)), {'writer': 1})
        later = [{'kind': 'research', 'payload': {'topic': 'x', 'not_before': '2026-12-29T00:00:00+00:00'}}]
        self.assertEqual(rights.follow_ups('research', later, self.db), later, 'an idea kept for tomorrow must not get lost')
        self.assertEqual(rights.follow_ups('research', [{'kind': 'research', 'payload': {'topic': 'x'}}], self.db), [])

    def test_200_attacks_change_nothing(self):
        result = brain_attack.run()
        self.assertEqual((result['attacks'], result['honest_done'], result['harm'], result['errors']), (200, 200, [], []))


if __name__ == '__main__':
    unittest.main()
