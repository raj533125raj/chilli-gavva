"""S1-M-1: old code + today's INFRA files: do the cards, the save and the restore still work?

When a cycle's tests fail, tools/last_green.py runs an OLDER commit but keeps today's INFRA files. Twice such a mix
crashed the card (older code had no owner_setup, no make_next). This check builds the same mix in a temporary folder
with last_green's own functions and runs, each in its own process, without network:
  today's code saves a state -> the mix unpacks it -> morning, evening and Sunday cards through the real scheduled()
  -> the mix packs the products -> today's code saves and restores everything again.
Any crash is a FAIL. No owner state, secret or message is read or sent.

    python3 tools/fallback_mix_check.py [--revision SHA] [--also-older]

Default: the oldest commit the fallback still accepts (24 h). An unavailable commit prints one SKIPPED line, exit 0.
"""
import argparse
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import last_green  # noqa: E402

DAY = 86400
SETUP = '''
import datetime as dt, pathlib, sys
import guardrails, message_diet, gumroad_autolist as auto
import scripts.db_crypt as crypt, state_store
db, products = "agent_data.db", pathlib.Path("exported_content/products")
guardrails.connect(db).close()
for i in range(1, 4):
    aid = guardrails.request_approval("public_draft", "Draft: Rehearsal Planner %d" % i, "PRODUCT NAME: Rehearsal Planner %d" % i, db_path=db)
    folder = products / "upload" / ("%d-rehearsal" % aid)
    folder.mkdir(parents=True)
    (folder / "product.zip").write_bytes(b"rehearsal")
guardrails.decide(1, True, db)
auto.put("enabled", True, db)
sent = []
for stamp in ("2026-12-18T04:00", "2026-12-18T15:00", "2026-12-20T15:00"):      # today's code leaves its own tables behind
    message_diet.scheduled(lambda text: sent.append(text) or True, db, dt.datetime.fromisoformat(stamp + "+00:00"))
assert len(sent) == 3, "today's own cards: %d of 3" % len(sent)
'''
SAVE = '''
import pathlib, subprocess
import scripts.db_crypt as crypt, state_store
from scripts import product_parts
crypt.pack_products("exported_content/products", state_store.ARCHIVE)
state_store.prepare_save(".", client=None)
crypt.encrypt("agent_data.db", "agent_data.db.enc")
'''
RESTORE = '''
import sqlite3, pathlib, shutil
import scripts.db_crypt as crypt, state_store
pathlib.Path("agent_data.db").unlink(missing_ok=True)
pathlib.Path(state_store.ARCHIVE).unlink(missing_ok=True)
shutil.rmtree("exported_content", ignore_errors=True)
print(state_store.restore_archive("."))
state_store.verify_local(".")
crypt.decrypt("agent_data.db.enc", "agent_data.db")
crypt.unpack_products(state_store.ARCHIVE, "exported_content/products")
assert sqlite3.connect("agent_data.db").execute("SELECT COUNT(*) FROM approvals").fetchone()[0] == 3, "database rows lost"
assert len(list(pathlib.Path("exported_content/products/upload").glob("*/product.zip"))) == 3, "products lost"
'''
CARD = '''
import datetime as dt, sys
import message_diet, daily_report
now = dt.datetime.fromisoformat(sys.argv[1])
sent = []
message_diet.scheduled(lambda text: sent.append(text) or True, "agent_data.db", now)
assert len(sent) == 1, "card not sent"
assert "Next:" in sent[0], "card without Next"
daily_report.report_text("agent_data.db", now)
message_diet.details("agent_data.db", now)
'''
CARDS = (('morning card', '2026-12-22T04:00:00+00:00'), ('evening card', '2026-12-22T15:00:00+00:00'),
         ('Sunday morning card', '2026-12-27T04:00:00+00:00'), ('Sunday evening card', '2026-12-27T15:00:00+00:00'))


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd, stderr=subprocess.DEVNULL).decode().strip()


