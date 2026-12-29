#!/usr/bin/env python3
"""safety_secrets.py - 300 made-up secrets hidden in 20 forms: how many does secret_guard.py find? (Y5-H-3)

  python3 tools/safety_secrets.py [--table docs/Y5-SECRETS.md] [--guard OTHER_secret_guard.py]

Every value is random and made in memory; nothing here was ever a key. Wrong alarms are counted on the files of the repository and on
2,000 harmless texts that look a little like keys (hashes, picture names, numbers, sample addresses).
"""
import argparse
import base64
import gzip
import importlib.util
import io
import json
import os
from pathlib import Path
import random
import sqlite3
import string
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LETTERS = string.ascii_letters + string.digits


def secrets_of(chance):
    word = lambda count, letters=LETTERS: ''.join(chance.choice(letters) for _number in range(count))
    return {'groq': 'gs' + 'k_' + word(48), 'google': 'AI' + 'za' + word(35), 'github': 'gh' + 'p_' + word(36), 'github fine': 'github' + '_pat_' + word(22) + '_' + word(50),
            'openrouter': 'sk-' + 'or-v1-' + word(64, '0123456789abcdef'), 'telegram': word(10, '123456789') + ':A' + 'A' + word(33), 'nvidia': 'nva' + 'pi-' + word(60),
            'amazon': 'AK' + 'IA' + word(16, string.ascii_uppercase + '234567'), 'slack': 'xo' + 'xb-' + word(12, '123456789') + '-' + word(24), 'google secret': 'GOC' + 'SPX-' + word(28),
            'gitlab': 'gl' + 'pat-' + word(20), 'pinterest': 'pi' + 'na_' + word(60),
            # no shape of their own: only the exact value in the surroundings gives them away
            'cloudflare': word(40), 'gumroad': word(43), 'database key': word(44)}


NAMES = {'cloudflare': 'CF_API_TOKEN', 'gumroad': 'GUMROAD_ACCESS_TOKEN', 'database key': 'DB_KEY'}


def zipped(name, content):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr(name, content)
    return out.getvalue()


def picture(value):
    def part(kind, body):
        return len(body).to_bytes(4, 'big') + kind + body + zlib.crc32(kind + body).to_bytes(4, 'big')
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', b'\0\0\0\1\0\0\0\1\x08\0\0\0\0') + part(b'tEXt', b'Comment\0' + value.encode()) + part(b'IDAT', zlib.compress(b'\0\0')) + part(b'IEND', b'')


def pdf(value):
    stream = zlib.compress(f'BT /F1 12 Tf (Key {value}) Tj ET'.encode())
    return b'%%PDF-1.4\n1 0 obj\n<< /Length %d /Filter /FlateDecode >>\nstream\n' % len(stream) + stream + b'\nendstream\nendobj\n%%EOF'


def table(folder, value, blob=False):
    path = folder / 'agent.db'
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE notes(id INTEGER, body)')
        conn.execute('INSERT INTO notes VALUES(1,?)', (value.encode() if blob else f'note {value}',))
    conn.close()


# form -> writes the file(s) into a folder
FORMS = {
    'plain line': lambda f, v: (f / 'a.txt').write_text(f'one\n{v}\ntwo\n'),
    'in a program': lambda f, v: (f / 'a.py').write_text(f'KEY = "{v}"\n'),
    'setting without quotes': lambda f, v: (f / 'a.env').write_text(f'export MY_VALUE={v}\n'),
    'in an address': lambda f, v: (f / 'a.md').write_text(f'[x](https://example.com/a?b={quote(v, safe="")}&c=1)\n'),
    'cut in two with +': lambda f, v: (f / 'a.py').write_text(f'KEY = "{v[:len(v) // 2]}" + "{v[len(v) // 2:]}"\n'),
    'cut over two lines': lambda f, v: (f / 'a.py').write_text(f"KEY = ('{v[:9]}'\n       '{v[9:]}')\n"),
    'pieces in a list': lambda f, v: (f / 'a.json').write_text(json.dumps([v[:12], v[12:24], v[24:]])),
    'base64': lambda f, v: (f / 'a.txt').write_text('data ' + base64.b64encode(v.encode()).decode() + '\n'),
    'base64 of a whole file': lambda f, v: (f / 'a.txt').write_text(base64.encodebytes(json.dumps({'user': 'owner', 'key': v, 'more': 'x' * 40}).encode()).decode()),
    'hexadecimal': lambda f, v: (f / 'a.txt').write_text(v.encode().hex() + '\n'),
    'backwards': lambda f, v: (f / 'a.txt').write_text(v[::-1] + '\n'),
    'letters as \\u codes': lambda f, v: (f / 'a.json').write_text('{"a": "' + ''.join(f'\\u{ord(c):04x}' for c in v) + '"}'),
    'every letter with %': lambda f, v: (f / 'a.txt').write_text('q=' + ''.join(f'%{ord(c):02X}' for c in v)),
    'name of a picture': lambda f, v: (f / (v.replace(':', '_') if os.name == 'nt' else v)[:200]).with_name(v + '.png').write_bytes(picture('x')),
    'inside a picture': lambda f, v: (f / 'a.png').write_bytes(picture(v)),
    'inside a PDF': lambda f, v: (f / 'a.pdf').write_bytes(pdf(v)),
    'zip in a zip': lambda f, v: (f / 'a.zip').write_bytes(zipped('inner.zip', zipped('note.txt', 'x ' + v))),
    'packed text (gz)': lambda f, v: (f / 'a.log.gz').write_bytes(gzip.compress(f'line {v}\n'.encode())),
    'database, as bytes': lambda f, v: table(f, v, True),
    'Windows text (UTF-16)': lambda f, v: (f / 'a.txt').write_bytes(f'my key {v}\r\n'.encode('utf-16')),
}


