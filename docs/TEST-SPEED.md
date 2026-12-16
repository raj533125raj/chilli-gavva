# Test speed (B12-U2)

Goal: local GitHub-like full phase at most 60% of the CC-BIG-12 start time. Result: **70.6%** (1826 s -> 1289 s wall);
the 60% goal was **not** reached. Remaining time is real image / PDF drawing inside product tests.

## Full suite (tools/run_tests_chunked.py --jobs 4)

| Run | Tests | Wall time |
|---|---|---|
| Before: Codex parity evidence (chunk-times.json, same Mac) | 10834 | 1826 s |
| After: commit 43bd627a snapshot | 10850 | 1289 s (shared the CPU with other test runs, so a little pessimistic) |

The after run had 2 failures in tests/test_lead_health_next_step (they fail the same way at 7dfa7e58, before the speed work;
fixed in PATH-H, which owns /health).

## What made it faster (commit 43bd627a)

- truth_check: PDF pages parsed once per file content (cache keyed by a hash of the bytes, never stale).
- truth_check: image texts read once per folder content + drawing functions (a patched drawer gets a fresh key).
- mockups.text_w: text widths cached per font and string.
- product_builder.truth_check_folder: commit before the owner notice, so the notice no longer waits 5 s on its own lock.

## Slowest 30 modules, sum of seconds with 4 jobs (before = 7dfa7e58, after = 43bd627a)

| Module | Before s | After s |
|---|---|---|
| test_big16_sell_day | 418 | 89 |
| test_cxw_product_integration | 379 | 326 |
| test_cce_robot_day | 245 | 218 |
| test_cxac_visual_qa | 184 | 178 |
| test_big15_throughput | 180 | 113 |
| test_och_niche_sweep | 166 | 130 |
| test_x25_live_rebuild | 163 | 67 |
| test_cod1_title_tournament | 161 | 86 |
| test_cxlc_channels | 128 | 89 |
| test_och_secret_sweep | 126 | 118 |
| test_ocg_all_commands_real_packs | 125 | 117 |
| test_cxz_samples | 122 | 100 |
| test_ccf_autofix_drill | 119 | 128 |
| test_cxap_buyers | 112 | 79 |
| test_cxhd_description | 109 | 42 |
| test_cxn_builder_listings | 106 | 77 |
| test_ccb1_theme_images | 105 | 86 |
| test_cxad_listings | 100 | 73 |
| test_cob1_bundles | 81 | 56 |
| test_ocf_owner_journey | 80 | 75 |
| test_sell_rehearsal | 78 | 22 |
| test_ccc_sell_proof | 75 | 54 |
| test_cca2 | 69 | 63 |
| test_ccb2_truth_promises | 65 | 55 |
| test_occ_sell_flow | 65 | 51 |
| test_cxlb_site | 60 | 33 |
| test_ccg5 | 56 | 45 |
| test_cxy | 54 | 54 |
| test_cxaa | 53 | 42 |
| test_cxld_video | 50 | 30 |
| **Total** | **3834** | **2696** (70%) |

## CI timeout

The test step limit in .github/workflows/agent.yml is 45 minutes. The full suite now needs about 22 minutes here
(about 30 minutes before), so no timeout change is needed and no TEST-TIMEOUT-PROPOSAL.patch was written.
