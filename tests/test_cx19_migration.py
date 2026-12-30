"""Six consecutive dual uploads, retained committed parts and paired rollback."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import state_store as store
from tests.test_cxfa_state_store import API


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.archive = self.root / store.ARCHIVE
        self.database = self.root / 'agent_data.db.enc'
        self.api = API(); self.client = store.GitHub('owner/repo', 'sample-token', self.api)
        self.git('init', '-q'); self.git('config', 'user.name', 'Test'); self.git('config', 'user.email', 'name@example.com')
        self.notices = []

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.DEVNULL).decode().strip()

    def save(self, number):
        self.archive.write_bytes(('encrypted products ' + str(number)).encode())
        self.database.write_bytes(('paired database ' + str(number)).encode())
        pointer = store.prepare_save(self.root, self.client, lambda text: self.notices.append(text) or True)
        paths = [store.POINTER, self.database.name]
        if pointer['dual']:
            paths.append('products.tar.gz.enc.parts')
        self.git('add', '-f', *paths); self.git('commit', '-qm', 'fixture save ' + str(number))
        return pointer

    def test_six_dual_saves_then_retained_parts_stop_changing(self):
        for number in range(1, 7):
            pointer = self.save(number)
            self.assertTrue(pointer['dual'])
            self.assertEqual(pointer['successful_saves'], number)
        before = self.git('rev-parse', 'HEAD:products.tar.gz.enc.parts')
        sixth = self.git('rev-parse', 'HEAD')
        pointer = self.save(7)
        self.assertFalse(pointer['dual'])
        self.assertEqual(pointer['last_parts']['revision'], sixth)
        self.assertEqual(before, self.git('rev-parse', 'HEAD:products.tar.gz.enc.parts'))
        self.save(8)
        self.assertEqual(self.notices, ['Products storage marindi ✅'])
        self.archive.unlink()
        self.assertEqual(store.restore_archive(self.root, self.client), 'release')
        self.assertEqual(self.archive.read_bytes(), b'encrypted products 8')

    def test_release_outage_waits_and_only_a_lost_file_brings_last_parts_with_its_exact_database(self):
        for n in range(1, 9):
            self.save(n)
        self.api.outage = True
        self.archive.unlink()
        with self.assertRaises(store.StoreAway):            # no answer: never go back two saves in time
            store.restore_archive(self.root, self.client)
        self.assertEqual(self.database.read_bytes(), b'paired database 8')
        self.api.outage, self.api.rows = False, []          # GitHub answers: the files are really gone
        self.assertEqual(store.restore_archive(self.root, self.client, previous=[]), 'last parts paired snapshot')
        self.assertEqual(self.archive.read_bytes(), b'encrypted products 6')
        self.assertEqual(self.database.read_bytes(), b'paired database 6')
        self.assertEqual(json.loads((self.root / store.POINTER).read_text())['successful_saves'], 6)

    def test_failed_upload_resets_streak_and_requires_six_more_dual_saves(self):
        for n in range(1, 6): self.save(n)
        self.api.outage = True
        pointer = self.save(6)
        self.assertEqual(pointer['successful_saves'], 0)
        self.assertTrue(pointer['dual'])
        self.api.outage = False
        for n in range(7, 13): self.assertTrue(self.save(n)['dual'])
        self.assertFalse(self.save(13)['dual'])

    def test_no_committed_rollback_pair_prevents_retiring_dual_writes(self):
        for n in range(8):
            self.archive.write_bytes(b'encrypted products')
            pointer = store.prepare_save(self.root, self.client)
        self.assertTrue(pointer['dual'])
        self.assertIsNone(pointer['last_parts'])

    def test_untrusted_counter_and_parts_cannot_authorize_a_switch_or_restore(self):
        self.archive.write_bytes(b'encrypted products')
        (self.root / store.POINTER).write_text(json.dumps({'successful_saves': '999'}))
        self.assertEqual(store.prepare_save(self.root, self.client)['successful_saves'], 1)
        for n in range(1, 9): self.save(n)
        self.api.outage = True
        (self.root / 'products.tar.gz.enc.parts/part-000').write_bytes(b'corrupt')
        before = self.database.read_bytes()
        with self.assertRaises((store.StoreError, ValueError)):
            store.restore_archive(self.root, self.client, previous=[])
        self.assertEqual(self.database.read_bytes(), before)

    def test_workflow_preserves_last_parts_without_staging_them_in_release_mode(self):
        from tests.test_cxde_workflow_order import parse_workflow
        steps = {s.get('name'): s for s in parse_workflow()['jobs']['cycle']['steps']}
        save = steps['Save state']['run']
        self.assertNotIn('git rm -r -q --cached', save)
        for name in ('Pack private products', 'Gumroad autolist and free traffic'):
            self.assertNotIn('product_parts.py split', steps[name]['run'])
        self.assertIn('state_store.py prepare-save', save)

    def test_production_card_queue_acceptance_marks_switch_once_without_direct_delivery(self):
        import guardrails
        for n in range(1, 7): self.save(n)
        notices = str(self.root / 'notices.db')
        sender = lambda text: store.queue_notice(text, notices)
        self.archive.write_bytes(b'encrypted release-only snapshot')
        pointer = store.prepare_save(self.root, self.client, sender)
        self.assertTrue(pointer['migration_notified'])
        store.prepare_save(self.root, self.client, sender)
        with guardrails.connect(notices) as conn:
            rows = conn.execute("SELECT text FROM message_events WHERE category='Products storage marindi'").fetchall()
        self.assertEqual(rows, [('Products storage marindi ✅',)])
