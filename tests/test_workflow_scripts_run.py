"""Run workflow entry points in fresh processes, with private disposable state.

The interpreter executes the actual __main__ blocks. Only network and package
installation are replaced; encryption, exports, backup and save checks are real.
"""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def workflow_scripts(root=ROOT):
    result = set()
    for name in ('agent.yml', 'publish.yml'):
        text = (root / '.github/workflows' / name).read_text()
        result.update(re.findall(r'\bpython3\s+([\w./-]+\.py)\b', text))
        # The last-green copy is selected by the workflow at runtime.
        if 'last_green.py' in text:
            result.add('tools/last_green.py')
    return result


class WorkflowScriptTests(unittest.TestCase):
    def test_every_workflow_script_executes_its_main_block(self):
        profiles = {
            'scripts/pages_preflight.py': [([], 0)],
            'scripts/db_crypt.py': [(['pack-products'], 0), (['encrypt'], 0),
                                    (['decrypt'], 0), (['unpack-products'], 0)],
            'status_card.py': [([], 0)],
            'state_store.py': [(['prepare-save'], 0), (['restore'], 0),
                               (['verify-local'], 0), (['needs-parts'], 0), (['prune'], 0)],
            'run_failure.py': [(['run', 'export', '--', sys.executable, 'export_status.py'], 0),
                               (['finish'], 0)],
            'llm_router.py': [(['health'], 0)],
            'secret_guard.py': [([], 0), (['--save'], 0)],
            'always_on.py': [(['gate', '--force', 'yes'], 0), (['report'], 0)],
            'tools/ci_test_plan.py': [(['--baseline-file', 'baseline.txt'], 0)],
            'tools/ci_install.py': [(['--skip-apt', '--retries', '1'], 0)],
            'tools/run_tests_chunked.py': [(['--tests-dir', 'tests', '--jobs', '1'], 0)],
            'tools/last_green.py': [(['prepare','--repo','history','--work','history-runtime'],0),
                (['select','--repo','history','--work','history-runtime','--outcome','failure','--baseline-file','baseline.txt'],0),
                (['restore-code','--repo','history','--work','history-runtime'],0)],
            'scheduler.py': [(['--dry-run'], 0)],
            'cloud_runner.py': [([], 0)],
            'telegram_inbox.py': [([], 0)],
            'content_export.py': [([], 0)],
            'product_builder.py': [(['--budget-seconds', '1'], 0)],
            # Missing token is a real refused probe, never a fake successful listing.
            'gumroad_autolist.py': [(['probe'], 1), (['run'], 0)],
            'export_status.py': [([], 0)],
            'tg_shorts.py': [(['--due'], 1)],          # OFF by default: no video tool is fetched
            'backup_check.py': [(['drill'], 0), ([], 0), (['--saved-products'], 0)],
            'cycle_safety.py': [(['--outcome', 'success', '--mode', 'current'], 0)],
            'sanitize_state.py': [([], 0)],
            'safety_codes.py': [([], 0)],
            'safety_keys.py': [(['check'], 0)],
            'safety_shadow.py': [(['judge', '--work', 'none', '--baseline-file', 'none'], 0)],
            'tools/safety_weekly.py': [([], 0)],
            'save_check.py': [([], 0)],
            'memory_chat.py': [([], 0)],               # OFF by default: nothing is sent
            'deploy_worker.py': [([], 0)],
            'listed_site.py': [([], 0)],
            # CXLB: an empty site checks clean; without a hosted key IndexNow is skipped (no network).
            'site_seo.py': [(['check', '--site', 'site'], 0), (['indexnow', '--site', 'site'], 0)],
            # An absent workflow artifact must fail closed, without a traceback.
            'autofix_retry.py': [(['receive'], 1)],
        }
        self.assertEqual(workflow_scripts(), set(profiles), 'New workflow script needs a real CLI profile')
        with tempfile.TemporaryDirectory(prefix='workflow-entry-') as folder:
            work = Path(folder)
            # Copy code only, never the checkout, encrypted state or owner settings.
            for pattern in ('*.py', 'scripts/*.py', 'tools/*.py', 'recipes/*.json', 'recipes/*.yaml', 'schedule.yaml', 'marketing/*.py', 'marketing/cubes/*/*'):
                for source in ROOT.glob(pattern):
                    target = work / source.relative_to(ROOT)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
            (work / 'config.json').write_text(json.dumps({'automation_mode': 'manual'}))
            hooks = work / 'hooks'
            hooks.mkdir()
            (hooks / 'sitecustomize.py').write_text(
                'import socket, subprocess\n'
                'def blocked(*a, **k): raise OSError("offline workflow fixture")\n'
                'socket.socket.connect = blocked\n'
                'socket.socket.connect_ex = blocked\n'
                'real_run = subprocess.run\n'
                'def run(cmd, *a, **k):\n'
                ' if isinstance(cmd, list) and "pip" in cmd:\n'
                '  return subprocess.CompletedProcess(cmd, 0, "installed fixture", "")\n'
                ' return real_run(cmd, *a, **k)\n'
                'subprocess.run = run\n')
            (work / 'tests').mkdir()
            (work / 'tests/__init__.py').write_text('')
            (work / 'tests/test_entry.py').write_text(
                'import unittest\nclass Entry(unittest.TestCase):\n'
                ' def test_fixture(self): self.assertEqual(2 + 2, 4)\n')
            (work / 'exported_content/products').mkdir(parents=True)
            (work / 'exported_content/products/fixture.txt').write_text('workflow backup evidence\n')
            runner = work / 'runner'
            runner.mkdir()
            env = {key: os.environ[key] for key in ('PATH', 'SYSTEMROOT') if key in os.environ}
            env.update(HOME=str(work), PYTHONPATH=os.pathsep.join((str(hooks), str(work))),
                       RUNNER_TEMP=str(runner), DB_KEY=secrets.token_urlsafe(32),
                       PYTHONDONTWRITEBYTECODE='1', RUN_STATUS='success')
            history=work/'history';history.mkdir()
            def git(*args):
                return subprocess.check_output(['git',*args],cwd=history,stderr=subprocess.PIPE).decode().strip()
            git('init','-q');git('config','user.name','workflow fixture');git('config','user.email','name@example.com')
            (history/'entry.py').write_text('VERSION = 1\n')
            git('add','entry.py');git('commit','-qm','good entry')
            (work/'baseline.txt').write_text(git('rev-parse','HEAD'))
            (history/'entry.py').write_text('VERSION = 2\n')
            git('commit','-qam','current entry')
            def run(script, args, code=0):
                result = subprocess.run([sys.executable, script, *args], cwd=work, env=env,
                                        capture_output=True, text=True, timeout=90)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, code, f'{script} {args}\n{output[-4000:]}')
                self.assertNotIn('Traceback (most recent call last)', output, output[-4000:])
                return output
            subprocess.run([sys.executable, '-c',
                            'import guardrails; guardrails.connect().close()'],
                           cwd=work, env=env, check=True)
            # Build an authentic matching encrypted backup before the workflow checks.
            run('scripts/db_crypt.py', ['pack-products'])
            run('scripts/db_crypt.py', ['encrypt'])
            for script, variants in profiles.items():
                for args, code in variants:
                    with self.subTest(script=script, args=args):
                        if script == 'backup_check.py' and args != ['drill']:
                            run('scripts/db_crypt.py', ['encrypt'])
                        run(script, args, code)
                        if script=='tools/last_green.py' and args[0]!='prepare':
                            self.assertEqual((history/'entry.py').read_text(),'VERSION = '+('1' if args[0]=='select' else '2')+'\n')
            status = json.loads((work / 'web/data/status.json').read_text())
            self.assertIn('generated_at', status)


if __name__ == '__main__':
    unittest.main()
