# BIG-21 validation

Runtime tested: 6978e74 on robot-cx21. Command: `bash scripts/ci_parity.sh --github-like`. Exit code 0; CI PARITY: PASS. The runtime stayed unchanged throughout the passing run.

```
Total tests run: 10138 | Failures: 0 | Errors: 0 | Skipped: 20 | Time: 1780.99s
RESULT: PASSED
19:45 UTC: Ran 2656 tests; failures=0; errors=0; skipped=7; OK
01:15 UTC: Ran 2656 tests; failures=0; errors=0; skipped=7; OK
07:00 UTC: Ran 2656 tests; failures=0; errors=0; skipped=7; OK
06:30 UTC: Ran 2656 tests; failures=0; errors=0; skipped=7; OK
```

All 523 chunks completed. The Node webhook/alarm suites also passed 25 tests with zero failures, including through the full-suite Python wrapper. The isolated environment used Python 3.11 and CI's Pillow 11.3.0.

The tests left the planted RUNNER_TEMP failure state and repository fixture database unchanged. All twelve actual buyer packs remained valid. AFTER SAVE passed three cycles. SELL passed. BIG-16 normal and timeout/fallback saved days passed. WORKFLOW REHEARSAL passed all nine cycles: normal, timeout and Sunday, three each.

The sole shallow test workspace was automatically deleted after the complete pass. Evidence remains at /private/tmp/chilli-ci-parity-evidence and /private/tmp/big21-parity.log. Final disk check: 28 GiB free. Protected source files: 16 checked; added [], removed [], changed []. products.version also matches the required main-merge baseline dc19679. The source plaintext database is absent. `git ls-files .jobs` is empty. Nothing was pushed.

The final five full-suite log lines, verbatim:

```
  187.54s - chunk_85_test_cod1_title_tournament
  156.80s - chunk_223_test_cxlc_channels
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```

Live rollout limits: this checkout has no configured Gumroad credential, so no live catalog score or live Gumroad write is claimed. The latest read-only GitHub pointer still reported parts mode, dual true, successful_saves 0 and size 177127760, without the new Release result fields. The new storage code is proven with fake official GitHub and committed snapshot pairs; six successful dual saves then release-only saves must still be observed after the lead deploys the pending code. See BIG-21-STORAGE.md.

Webhook mode remains OFF by default. The owner credential step is to grant the existing Cloudflare token Workers Scripts:Edit. After deployment an operator can run tools/instant_setup_check.py, then explicitly choose --enable. The Sunday owner store check is Gumroad > Settings > Profile > Bio, Sections. No deployment, mode change, new token request, live price change or direct marketing send was performed here.

The initial diagnostic exposed an incomplete offline API fixture, real preview filename mismatch, a malformed optional Worker URL regression and stale context in the existing review-only evening patch. All were corrected and verified in the final complete pass. Late, failed and concurrent shop-update reports now retain pending receipts within the existing evening message budget; the review-only BIG-19 proposal was refreshed without applying it to production.
