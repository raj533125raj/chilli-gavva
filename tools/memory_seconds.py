#!/usr/bin/env python3
"""Seconds of every part of the Save state step at real size (Y1-J), with made-up data and a stand-in GitHub.

  python3 tools/memory_seconds.py --stage ~/th-stage --database day.db --products folder [--mb 330] [--code other-checkout]

The stage (a small repository with one committed save, about four times --mb on the disk) is made once and used again.
The commands are the ones of agent.yml, in its order; only the push goes to a local repository. --code runs the scripts of
another checkout on the same stage, to compare before and after.
"""
import argparse
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
KEY = 'made up for the stopwatch only'
PARTS = (('sanitize', '{py} sanitize_state.py'), ('secret guard', '{py} secret_guard.py --save'),
         ('did something change', '{py} save_check.py'), ('publish products', '{hub} prepare-save'),
         ('encrypt', '{py} scripts/db_crypt.py encrypt'), ('open and compare the backup', '{py} backup_check.py'),
         ('publish database', '{hub} save-database'), ('commit', 'git add -f agent_data.db.enc products.version && git commit -qm save'),
         ('push', 'git push -q origin HEAD:main'), ('prune', '{hub} prune'))
HUB = '''import sys; sys.path[:0] = [{code!r}, {tools!r}]
import state_store as store
from tools.memory_world import FakeGitHub
client = store.GitHub('owner/repo', 'made-up', FakeGitHub({hub!r}))
store.configured_client = lambda: client
store.ROOT = store.Path('.').resolve()
for name in ('prepare_save', 'save_database'):
    work = getattr(store, name)
    setattr(store, name, lambda *a, _work=work, **k: _work(store.ROOT, *a, **k))
store.queue_notice = lambda *a, **k: True
sys.exit(store.main(sys.argv[1:]))
'''


def make(stage, database, products, mb, env):
    """The state right before a save: the last save is committed, the live database has new rows."""
    root = stage / 'robot'
    goods = root / 'exported_content/products'
    goods.mkdir(parents=True)
    size = sum(p.stat().st_size for p in products.rglob('*') if p.is_file())
    for number in range(max(1, round(mb * 1e6 / size))):
        shutil.copytree(products, goods / f'shelf-{number:02}')
    for name in ('.scheduler_locks', 'web/data'):
        shutil.copytree(ROOT / name, root / name)
    shutil.copyfile(database, root / 'agent_data.db')
    git = lambda *a: subprocess.run(['git', *a], cwd=root, check=True, env=env)          # noqa: E731
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(stage / 'origin.git')], check=True)
    git('init', '-q', '-b', 'main')
    git('remote', 'add', 'origin', str(stage / 'origin.git'))
    (root / '.gitignore').write_text('agent_data.db\nexported_content/\nproducts.tar.gz.enc\nproducts.tar.gz.enc.parts/\n__pycache__/\nscripts/\n')
    return root


def run(root, words, stage, env):
    start = time.monotonic()
    hub = f'{sys.executable} {stage}/hub.py'
    done = subprocess.run(['bash', '-c', words.format(py=sys.executable, hub=hub)], cwd=root, env=env, capture_output=True, text=True)
    return time.monotonic() - start, done.returncode, (done.stdout + done.stderr)[-300:]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--products', type=Path)
    parser.add_argument('--mb', type=float, default=330)
    parser.add_argument('--code', type=Path, default=ROOT)
    parser.add_argument('--mode', default='git')
    args = parser.parse_args(argv)
    stage, code = args.stage.expanduser().resolve(), args.code.resolve()
    env = dict(os.environ, DB_KEY=KEY, GIT_AUTHOR_NAME='s', GIT_AUTHOR_EMAIL='s@example.invalid', DATABASE_MODE=args.mode,
               GIT_COMMITTER_NAME='s', GIT_COMMITTER_EMAIL='s@example.invalid', PYTHONDONTWRITEBYTECODE='1')
    import secret_guard
    env.update({name: f'made-up-{number:02}-value-for-the-stopwatch' for number, name in enumerate(secret_guard.SECRET_ENV) if name != 'DB_KEY'})
    fresh = not stage.exists()
    root = make(stage, args.database, args.products, args.mb, env) if fresh else stage / 'robot'
    (stage / 'hub.py').write_text(HUB.format(code=str(root), tools=str(ROOT), hub=str(stage / 'hub')))
    # The scripts work on the folder they lie in, so the stage gets its own copy of the code that is measured.
    for path in [*code.glob('*.py'), code / '.secret_guard_allow']:
        shutil.copyfile(path, root / path.name)
    for name in ('scripts', 'tools', 'marketing'):
        shutil.copytree(code / name, root / name, dirs_exist_ok=True)
    (root / '.git/info/exclude').write_text('*.py\ntools\nscripts\nmarketing\n.secret_guard_allow\n')
    if fresh:
        for name, words in (('pack', '{py} scripts/db_crypt.py pack-products'), ('first save', '{hub} prepare-save && {py} scripts/db_crypt.py encrypt && '
                            'git add -A . && git add -f agent_data.db.enc && git commit -qm first && git push -q origin HEAD:main')):
            seconds, code_, said = run(root, words, stage, env)
            if code_:
                raise SystemExit(f'{name}: {said}')
    with sqlite3.connect(root / 'agent_data.db') as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS stopwatch (at TEXT)')
        conn.execute('INSERT INTO stopwatch VALUES (?)', (str(time.time()),))
    total = 0
    for name, words in PARTS:
        seconds, result, said = run(root, words, stage, env)
        total += seconds
        print(f'{seconds:6.1f} s  {name}' + (f'  FAILED: {said}' if result else ''))
    print(f'{total:6.1f} s  together')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
