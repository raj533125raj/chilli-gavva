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
| tests.test_ocg_all_commands_real_packs | 143.75 | 122.31s; Ran 1 tests; OK | 118.66s; Ran 1 tests; OK | 116.97s; Ran 1 tests; OK | 3/3 pass |
| tests.test_och_secret_sweep | 143.75 | 118.07s; Ran 4 tests; OK | 118.04s; Ran 4 tests; OK | 118.05s; Ran 4 tests; OK | 3/3 pass |
| tests.test_x26_buyer_switch | 125.01 | 121.40s; Ran 18 tests; OK | 121.14s; Ran 18 tests; OK | 118.01s; Ran 18 tests; OK | 3/3 pass |
| tests.test_big15_throughput | 124.79 | 102.57s; Ran 1 tests; OK | 103.33s; Ran 1 tests; OK | 105.00s; Ran 1 tests; OK | 3/3 pass |
| tests.test_ccb1_theme_images | 100.93 | 84.80s; Ran 160 tests; OK | 82.42s; Ran 160 tests; OK | 82.05s; Ran 160 tests; OK | 3/3 pass |
| tests.test_p1_pack_stops | 100.74 | 83.16s; Ran 9 tests; OK | 83.08s; Ran 9 tests; OK | 83.00s; Ran 9 tests; OK | 3/3 pass |
| tests.test_cxlc_channels | 97.55 | 79.25s; Ran 5 tests; OK | 79.40s; Ran 5 tests; OK | 79.51s; Ran 5 tests; OK | 3/3 pass |
| tests.test_big16_sell_day | 97.00 | 75.47s; Ran 2 tests; OK | 76.62s; Ran 2 tests; OK | 97.99s; Ran 2 tests; OK | 3/3 pass |
| tests.test_cxz_samples | 87.00 | 87.74s; Ran 3 tests; OK | 89.31s; Ran 3 tests; OK | 90.19s; Ran 3 tests; OK | 3/3 pass |
| tests.test_cod1_title_tournament | 84.78 | 87.05s; Ran 5 tests; OK | 87.31s; Ran 5 tests; OK | 87.71s; Ran 5 tests; OK | 3/3 pass |
| tests.test_ocf_owner_journey | 83.19 | 84.79s; Ran 7 tests; OK | 83.06s; Ran 7 tests; OK | 82.81s; Ran 7 tests; OK | 3/3 pass |
| tests.test_cxap_buyers | 82.72 | 81.74s; Ran 3 tests; OK | 81.72s; Ran 3 tests; OK | 81.63s; Ran 3 tests; OK | 3/3 pass |
| tests.test_x25_live_rebuild | 75.94 | 74.81s; Ran 3 tests; OK | 75.02s; Ran 3 tests; OK | 74.97s; Ran 3 tests; OK | 3/3 pass |
| tests.test_cxad_listings | 75.12 | 74.34s; Ran 4 tests; OK | 74.40s; Ran 4 tests; OK | 74.31s; Ran 4 tests; OK | 3/3 pass |
| tests.test_cxn_builder_listings | 72.14 | 70.98s; Ran 3 tests; OK | 70.85s; Ran 3 tests; OK | 70.96s; Ran 3 tests; OK | 3/3 pass |
| tests.test_cca2_money_sell_line | 67.92 | 66.00s; Ran 6 tests; OK | 65.98s; Ran 6 tests; OK | 65.98s; Ran 6 tests; OK | 3/3 pass |
| tests.test_ccb2_truth_promises | 65.26 | 63.91s; Ran 36 tests; OK | 63.72s; Ran 36 tests; OK | 63.75s; Ran 36 tests; OK | 3/3 pass |
| tests.test_cob1_bundles | 64.27 | 65.39s; Ran 7 tests; OK | 65.41s; Ran 7 tests; OK | 65.41s; Ran 7 tests; OK | 3/3 pass |
| tests.test_cxy_selltest_posts | 62.80 | 61.88s; Ran 2 tests; OK | 61.93s; Ran 2 tests; OK | 61.91s; Ran 2 tests; OK | 3/3 pass |
| tests.test_occ_sell_flow_e2e | 59.35 | 58.80s; Ran 84 tests; OK | 58.81s; Ran 84 tests; OK | 58.84s; Ran 84 tests; OK | 3/3 pass |
| tests.test_ccc_sell_proof | 56.13 | 55.23s; Ran 18 tests; OK | 55.22s; Ran 18 tests; OK | 55.15s; Ran 18 tests; OK | 3/3 pass |
| tests.test_cva2_shared_design | 50.60 | 51.54s; Ran 13 tests; OK | 51.75s; Ran 13 tests; OK | 51.59s; Ran 13 tests; OK | 3/3 pass |
| tests.test_ccb2_adhd_sell | 49.31 | 48.00s; Ran 3 tests; OK | 48.01s; Ran 3 tests; OK | 48.78s; Ran 3 tests; OK | 3/3 pass |
| tests.test_ccg5_worksheets | 48.58 | 48.75s; Ran 7 tests; OK | 48.86s; Ran 7 tests; OK | 48.88s; Ran 7 tests; OK | 3/3 pass |

Completed repetitions: 90/90. No test is removed or weakened.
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

## Completed result

All thirty selected modules passed all three sequential repetitions on corrected runtime 19984529. No random pass/fail variation was observed in these ninety runs. The original stable workflow-routing regression and its fix are preserved above.
