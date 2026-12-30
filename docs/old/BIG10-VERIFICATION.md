# BIG-10 verification

Runtime, test, and workflow source: `2e5b930` on `robot-cx10`.

`scripts/ci_parity.sh` passed using the isolated hosted Python 3.11 environment, Pillow 11.3.0, four test workers, and twelve actual builder-generated packs across six formats. The packs remained present with valid buyer ZIPs and listings after the full run and all clock sweeps.

Total tests run: 9294 | Failures: 0 | Errors: 0 | Skipped: 18 | Time: 1026.68s

| UTC | Complete clock sweep | Result |
| --- | --- | --- |
| 19:45 | Ran 2463 tests; failures=0; errors=0; skipped=7 | OK |
| 01:15 | Ran 2463 tests; failures=0; errors=0; skipped=7 | OK |
| 07:00 | Ran 2463 tests; failures=0; errors=0; skipped=7 | OK |

Final full-suite output:

```text
   98.76s - chunk_139_test_cxn_builder_listings
   96.67s - chunk_93_test_cxap_buyers
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```

All 16 protected-file hashes match the start of BIG-10: encrypted database, encrypted products, public status, and scheduler locks. Their source diff since BIG-9 is empty. Office files and the existing publish-content workflow are unchanged. `git ls-files .jobs` is empty. Nothing was pushed.

The obsolete tests were corrected where the workflow deliberately moved unpacking after tests, the plugin registry gained autolist, and the real configured product folder made /listed start the pack’s individual sell test. Existing buyer, truth, sell, owner, replay, and privacy checks remain enforced.

The live merchant probe was not run in this coding session. API and Telegram tests used fake network transport with genuine temporary buyer packs. Live listing stays OFF until the owner supplies the private price profile and Gumroad token, runs a successful live probe, and sends /autolist on.

Owner setup: [Gumroad](../GUMROAD-SETUP-TENGLISH.md), [Pinterest](../PINTEREST-SETUP-TENGLISH.md), [Pages](../PAGES-TENGLISH.md). Documentation changes after the tested source do not change runtime behavior.
