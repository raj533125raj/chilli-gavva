"""Y2 endless list: the last small wrong changes that no test noticed (docs/Y2-MUTANTS.md)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import backup_check
import claim_check
import control_inbox
import design_review
import guardrails
import gumroad_api
import price_writer
import product_pipeline


class LastOnes(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_a_backup_that_is_only_a_header_is_empty_and_one_byte_more_is_opened(self):
        (self.root / 'products.tar.gz.enc').write_bytes(b'x' * 40)
        for size, words in ((16, 'empty'), (17, 'open/match')):
            (self.root / 'agent_data.db.enc').write_bytes(b'x' * size)
            with self.assertRaisesRegex(backup_check.BackupError, words):
                backup_check.verify(self.root, {'DB_KEY': 'a made-up key for this test only'})

    def test_a_line_with_one_sentence_keeps_its_spaces_and_empty_lines_stay(self):
        text, removed = claim_check.check('  One idea.\n\nTwo ideas. Three ideas.', {}, {})
        self.assertEqual((text, removed), ('One idea.\n\nTwo ideas. Three ideas.', []))

    def test_a_signed_order_needs_a_text_as_its_number_used_once(self):
        record = dict.fromkeys(control_inbox.SIGNED_FIELDS, 'x')
        key = 'a made-up key for this test only'
        for nonce in ('', 'n' * 201, ['n'], 7):
            record.update(id='abc-123', target='abc-123', nonce=nonce)
            with mock.patch.object(control_inbox, '_valid_id', return_value=True):
                signed = dict(record, signature=control_inbox._digest(control_inbox._signed(record), key))
                self.assertEqual(control_inbox._reason(signed, key, 0), 'invalid nonce', nonce)
        record['nonce'] = 'once'
        for stamp in ('yesterday', '2026-12-24', 20261224, ['2026-12-24T10:00:00Z']):
            record['created_at'] = stamp
            with mock.patch.object(control_inbox, '_valid_id', return_value=True):
                signed = dict(record, signature=control_inbox._digest(control_inbox._signed(record), key))
                self.assertEqual(control_inbox._reason(signed, key, 0), 'invalid time', stamp)

    def test_the_weekly_limit_of_ai_calls_follows_its_setting(self):
        for value, limit in (('7', '7'), ('', '2500')):
            shown = subprocess.run([sys.executable, '-c', 'import guardrails; print(guardrails.DEFAULT_WEEKLY_CAP)'], capture_output=True, text=True,
                                   cwd=Path(guardrails.__file__).parent, env={**os.environ, 'LLM_WEEKLY_CAP': value}, check=True).stdout.strip()
            self.assertEqual(shown, limit)

    def test_a_file_with_one_byte_is_a_file(self):
        path = self.root / 'one.zip'
        client = gumroad_api.Client('made-up')
        for data, words in ((b'', 'file ledu'), (b'1', 'fields levu')):
            path.write_bytes(data)
            with mock.patch.object(client, '_request', return_value={}), self.assertRaisesRegex(gumroad_api.APIError, words):
                client.upload_file(path)

    def test_the_private_price_file_is_never_written_through_a_link(self):
        real, link = self.root / 'real.json', self.root / 'listing-profile.private.json'
        real.write_text(json.dumps({'price_cents': 1}))
        os.symlink(real, link)
        with mock.patch.object(design_review, 'pack_folder', return_value=str(self.root)):
            price_writer._remember(1, 2, None, None)
        self.assertTrue(link.is_symlink())
        self.assertEqual(json.loads(real.read_text()), {'price_cents': 1})

    def test_a_draft_that_failed_often_enough_waits_behind_the_others(self):
        db = str(self.root / 'robot.db')
        with product_pipeline.connect(db) as conn:
            for aid, fails in ((1, product_pipeline.STUCK_AFTER), (2, product_pipeline.STUCK_AFTER - 1)):
                conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,'2026-12-01','public_draft','Draft','{}','approved')", (aid,))
                conn.execute("INSERT INTO product_deliveries(approval_id,status,fails) VALUES(?,'failed',?)", (aid, fails))
        self.assertEqual([row['id'] for row in product_pipeline.pending(db, str(self.root / 'products'))], [2, 1])


if __name__ == '__main__':
    unittest.main()
