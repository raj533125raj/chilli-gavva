# BIG-23 validation

X23-0-1: merged origin/main into robot-cx23. Protected-state baseline recorded after the required merge.

Focused builder/PDF and three guard tests: Ran 32 tests in 7.321s, OK.

Implementation and focused validation are complete. Live-pack rebuilding and complete CI parity remain blocked. BIG-23 is not DONE.

Final runtime: 43b04bbb. Documentation-only commits after this revision do not change runtime behavior.

| Evidence | Actual result |
| --- | --- |
| All 27 registered formats through the real factory, unchanged truth check, upload pack, listing quality and preview checks | Ran 3 tests in 119.727s, OK |
| Shared profiles, workbook/PDF integration and guards | Ran 33 tests in 7.506s, OK |
| Existing pack updater with embedded fonts and forged-font/page rejection | Ran 21 tests in 4.866s, OK |
| Final real-sale counts, first-sale moment, legacy money/health/marketing/after-sale tests and guards | Ran 54 tests in 30.439s, OK |
| Twelve real buyer packs across four money formats and three realistic titles each | All SELLABLE; truth ready 100; every buyer ZIP valid; actual /sell plugin handoff passed; 156.296s |
| All three new workbook audits | Family budget 100, freelancer set-aside 100, job application 100 |
| Protected-state and ownership check | 23 protected files unchanged; no plaintext source database; .jobs untracked; no Claude BIG-23 listed file or STATUS.md edited |

The twelve buyer packs were built sequentially in temporary folders and removed after PASS. No second source checkout was created.

The four required UTC moments were also run against all 14 X23 test modules plus the three guards (17 modules total), using tools/ci_clock.py. These are focused sweeps, not the full CI clock suite:

| UTC moment | Result | Elapsed |
| --- | --- | --- |
| 23 Nov 19:45 | Ran 76 tests; failures=0; errors=0; skipped=0; OK | 10.82s |
| 23 Nov 01:15 | Ran 76 tests; failures=0; errors=0; skipped=0; OK | 10.83s |
| 23 Nov 07:00 | Ran 76 tests; failures=0; errors=0; skipped=0; OK | 11.20s |
| 29 Nov, Sunday 06:30 | Ran 76 tests; failures=0; errors=0; skipped=0; OK | 10.75s |

The exact final command `bash scripts/ci_parity.sh --github-like` stopped before cloning or running tests. Its output was:

```text
Parity setup failed: Parity needs at least 15 GB free disk; free space before retrying
CI PARITY: FAIL
Failed workspace retained: /private/tmp/chilli-ci-parity
```

There were 6.1 GiB free at that final attempt. The existing workspace belongs to wt-cc and was left untouched; it is not an X23 passing copy to delete. The script needs at least 15 GB free and an available owned workspace. No full-suite log or final five full-suite lines exist for X23.

The workflow's test step limit is 45 minutes (2,700 seconds); the main job limit is 80 minutes. X23's total full-suite runtime is unmeasured because preflight stopped. The full unit suite, complete clock sweeps, planted-state proof, sell-day and workflow rehearsals still require the complete parity run. Focused timings cannot establish that the full suite fits the limit.

Live rebuild is separately blocked: this checkout has no restored live buyer packs or plaintext private database. The existing factory must compare exact live content/listing promises before offering any /files replacement. See [the guarded rebuild handoff](BIG-23-REBUILD-HANDOFF.md). No live rebuild, listing change, file replacement, API mutation, push or deployment is claimed.

Native Google Sheets/Numbers imports remain unverified; the static safety list flags risks. Debt estimates stop after ten years rather than promising a finish date. A first-sale transport uncertainty keeps its once-ever reservation and does not claim delivery. Publishing paths still need Claude's [URL helper handoff](UTM-HANDOFF.md).
