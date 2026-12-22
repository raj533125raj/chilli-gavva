"""R1-G-1: does a command this running copy does not know already exist in the newest code on GitHub?

One robot run can last over an hour, so the owner may type a command that was added after the run started. Only
the public file list and the few tg_*.py files that differ from this copy are read (plain text, never executed).
Bounded: one look per 10 minutes, at most MAX_FILES files, short timeouts; any problem means "not known".
"""
import datetime as dt
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_KEY = 'newer_commands'
MAX_FILES = 15
TIMEOUT = 5
BUDGET_SECONDS = 12     # the owner's reply never waits longer than this for GitHub
FRESH_MINUTES = 10
TEXT = 'Ee command kotha update lo undi; konchem sepu aagi malli pampandi.\nNext: 1 ganta tarvata malli pampandi.'
_CMD = re.compile(r"""['"]cmd['"]\s*:\s*['"](/[a-z][a-z0-9_]{0,31})['"]""")
_FILE = re.compile(r'tg_[a-z0-9_]+\.py')


def commands_in(source):
    """Slash commands a plugin file declares in COMMANDS, read as text."""
    return set(_CMD.findall(str(source or '')))


def _blob(path):
    data = path.read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def _get(url):
    """(code, text): one plain https GET. The run's own GitHub token goes only to api.github.com, never elsewhere."""
    headers = {'User-Agent': 'chilli-robot'}
    token = os.environ.get('GITHUB_TOKEN', '').strip()
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as response:
            return int(getattr(response, 'status', 200)), response.read(1024 * 1024).decode('utf-8', 'replace')
    except urllib.error.HTTPError as exc:
        exc.close()
        return int(exc.code), ''


def look(repo, fetch=None, root=None):
    """Commands declared by tg_*.py files on the newest main that differ from this copy (None = could not read)."""
    fetch, root = fetch or _get, Path(root or ROOT)
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', str(repo or '')):
        return None
    started = time.monotonic()
    try:
        code, body = fetch(f'https://api.github.com/repos/{repo}/git/trees/main')   # root files only
        rows = json.loads(body).get('tree') if code == 200 else None
        if not isinstance(rows, list):
            return None
        changed = []
        for row in rows:
            name = str(row.get('path') or '') if isinstance(row, dict) else ''
            if _FILE.fullmatch(name) and not ((root / name).is_file() and _blob(root / name) == row.get('sha')):
                changed.append((not (root / name).is_file(), name))
        found = set()
        for _new, name in sorted(changed, key=lambda item: (not item[0], item[1]))[:MAX_FILES]:   # new files first
            if time.monotonic() - started > BUDGET_SECONDS:
                break
            code, source = fetch(f'https://raw.githubusercontent.com/{repo}/main/{name}')
            if code == 200:
                found |= commands_in(source)
        return found
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def has(command, db_path=None, now=None, fetch=None, root=None):
    """True only when the newest code really declares this command. Never raises."""
    word = str(command or '').strip().split(maxsplit=1)
    name = word[0].split('@')[0].lower() if word else ''
    if not re.fullmatch(r'/[a-z][a-z0-9_]{0,31}', name):
        return False
    if fetch is None and os.environ.get('CHILLI_TEST') == '1':
        return False   # tests never use the network
    repo = os.environ.get('GITHUB_REPOSITORY', '')
    if not repo:
        return False
    try:
        import gumroad_autolist as auto
        now = now or dt.datetime.now(dt.timezone.utc)
        saved = auto.get(STATE_KEY, {}, db_path) or {}
        try:
            age = (now - dt.datetime.fromisoformat(saved['ts'])).total_seconds() / 60
        except (KeyError, TypeError, ValueError):
            age = None
        if age is None or not 0 <= age < FRESH_MINUTES:
            found = look(repo, fetch, root)
            saved = {'ts': now.isoformat(), 'commands': sorted(found or [])}
            auto.put(STATE_KEY, saved, db_path)
        return name in (saved.get('commands') or [])
    except Exception:
        return False
