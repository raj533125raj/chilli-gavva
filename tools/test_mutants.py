"""Do our tests notice a mistake? One small change at a time in a COPY of the code (Y2-D-1).

    copies   : one shared clone and file-system copies of it, one per lane (never the folder you work in)
    cover    : every test file up to --longest seconds is played once; written down: which lines of the important files it runs
    play     : each change is made in a copy, then the tests that run that very line are played, nearest and shortest first,
               until one goes red ("noticed"). None goes red: "not noticed"
    again    : only the changes nobody noticed, against the new test files that are named (they are copied into the lanes)
    table    : docs table, file by file

The important files get a harmless comment at their end before `cover`, so a test that only looks whether a file was
touched is red there already and does not count as a test that notices mistakes.
"""
import argparse
import ast
import concurrent.futures
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_net  # noqa: E402

FILES = ('guardrails secret_guard gumroad_api gumroad_autolist listing_truth listing_lint listing_fields listing_repairs live_check '
         'file_upgrade sell_ready product_pipeline product_repair gumroad_handoff gumroad_offers gumroad_sales price_advice price_writer refund_choice golive '
         'public_export public_store publisher pinterest_api public_channel state_store state_guard save_check sanitize_state '
         'backup_check atomic_state cycle_safety auto_approve stage_gate qa_checklist claim_check truth_check control_inbox '
         'webhook_inbox scripts/db_crypt').split()
SECOND = ('gumroad_samples gumroad_retitle gumroad_bundles title_safety post_planner pin_ready pin_queue pin_factory promise_check buyer_check '
          'product_council llm_router llm_provider_state run_failure doctor autofix_retry recipe_runner scheduler cloud_runner worker_daemon '
          'message_diet notify owner_todo selltest selltest_listings selltest_site selltest_posts selltest_today sale_sources aftersale_drafts '
          'cowork_channel listed_site upload_pack free_sample site_health injection_guard prompt_guard product_qa_deep tg_sell replacement_delivery').split()
THIRD = ('tg_listed telegram_inbox tg_menu workforce file_facts cubes store_kits rest_window sheet_check store_write utm next_step '
         'google_verification today_card checker title_truth partners daily_report site_launch_check pinterest_rss product_counts always_on receipts '
         'newyear_offer kdp_rules listing_audit supply order_read order_build order_resume sales_ledger live_rebuild chat_brain tg_settings autofix '
         'channel_queue review_miner repair_holds robot_health selltest_auto').split()
NOTE = '\n# (harmless line of tools/test_mutants.py)\n'

TRACER = r'''
import os, sys
def _y2_lines():
    out, root = os.environ.get("Y2_LINES_FILE"), os.environ.get("Y2_LINES_ROOT")
    if not out or not root:
        return
    import atexit, threading
    wanted = {os.path.join(root, name + ".py"): name for name in os.environ["Y2_LINES_FOR"].split()}
    seen, known = set(), {}
    def line(frame, event, arg):
        if event == "line":
            seen.add((known[frame.f_code.co_filename], frame.f_lineno))
        return line
    def call(frame, event, arg):
        name = frame.f_code.co_filename
        if name not in known:
            known[name] = wanted.get(os.path.abspath(name))
        if known[name]:
            seen.add((known[name], frame.f_lineno))
            return line
        return None
    def end():
        sys.settrace(None)
        with open(out, "a") as handle:
            handle.write("".join("%s\t%d\n" % row for row in seen))
    atexit.register(end)
    threading.settrace(call)
    sys.settrace(call)
_y2_lines()
'''

SWAP = {ast.Lt: ('<', '<='), ast.LtE: ('<=', '<'), ast.Gt: ('>', '>='), ast.GtE: ('>=', '>'), ast.Eq: ('==', '!='),
        ast.NotEq: ('!=', '=='), ast.In: ('in', 'not in'), ast.NotIn: ('not in', 'in'), ast.Is: ('is', 'is not'), ast.IsNot: ('is not', 'is')}