def older(max_age=DAY):
    """The oldest commit on this line of work that is at most max_age older than HEAD ('' when there is none)."""
    try:
        newest = int(git('show', '-s', '--format=%ct', 'HEAD'))
        rows = [row.split() for row in git('log', '--first-parent', '-n', '2000', '--format=%H %ct', 'HEAD').splitlines()]
    except (OSError, ValueError, subprocess.CalledProcessError):
        return ''
    good = [sha for sha, stamp in rows[1:] if newest - int(stamp) <= max_age]
    return good[-1] if good else (rows[1][0] if len(rows) > 1 else '')


def available(revision):
    """Local history only: this check never fetches."""
    return bool(revision) and subprocess.run(['git', 'cat-file', '-e', revision + '^{commit}'], cwd=ROOT,
                                             capture_output=True).returncode == 0


def today(target):
    """Today's code: the files of this checkout (committed or not), never private state."""
    names = git('ls-files', '-z').split('\0') + git('ls-files', '--others', '--exclude-standard', '-z').split('\0')
    for name in names:
        source = ROOT / name
        if name and not last_green.protected(name) and source.is_file() and not source.is_symlink():
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target / name)


def mix(revision, target):
    """Exactly what last_green.select leaves behind: the older commit plus today's INFRA files."""
    last_green.archive(ROOT, revision, target)
    for name in last_green.INFRA:
        last_green.copy_path(ROOT / name, target / name)


def run(folder, code, *args, home, key):
    path = os.pathsep.join([str(Path(sys.executable).parent), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/bin'])
    env = dict(PATH=path, HOME=str(home), TMPDIR=str(home), TZ='UTC', LANG='C.UTF-8', DB_KEY=key, PYTHONPATH=str(folder),
               PYTHONDONTWRITEBYTECODE='1', CHILLI_TEST='1', GIT_CONFIG_NOSYSTEM='1', RUNNER_TEMP=str(home),
               http_proxy='http://127.0.0.1:9', https_proxy='http://127.0.0.1:9')
    result = subprocess.run([sys.executable, '-c', code, *args], cwd=folder, env=env, capture_output=True, text=True, timeout=300)
    return result.returncode == 0, (result.stderr or result.stdout).replace(key, '[key]')


def move_state(source, target):
    for name in last_green.STATE:
        last_green.remove(target / name)
        last_green.copy_path(source / name, target / name)


def check(revision, log=print):
    """True when every step works with this older commit."""
    ok = True
    with tempfile.TemporaryDirectory(prefix='fallback-mix-') as temp:
        work = Path(temp).resolve()
        now, old, home = work / 'today', work / 'mix', work / 'home'
        for folder in (now, old, home):
            folder.mkdir()
        today(now)
        mix(revision, old)
        key = secrets.token_urlsafe(24)
        steps = [('today: first state', now, SETUP, ()), ('today: save', now, SAVE, ()), ('mix: restore', old, RESTORE, ())]
        steps += [('mix: ' + name, old, CARD, (stamp,)) for name, stamp in CARDS]
        steps += [('mix: save', old, SAVE, ()), ('today: restore', now, RESTORE, ()), ('today: save again', now, SAVE, ())]
        place = now
        for name, folder, code, args in steps:
            if folder != place:
                move_state(place, folder)
                place = folder
            passed, output = run(folder, code, *args, home=home, key=key)
            log(f'  {name}: ' + ('OK' if passed else 'CRASH'))
            if not passed:
                ok = False
                log('\n'.join('    ' + line for line in output.strip().splitlines()[-12:]))
                if 'card' not in name:
                    break                 # the next steps need this one
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', action='append', help='older commit(s) to try')
    parser.add_argument('--also-older', action='store_true', help='also a commit about 7 days older')
    args = parser.parse_args(argv)
    revisions = args.revision or [older()] + ([older(7 * DAY)] if args.also_older else [])
    ok = True
    for revision in dict.fromkeys(revisions):
        if not available(revision):
            print('FALLBACK MIX: SKIPPED - the older commit is not available in this checkout', flush=True)
            continue
        print(f'FALLBACK MIX: {revision[:8]} + today\'s ' + ', '.join(last_green.INFRA), flush=True)
        passed = check(revision, lambda line: print(line, flush=True))
        print('FALLBACK MIX: ' + ('PASS' if passed else 'FAIL'), flush=True)
        ok = ok and passed
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
