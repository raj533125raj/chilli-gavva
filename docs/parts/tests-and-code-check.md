# Tests and code check

Tries every change before it may run; keeps the last good code.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 34 | 7,040 | 112 | 9 | 0 |

## When it works in a run

- Step 17, Check whether the full suite is needed: `tools/ci_test_plan.py`
- Step 20, Install test dependencies: `tools/ci_install.py`
- Step 22, Preserve today state and trusted fallback control: `tools/last_green.py`
- Step 23, Run tests first: `tools/test_lanes.py`, `tools/run_tests_chunked.py`
- Step 26, Select current or last green code: `tools/last_green.py`
- Step 38, Restore current code before saving today's state: `tools/last_green.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `tools/last_green.py` | 208 | 4 | 10 | Run known-good code without rolling back today's private state or Git HEAD |
| `tools/run_tests_chunked.py` | 736 | 4 | 10 | Run all tests in chunks with per-chunk timeout and summary |
| `tools/test_github.py` | 86 | 4 | 1 | What is different on GitHub's machine, copied for a test run on any other machine (Y2-E-3) |
| `test_cache.py` | 300 | 3 | 75 | Finished test packs, built once and used often |
| `tools/test_net.py` | 110 | 3 | 2 | No test talks to the internet |
| `tools/ci_fast_suite.py` | 9 | 2 | 2 | Bounded routine-cycle unit/guard suite |
| `tools/after_save_rehearsal.py` | 142 | 1 | 2 | Exercise real encrypted saves and subsequent tests in the sole disposable clone |
| `tools/ci_clock.py` | 61 | 1 | 0 | Test-only process clock injection |
| `tools/ci_parity.py` | 294 | 1 | 10 | Run the GitHub suite in one isolated checkout without owner state or packages |
| `tools/ci_real_packs.py` | 62 | 1 | 4 | Expose twelve actual built upload packs to the sole disposable CI checkout |
| `tools/ci_shares.py` | 241 | 1 | 2 | New code in minutes |
| `tools/ci_test_plan.py` | 146 | 1 | 5 | What does this run do about its code? Decided from Git ancestry, the pass record and the answer of the test machines |

## Files that no test opens by name

They may still be played on the way to something else.

- `tools/big16_rehearsal.py`, 18 lines
- `tools/ci_clock.py`, 61 lines
- `tools/csa2_rehearsal.py`, 210 lines
- `tools/factory_rehearsal.py`, 158 lines
- `tools/lane_proof.py`, 115 lines
- `tools/listing_kit_rehearsal.py`, 150 lines
- `tools/month_rehearsal.py`, 295 lines
- `tools/test_clocks.py`, 239 lines
- `tools/test_times.py`, 302 lines
