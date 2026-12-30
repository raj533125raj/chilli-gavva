# BIG-11 verification

Runtime and test source: `3819996` on `robot-cx11`.
Python 3.11.18, Pillow 11.3.0, isolated CI environment, four test workers.
Command: `scripts/ci_parity.sh` (the full chunked suite and all three UTC sweeps).
Localhost server tests ran with permission to bind; no tests were bypassed for the sandbox.

| Check | Actual result |
| --- | --- |
| Full suite | 9400 tests; failures=0; errors=0; skipped=18; PASSED; 1050.21 seconds |
| UTC 19:45 | 98 modules; 2467 tests; failures=0; errors=0; skipped=7; OK |
| UTC 01:15 | 98 modules; 2467 tests; failures=0; errors=0; skipped=7; OK |
| UTC 07:00 | 98 modules; 2467 tests; failures=0; errors=0; skipped=7; OK |
| Buyer packs | Twelve actual ready packs across six formats; twelve buyer ZIPs and listings retained and revalidated |
| Private and protected files | All sixteen tracked files retain their BIG-10 baseline SHA-256 hashes |
| Jobs | Zero tracked files under `.jobs` |
| Frozen Pages workflow | Unchanged from the BIG-10 baseline |

One full disposable checkout was reused. The first diagnostic run found reply/timing
regressions and an advertised trends command without a handler; those were corrected
in the tested revision. Its logs are separate from this successful run. Damaged
inherited temporary Git and Python environment files were repaired in place before
the successful run; image support was explicitly confirmed before pack creation.

Final full-suite output, last five lines:

```text
   96.21s - chunk_93_test_cxap_buyers
   95.64s - chunk_151_test_cxn_builder_listings
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```

The full output and three clock logs were preserved locally. Per-task tests and
commit IDs are recorded in the owner's untracked progress file. No live deployment,
listing, dispatch, merge, or remote push was performed by this coding job.