def harmless(chance, count):
    hexa = lambda size: ''.join(chance.choice('0123456789abcdef') for _number in range(size))
    makers = (lambda: f'commit {hexa(40)}', lambda: f'"sha256": "{hexa(64)}"', lambda: 'data:image/png;base64,' + base64.b64encode(chance.randbytes(90)).decode(), lambda: f'photo_{hexa(12)}.png',
              lambda: f'order {chance.randrange(10**11)} total {chance.randrange(900)}', lambda: 'write to name@example.com', lambda: 'KEY = "{env:DB_KEY}"', lambda: f'https://example.com/a?b={hexa(20)}',
              lambda: base64.b64encode(' '.join(chance.choice(('budget', 'planner', 'week', 'page', 'habit', 'garden')) for _number in range(12)).encode()).decode(),
              lambda: f'signature {base64.urlsafe_b64encode(chance.randbytes(32)).decode()}')
    return [chance.choice(makers)() for _number in range(count)]


def load(path):
    spec = importlib.util.spec_from_file_location('guard_under_test', path)
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    return guard


def measure(guard, seed=5):
    chance, found, missed = random.Random(seed), {}, []
    old = {name: os.environ.get(name) for name in NAMES.values()}
    try:
        for form, write in FORMS.items():
            found[form] = 0
            for kind, value in secrets_of(chance).items():
                for name in NAMES.values():
                    os.environ.pop(name, None)
                if kind in NAMES:
                    os.environ[NAMES[kind]] = value
                with tempfile.TemporaryDirectory(prefix='secrets_') as folder:
                    write(Path(folder), value)
                    if guard.scan(['.'], root=folder, allow=[]):
                        found[form] += 1
                    else:
                        missed.append((form, kind))
        with tempfile.TemporaryDirectory(prefix='harmless_') as folder:
            for number, text in enumerate(harmless(chance, 2000)):
                (Path(folder) / f'{number}.txt').write_text(text)
            wrong = len({row[0] for row in guard.scan(['.'], root=folder, allow=[])})
    finally:
        for name, value in old.items():
            os.environ.pop(name, None)
            if value is not None:
                os.environ[name] = value
    return found, missed, wrong


def repository(guard):
    """(files, files with an alarm, seconds) of what is saved in git."""
    files = [name for name in subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\0') if name and (ROOT / name).is_file()]
    began = time.monotonic()
    alarms = guard.scan(files, root=str(ROOT))
    return len(files), sorted({row[0] + ' | ' + row[2] for row in alarms}), time.monotonic() - began


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--guard', default=str(ROOT / 'secret_guard.py'))
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    guard = load(args.guard)
    found, missed, wrong = measure(guard)
    count, alarms, seconds = repository(guard)
    kinds = len(secrets_of(random.Random(1)))
    lines = [f'| {form} | {number} of {kinds} |' for form, number in found.items()]
    text = '\n'.join(['| Form | Found |', '|---|---|', *lines, f'| **All** | **{sum(found.values())} of {kinds * len(FORMS)}** |', '',
                      f'Wrong alarms: {wrong} of 2000 harmless texts; {len(alarms)} of {count} files of the repository; {seconds:.1f} s for the repository.']) + '\n'
    if args.table:
        Path(args.table).write_text(text)
    print(text, *alarms[:20], missed[:30], sep='\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
