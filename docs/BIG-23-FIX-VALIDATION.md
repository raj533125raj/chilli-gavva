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
