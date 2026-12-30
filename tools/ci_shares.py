#!/usr/bin/env python3
"""New code in minutes: twelve machines each play an equal share of everything the nightly run plays.

  scripts/ci_parity.sh --share 3/12 --answer share.json     one machine: its share of tests, clocks and rehearsals
  scripts/ci_parity.sh --items red.json --answer again.json only these parts, once more on a fresh machine
  python3 tools/ci_shares.py reds --answers DIR --shares 12 --out red.json      what failed and may be played again
  python3 tools/ci_shares.py join --answers DIR --shares 12 --sha SHA --out code-answer.json

No machine makes the plan for the others: the split depends only on the files of the commit, so every machine finds the
same one. join knows the whole list again. A part without an answer is never green: then there is no answer at all.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import ci_parity, run_tests_chunked as chunked  # noqa: E402

FORM = 1
LANES = 4            # processors of a GitHub machine for public repositories
TIMES = ROOT / 'tools' / 'test-chunk-times.json'
UNKNOWN = 3.0        # seconds of a test file nobody has measured yet
AGAIN = 3            # more red parts than this is a real break: nothing is played again


def measured(path=TIMES):
    try:
        return {','.join(row['modules']): float(row['seconds']) for row in json.loads(Path(path).read_text())['chunks']}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def everything(repo=ROOT):
    """All parts of a full run: 'test:files', 'clock:moment|file', 'rehearsal:name'."""
    modules = chunked.discover_test_modules(Path(repo) / 'tests')
    parts = ['test:' + ','.join(chunk) for chunk in chunked.split_slow_chunks(chunked.chunk_list(modules, 1))]
    parts += [f'clock:{moment}|{module}' for moment in ci_parity.CLOCKS for module in ci_parity.sensitive_modules(repo)]
    return parts + ['rehearsal:' + row[0] for row in ci_parity.REHEARSALS]


def weigh(parts, times):
    """Seconds of one lane per part. A rehearsal has the machine for itself, so it costs all lanes."""
    pieces = {}
    for part in parts:
        if part.startswith('test:') and part[5:] not in times:
            whole = '.'.join(part[5:].split('.')[:2])
            pieces[whole] = pieces.get(whole, 0) + 1
    def one(part):
        kind, name = part.split(':', 1)
        if kind == 'rehearsal':
            return LANES * times.get(part, 60.0)
        name = name.rsplit('|', 1)[-1]
        if name in times:
            return times[name]
        whole = '.'.join(name.split('.')[:2])
        cut = [seconds for key, seconds in times.items() if key.startswith(whole + '.')]
        if kind == 'clock' and cut:
            return sum(cut)
        return times.get(whole, UNKNOWN) / pieces.get(whole, 1)
    return {part: max(0.3, one(part)) for part in parts}


def split(parts, count, times):
    """count lists of about equal work: the heaviest part goes to the machine that has the least."""
    weight = weigh(parts, times)
    shares, load = [[] for _ in range(count)], [0.0] * count
    for part in sorted(parts, key=lambda part: (-weight[part], part)):
        least = min(range(count), key=lambda number: (load[number], number))
        shares[least].append(part)
        load[least] += weight[part]
    return shares


def share(text, repo=ROOT, times=None):
    match = re.fullmatch(r'(\d{1,2})/(\d{1,2})', text)
    number, count = (int(value) for value in match.groups()) if match else (0, 0)
    if not 1 <= number <= count:
        raise ValueError('A share looks like 3/12')
    return split(everything(repo), count, measured() if times is None else times)[number - 1]


def _row(part, result):
    parsed = result['parsed']
    red = chunked._is_red(result) or bool(parsed['failing_tests']) or not parsed['run']
    return {'part': part, 'ok': not red, 'seconds': round(result['elapsed'], 1), 'tests': parsed['run'], 'timed_out': result['timed_out'],
            'failed': parsed['failing_tests']}


def play(parts, work, repo, python, env, log=print):
    """Play these parts inside the prepared checkout. Tests and clocks share the lanes, rehearsals come after them, alone."""
    from tools import ci_clock, test_github, test_net
    weight, rows = weigh(parts, measured()), []
    quick = sorted((part for part in parts if not part.startswith('rehearsal:')), key=lambda part: -weight[part])
    with tempfile.TemporaryDirectory(prefix='shares_', dir=env['TMPDIR']) as temp:
        base = {key: value for key, value in ci_parity.like_github(work, repo, env).items() if key != 'RUNNER_TEMP'}
        base['CHILLI_TEST_CACHE'] = os.path.join(temp, 'packs')
        base = test_net.install(base, os.path.join(temp, 'watch'), test_github.MACHINE + test_net.QUICK)
        def one(numbered):
            number, part = numbered
            kind, name = part.split(':', 1)
            here = os.path.join(temp, f'part_{number}')
            os.makedirs(here)
            own = dict(base, TMPDIR=here, TEMP=here, TMP=here)
            if kind == 'clock':
                moment, name = name.rsplit('|', 1)
                own = ci_clock.environment(os.path.join(temp, 'clock'), repo, dict(own, CI_PARITY_NOW=moment))
            return part, chunked.run_chunk(name.split(','), env=own, python=str(python), cwd=str(repo), log_func=log)
        ci_clock.write_hook(os.path.join(temp, 'clock'))
        with ThreadPoolExecutor(LANES) as pool:
            for part, result in pool.map(one, enumerate(quick)):
                rows.append(_row(part, result))
                if not rows[-1]['ok']:
                    log(f'RED {part}\n' + result['output'][-6000:])
        for name, hosts in sorted(test_net.asked(os.path.join(temp, 'watch')).items()):
            log(f"INTERNET {name} asked {', '.join(hosts)} (refused)")
        if quick:
            ci_parity.left_alone(work)
    if any(part.startswith('rehearsal:') for part in parts):
        ci_parity.check_packs(work, repo, python, env)
    for name, *_rest in ci_parity.REHEARSALS:       # their own order: each one leaves the checkout as the next one expects it
        if 'rehearsal:' + name in parts:
            began = time.monotonic()
            ok = ci_parity.rehearsal(name, work, repo, python, env)
            rows.append({'part': 'rehearsal:' + name, 'ok': ok, 'seconds': round(time.monotonic() - began, 1), 'tests': 0,
                         'timed_out': False, 'failed': [] if ok else ['REHEARSAL: ' + name]})
    return rows


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name(path.name + '.new')
    fresh.write_text(json.dumps(data, indent=1))
    os.replace(fresh, path)


def read_rows(folder, pattern):
    """{part: row} of all answers; an unreadable file is the same as a machine that never answered."""
    rows = {}
    for path in sorted(Path(folder).rglob(pattern)):
        try:
            for row in json.loads(path.read_text())['rows']:
                rows[row['part']] = row
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return rows


def reds(rows, again=AGAIN):
    """Red parts that deserve a second look, alone on a fresh machine: few, and not stopped at the time limit."""
    red = [part for part, row in rows.items() if not row['ok']]
    return sorted(red) if len(red) <= again and not any(rows[part]['timed_out'] for part in red) else []


def join(parts, rows, second=None, known=()):
    """-> {'result': 'green' | 'red' | 'unknown', 'failed', 'shaky', 'missing', 'known'}. Only a complete list can be green.

    'known': red only because of files on the shaky list of the nightly diary (test_diary.py); that holds new code back
    for one day at most."""
    second, serious = second or {}, False
    missing = [part for part in parts if part not in rows]
    failed, shaky = [], []
    for part in parts:
        row = rows.get(part)
        if not row or row['ok']:
            continue
        names = row['failed'] or ['ERROR: ' + part]
        if second.get(part, {}).get('ok'):
            shaky += names
        else:
            failed += names
            files = part[5:].split(',') if part.startswith('test:') else ['']
            serious = serious or row['timed_out'] or not all('.'.join(name.split('.')[:2]) in known for name in files)
    return {'result': 'red' if failed else 'unknown' if missing else 'green', 'failed': failed, 'shaky': shaky, 'missing': missing,
            'known': bool(failed) and not serious and not missing}


def summary(found, rows, minutes):
    work = sum(row['seconds'] for row in rows.values())
    lines = [f"## New code: {found['result']}", '',
             f"{len(rows)} parts, {sum(row['tests'] for row in rows.values())} tests, {work / 60:.0f} minutes of work"
             + (f', {minutes:.1f} minutes after the push.' if minutes is not None else '.')]
    for title, names in (('Failed', found['failed']), ('Failed once, passed alone', found['shaky']), ('Never answered', found['missing'])):
        if names:
            lines += ['', f'### {title}', ''] + [f'- `{name}`' for name in names[:40]]
    slow = sorted(rows.values(), key=lambda row: -row['seconds'])[:10]
    lines += ['', '### Slowest parts', ''] + [f"- {row['seconds']:.0f} s `{row['part']}`" for row in slow]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('reds', 'join'))
    parser.add_argument('--answers', required=True, type=Path)
    parser.add_argument('--shares', required=True, type=int)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--sha', default='')
    parser.add_argument('--diary', type=Path, help='the diary of the nightly tests')
    parser.add_argument('--since', default='', help='seconds since 1970 of the push')
    args = parser.parse_args(argv)
    rows = read_rows(args.answers, 'share-*.json')
    if args.action == 'reds':
        found = reds(rows)
        write(args.out, found)
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
                output.write(f"again={'yes' if found else 'no'}\n")
        print(f'{len(found)} parts to play again')
        return 0
    if not re.fullmatch('[0-9a-f]{40}', args.sha):
        raise ValueError('The tested commit is unknown')
    now = time.time()
    minutes = (now - int(args.since)) / 60 if re.fullmatch(r'\d{10}', args.since) and 0 <= now - int(args.since) < 86400 else None
    parts = everything()
    from tools import test_diary
    found = join(parts, rows, read_rows(args.answers, 'again*.json'), test_diary.shaky(test_diary.read(args.diary)) if args.diary else ())
    text = summary(found, rows, minutes)
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as page:
            page.write(text)
    if found['result'] != 'unknown':
        write(args.out, {'form': FORM, 'sha': args.sha, 'result': found['result'], 'failed': found['failed'][:50], 'shaky': found['shaky'][:50],
                         'known': found['known'],
                         'minutes': None if minutes is None else round(minutes, 1), 'at': int(now)})
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            output.write(f"result={found['result']}\n")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
