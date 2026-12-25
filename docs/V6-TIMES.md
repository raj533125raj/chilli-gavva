# Where the test time goes

Measured on the Mac, one file at a time: 818 test files, 12570 tests, 166 minutes of work in total.

- The 60 slowest files are 67 % of the work.
- Products built: 1191. Different recipes: 290. Built again without need: 901.
- Pictures saved: 29558. Programs started: 11007.
- "Work" is processor time. "Clock" also has the waiting for other programs on the same Mac.

| Test file | Work (s) | Clock (s) | Tests | Products | Pictures | Programs | Why |
|---|---|---|---|---|---|---|---|
| och_secret_sweep | 427 | 342 | 4 | 27 | 1550 | 316 | builds 27 products (440 s); makes marketing files 27 times (276 s); draws shop pictures 27 times (138 s); makes store kits 27 times (32 s) |
| ocg_all_commands_real_packs | 417 | 410 | 1 | 27 | 1550 | 316 | builds 27 products (677 s); makes marketing files 27 times (289 s); draws shop pictures 27 times (178 s); checks and packs 27 times (144 s) |
| cxw_product_integration | 414 | 480 | 8 | 27 | 1907 | 160 | builds 27 products (86 s); makes marketing files 27 times (235 s); starts 160 programs (most: pdftoppm) |
| cxac_visual_qa | 306 | 628 | 5 | 27 | 415 | 290 | builds 27 products (85 s); starts 290 programs (most: pdftoppm); one test takes 627 s: test_every_page_and_preview_of_every_registered_format_has_zero_flags |
| x26_buyer_switch | 300 | 345 | 18 | 26 | 623 | 219 | builds 26 products (89 s), 24 of them again; starts 219 programs (most: pdftoppm); one test takes 344 s: test_normal_timeout_and_rehearsal_keep_paid_and_free_listings |
| ccf_autofix_drill | 247 | 201 | 47 | 0 | 0 | 176 | starts 176 programs (most: git) |
| big16_sell_day | 235 | 284 | 2 | 24 | 484 | 182 | builds 24 products (83 s), 22 of them again; starts 182 programs (most: pdftoppm); one test takes 159 s: test_timeout_saved_day_with_real_schema_and_public_channel |
| big15_throughput | 209 | 228 | 1 | 31 | 584 | 237 | builds 31 products (59 s), 28 of them again; makes marketing files 3 times (23 s); draws shop pictures 31 times (29 s); starts 237 programs (most: pdftoppm) |
| p1_planner_quality | 191 | 239 | 10 | 0 | 4 | 12 | one test takes 227 s: test_visual_qa_zero_flags |
| p1_pack_stops | 180 | 210 | 9 | 29 | 440 | 63 | builds 29 products (92 s); draws shop pictures 38 times (44 s); starts 63 programs (most: pdftoppm); one test takes 203 s: test_seven_faked_days_buffer_never_empty |
| och_niche_sweep | 180 | 198 | 162 | 27 | 436 | 271 | builds 27 products (84 s); draws shop pictures 27 times (59 s); starts 271 programs (most: pdftoppm); 151 s in the shared start of a test group |
| cxlc_channels | 157 | 184 | 5 | 10 | 608 | 61 | builds 10 products (33 s), 8 of them again; makes marketing files 10 times (89 s); starts 61 programs (most: pdftoppm) |
| cod1_title_tournament | 149 | 270 | 5 | 30 | 281 | 135 | builds 30 products (211 s), 24 of them again; checks and packs 30 times (55 s); starts 135 programs (most: pdftoppm) |
| ccb1_theme_images | 140 | 145 | 160 | 38 | 502 | 327 | builds 38 products (103 s), 3 of them again; starts 327 programs (most: pdftoppm) |
| cxz_samples | 131 | 252 | 3 | 28 | 439 | 170 | builds 28 products (139 s), 1 of them again; checks and packs 28 times (42 s); starts 170 programs (most: pdftoppm); one test takes 240 s: test_all_nineteen_real_formats_have_gated_samples_with_only_sample_buyer_files |
| cxap_buyers | 117 | 181 | 3 | 30 | 329 | 170 | builds 30 products (124 s), 1 of them again; starts 170 programs (most: pdftoppm); one test takes 165 s: test_nineteen_actual_formats_private_fix_and_strict_evidence_rules |
| cxad_listings | 108 | 224 | 4 | 30 | 313 | 181 | builds 30 products (165 s), 3 of them again; starts 181 programs (most: pdftoppm); one test takes 205 s: test_nineteen_real_buyer_archives_have_two_keyword_titles_and_exact_file_lists |
| ccb2_truth_promises | 104 | 154 | 36 | 38 | 340 | 210 | builds 38 products (151 s), 1 of them again; starts 210 programs (most: pdftoppm); one test takes 105 s: test_added_lines_never_carry_money |
| x25_live_rebuild | 102 | 108 | 3 | 19 | 226 | 0 | builds 19 products (66 s), 16 of them again; draws shop pictures 16 times (19 s); one test takes 92 s: test_twelve_real_like_packs_daily_cap_listing_facts_and_files_flow |
| cxn_builder_listings | 100 | 152 | 3 | 27 | 274 | 160 | builds 27 products (112 s); checks and packs 27 times (33 s); starts 160 programs (most: pdftoppm); one test takes 152 s: test_every_real_format_has_complete_listing_and_three_previews |
| ocd_plugins_fuzz | 99 | 108 | 20 | 0 | 0 | 0 | 20 tests, nothing heavy stands out |
| cob1_bundles | 94 | 95 | 7 | 12 | 191 | 92 | builds 12 products (38 s), 9 of them again; starts 92 programs (most: pdftoppm) |
| ocf_owner_journey | 87 | 90 | 7 | 6 | 356 | 68 | builds 6 products (18 s), 2 of them again; makes marketing files 6 times (51 s); draws shop pictures 6 times (10 s); starts 68 programs (most: pdftoppm) |
| cca2_money_sell_line | 85 | 256 | 6 | 8 | 364 | 64 | builds 8 products (161 s), 4 of them again; makes marketing files 8 times (66 s); starts 64 programs (most: pdftoppm); one test takes 149 s: test_free_sample |
| cxhd_description | 82 | 95 | 3 | 13 | 126 | 65 | builds 13 products (53 s), 7 of them again; checks and packs 13 times (18 s); starts 65 programs (most: pdftoppm); one test takes 85 s: test_twelve_real_buyer_packs_have_exact_contents_three_steps_and_faq |
| s1_e_pages | 72 | 89 | 4 | 12 | 184 | 48 | builds 12 products (56 s), 9 of them again; checks and packs 12 times (13 s); starts 48 programs (most: pdftoppm) |
| q1_pack_variants | 72 | 81 | 8 | 10 | 130 | 22 | builds 10 products (39 s), 4 of them again; draws shop pictures 10 times (13 s); starts 22 programs (most: pdftoppm); one test takes 35 s: test_sheet_variants_built_after_owner_approval |
| ccc_sell_proof | 68 | 72 | 18 | 11 | 292 | 62 | builds 11 products (30 s), 4 of them again; makes marketing files 4 times (29 s); checks and packs 10 times (7 s); starts 62 programs (most: pdftoppm) |
| cnc2_listing_kit | 68 | 71 | 4 | 3 | 1329 | 34 | builds 3 products (8 s); makes marketing files 3 times (22 s); starts 34 programs (most: node); 71 s in the shared start of a test group |
| cxlb_site | 67 | 70 | 8 | 9 | 212 | 44 | builds 9 products (27 s), 6 of them again; makes marketing files 2 times (15 s); checks and packs 9 times (7 s); starts 44 programs (most: pdftoppm) |
| occ_sell_flow_e2e | 67 | 70 | 84 | 12 | 196 | 117 | builds 12 products (30 s); draws shop pictures 12 times (23 s); starts 117 programs (most: pdftoppm); 55 s in the shared start of a test group |
| ocd_plugins_e2e | 66 | 97 | 455 | 0 | 8 | 6 | 455 tests, nothing heavy stands out |
| cxy_selltest_posts | 63 | 64 | 2 | 0 | 384 | 0 | one test takes 33 s: test_missing_link_becomes_action_and_loader_sends_no_pin_for_it |
| t1_b_deep_sheets | 63 | 78 | 15 | 21 | 0 | 0 | builds 21 products (48 s); one test takes 67 s: test_every_proven_draft_is_deep_keeps_its_names_and_has_no_error |
| p2_h1_page_polish | 62 | 63 | 8 | 0 | 100 | 0 | 8 tests, nothing heavy stands out |
| cxlg_rehearsal | 60 | 69 | 5 | 2 | 904 | 30 | builds 2 products (6 s); makes marketing files 2 times (15 s); starts 30 programs (most: node); 69 s in the shared start of a test group |
| q3_site_live | 60 | 75 | 6 | 12 | 152 | 62 | builds 12 products (47 s), 10 of them again; checks and packs 12 times (11 s); starts 62 programs (most: pdftoppm) |
| cxld_video | 60 | 62 | 8 | 8 | 281 | 48 | builds 8 products (25 s), 6 of them again; makes marketing files 2 times (15 s); checks and packs 8 times (6 s); starts 48 programs (most: pdftoppm) |
| x26_instagram | 59 | 59 | 4 | 15 | 184 | 42 | builds 15 products (41 s), 9 of them again; checks and packs 15 times (15 s); starts 42 programs (most: pdftoppm); one test takes 50 s: test_twelve_real_upload_packs_make_approved_source_drafts |
| sell_rehearsal | 58 | 66 | 1 | 2 | 139 | 57 | builds 2 products (7 s); starts 57 programs (most: pdftoppm); one test takes 66 s: test_real_files_apis_and_committed_encrypted_restore |
| cxai_site | 57 | 63 | 10 | 10 | 205 | 121 | builds 10 products (18 s), 9 of them again; builds the website 9 times (13 s); draws shop pictures 10 times (9 s); starts 121 programs (most: pdftoppm) |
| q2_c1_title_round2 | 56 | 76 | 5 | 0 | 0 | 0 | 5 tests, nothing heavy stands out |
| cuf_bundles | 55 | 67 | 5 | 10 | 109 | 65 | builds 10 products (46 s), 8 of them again; checks and packs 10 times (7 s); starts 65 programs (most: pdftoppm) |
| cva2_shared_design | 54 | 80 | 13 | 0 | 12 | 0 | one test takes 78 s: test_compressed_page_ending_in_return_byte_is_read |
| p2_e1_bundle_text | 53 | 53 | 9 | 0 | 0 | 0 | 9 tests, nothing heavy stands out |
| cxgb_queue | 53 | 132 | 1 | 10 | 130 | 72 | builds 10 products (19 s), 9 of them again; starts 72 programs (most: pdftoppm); one test takes 131 s: test_ten_real_builds_rejected_drafts_do_not_block_58_row_backlog |
| s1_rules | 51 | 60 | 1 | 0 | 0 | 0 | one test takes 60 s: test_rules_hold_in_every_random_order |
| ccg5_worksheets | 51 | 67 | 7 | 4 | 262 | 28 | builds 4 products (12 s); makes marketing files 4 times (43 s); starts 28 programs (most: pdftoppm); one test takes 64 s: test_truth_check_and_sell_proof_stay_sellable |
| s1_fgh_site | 51 | 59 | 24 | 6 | 82 | 20 | builds 6 products (17 s), 5 of them again; checks and packs 6 times (6 s); starts 20 programs (most: node) |
| x26_site_sharing | 51 | 51 | 6 | 12 | 180 | 62 | builds 12 products (31 s), 10 of them again; checks and packs 12 times (7 s); starts 62 programs (most: pdftoppm) |
| ccb2_adhd_sell | 51 | 54 | 3 | 3 | 228 | 33 | builds 3 products (8 s); makes marketing files 6 times (32 s); starts 33 programs (most: pdftoppm); 37 s in the shared start of a test group |
| t2_print_proof | 51 | 67 | 5 | 18 | 188 | 118 | builds 18 products (54 s); starts 118 programs (most: pdftoppm); one test takes 56 s: test_every_type_prints_well |
| x26_listing_information | 50 | 50 | 4 | 12 | 96 | 42 | builds 12 products (36 s), 6 of them again; checks and packs 12 times (12 s); starts 42 programs (most: pdftoppm); one test takes 49 s: test_twelve_built_packs_have_exact_files_counts_formats_and_faq |
| x26_buyer_ready | 50 | 50 | 2 | 12 | 96 | 42 | builds 12 products (35 s), 6 of them again; checks and packs 12 times (12 s); starts 42 programs (most: pdftoppm); one test takes 50 s: test_all_twelve_actual_upload_packs |
| cch2_pins | 48 | 52 | 20 | 1 | 283 | 7 | builds 1 products (2 s); makes marketing files 11 times (40 s) |
| p4_upload_ready | 48 | 48 | 12 | 38 | 0 | 70 | builds 38 products (33 s), 4 of them again; starts 70 programs (most: pdftoppm); one test takes 21 s: test_all_ten_specs_use_production_builder_and_real_export_gates |
| cxaa_clock_safety | 47 | 49 | 15 | 3 | 246 | 42 | builds 3 products (6 s), 2 of them again; makes marketing files 3 times (23 s); starts 42 programs (most: pdftoppm) |
| cna1_factory | 46 | 57 | 12 | 9 | 122 | 28 | builds 9 products (30 s), 1 of them again; draws shop pictures 8 times (11 s); starts 28 programs (most: pdftoppm); one test takes 53 s: test_ai_down_day_builds_at_least_four_and_stuck_item_goes_last |
| kla_trust_pages | 46 | 65 | 5 | 10 | 108 | 55 | builds 10 products (43 s), 8 of them again; checks and packs 10 times (10 s); starts 55 programs (most: pdftoppm) |
| x26_month_replay | 46 | 46 | 1 | 0 | 0 | 0 | one test takes 46 s: test_thirty_days_normal_ai_down_save_failure_red_sunday_and_quiet |

