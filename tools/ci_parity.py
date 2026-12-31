"""Run the GitHub suite in one isolated checkout without owner state or packages."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from state_paths import is_private_state

CLOCKS = ('2026-11-23T19:45:00+00:00', '2026-11-23T01:15:00+00:00',
          '2026-11-23T07:00:00+00:00', '2026-11-29T06:30:00+00:00')


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd)


def private_state(name):
    return is_private_state(name)


def sync_checkout(work):
    work = Path(work).resolve()
    if work == ROOT or ROOT in work.parents:
        raise ValueError('Parity workspace must be outside the repository')
    work.mkdir(parents=True, exist_ok=True)
    marker = work / 'source.json'
    if marker.exists() and json.loads(marker.read_text()) != str(ROOT):
        raise ValueError('Workspace belongs to another source')
    repo = work / 'repo'
    if repo.exists():
        origin = git('remote', 'get-url', 'origin', cwd=repo).decode().strip()
        if Path(origin).resolve() != ROOT:
            raise ValueError('Refusing to overwrite an unrelated checkout')
    else:
        subprocess.run(['git', 'clone', '--local', '--no-hardlinks', '--quiet', str(ROOT), str(repo)], check=True)
    marker.write_text(json.dumps(str(ROOT)))
    # Discard only this clone's old private fixture bytes before changing its index.
    # This also removes ignored plaintext left by a previous rehearsal cycle.
    for path in list(repo.iterdir()) + [repo / 'web/data/status.json']:
        if private_state(path.relative_to(repo)):
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            elif path.exists() or path.is_symlink():
                path.unlink()
    git('fetch', '--quiet', str(ROOT), 'HEAD', cwd=repo)
    git('update-ref', 'HEAD', git('rev-parse', 'HEAD').decode().strip(), cwd=repo)
    git('read-tree', 'HEAD', cwd=repo)
    names = git('ls-files', '-z').decode().split('\0')
    names += git('ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')
    for name in names:
        if not name or name.startswith(('.jobs/', '.git/')):
            continue
        dest = repo / name
        if private_state(name):
            result = subprocess.run(['git', 'show', 'HEAD:' + name], cwd=ROOT, capture_output=True)
            if result.returncode == 0:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(result.stdout)
        elif (ROOT / name).is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, dest)
        elif dest.is_file():
            dest.unlink()
    return repo


def sensitive_modules(repo):
    """Discover clock/calendar users throughout the test tree, including helpers."""
    modules = []
    for path in sorted((Path(repo) / 'tests').glob('test_*.py')):
        tree = ast.parse(path.read_text())
        if any(isinstance(n, ast.Call) and (
            isinstance(n.func, ast.Attribute) and n.func.attr in
            {'now', 'utcnow', 'today', 'time', 'strftime', 'localtime', 'gmtime', 'timestamp', 'process_time', 'perf_counter'} or
            isinstance(n.func, ast.Attribute) and re.search(r'(today|now|clock|daily|morning|due)', n.func.attr) or
            isinstance(n.func, ast.Name) and re.search(r'(today|now|clock|daily|morning|due)', n.func.id)
        ) for n in ast.walk(tree)) or path.name == 'test_cxaa_clock_safety.py':
            modules.append('tests.' + path.stem)
    return modules


def clean_env(work, python):
    home, tmp = Path(work) / 'home', Path(work) / 'tmp'
    home.mkdir(exist_ok=True)
    tmp.mkdir(exist_ok=True)
    return dict(HOME=str(home), TMPDIR=str(tmp), PATH=os.pathsep.join(
        [str(python.parent), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/bin']),
        TZ='UTC', CHILLI_TEST='1', GITHUB_ACTIONS='true', CI='true',
        # push138: without these two the robot thinks it is NOT on GitHub, and clock texts behaved differently there.
        RUNNER_ENVIRONMENT='github-hosted', GITHUB_RUN_ID='1',
        PYTHONNOUSERSITE='1', PYTHONUNBUFFERED='1', PYTHONHASHSEED='0', CHILLI_TEST_JOBS='4', LANG='en_US.UTF-8')


def like_github(work, repo, env):
    """The environment of the tests (not of the rehearsals): also the names, processors and disk of GitHub's machine."""
    from tools import test_github
    return dict(test_github.names(work, repo), **env)


def left_alone(work):
    """No test may write into the files that belong to the real run (GITHUB_OUTPUT, GITHUB_STEP_SUMMARY ...)."""
    from tools import test_github
    found = test_github.written(work)
    if found:
        print('GITHUB FILES: written by tests: ' + ', '.join(sorted(found)), flush=True)
    return not found


def fingerprint(path):
    import hashlib
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


