#!/usr/bin/env python3
"""tools/run_tests_chunked.py — Run all tests in chunks with per-chunk timeout and summary.

Splits tests into chunks, runs each chunk in a subprocess with a timeout,
collects timing per test module, identifies slowest 10 modules, outputs
FAIL/ERROR lines for run_failure compatibility, and exits with code 0 on pass
or non-zero on test failures/timeouts.

Chunks run side by side (CC2-1): up to MAX_JOBS chunk processes at once, never more than the
machine has CPU cores. Every chunk gets its OWN empty temp folder (TMPDIR), so chunks cannot
see each other's temp files. Results are still printed in chunk order. Use --jobs 1 (or
CHILLI_TEST_JOBS=1) for the old one-after-another behaviour.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import glob
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
# A module is the unit of fixture isolation. Grouping twenty alphabetically
# put the three real-product sweeps in one >590s chunk, even with four workers.
# Keep every test and the same worker limit; independent modules no longer
# accumulate into a single long chunk or share mutable module-level fixtures.
DEFAULT_CHUNK_SIZE = 1

DEFAULT_TIMEOUT_PER_CHUNK = 900  # 15 min per chunk: the product-builder chunk took 246 s on a fast machine (2026-11-16), GitHub is ~2x slower
MAX_JOBS = 4  # most chunk processes side by side
# Lead fix push138: 23 Dec 2026, three clock-dependent tests sent two GitHub runs back to the old robot code
# (3 and 1 failures out of 11,700). A failed test file now runs once more, alone, and only then counts:
MAX_RETRY_CHUNKS = 3     # more failed files than this is a real break: nothing is run again
MAX_RETRY_SECONDS = 300  # a file slower than this (or stopped at its time limit) is never run twice
JOBS_ENV = "CHILLI_TEST_JOBS"
TIMEOUT_ENV = "CHILLI_TEST_CHUNK_TIMEOUT"


def default_jobs(env=None, cpu_count=None):
    """How many chunks run side by side: CHILLI_TEST_JOBS if set, else CPU cores (1..MAX_JOBS)."""
    env = os.environ if env is None else env
    raw = str(env.get(JOBS_ENV, "")).strip()
    if raw.isdigit() and int(raw) >= 1:
        return min(int(raw), MAX_JOBS)
    cores = cpu_count if cpu_count is not None else (os.cpu_count() or 1)
    return MAX_JOBS if cores >= MAX_JOBS else max(1, min(2, cores))


def discover_test_modules(tests_dir=None):
    """Find and return a sorted list of test module names under tests_dir.

    Returns:
        list of str: e.g. ['tests.test_approvals_ledger', 'tests.test_auto_approve', ...]
    """
    base = Path(tests_dir) if tests_dir else (ROOT / "tests")
    if not base.is_dir():
        return []
    pattern = str(base / "test_*.py")
    files = sorted(glob.glob(pattern))
    modules = []
    for f in files:
        stem = Path(f).stem
        # Use module dot notation matching python3 -m unittest invocation
        modules.append(f"tests.{stem}")
    return modules


def chunk_list(items, chunk_size):
    """Split items into list of lists of max length chunk_size."""
    if chunk_size <= 0:
        chunk_size = 1
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]


# These units own independent fixtures. OCG/OCH keep separate command DBs
# and share the cached real-pack setup in one process; duplicating it costs more.
def split_slow_chunks(chunks):
    result = []
    cached = ['tests.test_ocg_all_commands_real_packs', 'tests.test_och_secret_sweep']
    share = all([module] in chunks for module in cached)
    for chunk in chunks:
        if share and chunk == [cached[0]]:
            result.append(cached)
            continue
        if share and chunk == [cached[1]]:
            continue
        # Long lists of product types are shared out over files of their own: tests/shared_out.py.
        if chunk == ['tests.test_big16_sell_day']:
            result += [[chunk[0]+'.LiveSellingDay.test_normal_saved_day_with_real_schema_and_public_channel'],
                       [chunk[0]+'.LiveSellingDay.test_timeout_saved_day_with_real_schema_and_public_channel']]
        else:
            result.append(chunk)
    return result


def schedule_order(chunks, timings=None):
    """Longest recorded chunks start first; unknown durations keep discovery order.

    Timings influence only launch order. Every chunk keeps its original number,
    isolated temporary directory, complete assertions and reported output.
    """
    measured = {}
    # A fresh GitHub runner has no RUNNER_TEMP report. Use checked-in measured
    # history there, then let the latest local measurements override it.
    for source in (ROOT / 'tools' / 'test-chunk-times.json', timings):
        if source is None:
            continue
        try:
            data = json.loads(Path(source).read_text())
            for row in data.get('chunks', []):
                seconds = float(row['seconds'])
                modules = tuple(row['modules'])
                if modules and all(isinstance(m, str) for m in modules) and math.isfinite(seconds) and seconds >= 0:
                    measured[modules] = seconds
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue
    def duration(index):
        modules = tuple(chunks[index])
        if modules in measured:
            return measured[modules]
        def estimate(module):
            if (module,) in measured:
                return measured[(module,)]
            # Whole-module history also helps after splitting its classes or
            # methods. Share that measured cost across its current chunks.
            parents = [key[0] for key in measured if len(key) == 1
                       and module.startswith(key[0] + '.')]
            if not parents:
                return 0
            parent = max(parents, key=len)
            count = sum(any(m == parent or m.startswith(parent + '.') for m in chunk)
                        for chunk in chunks)
            return measured[(parent,)] / count
        return sum(estimate(m) for m in modules)
    return sorted(range(len(chunks)), key=lambda index: -duration(index))


def parse_unittest_output(output):
    """Extract counts (run, failures, errors, skipped) and failed test names from unittest output.

    Returns:
        dict: {
            "run": int,
            "failures": int,
            "errors": int,
            "skipped": int,
            "failing_tests": list[str] # formatted as method (module.Class) or line
        }
    """
    res = {
        "run": 0,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "failing_tests": [],
    }

    # Match: Ran 12 tests in 0.34s
    ran_m = re.search(r"Ran\s+(\d+)\s+tests?", output)
    if ran_m:
        res["run"] = int(ran_m.group(1))

    # Match FAILED (failures=X, errors=Y, skipped=Z)
    fail_m = re.search(r"FAILED\s*\(([^)]+)\)", output)
    if fail_m:
        details = fail_m.group(1)
        for part in details.split(","):
            part = part.strip()
            if part.startswith("failures="):
                res["failures"] = int(part.split("=")[1])
            elif part.startswith("errors="):
                res["errors"] = int(part.split("=")[1])
            elif part.startswith("skipped="):
                res["skipped"] = int(part.split("=")[1])

    # Match OK (skipped=Z)
    ok_m = re.search(r"OK\s*\(([^)]+)\)", output)
    if ok_m:
        details = ok_m.group(1)
        for part in details.split(","):
            part = part.strip()
            if part.startswith("skipped="):
                res["skipped"] = int(part.split("=")[1])

    # Match FAIL/ERROR lines: FAIL: test_foo (tests.test_bar.BarTest)
    # ... and a crashed shared setup: ERROR: setUpClass (tests.test_bar.BarTest)
    for match in re.finditer(r"^(FAIL|ERROR):\s+(test_\w+|setUpClass|tearDownClass|setUpModule|tearDownModule)"
                             r"\s+\(([\w.]+)\)", output, re.MULTILINE):
        kind, method, loc = match.groups()
        res["failing_tests"].append(f"{kind}: {method} ({loc})")

    return res


def run_single_module(module, timeout=30, env=None, runner=subprocess.run):
    """Run a single test module to measure its execution time accurately if needed."""
    t0 = time.time()
    cmd = [sys.executable, "-m", "unittest", module]
    try:
        res = runner(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            env=env,
            check=False,
        )
        elapsed = time.time() - t0
        return (res.returncode, elapsed, res.stdout or "")
    except subprocess.TimeoutExpired:
        return (-1, timeout, f"TIMEOUT after {timeout}s")
    except OSError as e:
        return (-1, 0.0, str(e))


STACK_WAIT = 10  # seconds a stopped chunk gets to print its stack before it is killed


def run_with_stack_on_timeout(cmd, timeout, env=None, cwd=None):
    """Run one chunk. At the time limit ask Python for its stack first (SIGABRT with the fault handler
    on prints every thread's "File ..., line N in test_x" lines), then kill it. Without this a hung
    test leaves no trace of WHICH test hung.

    Returns (returncode, output, timed_out)."""
    run_env = dict(os.environ if env is None else env)
    run_env.setdefault("PYTHONFAULTHANDLER", "1")
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                               errors="replace", env=run_env, cwd=cwd)
    try:
        output, _ = process.communicate(timeout=timeout)
        return process.returncode, output or "", False
    except subprocess.TimeoutExpired:
        pass
    output = ""
    try:
        process.send_signal(signal.SIGABRT if hasattr(signal, "SIGABRT") else signal.SIGTERM)
        output, _ = process.communicate(timeout=STACK_WAIT)
    except (OSError, subprocess.TimeoutExpired):
        pass
    if process.poll() is None:
        process.kill()
    try:
        late, _ = process.communicate(timeout=STACK_WAIT)
        output = late or output
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass   # a grandchild still holds the pipe: keep what was read, never wait for ever
    return 124, output or "", True


def stuck_test(output):
    """(test file, function) the chunk was inside when it was stopped, from the fault handler's stack
    (most recent call first: the first frame inside tests/test_*.py is the test that hung)."""
    marker = str(output).rfind("Fatal Python error")
    if marker < 0:
        return None
    match = re.search(r'File "[^"\n]*[/\\]tests[/\\](test_\w+)\.py", line \d+ in (\w+)', str(output)[marker:])
    return (match.group(1), match.group(2)) if match else None


def timeout_from_env(env=None, default=DEFAULT_TIMEOUT_PER_CHUNK):
    """CHILLI_TEST_CHUNK_TIMEOUT (whole seconds, 1..3600) or the default. Lets a drill use a short limit
    without changing the workflow's command line."""
    raw = str((os.environ if env is None else env).get(TIMEOUT_ENV, "")).strip()
    return int(raw) if raw.isdigit() and 1 <= int(raw) <= 3600 else default


def run_chunk(
    modules,
    timeout=DEFAULT_TIMEOUT_PER_CHUNK,
    env=None,
    runner=subprocess.run,
    log_func=print,
    python=None,
    cwd=None,
):
    """Run a chunk of modules via python3 -m unittest (python and cwd: another Python, another checkout).

    Returns:
        dict: {
            "modules": list[str],
            "returncode": int,
            "elapsed": float,
            "timed_out": bool,
            "output": str,
            "parsed": dict
        }
    """
    t0 = time.time()
    cmd = [python or sys.executable, "-m", "unittest"] + modules
    timed_out = False
    output = ""
    rc = 0

    try:
        if runner is subprocess.run:
            rc, output, timed_out = run_with_stack_on_timeout(cmd, timeout, env, cwd)
        else:
            res = runner(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=timeout,
                env=env,
                check=False,
            )
            rc = res.returncode
            output = res.stdout or ""
        elapsed = round(time.time() - t0, 3)
    except subprocess.TimeoutExpired as e:
        timed_out = True
        rc = 124
        elapsed = round(time.time() - t0, 3)
        output = e.stdout if hasattr(e, "stdout") and e.stdout else ""
        if isinstance(output, bytes):   # what was printed before the limit arrives as bytes
            output = output.decode("utf-8", "replace")
    except OSError as e:
        rc = 1
        elapsed = round(time.time() - t0, 3)
        output = f"OSError: {e}"
    if timed_out and not output:
        output = f"Chunk timed out after {timeout}s"

    parsed = parse_unittest_output(output)
    if timed_out:
        # Synthesize a failure for run_failure to pick up. Name the test file that was really running
        # at the limit (from the stack Python printed); only without that, the first file of the chunk.
        stuck = stuck_test(output)
        if stuck:
            log_func(f"[run_tests_chunked] At the time limit the chunk was inside tests/{stuck[0]}.py ({stuck[1]}).")
        hung_mod = f"tests.{stuck[0]}" if stuck else (modules[0] if modules else "test_chunk")
        synth = f"ERROR: test_chunk_timeout ({hung_mod}.TimeoutError)"
        if synth not in parsed["failing_tests"]:
            parsed["failing_tests"].append(synth)
            parsed["errors"] += 1

    return {
        "modules": modules,
        "returncode": rc,
        "elapsed": elapsed,
        "timed_out": timed_out,
        "output": output,
        "parsed": parsed,
    }


def format_summary(
    total_tests,
    total_failures,
    total_errors,
    total_skipped,
    total_time,
    chunk_timings,
    all_failing_tests,
    failed=False,
    flaky=(),
):
    """Format the final chunked runner summary string.

    failed: a chunk failed even though no single test could be named (never print PASSED then).
    flaky: names that failed once and passed when their file ran again alone (shown, never hidden)."""
    lines = []
    lines.append("=" * 70)
    lines.append("CHUNKED TEST RUNNER SUMMARY")
    lines.append("=" * 70)
    lines.append(
        f"Total tests run: {total_tests} | "
        f"Failures: {total_failures} | "
        f"Errors: {total_errors} | "
        f"Skipped: {total_skipped} | "
        f"Time: {total_time:.2f}s"
    )
    lines.append("-" * 70)

    # Slowest 10 modules
    sorted_timings = sorted(chunk_timings.items(), key=lambda x: x[1], reverse=True)
    slowest_10 = sorted_timings[:10]
    lines.append("Slowest modules / chunks (top 10):")
    for name, dur in slowest_10:
        lines.append(f"  {dur:6.2f}s - {name}")
    lines.append("-" * 70)

    if flaky:
        lines.append(f"Flaky tests ({len(flaky)}): failed once, passed when run again alone:")
        for name in flaky:
            lines.append(f"  {name}")
        lines.append("-" * 70)

    # Failing tests list
    if all_failing_tests:
        lines.append(f"Failing tests ({len(all_failing_tests)}):")
        for fail_line in all_failing_tests:
            lines.append(f"  {fail_line}")
        lines.append("-" * 70)
        lines.append("RESULT: FAILED")
    elif failed or total_failures or total_errors:
        lines.append("RESULT: FAILED")
    else:
        lines.append("RESULT: PASSED")
    lines.append("=" * 70)

    return "\n".join(lines)


def lane_modules(lane, modules, repo_root, log_func=print):
    """The test files that can notice the changes since the commit of the map; all of them when anything is unclear."""
    from tools import test_lanes
    record = test_lanes.load_map(lane) or {}
    try:
        picked, why = test_lanes.lane(test_lanes.changes_since(record["sha"], root=repo_root), record, modules)
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as problem:
        picked, why = None, f"map not usable ({type(problem).__name__})"
    log_func("[run_tests_chunked] Lane: " + ("all tests, " if picked is None else "") + why)
    return modules if picked is None else [module for module in modules if module in picked]


def write_map(target, chunks, place, repo_root):
    """Join what the chunks opened. A file that was cut into several chunks gets the sum of its parts."""
    from atomic_state import write_text
    from tools import test_lanes
    tests = {}
    for number, chunk in enumerate(chunks, 1):
        row = test_lanes.read_record(place(number))
        for module in {".".join(name.split(".")[:2]) for name in chunk}:
            old = tests.setdefault(module, {"files": [], "folders": [], "missing": [], "blind": ""})
            for key in ("files", "folders", "missing"):
                old[key] = sorted(set(old[key]) | set(row[key]))
            old["blind"] = ", ".join(sorted(filter(None, {old["blind"], row["blind"]})))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True, check=False).stdout.strip()
    write_text(target, json.dumps({"form": test_lanes.FORM, "sha": head, "tests": tests}, separators=(",", ":")))


