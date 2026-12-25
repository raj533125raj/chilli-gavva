# Test times before and after

Work (processor time) on the Mac, every file alone in its own process, five at a time. The same 818 test files each time.

| | Work in all | Products built |
|---|---|---|
| Before | 166 min | 1191 |
| Now on this branch | 121 min (27 % less) | 542 |
| With the eight patches for the lead's files as well | 98 min (41 % less) | 517 |

- Goal 40 % less: **only with the patches**, and only just. Six chats share this Mac, so the numbers move a little: test files nobody
  changed were about 2 % faster by themselves, and ccf_autofix_drill (247 to 83 s) got faster for a reason I did not find. Without both, the saving is about 38 %.
- Goal no file over 180 seconds on the clock: with the patches one file is over it (cxw_product_integration, 212 s); before the patches four are.
- `cce_robot_day` was not measured before with this method; the lead gave 490 s for it on his machine.
- During the "now" run the rule files changed for about 7 minutes and packs were built again; that number is a little too high.
- No file has fewer tests than before and no file has fewer check lines. (Later, after this run, 246 repeated plays of the same tests were taken out: `V6-DOUBLES.md`.)

Doubles that were taken out: the selling day with the timeout is not played a second time once it is proven the same (big16_sell_day, x26_buyer_switch);
the two short robot days run at the same time (cce_robot_day); nine repeated rebuilds of the same two recipes are copied, three stay real (x25_live_rebuild);
`/sell` is asked once per pack instead of once per check (och_niche_sweep).

Why it does not get faster this way any more: 545 packs are still built, 294 different recipes. The 251 repeats are nearly all the same recipe drawn in
another way on purpose (without pictures, with a changed clock, with a replaced checker) or tests of the builder itself. Sharing those would give a test the
wrong pack. Read in 12 files, one safe place was left. What is left to win is in the builder: the patches.

| Changed test file | Before (s) | Now (s) | With patches (s) | Check lines before | after |
|---|---|---|---|---|---|
| cxw_product_integration | 414 | 264 | 199 | 17 | 17 |
| cxac_visual_qa | 306 | 98 | 94 | 17 | 17 |
| x26_buyer_switch | 300 | 131 | 88 | 15 | 15 |
| big16_sell_day | 235 | 122 | 87 | 10 | 11 |
| big15_throughput | 209 | 186 | 126 | 18 | 18 |
| p1_pack_stops | 180 | 182 | 138 | 26 | 26 |
| och_niche_sweep | 180 | 182 | 129 | 37 | 37 |
| cxlc_channels | 157 | 80 | 69 | 30 | 31 |
| ccb1_theme_images | 140 | 130 | 117 | 61 | 61 |
| cxz_samples | 131 | 70 | 36 | 18 | 18 |
| cxap_buyers | 117 | 52 | 25 | 22 | 22 |
| cxad_listings | 108 | 63 | 41 | 25 | 25 |
| ccb2_truth_promises | 104 | 98 | 89 | 61 | 61 |
| x25_live_rebuild | 102 | 90 | 69 | 14 | 14 |
| cxn_builder_listings | 100 | 37 | 15 | 11 | 11 |
| ocf_owner_journey | 87 | 85 | 66 | 56 | 56 |
| cca2_money_sell_line | 85 | 83 | 74 | 24 | 24 |
| cxhd_description | 82 | 40 | 20 | 15 | 15 |
| q1_pack_variants | 72 | 51 | 37 | 36 | 36 |
| ccc_sell_proof | 68 | 63 | 53 | 49 | 49 |
| occ_sell_flow_e2e | 67 | 66 | 45 | 37 | 37 |
| x26_instagram | 59 | 25 | 12 | 26 | 26 |
| cva2_shared_design | 54 | 2 | 2 | 37 | 37 |
| cxgb_queue | 53 | 40 | 28 | 11 | 11 |
| ccg5_worksheets | 51 | 53 | 46 | 29 | 29 |
| ccb2_adhd_sell | 51 | 47 | 42 | 8 | 8 |
| t2_print_proof | 51 | 11 | 11 | 16 | 16 |
| x26_listing_information | 50 | 22 | 11 | 18 | 18 |
| x26_buyer_ready | 50 | 22 | 11 | 4 | 4 |
| cch2_pins | 48 | 47 | 46 | 69 | 69 |
| cxr_sell_formats | 44 | 44 | 36 | 9 | 9 |
| product_pipeline | 44 | 46 | 33 | 78 | 78 |
| product_builder | 42 | 48 | 38 | 90 | 90 |
| b12_truth_gate | 37 | 37 | 33 | 31 | 31 |
| cch3_carousel | 31 | 31 | 29 | 50 | 50 |
| cxcd_listing | 30 | 9 | 3 | 26 | 26 |
| cxt_handoff | 22 | 15 | 9 | 16 | 16 |
| t2_example_pages | 21 | 2 | 2 | 12 | 12 |
| atomic_saved_state | 20 | 2 | 3 | 9 | 9 |
| cva1_design_check | 19 | 14 | 12 | 50 | 50 |
| t3_d_shop_art | 18 | 19 | 18 | 41 | 41 |
| cch4_post_plan | 17 | 6 | 6 | 44 | 44 |
| mockups | 17 | 16 | 14 | 30 | 32 |
| x25_buyer_use | 15 | 0 | 1 | 10 | 10 |
| cvb1_premium_covers | 13 | 8 | 7 | 33 | 33 |
| t2_planner | 13 | 9 | 6 | 31 | 31 |
| cxx_selltest | 12 | 15 | 8 | 19 | 19 |
| cxbe_phone_day | 12 | 12 | 10 | 16 | 16 |
| cxfc_kits | 12 | 6 | 4 | 18 | 18 |
| cvc1_sell_previews | 10 | 5 | 5 | 33 | 33 |
| x25_newyear_planner | 10 | 7 | 6 | 16 | 16 |
| cvg1_pin_designs | 10 | 8 | 7 | 27 | 27 |
| cvd1_design_review | 7 | 5 | 4 | 44 | 44 |
| cve1_pack_upgrade | 6 | 2 | 1 | 30 | 30 |
| klb_variants | 6 | 6 | 4 | 20 | 20 |
| cca3_launch_plan | 2 | 1 | 1 | 195 | 195 |
| cxdb_sales | 1 | 0 | 0 | 27 | 27 |
| v1a_plugins | 0 | 0 | 0 | 93 | 93 |
| och_public_docs | 0 | 0 | 0 | 4 | 4 |
| cuj1_doctor_recipes | 0 | 0 | 0 | 22 | 22 |
| cce_robot_day | 0 | 225 | 207 | 25 | 25 |
| t2_january_packs | 0 | 22 | 19 | 14 | 14 |
