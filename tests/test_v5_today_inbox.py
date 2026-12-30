"""V5: /today, buttons and a bare link through the real message handler (the bare forms need docs/V5-HANDOFF-telegram-inbox.patch)."""
import os
import unittest
from unittest import mock

import telegram_inbox as inbox
import today_card as card
from tests.test_v5_today import CHAT, Chat, simple

PATCHED = hasattr(inbox, '_daily_card')


class Handler(Chat):
    def setUp(self):
        super().setUp()             # the packs of this computer (a saved robot has twelve) are not part of the question
        self.enterContext(mock.patch.dict(os.environ, CHILLI_PRODUCTS_DIR=self.home))

    def through(self, *texts):
        out = []
        updates = [{'update_id': i + 1, 'message': {'message_id': i + 1, 'chat': {'id': int(CHAT)}, 'from': {'id': int(CHAT)}, 'text': t, 'date': 1}}
                   for i, t in enumerate(texts)]
        with mock.patch.object(inbox, 'fetch_updates', return_value=updates, create=True), \
                mock.patch.object(inbox, 'send_text', side_effect=lambda token, chat, text, *a, **k: out.append(text) or True), \
                mock.patch.object(inbox, '_send_text_kw', side_effect=lambda token, chat, text, *a, **k: out.append(text) or True):
            for text in texts:
                handled, found = inbox.call_plugins(text, 'x', CHAT, db_path=self.db)
                if isinstance(found, dict) and found.get('text'):
                    out.append(found['text'])
                self.assertTrue(handled, text)
        return out

    def test_words_and_buttons_find_the_card(self):
        self.shop()
        self.fake(simple('aa', steps=2), simple('bb'))
        self.assertIn('step 1/2', self.through('ivala emi cheyali?')[-1])
        self.assertIn('step 2/2', self.through('✅ Ayyindi (1/2)')[-1])
        self.assertIn('Pani bb', self.through(card.LATER)[-1])

    def test_every_question_reaches_its_own_answer(self):
        import today_answers
        self.shop()
        for _f, questions in today_answers.QUESTIONS:
            for text in questions:
                want = today_answers.answer(text, self.db, products_dir=self.home).split('\n')[0][:22]
                self.assertIn(want, self.through(text)[-1], text)

    @unittest.skipUnless(PATCHED, 'needs the handoff patch')
    def test_bare_today_and_link(self):
        self.assertFalse(inbox._daily_card(self.db))
        self.shop()
        self.assertTrue(inbox._daily_card(self.db))
        self.assertFalse(inbox._link_belongs_to_command('https://example.com/x', self.db))


if __name__ == '__main__':
    unittest.main()
