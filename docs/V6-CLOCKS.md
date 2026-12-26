# Tests that fail by chance

631 quick test files with 8508 tests, each played 14 times: real clock twice, 8 clock times, 3 random orders, half speed. 129 files left out (slow).

| Test | When it differs | What it says |
|---|---|---|
| tests.test_cuj1_doctor_recipes.RunTests.test_disk_full_removes_only_own_old_temp_folders | before midnight in UTC, before midnight in India, month end, 28 February, 29 February, 31 December, new year in UTC, a minute change | ? ^ |
| tests.test_cxdb_sales.Sales.test_pagination_duplicates_private_ledger_and_count_only_public | month end, 28 February, 29 February, a minute change | AssertionError: '2026-11-26' not less than '2026-11-26' |
| tests.test_klb_variants.PlannerVariants.test_dated_planner_builds_sunday_and_monday_variants | 29 February | AssertionError: '2027-focus-planner-A4.pdf' not found in {'preview-3.png', '2028-focus-planner-Letter.pdf', 'LICENSE.txt', 'README.md', 'build-format.json', 'co |
| tests.test_klb_variants.UploadPackVariants.test_upload_pack_includes_variants | 29 February | AssertionError: '2027-focus-planner-A4.pdf' not found in {'2028-focus-planner-Letter.pdf', 'LICENSE.txt', 'README.md', 'START-HERE.txt', '2028-focus-planner-mon |
| tests.test_v1a_plugins.PluginLoaderTests.test_discover_plugins_broken_plugin_logged_once_and_skipped | twice in one process, order 2, order 3, half speed | AssertionError: 0 != 1 |
| tests.test_x25_newyear_planner.NewYearTests.test_actual_a4_letter_linked_pdf_pack_has_zero_visual_flags | 29 February | AssertionError: 73 != 72 |
| tests.test_x25_newyear_planner.NewYearTests.test_normal_draft_and_owner_approval_select_real_preset | 29 February | AssertionError: 'dated_pages range must be ordered and inside the planner calendar' is not None |

## What was wrong and what was done

- cxdb_sales: the sales of the test are from November 2026 but it asked the real calendar. It would have turned red by itself from the end of January 2027. It now has its own day.
- x25_newyear_planner: a real fault of the robot. A New Year planner spec is always checked against the year 2027, so from 1 December 2027 the "2028 New Year Planner" would be refused. Repair with test: docs/old/V6-HANDOFF-planner-year.patch.
- klb_variants, x25_newyear_planner: they count pages and file names of the 2027 planner, so they now ask for that year.
- cuj1_doctor_recipes: a new folder got its time from the disk and not from the test. It is set now.
- v1a_plugins: "told once" was remembered from the test before. It starts clean now.
- After the repair the same files were played again: only the 2028 case above is left until the patch is in.