FIXTURE_DB = '''
import json, sqlite3, sys
import guardrails, gumroad_autolist as auto, tg_listed
db = sys.argv[1]
with guardrails.connect(db) as conn:
    for aid in (901, 902):
        conn.execute("INSERT OR IGNORE INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')",
                     (aid, 'Real-looking pack %d' % aid))
for aid in (901, 902):
    tg_listed.set_listed(aid, 'https://example.gumroad.com/l/real%d' % aid, db)
for key, value in (('enabled', True), ('probe', {'ok': True}), ('public_channel', '@real_channel'), ('site_auto', True),
                   ('youtube_auto', True), ('pages_catalog', 'real-digest')):
    auto.put(key, value, db)
from marketing import team
team.set_on('pinterest', False, db)
'''


def github_like(work, repo, python, env):
    """Plant what a GitHub runner really has: RUNNER_TEMP run state + the real database file in the repo root."""
    runner = Path(work) / 'runner-temp'
    runner.mkdir(exist_ok=True)
    state = runner / 'robot-failure-state.json'
    state.write_text(json.dumps({'consecutive_failures': 3, 'last_successful_run': '2026-11-20T01:00:00+00:00',
                                 'last_run_failed_step': 'tests', 'status': 'failure'}))
    (runner / 'failure.txt').write_text('tests failed in the previous run\n')
    database = Path(repo) / 'agent_data.db'
    if database.exists():
        database.unlink()
    fixture_env = {k: v for k, v in env.items() if k != 'CHILLI_TEST'}
    subprocess.run(['env', '-i', *[k + '=' + v for k, v in fixture_env.items()], str(python), '-c', FIXTURE_DB, str(database)],
                   cwd=repo, check=True)
    env['RUNNER_TEMP'] = str(runner)
    print('GITHUB-LIKE ENV: RUNNER_TEMP=' + str(runner) + ' + lived-in agent_data.db in the repo root', flush=True)
    return {path: fingerprint(path) for path in (state, runner / 'failure.txt', database)}


def run_checked(cmd, env, cwd, log):
    with Path(log).open('w') as stream:
        result = subprocess.run(['env', '-i', *[k+'='+v for k,v in env.items()], *cmd],
                                cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
    return result.returncode == 0


# Rehearsals after the tests: name, log file, lines shown, command. The first two and the last work inside the checkout itself.
WORKFLOW = ('tools/workflow_rehearsal.py', '--repo', '{repo}', '--products', '{products}')
REHEARSALS = (
    ('cycles', 'after-save-cycles.log', 8, ('tools/after_save_rehearsal.py', '--repo', '{repo}', '--cycles-only')),
    # S1-M-1: older code with today's INFRA files (what the fallback runs) must still make the cards, save and restore.
    ('mix', 'fallback-mix.log', 12, ('tools/fallback_mix_check.py',)),
    ('sell', 'sell-rehearsal.log', 8, ('tools/sell_rehearsal.py',)),
    ('big16', 'big16-sell-day.log', 10, ('tools/big16_rehearsal.py',)),
    # Real robot runs, in four parts: together they kept one of the twelve machines busy for twenty minutes.
    ('workflow', 'workflow-rehearsal.log', 10, WORKFLOW + ('--variant', 'days')),
    ('workflow_timeout', 'workflow-timeout.log', 10, WORKFLOW + ('--variant', 'timeout')),
    ('workflow_wait', 'workflow-wait.log', 10, WORKFLOW + ('--variant', 'wait')),
    ('workflow_go', 'workflow-go.log', 10, WORKFLOW + ('--variant', 'go')),
)


def rehearsal(name, work, repo, python, env):
    """Run one of them and show the end of its log. True when it passed."""
    _name, log, lines, command = next(row for row in REHEARSALS if row[0] == name)
    places = {'repo': str(repo), 'products': str(Path(work) / 'real-products')}
    ok = run_checked([str(python), *(part.format(**places) for part in command)], env, repo, Path(work) / log)
    print('\n'.join((Path(work) / log).read_text().splitlines()[-lines:]), flush=True)
    return ok


def setup(work):
    """-> (repo, python, env): the clean checkout with Pillow and twelve real packs, as every part of the run needs it."""
    repo = sync_checkout(work)
    venv = work / 'venv'
    python = venv / 'bin/python3'
    if not python.exists():
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True)
    workflow = (ROOT / '.github/workflows/agent.yml').read_text()
    pillow = re.search(r'Pillow==[0-9.]+', workflow).group()
    subprocess.run([str(python), '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', pillow], check=True)
    hosted = work / 'hostedtoolcache/Python/3.11/x64/bin/python3'
    hosted.parent.mkdir(parents=True, exist_ok=True)
    if not hosted.is_symlink():
        hosted.symlink_to(python)
    shutil.copy2(venv / 'pyvenv.cfg', hosted.parent.parent / 'pyvenv.cfg')
    library = hosted.parent.parent / 'lib'
    if not library.exists():
        library.symlink_to(venv / 'lib', target_is_directory=True)
    env = clean_env(work, hosted)
    env["PYTHONPATH"] = os.pathsep.join((str(repo), str(repo / "tests")))
    subprocess.run([str(hosted), '-c', 'import PIL, mockups, sys; assert mockups.available(); assert "hostedtoolcache" in sys.executable; print(sys.executable, "Pillow", PIL.__version__)'],
                   cwd=repo, env=env, check=True)
    subprocess.run([str(hosted), "tools/ci_real_packs.py", str(work / "real-products")],
                   cwd=repo, env=env, check=True)
    return repo, hosted, env


