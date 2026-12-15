# Remaining format registrations

X24-1 reproduced two missing-registration failures: `test_cxad_listings` and
`test_cxap_buyers` require every registered builder to have its normal buyer
and sell-test metadata. Both tables omit `family_budget`,
`freelance_set_aside` and `job_application`.

The job explicitly reserves `selltest*`, listing, title and picture/approval
work for Claude. One required table is in `selltest_listings.py`, which cannot
be changed here. Both related table additions are packaged together for handoff.
Those runtime files and all their strict buyer assertions remain untouched.
`BIG-23-FORMAT-HANDOFF.patch` is an unapplied, metadata-only change for the
owning worker. `git apply --check` validates it against this branch.
It adds all three formats to both tables and leaves the real-file evidence,
truth, hype, money, ZIP, gallery and sample gates intact.

After the owner of those files integrates the patch, rerun both original test
modules and the complete GitHub-like parity. Do not start BIG-24 or claim
full parity from the passing focused builder checks alone.

Validation: the unchanged branch ran the two original modules: `Ran 7 tests
in 23.510s`, `FAILED (failures=2)`, solely at the missing-format assertions.
The exact patch additions were parsed as literals and injected into the two
tables with `unittest.mock.patch.dict`, without applying or modifying source.
The same seven original tests, including real archives for all 27 formats and
strict forged-file negatives, then ran in 246.978s: `OK`. This is evidence for
the proposed handoff, not a passing result for the unchanged branch.
Robot day, planner truth, owner walk, lead sale regression and guards separately
ran 41 tests in 330.447s: `OK`.

The complete suite also found a nonexistent plural video command claimed in
Claude's CC-BIG-10 summary. `BIG-23-DOCS-HANDOFF.patch` removes only that
unsupported claim, without inventing a plugin or changing any command test.
It is unapplied because the summary belongs to the other worker.

With the additional owned PDF repairs, the exact metadata and docs additions
were validated together in memory against all four original modules: buyer
archives, buyer checks, free samples, and public docs. Result: `Ran 13 tests
in 362.852s`, `OK`. All 27 real formats and strict negatives passed. Both
handoff patches remain unapplied; this does not mean the source branch passes.

Final complete unit run on `c352fdc3`: 10720 tests in 1575.27 seconds, with
three failures, three errors and twenty skips. Two failures and all three
sample errors need the metadata patch; the remaining failure needs the summary
correction. All four clock sweeps passed, each running 2732 tests with seven
skips. These are ownership blockers, so X24-7 is blocked and BIG-24 must wait
for integration and an actual complete parity PASS.
