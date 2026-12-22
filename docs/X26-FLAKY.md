# X26 slow and flaky test evidence

Source snapshot: 1998452904b62c9f0273ed99f719776e9430c857. Each module runs alone three times with its own temporary directory.
Before = observed full-suite chunk seconds; split class/method chunks are summed. Shared chunks are charged to each member, so these baseline costs are scheduling observations, not standalone measurements.
The table is updated after every completed repetition. Pending cells are not test results.

| Module | Before seconds | Run 1 | Run 2 | Run 3 | Outcome |
|---|---:|---|---|---|---|
| tests.test_cxw_product_integration | 363.60 | 359.01s; Ran 8 tests; OK | 361.07s; Ran 8 tests; OK | 362.44s; Ran 8 tests; OK | 3/3 pass |
| tests.test_cxac_visual_qa | 267.80 | 264.31s; Ran 5 tests; OK | 265.35s; Ran 5 tests; OK | 263.58s; Ran 5 tests; OK | 3/3 pass |
| tests.test_cce_robot_day | 248.05 | 243.83s; Ran 11 tests; OK | 245.33s; Ran 11 tests; OK | 245.51s; Ran 11 tests; OK | 3/3 pass |
| tests.test_p1_planner_quality | 188.23 | 187.57s; Ran 10 tests; OK | 188.20s; Ran 10 tests; OK | 188.11s; Ran 10 tests; OK | 3/3 pass |
| tests.test_och_niche_sweep | 155.17 | 157.15s; Ran 162 tests; OK | 157.82s; Ran 162 tests; OK | 157.32s; Ran 162 tests; OK | 3/3 pass |
| tests.test_ccf_autofix_drill | 148.87 | 164.55s; Ran 47 tests; OK | 158.11s; Ran 47 tests; OK | 159.72s; Ran 47 tests; OK | 3/3 pass |
| tests.test_ocg_all_commands_real_packs | 143.75 | pending | pending | pending | pending |
| tests.test_och_secret_sweep | 143.75 | pending | pending | pending | pending |
| tests.test_x26_buyer_switch | 125.01 | pending | pending | pending | pending |
| tests.test_big15_throughput | 124.79 | pending | pending | pending | pending |
| tests.test_ccb1_theme_images | 100.93 | pending | pending | pending | pending |
| tests.test_p1_pack_stops | 100.74 | pending | pending | pending | pending |
| tests.test_cxlc_channels | 97.55 | pending | pending | pending | pending |
| tests.test_big16_sell_day | 97.00 | pending | pending | pending | pending |
| tests.test_cxz_samples | 87.00 | pending | pending | pending | pending |
| tests.test_cod1_title_tournament | 84.78 | pending | pending | pending | pending |
| tests.test_ocf_owner_journey | 83.19 | pending | pending | pending | pending |
| tests.test_cxap_buyers | 82.72 | pending | pending | pending | pending |
| tests.test_x25_live_rebuild | 75.94 | pending | pending | pending | pending |
| tests.test_cxad_listings | 75.12 | pending | pending | pending | pending |
| tests.test_cxn_builder_listings | 72.14 | pending | pending | pending | pending |
| tests.test_cca2_money_sell_line | 67.92 | pending | pending | pending | pending |
| tests.test_ccb2_truth_promises | 65.26 | pending | pending | pending | pending |
| tests.test_cob1_bundles | 64.27 | pending | pending | pending | pending |
| tests.test_cxy_selltest_posts | 62.80 | pending | pending | pending | pending |
| tests.test_occ_sell_flow_e2e | 59.35 | pending | pending | pending | pending |
| tests.test_ccc_sell_proof | 56.13 | pending | pending | pending | pending |
| tests.test_cva2_shared_design | 50.60 | pending | pending | pending | pending |
| tests.test_ccb2_adhd_sell | 49.31 | pending | pending | pending | pending |
| tests.test_ccg5_worksheets | 48.58 | pending | pending | pending | pending |

Completed repetitions: 18/90. No test is removed or weakened.
Failed output is retained in the private probe evidence directory; investigate every failure before marking this task DONE.

## Before correction

Prior snapshot: af8d6ecd7e7abae72447fc4ddb24eb71772648d4.

Both bad-workflow owner-route tests failed consistently in all three runs. Log classification ran ahead of the existing workflow/setup guard, replacing its established owner-route signal. The workflow guard now runs first; no test or check was removed or weakened.
- tests.test_ccf_autofix_drill repetition 1: Ran 47 tests in 125.50s FAILED.
  FAIL: test_goes_to_the_owner_and_no_ai_is_started (tests.test_ccf_autofix_drill.BadWorkflowStepDrillTests.test_goes_to_the_owner_and_no_ai_is_started)
  FAIL: test_06_bad_workflow_step (tests.test_ccf_autofix_drill.RealDrillTests.test_06_bad_workflow_step)
- tests.test_ccf_autofix_drill repetition 2: Ran 47 tests in 124.24s FAILED.
  FAIL: test_goes_to_the_owner_and_no_ai_is_started (tests.test_ccf_autofix_drill.BadWorkflowStepDrillTests.test_goes_to_the_owner_and_no_ai_is_started)
  FAIL: test_06_bad_workflow_step (tests.test_ccf_autofix_drill.RealDrillTests.test_06_bad_workflow_step)
- tests.test_ccf_autofix_drill repetition 3: Ran 47 tests in 126.04s FAILED.
  FAIL: test_goes_to_the_owner_and_no_ai_is_started (tests.test_ccf_autofix_drill.BadWorkflowStepDrillTests.test_goes_to_the_owner_and_no_ai_is_started)
  FAIL: test_06_bad_workflow_step (tests.test_ccf_autofix_drill.RealDrillTests.test_06_bad_workflow_step)
