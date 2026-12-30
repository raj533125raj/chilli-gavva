# BIG-23 fix validation

X24-1 starts on `robot-cx24`, with the lead's sale-without-price fix retained.
`git fetch origin` and `git merge origin/main` completed before testing.
The protected-state baseline contains 23 files, recorded after that required merge.
The sole disposable test checkout is `/private/tmp/chilli-ci-parity/repo`.
Source state is never used as a test fixture.

Reproduction uses Python 3.11, Pillow and Poppler, with `CHILLI_TEST=1` and
`PYTHONPATH=.:tests`. The modules are `test_cca2_gumroad_copy`,
`test_cca2_money_sell_line`, `test_ccb1_theme_images`, `test_cce_robot_day`,
`test_coa2_planner_truth`, `test_csa1_draft_writer`, `test_cxac_visual_qa`,
`test_cxad_listings`, `test_cxap_buyers` and `test_cxdd_owner_walk`.
The three required guard modules run with that cohort and before each commit.
The unabridged initial output is `/private/tmp/x24-reproduce.log`.

Initial direct inspection confirmed that money PDF companions lose the requested
theme and override listing-image colours. A separate real Couples Budget render
also reported overlapping wrapped title lines on both paper sizes. The original
copy-test table omits the three formats added in BIG-23.

Initial cohort result: `Ran 444 tests in 776.435s`, `FAILED (failures=43)`;
no errors. Nine of the ten reported modules failed. `test_cxdd_owner_walk`
already passes with the lead fix and merged code; no failure was invented.
Failure entries by module: `test_cca2_gumroad_copy` 4, `test_cca2_money_sell_line` 4, `test_ccb1_theme_images` 21, `test_cce_robot_day` 1, `test_coa2_planner_truth` 1, `test_csa1_draft_writer` 8, `test_cxac_visual_qa` 2, `test_cxad_listings` 1, `test_cxap_buyers` 1.
Required guards separately: `Ran 14 tests in 1.772s`, `OK`.
Protected state: added, removed and changed lists are all empty.

## Committed focused repairs

- X24-2: `Ran 191 tests in 123.640s`, `OK`. All recorded themes and six listing
  images match; seven money builders also preserve the requested PDF theme in
  both paper companions. The caller spec remains unchanged.
- X24-3: `Ran 39 tests in 5.820s`, `OK`. Exact numbered rules-writer contents
  retain their generic builder; legacy briefs still select the dedicated builder.
- X24-4: `Ran 257 tests in 3.916s`, `OK`. Banned profile wording is removed,
  with three new-format fixtures added under all unchanged copy assertions.
- X24-5: visual `Ran 19 tests in 213.099s`, `OK`; money/PDF/print/event
  regression `Ran 110 tests in 99.726s`, `OK`. All 27 formats have zero visual
  flags. Inter title/header spacing is corrected, event fields and row counts
  stay intact, and footer-only pages cannot pass the blank-page check.
- X24-6: `Ran 41 tests in 330.447s`, `OK`, including robot day, planner truth,
  owner walk, the lead sale fix and all guards. The plain-PDF negative fixture
  now draws an actual link-free page; no truth assertion changed.

The unchanged buyer/listing modules still give `Ran 7 tests in 23.510s`,
`FAILED (failures=2)` for the missing three-format registrations. Their exact
unapplied metadata patch passes the same seven original tests in 246.978s
when injected in memory only; that is handoff proof, not a source-branch PASS.
See [the ownership handoff](BIG-23-FORMAT-HANDOFF.md).

## X24-7 parity environment

Runtime: `2b87acba`. The exact command is
`bash scripts/ci_parity.sh --github-like`. Initial disk space was about 65 GiB.
The sandboxed attempt could not resolve PyPI, before running any tests. The
approved network retry installed the workflow's pinned Pillow 11.3.0 into the
isolated Python 3.11 environment. There is one disposable checkout, twelve
actual ready buyer packs, and planted runner state plus a lived-in database.
The workflow allows 45 minutes for its test step and 80 minutes for the job.

## First full run and additional repairs

