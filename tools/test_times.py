#!/usr/bin/env python3
"""Where the test time goes: one test file at a time, with what it built, drew and started.

  python tools/test_times.py --out TIMES.json [--only REGEX] [--again]     measure (goes on where it stopped)
  python tools/test_times.py --out TIMES.json --table docs/V6-TIMES.md     write the table of the 60 slowest

Every file runs in its own process with its own empty home and temp folder. A small watcher is loaded into that
process and into every Python process it starts. It only counts: it changes no result and skips no test.
"cpu" is the work itself. "seconds" also contains the waiting when other programs use the Mac, so compare cpu.
"""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import test_lanes  # noqa: E402
import test_net  # noqa: E402

LIMIT = 1500  # seconds for one file; a busy Mac may need twice the time GitHub gives

# Functions whose own time is worth knowing: module -> names.
HEAVY = {
    'product_builder': ('build_product', 'truth_check_folder', 'complete_buyer_zip'),
    'store_kits': ('build',),
    'gumroad_images': ('for_pack',),
    'marketing_auto': ('build_for_pack',),
    'site_builder': ('build',),
    'landing_page': ('build_all',),
    'cowork_channel': ('robot_day',),
}

WATCHER = r'''
import functools, hashlib, importlib.abc, json, os, sys, time
_out = os.environ.get("V6_TIMES_FILE")
if _out:
    def _note(*row):
        try:
            handle = os.open(_out, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            os.write(handle, (json.dumps(row) + "\n").encode())
            os.close(handle)
        except Exception:
            pass
    _heavy = json.loads(os.environ.get("V6_TIMES_HEAVY", "{}"))
    def _wrap(name, call):
        @functools.wraps(call)
        def timed(*args, **kwargs):
            began = time.perf_counter()
            try:
                return call(*args, **kwargs)
            finally:
                recipe = ""
                if name == "product_builder.build_product":
                    spec = args[0] if args else kwargs.get("spec")
                    recipe = hashlib.sha256(repr(spec).encode("utf-8", "replace")).hexdigest()[:12]
                _note("call", name, round(time.perf_counter() - began, 3), recipe)
        return timed
    def _patch(module):
        name = module.__name__
        if name == "PIL.Image":
            save = module.Image.save
            @functools.wraps(save)
            def counted(self, *args, **kwargs):
                _note("picture")
                return save(self, *args, **kwargs)
            module.Image.save = counted
        elif name == "subprocess":
            begin = module.Popen.__init__
            @functools.wraps(begin)
            def started(self, *args, **kwargs):
                command = args[0] if args else kwargs.get("args", "")
                first = command if isinstance(command, (str, bytes)) else (list(command) or [""])[0]
                _note("process", os.path.basename(str(first).split(" ")[0]))
                return begin(self, *args, **kwargs)
            module.Popen.__init__ = started
        elif name == "unittest.case":
            run = module.TestCase.run
            @functools.wraps(run)
            def test(self, result=None):
                began = time.perf_counter()
                try:
                    return run(self, result)
                finally:
                    _note("test", self.id(), round(time.perf_counter() - began, 3))
            module.TestCase.run = test
        for wanted in _heavy.get(name, ()):
            if callable(getattr(module, wanted, None)):
                setattr(module, wanted, _wrap(name + "." + wanted, getattr(module, wanted)))
    _names = {"PIL.Image", "subprocess", "unittest.case", *_heavy}
    class _Finder(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path=None, target=None):
            if name not in _names:
                return None
            _names.discard(name)
            for finder in sys.meta_path:
                if finder is self or not hasattr(finder, "find_spec"):
                    continue
                spec = finder.find_spec(name, path, target)
                if spec and spec.loader and hasattr(spec.loader, "exec_module"):
                    execute = spec.loader.exec_module
                    def exec_module(module, execute=execute):
                        execute(module)
                        _patch(module)
                    try:
                        spec.loader.exec_module = exec_module
                    except AttributeError:
                        return spec
                    return spec
            return None
    for _ready in list(_names):
        if _ready in sys.modules:
            _names.discard(_ready)
            _patch(sys.modules[_ready])
    sys.meta_path.insert(0, _Finder())
    os.register_at_fork(before=lambda: _note("fork"))
'''


def modules(tests_dir=None):
    return [f'tests.{path.stem}' for path in sorted((Path(tests_dir) if tests_dir else ROOT / 'tests').glob('test_*.py'))]


def child_cpu():
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime


def read_notes(path):
    """Sum the watcher's lines of one test file."""
    calls, builds, tests, starts = collections.defaultdict(lambda: [0, 0.0]), collections.Counter(), [], collections.Counter()
    pictures = forks = 0
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row[0] == 'call':
            calls[row[1]][0] += 1
            calls[row[1]][1] += row[2]
            if row[3]:
                builds[row[3]] += 1
        elif row[0] == 'picture':
            pictures += 1
        elif row[0] == 'process':
            starts[row[1]] += 1
        elif row[0] == 'fork':
            forks += 1
        elif row[0] == 'test':
            tests.append((row[2], row[1]))
    return {'pictures': pictures, 'processes': sum(starts.values()), 'forks': forks,
            'programs': dict(starts.most_common(6)), 'products': sum(builds.values()), 'recipes': dict(builds),
            'calls': {name: [count, round(seconds, 2)] for name, (count, seconds) in calls.items()},
            'inside_tests': round(sum(row[0] for row in tests), 2),
            'slow_tests': [[seconds, name.split('.', 2)[-1]] for seconds, name in sorted(tests, reverse=True)[:8]]}


def measure(name, home, limit=LIMIT, root=ROOT, packs=None):
    work = Path(tempfile.mkdtemp(prefix='times_', dir=home))
    try:
        (work / 'watch').mkdir()
        (work / 'tmp').mkdir()
        (work / 'home').mkdir()
        (work / 'watch' / 'sitecustomize.py').write_text(test_net.LOCK + WATCHER + test_lanes.RECORDER)
        notes = work / 'notes.jsonl'
        here = os.path.dirname(sys.executable)
        env = {'PATH': os.pathsep.join([here, *os.environ.get('V6_TOOLS_PATH', '').split(os.pathsep), '/usr/bin', '/bin']),
               'HOME': str(work / 'home'), 'TZ': 'UTC', 'CHILLI_TEST': '1', 'GITHUB_ACTIONS': 'true', 'CI': 'true',
               'LANG': 'C.UTF-8', 'TMPDIR': os.path.realpath(work / 'tmp'), 'PYTHONDONTWRITEBYTECODE': '1',
               # as on GitHub: the temp folder is in no git repository, also when somebody's home folder is one
               'GIT_CEILING_DIRECTORIES': os.path.realpath(work), 'Y2_NET_FILE': str(work / 'watch' / 'asked.txt'),
               'PYTHONPATH': os.pathsep.join([str(work / 'watch'), str(root), str(Path(root) / 'tests')]),
               'V6_TOUCH_FILE': str(work / 'touch'), 'V6_TOUCH_ROOT': str(root), 'V6_TIMES_FILE': str(notes), 'V6_TIMES_HEAVY': json.dumps(HEAVY)}
        if packs:   # as in a real test run: one folder of finished packs for all files
            env['CHILLI_TEST_CACHE'] = str(Path(packs).resolve())
        cpu, began = child_cpu(), time.monotonic()
        try:
            done = subprocess.run([sys.executable, '-m', 'unittest', name], cwd=root, env=env, text=True, errors='replace',
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit)
            output, code = done.stdout, done.returncode
        except subprocess.TimeoutExpired as stop:
            output, code = (stop.stdout or b'').decode('utf-8', 'replace') if isinstance(stop.stdout, bytes) else '', 124
        row = {'module': name, 'seconds': round(time.monotonic() - began, 2), 'cpu': round(child_cpu() - cpu, 2), 'code': code}
        ran = re.search(r'Ran (\d+) tests? in', output)
        row['tests'] = int(ran.group(1)) if ran else 0
        row['red'] = sorted(set(re.findall(r'^(?:FAIL|ERROR): (.+)$', output, re.M)))[:20]
        row.update(read_notes(notes))
        row['internet'] = test_net.asked(work / 'watch')
        row['touched'] = test_lanes.read_record(work / 'touch')
        return row
    finally:
        shutil.rmtree(work, ignore_errors=True)


