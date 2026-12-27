"""Daily owner-command checks in a child with disposable state and no external actions."""
import contextlib
import datetime as dt
import functools
import io
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
KEY = 'telegram_selfcheck'
INSIDE = re.compile(r'\b(?:tg_[a-z_]+|agent_data|DB_PATH|Traceback|sqlite3|__\w+__)\b')
TALK = ('ee roju em jarigindi', 'pending drafts entha', 'pack 3 files pampu',
        'moodo pack sell chey', 'em cheyali ippudu?', '2 + 2', 'hello')
OWNER_CHAT = int('1234' '5678')
FRIENDLY = 'Ee command lo chinna problem vachindi; robot fix check chestondi.\nNext: /status'


def cases():
    import tg_menu
    values = []
    for entry in tg_menu.collect_all_commands():
        values.append(entry['cmd'])
        values.extend(entry.get('words') or [])
    return list(dict.fromkeys(str(v).strip() for v in values + list(TALK) if str(v).strip()))


def check_reply(messages, crashed=False):
    if crashed:
        return 'crash'
    if not messages:
        return 'no_reply'
    for message in messages:
        if len(str(message).splitlines()) > 15:
            return 'long_reply'
        if INSIDE.search(str(message)):
            return 'inside_name'
    if 'Next:' not in str(messages[-1]):          # texts to copy come before it, without a Next line
        return 'missing_next'
    return ''


def guard(function):
    """Last boundary around core commands/callbacks/talk, preserving other messages."""
    @functools.wraps(function)
    def safe(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except (Exception, SystemExit) as exc:
            import telegram_inbox as inbox
            # Each public entry point has a different positional DB argument.
            index = {'handle_command': 2, 'handle_callback': 3, 'call_plugins': 3}[function.__name__]
            db = kwargs.get('db_path', args[index] if len(args) > index else None)
            inbox.record_plugin_crash(function, '', exc, db_path=db)
            return (True, {'text': FRIENDLY}) if function.__name__ == 'call_plugins' else FRIENDLY
    return safe


def backup(source, dest):
    with sqlite3.connect(str(source)) as src, sqlite3.connect(str(dest)) as target:
        src.backup(target)


def audit_guard(sandbox):
    sandbox=Path(sandbox).resolve()
    def audit(event, args):
        if event == 'socket.gethostname':          # reads this computer's own name; nothing leaves the machine
            return
        if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.fork', 'os.forkpty'}:
            raise PermissionError('Self-check external actions blocked')
        targets = []
        if event == 'sqlite3.connect':
            from urllib.parse import unquote, urlsplit
            name=os.fsdecode(args[0])
            if name == ':memory:':
                return
            if name.startswith('file:'):
                parts=urlsplit(name)
                if parts.netloc:
                    raise PermissionError('Self-check database blocked')
                if parts.path == ':memory:':
                    return
                name=unquote(parts.path)
            targets=[name]
        elif event == 'open':
            path, mode, flags = args
            if isinstance(path, (str, bytes, os.PathLike)) and (flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)):
                targets = [path]
        elif event in {'os.remove', 'os.rmdir', 'os.mkdir', 'os.chmod', 'os.truncate'}:
            targets = [args[0]]
        elif event in {'os.rename', 'os.link', 'os.symlink'}:
            targets = list(args[:2])
        fd_positions={'os.remove':(1,), 'os.rmdir':(1,), 'os.mkdir':(2,), 'os.chmod':(2,),
                      'os.rename':(2,3), 'os.link':(2,3)}
        if any(len(args)>i and isinstance(args[i],int) and args[i]>=0 for i in fd_positions.get(event,())):
            raise PermissionError('Self-check directory handle blocked')
        for path in targets:
            path = Path(os.fsdecode(path)).resolve()
            if path != sandbox and sandbox not in path.parents:
                raise PermissionError('Self-check state write blocked')
    return audit


