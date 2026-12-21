"""Real /files and callback integration with fake Telegram and official API client."""
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch, Mock
import guardrails
import gumroad_autolist as auto
import pack_upgrade
import telegram_inbox as inbox

OWNER = int('1234' '5678')


class Replacement(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.db = str(root/'robot.db')
        guardrails.connect(self.db).close()
        self.products = root/'products'
        self.folder = self.products/'upload'/'51-planner'
        self.folder.mkdir(parents=True)
        with zipfile.ZipFile(self.folder/'product.zip', 'w') as archive:
            archive.writestr('README.txt', 'Use the planner pages.')
        (self.folder/'listing.txt').write_text('Planner')
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(51,1,'2026-12-20','listed','product51','https://example.gumroad.com/l/planner51','paid','Planner')")
        with pack_upgrade.connect(self.db) as conn:
            conn.execute("INSERT INTO pack_upgrades VALUES(51,'2026-12-20','upgraded','how_to',10,'',0)")
        env = patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(OWNER), 'CHILLI_TEST': '1', 'CHILLI_PRODUCTS_DIR': str(self.products)})
        env.start()
        self.addCleanup(env.stop)

    def deliver(self, success=True):
        with patch('telegram_inbox.send_document', return_value=success) as send:
            ok, reply = inbox.call_plugins('/files 51', 'TEST', OWNER, self.db)
        self.assertTrue(ok)
        self.assertEqual(send.call_count, 1)
        return reply

    def done(self, reply, product):
        data = reply['keyboard']['inline_keyboard'][0][0]['callback_data']
        fake = Mock()
        fake.get_product.return_value = product
        with patch('gumroad_autolist.configured_token', return_value='TEST'), patch('gumroad_autolist.Client', return_value=fake), patch('telegram_inbox.send_text', return_value=True):
            text = inbox.handle_callback('TEST', OWNER, data, self.db)
        fake.get_product.assert_called_once_with('product51')
        return text

    def test_actual_zip_delivery_exact_link_and_api_name_size_confirmation(self):
        reply = self.deliver()
        self.assertIn('https://gumroad.com/products/planner51/edit', reply['text'])
        self.assertLessEqual(len(reply['text'].splitlines()), 5)
        size = (self.folder/'product.zip').stat().st_size
        text = self.done(reply, {'id': 'product51', 'files': [{'name': 'product.zip', 'size': size}]})
        self.assertIn('name/size match', text)
        self.assertIn('bytes check cheyalenu', text)
        import owner_todo
        self.assertIn(('upgrade', '51'), owner_todo._done(self.db))

    def test_missing_api_metadata_is_honest_owner_confirmation(self):
        text = self.done(self.deliver(), {'id': 'product51', 'name': 'Planner'})
        self.assertIn('meeru Done annaru', text)
        self.assertIn('verify cheyalenu', text)

    def test_mismatch_does_not_close_and_send_failure_has_no_receipt(self):
        reply = self.deliver(False)
        self.assertIn('send avvaledu', reply['text'])
        self.assertFalse(auto.get('replacement_delivery_51', {}, self.db))
        text = self.done(self.deliver(), {'id': 'product51', 'files': [{'name': 'old.zip', 'size': 1}]})
        self.assertIn('match kaaledu', text)
        self.assertFalse(auto.get('replacement_confirmed_51', {}, self.db))

    def test_size_limit_and_changed_zip_refuse_confirmation(self):
        with patch('tg_files.MAX_ZIP_SIZE_BYTES', 1):
            with patch('telegram_inbox.send_document') as send:
                ok, reply = inbox.call_plugins('/files 51', 'TEST', OWNER, self.db)
            send.assert_not_called()
            self.assertIn('size limit', reply['text'])
        reply = self.deliver()
        data = reply['keyboard']['inline_keyboard'][0][0]['callback_data']
        (self.folder/'product.zip').write_bytes(b'changed')
        with patch('telegram_inbox.send_text', return_value=True), patch('gumroad_autolist.Client') as client:
            text = inbox.handle_callback('TEST', OWNER, data, self.db)
        client.assert_not_called()
        self.assertIn('maarindi', text)
