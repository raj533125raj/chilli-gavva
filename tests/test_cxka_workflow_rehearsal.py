import json
import os
from pathlib import Path
import subprocess
import tempfile
import shutil
import unittest
from unittest.mock import patch
from tools import workflow_rehearsal as w


class WorkflowRehearsal(unittest.TestCase):
    def test_every_workflow_copied_python_script_is_standalone(self):
        jobs = w.workflow_jobs(w.ROOT / '.github/workflows/agent.yml')
        import re
        copies = []
        for job in jobs.values():
            for step in job['steps']:
                copies.extend(re.findall(r'\bcp\s+(\S+\.py)\s+"?\$RUNNER_TEMP/([^"\s]+)', step.get('run','')))
        self.assertTrue(copies)
        for source, name in copies:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp) / name
                shutil.copyfile(w.ROOT / source, dest)
                result = subprocess.run([os.sys.executable,str(dest),'--help'],cwd=tmp,
                    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')},capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr.decode())

    def test_auto_fix_rejects_proof_without_complete_workflow_rehearsal(self):
        import autofix
        from tests.test_cxea_automerge import API, SHA
        api = API()
        self.assertTrue(autofix.parity_proven(api,SHA))
        for proof in (None, {'cycles':1,'variants':['normal']}, {'cycles':3,'variants':['normal','sunday']}):
            api.proof['workflow_rehearsal'] = proof
            self.assertFalse(autofix.parity_proven(api,SHA))

    def test_every_actual_run_block_is_read_verbatim(self):
        jobs = w.workflow_jobs(w.ROOT / '.github/workflows/agent.yml')
        text = (w.ROOT / '.github/workflows/agent.yml').read_text()
        for job in jobs.values():
            for step in job['steps']:
                if 'run' in step and '\n' in step['run']:
                    for line in step['run'].splitlines():
                        if line: self.assertIn('          ' + line, text)
        self.assertGreater(len(jobs['cycle']['steps']), 35)
        saving = [step for step in jobs['recovery_inbox']['steps'] if 'push_state.sh' in step.get('run', '')]
        self.assertEqual([step['name'] for step in saving], ['Handle owner buttons even while the main tests are failing'])

    def test_actions_condition_defaults_and_values(self):
        ctx = {'steps': {'x': {'outcome': 'failure', 'outputs': {'yes': 'true'}}}, '_failed': True}
        self.assertFalse(w.enabled("steps.x.outputs.yes == 'true'", ctx))
        self.assertTrue(w.enabled("always() && steps.x.outcome != 'success'", ctx))
        self.assertTrue(w.enabled("!cancelled()", ctx))
        self.assertEqual(w.expand("${{ steps.missing.outputs.x || 'full' }}", ctx), 'full')
        with self.assertRaises(ValueError): w.expression('__import__("os")', ctx)

    def test_shell_outputs_continuation_failure_and_always(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logs = root / 'logs'; logs.mkdir()
            job = {'steps': [
                {'id': 'a', 'name': 'outputs', 'run': 'echo yes=true >> "$GITHUB_OUTPUT"'},
                {'name': 'continued', 'run': 'exit 2', 'continue-on-error': True},
                {'name': 'conditional', 'if': "steps.a.outputs.yes == 'true'", 'run': 'true'},
                {'name': 'bad', 'run': 'printf "bad-step\\n"; exit 3'},
                {'name': 'skip', 'run': 'exit 4'},
                {'name': 'finish', 'if': 'always()', 'run': 'true'}]}
            result = w.run_job(job, root, dict(os.environ, RUNNER_TEMP=tmp), {}, logs)
            self.assertEqual(result['result'], 'failure')
            self.assertEqual([s['outcome'] for s in result['steps']],
                             ['success', 'failure', 'success', 'failure', 'skipped', 'success'])

    def test_offline_child_refuses_network_and_has_no_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = w.offline_environment(w.ROOT, Path(tmp), '2026-11-29T06:30:00+00:00')
            self.assertFalse(any('TOKEN' in k or 'KEY' in k for k in env))
            process = subprocess.run([str(Path(env['PATH'].split(os.pathsep)[0])/'python3'), '-c',
                'import socket; socket.create_connection(("example.com",443))'], env=env, capture_output=True)
            self.assertNotEqual(process.returncode, 0)
            self.assertIn(b'network forbidden', process.stderr)

    def test_missing_inbox_credentials_fail_live_but_are_safe_in_dry_mode(self):
        import telegram_inbox
        with patch.object(telegram_inbox, 'run', return_value={'configured': False}):
            with patch.dict(os.environ, {'GITHUB_ACTIONS': 'true', 'CHILLI_DRY_RUN': ''}):
                with self.assertRaises(SystemExit): telegram_inbox.main([])
            with patch.dict(os.environ, {'GITHUB_ACTIONS': 'true', 'CHILLI_DRY_RUN': '1'}):
                telegram_inbox.main([])


if __name__ == '__main__': unittest.main()
