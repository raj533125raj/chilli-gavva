"""Y2: "don't approve 12" never offers /approve 12 (needs docs/Y2-HANDOFF-donot.patch)."""
import unittest

import chat_brain
import owner_talk
import talk_intents
import tg_talk

NO = ("don't approve 12", 'do not approve 12', 'don\u2019t approve 12', 'approve cheyaku 12', '12 approve vaddu', 'approve 12 cheyaku', 'never approve 12', 'reject cheyaku 12',
      "don't pause", 'pause cheyaku', 'resume cheyyaku', 'post cheyoddu', "please don't publish")
YES = ('12 approve cheyi', 'approve 12', '12 vaddu', 'reject 12', 'pause cheyi', '61 vaddu reject cheyyi', "I don't like 12, reject", 'not good, reject 12')


class DoNot(unittest.TestCase):
    def test_what_the_owner_does_not_want_is_not_offered(self):
        for text in NO:
            self.assertTrue(talk_intents.refuses(text), text)
            for reply in (owner_talk.action_hint(text), tg_talk.handle(text, {})):
                self.assertIn('emi marchaledu', reply['text'], text)
                self.assertNotRegex(reply['text'], r'/(?:approve|reject|pause|resume|post|help)', text)
                self.assertFalse(reply.get('keyboard'))
            self.assertEqual(chat_brain.rule_based_classify(text), ('capabilities', {}), text)
        self.assertTrue(owner_talk.action_hint(NO[0])['text'].endswith('Next: /view 12'))

    def test_what_the_owner_wants_is_still_offered(self):
        for text in YES:
            self.assertFalse(talk_intents.refuses(text), text)
        self.assertIn('/approve 12', owner_talk.action_hint('12 approve cheyi')['text'])
        self.assertIn('/reject 12', owner_talk.action_hint('12 vaddu')['text'])
        self.assertEqual(chat_brain.rule_based_classify('approve 12'), ('approve', {'ids': [12]}))


if __name__ == '__main__':
    unittest.main()