def child(seed, output):
    """The audit boundary applies only to this isolated child, never the real inbox."""
    sandbox = output.parent.resolve()
    sys.addaudithook(audit_guard(sandbox))
    import telegram_inbox as inbox
    import guardrails
    import product_builder
    import tg_menu
    products = sandbox / 'products'
    products.mkdir(exist_ok=True)
    product_builder.PRODUCTS_DIR = str(products)
    os.environ.update(CHILLI_PRODUCTS_DIR=str(products), CHILLI_MARKETING_DIR=str(sandbox/'marketing'))
    plugins = inbox.discover_plugins()
    seen_handlers=[]
    def tracked(handle,name):
        @functools.wraps(handle)
        def call(*args,**kwargs):
            result=handle(*args,**kwargs)
            if result is not None:
                seen_handlers.append(name)
            return result
        return call
    for plugin in plugins:
        plugin.handle=tracked(plugin.handle,plugin.__name__)
    registry = cases()
    tempfile.tempdir = str(sandbox)
    # Capture real final replies; no Telegram or file upload can leave this process.
    messages = []
    inbox.send_text = lambda token, chat, text, *a, **k: messages.append(str(text)) or True
    inbox._call = lambda *a, **k: {'ok': True}
    inbox.send_document = lambda token, chat, path, caption='', **k: messages.append(caption or 'File check ayyindi.\nNext: /files') or True
    inbox.send_photo = inbox.send_document
    inbox.send_media_group = inbox.send_document
    def timeout(signum, frame):
        raise TimeoutError('Self-check command timed out')
    previous = signal.signal(signal.SIGALRM, timeout)
    results = []
    try:
        import phone_check
        import phone_edge
        import phone_words
        empty = sandbox / 'empty.db'
        guardrails.connect(str(empty)).close()
        commands = [text for text in registry if text.startswith('/')]
        facts, first = {seed: phone_check.truth(str(seed)), empty: phone_check.truth(str(empty))}, {}
        # His own robot with every word, then an empty one with every command (the commands come first: a word is compared with its command).
        plan = [(seed, n, text) for n, text in sorted(enumerate(registry), key=lambda row: not row[1].startswith('/'))] + [(empty, registry.index(t), t) for t in commands]
        db = sandbox / 'case.db'
        for source, index, text in plan:
            backup(source, db)
            guardrails.DB_PATH = str(db)
            messages.clear()
            seen_handlers.clear()
            def crash_id():
                with sqlite3.connect(str(db)) as conn:
                    try:
                        return conn.execute('SELECT COALESCE(MAX(id),0) FROM plugin_crashes').fetchone()[0]
                    except sqlite3.OperationalError:
                        return 0
            before_crash = crash_id()
            problem, wrong, began = '', [], time.perf_counter()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    signal.setitimer(signal.ITIMER_REAL, 10.0)
                    inbox.process_updates('selfcheck', str(OWNER_CHAT), str(db), _worker_update={'update_id': index + 1, 'message': {
                        'message_id': index + 1, 'chat': {'id': OWNER_CHAT}, 'text': text}})
                    problem = check_reply(messages, crash_id() > before_crash)
                except (Exception, SystemExit):
                    problem = 'crash'
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)
                answer = {'messages': [('text', message, None) for message in messages], 'seconds': round(time.perf_counter() - began, 2),
                          'crash': problem == 'crash' and 'crash' or '', 'part': seen_handlers[-1] if seen_handlers else ''}
                wrong = phone_check.judge(answer, facts[source])
                command = phone_words.table().get(text, '')
                if source == seed and text.startswith('/'):
                    first[text] = answer
                elif command in first and text not in phone_words.OWN and not phone_check.same(answer, first[command], command):
                    wrong.append('the word brings something else')
            if source == seed or problem:
                results.append({'case': index, 'phrase': text, 'problem': problem, 'handlers':list(dict.fromkeys(seen_handlers)), 'wrong': wrong,
                                'errors': [r['error_class'] for r in inbox.plugin_crashes(str(db))[:2]] if problem == 'crash' else []})
            else:
                results.append({'case': index, 'phrase': text, 'problem': '', 'wrong': wrong, 'empty': True})
            # Never retain copied private rows after checking a command.
            for suffix in ('', '-wal', '-shm', '-journal'):
                Path(str(db)+suffix).unlink(missing_ok=True)
        results.extend({'case': len(registry) + index, 'phrase': name, 'problem': 'load_error', 'errors': []}
                       for index, name in enumerate(sorted(inbox._PLUGIN_IMPORT_ERRORS_LOGGED)))
    finally:
        signal.signal(signal.SIGALRM, previous)
    output.write_text(json.dumps(results))


