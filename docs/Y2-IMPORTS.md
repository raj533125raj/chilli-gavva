# Seconds before a program does anything

What Python spends on loading, measured on the owner's Mac on 26 December 2026 (processor time, best of three, Python's own start of 0.01 s taken off).

**All 37 program starts of one robot run together: about 1.2 seconds.** Nothing here is worth a change.

- The first start after a fresh checkout is slower, because Python has to translate the files: telegram_inbox 0.2 instead of 0.06 seconds. For a whole run that is a few seconds at most.
- Not measured: GitHub's own machine.

| Program | Seconds | Files loaded | Starts per run |
|---|---|---|---|
| listed_site | 0.07 | 192 | 1 |
| tg_shorts | 0.06 | 171 | 1 |
| telegram_inbox | 0.06 | 152 | 1 |
| gumroad_autolist | 0.06 | 170 | 1 |
| product_builder | 0.05 | 161 | 1 |
| llm_router | 0.05 | 157 | 1 |
| tools.ci_test_plan | 0.04 | 142 | 1 |
| tools.auto_rollback | 0.04 | 133 | 2 |
| state_store | 0.04 | 130 | 3 |
| export_status | 0.04 | 134 | 1 |
| deploy_worker | 0.04 | 139 | 1 |
| cloud_runner | 0.04 | 135 | 1 |
| always_on | 0.04 | 118 | 2 |
| tools.run_tests_chunked | 0.03 | 112 | 1 |
| sanitize_state | 0.03 | 106 | 1 |
| backup_check | 0.03 | 106 | 1 |
| tools.test_lanes | 0.02 | 80 | 1 |
| tools.last_green | 0.02 | 98 | 3 |
| status_card | 0.02 | 88 | 1 |
| secret_guard | 0.02 | 88 | 3 |
| scripts.db_crypt | 0.02 | 89 | 5 |
| save_check | 0.02 | 85 | 1 |
| cycle_safety | 0.02 | 81 | 1 |
| content_export | 0.02 | 80 | 1 |
| scheduler | 0.01 | 50 | 1 |