The frozen `2b87acba` unit phase completed: `Total tests run: 10713 |
Failures: 28 | Errors: 3 | Skipped: 20 | Time: 1795.19s`, `RESULT: FAILED`.
That is about 29.92 minutes against the workflow's 45-minute test limit.
The first clock sweeps each found the same legacy repair-note mismatch.
No complete parity PASS is claimed for this snapshot.

Additional owned fixes preserve finished source page drawings when assembling
a free sample; keep automatic footers on newly authored pages; merge the
front/body drawing metadata; load real font metrics only when drawing; retain
confirmed READY receipts without changing the legacy truth-only repair note;
and validate real tablet canvases through embedded fonts and internal tabs on
every page. Paper margin, size, page-number and bookmark rules stay unchanged.
The obsolete support-font assertion now requires both embedded Inter faces.

Focused repair group: `Ran 176 tests in 40.437s`, `OK`. Robot day and guards:
`Ran 25 tests in 269.397s`, `OK`. The original student tablet sell test and
guards: `Ran 15 tests in 33.180s`, `OK`. All outputs use temporary folders;
the sole earlier parity checkout remains frozen and unchanged.

The complete original buyer/sample/docs cohort passes with the exact unapplied
metadata and docs handoff injected in memory: `Ran 13 tests in 362.852s`, `OK`.
This includes all 27 real formats, exact first-three-page preservation, no
fourth paid page leak, forged file negatives and command accuracy. Runtime
tables and Claude's summary remain unchanged; this is proposed-patch evidence.
The missing plural video command claim is covered by the separate
`BIG-23-DOCS-HANDOFF.patch`, not by an invented plugin or weaker test.

The final tablet check keeps a 5 mm screen-content inset (matching the visual
audit), while paper still requires the half-inch margin. Bad/external tabs,
unresolved font references, resized paper without tabs, and clipped tablet
text all fail. Final tablet/legacy sell/guard group: `Ran 20 tests in 40.778s`,
`OK`. The old paper-print negative tests remain unchanged.

## Final full parity on the repaired runtime

Runtime: `c352fdc3`, again using the exact
`bash scripts/ci_parity.sh --github-like` command, Python 3.11 and pinned
Pillow 11.3.0. The same sole disposable workspace was reused; the first run's
logs were preserved outside its checkout. No proposed handoff was applied.

Full suite: `Total tests run: 10720 | Failures: 3 | Errors: 3 | Skipped: 20 |
Time: 1575.27s`, `RESULT: FAILED`. The suite took 26.25 minutes against the
workflow's 45-minute test limit. All four clock sweeps passed independently:
each ran 2732 tests, with zero failures, zero errors and seven skips.
The tests left planted runner state and the disposable database unchanged;
the twelve real buyer ZIPs and listings remained valid.

All owned first-run failures are fixed, including exact sample-page
preservation, embedded Inter fonts, tablet validation, legacy repair notes,
workflow imports and all 162 niche cases. The remaining failures are two
missing-format table assertions and the inaccurate command claim in the
other worker's summary. The three sample errors use the same missing format
profiles. The strict original buyer, sample and docs assertions are intact.

The three after-save robot cycles passed. The sale rehearsal passed. Both
BIG-16 selling-day modes passed with the 58-approval schema: normal code and
timeout fallback each built two packs, listed the paid packs and free samples,
saved and restored encrypted state, and produced no stale replay messages.

Workflow rehearsals also passed: normal, timeout and Sunday, three cycles
each. Final command output was `WORKFLOW REHEARSAL: PASS (normal, timeout,
sunday; 3 cycles each)`, followed by `CI PARITY: FAIL`; exit code was 1.
Final logs and chunk timings are preserved in
`/private/tmp/x24-ci-evidence/final-c352fdc3`. The single failed workspace is
retained for diagnosis; there is no second disposable checkout.

X24-7 is BLOCKED by file ownership. The metadata and summary fixes are
reviewable in the two unapplied handoff patches, with the passing 13-test
proof above. A passing proposed patch cannot substitute for a complete
source-branch parity PASS. BIG-24 has not started.

Before the final evidence commit, the mandatory guards ran again:
`Ran 14 tests in 1.531s`, `OK`. All 23 protected source files still match
their post-merge hashes, no plaintext source database exists, and reserved
runtime files, the other worker's summary, STATUS.md and workflows are unchanged.
