# BIG-13 verification

The complete runtime and test source is commit `a67b0e0` on `robot-cx13`.
The final commits add only this verification record and the summary.
One disposable parity checkout was reused throughout. Nothing was pushed and
no live Gumroad, Pinterest, Google or Cloudflare account action was performed.

The FULL `scripts/ci_parity.sh` checks passed using Python 3.11, Pillow 11.3.0,
an isolated environment and four test workers. The full suite ran on the tree
after a real encrypted save: twelve actual fixture packs were packed, encrypted,
split into committed parts, and paired with a committed version pointer and
encrypted database. The old single archive was absent before tests started.

Full suite: **9,542 tests; zero failures; zero errors; 18 skipped; 1129.86 seconds.**
All 417 test modules passed.

| UTC clock | Sensitive modules | Tests | Failures | Errors | Skipped | Result |
|---|---:|---:|---:|---:|---:|---|
| 19:45 | 100 | 2484 | 0 | 0 | 7 | OK |
| 01:15 | 100 | 2484 | 0 | 0 | 7 | OK |
| 07:00 | 100 | 2484 | 0 | 0 | 7 | OK |

The saved test snapshot is `3be1da095b46de3628ff123fe710b92740b4f034`.
After the full suite and clock sweeps, its encrypted state was restored and
three actual robot cycles ran with fake credentials and offline API responses.
Result: **3 runs, 42 steps, zero failed runs, zero errors, three built packs.**
All twelve original fixture buyer ZIPs and listings were checked again after
those cycles and remained valid.

The November 28 backlog fixture also proves ten actual checked and encrypted
deliveries from 58 approvals, continuing past two council rejections. Its
scheduler clock controls the ten-minute budget; builders and quality gates run
normally. The Pinterest fixture renders eleven distinct checked images and
posts them through mocked official API responses as five, five and one over
three days, with no duplicate posts.

The nineteen protected tracked state files match the required main-merge
baseline `41a4459`. That merge brought main's newer encrypted state; subsequent
work did not change it. `git ls-files .jobs` is empty. The source tree is clean
apart from the final documentation while it is being committed. The office app
was not changed. No second persistent test checkout was created.

The earlier failing diagnostic reported 9,584 tests because an assertion
contained an older test-output string that the runner counted first. Auditing
its raw module results gives 9,537 actual tests. The final green run has five
additional tests and removes none. The failed diagnostic is retained separately
and is not used as passing evidence.

Last five full-suite lines:

```text
   96.84s - chunk_93_test_cxap_buyers
   96.55s - chunk_171_test_cxn_builder_listings
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
