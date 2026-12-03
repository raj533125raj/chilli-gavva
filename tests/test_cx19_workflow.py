"""Opt-in real workflow migration in the existing sole disposable checkout."""
import io
import json
import os
from pathlib import Path
import secrets
import unittest
from unittest.mock import patch

from tests.test_cxfa_state_store import API


class PersistentAPI(API):
    """Official API-shaped encrypted asset fixture shared by workflow processes."""
    def __init__(self, directory):
        super().__init__()
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / 'metadata.json'
        if path.exists():
            saved = json.loads(path.read_text())
            self.rows, self.created = saved['rows'], saved['created']
            self.data = {a['id']: (self.directory / str(a['id'])).read_bytes() for a in self.rows}

    def __call__(self, request, timeout):
        from urllib.parse import urlsplit
        url = urlsplit(request.full_url)
        if url.hostname not in ('api.github.com', 'uploads.github.com') or '/releases' not in url.path:
            raise OSError('Only fixture Release API requests are allowed')
        result = super().__call__(request, timeout)
        for key, data in self.data.items():
            (self.directory / str(key)).write_bytes(data)
        (self.directory / 'metadata.json').write_text(json.dumps({'rows': self.rows, 'created': self.created}))
        return result


def install_release_fixture():
    """Called by the offline workflow's sitecustomize, never by production."""
    import types
    import urllib.request
    directory = os.environ['REHEARSAL_ASSETS']
    def request(req, timeout):
        return PersistentAPI(directory)(req, timeout)
    urllib.request.build_opener = lambda *args: types.SimpleNamespace(open=request)


@unittest.skipUnless(os.environ.get('CHILLI_MIGRATION_REHEARSAL') == '1', 'opt-in real workflow migration')
class WorkflowMigrationTests(unittest.TestCase):
    def test_three_workflow_cycles_switch_restore_and_rollback(self):
        from tools import workflow_rehearsal as rehearsal, after_save_rehearsal as saved
        import state_store
        repo = Path(__file__).resolve().parents[1]
        saved.disposable(repo)
        assets = repo.parent / 'migration-assets'
        client = state_store.GitHub('rehearsal/robot', secrets.token_urlsafe(24), PersistentAPI(assets))
        original_prepare, original_env, original_job = saved.prepare, rehearsal.offline_environment, rehearsal.run_job
        token = secrets.token_urlsafe(24)

        def prepare(root, products):
            result = original_prepare(root, products)
            state_store.restore_archive(root)
            # Five actual successful upload preparations/commits precede the
            # three real workflow cycles, so the first cycle is dual save six.
            for n in range(5):
                state_store.prepare_save(root, client)
                saved.git(root, 'add', '-f', state_store.POINTER, 'products.tar.gz.enc.parts')
                saved.git(root, 'commit', '-qm', 'fixture successful dual save ' + str(n + 1))
            return result

        def environment(root, work, moment):
            env = original_env(root, work, moment)
            env['REHEARSAL_ASSETS'] = str(assets)
            with (work / 'workflow-hooks/sitecustomize.py').open('a') as stream:
                stream.write('from tests.test_cx19_workflow import install_release_fixture\ninstall_release_fixture()\n')
            return env

        states = []
        def job(document, root, env, context, logs, **kwargs):
            context['secrets']['GITHUB_TOKEN'] = token
            result = original_job(document, root, env, context, logs, **kwargs)
            if document is jobs_cycle[0]:
                states.append(json.loads((repo / state_store.POINTER).read_text()))
            return result

        jobs_cycle = [None]
        original_jobs = rehearsal.workflow_jobs
        def jobs(*args, **kwargs):
            result = original_jobs(*args, **kwargs); jobs_cycle[0] = result['cycle']; return result

        with patch.object(saved, 'prepare', prepare), patch.object(rehearsal, 'offline_environment', environment), \
                patch.object(rehearsal, 'run_job', job), patch.object(rehearsal, 'workflow_jobs', jobs):
            reports = rehearsal.rehearse(repo, repo.parent / 'real-products', variants=('normal',))
        self.assertEqual(len(reports), 3)
        self.assertTrue(states[0]['dual'])
        self.assertFalse(states[1]['dual'])
        self.assertFalse(states[2]['dual'])
        self.assertEqual([p['successful_saves'] for p in states], [6, 7, 8])
        client = state_store.GitHub('rehearsal/robot', token, PersistentAPI(assets))
        (repo / state_store.ARCHIVE).unlink(missing_ok=True)
        self.assertEqual(state_store.restore_archive(repo, client), 'release')
        self.assertEqual(state_store.restore_archive(repo, None, previous=[]), 'last parts paired snapshot')
        pointer = json.loads((repo / state_store.POINTER).read_text())
        self.assertEqual(pointer['successful_saves'], 6)
        saved.cycles(repo)
        print('MIGRATION WORKFLOW: 3 actual saves; dual six -> release seven/eight; Release restore; paired parts rollback; AFTER SAVE 3 cycles OK')