def _run_env(env, tests_dir, repo_root):
    if env is None:                          # a caller that gives its own settings knows what is in them
        from tools import test_net
        env = test_net.without_keys(os.environ)
    run_env = dict(env)
    run_env.setdefault("CHILLI_TEST", "1")
    # GitHub's RUNNER_TEMP holds the real run state (robot-failure-state.json, failure.txt). Tests must never read
    # or write it; a test that needs a runner folder makes its own (found by ci_parity --github-like).
    run_env.pop("RUNNER_TEMP", None)
    # Same import paths as "python3 -m unittest discover -s tests": the repo root AND the tests
    # folder (several tests import shared helpers such as test_office_controls by plain name).
    t_dir = os.path.abspath(tests_dir) if tests_dir else os.path.join(repo_root, "tests")
    extra = [repo_root, t_dir]
    old_pp = run_env.get("PYTHONPATH", "")
    run_env["PYTHONPATH"] = os.pathsep.join(extra + ([old_pp] if old_pp else []))
    return run_env


def _pick_modules(tests_dir, suite, lane, repo_root, log_func):
    modules = discover_test_modules(tests_dir)
    if suite == "fast":
        from tools.ci_fast_suite import FAST_MODULES
        available = set(modules)
        missing = set(FAST_MODULES) - available
        if missing:
            raise ValueError("Fast test modules missing: " + ", ".join(sorted(missing)))
        modules = [m for m in modules if m in FAST_MODULES]
    elif lane:
        modules = lane_modules(lane, modules, repo_root, log_func)
    return modules


