"""R1-PATH-C: sales questions in the owner's own spellings get the real count; actions still open /sell."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import guardrails
import gumroad_autolist as auto
import owner_talk
import sales_ledger
import sales_question
import telegram_inbox as inbox
import tg_listed

NOW = dt.datetime(2026, 12, 22, 6, 23, tzinfo=dt.timezone.utc)
CHAT = str(int('1234' '5678'))
QUESTIONS = ['epati varaku enni sell chesavu', 'enni ammav', 'sales entha', 'emaina ammindha', 'how many sold',
             'ippati varaku enni ammavu', 'enni ammamu', 'enni ammudayyayi', 'enni sales vachayi', 'sales enni',
             'sales vachaya', 'sales emaina vachaya', 'okkati aina ammindha', 'ammindha', 'emaina sale ayyindha',
             'yenni ammav', 'entha sales ayyayi', 'motham sales enni', 'total sales', 'sales count', 'any sales',
             'how many sales', 'how many did you sell', 'evaraina konnara sales vachindha', 'enni orders vachayi',
             'enni products ammudayyayi', 'enni packs sell ayyayi', 'inka okkati kuda ammaleda sales unnaya',
             'Enni ammesav?', 'sales jarigaya']
NOT_QUESTIONS = ['sell cheyyi', 'sell chey', 'pack 3 sell chey', '/sell', '/sales', 'sales week', 'sales today', 'sales',
                 'pack 5 ki 2 sales Etsy', 'sale pack 3 Gumroad', 'moodo pack sell chey', 'ee roju ammadaniki em cheyali',
                 'enni packs sell cheyali', 'sell test enni rojulu', 'amma ela undi', 'enni drafts unnayi', 'sales undo',
                 'sales ela penchali', 'price entha']


class Sales(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        self.sent = []
        with guardrails.connect(self.db) as conn:
            for aid in (31, 32, 33):
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft','A','{}','approved')", (aid,))
        for aid in (31, 32, 33):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/pack-{aid}', self.db, NOW)
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT, CHILLI_PRODUCTS_DIR=str(Path(temp.name) / 'p')))

    def ask(self, text):
        """The whole inbox path: a real update from the owner chat, fake Telegram."""
        self.sent.clear()
        update = {'update_id': 1, 'message': {'message_id': 1, 'chat': {'id': int(CHAT)}, 'text': text}}
        with patch.object(inbox, 'send_text', side_effect=lambda t, c, text, *a, **k: self.sent.append(str(text)) or True):
            inbox.process_updates('fake', CHAT, db_path=self.db, _worker_update=update)
        return '\n'.join(self.sent)

    def test_every_spelling_gets_the_real_count(self):
        for text in QUESTIONS:
            with self.subTest(text):
                self.assertTrue(sales_question.asks(text))
                reply = self.ask(text)
                self.assertIn('Ippati varaku 0 sales', reply)
                self.assertIn('3 products live', reply)
                self.assertIn('Sales ni aaputunnadi: Autolist OFF', reply)
                self.assertLessEqual(len(reply.splitlines()), 5)
                self.assertEqual(sum(x.startswith('Next:') for x in reply.splitlines()), 1)
                self.assertTrue(reply.splitlines()[-1].startswith('Next:'))

    def test_actions_notes_and_reports_keep_their_meaning(self):
        for text in NOT_QUESTIONS:
            self.assertFalse(sales_question.asks(text), text)
        self.assertIn('/sell', owner_talk.action_hint('sell cheyyi')['text'])
        self.assertIn('/sell', self.ask('sell cheyyi'))

    def test_real_sales_are_counted(self):
        sales_ledger.record_sale('31', 'Gumroad', 2, NOW, db_path=self.db)
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)
        reply = self.ask('enni ammav')
        self.assertIn('Ippati varaku 2 ammudayyayi', reply)
        self.assertNotIn('Autolist OFF', reply)


if __name__ == '__main__':
    unittest.main()
