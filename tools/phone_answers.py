#!/usr/bin/env python3
"""Y3-A-1: is every answer on the owner's phone right?

  python tools/phone_answers.py [--worlds empty,normal,full,broken,sale] [--only REGEX] [--jobs N] [--json FILE] [--table FILE.md] [--show REGEX]

Every command and every word for it is typed into the real inbox (telegram_inbox.process_updates) of five robots. Each question gets its own
copy of the database. Nothing leaves the machine: Telegram, the shop and every other address are stand-ins, the network is closed.
For each answer: is it there, is it TRUE (numbers against the database), at most five lines, no inside words, and does its Next line work when
he follows it, five steps deep?
"""
import argparse
import collections
import contextlib
import datetime as dt
import io
import json
import multiprocessing
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

WORLDS = ('empty', 'normal', 'full', 'broken', 'sale')
CHAT = str(int('4242' '4242'))
TOKEN = '1:fixture'
DEEP = 5
from phone_check import LOST, STEP, judge, next_line, same, truth  # noqa: E402


def clone(source, target):
    """A separate copy that takes no space where the disk can do that (macOS clone); a changed copy never changes the original."""
    if sys.platform == 'darwin' and subprocess.run(['/bin/cp', '-Rc', str(source), str(target)], capture_output=True).returncode == 0:
        return
    shutil.copytree(source, target, dirs_exist_ok=True)


