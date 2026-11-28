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
    def test_alarm_uses_decimal_gigabyte_threshold(self):
        case=fixtures.StateStore('test_incomplete_upload_is_refused');case.setUp();self.addCleanup(case.doCleanups)
        pointer=case.publish();pointer['size']=1_500_000_001
        sent=[]
        with patch.object(store,'publish_archive',return_value=pointer),patch.object(product_parts,'split'):
            store.prepare_save(case.root,case.client,lambda text:sent.append(text) or True)
        self.assertEqual(sum('size' in text for text in sent),1)
