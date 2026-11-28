"""Final large-archive proof and read-only / transactional recovery boundaries."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import product_parts
import state_store as store
from tests import test_cxfa_state_store as fixtures


class FinalArchive(unittest.TestCase):
    def test_fake_130_mib_archive_splits_below_github_limit_and_joins_exactly(self):
        with tempfile.TemporaryDirectory() as temp:
            archive=Path(temp)/store.ARCHIVE;parts=Path(temp)/product_parts.PARTS_DIR
            with archive.open('wb') as stream:
                for _ in range(130):stream.write(b'fake encrypted archive'.ljust(1024*1024,b'X'))
            self.assertEqual(archive.stat().st_size,130*1024*1024)
            digest=store.sha256(archive)
            names=product_parts.split(archive,parts)
            self.assertEqual(len(names),3)
            self.assertTrue(all((parts/name).stat().st_size<=45*1024*1024 for name in names))
            archive.unlink();self.assertTrue(product_parts.join(archive,parts))
            self.assertEqual(store.sha256(archive),digest)
            print('FAKE ARCHIVE: 130 MiB; 3 parts <=45 MiB; split/join SHA256 MATCH')
    def test_failed_paired_install_restores_original_files_and_refuses_fallback(self):
        case=fixtures.StateStore('test_bad_download_never_replaces_existing_file')
        case.setUp();self.addCleanup(case.doCleanups)
        old=case.publish();case.archive.write_bytes(b'new archive');case.publish()
        database=case.root/'agent_data.db.enc';database.write_bytes(b'current DB')
        product_parts.split(case.archive,case.root/product_parts.PARTS_DIR)
        before={p:p.read_bytes() for p in (case.archive,database,case.root/store.POINTER)}
        case.api.data[2]=b'corrupt current asset'
        original=store.os.replace;failed=[False]
        def replace(source,target):
            if Path(source).name.endswith('.pair-stage') and Path(target).name==store.POINTER and not failed[0]:
                failed[0]=True;raise OSError('fake install failure')
            return original(source,target)
        with patch.object(store.os,'replace',side_effect=replace):
            with self.assertRaisesRegex(store.StoreError,'could not be installed'):
                store.restore_archive(case.root,case.client,previous=[(old,b'old paired DB')])
        self.assertEqual(before,{p:p.read_bytes() for p in before})
    def test_download_does_not_create_a_release_with_read_only_credentials(self):
        case=fixtures.StateStore('test_outage_uses_matching_parts');case.setUp();self.addCleanup(case.doCleanups)
        case.publish();product_parts.split(case.archive,case.root/product_parts.PARTS_DIR)
        case.api.created=False;case.api.calls.clear()
        self.assertEqual(store.restore_archive(case.root,case.client,previous=[]),'parts')
        self.assertFalse(any(method=='POST' for method,*_ in case.api.calls))
    def test_malformed_release_metadata_falls_back_to_parts_without_a_remote_pointer(self):
        case=fixtures.StateStore('test_incomplete_upload_is_refused');case.setUp();self.addCleanup(case.doCleanups)
        with patch.object(case.client,'release',return_value={}):
            pointer=store.prepare_save(case.root,case.client)
        self.assertEqual(pointer['mode'],'parts')
        self.assertEqual(store.restore_archive(case.root,case.client),'parts')
    def test_alarm_uses_decimal_gigabyte_threshold(self):
        case=fixtures.StateStore('test_incomplete_upload_is_refused');case.setUp();self.addCleanup(case.doCleanups)
        pointer=case.publish();pointer['size']=1_500_000_001
        sent=[]
        with patch.object(store,'publish_archive',return_value=pointer),patch.object(product_parts,'split'):
            store.prepare_save(case.root,case.client,lambda text:sent.append(text) or True)
        self.assertEqual(sum('size' in text for text in sent),1)


class ReadOnlyReport(unittest.TestCase):
    def test_reading_progress_never_creates_a_build_ledger_or_changes_pack_count_source(self):
        import guardrails
        import product_pipeline
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'fresh.db')
            guardrails.connect(db).close()
            for _ in range(2):
                self.assertEqual(product_pipeline.build_progress(db)['built_today'],0)
                with guardrails.connect(db) as conn:
                    self.assertIsNone(conn.execute("SELECT name FROM sqlite_master WHERE name='product_builds'").fetchone())

    def test_build_completion_timestamp_is_utc_even_when_local_clock_is_ist(self):
        import datetime as dt
        import types
        import product_builder
        utc=dt.datetime(2026,11,27,23,30,tzinfo=dt.timezone.utc)
        class Clock(dt.datetime):
            @classmethod
            def now(cls,tz=None):
                return utc.astimezone(tz) if tz else dt.datetime(2026,11,28,5)
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'clock.db')
            with patch.object(product_builder,'datetime',types.SimpleNamespace(datetime=Clock,timezone=dt.timezone)):
                product_builder._record(db,1,'built','1-clock')
            with product_builder.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT ts FROM product_builds').fetchone()[0],'2026-11-27T23:30:00')


class MigratedSaveDetection(unittest.TestCase):
    def test_ignored_archive_file_change_is_detected_against_committed_pointer(self):
        import subprocess
        import save_check
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            def git(*args):return subprocess.check_output(['git',*args],cwd=root)
            git('init','-q');git('config','user.name','Test');git('config','user.email','name@example.com')
            archive=root/store.ARCHIVE;archive.write_bytes(b'encrypted archive first version')
            digest=store.sha256(archive)
            (root/store.POINTER).write_text(json.dumps({'asset':'products-'+digest[:16]+'.tar.gz.enc',
                                                       'sha256':digest,'size':archive.stat().st_size}))
            (root/'.gitignore').write_text('/products.tar.gz.enc\n/products.tar.gz.enc.parts/\n')
            git('add',store.POINTER,'.gitignore');git('commit','-qm','paired pointer fixture')
            self.assertFalse(save_check.other_changed(str(root)))
            archive.write_bytes(b'encrypted archive other version')
            self.assertEqual(git('status','--porcelain'),b'')
            self.assertTrue(save_check.other_changed(str(root)))


class RetainedPairReferences(unittest.TestCase):
    def test_previous_distinct_asset_survives_many_quiet_counter_saves(self):
        import subprocess
        case=fixtures.StateStore('test_bad_download_never_replaces_existing_file')
        case.setUp();self.addCleanup(case.doCleanups)
        def git(*args):return subprocess.check_output(['git',*args],cwd=case.root)
        git('init','-q');git('config','user.name','Test');git('config','user.email','name@example.com')
        store.prepare_save(case.root,case.client)
        database=case.root/'agent_data.db.enc';database.write_bytes(b'old paired DB')
        git('add',store.POINTER,'agent_data.db.enc');git('commit','-qm','first pair')
        first=git('rev-parse','HEAD').decode().strip()
        case.archive.write_bytes(b'new encrypted archive')
        for n in range(6):
            pointer=store.prepare_save(case.root,case.client)
            database.write_bytes(('new DB '+str(n)).encode())
            git('add',store.POINTER,'agent_data.db.enc');git('commit','-qm','quiet pointer counter')
        self.assertEqual(pointer['previous'][0]['revision'],first)
        self.assertEqual(len(pointer['previous']),1)
        case.api.data[2]=b'bad newest asset'
        self.assertEqual(store.restore_archive(case.root,case.client),'previous paired snapshot')
        self.assertEqual(database.read_bytes(),b'old paired DB')
        self.assertEqual(case.archive.read_bytes(),b'encrypted sample archive')