# ---- the five robots -------------------------------------------------------------------------------------------------------------
def build(home, log=print):
    """Make the five robots below `home` once; each is a folder with agent_data.db and products/."""
    import gumroad_autolist as auto
    import guardrails
    import month_rehearsal as month
    import product_builder as builder
    now = dt.datetime.now(dt.timezone.utc)
    home = Path(home)

    def at(name):
        root = home / name
        (root / 'products').mkdir(parents=True, exist_ok=True)
        return root, str(root / 'agent_data.db'), root / 'products'

    root, db, products = at('empty')
    guardrails.connect(db).close()
    if not (home / 'normal.txt').is_file():             # the slow part (real packs) is kept when a later step breaks
        log(f'normal: {build_normal(*at("normal"), now)}')
        (home / 'normal.txt').write_text(now.isoformat())
    with auto.connect(str(home / 'normal' / 'agent_data.db')) as conn:
        ready = [row[0] for row in conn.execute("SELECT aid FROM gumroad_attempts WHERE state='listed' ORDER BY aid")]
    for name in ('full', 'broken', 'sale'):
        if (home / name).exists():
            shutil.rmtree(home / name)
        clone(home / 'normal', home / name)

    root, db, products = at('full')                     # 200 for sale: the same real folders under new numbers (clones, no space)
    folders = sorted((products / 'upload').iterdir())
    with auto.connect(db) as conn:
        import tg_listed
        for n in range(200 - len(ready)):
            aid, when = 1001 + n, now - dt.timedelta(days=2 + n // 2)
            source = folders[n % len(folders)]
            target = products / 'upload' / f"{aid}-{source.name.split('-', 1)[1]}"
            clone(source, target)
            title, url = f'Weekly Planner {n + 1}', f'https://gumroad.com/l/full-{aid}'
            conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,'public_draft',?,'{}','approved')", (aid, when.isoformat(), title))
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,?,'listed',?,?,'sheets',?)", (aid, auto.local_day(when), f'full-{aid}', url, title))
            conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)', (auto.local_day(when), aid))
        conn.commit()
    for n in range(200 - len(ready)):
        tg_listed.set_listed(1001 + n, f'https://gumroad.com/l/full-{1001 + n}', db, now - dt.timedelta(days=2 + n // 2))

    root, db, products = at('broken')                   # the shop refuses, the AI is away, nothing is ready
    shutil.rmtree(products)
    products.mkdir()
    auto.put('probe', {'ok': False, 'reason': 'server'}, db)
    root, db, products = at('sale')
    add_sale(db, now)
    for name in ('normal', 'full', 'sale'):             # as after a robot run
        settle(home / name, now)
    (home / 'ready.txt').write_text(now.isoformat())
    return home


def settle(root, now):
    """What the robot run itself does before he asks: a sell test that runs, and every pack looked at once."""
    import phone_ready
    import selltest
    db, products = str(root / 'agent_data.db'), root / 'products'
    with contextlib.redirect_stdout(io.StringIO()):
        if root.name == 'full':
            selltest.start(db, products, now)
        phone_ready.refresh(db, products, budget=600)


def build_normal(root, db, products, now):
    """Eight real packs, five of them for sale, three Drafts that wait for him."""
    import gumroad_autolist as auto
    import guardrails
    import month_rehearsal as month
    import product_builder as builder
    env = {'CHILLI_PRODUCTS_DIR': str(products), 'CHILLI_MARKETING_DIR': str(products / 'marketing'), 'GUMROAD_ACCESS_TOKEN': 'fixture-gumroad'}
    with patch.dict(os.environ, env), patch.object(builder, 'PRODUCTS_DIR', str(products)), patch.object(guardrails, 'DB_PATH', db), \
            patch.object(month, 'START', now), contextlib.redirect_stdout(io.StringIO()):
        world = month.World()
        ready = month.add_packs(db, products, 8)
        month.put_on_sale(world, db, products, ready[:5])
        with guardrails.connect(db) as conn:
            conn.execute("UPDATE approvals SET decided_ts=ts WHERE status='approved' AND decided_ts IS NULL")
        auto.put('probe', {'ok': True}, db)
        auto.put('enabled', True, db)
        for n in range(3):
            guardrails.request_approval('public_draft', f'Reading Log {n + 1}', json.dumps({'name': f'Reading Log {n + 1}'}), db_path=db)
    return f'{len(ready)} packs, {len(world.api.products)} for sale'


def add_sale(db, now):
    """The first sale, written by the robot's own sales watcher from the stand-in shop."""
    import gumroad_api
    import gumroad_autolist as auto
    import gumroad_sales
    import month_rehearsal as month
    world = month.World()
    world.now = now
    with auto.connect(db) as conn:
        rows = conn.execute("SELECT product_id,title,url FROM gumroad_attempts WHERE state='listed'").fetchall()
    for pid, name, url in rows:
        world.api.products[pid] = {'id': pid, 'name': name, 'published': True, 'short_url': url, 'price': 200, 'currency': 'usd'}
    client = gumroad_api.Client('fixture-gumroad', opener=world.open)
    with patch.dict(os.environ, {'GUMROAD_ACCESS_TOKEN': 'fixture-gumroad'}), contextlib.redirect_stdout(io.StringIO()):
        gumroad_sales.watch(db, now - dt.timedelta(minutes=30), client, lambda text: True)
        world.api.sales.insert(0, {'id': 'sale-1', 'product_id': rows[0][0], 'created_at': (now - dt.timedelta(minutes=5)).isoformat(), 'price': 200,
                                   'currency': 'usd', 'paid': True})
        gumroad_sales.watch(db, now, client, lambda text: True)


# ---- one phone -------------------------------------------------------------------------------------------------------------------
class Phone:
    """One robot of the five; ask() types one text into a fresh copy, go_on() types into the same copy."""

    def __init__(self, world, home):
        self.source = Path(home) / world
        self.box = tempfile.TemporaryDirectory(prefix=f'phone-{world}-')
        self.root = Path(self.box.name)
        clone(self.source / 'products', self.root / 'products')
        self.db, self.sent, self.count, self.stack = str(self.root / 'agent_data.db'), [], 0, contextlib.ExitStack()

    def __enter__(self):
        import guardrails
        import notify
        import phone_easy
        import product_builder as builder
        import telegram_inbox as inbox
        products = self.root / 'products'
        env = {'TELEGRAM_CHAT_ID': CHAT, 'TELEGRAM_BOT_TOKEN': TOKEN, 'CHILLI_PRODUCTS_DIR': str(products), 'CHILLI_MARKETING_DIR': str(products / 'marketing')}

        def text(token, chat, words, buttons=None, keyboard=None):
            self.sent.append(('text', phone_easy.say(inbox._scrub_outgoing(words)), buttons or keyboard))
            return True

        def file(kind):
            return lambda token, chat, path, caption='', **_k: self.sent.append((kind, str(caption or ''), None)) or True

        def shut(*_a, **_k):
            raise OSError('no network here')
        import phone_edge
        by = phone_edge.Answer.finish

        def finish(answer):
            self.part = answer.part or self.part
            return by(answer)
        for patched in (patch.object(phone_edge.Answer, 'finish', finish), patch.dict(os.environ, env), patch.object(builder, 'PRODUCTS_DIR', str(products)), patch.object(guardrails, 'DB_PATH', self.db),
                        patch.object(guardrails, 'KILL_FILE', str(self.root / 'KILL_SWITCH')), patch.object(notify, '_cfg', return_value={}),
                        patch.object(inbox, 'send_text', text), patch.object(inbox, 'send_document', file('file')), patch.object(inbox, 'send_photo', file('photo')),
                        patch.object(inbox, 'send_media_group', file('photos')), patch.object(inbox, '_call', lambda *a, **k: {'ok': True}),
                        patch('urllib.request.urlopen', shut), patch('socket.socket.connect', shut), patch('socket.create_connection', shut),
                        patch('time.sleep', lambda _s: None)):
            self.stack.enter_context(patched)
        self.cwd = os.getcwd()
        os.chdir(self.root)
        return self

    def __exit__(self, *problem):
        os.chdir(self.cwd)
        self.stack.__exit__(*problem)
        self.box.cleanup()

    def fresh(self):
        for ending in ('-wal', '-shm', '-journal'):
            Path(self.db + ending).unlink(missing_ok=True)
        shutil.copyfile(self.source / 'agent_data.db', self.db)

    def go_on(self, words):
        """Type `words`; {'messages': [(kind, text, buttons)], 'seconds', 'crash'}"""
        import telegram_inbox as inbox
        self.sent, self.count, crash, self.part = [], self.count + 1, '', ''
        update = {'update_id': self.count, 'message': {'message_id': self.count, 'date': int(time.time()), 'chat': {'id': int(CHAT)}, 'from': {'id': int(CHAT)}, 'text': words}}
        began, noise = time.perf_counter(), io.StringIO()
        with contextlib.redirect_stdout(noise), contextlib.redirect_stderr(noise):
            try:
                inbox.process_updates(TOKEN, CHAT, self.db, _worker_update=update)
            except (Exception, SystemExit) as problem:
                crash = f'{type(problem).__name__}: {str(problem)[:80]}'
        found = re.search(r'plugin crash: (.*)', noise.getvalue())
        return {'part': self.part, 'messages': list(self.sent), 'seconds': round(time.perf_counter() - began, 2), 'crash': crash or (found.group(1)[:110] if found else '')}

    def ask(self, words):
        self.fresh()
        return self.go_on(words)


# ---- the questions ---------------------------------------------------------------------------------------------------------------
def follow(phone, answer, words, known):
    """Do what the Next line says, up to five times. '' = every step worked. The first step is typed into the same robot, the later
    ones are asked once per robot (`known`) because many chains share them."""
    seen = [words]
    for _ in range(DEEP):
        said = [m for m in answer['messages'] if m[0] == 'text' and next_line(m[1])]
        if not said:
            return ''
        line = next_line(said[-1][1])
        if re.search(r'<[^>]+>|\bN\b', line):
            return f'he must fill in a gap himself: {line[:90]}'
        steps = STEP.findall(line)
        if not steps:
            return ''
        step = re.sub(r' (?:pampandi|chudandi|lo|tho|leda|ani|ki|malli|cheyandi|nokkandi|type|ante|tarvata|open)\b.*', '', steps[0])
        if step == words and len(seen) == 1 and not re.search(r'repu|ayyaka|chesaka|tarvata|vachaka', line):
            return f'goes in a circle: {line[:80]}'
        if step in seen:
            return ''
        seen.append(step)
        if len(seen) == 2:
            answer = phone.go_on(step)
        else:
            if step not in known:
                known[step] = phone.ask(step)
            answer = known[step]
        texts = '\n'.join(m[1] for m in answer['messages'])
        if answer['crash'] or not texts or any(word in texts.lower() for word in LOST):
            return f"dead end: {' -> '.join(seen)}"
    return ''


def questions():
    """[(command, what he types)]: the command itself and every word that is declared for it."""
    import tg_menu
    rows = []
    for entry in tg_menu.collect_all_commands():
        for words in dict.fromkeys([entry['cmd'], *(entry.get('words') or [])]):
            rows.append((entry['cmd'], str(words).strip()))
    return list(dict.fromkeys(rows))


def play(job):
    world, home, rows = job
    out = []
    with Phone(world, home) as phone:
        facts = truth(phone.source / 'agent_data.db')
        for words in ('/ready', '/today', '/sell'):          # the first answer of a new process also pays for loading the code
            phone.ask(words)
        commands, known = {}, {}
        for command, words in rows:
            answer = phone.ask(words)
            wrong = judge(answer, facts)
            import phone_words
            command = phone_words.table().get(words, command)          # two commands may claim one word: its own name wins
            if words != command:
                commands[command] = commands.get(command) or phone.ask(command)
                if words not in phone_words.OWN and not same(answer, commands[command], command):
                    wrong.append('the word brings something else')
            path = follow(phone, answer, words, known) if words == command and not answer['crash'] else ''
            out.append({'world': world, 'command': command, 'words': words, 'wrong': wrong + ([path] if path else []), 'seconds': answer['seconds'],
                        'answer': [m[1] for m in answer['messages']], 'files': sum(m[0] != 'text' for m in answer['messages'])})
    return out


def run(worlds=WORLDS, only='', jobs=0, home=None, log=print):
    home = Path(home or Path(os.environ.get('HOME', tempfile.gettempdir())) / 'phone-worlds')
    if not (home / 'ready.txt').is_file():
        build(home, log)
    rows = [row for row in questions() if re.search(only, row[0] + ' ' + row[1])]
    jobs = jobs or max(1, min(5, int((os.cpu_count() or 4) - os.getloadavg()[0]) // 2))
    cut = 4                                                     # every part gets some of the slow ones
    parts = [(world, str(home), rows[i::cut]) for world in worlds for i in range(cut) if rows[i::cut]]
    with multiprocessing.get_context('spawn').Pool(jobs) as pool:
        found = [row for part in pool.map(play, parts, chunksize=1) for row in part]
    return found


def table(found):
    """One row per command: which of its answers in the five robots is wrong."""
    by = collections.defaultdict(list)
    for row in found:
        by[row['command']].append(row)
    good = sum(not any(r['wrong'] for r in rows) for rows in by.values())
    lines = ['# Every answer on the phone', '', f'{good} of {len(by)} commands answer right in every robot; {sum(not r["wrong"] for r in found)} of {len(found)} single answers.', '',
             '| Command | Ways to ask | Slowest | Wrong |', '|---|---|---|---|']
    for command, rows in by.items():
        wrong = collections.Counter(w for r in rows for w in r['wrong'])
        lines.append(f"| {command} | {len({r['words'] for r in rows})} | {max(r['seconds'] for r in rows)}s | " + '; '.join(f'{w} ({n})' for w, n in wrong.most_common(4)).replace('|', '/')[:260] + ' |')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--worlds', default=','.join(WORLDS))
    parser.add_argument('--only', default='')
    parser.add_argument('--jobs', type=int, default=0)
    parser.add_argument('--home')
    parser.add_argument('--json', type=Path)
    parser.add_argument('--table', type=Path)
    parser.add_argument('--show', help='print the answers whose command matches')
    args = parser.parse_args(argv)
    began = time.time()
    found = run(args.worlds.split(','), args.only, args.jobs, args.home)
    if args.json:
        args.json.write_text(json.dumps(found, indent=1, ensure_ascii=False))
    if args.table:
        args.table.write_text(table(found))
    if args.show:
        for row in found:
            if re.search(args.show, row['command'] + ' ' + row['words']):
                print(f"== {row['world']} | {row['words']} | {row['wrong']}", *row['answer'], sep='\n')
    kinds = collections.Counter(re.sub(r'[\d.]+', '#', re.split(r':| [/<A-Z]', w)[0]) for r in found for w in r['wrong'])
    commands = {r['command'] for r in found}
    bad = {r['command'] for r in found if r['wrong']}
    print(f"{len(found)} answers, right {sum(not r['wrong'] for r in found)}; commands right {len(commands) - len(bad)} of {len(commands)}; {time.time() - began:.0f}s")
    print(dict(kinds.most_common(25)))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
