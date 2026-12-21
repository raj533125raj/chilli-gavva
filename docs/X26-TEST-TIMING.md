# BIG-25 test-time work

The runner reads the existing chunk-times report before replacing it with the next measurements. Long recorded chunks launch first; unknown times retain discovery order.
Launch order does not change chunk numbers, private temporary directories, output order, timeouts, assertions or failure evidence.
The two OCG/OCH sweeps now run in one chunk so their existing process-local real-pack cache builds once. Each sweep retains its own command database.
The original runner capacity assertion now expects that combined chunk and verifies both complete modules occur exactly once; no test was removed.
Runner, timing serialization, parallelism, isolation, parity and mandatory guard checks: Ran 100 tests in 28.175s OK.
The first combined sweep exposed only the newly advertised buyerready status alias; it was fixed in c08997e6 and independently checked with 33 tests.
Combined complete command/secret sweeps plus mandatory guards: Ran 19 tests in 144.598s OK.
Full parity timing below thirty minutes is still required before X26-K-1 can be marked DONE.
Workflow files have not been edited.

Fresh-run correction: tools/test-chunk-times.json carries the thirty measured module durations from docs/TEST-SPEED.md (43bd627a). A new CI runner now schedules from those measurements without requiring an earlier RUNNER_TEMP report. New report rows override historical rows; missing or malformed reports retain the seed. These values affect launch order only.
Validation: Ran 33 tests in 4.386s OK (scheduler, capacity, isolation, parity and mandatory guards).
The resumed full -cx measurement is running on the pre-correction snapshot; final parity must include this correction.

Split correction: whole-module historical costs are divided among that module's current class/method chunks when exact chunk measurements are absent. Exact chunk history takes precedence. Prefix boundaries prevent similarly named modules from inheriting another module's cost.
Validation: Ran 34 tests in 4.312s OK (scheduler, capacity, isolation, parity and mandatory guards).

Measured proof (21 December): exact `bash scripts/ci_parity.sh --github-like --workspace /private/tmp/chilli-ci-parity-cx`, frozen snapshot d7977c42, full phase: 11548 tests, 0 failures, 0 errors, 20 skipped, 1481.71 seconds (24.70 minutes), RESULT: PASSED. This meets the thirty-minute target.
The thirty slowest current chunk measurements now replace the older module seed. The scheduler corrections passed their focused tests; the final Z run must exercise the latest snapshot. No workflow files changed. Clock sweeps and sell/workflow rehearsals continue separately; this full-phase proof is not a complete parity PASS claim.
Last five full.log lines:
```text
  123.78s - chunk_72_ShortRobotDayTests
  100.93s - chunk_57_test_ccb1_theme_images
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
