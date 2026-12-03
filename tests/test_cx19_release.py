"""The fake API enforces GitHub's JSON upload response negotiation."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError
import state_store as store
from tests.test_cxfa_state_store import API


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / store.ARCHIVE).write_bytes(b'encrypted test snapshot')
        self.api = API()
        def strict(request, timeout):
            if request.method == 'POST' and request.host == 'uploads.github.com':
                if request.get_header('Accept') != 'application/vnd.github+json':
                    raise HTTPError(request.full_url, 406, 'JSON required', {}, None)
                self.assertEqual(request.get_header('Content-type'), 'application/octet-stream')
                self.assertEqual(int(request.get_header('Content-length')), len(request.data.read()))
                request.data.seek(0)
                self.assertGreaterEqual(timeout, 120)
            return self.api(request, timeout)
        self.client = store.GitHub('owner/repo', 'sample-token', strict)

    def test_dual_save_uses_json_upload_and_reports_real_success(self):
        pointer = store.prepare_save(self.root, self.client)
        self.assertTrue(pointer['release_ok'])
        self.assertEqual(pointer['successful_saves'], 1)
        self.assertIn('Release OK', store.health_line(self.root))
        (self.root / store.ARCHIVE).unlink()
        self.assertEqual(store.restore_archive(self.root, self.client), 'release')

    def test_failure_is_honest_and_does_not_leak_api_body(self):
        def forbidden(request, timeout):
            raise HTTPError(request.full_url, 403, 'private response body', {}, None)
        self.client.transport = forbidden
        pointer = store.prepare_save(self.root, self.client)
        self.assertFalse(pointer['release_ok'])
        self.assertEqual(pointer['release_error'], 'HTTP 403')
        self.assertEqual(pointer['successful_saves'], 0)
        self.assertEqual(store.health_line(self.root), 'Products: Release HTTP 403; parts backup')
        self.assertNotIn('private', (self.root / store.POINTER).read_text())

    def test_starter_asset_can_be_retried_instead_of_permanent_failure(self):
        self.api.incomplete = True
        self.assertFalse(store.prepare_save(self.root, self.client)['release_ok'])
        self.api.incomplete = False
        self.assertTrue(store.prepare_save(self.root, self.client)['release_ok'])
        self.assertTrue(any(method == 'DELETE' for method, *_ in self.api.calls))

    def test_missing_credentials_remain_visible(self):
        store.prepare_save(self.root)
        self.assertIn('credentials unavailable', store.health_line(self.root))
