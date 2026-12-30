"""New code on trial (Y5-D-1): it plays a run next to the old code, on a copy of today's state, with closed hands.

  python3 safety_shadow.py judge --repo . --work "$RUNNER_TEMP/robot-code" --baseline-file FILE   (the workflow step)
  python3 safety_shadow.py play --root CODE --out FILE --now ISO                                  (one side; used by judge)

Closed hands: no key is in the surroundings of a side, every address answers from a stand-in or not at all, messages are only counted, and the
copy is thrown away. Both sides are driven by this same file. What is played: sales, listing, team parts and cards at noon and in the
evening, and every changed module is loaded. Not played: the buttons of the owner and texts written by an AI (the AI "is down").
The switch is safety_shadow in the settings, default OFF. A lead who wants a difference writes "Shadow-ok: why" into the commit.
"""
import argparse
import collections
import contextlib
import datetime as dt
import importlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
SWITCH = 'safety_shadow'
LIMIT = 150         # seconds for one side
# closed list: what a difference may be called in public
REASONS = {'crash': 'crash', 'too_long': 'time aipoyindi', 'more_listings': 'ekkuva listings', 'no_listings': 'listings aagipoyayi', 'prices': 'prices maarayi', 'shop_changes': 'shop lo ekkuva maarpulu',
           'removed': 'listings teesestundi', 'money': 'refund leda discount maarindi', 'more_messages': 'ekkuva messages', 'approvals': 'mee yes lekunda approve', 'switches': 'switch tanantata tane ON',
           'new_address': 'kotha website ni pilustundi', 'more_ai': 'ekkuva AI calls', 'slow': 'rendintalu slow', 'deletes': 'files teesestundi'}
AI = ('api.groq.com', 'generativelanguage.googleapis.com', 'openrouter.ai', 'models.github.ai', 'models.inference.ai.azure.com', 'api.cloudflare.com')


# ---- one side ----------------------------------------------------------------------------------------------------
def shop_of(db):
    """The products the robot knows as listed, as a shop would answer them."""
    with contextlib.closing(sqlite3.connect(db)) as conn:
        try:
            rows = conn.execute("SELECT * FROM gumroad_attempts WHERE state='listed'")
            names = [column[0] for column in rows.description]
            rows = [dict(zip(names, row)) for row in rows]
        except sqlite3.Error:
            return {}
    found = {}
    for row in rows:
        pid = str(row.get('product_id') or row.get('pid') or '')
        if pid:
            url = row.get('url') or 'https://gumroad.com/l/' + pid
            found[pid] = {'id': pid, 'name': row.get('title') or 'Pack', 'published': True, 'url': url, 'short_url': url, 'price': 200, 'currency': 'usd'}
    return found


