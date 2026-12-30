# BIG-15 verification

Validated code and tests: `3838e5a` on `robot-cx15`.
`scripts/ci_parity.sh` completed with `CI PARITY: PASS` using isolated Python 3.11 and Pillow 11.3.0.

- Full suite, all 442 chunks: Total tests run: 9621 | Failures: 0 | Errors: 0 | Skipped: 18 | Time: 1241.37s.
- UTC 19:45: Ran 2507 tests; failures=0; errors=0; skipped=7.
- UTC 01:15: Ran 2507 tests; failures=0; errors=0; skipped=7.
- UTC 07:00: Ran 2507 tests; failures=0; errors=0; skipped=7.
- All workflow Python entry points executed in fresh offline processes.
- Twelve real upload packs across six formats retained valid buyer ZIPs and listings.
- Encrypted archive parts and version pointer committed, plaintext discarded, state restored, and three robot cycles completed successfully.
- Sell rehearsal passed: two paid listings, two free samples on the next day, landing pages, three Pins, one recorded sale, five-line evening card, and another real encrypted Git restore.
- Required commit guards: Ran 14 tests in 1.473s; OK.

The API transports in the rehearsal are offline fixtures. Product building, quality checks, encrypted saves, Git commits and restores are real.

All 24 protected files match the post-main-merge baseline `09c095e`, including the three protected quality gates. Frozen office paths are unchanged. `git ls-files .jobs` is empty. The job reused one primary test checkout in `/private/tmp/chilli-ci-parity/repo`. Nothing was pushed to GitHub.

Full-suite final output:

```text
  108.15s - chunk_47_test_ccf_autofix_drill
  104.26s - chunk_201_test_formats_4
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