def _watched(run_env, temp_root, repo_root, recording):
    """The environment of every chunk: the internet is locked (tools/test_net.py); a recording run also writes down
    which files its tests open."""
    from tools import test_github, test_lanes, test_net
    if recording:
        run_env = dict(run_env, V6_TOUCH_ROOT=repo_root)
        run_env.pop("CHILLI_TEST_CACHE")     # a finished pack from another test would hide the files that made it
    more = test_github.MACHINE + (test_lanes.RECORDER if recording else test_net.QUICK)     # GitHub's machine only when ci_parity.py asks for it
    return test_net.install(run_env, os.path.join(temp_root, "watch"), more)


def _tell_net(temp_root, log_func):
    from tools import test_net
    for name, hosts in sorted(test_net.asked(os.path.join(temp_root, "watch")).items()):
        log_func(f"INTERNET {name} asked {', '.join(hosts)} (refused; give this test a stand-in)")


def _is_red(res):
    return res["returncode"] != 0 or res["timed_out"] or res["parsed"]["failures"] > 0 or res["parsed"]["errors"] > 0


def _add(totals, parsed):
    for key in totals:
        totals[key] += parsed[key]


def _tell_chunk(label, res, log_func):
    """One line per chunk; a chunk with a problem shows its whole output, so details are visible in CI."""
    parsed = res["parsed"]
    if not _is_red(res):
        log_func(f"{label} OK in {res['elapsed']:.2f}s ({parsed['run']} tests, {parsed['skipped']} skipped)")
        return
    log_func(f"{label} FAILED in {res['elapsed']:.2f}s (rc={res['returncode']}, timed_out={res['timed_out']}, "
             f"failures={parsed['failures']}, errors={parsed['errors']})")
    for line in (res["output"] or "").splitlines():
        log_func(line)