def changes(source):
    """Every possible small change: (line, kind, start, end, new text); start and end count bytes of the whole file."""
    raw = source.encode('utf-8')
    starts = [0]
    for row in raw.split(b'\n'):
        starts.append(starts[-1] + len(row) + 1)
    at = lambda line, column: starts[line - 1] + column
    begin, end = (lambda node: at(node.lineno, node.col_offset)), (lambda node: at(node.end_lineno, node.end_col_offset))
    found = []

    def between(left, right, old, new, kind):
        first, last = end(left), begin(right)
        hit = re.search(rb'(?<![\w<>=!])' + re.escape(old.encode()).replace(rb'\ ', rb'\s+') + rb'(?![\w=<>])', raw[first:last])
        if hit and b'#' not in raw[first:last]:
            found.append((left.end_lineno, kind, first + hit.start(), first + hit.end(), new))

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            if isinstance(node.left, ast.Name) and node.left.id == '__name__':
                continue
            old, new = SWAP[type(node.ops[0])]
            between(node.left, node.comparators[0], old, new, 'comparison turned')
            for side in (node.left, node.comparators[0]):
                if isinstance(side, ast.Constant) and type(side.value) is int:
                    found.append((side.lineno, 'one more', begin(side), end(side), str(side.value + 1)))
        elif isinstance(node, ast.BoolOp):
            old, new = ('and', 'or') if isinstance(node.op, ast.And) else ('or', 'and')
            between(node.values[0], node.values[1], old, new, 'and / or')
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            found.append((node.lineno, 'forgot a not', begin(node), begin(node.operand), ''))
        elif isinstance(node, ast.If) and not node.orelse and isinstance(node.body[0], (ast.Return, ast.Raise, ast.Continue)):
            found.append((node.lineno, 'guard removed', begin(node.test), end(node.test), 'False'))
        elif isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool):
            found.append((node.value.lineno, 'other answer', begin(node.value), end(node.value), str(not node.value.value)))
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and type(node.value.value) is int \
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            found.append((node.value.lineno, 'one more', begin(node.value), end(node.value), str(node.value.value + 1)))
    return sorted(set(found))


def changed(source, change):
    raw = source.encode('utf-8')
    text = (raw[:change[2]] + change[4].encode() + raw[change[3]:]).decode('utf-8')
    ast.parse(text)
    return text


def choose(name, source, count, skip=0):
    """`count` changes of one file, all kinds in turn, always the same ones. skip=10 gives the next ones."""
    dice, kinds = random.Random('Y2 ' + name), {}
    for change in changes(source):
        try:
            changed(source, change)
        except (SyntaxError, ValueError):
            continue
        kinds.setdefault(change[1], []).append(change)
    for rows in kinds.values():
        dice.shuffle(rows)
    order = sorted(kinds)
    dice.shuffle(order)
    picked = []
    while any(kinds.values()):
        for kind in order:
            if kinds[kind]:
                picked.append(kinds[kind].pop())
    return picked[skip:skip + count]


def copies(work, lanes):
    """work/lane0 .. : clone without its own history, the others as copies of the file system. The important files carry NOTE."""
    work.mkdir(parents=True, exist_ok=True)
    first = work / 'lane0'
    if not first.exists():
        subprocess.run(['git', 'clone', '-q', '--shared', str(ROOT), str(first)], check=True)
        for name in FILES:
            path = first / (name + '.py')
            path.write_text(path.read_text(encoding='utf-8').rstrip('\n') + NOTE, encoding='utf-8')
    for number in range(1, lanes):
        if not (work / f'lane{number}').exists():
            quick = subprocess.run(['cp', '-cR', str(first), str(work / f'lane{number}')], capture_output=True)
            if quick.returncode:
                shutil.copytree(first, work / f'lane{number}', symlinks=True, dirs_exist_ok=True)
    return [work / f'lane{number}' for number in range(lanes)]