## Red while measuring

- test_p1_pack_stops: test_seven_faked_days_buffer_never_empty (tests.test_p1_pack_stops.SevenDays.test_seven_faked_days_buffer_never_empty)
- test_ccb2_truth_promises: test_resume_job_tracker_tabs (tests.test_ccb2_truth_promises.SheetTests.test_resume_job_tracker_tabs)
- test_x25_live_rebuild: test_twelve_real_like_packs_daily_cap_listing_facts_and_files_flow (tests.test_x25_live_rebuild.LiveRebuildTests.test_twelve_real_like_packs_daily_cap_listing_facts_and_files_flow)
- test_product_builder: test_resume_docx_and_tracker (tests.test_product_builder.FileTypeTests.test_resume_docx_and_tracker)
- test_t1_k_january: test_checker_and_council_pass_every_buyer_angle (tests.test_t1_k_january.January.test_checker_and_council_pass_every_buyer_angle) [2027 Paycheck Budget]
- test_mockups: test_shown_pages_are_real_pages_of_this_product (tests.test_mockups.ImageTests.test_shown_pages_are_real_pages_of_this_product)
- test_cca3_launch_plan: test_through_process_updates_owner_only (tests.test_cca3_launch_plan.ReachabilityTests.test_through_process_updates_owner_only)
- test_core: test_verify_proposal (tests.test_core.ImproverTests.test_verify_proposal)
- test_b11_i_owner_words: test_static_scan_of_owned_files (tests.test_b11_i_owner_words.Checker.test_static_scan_of_owned_files)
- test_p4i_owner_tenglish: test_owned_sources_have_no_english_only_owner_line (tests.test_p4i_owner_tenglish.Static.test_owned_sources_have_no_english_only_owner_line)
- test_cce1_day_sim: test_sandbox_never_holds_state_secrets_or_tests (tests.test_cce1_day_sim.SandboxTests.test_sandbox_never_holds_state_secrets_or_tests)
- test_coder: test_patch_that_does_not_apply_rejected (tests.test_coder.ProposeTests.test_patch_that_does_not_apply_rejected)
- test_och_public_docs: test_docs_repo_file_references_exist (tests.test_och_public_docs.OchPublicDocsTests.test_docs_repo_file_references_exist)
- test_cxga_state_paths: test_pointer_and_parts_never_reach_scan_file (tests.test_cxga_state_paths.PrivatePaths.test_pointer_and_parts_never_reach_scan_file)
- test_cce_robot_day: setUpClass (tests.test_cce_robot_day.ShortBadDayTests), setUpClass (tests.test_cce_robot_day.ShortRobotDayTests)
- test_t2_january_packs: test_goals_2027 (tests.test_t2_january_packs.January.test_goals_2027), test_home (tests.test_t2_january_packs.January.test_home), test_meeting (tests.test_t2_january_packs.January.test_meeting), test_semester (tests.test_t2_january_packs.January.test_semester)
- test_cxga0_state_isolation: test_fallback_file_walk_excludes_every_post_save_file (tests.test_cxga0_state_isolation.StateIsolation.test_fallback_file_walk_excludes_every_post_save_file)