def _second_runs(failed_chunks, retry, run_numbered, totals, measured_chunks, total_chunks, log_func):
    """-> (names of rescued tests, chunks that stay red).

    A test that fails only when a clock ticks or the machine is busy must not send the robot back to old code.
    Real breaks fail again; every rescued test is named in the log and in the report, so it gets repaired."""
    flaky, still_failed = [], []
    for idx, chk, res in failed_chunks:
        parsed = res["parsed"]
        if (not retry or len(failed_chunks) > MAX_RETRY_CHUNKS or res["timed_out"]
                or res["elapsed"] > MAX_RETRY_SECONDS):
            still_failed.append((idx, chk, res))
            continue
        again = run_numbered(total_chunks + idx, chk)
        passed = not _is_red(again) and again["parsed"]["run"] > 0 and not again["parsed"]["failing_tests"]
        log_func(f"[Chunk {idx}/{total_chunks}] Second run, alone: {'OK' if passed else 'FAILED again'} "
                 f"in {again['elapsed']:.2f}s")
        if not passed:
            still_failed.append((idx, chk, res))
            continue
        totals["failures"] -= parsed["failures"]
        totals["errors"] -= parsed["errors"]
        totals["run"] += again["parsed"]["run"] - parsed["run"]
        names = [line.split(": ", 1)[1] for line in parsed["failing_tests"]] or list(chk)
        flaky.extend(names)
        measured_chunks[idx - 1].update(returncode=0, flaky=names)
    return flaky, still_failed