def play(copy, module, limit, lines=None, box=None):
    """(code, seconds). An own process group, so that nothing stays behind after the limit."""
    box = Path(box)
    shutil.rmtree(box, ignore_errors=True)
    (box / 'tmp').mkdir(parents=True)
    (box / 'home').mkdir()
    env = {'PATH': os.pathsep.join([os.path.dirname(sys.executable), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/bin']),
           'HOME': str(box / 'home'), 'TMPDIR': os.path.realpath(box / 'tmp'), 'TZ': 'UTC', 'CHILLI_TEST': '1', 'CI': 'true', 'GITHUB_ACTIONS': 'true',
           'LANG': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1', 'GIT_CEILING_DIRECTORIES': os.path.realpath(box),
           'PYTHONPATH': os.pathsep.join([str(copy), str(copy / 'tests')])}
    if lines:
        env.update(Y2_LINES_FILE=str(lines), Y2_LINES_ROOT=str(copy), Y2_LINES_FOR=' '.join(FILES))
    env = test_net.install(env, box / 'watch', TRACER if lines else '')
    began = time.monotonic()
    with open(box / 'out.txt', 'wb') as out:
        process = subprocess.Popen([sys.executable, '-m', 'unittest', '-f', module], cwd=copy, env=env, stdout=out,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = process.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            code = 124
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        process.wait()
    return code, round(time.monotonic() - began, 2)


def in_lanes(jobs, folders, work):
    """work(job, folder) for every job, each folder used by one job at a time. Yields finished jobs."""
    free = list(folders)
    lock = threading.Lock()

    def one(job):
        with lock:
            folder = free.pop()
        try:
            return job, work(job, folder)
        finally:
            with lock:
                free.append(folder)
    with concurrent.futures.ThreadPoolExecutor(len(folders)) as pool:
        for done in concurrent.futures.as_completed([pool.submit(one, job) for job in jobs]):
            yield done.result()


def cover(work, folders, seconds, longest, named=False):
    """{test file: {'code', 'seconds', 'lines': {file: [numbers]}}}, kept in work/cover.json so that it can go on later."""
    kept = work / 'cover.json'
    result = json.loads(kept.read_text()) if kept.exists() else {}
    names = sorted((path.stem for path in (folders[0] / 'tests').glob('test_*.py')), key=lambda name: -seconds.get(name, 3))
    if named:
        wanted = re.compile(r'\b(' + '|'.join(file.split('/')[-1] for file in FILES) + r')\b')
        names = [name for name in names if wanted.search((folders[0] / 'tests' / (name + '.py')).read_text(encoding='utf-8'))]
    todo = [name for name in names if name not in result and seconds.get(name, 3) <= longest]

    def look(name, copy):
        notes = work / f'lines-{name}.txt'
        notes.unlink(missing_ok=True)
        code, took = play(copy, 'tests.' + name, 600, notes, work / ('box-' + copy.name))
        lines = {}
        if notes.exists():
            for row in set(notes.read_text().splitlines()):
                file, _tab, number = row.partition('\t')
                lines.setdefault(file, []).append(int(number))
            notes.unlink()
        return {'code': code, 'seconds': took, 'lines': {file: sorted(rows) for file, rows in lines.items()}}
    for number, (name, row) in enumerate(in_lanes(todo, folders, look), 1):
        result[name] = row
        if number % 20 == 0 or number == len(todo):
            kept.write_text(json.dumps(result))
            print(f'cover {number}/{len(todo)}', flush=True)
    return result


def nearest(file, line, covered, tests):
    """Green tests that run this line; first those that name the module, then the shortest."""
    module = file.split('/')[-1]
    rows = [(0 if re.search(r'\b' + module + r'\b', tests.get(name, '')) else 1, row['seconds'], name)
            for name, row in covered.items() if row['code'] == 0 and line in row['lines'].get(file, ())]
    return [(name, seconds) for _far, seconds, name in sorted(rows)]


def round_(work, folders, covered, count, skip, budget, only=()):
    kept = work / 'mutants.json'
    result = json.loads(kept.read_text()) if kept.exists() else {}
    tests = {path.stem: path.read_text(encoding='utf-8') for path in (folders[0] / 'tests').glob('test_*.py')}
    jobs = []
    for file in FILES:
        source = (folders[0] / (file + '.py')).read_text(encoding='utf-8')
        for change in choose(file, source, count, skip):
            key = f'{file}:{change[0]}:{change[2]}:{change[1]}'
            if key not in result and (not only or key in only):
                jobs.append((key, file, source, change))
    clock = [int(time.time())]

    def one(job, copy):
        key, file, source, change = job
        path, row = copy / (file + '.py'), source.splitlines()[change[0] - 1].strip()
        answer = {'file': file, 'line': change[0], 'kind': change[1], 'text': row[:160], 'new': change[4], 'tests': 0, 'seconds': 0, 'by': None}
        try:
            path.write_text(changed(source, change), encoding='utf-8')
            clock[0] += 5
            os.utime(path, (clock[0], clock[0]))      # never the same time twice: no old compiled file is used
            for name, normal in nearest(file, change[0], covered, tests):
                if answer['seconds'] + normal > budget:
                    answer['cut'] = True
                    break
                code, took = play(copy, 'tests.' + name, normal * 6 + 60, None, work / ('box-' + copy.name))
                answer['tests'] += 1
                answer['seconds'] = round(answer['seconds'] + took, 1)
                if code:
                    answer['by'] = name
                    break
        finally:
            path.write_text(source, encoding='utf-8')
            clock[0] += 5
            os.utime(path, (clock[0], clock[0]))
        return answer
    for number, (job, answer) in enumerate(in_lanes(jobs, folders, one), 1):
        result[job[0]] = answer
        kept.write_text(json.dumps(result, indent=1))
        if number % 20 == 0 or number == len(jobs):
            missed = sum(not row['by'] for row in result.values())
            print(f'changes {number}/{len(jobs)}, not noticed so far {missed} of {len(result)}', flush=True)
    return result


def again(work, folders, names):
    """Play the changes nobody noticed once more, against the named new test files only."""
    kept = work / 'mutants.json'
    result = json.loads(kept.read_text())
    for folder in folders:
        for name in names:
            shutil.copy(ROOT / 'tests' / (name + '.py'), folder / 'tests')
    red = [name for name in names if play(folders[0], 'tests.' + name, 300, None, work / 'box-again')[0]]
    if red:
        raise SystemExit('red without any change: ' + ', '.join(red))

    def one(key, copy):
        row = result[key]
        path = copy / (row['file'] + '.py')
        source = path.read_text(encoding='utf-8')
        start = int(key.split(':')[2])
        change = next(c for c in changes(source) if (c[0], c[1], c[2], c[4]) == (row['line'], row['kind'], start, row['new']))
        old = path.stat().st_mtime
        try:
            path.write_text(changed(source, change), encoding='utf-8')
            os.utime(path, (old + 5, old + 5))
            return next((name for name in names if play(copy, 'tests.' + name, 300, None, work / ('box-' + copy.name))[0]), None)
        finally:
            path.write_text(source, encoding='utf-8')
            os.utime(path, (old + 10, old + 10))
    for key, name in in_lanes([key for key, row in result.items() if not row['by']], folders, one):
        if name:
            result[key]['by'] = name
        kept.write_text(json.dumps(result, indent=1))
    return result


def table(result):
    files = {}
    for row in result.values():
        good, all_ = files.get(row['file'], (0, 0))
        files[row['file']] = (good + bool(row['by']), all_ + 1)
    lines = ['| File | Changes | Noticed | Not noticed |', '|---|---|---|---|']
    for file, (good, all_) in sorted(files.items(), key=lambda item: (item[1][0] - item[1][1], item[0])):
        lines.append(f'| {file}.py | {all_} | {good} | {all_ - good} |')
    good, all_ = sum(row[0] for row in files.values()), sum(row[1] for row in files.values())
    return '\n'.join(lines + [f'| **together** | **{all_}** | **{good}** | **{all_ - good}** |'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--lanes', type=int, default=3)
    parser.add_argument('--count', type=int, default=10, help='changes per file')
    parser.add_argument('--skip', type=int, default=0)
    parser.add_argument('--longest', type=float, default=25, help='test files over this many seconds are left out')
    parser.add_argument('--budget', type=float, default=150, help='seconds of tests per change')
    parser.add_argument('--second', action='store_true', help='the next 40 files instead of the first list')
    parser.add_argument('--third', action='store_true', help='the 40 files after that')
    parser.add_argument('--named', action='store_true', help='cover: only test files that name one of the files (quicker, misses more)')
    parser.add_argument('--table', action='store_true')
    parser.add_argument('--again', nargs='+', metavar='TEST_FILE')
    args = parser.parse_args(argv)
    global FILES
    FILES = THIRD if args.third else SECOND if args.second else FILES
    work = args.work.resolve()
    if args.table:
        print(table(json.loads((work / 'mutants.json').read_text())))
        return 0
    seconds = {}
    for row in json.loads((ROOT / 'tools' / 'test-chunk-times.json').read_text())['chunks']:
        for module in row['modules']:
            seconds[module.split('.')[1]] = float(row['seconds'])
    folders = copies(work, args.lanes)
    if args.again:
        print(table(again(work, folders, args.again)))
        return 0
    covered = cover(work, folders, seconds, args.longest, args.named)
    print('test files that are green in the copy:', sum(row['code'] == 0 for row in covered.values()), 'of', len(covered), flush=True)
    result = round_(work, folders, covered, args.count, args.skip, args.budget)
    print(table(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