def load(path):
    try:
        return {row['module']: row for row in json.loads(Path(path).read_text())['files']}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def save(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix('.new')
    fresh.write_text(json.dumps({'files': sorted(rows.values(), key=lambda row: -row['cpu'])}, indent=1))
    os.replace(fresh, path)


def reason(row):
    """The one plain reason why this file is slow, from the measured parts only."""
    calls = row.get('calls', {})
    parts = []
    built = calls.get('product_builder.build_product')
    if built:
        doubles = row['products'] - len(row['recipes'])
        parts.append(f"builds {built[0]} products ({built[1]:.0f} s)" + (f', {doubles} of them again' if doubles else ''))
    for name, words in (('site_builder.build', 'builds the website'), ('marketing_auto.build_for_pack', 'makes marketing files'),
                        ('gumroad_images.for_pack', 'draws shop pictures'), ('store_kits.build', 'makes store kits'),
                        ('product_builder.truth_check_folder', 'checks and packs')):
        if name in calls and calls[name][1] >= max(2, row['seconds'] * .08):
            parts.append(f'{words} {calls[name][0]} times ({calls[name][1]:.0f} s)')
    if row['processes'] >= 20:
        parts.append(f"starts {row['processes']} programs (most: {next(iter(row['programs']), '?')})")
    slow = row.get('slow_tests') or []
    if slow and slow[0][0] >= row['seconds'] * .4:
        parts.append(f"one test takes {slow[0][0]:.0f} s: {slow[0][1].split('.')[-1]}")
    outside = row['seconds'] - row.get('inside_tests', 0)
    if outside >= max(3, row['seconds'] * .3):
        parts.append(f'{outside:.0f} s in the shared start of a test group')
    return '; '.join(parts[:4]) or f"{row['tests']} tests, nothing heavy stands out"


def table(rows, count=60):
    rows = sorted(rows.values(), key=lambda row: -row['cpu'])
    recipes = collections.Counter()
    for row in rows:
        recipes.update(row.get('recipes', {}))
    total = sum(row['cpu'] for row in rows)
    products = sum(row.get('products', 0) for row in rows)
    lines = ['# Where the test time goes', '',
             f'Measured on the Mac, one file at a time: {len(rows)} test files, {sum(row["tests"] for row in rows)} tests, '
             f'{total / 60:.0f} minutes of work in total.', '',
             f'- The {count} slowest files are {100 * sum(row["cpu"] for row in rows[:count]) / max(total, 1):.0f} % of the work.',
             f'- Products built: {products}. Different recipes: {len(recipes)}. Built again without need: {products - len(recipes)}.',
             f'- Pictures saved: {sum(row.get("pictures", 0) for row in rows)}. Programs started: {sum(row.get("processes", 0) for row in rows)}.',
             '- "Work" is processor time. "Clock" also has the waiting for other programs on the same Mac.', '',
             '| Test file | Work (s) | Clock (s) | Tests | Products | Pictures | Programs | Why |', '|---|---|---|---|---|---|---|---|']
    for row in rows[:count]:
        lines.append(f"| {row['module'].removeprefix('tests.test_')} | {row['cpu']:.0f} | {row['seconds']:.0f} | {row['tests']} | "
                     f"{row.get('products', 0)} | {row.get('pictures', 0)} | {row.get('processes', 0)} | {reason(row)} |")
    red = [row for row in rows if row['code']]
    if red:
        lines += ['', '## Red while measuring', '']
        lines += [f"- {row['module'].removeprefix('tests.')}: " + ('stopped at the time limit' if row['code'] == 124 else
                  ', '.join(row['red'][:4]) or f"ended with code {row['code']}") for row in red]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', required=True)
    parser.add_argument('--only', default='')
    parser.add_argument('--again', action='store_true')
    parser.add_argument('--table')
    parser.add_argument('--home', default=None)
    parser.add_argument('--packs', default=None, help='shared folder of finished packs, as tools/run_tests_chunked.py gives it')
    args = parser.parse_args(argv)
    places = os.pathsep.join([os.path.dirname(sys.executable), *os.environ.get('V6_TOOLS_PATH', '').split(os.pathsep), '/usr/bin', '/bin'])
    if not args.table and not shutil.which('pdftoppm', path=places):
        # Without it the PDF tests skip themselves and every number would look far too good.
        parser.error('pdftoppm is not in V6_TOOLS_PATH: the PDF tests would skip and the times would be wrong')
    rows = load(args.out)
    if args.table:
        Path(args.table).write_text(table(rows))
        return 0
    known = {row['modules'][0]: row['seconds'] for row in
             json.loads((ROOT / 'tools' / 'test-chunk-times.json').read_text())['chunks']}
    todo = [name for name in modules() if re.search(args.only, name) and (args.again or name not in rows)]
    todo.sort(key=lambda name: -known.get(name, 0))
    for number, name in enumerate(todo, 1):
        rows = load(args.out)
        rows[name] = row = measure(name, args.home, packs=args.packs)
        save(args.out, rows)
        print(f"{number}/{len(todo)} {name} cpu {row['cpu']} clock {row['seconds']} code {row['code']} products {row['products']}", flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