def _first_runs(chunks, jobs, report, run_numbered, totals, log_func):
    """Run every chunk once and tell the results in order. Returns (seconds by name, rows for the report, red chunks)."""
    total_chunks = len(chunks)
    chunk_timings, measured_chunks, failed_chunks = {}, [], []
    pool = ThreadPoolExecutor(max_workers=jobs) if jobs > 1 else None
    futures = {}
    if pool:
        for index in schedule_order(chunks, report):
            futures[index] = pool.submit(run_numbered, index+1, chunks[index])

    for idx, chk in enumerate(chunks, 1):
        chunk_name = f"chunk_{idx:02d}_{chk[0].split('.')[-1]}"
        if not pool:
            log_func(f"[Chunk {idx}/{total_chunks}] Running {len(chk)} modules...")

        res = futures[idx - 1].result() if pool else run_numbered(idx, chk)

        chunk_timings[chunk_name] = res["elapsed"]
        measured_chunks.append({"modules":chk,"seconds":res["elapsed"],"returncode":res["returncode"],"timed_out":res["timed_out"]})
        _add(totals, res["parsed"])
        _tell_chunk(f"[Chunk {idx}/{total_chunks}]", res, log_func)
        if _is_red(res) or res["parsed"]["failing_tests"]:   # a FAIL/ERROR line in a file that says OK still stops the run
            failed_chunks.append((idx, chk, res))

    if pool:
        pool.shutdown(wait=True)
    return chunk_timings, measured_chunks, failed_chunks