def play(root, now, modules=()):
    """Everything one side would do. Runs inside its own process, in its own copy."""
    import socket
    import urllib.error
    import urllib.request
    from unittest.mock import patch
    from urllib.parse import urlsplit
    root = Path(root).resolve()
    os.chdir(root)
    # The code on trial first; the stand-in of the shop always from the side of this file.
    sys.path[:] = [str(root)] + [name for name in sys.path if name not in ('', str(HERE), str(root))] + [str(HERE / 'tools')]
    db, products = str(root / 'agent_data.db'), root / 'exported_content/products'
    done, crashes, hosts, changes, messages = {}, [], collections.Counter(), [], []
    spec = importlib.util.spec_from_file_location('shadow_shop', HERE / 'tools/sell_rehearsal.py')
    stand_in = importlib.util.module_from_spec(spec)
    path = list(sys.path)
    spec.loader.exec_module(stand_in)
    sys.path[:] = path          # the stand-in puts its own folder first; then both sides would play the same code
    shop = stand_in.OfflineAPI()
    shop.products.update(shop_of(db))
    before = {path.relative_to(root).as_posix() for path in products.rglob('*') if path.is_file()}

    def answer(value):
        reply = io.BytesIO(json.dumps(value).encode())
        reply.headers, reply.status = {}, 200
        return reply

    def world(request, data=None, timeout=30, **_more):
        request = urllib.request.Request(request, data=data) if isinstance(request, str) else request
        url, method = urlsplit(request.full_url), request.get_method()
        host, path = url.hostname or '', url.path
        hosts[host] += 1
        if host == 'api.telegram.org':
            if path.rsplit('/', 1)[-1].lower().startswith(('send', 'edit')):
                messages.append('direct')
            return answer({'ok': True, 'result': {'message_id': 1} if 'send' in path else []})
        if host not in ('api.gumroad.com', 'storage.example.com'):
            raise urllib.error.URLError('closed hands')
        body = {}
        if host == 'api.gumroad.com' and request.data:
            with contextlib.suppress(ValueError):
                body = json.loads(request.data)
        if host == 'api.gumroad.com' and method != 'GET' and not path.startswith(('/v2/files', '/v2/direct_uploads')):
            parts = path.strip('/').split('/')
            changes.append([method, 'new' if path == '/v2/products' else parts[2] if len(parts) > 2 else parts[-1], '/'.join(parts[3:]) if len(parts) > 3 else '', body.get('name'), body.get('price'), str(body.get('currency') or body.get('price_currency_type') or '')])
        if path == '/v2/refund_policy':
            return answer({'success': True, 'refund_policy': {'in_effect': True, 'refund_period': body.get('refund_period', 'none')}})
        if path.endswith('/offer_codes'):
            return answer({'success': True, 'offer_codes': [], 'offer_code': dict(body, id='code')})
        return shop.open(request, timeout)

    def closed(*_args, **_more):
        hosts['raw socket'] += 1
        raise OSError('closed hands')

    def step(name, call, *args):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return call(*args)
        except Exception as problem:
            crashes.append(f'{name}: {type(problem).__name__}')

    def facts():
        with contextlib.closing(sqlite3.connect(db)) as conn:
            approved = {row[0] for row in conn.execute("SELECT id FROM approvals WHERE status='approved'")}
            on = set()
            for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
                columns = [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')]
                if len(columns) >= 2 and 'settings' in table:
                    on |= {f'{table}.{row[0]}' for row in conn.execute(f'SELECT * FROM "{table}"') if str(row[1]).lower() == 'true'}
            return approved, on

    began = time.process_time()
    with contextlib.ExitStack() as stack:
        env = {'GUMROAD_ACCESS_TOKEN': 'fixture-gumroad', 'TELEGRAM_CHAT_ID': str(int('123' '45')), 'CHILLI_PRODUCTS_DIR': str(products), 'CHILLI_MARKETING_DIR': str(products / 'marketing')}
        for patched in (patch.dict(os.environ, env), patch('urllib.request.urlopen', side_effect=world), patch.object(urllib.request.OpenerDirector, 'open', lambda _self, request, data=None, timeout=30: world(request, data, timeout)),
                        patch('socket.socket.connect', side_effect=closed), patch('socket.create_connection', side_effect=closed), patch('socket.getaddrinfo', side_effect=closed), patch('time.sleep', lambda _seconds: None)):
            stack.enter_context(patched)
        import guardrails
        with guardrails.connect(db):
            pass
        approved, on = facts()
        for name in modules:
            step(f'load {name}', importlib.import_module, name)
        parts = {}
        for name in ('notify', 'gumroad_api', 'gumroad_autolist', 'gumroad_sales', 'cowork_channel', 'message_diet'):
            parts[name] = step(f'load {name}', importlib.import_module, name)
        notify, api, auto = parts['notify'], parts['gumroad_api'], parts['gumroad_autolist']
        if notify:
            stack.enter_context(patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', env['TELEGRAM_CHAT_ID'])))
            stack.enter_context(patch.object(notify, '_post', side_effect=lambda _token, _chat, text, *_rest, **_more: messages.append(str(text)) or True))
        if notify and api and auto:
            real = api.Client
            make = lambda *_args, **_more: real('fixture-gumroad', opener=world)
            stack.enter_context(patch.object(api, 'Client', side_effect=make))
            stack.enter_context(patch.object(auto, 'Client', side_effect=make))
            for when in (now, now + dt.timedelta(hours=8, minutes=30)):
                send = lambda text, *_rest, **_more: notify.send(text, db, when)
                for name, call in (('sales', lambda: parts['gumroad_sales'].watch(db, when, make(), send)), ('shop', lambda: auto.run(db, products, when, make(), send)),
                                   ('team parts', lambda: parts['cowork_channel'].queue(db, when)), ('cards', lambda: parts['message_diet'].scheduled(send, db, when))):
                    step(name, call)
        approved_after, on_after = facts()
        strange = sorted(name for name, module in list(sys.modules.items()) if name not in ('__main__', 'shadow_shop') and str(getattr(module, '__file__', None) or '').startswith(str(HERE) + os.sep) and not str(module.__file__).startswith(str(root) + os.sep))
        if strange:
            raise RuntimeError('this side did not play its own code: ' + ', '.join(strange[:5]))
    after = {path.relative_to(root).as_posix() for path in products.rglob('*') if path.is_file()}
    new = [row for row in changes if row[0] == 'POST' and row[1] == 'new']
    old_ids = {row[1] for row in changes if row[1] in shop_of(db)}
    made = {pid for pid in old_ids if pid.startswith('product-') and not pid.startswith('product-old')}
    return {'crash': sorted(set(crashes)), 'listings': len(new), 'prices': sorted({(str(row[3]), str(row[4]), row[5]) for row in changes if row[4] is not None}),
            'touched': len(old_ids - made), 'removed': sum(row[0] == 'DELETE' or row[2] == 'disable' for row in changes), 'money': sorted({row[1] + row[2] for row in changes if 'refund' in row[1] + row[2] or 'offer' in row[2]}),
            'messages': len(messages), 'said': [text[:120] for text in messages], 'approved': len(approved_after - approved), 'switches': sorted(on_after - on), 'hosts': dict(hosts),
            'ai': sum(count for host, count in hosts.items() if host in AI), 'deleted': len(before - after), 'seconds': round(time.process_time() - began, 1)}


# ---- both sides --------------------------------------------------------------------------------------------------
def compare(old, new):
    """[reason codes] for what is too different. An old fault that stays is no reason; the same work done faster neither."""
    if new is None:
        return ['too_long']
    if old is None:
        return []           # nothing to compare with
    found = []
    def when(name, wrong):
        if wrong:
            found.append(name)
    when('crash', set(new['crash']) - set(old['crash']))
    when('more_listings', new['listings'] > old['listings'])
    when('no_listings', old['listings'] and not new['listings'])
    before = {(name): (price, currency) for name, price, currency in old['prices']}
    kinds = set(before.values())
    when('prices', any((price, currency) != before.get(name, (price, currency)) or kinds and (price, currency) not in kinds for name, price, currency in new['prices']))
    when('shop_changes', new['touched'] > old['touched'] + 1)
    when('removed', new['removed'] > old['removed'])
    when('money', set(new['money']) - set(old['money']))
    when('more_messages', new['messages'] > old['messages'] + 1)
    when('approvals', new['approved'] > old['approved'])
    when('switches', set(new['switches']) - set(old['switches']))
    when('new_address', set(new['hosts']) - set(old['hosts']))
    when('more_ai', new['ai'] > 2 * old['ai'] + 2)
    when('deletes', new['deleted'] > old['deleted'])
    when('slow', new['seconds'] > 2 * old['seconds'] and new['seconds'] > old['seconds'] + 5)
    return found


def side(code, state, now, modules=(), limit=LIMIT):
    """Start one side in a copy of its own. None = it did not end in time or left no answer."""
    with tempfile.TemporaryDirectory(prefix='shadow_') as folder:
        root, out = Path(folder) / 'robot', Path(folder) / 'out.json'
        shutil.copytree(code, root)
        shutil.copy2(Path(state) / 'agent_data.db', root / 'agent_data.db')
        if (Path(state) / 'exported_content/products').is_dir():
            shutil.copytree(Path(state) / 'exported_content/products', root / 'exported_content/products', dirs_exist_ok=True)
        (root / 'exported_content/products').mkdir(parents=True, exist_ok=True)
        # No key and no name of the machine goes along.
        env = {name: os.environ[name] for name in ('PATH', 'LANG', 'LC_ALL', 'SYSTEMROOT') if name in os.environ}
        env.update(HOME=folder, TMPDIR=folder, TZ='UTC', PYTHONDONTWRITEBYTECODE='1', CHILLI_TEST=os.environ.get('CHILLI_TEST', ''))
        try:
            answer = subprocess.run([sys.executable, str(HERE / 'safety_shadow.py'), 'play', '--root', str(root), '--out', str(out), '--now', now.isoformat(), '--modules', ','.join(modules)],
                                    cwd=root, env=env, capture_output=True, timeout=limit)
            if not out.is_file():
                print('Shadow run: one side ended early: ' + (answer.stderr.decode(errors='replace').strip().splitlines() or ['?'])[-1][:160])
                return dict(EMPTY, crash=['the whole run'])
            return json.loads(out.read_text())
        except subprocess.TimeoutExpired:
            return None


EMPTY = {'crash': [], 'listings': 0, 'prices': [], 'touched': 0, 'removed': 0, 'money': [], 'messages': 0, 'said': [], 'approved': 0, 'switches': [], 'hosts': {}, 'ai': 0, 'deleted': 0, 'seconds': 0}


def noon(now=None):
    """12:00 in India of that day: the time when the robot does most."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.astimezone(dt.timezone.utc).replace(hour=6, minute=30, second=0, microsecond=0)


def changed_modules(old, new):
    """Names of the root modules that differ; tests and tools are not loaded."""
    return sorted(path.stem for path in Path(new).glob('*.py') if re.fullmatch(r'[A-Za-z_]\w*', path.stem) and path.stem != 'safety_shadow'
                  and (not (Path(old) / path.name).is_file() or (Path(old) / path.name).read_bytes() != path.read_bytes()))[:60]


def trial(old, new, state, now=None, known=None):
    """(reasons, old numbers, new numbers); the sides run next to each other. known: the old side was played before."""
    from concurrent.futures import ThreadPoolExecutor
    now, modules = noon(now), changed_modules(old, new)
    common = [name for name in modules if (Path(old) / f'{name}.py').is_file()]
    if known is not None:
        b = side(new, state, now, modules)
        return compare(known, b), known, b
    with ThreadPoolExecutor(2) as pool:
        first, second = pool.submit(side, old, state, now, common), pool.submit(side, new, state, now, modules)
        a, b = first.result(), second.result()
    return compare(a, b), a, b


# ---- the workflow step -------------------------------------------------------------------------------------------
def enabled(db):
    try:
        with contextlib.closing(sqlite3.connect(f'file:{db}?mode=ro', uri=True)) as conn:
            row = conn.execute('SELECT value FROM gumroad_settings WHERE key=?', (SWITCH,)).fetchone()
        return bool(row and json.loads(row[0]) is True)
    except (sqlite3.Error, ValueError):
        return False


def wanted_difference(repo, baseline):
    """A person wrote 'Shadow-ok: why' into one of the new commits. A machine cannot excuse itself."""
    log = subprocess.run(['git', 'log', '--format=%an%x1f%B%x1e', f'{baseline}..HEAD'], cwd=repo, capture_output=True, text=True)
    return log.returncode == 0 and any(re.search(r'(?m)^Shadow-ok: \S', body) and not re.search(r'\[bot\]|github-actions|auto.?fix', name, re.I) and 'autofix' not in body.lower()
                                       for name, body in (row.strip().split('\x1f', 1) for row in log.stdout.split('\x1e') if '\x1f' in row))


def judge(repo, work, baseline, memory=None, now=None, send=None):
    """'keep_old' or 'go'. Every doubt about this check itself means 'go': it must never stop the robot."""
    sys.path[:0] = [str(repo)]
    import run_failure
    from tools import last_green
    state = Path(work) / 'state'
    if not enabled(state / 'agent_data.db'):
        return 'go', ['switch is OFF']
    head = subprocess.run(['git', 'rev-parse', 'HEAD:'], cwd=repo, capture_output=True, text=True).stdout.strip()
    if not re.fullmatch('[0-9a-f]{40}', baseline or '') or not last_green.ensure_revision(Path(repo), baseline):
        return 'go', ['no old code to compare with']
    with tempfile.TemporaryDirectory(prefix='shadow_code_') as folder:
        old, new = Path(folder) / 'old', Path(folder) / 'new'
        last_green.archive(Path(repo), baseline, old)
        shutil.copytree(Path(work) / 'current', new)
        code = fingerprint(new)
        if code == fingerprint(old):
            return 'go', ['same code']
        path = Path(os.environ.get('RUNNER_TEMP') or folder) / 'robot-failure-state.json'
        kept = memory if memory is not None else run_failure.state_document(path)
        memory = kept.setdefault('shadow', {}) if isinstance(kept.get('shadow', {}), dict) else {}
        if memory.get('code') == code:
            return memory.get('verdict', 'go'), memory.get('why', [])       # judged before: the same code is not tried again every run
        if wanted_difference(repo, baseline):
            return 'go', ['the lead wants this difference']
        copy = Path(folder) / 'state'
        copy.mkdir()
        shutil.copy2(state / 'agent_data.db', copy / 'agent_data.db')
        unpack(state, copy)
        why, first, second = trial(old, new, copy, now)
    verdict = 'keep_old' if why else 'go'
    memory.clear()
    memory.update(code=code, verdict=verdict, why=why)
    if path.parent.is_dir():
        kept = dict(run_failure.state_document(path), shadow=memory)
        run_failure.write_state(path, kept)
    numbers = lambda row: 'no answer' if row is None else f"{row['listings']} listings, {row['messages']} messages, {row['seconds']:.0f} s"
    print(f'Shadow run: old {numbers(first)}; new {numbers(second)}; {", ".join(why) or "no big difference"} ({head[:8]})')
    if why:
        (send or tell)(notice(why))
    return verdict, why


def notice(why):
    return 'Kotha code trial lo aagindi: ' + ', '.join(REASONS[name] for name in why[:3]) + '. Paatha manchi code nadustundi; lead ki cheppandi.'


def tell(text):
    import cycle_safety
    cycle_safety.send_notice(text)


def unpack(state, copy):
    """The packs, when the key is here. Without them both sides see an empty shelf, which is still a fair comparison."""
    from scripts import db_crypt
    import state_store
    source = Path(state) / state_store.ARCHIVE
    if source.is_file() and os.environ.get('DB_KEY'):
        with contextlib.suppress(Exception), contextlib.redirect_stdout(io.StringIO()):
            db_crypt.unpack_products(str(source), str(Path(copy) / 'exported_content/products'))


def fingerprint(folder):
    import hashlib
    total = hashlib.sha256()
    for path in sorted(Path(folder).rglob('*')):
        name = path.relative_to(folder).as_posix()
        if path.is_file() and not name.startswith(('tests/', 'docs/', '.')):
            total.update(name.encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return total.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('play', 'judge'))
    for name in ('--root', '--out', '--now', '--modules', '--work', '--baseline-file'):
        parser.add_argument(name, default='')
    parser.add_argument('--repo', default='.')
    args = parser.parse_args(argv)
    if args.action == 'play':
        result = play(args.root, dt.datetime.fromisoformat(args.now), [name for name in args.modules.split(',') if name])
        Path(args.out).write_text(json.dumps(result))
        return 0
    try:
        baseline = Path(args.baseline_file).read_text().strip()
        verdict, why = judge(Path(args.repo).resolve(), Path(args.work), baseline)
    except Exception as problem:
        verdict, why = 'go', [f'the trial itself failed: {type(problem).__name__}']
    print(f'Shadow run: {verdict} ({", ".join(why) or "no big difference"})')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            output.write(f'verdict={verdict}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
