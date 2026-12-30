#!/usr/bin/env python3
"""safety_pins.py - every foreign action in a workflow is named by its exact fingerprint, with the version in the line above.

  python3 tools/safety_pins.py [FILE ...]            says what is not pinned (exit 1)
  python3 tools/safety_pins.py --write [FILE ...]    pins it

A name like @v5 can be moved to other code by whoever holds that repository; a fingerprint can not. To take a new version: read it
with `git ls-remote https://github.com/actions/NAME`, change the row here, run --write and the workflow tests.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
# Read with git ls-remote on 30 December 2026.
PINS = {
    ('checkout', 'v4'): ('11d5960a326750d5838078e36cf38b85af677262', 'v4.4.0'),
    ('checkout', 'v5'): ('fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09', 'v5.1.0'),
    ('cache', 'v5'): ('caa296126883cff596d87d8935842f9db880ef25', 'v5.1.0'),
    ('setup-python', 'v6'): ('ece7cb06caefa5fff74198d8649806c4678c61a1', 'v6.3.0'),
    ('configure-pages', 'v5'): ('983d7736d9b0ae728b81ab479565c72886d7745b', 'v5.0.0'),
    ('deploy-pages', 'v4'): ('d6db90164ac5ed86f2b6aed7e0febac5b3c0c03e', 'v4.0.5'),
    ('upload-artifact', 'v4'): ('ea165f8d65b6e75b540449e92b4886f43607fa02', 'v4.6.2'),
    ('download-artifact', 'v5'): ('634f93cb2916e3fdff6788551b99b062d0335ce0', 'v5.0.0'),
    ('upload-pages-artifact', 'v3'): ('56afc609e74202658d3ffba0e8f6dda462b719fa', 'v3.0.1'),
}
KNOWN = {sha: (name, version) for (name, _tag), (sha, version) in PINS.items()}
USES = re.compile(r'^(?P<space> *)(?P<dash>- )?uses: (?P<name>[\w./-]+)@(?P<ref>\S+) *$')


def pin(text):
    lines = []
    for line in text.split('\n'):
        match = USES.match(line)
        row = PINS.get((match['name'].split('/')[1], match['ref'])) if match and match['name'].startswith('actions/') else None
        if row:
            lines.append(f"{match['space']}# {match['name']} {row[1]}")
            line = line.replace('@' + match['ref'], '@' + row[0])
        lines.append(line)
    return '\n'.join(lines)


def loose(text):
    """Every use without a known fingerprint or without the right version in the line above."""
    found, lines = [], text.split('\n')
    for number, line in enumerate(lines):
        match = USES.match(line)
        if not match:
            if re.match(r'^ *(?:- )?uses:', line):
                found.append(f'line {number + 1}: not readable')
            continue
        known = KNOWN.get(match['ref'])
        if not known or known[0] != match['name'].split('/')[1] or lines[number - 1].strip() != f"# {match['name']} {known[1]}":
            found.append(f"line {number + 1}: {match['name']}@{match['ref'][:12]}")
    return found


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    write = '--write' in argv
    files = [Path(name) for name in argv if name != '--write'] or sorted((ROOT / '.github/workflows').glob('*.yml'))
    bad = 0
    for path in files:
        if write:
            path.write_text(pin(path.read_text()))
        for line in loose(path.read_text()):
            bad += 1
            print(f'{path.name} {line}')
    print(f'{bad} not pinned')
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
