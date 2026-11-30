"""Independent, standalone safety net for two failed cycles on new main code.

Build a real Git revert using an isolated index and only the changed code files.
The live working tree, staged state, encrypted snapshots and secrets stay intact.
"""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import urllib.request

NOTICE = 'Kotha code tho robot fail ayyindi; paatha manchi code ki thirigi vellanu ✅. Lead ki cheppandi. Next: /health chudandi.'


def private(path):
    parts = PurePosixPath(path).parts
    return (any(p.startswith(('agent_data.db', 'products.tar.gz.enc', 'products.version'))
                or p == '.scheduler_locks' for p in parts)
            or any(parts[i:i+2] == ('web','data') and parts[i+2].startswith('status.json')
                   for i in range(len(parts)-2)))


def git(repo, *args, env=None, data=None):
    return subprocess.check_output(['git', *args], cwd=repo, env=env, input=data,
                                   stderr=subprocess.PIPE).decode().strip()


def changed(repo, revision):
    parent = git(repo, 'rev-parse', revision + '^1')
    return git(repo, 'diff', '--no-renames', '--name-only', parent, revision).splitlines()


def newest_code(repo, ref='HEAD'):
    for sha in git(repo, 'rev-list', '--first-parent', ref).splitlines():
        try:
            if any(not private(p) for p in changed(repo, sha)): return sha
        except subprocess.CalledProcessError:
            return ''  # A root/shallow boundary cannot prove a rollback target.
    return ''


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.rollback-')
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(value, stream)
            stream.flush(); os.fsync(stream.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try: os.fsync(directory)
        finally: os.close(directory)
    finally:
        if os.path.exists(name): os.unlink(name)


def read(path):
    try:
        value = json.loads(Path(path).read_text())
        if not isinstance(value, dict): raise ValueError('Invalid rollback ledger')
        return value
    except FileNotFoundError: return {}


def revert_code(repo, target, head, scratch):
    """Use git revert on a code-only view of the bad commit, preserving main state.

    Two disposable indexes construct that view and the resulting revert. The
    temporary work directory contains only code changed by the bad commit.
    """
    parent = git(repo, 'rev-parse', target + '^1')
    names = changed(repo, target)
    code = [p for p in names if not private(p)]
    state = [p for p in names if private(p)]
    if not code: raise ValueError('No code to revert')
    actual_git = Path(git(repo, 'rev-parse', '--absolute-git-dir'))
    if any((actual_git / p).exists() for p in ('sequencer', 'REVERT_HEAD', 'MERGE_HEAD', 'CHERRY_PICK_HEAD')):
        raise ValueError('Another Git operation is active')
    scratch = Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_INDEX_FILE=str(scratch/'code.index'),
               GIT_AUTHOR_NAME='chilli-gavva-bot', GIT_AUTHOR_EMAIL='name@example.com',
               GIT_COMMITTER_NAME='chilli-gavva-bot', GIT_COMMITTER_EMAIL='name@example.com')
    git(repo, 'read-tree', target, env=env)
    if state:
        git(repo, 'restore', '--source='+parent, '--staged', '--', *state, env=env)
    tree = git(repo, 'write-tree', env=env)
    view = git(repo, 'commit-tree', tree, '-p', parent, env=env, data=b'Code-only rollback input\n')
    env['GIT_INDEX_FILE'] = str(scratch/'revert.index')
    env['GIT_WORK_TREE'] = str(scratch/'work')
    Path(env['GIT_WORK_TREE']).mkdir()
    git(repo, 'read-tree', head, env=env)
    for name in code:
        exists = subprocess.run(['git','cat-file','-e',head+':'+name], cwd=repo, capture_output=True).returncode == 0
        if exists: git(repo, 'checkout-index', '--', name, env=env)
    try:
        git(repo, 'revert', '--no-commit', view, env=env)
        tree = git(repo, 'write-tree', env=env)
        title = git(repo, 'show', '-s', '--format=%s', target)
        message = 'Revert "' + title + '"\n\nThis reverts commit ' + target + ' (code only).\nRobot-Rollback-Of: ' + target + '\n'
        result = git(repo, 'commit-tree', tree, '-p', head, env=env, data=message.encode())
    except subprocess.CalledProcessError:
        subprocess.run(['git','revert','--abort'], cwd=repo, env=env, capture_output=True)
        raise
    changes = git(repo, 'diff', '--name-only', head, result).splitlines()
    if not changes or any(private(p) or p not in code for p in changes):
        raise ValueError('Revert escaped code scope')
    return result


