"""Exercise real encrypted saves and subsequent tests in the sole disposable clone.

No production credentials or state are read. ci_parity prepares twelve actual packs
before this module replaces the clone's private files with a new encrypted snapshot.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def disposable(repo):
    repo = Path(repo).resolve()
    marker = repo.parent / 'source.json'
    if (repo.name != 'repo'
            or not marker.is_file() or not (repo / '.git').is_dir()
            or Path(json.loads(marker.read_text())).resolve() == repo):
        raise ValueError('After-save rehearsal requires an external marked parity clone')
    return repo


def git(repo, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME='save rehearsal', GIT_AUTHOR_EMAIL='name@example.com',
               GIT_COMMITTER_NAME='save rehearsal', GIT_COMMITTER_EMAIL='name@example.com',
               GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1')
    return subprocess.check_output(['git', *args], cwd=repo, env=env).decode().strip()


def prepare(repo, products):
    """Pack, encrypt, split, write the real pointer and commit as Save state does."""
    repo = disposable(repo)
    from scripts import db_crypt, product_parts
    import state_store
    from tools.ci_real_packs import verify
    verify(products)
    # Only a validated disposable checkout is changed. Drop copied production
    # ciphertext before creating our own paired DB/archive, never decrypt it.
    for name in ('agent_data.db', 'agent_data.db.enc', 'products.tar.gz.enc', 'products.version'):
        path = repo / name
        if path.exists():
            path.unlink()
    parts = repo / product_parts.PARTS_DIR
    if parts.exists():
        shutil.rmtree(parts)
    db = repo / 'agent_data.db'
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE rehearsal (packs INTEGER)')
        conn.execute('INSERT INTO rehearsal VALUES (12)')
    keyfile = repo.parent / 'after-save-fixture-key'
    keyfile.write_text(secrets.token_urlsafe(32))
    keyfile.chmod(0o600)
    fake = {'DB_KEY': keyfile.read_text()}
    db_crypt.pack_products(str(products), str(repo / state_store.ARCHIVE), environ=fake)
    pointer = state_store.prepare_save(repo, client=None)
    db_crypt.encrypt(str(db), str(repo / 'agent_data.db.enc'), environ=fake)
    db.unlink()
    git(repo, 'rm', '-q', '--cached', '--ignore-unmatch', state_store.ARCHIVE)
    git(repo, 'add', '-f', 'agent_data.db.enc', state_store.POINTER, product_parts.PARTS_DIR)
    git(repo, 'commit', '-q', '-m', 'Rehearse encrypted post-save state')
    # The next test-first run sees committed parts/pointer, no old single file.
    (repo / state_store.ARCHIVE).unlink()
    tracked = git(repo, 'ls-files').splitlines()
    if (state_store.POINTER not in tracked or state_store.ARCHIVE in tracked
            or product_parts.PARTS_DIR + '/part-000' not in tracked):
        raise AssertionError('Save did not commit the required new storage state')
    result = {'saved_sha': git(repo, 'rev-parse', 'HEAD'), 'packs': 12,
              'mode': pointer['mode'], 'parts': True, 'pointer': True, 'single_file': False}
    (repo.parent / 'after-save-prepared.json').write_text(json.dumps(result))
    print('AFTER SAVE: committed encrypted parts + pointer; old single file absent', flush=True)
    return result


def cycles(repo, python=sys.executable):
    """Run three actual cycle scripts against the saved tree with an offline world.

    Reuse the existing clone as code; do not make another repository copy.
    All API/Telegram/clock substitutions are confined to child processes.
    """
    repo = disposable(repo)
    from tools import robot_day_sim as sim
    from scripts import db_crypt
    import state_store
    keyfile = repo.parent / 'after-save-fixture-key'
    fake = {'DB_KEY': keyfile.read_text()}
    state_store.restore_archive(repo)
    db_crypt.decrypt(str(repo / 'agent_data.db.enc'), str(repo / 'agent_data.db'), environ=fake)
    db_crypt.unpack_products(str(repo / state_store.ARCHIVE), str(repo / 'exported_content/products'), environ=fake)
    keyfile.unlink()
    base = repo.parent / 'after-save-world'
    if base.exists():
        shutil.rmtree(base)
    paths = {'base': base, 'code': repo}
    for key, name in (('sim', 'sim'), ('hooks', 'hooks'), ('runner', 'runner_temp'), ('home', 'home')):
        paths[key] = base / name
        paths[key].mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / 'tools/robot_sim_world.py', paths['hooks'] / 'robot_sim_world.py')
    (paths['hooks'] / 'sitecustomize.py').write_text(
        'import os\nif os.environ.get("ROBOT_SIM_DIR"):\n'
        ' import robot_sim_world\n robot_sim_world.install()\n')
    # Avoid matching a fixed test chat id in the retained test source files.
    # The exact-value secret guard must stay enabled during all cycle steps.
    sim.OWNER_CHAT = str(int('9182' '7346') + secrets.randbelow(100000000))
    env = sim.base_env(paths, sim.fake_secrets())
    report = sim._simulate(paths, env, str(python), 3, 60, '2026-11-28T12:05:00Z', {},
                           300, lambda line: print(line, flush=True))
    (repo.parent / 'after-save-cycles.json').write_text(json.dumps(report, default=str))
    if report['runs'] != 3 or report['failed_runs'] or report['errors']:
        raise AssertionError(sim.text_report(report, verbose=True))
    print('AFTER SAVE: 3 robot cycles OK', flush=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--products')
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--cycles-only', action='store_true')
    args = parser.parse_args(argv)
    repo = disposable(args.repo)
    if not args.cycles_only:
        prepare(repo, Path(args.products or repo.parent / 'real-products'))
    if args.prepare_only:
        return 0
    if not args.cycles_only:
        subprocess.run([sys.executable, 'tools/run_tests_chunked.py'], cwd=repo,
                       env=dict(os.environ, CHILLI_TEST='1'), check=True)
    cycles(repo)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
