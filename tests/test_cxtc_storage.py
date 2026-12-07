import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import state_store as store
from tests.test_cxfa_state_store import API


class Storage(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.archive=self.root/store.ARCHIVE
        self.archive.write_bytes(b'encrypted test archive')
        self.api=API();self.client=store.GitHub('owner/repo','sample-test-token',self.api)

    def test_actual_health_reports_confirmed_dual_progress_and_failure_reason(self):
        for count in range(1,4):
            store.prepare_save(self.root,self.client)
            self.assertEqual(store.storage_line(self.root),f'Storage: release ✅; dual saves {count}/6')
        self.api.outage=True
        store.prepare_save(self.root,self.client)
        self.assertEqual(store.storage_line(self.root),'Storage: parts (Release upload confirm kaaledu)')
        self.assertEqual(json.loads((self.root/store.POINTER).read_text())['successful_saves'],0)

    def test_two_gb_limit_fails_before_any_api_call(self):
        with patch('state_store.MAX_ASSET_SIZE',self.archive.stat().st_size):
            pointer=store.prepare_save(self.root,self.client)
        self.assertEqual(pointer['release_error'],'asset size limit')
        self.assertIn('2 GB limit',store.storage_line(self.root))
        self.assertEqual(self.api.calls,[])

    def test_post_uses_json_accept_correct_upload_host_and_stream(self):
        store.prepare_save(self.root,self.client)
        post=next(row for row in self.api.calls if row[0]=='POST' and 'uploads.github.com' in row[1])
        self.assertTrue(post[1].startswith('https://uploads.github.com/repos/owner/repo/releases/7/assets?'))
        self.assertEqual(post[2]['Accept'],'application/vnd.github+json')
        self.assertEqual(post[2]['Content-type'],'application/octet-stream')
        self.assertEqual(post[3],120)
        self.assertTrue(self.api.assert_stream)

    def test_legacy_zero_counter_has_honest_health_and_owner_registry_reaches_it(self):
        (self.root/store.POINTER).write_text(json.dumps(dict(mode='parts',dual=True,successful_saves=0)))
        self.assertIn('paata save code',store.storage_line(self.root))
        import telegram_inbox
        messages=[]
        with patch('state_store.ROOT',self.root),patch('state_store.storage_line',return_value='Storage: parts (save record ledu)'),patch('telegram_inbox.send_text',side_effect=lambda token,chat,text,**kw:messages.append(text)),patch('daily_report._clock_status',return_value={}):
            telegram_inbox.call_plugins('/health','unused',int('1234' '5678'),db_path=str(self.root/'db'))
        self.assertTrue(any('Storage: parts' in text for text in messages))

    def test_committed_six_save_run_log_proves_release_only_and_parts_stop_growing(self):
        from tests.test_cx19_migration import MigrationTests
        case=MigrationTests();case.setUp();self.addCleanup(case.doCleanups)
        tree=None
        for number in range(1,9):
            pointer=case.save(number)
            current=case.git('rev-parse','HEAD:products.tar.gz.enc.parts')
            if number==6:tree=current
            if number>6:self.assertEqual(current,tree)
            self.assertEqual(pointer['successful_saves'],number)
            self.assertEqual(pointer['dual'],number<=6)
            print(f"Storage proof save {number}: successful_saves={pointer['successful_saves']} dual={pointer['dual']} mode={pointer['mode']}")
        self.assertEqual(store.storage_line(case.root),'Storage: release ✅')