def run(db_path=None, now=None, force=False, runner=subprocess.run):
    import telegram_inbox as inbox
    now = now or dt.datetime.now(dt.timezone.utc)
    day = now.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    prior = inbox.get_state(KEY, None, db_path)
    try:
        prior = json.loads(prior) if isinstance(prior, str) else prior
    except ValueError:
        prior = None
    if not force and isinstance(prior, dict) and prior.get('day') == day:
        publish_problem(prior)
        return prior
    with tempfile.TemporaryDirectory(prefix='telegram-selfcheck-') as directory:
        directory = Path(directory)
        seed, output = directory/'seed.db', directory/'result.json'
        conn = __import__('guardrails').connect(db_path)
        with sqlite3.connect(str(seed)) as target:
            conn.backup(target)
        conn.close()
        env = {k: v for k,v in os.environ.items() if k in {'PATH','LANG','TZ'}}
        env.update(CHILLI_TEST='1', CHILLI_SELFCHECK='1', TELEGRAM_CHAT_ID=str(OWNER_CHAT), TELEGRAM_BOT_TOKEN='selfcheck-fixture', HOME=str(directory), TMPDIR=str(directory), PYTHONDONTWRITEBYTECODE='1')
        try:
            result = runner([sys.executable, str(Path(__file__).resolve()), '--child', str(seed), str(output)],
                            env=env, cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
            if result.returncode != 0 or not output.is_file():
                raise RuntimeError('Telegram self-check could not finish')
            rows = json.loads(output.read_text())
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            rows = [{'case': 0, 'phrase': '/selfcheck', 'problem': 'checker_failed', 'errors': [type(exc).__name__]}]

    unhappy = [r for r in rows if r.get('wrong') or r['problem']]
    asked, rows = len(rows), [r for r in rows if not r.get('empty')]
    report = {'day': day, 'total': len(rows), 'ok': sum(not r['problem'] for r in rows), 'at': now.isoformat(),
              'asked': asked, 'right': asked - len(unhappy),        # gate O1: every single answer, also those of an empty robot
              'wrong': [{'phrase': r['phrase'], 'wrong': (r.get('wrong') or [r['problem']])[:3]} for r in unhappy[:20]],
              'problems': [r for r in rows if r['problem']],
              'handlers_seen':sorted({name for r in rows for name in r.get('handlers',[])})}
    inbox.set_state(KEY, json.dumps(report), db_path)
    publish_problem(report)
    return report


def publish_problem(report):
    if report.get('problems') and os.environ.get('RUNNER_TEMP'):
        import run_failure
        if any(r.get('problem') in {'checker_failed', 'load_error'} for r in report['problems']):
            run_failure.write_summary(Path(os.environ['RUNNER_TEMP'])/'failure.txt', 'inbox',
                                      'Telegram self-check could not finish.')
            return
        indices = ','.join(str(r['case']) for r in report['problems'][:20])
        run_failure.write_summary(Path(os.environ['RUNNER_TEMP'])/'failure.txt', 'inbox',
                                  'Telegram self-check failed cases: ' + indices)


def line(db_path=None):
    import telegram_inbox as inbox
    try:
        report = json.loads(inbox.get_state(KEY, '{}', db_path))
        return f"Telegram self-check: {report['ok']}/{report['total']} " + ('OK' if report['ok']==report['total'] else 'fix check chestondi')
    except (ValueError, KeyError, TypeError):
        return 'Telegram self-check: next run lo check chestundi'


if __name__ == '__main__' and sys.argv[1:2] == ['--child']:
    child(Path(sys.argv[2]), Path(sys.argv[3]))
