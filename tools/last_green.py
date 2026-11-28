"""Run known-good code without rolling back today's private state or Git HEAD."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
INFRA = ('state_store.py', 'scripts/product_parts.py')
STATE = ('agent_data.db', 'agent_data.db-wal', 'agent_data.db-shm', 'agent_data.db.enc',
         'products.tar.gz.enc', 'products.tar.gz.enc.parts', 'products.version', 'exported_content', 'web/data/status.json', '.scheduler_locks')


def protected(name):
    return any(name == p or name.startswith(p + '/') for p in STATE) or name.startswith(('.jobs/', '.git/'))


def git(repo, *args):
    return subprocess.check_output(['git', *args], cwd=repo)


def archive(repo, revision, target):
    """Only ordinary tracked code files; never extract links or private state."""
    names = []
    with tarfile.open(fileobj=io.BytesIO(git(repo, 'archive', revision))) as bundle:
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
        shutil.copytree(source, target, dirs_exist_ok=True)
    elif source.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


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


def select(repo, work, outcome, baseline):
    # Tests can mutate any state even on failure or timeout. Always restore the snapshot first.
    for name in STATE:
        remove(repo / name)
        copy_path(work / 'state' / name, repo / name)
    if outcome != 'failure':
        return 'current'
    if not re.fullmatch('[0-9a-f]{40}', baseline):
        raise ValueError('No last-green revision available')
    git(repo, 'cat-file', '-e', baseline + '^{commit}')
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
    return 'fallback'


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
        print('Robot code: ' + mode)


if __name__ == '__main__':
    main()