def _tell_end(suite, jobs, total_elapsed, totals, chunk_timings, measured_chunks, flaky, any_failed, all_failing_tests, report, log_func):
    """Print the summary, write the report file and return the exit code."""
    summary_text = format_summary(
        total_tests=totals["run"],
        total_failures=totals["failures"],
        total_errors=totals["errors"],
        total_skipped=totals["skipped"],
        total_time=total_elapsed,
        chunk_timings=chunk_timings,
        all_failing_tests=all_failing_tests,
        failed=any_failed,
        flaky=flaky,
    )
    log_func(summary_text)
    if report:
        from atomic_state import write_text
        write_text(report, json.dumps({"suite":suite,"jobs":jobs,"seconds":total_elapsed,"tests":totals["run"],
            "passed":not any_failed and not all_failing_tests,"flaky":flaky,"chunks":measured_chunks}, indent=2))

    # For run_failure compatibility: print explicit FAIL: and ERROR: lines so regex picks them up
    if all_failing_tests:
        for f in all_failing_tests:
            log_func(f)

    return 1 if (any_failed or all_failing_tests) else 0


def run_all_chunked(
    tests_dir=None,
    chunk_size=DEFAULT_CHUNK_SIZE,
    timeout_per_chunk=DEFAULT_TIMEOUT_PER_CHUNK,
    env=None,
    runner=subprocess.run,
    log_func=print,
    jobs=None,
    suite="full",
    report=None,
    retry=None,
    record=None,
    lane=None,
):
    """Discover all tests, run in chunks, print per-chunk status and final summary.

    jobs: chunk processes side by side. None = default_jobs() for real runs, and 1 when a fake
    runner is passed in (unit tests of this tool stay strictly in order).
    retry: run at most MAX_RETRY_CHUNKS failed files once more, alone. None = only in real runs.
    record: write the map for tools/test_lanes.py here (which files every test opened). Only a complete, passed full
    run writes it. lane: such a map; only the tests that can notice the changes since its commit run (all when unclear).

    Returns:
        int: exit code (0 if all passed, non-zero if any failed or timed out)
    """
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_env = _run_env(env, tests_dir, repo_root)
    modules = _pick_modules(tests_dir, suite, lane, repo_root, log_func)
    if not modules:
        log_func("No tests found to run.")
        return 0

    chunks = chunk_list(modules, chunk_size)
    if chunk_size == 1:
        chunks = split_slow_chunks(chunks)
    total_chunks = len(chunks)
    log_func(
        f"[run_tests_chunked] Discovered {len(modules)} test modules across "
        f"{total_chunks} chunks (chunk_size={chunk_size}, timeout={timeout_per_chunk}s/chunk)."
    )

    totals = {"run": 0, "failures": 0, "errors": 0, "skipped": 0}
    start_total = time.time()

    real_run = runner is subprocess.run
    if retry is None:
        retry = real_run
    if jobs is None:
        jobs = default_jobs(run_env) if real_run else 1
    jobs = max(1, min(int(jobs), total_chunks))
    # Real runs: one private temp folder per chunk (resolved path, so a /var -> /private/var
    # link on a Mac cannot confuse path comparisons). Removed again at the end.
    temp_root = os.path.realpath(tempfile.mkdtemp(prefix="chilli_tests_")) if real_run else None
    if temp_root:   # V6-B: finished test packs are made once per run and shared by all files (test_cache.py)
        run_env["CHILLI_TEST_CACHE"] = os.path.join(temp_root, "packs")
    recording = bool(record and temp_root and suite == "full" and not lane)
    if temp_root:
        run_env = _watched(run_env, temp_root, repo_root, recording)
    if jobs > 1:
        log_func(f"[run_tests_chunked] Running up to {jobs} chunks side by side.")

    def run_numbered(idx, chk):
        chunk_env = run_env
        if temp_root:
            chunk_tmp = os.path.join(temp_root, f"chunk_{idx:02d}")
            os.makedirs(chunk_tmp, exist_ok=True)
            chunk_env = dict(run_env, TMPDIR=chunk_tmp, TEMP=chunk_tmp, TMP=chunk_tmp)
            if recording:
                chunk_env["V6_TOUCH_FILE"] = os.path.join(temp_root, f"touched_{idx:02d}")
        return run_chunk(
            chk,
            timeout=timeout_per_chunk,
            env=chunk_env,
            runner=runner,
            log_func=log_func,
        )

    chunk_timings, measured_chunks, failed_chunks = _first_runs(
        chunks, jobs, report, run_numbered, totals, log_func)

    flaky, still_failed = _second_runs(failed_chunks, retry, run_numbered, totals, measured_chunks, total_chunks, log_func)
    all_failing_tests = [line for _idx, _chk, res in still_failed for line in res["parsed"]["failing_tests"]]
    any_failed = bool(still_failed)
    for name in flaky:
        log_func(f"FLAKY {name}")
    if recording and not any_failed and not all_failing_tests:
        write_map(record, chunks, lambda number: os.path.join(temp_root, f"touched_{number:02d}"), repo_root)
        log_func(f"[run_tests_chunked] Wrote the map of {len(modules)} test files.")
    if temp_root:
        _tell_net(temp_root, log_func)
        shutil.rmtree(temp_root, ignore_errors=True)

    return _tell_end(suite, jobs, time.time() - start_total, totals, chunk_timings, measured_chunks,
                     flaky, any_failed, all_failing_tests, report, log_func)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Chilli Gavva chunked test runner")
    parser.add_argument(
        "--tests-dir",
        default=None,
        help="Path to tests directory (default: repo tests/)",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        help=f"Number of test modules per chunk (default: {DEFAULT_CHUNK_SIZE})",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=timeout_from_env(),
        help=f"Per-chunk timeout in seconds (default: {DEFAULT_TIMEOUT_PER_CHUNK}, or ${TIMEOUT_ENV})",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=None,
        help=f"Chunks side by side (default: CPU cores, at most {MAX_JOBS}; or ${JOBS_ENV}). 1 = one after another",
    )
    parser.add_argument("--suite", choices=("full", "fast"), default="full")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--record", type=Path, help="write the map for tools/test_lanes.py (a full, passed run only)")
    parser.add_argument("--lane", type=Path, help="run only the tests that can notice the changes since this map")
    args = parser.parse_args(argv)
    if args.jobs is not None and args.jobs >= 1:
        os.environ[JOBS_ENV] = str(args.jobs)

    return run_all_chunked(
        tests_dir=args.tests_dir,
        chunk_size=args.chunk_size,
        timeout_per_chunk=args.timeout,
        suite=args.suite,
        report=args.report,
        **{name: value for name, value in (("record", args.record), ("lane", args.lane)) if value},
    )


if __name__ == "__main__":
    sys.exit(main())
