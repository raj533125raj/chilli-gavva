# BIG-12 verification

The complete runtime and test source is commit `be69155` on `robot-cx12`.
One disposable checkout was used throughout. No source branch was pushed and
no live Release, Gumroad, Pinterest or Cloudflare action was performed.

`scripts/ci_parity.sh` completed with `CI PARITY: PASS`, using Python 3.11,
Pillow 11.3.0, isolated temporary state and four test workers.

Full suite: **9,478 tests; zero failures; zero errors; 18 skipped; 1101.88 seconds.**
The full suite included the fake 130 MiB encrypted archive: three parts no larger
than 45 MiB, followed by a join with the exact original SHA256.

| UTC clock | Sensitive modules | Tests | Failures | Errors | Skipped | Result |
|---|---:|---:|---:|---:|---:|---|
| 19:45 | 99 | 2472 | 0 | 0 | 7 | OK |
| 01:15 | 99 | 2472 | 0 | 0 | 7 | OK |
| 07:00 | 99 | 2472 | 0 | 0 | 7 | OK |

All twelve real buyer packs across six formats remained present, with valid
buyer ZIPs and listings after the full suite and all three clock sweeps.
The sixteen protected tracked state files match the completed main merge
`2faa038`; that required merge itself brought main's newer encrypted state.
`git ls-files .jobs` is empty. The office app was not changed.

The first diagnostic run exposed a report read creating an empty build ledger,
which changed the pack count on the next read, plus assertions for the retired
waiting policy and missing-value wording. The code bug was fixed; the existing
pack and chat assertions were retained. Old decision assertions now require safe
rejection at twenty-four hours rather than an unlimited wait or quota escape.
The fresh full run above verifies those corrections.

Final storage regressions also prove same-size ignored archive edits trigger a
save, distinct paired backup references survive six quiet saves, malformed API
metadata uses parts, and failed paired-file installation restores the originals.
New completion timestamps use UTC even when the local clock is in India.

Last five full-suite lines:

```text
   98.80s - chunk_28_test_ccb1_theme_images
   97.39s - chunk_160_test_cxn_builder_listings
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
