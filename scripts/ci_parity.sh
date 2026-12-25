#!/usr/bin/env bash
# One shallow disposable checkout; evidence survives successful cleanup.
set -euo pipefail
cd "$(dirname "$0")/.."
exec "${CI_PARITY_PYTHON:-python3.11}" - "$@" <<'PY'
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from tools import ci_parity as parity

MIN_FREE = 15 * 1024 ** 3
original_sync = parity.sync_checkout


def shallow_checkout(work):
    work = Path(work).resolve()
    root = parity.ROOT.resolve()
    if work == root or root in work.parents or work in root.parents:
        raise ValueError('Parity workspace must be outside the repository')
    # Check before cloning or copying any data, even on a focused invocation.
    parent = work
    while not parent.exists():
        parent = parent.parent
    if shutil.disk_usage(parent).free < MIN_FREE:
        raise ValueError('Parity needs at least 15 GB free disk; free space before retrying')
    marker = work / 'source.json'
    if work.exists() and (not marker.is_file() or json.loads(marker.read_text()) != str(root)):
        raise ValueError('Refusing an unowned parity workspace')
    work.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps(str(root)))
    repo = work / 'repo'
    if repo.is_symlink():
        raise ValueError('Refusing a symlink parity checkout')
    if repo.exists():
        # Only this marked disposable checkout is replaced. No source history is copied.
        shutil.rmtree(repo)
    subprocess.run(['git', 'clone', '--depth', '1', '--single-branch', '--no-tags', '--quiet',
                    root.as_uri(), str(repo)], check=True)
    # The legacy overlay verifies a filesystem origin. It fetches the same HEAD
    # already present here, then copies working code without copying live state.
    subprocess.run(['git', 'remote', 'set-url', 'origin', str(root)], cwd=repo, check=True)
    return original_sync(work)


parity.sync_checkout = shallow_checkout
arguments = sys.argv[1:]
prepare_only = '--prepare-workspace' in arguments
if prepare_only:
    arguments.remove('--prepare-workspace')
parent = os.environ.get('RUNNER_TEMP') or ('/private/tmp' if sys.platform == 'darwin' else tempfile.gettempdir())
work = Path(parent) / 'chilli-ci-parity'
if '--workspace' in arguments:
    work = Path(arguments[arguments.index('--workspace') + 1])
for argument in arguments:
    if argument.startswith('--workspace='):
        work = Path(argument.split('=', 1)[1])
work = work.resolve()
# One parity invocation per source, including invocations with another workspace.
lock_path = Path(tempfile.gettempdir()) / 'chilli-ci-parity.lock'
with lock_path.open('a+') as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('CI PARITY: FAIL — another parity workspace is active', file=sys.stderr)
        sys.exit(1)
    lock.seek(0)
    previous = lock.read().strip()
    if previous and Path(previous).resolve() != work and (Path(previous) / 'source.json').exists():
        print('CI PARITY: FAIL — reuse the retained workspace: ' + previous, file=sys.stderr)
        sys.exit(1)
    lock.seek(0); lock.truncate(); lock.write(str(work)); lock.flush()
    if prepare_only:
        try:
            print(shallow_checkout(work))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print('CI PARITY: FAIL — ' + str(exc), file=sys.stderr)
            sys.exit(1)
        sys.exit(0)
    result = parity.main(arguments)
    if result == 0:
        evidence = work.with_name(work.name + '-evidence')
        evidence.mkdir(exist_ok=True)
        for pattern in ('*.log', '*times.json', 'test-map.json'):
            for path in work.glob(pattern):
                shutil.copy2(path, evidence / path.name)
        if json.loads((work / 'source.json').read_text()) != str(parity.ROOT):
            raise ValueError('Workspace ownership changed; refusing cleanup')
        shutil.rmtree(work)
        print('Passing workspace removed; evidence: ' + str(evidence), flush=True)
    else:
        print('Failed workspace retained: ' + str(work), flush=True)
    sys.exit(result)
PY
