"""Run known-good code without rolling back today's private state or Git HEAD."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# The workflow copies this file to $RUNNER_TEMP and runs it from there (so old code cannot replace it), where
# ROOT is not the repo. Lead fix push125 (runs #1079-#1087 stopped at "ModuleNotFoundError: state_paths"):
# look in the working folder (the repo) too, and keep a built-in copy so this control never depends on imports.
sys.path.insert(0, os.getcwd())
try:
    from state_paths import is_private_state
except ImportError:
    from pathlib import PurePosixPath

    def is_private_state(path):
        parts = PurePosixPath(str(path).replace('\\', '/')).parts
        return (any(part.startswith(('agent_data.db', 'products.tar.gz.enc', 'products.version'))
                    or part == '.scheduler_locks' for part in parts)
                or any(parts[i:i + 2] == ('web', 'data') and parts[i + 2].startswith('status.json')
                       for i in range(len(parts) - 2)))

# db_crypt: a smaller form of the saved database is on its way (state_store.DATABASE_MODE); older code must be able to open it.
INFRA = ('state_store.py', 'scripts/db_crypt.py', 'scripts/product_parts.py', 'cycle_safety.py', 'message_diet.py', 'atomic_state.py')
STATE = ('agent_data.db', 'agent_data.db-wal', 'agent_data.db-shm', 'agent_data.db.enc',
         'products.tar.gz.enc', 'products.tar.gz.enc.parts', 'products.version', 'exported_content', 'web/data/status.json', '.scheduler_locks')


def protected(name):
    return is_private_state(name) or any(name == p or name.startswith(p + '/') for p in STATE) or name.startswith(('.jobs/', '.git/'))


def git(repo, *args):
    return subprocess.check_output(['git', *args], cwd=repo)


def ensure_revision(repo, revision):
    """Fetch only an exact missing SHA; incomplete ancestry never counts as proof."""
    if not re.fullmatch('[0-9a-f]{40}', revision or ''):
        return False
    try:
        def run(*args):
            return subprocess.run(['git', *args], cwd=repo, capture_output=True,
                                  check=False, timeout=25)
        if run('cat-file', '-e', revision + '^{commit}').returncode == 0:
            return True
        if run('fetch', '--no-tags', '--filter=blob:none', '--depth=1', 'origin', revision).returncode != 0:
            return False
        return run('cat-file', '-e', revision + '^{commit}').returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def archive(repo, revision, target):
    """Only ordinary tracked code files; never extract links or private state."""
    names = []
    tracked = git(repo, 'ls-tree', '-r', '--name-only', '-z', revision).decode().split('\0')
    code = [name for name in tracked if name and not protected(name)]
    if not code:
        return names
    with tarfile.open(fileobj=io.BytesIO(git(repo, 'archive', revision, '--', *code))) as bundle:
        for entry in bundle:
            name = entry.name
            if protected(name) or not entry.isfile():
                continue
            if Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('Unsafe archive path')
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.extractfile(entry).read())
            path.chmod(entry.mode)
            names.append(name)
    return names


def copy_path(source, target):
    if source.is_dir():
        for child in source.rglob('*'):
            if child.is_file():
                copy_path(child, target / child.relative_to(source))
    elif source.is_file():
        content = source.read_bytes()
        # The same bytes are there already (nearly every file, every run): nothing to write. A link is always replaced.
        if target.is_symlink() or not target.is_file() or target.read_bytes() != content:
            target.parent.mkdir(parents=True, exist_ok=True)
            from atomic_state import write_bytes
            write_bytes(target, content)
        if target.stat().st_mode != source.stat().st_mode:
            shutil.copymode(source, target)


def remove(path):
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


def prepare(repo, work):
    work.mkdir(parents=True, exist_ok=False)
    names = archive(repo, 'HEAD', work / 'current')
    for name in STATE:
        copy_path(repo / name, work / 'state' / name)
    (work / 'manifest.json').write_text(json.dumps({'current': names, 'fallback': []}))


def reason_against(repo, baseline, state):
    """'' when the last good code may run in place of today's, else why not. A new good revision starts with a clean count."""
    if not ensure_revision(repo, baseline):
        return 'unavailable'
    try:
        newest = int(git(repo, 'show', '-s', '--format=%ct', 'HEAD').strip())
        older = int(git(repo, 'show', '-s', '--format=%ct', baseline).strip())
    except (ValueError, subprocess.CalledProcessError):
        return 'unavailable'
    if newest - older > 86400:
        return 'stale'
    if state.get('fallback_revision') not in (None, '', baseline):
        state['fallback_failures'] = 0
    return 'save failures' if int(state.get('fallback_failures', 0)) >= 2 else ''


