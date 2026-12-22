# X26 slow and flaky test evidence

Source snapshot: af8d6ecd7e7abae72447fc4ddb24eb71772648d4. Each module runs alone three times with its own temporary directory.
Before = observed full-suite chunk seconds; split class/method chunks are summed. Shared chunks are charged to each member, so these baseline costs are scheduling observations, not standalone measurements.
The table is updated after every completed repetition. Pending cells are not test results.

| Module | Before seconds | Run 1 | Run 2 | Run 3 | Outcome |
|---|---:|---|---|---|---|
| tests.test_cxw_product_integration | 363.60 | 356.74s; Ran 8 tests; OK | 356.05s; Ran 8 tests; OK | 356.56s; Ran 8 tests; OK | 3/3 pass |
| tests.test_cxac_visual_qa | 267.80 | 262.42s; Ran 5 tests; OK | 262.37s; Ran 5 tests; OK | 262.53s; Ran 5 tests; OK | 3/3 pass |
| tests.test_cce_robot_day | 248.05 | 242.27s; Ran 11 tests; OK | 254.63s; Ran 11 tests; OK | 275.92s; Ran 11 tests; OK | 3/3 pass |
| tests.test_p1_planner_quality | 188.23 | 155.54s; Ran 10 tests; OK | 154.89s; Ran 10 tests; OK | 154.35s; Ran 10 tests; OK | 3/3 pass |
| tests.test_och_niche_sweep | 155.17 | 127.93s; Ran 162 tests; OK | 126.81s; Ran 162 tests; OK | 126.73s; Ran 162 tests; OK | 3/3 pass |
| tests.test_ccf_autofix_drill | 148.87 | 125.50s; Ran 47 tests; FAILED | 124.24s; Ran 47 tests; FAILED | 126.04s; Ran 47 tests; FAILED | failed consistently |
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

## Investigation and correction

The two bad-workflow owner-routing tests failed consistently in all three repetitions; no random pass/fail variation was observed. The new classifier ran before the existing workflow/setup guard. The guard now runs first, preserving its established owner route without disabling any test or check.

Focused routing/doctor/failure/guard checks: Ran 47 tests in 17.724s OK. Full affected drill plus probe/guards: Ran 64 tests in 156.410s OK (skipped=7). History-report/guard checks: Ran 17 tests in 2.214s OK. A fresh ninety-repetition run is still required; no S DONE claim.
