"""Three-save migration, release outage recovery and parsed workflow ordering."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
import state_store as store
from tests.test_cxfa_state_store import API
from tests.test_cxde_workflow_order import parse_workflow, yaml, RUBY
import tests.test_cxfa_state_store as cxfa_state_store_tests
from tests.only_own import only_own_tests


@only_own_tests
class Migration(cxfa_state_store_tests.StateStore):
    def saved_pair(self, send=None):
        def git(*args):
            return subprocess.check_output(['git', *args], cwd=self.root)
        if not (self.root / '.git').exists():
            git('init', '-q'); git('config', 'user.name', 'Test')
            git('config', 'user.email', 'name@example.com')
        pointer = store.prepare_save(self.root, self.client, send)
        (self.root / 'agent_data.db.enc').write_bytes(b'paired fixture database')
        git('add', '-f', store.POINTER, 'agent_data.db.enc', 'products.tar.gz.enc.parts')
        git('commit', '-qm', 'fixture paired save')
        return pointer

    def test_six_dual_saves_then_release_and_one_notice(self):
        sent = []
        send = lambda text: sent.append(text) or True
        for n in range(1, 9):
            pointer = self.saved_pair(send)
            self.assertEqual(pointer['successful_saves'], n)
            self.assertEqual(pointer['dual'], n <= 6)
        self.assertEqual(sent, ['Products storage marindi ✅'])
        self.assertTrue((self.root / 'products.tar.gz.enc.parts/SHA256').exists())

    def test_outage_after_migration_resets_consecutive_dual_saves(self):
        for _ in range(7): self.saved_pair()
        self.api.outage = True; self.archive.write_bytes(b'changed during API outage')
        pointer = self.saved_pair()
        self.assertEqual(pointer['mode'], 'parts'); self.assertTrue(pointer['dual'])
        self.assertEqual(pointer['successful_saves'], 0)
        self.archive.unlink()
        self.assertEqual(store.restore_archive(self.root, None), 'parts')
        self.api.outage = False
        for n in range(1, 7):
            pointer = self.saved_pair()
            self.assertEqual(pointer['successful_saves'], n)
            self.assertTrue(pointer['dual'])
        pointer = self.saved_pair()
        self.assertEqual(pointer['mode'], 'release'); self.assertFalse(pointer['dual'])

    def test_size_alarm_once_and_failed_notification_retries(self):
        sent=[]
        descriptor=store.publish_archive(self.archive,self.client)
        descriptor['size']=1536*1024*1024+1
        with patch.object(store,'publish_archive',return_value=descriptor), patch('scripts.product_parts.split'):
            store.prepare_save(self.root,self.client,lambda text: False)
            for _ in range(2): store.prepare_save(self.root,self.client,lambda text: sent.append(text) or True)
        self.assertEqual(sum('size' in text for text in sent),1)
    def test_verified_local_archive_is_not_overwritten_by_old_parts(self):
        from scripts import product_parts
        product_parts.split(str(self.archive),str(self.root/product_parts.PARTS_DIR))
        self.archive.write_bytes(b'new verified release'); self.publish()
        self.assertTrue(store.verify_local(self.root))
        self.assertEqual(self.archive.read_bytes(),b'new verified release')
    def test_pruning_keeps_current_even_if_reusing_an_older_asset(self):
        old=self.publish()
        for n in range(4):
            self.archive.write_bytes(('new version '+str(n)).encode());self.publish()
        store.prune(self.client,current=old['asset'])
        self.assertIn(old['asset'],[a['name'] for a in self.api.rows])
        self.assertEqual(len(self.api.rows),3)


@unittest.skipUnless(yaml is not None or RUBY,'YAML parser required')
class Wiring(unittest.TestCase):
    def test_download_precedes_db_and_tests_precede_unpack(self):
        jobs=parse_workflow()['jobs'];steps=jobs['cycle']['steps']
        by={s.get('name'):s for s in steps};names=list(by)
        self.assertLess(names.index('Restore verified products snapshot'),names.index('Open the database'))
        self.assertLess(names.index('Run tests first'),names.index('Unpack private products'))
        self.assertEqual(set(by['Restore verified products snapshot']['env']),{'GITHUB_TOKEN'})
        save=by['Save state']['run']
        self.assertLess(save.index('state_store.py prepare-save'),save.index('db_crypt.py encrypt'))
        self.assertLess(save.index('db_crypt.py encrypt'),save.index('git commit'))
        self.assertLess(save.index('push_state.sh'),save.index('state_store.py prune'))
        self.assertNotIn('git rm -r -q --cached --ignore-unmatch',save)
        self.assertIn('products.version',save)
        self.assertIn('state_store.py needs-parts',save)
        self.assertNotIn('git add products.tar.gz.enc\n',save)
        recovery=next(s['run'] for s in jobs['recovery_inbox']['steps'] if 'push_state.sh' in s.get('run',''))
        self.assertLess(recovery.index('state_store.py restore'),recovery.index('db_crypt.py decrypt'))
        self.assertIn('git add products.version',recovery)
        for script in (save,recovery):
            r=subprocess.run(['bash','-n'],input=script,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
    def test_publish_restores_with_read_token_before_decrypt(self):
        from tests.test_cxde_workflow_order import ROOT
        text=(ROOT/'.github/workflows/publish.yml').read_text()
        self.assertLess(text.index('state_store.py restore'),text.index('db_crypt.py decrypt'))
        self.assertIn('contents: read',text)
        self.assertEqual(text.count('secrets.GITHUB_TOKEN'),2)


class StorageDuringFallback(unittest.TestCase):
    def test_current_storage_reader_survives_an_older_green_revision(self):
        from tests.test_cxea_last_green import Fallback
        from tools import last_green as green
        fixture=Fallback('test_private_files_never_in_code_snapshot')
        fixture.setUp(); self.addCleanup(fixture.doCleanups)
        (fixture.repo/'state_store.py').write_text('current pointer reader')
        fixture.git('add','state_store.py');fixture.git('commit','-qm','storage reader')
        # Rebuild the fixture snapshot to include the newly committed reader.
        green.remove(fixture.work);green.prepare(fixture.repo,fixture.work)
        green.select(fixture.repo,fixture.work,'failure',fixture.baseline)
        self.assertEqual((fixture.repo/'state_store.py').read_text(),'current pointer reader')
        self.assertEqual((fixture.repo/'app.py').read_text(),'green')
        green.restore_code(fixture.repo,fixture.work)
        self.assertEqual(fixture.git('diff','--name-only'),'')