def send_notice(text, environ=None):
    env = os.environ if environ is None else environ
    token, chat = env.get('TELEGRAM_BOT_TOKEN'), env.get('TELEGRAM_CHAT_ID')
    if not token or not chat or env.get('CHILLI_DRY_RUN') == '1': return False
    request = urllib.request.Request('https://api.telegram.org/bot' + token + '/sendMessage',
        data=json.dumps({'chat_id':chat, 'text':text}).encode(), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response).get('ok') is True


def evaluate(repo, ledger, green_file, status, step, run_id, observed, send=None, dry=False):
    repo = Path(repo).resolve()
    if dry: return 'dry'
    doc = read(ledger)
    if not run_id or doc.get('run') == run_id: return 'duplicate'
    # Fetch the current branch without force. A newer code push invalidates this
    # run's observation; never revert code that this cycle did not execute.
    git(repo, 'fetch', '--quiet', '--no-tags', 'origin', 'refs/heads/main:refs/remotes/origin/main')
    head = git(repo, 'rev-parse', 'origin/main')
    target = newest_code(repo, head)
    if status == 'success' and not step:
        write(ledger, dict(doc, run=run_id, code=target, step='', count=0))
        return 'healthy'
    if status == 'cancelled' or not target or target != observed or not step:
        return 'unproven'
    title = git(repo, 'show', '-s', '--format=%B', target)
    if title.startswith('Revert ') or 'Robot-Rollback-Of:' in title: return 'revert'
    if git(repo, 'log', '--format=%B', '--fixed-strings', '--grep=Robot-Rollback-Of: '+target, head):
        return 'already reverted'
    count = doc.get('count', 0)
    if type(count) is not int or count < 0: raise ValueError('Invalid rollback streak')
    count = count + 1 if doc.get('code') == target and doc.get('step') == step else 1
    doc.update(run=run_id, code=target, step=step, count=count)
    write(ledger, doc)
    if count < 2: return 'waiting'
    if target in doc.get('attempted', {}): return 'already attempted'
    try: green = Path(green_file).read_text().strip()
    except FileNotFoundError: return 'no saved baseline'
    if not re.fullmatch('[a-f0-9]{40}', green): return 'no saved baseline'
    parent = git(repo, 'rev-parse', target+'^1')
    ancestry = subprocess.run(['git','merge-base','--is-ancestor',green,parent],cwd=repo,capture_output=True)
    if ancestry.returncode: return 'no saved baseline'
    # A state commit may have landed while this failed cycle was running. Build
    # on that exact remote head, retaining its encrypted state in the new tree.
    for attempt in range(2):
        with tempfile.TemporaryDirectory(dir=Path(ledger).parent, prefix='rollback-code-') as temp:
            revision = revert_code(repo,target,head,temp)
        attempts = dict(doc.get('attempted', {}))
        attempts[target] = revision
        doc['attempted'] = attempts
        write(ledger, doc)  # Reserve before an ambiguous push or Telegram response.
        try:
            git(repo, 'push', '--quiet', 'origin', revision+':refs/heads/main')
            break
        except subprocess.CalledProcessError:
            git(repo, 'fetch', '--quiet', '--no-tags', 'origin', 'refs/heads/main:refs/remotes/origin/main')
            current = git(repo, 'rev-parse', 'origin/main')
            if subprocess.run(['git','merge-base','--is-ancestor',revision,current],cwd=repo,capture_output=True).returncode == 0:
                break  # The push reached main even though its response was lost.
            if attempt or current == head or newest_code(repo,current) != target:
                raise
            head = current  # One state-only race: retain the newer save and retry.
    doc['rolled_back'] = revision
    write(ledger, doc)
    (send or send_notice)(NOTICE)
    return 'rolled back'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('identify','finish'))
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.action == 'identify':
        code = newest_code(args.repo)
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as stream: stream.write('code='+code+'\n')
        return 0
    runner = Path(os.environ['RUNNER_TEMP'])
    summary = runner/'failure.txt'
    text = summary.read_text() if summary.exists() else ''
    match = re.search(r'^Step: ([^\n]{1,100})$',text,re.M)
    step = match[1] if match else ('workflow' if os.environ.get('RUN_STATUS') == 'failure' else '')
    if os.environ.get('ROBOT_RAN') == 'false': return 0
    result = evaluate(args.repo,runner/'robot-rollback-state.json',runner/'robot-green-sha.txt',
                      os.environ.get('RUN_STATUS','failure'),step,os.environ.get('GITHUB_RUN_ID',''),
                      os.environ.get('RUN_CODE',''),dry=os.environ.get('CHILLI_DRY_RUN') == '1')
    print('Rollback safety: '+result)
    return 0


if __name__ == '__main__': raise SystemExit(main())
