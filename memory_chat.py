"""memory_chat.py - a copy of the robot's memory in the owner's own Telegram chat (Y1-F-2). Default OFF: /dbcare chat on.

Once a week the encrypted database as one silent file; once a month the whole pair and the code, in pieces under 45 MB.
Only encrypted bytes are sent, and only files of the last committed save, so every set is a true pair. Telegram's limit for a
bot is 50 MB a file and one message a second in one chat (https://core.telegram.org/bots/faq, read 25 December 2026).
Called by the Save state step before the database is packed, so what was sent is remembered in the same save. A piece without
an answer is sent again in the next run: twice in the chat is harmless, missing is not.
"""
import contextlib
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import memory_code

ROOT = Path(__file__).resolve().parent
SWITCH, PIECE, PAUSE, TRIES_A_DAY = 'memory_chat', 44 * 1024 * 1024, 1.2, 3


@contextlib.contextmanager
def _connect(db_path=None):
    """One short transaction, and the file is closed afterwards."""
    import guardrails
    conn = guardrails.connect(db_path)
    try:
        with conn:
            conn.execute('CREATE TABLE IF NOT EXISTS memory_chat_sends (period TEXT, part TEXT, sha256 TEXT, at TEXT, PRIMARY KEY (period, part, sha256))')
            yield conn
    finally:
        conn.close()


def _get(conn, key):
    row = conn.execute('SELECT value FROM control WHERE key=?', (key,)).fetchone()
    return row[0] if row else ''