def select(repo, work, outcome, baseline):
    """'current', 'fallback' (the tests of the new code failed) or 'waiting' (they are still being played: nobody is told)."""
    # Tests can mutate any state even on failure or timeout. Always restore the snapshot first.
    for name in STATE:
        remove(repo / name)
        copy_path(work / 'state' / name, repo / name)
    if outcome not in ('failure', 'waiting'):
        return 'current'
    import cycle_safety
    state_path = cycle_safety.path_for()
    state = cycle_safety.read(state_path)
    reason = reason_against(repo, baseline, state)
    if reason:
        if not state.get('current_override_notified'):
            # Persist before announcing; a failed state save cannot repeat the notice.
            state['current_override_notified'] = True
            state['current_override_reason'] = reason
            cycle_safety.write(state_path, state)
            # B12-U3: during a save incident the owner already has "Save aagindi ..." and will get
            # "Save malli OK" - the old third line about the old code not saving only confused the owner.
            if reason != 'save failures' and int(state.get('save_failures', 0)) < 2:
                cycle_safety.send_notice('Paatha manchi code dorakaledu — kotha code tho nadipistunna, emi poledu')
        return 'current'
    state['fallback_revision'] = baseline
    state.pop('current_override_notified', None)
    cycle_safety.write(state_path, state)
    manifest = json.loads((work / 'manifest.json').read_text())
    names = archive(repo, baseline, work / 'green')
    for name in set(manifest['current']) - set(names):
        remove(repo / name)
    for name in names:
        copy_path(work / 'green' / name, repo / name)
    # Storage transport must understand today's pointer even when older runtime code runs.
    for name in INFRA:
        copy_path(work / 'current' / name, repo / name)
    for parent in {Path(name).parent for name in names if name.endswith('.py')}:
        remove(repo / parent / '__pycache__')
    manifest['fallback'] = names
    (work / 'manifest.json').write_text(json.dumps(manifest))
    return 'fallback' if outcome == 'failure' else 'waiting'


def restore_code(repo, work):
    manifest = json.loads((work / 'manifest.json').read_text())
    for name in (set(manifest['fallback']) | set(INFRA)) - set(manifest['current']):
        remove(repo / name)
    for name in manifest['current']:
        copy_path(work / 'current' / name, repo / name)
    for parent in {Path(name).parent for name in manifest['current'] if name.endswith('.py')}:
        remove(repo / parent / '__pycache__')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'select', 'restore-code'))
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--outcome', default='success')
    parser.add_argument('--baseline-file', type=Path)
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.repo, args.work)
    elif args.action == 'restore-code':
        restore_code(args.repo, args.work)
    else:
        try:
            baseline = args.baseline_file.read_text().strip()
        except (OSError, AttributeError):
            baseline = ''
        mode = select(args.repo, args.work, args.outcome, baseline)
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
                output.write('mode=' + mode + '\n')
                output.write('revision=' + (baseline if mode in ('fallback', 'waiting') else git(args.repo, 'rev-parse', 'HEAD').decode().strip()) + '\n')
        print('Robot code: ' + mode)


if __name__ == '__main__':
    main()
