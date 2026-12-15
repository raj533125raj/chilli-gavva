import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import product_builder as pb
import product_pipeline as pipeline
import sell_ready as ready
from tools.sell_proof import spec_for


class ReadinessCacheTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / pb.build_product(spec_for('sheets'), 1, str(self.root))
        self.pack = pipeline.prepare_upload(self.source.name, str(self.root))
        ready.clear_cache()
        self.addCleanup(ready.clear_cache)

    def test_reused_report_equals_full_gate_and_callers_cannot_mutate_cached_result(self):
        expected = ready._evaluate_pack_uncached(self.pack)
        with patch.object(ready, '_evaluate_pack_uncached', wraps=ready._evaluate_pack_uncached) as check:
            first = ready.evaluate_pack(self.pack)
            self.assertEqual(first, expected)
            first['checks']['pack_files']['score'] = -1
            first['hard_fails'].append('Caller changed this copy')
            self.assertEqual(ready.evaluate_pack(self.pack), expected)
            self.assertEqual(check.call_count, 1)

    def test_same_size_corrupt_zip_with_restored_mtime_rechecks_every_gate(self):
        with patch.object(ready, '_evaluate_pack_uncached', wraps=ready._evaluate_pack_uncached) as check:
            before = ready.evaluate_pack(self.pack)
            self.assertEqual(before['status'], ready.STATUS_SELLABLE)
            path = self.pack / 'product.zip'
            original, stamp = path.read_bytes(), path.stat()
            path.write_bytes(b'XX' + original[2:])
            os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            after = ready.evaluate_pack(self.pack)
            self.assertEqual(check.call_count, 2)
            self.assertEqual(after, ready._evaluate_pack_uncached(self.pack))
            self.assertEqual(after['status'], ready.STATUS_NOT_YET)

    def test_source_and_new_marketing_files_invalidate_independently(self):
        marketing = self.root / 'marketing'
        with patch.object(ready, '_evaluate_pack_uncached', wraps=ready._evaluate_pack_uncached) as check:
            ready.evaluate_pack(self.pack, marketing)
            ready.evaluate_pack(self.pack, marketing)
            self.assertEqual(check.call_count, 1)
            source_readme = self.source / 'README.md'
            source_readme.write_text(source_readme.read_text() + '\nPersonal record note.\n')
            ready.evaluate_pack(self.pack, marketing)
            self.assertEqual(check.call_count, 2)
            folder = marketing / self.pack.name
            folder.mkdir(parents=True)
            (folder / 'blog.md').write_text('A personal record guide.')
            result = ready.evaluate_pack(self.pack, marketing)
            self.assertEqual(check.call_count, 3)
            self.assertEqual(result, ready._evaluate_pack_uncached(self.pack, marketing))