def _put(conn, key, value):
    conn.execute('INSERT INTO control (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))


def is_on(db_path=None):
    with _connect(db_path) as conn:
        return _get(conn, SWITCH) == 'on'


def switch(on, db_path=None):
    with _connect(db_path) as conn:
        _put(conn, SWITCH, 'on' if on else 'off')


def periods(now):
    return '{}-W{:02}'.format(*now.isocalendar()[:2]), now.strftime('%Y-%m')


def parts(root, pointer, period, folder, client):
    """[(part name, path)] for one period; pieces are cut into `folder`. The monthly set holds everything of one save."""
    import state_store as store
    root, folder = Path(root), Path(folder)
    stamp = f"{period}-{pointer['sha256'][:8]}"
    database = root / store.DATABASE
    if 'W' in period:
        return [('database', database)]
    archive = root / store.ARCHIVE
    if not archive.is_file() or store.sha256(archive) != pointer['sha256']:
        # This run already packed newer products; the last save's own archive comes from the release.
        if client is None:
            raise store.StoreAway('no products of the last save here')
        archive = folder / store.ARCHIVE
        store.patiently(store.download_checked, pointer, client, archive)
    code = folder / memory_code.NAME
    git = subprocess.Popen(['git', 'archive', '--format=tar', 'HEAD', '--', '.', f':(exclude){store.ARCHIVE}.parts', f':(exclude){store.DATABASE}'],
                           cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    with git.stdout:
        memory_code.pack(git.stdout, code)
    if git.wait():
        raise ValueError('the code could not be read')
    paper = folder / store.POINTER
    store.atomic(paper, subprocess.run(['git', 'show', 'HEAD:' + store.POINTER], cwd=root, capture_output=True, check=True).stdout)
    return [('paper', paper), ('database', database)] + cut(code, 'code', stamp, folder) + cut(archive, 'products', stamp, folder)


def cut(path, word, stamp, folder):
    """Pieces under Telegram's limit; the names carry the order, and pieces of two sets can never be mixed."""
    rows, count = [], (path.stat().st_size + PIECE - 1) // PIECE
    with path.open('rb') as stream:
        for number in range(1, count + 1):
            piece = Path(folder) / f'{path.name}.{stamp}.part-{number:03}-of-{count:03}'
            with piece.open('wb') as target:
                left = PIECE
                while left and (block := stream.read(min(left, 1024 * 1024))):
                    target.write(block)
                    left -= len(block)
            rows.append((f'{word} {number}/{count}', piece))
    return rows


def committed(root):
    """The pointer of the last save, only when the encrypted database here is the one of that save."""
    import state_store as store

    def show(name):
        done = subprocess.run(['git', 'show', 'HEAD:' + name], cwd=root, capture_output=True)
        return done.stdout if done.returncode == 0 else None
    pointer = store.validate(json.loads(show(store.POINTER) or b'null'))
    here = (Path(root) / store.DATABASE).read_bytes()
    known = show(store.DATABASE)
    if known is not None and known != here:
        raise store.StoreError('the encrypted database here is not the last save')
    if known is None and store.validate_database(pointer.get('database'))['sha256'] != store.sha256(Path(root) / store.DATABASE):
        raise store.StoreError('the encrypted database here is not the last save')
    return pointer


def send_due(send, root=ROOT, db_path=None, now=None, client=None, seconds=200, clock=time.monotonic, sleep=time.sleep):
    """Send what is due. `send(path, name, caption)` -> True only when Telegram confirmed. Returns the parts that arrived."""
    import state_store as store
    import memory_watch
    now, end, done = now or dt.datetime.now(dt.timezone.utc), clock() + seconds, []
    if not is_on(db_path):
        return done
    week, month = periods(now)
    tries = f'memory_chat_try {now:%Y-%m-%d}'
    with _connect(db_path) as conn:
        due = [p for p in (month, week) if _get(conn, f'memory_chat_done {p[:4]}{"W" if "W" in p else "M"}') != p]
        used = int(_get(conn, 'memory_chat_tries').removeprefix(tries) or 0) if _get(conn, 'memory_chat_tries').startswith(tries) else 0
        if not due or used >= TRIES_A_DAY:
            return done
        _put(conn, 'memory_chat_tries', f'{tries}{used + 1}')
    pointer = committed(root)
    for period in due:
        with tempfile.TemporaryDirectory(prefix='memory-chat-') as folder:
            for part, path in parts(root, pointer, period, folder, client):
                mark = store.sha256(path)
                with _connect(db_path) as conn:
                    if conn.execute('SELECT 1 FROM memory_chat_sends WHERE period=? AND part=? AND sha256=?', (period, part, mark)).fetchone():
                        continue
                if clock() > end:
                    return done                          # the rest goes with the next run
                name = path.name if '/' in part else f'{period}-{pointer["sha256"][:8]}-{path.name}'
                if not send(path, name, f'Robot memory copy {period} · {part} · {mark[:12]}'):
                    return done
                with _connect(db_path) as conn:
                    conn.execute('INSERT OR IGNORE INTO memory_chat_sends VALUES (?,?,?,?)', (period, part, mark, now.isoformat()))
                done.append(f'{period} {part}')
                sleep(PAUSE)
        with _connect(db_path) as conn:
            _put(conn, f'memory_chat_done {period[:4]}{"W" if "W" in period else "M"}', period)
            if period == month:
                _put(conn, f'memory_chat_done {week[:4]}W', week)      # the monthly set holds this week's database too
            conn.execute('DELETE FROM memory_chat_sends WHERE at < ?', ((now - dt.timedelta(days=70)).isoformat(),))
        memory_watch.record('outside_copy', True, f'chat lo, {now:%d %b}', db_path, now)
        if period == month:
            break
    return done


def _telegram(path, name, caption):
    """One silent file to the owner's chat; True only with Telegram's own yes."""
    import notify
    import telegram_inbox
    ready, token, chat_id = notify._telegram_configured()
    if not ready:
        return False
    fields = {'chat_id': str(chat_id), 'caption': caption, 'disable_notification': 'true'}
    try:
        answer = telegram_inbox._call_multipart(token, 'sendDocument', fields, {'document': (name, Path(path).read_bytes())})
        return isinstance(answer, dict) and answer.get('ok') is True
    except Exception:                       # its text could hold the address with the token
        return False


def main():
    import state_store as store
    try:
        done = send_due(_telegram, client=store.configured_client())
        print(f'Memory copy in the chat: {len(done)} file(s) sent.')
    except Exception as exc:                # a copy that fails never stops the save
        print(f'Memory copy in the chat skipped: {type(exc).__name__}')
    return 0


if __name__ == '__main__':
    os.chdir(ROOT)
    sys.exit(main())
