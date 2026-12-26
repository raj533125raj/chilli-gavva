# BIG-17 verification

Verified code: `6eb54eae3e3747e09f1648d297573a6e22a3e4b7` on `robot-cx17`.

Local command: `scripts/ci_parity.sh`, Python 3.11, Pillow 11.3.0, four workers.
Result: **CI PARITY: PASS** (process exit 0).

- Full suite: Total tests run: 9695 | Failures: 0 | Errors: 0 | Skipped: 18 | Time: 1379.73s
- All 456 chunks passed; no expected-failure waivers were added.
- UTC 19:45, 01:15, 07:00 and Sunday 2026-11-29 06:30 UTC: each ran 2,509 tests, zero failures, zero errors, seven skips.
- Twelve actual ready buyer packs retained valid ZIPs and listings.
- After-save rehearsal: three robot cycles, zero failed runs, zero recorded errors.
- Standard selling rehearsal: two paid listings, two free listings, three Pins, one fake sale, a five-line evening card, encrypted restore passed.
- Both live-shaped selling days passed: 58 approved rows, ten existing packs, two new packs and kits, two paid listings, two day-one samples, two next-day free listings, three Pins, four channel posts, one fake sale, encrypted restore and zero stale-replay messages.
- Workflow rehearsal: normal, forced test timeout and Sunday, three cycles each. All nine cycles made distinct committed saves to the local bare origin. All three timeout cycles selected saved fallback code. Three recovery-inbox checks passed.
- Workflow shell blocks ran with empty publishing credentials and blocked Python network access; only dependency installation and recursive unit commands were substituted.
- Rollback histories cover mixed code/state commits, newer saves, staged and unsaved state, changed step/code, duplicate cycles, saved-baseline ancestry, reverts, push races and lost push responses.
- Candidate workflow tests cover runner order, scoped read/write permissions, encrypted parts and Release-only preparation, exact tested revision promotion, and zero dry-run publishing.
- Scheduled and urgent message checks cover every weekday, Sunday, failures, repairs, saves, rollback, candidate results, alarm, listing, sale, sample and health; five lines, one Next and the existing length cap.
- All 24 protected source files match the starting hashes. Office and mobile files were not changed. `git ls-files .jobs` is empty.
- The single existing disposable checkout was reused. No GitHub push or live publishing was performed; GitHub runner execution remains for the lead's candidate push.

Last five full-suite lines:

```text
  129.45s - chunk_30_test_cca2_money_sell_line
  129.19s - chunk_216_test_cxz_samples
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
