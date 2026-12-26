# The heavy test files, before and after (Y2-B, 26 December 2026)

Measured with `tools/test_times.py`, each file alone in its own program, seconds of processor work. The Mac was busy with
other work both times (three files side by side, low priority). A second look at 24 files at normal priority gave
0.81 of these seconds; part of that difference comes from practice packs that were already finished. So read the
numbers as "at most", and compare them only with each other.

| | Before | After |
|---|---|---|
| All test files together | 135 min | 109 min |
| Heaviest single file | 386 s | 113 s |
| Files over 60 s | 27 | 14 |
| Test files | 889 | 919 |
| Tests | 12812 | 12850 |

**The goal of 75 minutes is not reached.**

Measured once more the same evening, after the first cuts of the endless list: **106 minutes**, 11 files over 60 s (of 939 files, 12,855 tests). The
files nobody had touched took the same time as before (289 files, 5,263 and 5,274 s), so the two rounds can be compared. The table below is from the
first round. `Y2-HANDOFF-depth.patch` takes about 4 more minutes away. What is left is mostly real work: whole robot days, real products, real pictures.

## The 26 heaviest files

"Files" = over how many files the same tests are shared now. "Heaviest part" is what one lane of a test machine has to wait for.

| File | Before, s | Tests | Heaviest part, s | Files | All parts, s | Tests |
|---|---|---|---|---|---|---|
| test_t1_b_deep_sheets | 386 | 15 | 64 | 6 | 333 | 20 |
| test_ocg_all_commands_real_packs | 371 | 1 | 109 | 1 | 109 | 1 |
| test_cce_robot_day | 263 | 11 | 113 | 2 | 222 | 12 |
| test_ccf_autofix_drill | 217 | 47 | 113 | 2 | 196 | 50 |
| test_cxac_visual_qa | 186 | 5 | 58 | 2 | 81 | 6 |
| test_x26_buyer_switch | 151 | 4 | 39 | 2 | 78 | 5 |
| test_och_niche_sweep | 150 | 168 | 69 | 3 | 131 | 168 |
| test_p1_pack_stops | 133 | 9 | 62 | 3 | 121 | 11 |
| test_ccb1_theme_images | 122 | 165 | 69 | 3 | 114 | 165 |
| test_s1_fgh_site | 108 | 10 | 25 | 1 | 25 | 10 |
| test_cxlc_channels | 107 | 5 | 43 | 2 | 67 | 5 |
| test_t4_i_finish | 105 | 8 | 40 | 2 | 54 | 8 |
| test_big15_throughput | 104 | 1 | 81 | 1 | 81 | 1 |
| test_cxlg_rehearsal | 103 | 5 | 46 | 1 | 46 | 5 |
| test_ocd_plugins_fuzz | 99 | 20 | 44 | 2 | 85 | 20 |
| test_ccb2_truth_promises | 92 | 36 | 46 | 3 | 99 | 40 |
| test_u3_links_kit | 87 | 9 | 42 | 1 | 42 | 9 |
| test_cxw_product_integration | 87 | 8 | 47 | 7 | 262 | 11 |
| test_p1_planner_quality | 79 | 10 | 42 | 2 | 73 | 11 |
| test_cnc2_listing_kit | 79 | 4 | 48 | 1 | 48 | 4 |
| test_x25_live_rebuild | 70 | 3 | 50 | 1 | 50 | 3 |
| test_cxai_site | 69 | 10 | 31 | 1 | 31 | 10 |
| test_ocf_owner_journey | 68 | 7 | 63 | 1 | 63 | 5 |
| test_ocd_plugins_e2e | 67 | 473 | 59 | 1 | 59 | 473 |
| test_cxlb_site | 67 | 8 | 32 | 1 | 32 | 8 |
| test_big16_sell_day | 64 | 3 | 79 | 1 | 79 | 3 |

`test_cxw_product_integration` looks heavier in total because its packs were already finished in the first measurement
and had to be made in the second (with finished packs the seven files take 76 s together, before 87 s).

Fewer tests than before in a line means: a long loop test was cut by kind, or two tests that walked
the same way were joined with all their questions. `tests/test_y2_shared_out.py` proves that no kind is missing.

## Still over 60 seconds

- test_cce_robot_day: 113 s
- test_y2_autofix_drill_2: 113 s
- test_ocg_all_commands_real_packs: 109 s
- test_y2_robot_bad_day: 108 s
- test_ccf_autofix_drill: 84 s
- test_big15_throughput: 81 s
- test_big16_sell_day: 79 s
- test_och_niche_sweep: 69 s
- test_ccb1_theme_images: 69 s
- test_y2_t1_b_deep_sheets_5: 64 s
- test_ocf_owner_journey: 63 s
- test_cca2_money_sell_line: 62 s
- test_p1_pack_stops: 62 s
- test_t1_b_deep_sheets: 62 s

Three hand-over patches make some of them shorter as soon as their owners take them: docs/Y2-HANDOFF-guard.patch (robot days),
docs/Y2-HANDOFF-menu.patch (all commands) and docs/Y2-HANDOFF-pack.patch.

After that measurement (26 December 2026, computing time, other files ran beside them, before → after): test_ocd_plugins_e2e 56 → 22 s, test_cxg_reply_style 33 → 14 s, test_ocg_all_commands_real_packs 80 → 64 s,
test_och_secret_sweep 81 → 64 s. They played the same "/selfcheck" (a program of 6 to 8 seconds) up to six times; now once per file. That is about 1.4 minutes less; all files together were not measured again.

Later the same day: test_cc1_telegram_e2e 33 → 17 s (the same self check once), 23 site test files together 336 → 243 s and 44 files with ready packs together 636 → 596 s (every different
page text is checked once for private data and amounts instead of again at every build; a refused page is refused every time). Both steps of this day together: about 4 minutes less.
Calculated from that, all tests need about 102 minutes instead of 105.7; all files together were not measured again. The first two numbers compare two different runs, the last one two runs after each other.
