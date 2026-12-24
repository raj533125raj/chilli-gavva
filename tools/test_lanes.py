#!/usr/bin/env python3
"""The right tests for each change: only those that can notice it.

  python tools/test_lanes.py --map MAP.json --base SHA            the tests for the change SHA..HEAD, one per line
  python tools/test_lanes.py --map MAP.json --files a.py,b.json   the same for named files

How it knows: while ALL tests run (once a night), a small recorder writes down which files of this repository every
test really opened, which folders it listed, which modules it looked for and did not find, and which programs it
started. A test that opened none of the changed files gives the same answer as before, so it can wait for the night.

Always all tests: no map, a map of another code line, a changed core file, or anything unclear.
Always in the lane: the guards, changed and new tests, tests the map does not know, and "blind" tests (they start
programs whose reading the recorder cannot see).
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FORM = 2
GUARDS = ('tests.test_r22_markdown_currency', 'tests.test_secret_guard', 'tests.test_autofix_control_copy')
# A change here can change how every test runs.
CORE = re.compile(r'^(?:requirements[^/]*\.txt|\.python-version|pyproject\.toml|setup\.cfg|tests/__init__\.py|'
                  r'tests/(?!test_)[^/]+\.py|tools/(?:run_tests_chunked|test_lanes|ci_test_plan)\.py|test_cache\.py|'
                  r'tools/test-chunk-times\.json|\.github/workflows/.+)$')
# Files that no test result may depend on: written by the robot itself, or notes for people.
STATE = re.compile(r'^(?:agent_data\.db\.enc|products\.tar\.gz\.enc.*|products\.version|\.scheduler_locks/.*|web/data/status\.json)$')

# Runs inside every Python process of a test. It only writes down names; it changes nothing.
RECORDER = r'''
import os, sys
def _v6_record():
    out, root = os.environ.get("V6_TOUCH_FILE"), os.environ.get("V6_TOUCH_ROOT")
    if not out or not root:
        return
    root = os.path.realpath(root) + os.sep
    seen, busy = set(), []
    def note(kind, name):
        if (kind, name) in seen:
            return
        seen.add((kind, name))
        handle = os.open(out, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(handle, (kind + "\t" + name.replace("\n", " ") + "\n").encode("utf-8", "replace"))
        finally:
            os.close(handle)
    def inside(path):
        if isinstance(path, int) or path is None:
            return None
        full = os.path.join(os.getcwd(), os.fsdecode(path))
        full = os.path.normpath(full)
        if not full.startswith(root):
            full = os.path.realpath(full)
        return full[len(root):] if (full + os.sep).startswith(root) else None
    def wanted(frame):
        """Which names of the folder count: '//' + a pattern, or '' when the caller sees them all."""
        last = os.path.basename(frame.f_code.co_filename)
        if last == "pathlib.py":
            for _step in range(3):
                selector = frame.f_locals.get("self")
                kind = type(selector).__name__
                if kind == "_WildcardSelector":
                    return "//" + selector.match.__self__.pattern
                if kind == "_RecursiveWildcardSelector":
                    return "//"                  # looks for folders only, and lists each of them afterwards
                frame = frame.f_back
                if frame is None or os.path.basename(frame.f_code.co_filename) != last:
                    return ""
        elif last == "glob.py":
            for _step in range(4):
                if frame.f_code.co_name == "_glob1" and isinstance(frame.f_locals.get("pattern"), str):
                    return "//" + frame.f_globals["fnmatch"].translate(frame.f_locals["pattern"])
                frame = frame.f_back
                if frame is None or os.path.basename(frame.f_code.co_filename) != last:
                    return ""
        return ""
    def hook(event, args):
        if busy or event not in ("open", "os.listdir", "os.scandir", "import", "subprocess.Popen", "sqlite3.connect"):
            return
        busy.append(1)
        try:
            if event in ("open", "sqlite3.connect"):
                name = inside(args[0])
                if name and not name.startswith("<"):
                    if "__pycache__" in name:
                        folder, last = name.split("__pycache__" + os.sep, 1)
                        name = folder + last.split(".", 1)[0] + ".py"
                    note("file", name)
            elif event == "import":
                note("import", str(args[0]).split(".")[0])
            elif event == "subprocess.Popen":
                command = args[1] if isinstance(args[1], (list, tuple)) else [args[1]]
                words = [os.fsdecode(word) for word in command if isinstance(word, (str, bytes, os.PathLike))]
                program = os.path.basename(str(words[0] if words else args[0]).split(" ")[0])
                where = inside(args[2] or os.getcwd())
                child = args[3] if args[3] is not None else os.environ
                watched = "V6_TOUCH_FILE" in child and "PYTHONPATH" in child
                if program == "node" and words[1:2] == ["--check"]:
                    watched = True               # looks at the grammar of one script and runs nothing
                note("program", program + "\t" + ("here" if where is not None else "elsewhere") + "\t" + ("seen" if watched else "unseen"))
                for word in words[1:]:
                    if len(word) < 400 and (os.sep in word or "." in word):
                        name = inside(word)
                        if name and os.path.isfile(root + name):
                            note("file", name)
            else:
                frame = sys._getframe(1)
                if "importlib" not in frame.f_code.co_filename:
                    name = inside(args[0] if args and args[0] is not None else ".")
                    if name is not None:
                        note("folder", (name or ".") + wanted(frame))
        except Exception:
            pass
        finally:
            busy.pop()
    sys.addaudithook(hook)
_v6_record()
'''
# Programs that read only the files named in their command line.
PLAIN = {'pdftoppm', 'pdftotext', 'pdfinfo', 'openssl', 'ffmpeg', 'ffprobe', 'true', 'false', 'sleep', 'echo', 'kill', 'ps',
         'fc-list', 'uname', 'which'}


def read_record(path):
    """{'files': [...], 'folders': [...], 'missing': [...], 'blind': why or ''} of one test file."""
    files, folders, wanted, blind = set(), set(), set(), set()
    try:
        lines = Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return {'files': [], 'folders': [], 'missing': [], 'blind': 'nothing was recorded'}
    for line in lines:
        kind, _, name = line.partition('\t')
        if kind == 'file':
            files.add(name)
        elif kind == 'folder':
            folders.add(name)
        elif kind == 'import':
            wanted.add(name)
        elif kind == 'program':
            program, where, seen = (name.split('\t') + ['', ''])[:3]
            if program in PLAIN or seen == 'seen' and (program == 'node' or program.startswith('python')):
                continue
            if where == 'here' or program.startswith('python'):
                blind.add(program)
    known = {Path(name).stem for name in files if name.endswith('.py')} | {name.split('/')[-2] for name in files if name.endswith('/__init__.py')}
    missing = sorted(name for name in wanted - known if name not in sys.stdlib_module_names and re.fullmatch(r'\w+', name))
    return {'files': sorted(files), 'folders': sorted(folders), 'missing': missing, 'blind': ', '.join(sorted(blind))}


def module_of(path):
    match = re.fullmatch(r'tests/(test_\w+)\.py', path)
    return 'tests.' + match.group(1) if match else None


def noticed(path, folders):
    """True when a test that listed these folders would see that this file came or went."""
    listed = {entry.split('//', 1)[0] for entry in folders}
    for entry in folders:
        folder, marked, pattern = entry.partition('//')
        rest = path if folder == '.' else path[len(folder) + 1:] if path.startswith(folder + '/') else None
        if not rest:
            continue
        first, _, deeper = rest.partition('/')
        if not marked or pattern and re.fullmatch(pattern, first):
            return True
        # A folder search goes on into every folder it finds. One that was not there on that night would be new to it.
        if not pattern and deeper and (first if folder == '.' else folder + '/' + first) not in listed:
            return True
    return False


def lane(changes, record, tests):
    """(modules, why). changes = [(letter, path)], letter A, M or D. modules None = all tests."""
    if not record or record.get('form') != FORM or not record.get('tests'):
        return None, 'no usable map yet'
    known, picked, why = record['tests'], {}, None
    changes = [(letter, path) for letter, path in changes if not STATE.match(path)]
    for letter, path in changes:
        if CORE.match(path):
            return None, 'core file: ' + path
        if letter not in 'AMD':
            return None, f'unclear change ({letter}): {path}'
    for name in tests:
        if name not in known:
            picked[name] = 'not in the map'
        elif known[name]['blind']:
            picked[name] = 'starts ' + known[name]['blind']
    for letter, path in changes:
        own = module_of(path)
        if own in tests:
            picked[own] = 'changed itself'
        stem = Path(path).stem
        for name in tests:
            row = known.get(name)
            if not row or name in picked:
                continue
            if path in row['files']:
                picked[name] = 'opens ' + path
            elif letter in 'AD' and own is None and noticed(path, row['folders']):
                picked[name] = f'lists the folder of {path}'
            elif letter == 'A' and stem in row['missing']:
                picked[name] = f'was looking for {stem}'
            elif letter in 'AD' and own and noticed(path, row['folders']):
                picked[name] = 'lists the tests'
    for name in GUARDS:
        if name in tests:
            picked.setdefault(name, 'guard')
    return picked, why or f'{len(picked)} of {len(tests)} test files'


def changes_since(base, head='HEAD', root=ROOT):
    done = subprocess.run(['git', 'diff', '--name-status', '--no-renames', '-z', base, head], cwd=root, capture_output=True, timeout=60)
    if done.returncode:
        raise ValueError('git does not know this base')
    parts = done.stdout.decode('utf-8', 'replace').split('\0')
    return [(parts[i][:1], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]


def all_tests(root=ROOT):
    return [f'tests.{path.stem}' for path in sorted((Path(root) / 'tests').glob('test_*.py'))]


def load_map(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError, TypeError):
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--map', required=True)
    parser.add_argument('--base')
    parser.add_argument('--files')
    parser.add_argument('--why', action='store_true')
    args = parser.parse_args(argv)
    tests = all_tests()
    try:
        changes = [('M', name) for name in args.files.split(',')] if args.files else changes_since(args.base)
        picked, why = lane(changes, load_map(args.map), tests)
    except (ValueError, TypeError, KeyError, subprocess.SubprocessError, OSError) as problem:
        picked, why = None, f'{type(problem).__name__}'
    print('Lane: ' + ('all tests, ' if picked is None else '') + why, file=sys.stderr)
    for name in tests if picked is None else sorted(picked):
        print(name + (f'  ({picked[name]})' if args.why and picked else ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
