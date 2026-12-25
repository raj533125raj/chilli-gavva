"""Official release transport, streaming, checksum and paired fallback evidence."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError
from unittest.mock import patch
import state_store as store
from scripts import product_parts

store.PAUSE = 0     # the stand-in GitHub answers at once, nobody has to wait for it


class API:
    def __init__(self):
        self.rows = []
        self.data = {}
        self.calls = []
        self.created = False
        self.outage = False
        self.incomplete = False
    def __call__(self, request, timeout):
        from urllib.parse import urlsplit, parse_qs
        url = urlsplit(request.full_url)
        method, path = request.method, url.path
        self.calls.append((method, request.full_url, dict(request.header_items()), timeout))
        if self.outage:
            raise OSError('not available')
        if method == 'GET' and path.endswith('/tags/robot-state'):
            if not self.created:
                raise HTTPError(request.full_url, 404, 'missing', {}, None)
            result = {'id': 7}
        elif method == 'POST' and path.endswith('/releases'):
            self.created = True
            self.body = json.loads(request.data)
            result = {'id': 7}
        elif method == 'GET' and path.endswith('/7/assets'):
            result = self.rows
        elif method == 'POST' and url.netloc == 'uploads.github.com':
            self.assert_stream = hasattr(request.data, 'read')
            raw = request.data.read()
            query = parse_qs(url.query)
            asset = {'id': len(self.rows) + 1, 'name': query['name'][0], 'size': len(raw),
                     'label': query['label'][0], 'state': 'starter' if self.incomplete else 'uploaded',
                     'created_at': str(len(self.rows))}
            self.rows.append(asset)
            self.data[asset['id']] = raw
            result = asset
        elif method == 'GET' and '/releases/assets/' in path:
            return io.BytesIO(self.data[int(path.rsplit('/', 1)[1])])
        elif method == 'DELETE':
            self.rows = [a for a in self.rows if a['id'] != int(path.rsplit('/', 1)[1])]
            return io.BytesIO()
        else:
            raise AssertionError((method, url))
        return io.BytesIO(json.dumps(result).encode())


class StateStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.archive = self.root / store.ARCHIVE
        self.archive.write_bytes(b'encrypted sample archive')
        self.api = API()
        self.client = store.GitHub('owner/repo', 'sample-test-token', self.api)
    def publish(self):
        pointer = store.publish_archive(self.archive, self.client)
        (self.root / store.POINTER).write_text(json.dumps(pointer))
        return pointer
    def test_stream_upload_create_list_dedup_and_verified_download(self):
        pointer = self.publish()
        self.assertTrue(self.api.assert_stream)
        self.assertEqual(self.api.body['tag_name'], 'robot-state')
        self.assertEqual(pointer['sha256'], hashlib.sha256(self.archive.read_bytes()).hexdigest())
        store.publish_archive(self.archive, self.client)
        self.assertEqual(len(self.api.rows), 1)
        self.archive.unlink()
        self.assertEqual(store.restore_archive(self.root, self.client), 'release')
        self.assertEqual(self.archive.read_bytes(), b'encrypted sample archive')
        downloads = [c for c in self.api.calls if '/releases/assets/' in c[1]]
        self.assertEqual(downloads[0][2]['Accept'], 'application/octet-stream')
        self.assertIn('https://uploads.github.com/repos/owner/repo/releases/7/assets?name=products-', self.api.calls[3][1])
    def test_keep_newest_three_product_assets_only_after_save(self):
        for n in range(5):
            self.archive.write_bytes(('encrypted version ' + str(n)).encode()); self.publish()
        self.api.rows.append({'id': 80, 'name': 'owner-notes.txt'})
        store.prune(self.client)
        self.assertEqual(sorted(a['id'] for a in self.api.rows), [3,4,5,80])
    def test_bad_download_never_replaces_existing_file(self):
        pointer = self.publish(); self.api.data[1] = b'damaged'
        before = self.archive.read_bytes()
        with self.assertRaisesRegex(store.StoreError, 'checksum'):
            store.download_checked(pointer, self.client, self.archive)
        self.assertEqual(self.archive.read_bytes(), before)
        self.assertFalse(Path(str(self.archive) + '.downloading').exists())
    def test_checksum_mismatch_uses_previous_with_its_database(self):
        old = self.publish()
        self.archive.write_bytes(b'new encrypted archive'); self.publish()
        self.api.data[2] = b'corruption'
        (self.root / 'agent_data.db.enc').write_bytes(b'new database')
        result = store.restore_archive(self.root, self.client, previous=[(old, b'paired old database')])
        self.assertEqual(result, 'previous paired snapshot')
        self.assertEqual((self.root/'agent_data.db.enc').read_bytes(), b'paired old database')
        self.assertEqual(self.archive.read_bytes(), b'encrypted sample archive')
    def test_outage_uses_matching_parts(self):
        self.publish()
        product_parts.split(str(self.archive), str(self.root/product_parts.PARTS_DIR), part_bytes=8)
        self.api.outage = True; self.archive.unlink()
        self.assertEqual(store.restore_archive(self.root, self.client, previous=[]), 'parts')
    def test_outage_without_parts_refuses_and_no_pointer_created_on_upload_failure(self):
        self.api.outage = True
        with self.assertRaises(store.StoreError): store.publish_archive(self.archive,self.client)
        self.assertFalse((self.root/store.POINTER).exists())
        self.api.outage = False; self.publish(); self.api.outage = True
        with self.assertRaises(store.StoreError): store.restore_archive(self.root,self.client,previous=[])
    def test_wrong_parts_cannot_be_paired_with_current_database(self):
        self.publish(); self.archive.write_bytes(b'other archive')
        product_parts.split(str(self.archive),str(self.root/product_parts.PARTS_DIR))
        self.api.outage = True
        with self.assertRaisesRegex(store.StoreError, 'match the database'):
            store.restore_archive(self.root,self.client,previous=[])
    def test_incomplete_upload_is_refused(self):
        self.api.incomplete = True
        with self.assertRaisesRegex(store.StoreError,'incomplete'): self.publish()
        with self.assertRaisesRegex(store.StoreError,'incomplete'): self.publish()
    def test_redirect_drops_authorization_outside_github(self):
        import urllib.request
        request = urllib.request.Request('https://api.github.com/asset',headers={'Authorization':'Bearer sample'})
        redirected = store.SafeRedirect().redirect_request(request,None,302,'',{},'https://release-assets.githubusercontent.com/signed')
        self.assertIsNone(redirected.get_header('Authorization'))
        with self.assertRaises(store.StoreError):
            store.SafeRedirect().redirect_request(request,None,302,'',{},'http://example.com/asset')
    def test_previous_snapshot_reads_paired_git_blobs(self):
        import subprocess
        def git(*args):return subprocess.check_output(['git',*args],cwd=self.root)
        git('init','-q'); git('config','user.name','Test');git('config','user.email','name@example.com')
        old=self.publish(); (self.root/'agent_data.db.enc').write_bytes(b'old DB')
        git('add',store.POINTER,'agent_data.db.enc');git('commit','-qm','old pair')
        self.archive.write_bytes(b'new archive');self.publish();(self.root/'agent_data.db.enc').write_bytes(b'new DB')
        git('add',store.POINTER,'agent_data.db.enc');git('commit','-qm','new pair')
        self.assertEqual(list(store.previous_snapshots(self.root)),[(old,b'old DB')])
