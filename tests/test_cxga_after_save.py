"""The day-after proof exercises real crypt/split/commit, with no live credentials."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from tools import after_save_rehearsal as rehearsal, ci_parity, ci_real_packs
import autofix
from tests.test_cxea_automerge import API, SHA


class RehearsalTests(unittest.TestCase):
    def test_refuses_primary_repository(self):
        with self.assertRaises(ValueError):
            rehearsal.disposable(Path(json.loads((ci_parity.ROOT.parent / 'source.json').read_text()))
                                 if (ci_parity.ROOT.parent / 'source.json').exists() else ci_parity.ROOT)

    @unittest.skipUnless(shutil.which('openssl'), 'OpenSSL required for real encrypted save')
    def test_real_encrypted_parts_pointer_commit_and_restore(self):
        import state_store
        from scripts import product_parts
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            repo = base / 'repo'
            repo.mkdir()
            (base / 'source.json').write_text(json.dumps(str(ci_parity.ROOT)))
            rehearsal.git(repo, 'init', '-q')
            (repo / 'code.py').write_text('print("hello")\n')
            (repo / state_store.ARCHIVE).write_bytes(b'old encrypted file')
            rehearsal.git(repo, 'add', 'code.py', state_store.ARCHIVE)
            rehearsal.git(repo, 'commit', '-qm', 'before save')
            products = base / 'products'
            for aid, kind in ci_real_packs.PACKS:
                folder = products / (str(aid) + '-' + kind)
                folder.mkdir(parents=True)
                (folder / 'README.txt').write_text('Buyer instructions')
                upload = products / 'upload' / folder.name
                upload.mkdir(parents=True)
                (upload / 'listing.txt').write_text('Buyer pack')
                with zipfile.ZipFile(upload / 'product.zip', 'w') as archive:
                    archive.writestr('README.txt', 'Buyer instructions')
            result = rehearsal.prepare(repo, products)
            self.assertEqual(result['packs'], 12)
            self.assertEqual(result['mode'], 'parts')
            self.assertFalse((repo / state_store.ARCHIVE).exists())
            self.assertEqual(state_store.restore_archive(repo), 'parts')
            self.assertTrue((repo / state_store.ARCHIVE).read_bytes().startswith(b'Salted__'))
            self.assertTrue((repo / 'agent_data.db.enc').read_bytes().startswith(b'Salted__'))
            tracked = rehearsal.git(repo, 'ls-files').splitlines()
            self.assertNotIn(state_store.ARCHIVE, tracked)
            self.assertIn(state_store.POINTER, tracked)
            self.assertIn(product_parts.PARTS_DIR + '/part-000', tracked)
            self.assertNotIn('agent_data.db', tracked)

    def test_full_parity_prepares_before_suite_and_runs_saved_cycles(self):
        source = Path(ci_parity.__file__).read_text()
        self.assertLess(source.index("'--prepare-only'"), source.index("'tools/run_tests_chunked.py'"))
        self.assertIn("'--cycles-only'", source)
        self.assertEqual(ci_parity.REHEARSALS[0][0], 'cycles')
        self.assertIn('ok = rehearsal(name, work, repo, hosted, env) and ok', source)

    def test_auto_fix_proof_requires_after_save(self):
        api = API()
        api.proof.pop('after_save', None)
        self.assertFalse(autofix.parity_proven(api, SHA))
        api.proof['after_save'] = True
        self.assertTrue(autofix.parity_proven(api, SHA))