def check_packs(work, repo, python, env):
    subprocess.run([str(python), "tools/ci_real_packs.py", "--check", str(Path(work) / "real-products")],
                   cwd=repo, env=env, check=True)


def saved_state(work, repo, python, env):
    """The checkout as it looks after a real save: encrypted state, no plain files."""
    subprocess.run([str(python), 'tools/after_save_rehearsal.py', '--repo', str(repo),
                    '--products', str(Path(work) / 'real-products'), '--prepare-only'],
                   cwd=repo, env=env, check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parent = os.environ.get('RUNNER_TEMP') or ('/private/tmp' if sys.platform == 'darwin' else tempfile.gettempdir())
    parser.add_argument('--workspace', default=str(Path(parent) / 'chilli-ci-parity'))
    parser.add_argument('--modules', nargs='+', help='Focused unittest modules; always includes the three guards')
    parser.add_argument('--github-like', action='store_true',
                        help='Like a GitHub runner: RUNNER_TEMP with a failure-state file and a lived-in agent_data.db '
                             'in the repo root; fails when any test changed them')
    parser.add_argument('--share', help='Only this part of everything, for example 3/12 (tools/ci_shares.py)')
    parser.add_argument('--items', type=Path, help='Only the parts named in this file')
    parser.add_argument('--answer', type=Path, help='Where a share writes its result')
    args = parser.parse_args(argv)
    if (args.share or args.items) and not args.answer:
        parser.error('a share needs --answer')
    work = Path(args.workspace).resolve()
    try:
        repo, hosted, env = setup(work)
        if args.modules:
            modules = list(dict.fromkeys(args.modules + ['tests.test_r22_markdown_currency', 'tests.test_secret_guard', 'tests.test_autofix_control_copy']))
            log = work / 'focused.log'
            ok = run_checked([str(hosted), '-m', 'unittest', *modules], like_github(work, repo, env), repo, log)
            check_packs(work, repo, hosted, env)
            print('\n'.join(log.read_text().splitlines()[-18:]), flush=True)
            print('CI PARITY FOCUSED: ' + ('PASS' if ok else 'FAIL'), flush=True)
            return 0 if ok else 1
        saved_state(work, repo, hosted, env)
        if args.share or args.items:
            from tools import ci_shares
            parts = json.loads(args.items.read_text()) if args.items else ci_shares.share(args.share, repo)
            rows = ci_shares.play(parts, work, repo, hosted, env)
            ci_shares.write(args.answer, {'rows': rows})
            red = [row['part'] for row in rows if not row['ok']]
            print(f'SHARE: {len(rows)} parts, {len(red)} red ' + ', '.join(red[:5]), flush=True)
            return 0
        # Plant the runner state after the prepare step (which builds its own repo state on purpose).
        planted = github_like(work, repo, hosted, env) if args.github_like else {}
        ok = run_checked([str(hosted), 'tools/run_tests_chunked.py', '--jobs', '4', '--report', str(work/'chunk-times.json'),
                          '--record', str(work/'test-map.json')], like_github(work, repo, env), repo, work / 'full.log')
        print('\n'.join((work / 'full.log').read_text().splitlines()[-18:]), flush=True)
        modules = sensitive_modules(repo)
        for moment in CLOCKS:
            log = work / ('clock-' + moment[11:16].replace(':', '') + '.log')
            passed = run_checked([str(hosted), 'tools/ci_clock.py', *modules], dict(like_github(work, repo, env), CI_PARITY_NOW=moment), repo, log)
            print(f'UTC {moment[11:16]}: {len(modules)} clock-sensitive modules; ' +
                  '\n'.join(log.read_text().splitlines()[-5:]), flush=True)
            if not passed:
                print('Details: ' + str(log), flush=True)
            ok = passed and ok
        ok = left_alone(work) and ok
        if planted:
            # The unit-test stages are over: no test may have changed the runner state or the repo database.
            # (The rehearsals below act like real workflow steps and are allowed to write them.)
            changed = [str(path) for path, digest in planted.items() if fingerprint(path) != digest]
            print('GITHUB-LIKE ENV: ' + ('tests left the planted RUNNER_TEMP state and repo agent_data.db unchanged'
                                         if not changed else 'CHANGED by tests: ' + ', '.join(changed)), flush=True)
            ok = ok and not changed
        check_packs(work, repo, hosted, env)
        for name, *_rest in REHEARSALS:
            ok = rehearsal(name, work, repo, hosted, env) and ok
        print('CI PARITY: ' + ('PASS' if ok else 'FAIL'), flush=True)
        return 0 if ok else 1
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('Parity setup failed: ' + str(exc), file=sys.stderr)
        print('CI PARITY: FAIL')
        return 1


if __name__ == '__main__':
    sys.exit(main())
