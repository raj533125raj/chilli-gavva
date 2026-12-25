# Doubles in the tests

**The same test played again in another file.** When a file imports a test class by its name, Python plays all its tests there once more.
The same happens when a class borrows only the setup of another one. Nothing new is checked the second time.

25 files: 371 → 125 tests played. Every test still runs in its own file; no check line was taken out.
One class keeps its second run, because it brings its own setup and so checks something new: `s1_d_pages TwentyFivePages`.
`tests/test_v6_only_own.py` turns red when a new file brings the first kind back.

| File | Tests played before | Now |
|---|---|---|
| b11_f_todo | 15 | 9 |
| cxan_doctor | 13 | 1 |
| cxar_button_timing | 12 | 4 |
| cxaz_stale_runs | 11 | 3 |
| cxdb_commands | 18 | 7 |
| cxeb_watchdog | 14 | 6 |
| cxec_version | 12 | 4 |
| cxed_automatic_start | 14 | 6 |
| cxed_pages_covers | 5 | 1 |
| cxfa_migration | 28 | 8 |
| cxre_duplicate | 26 | 4 |
| p2_e1_bundle_text | 9 | 4 |
| p2_h1_page_polish | 8 | 3 |
| p4d_memes | 20 | 10 |
| r1_e_owner_work | 11 | 4 |
| s1_fgh_site | 24 | 10 |
| t1_h_file_upgrade | 18 | 17 |
| u3_pinterest_start | 13 | 5 |
| x26_bio | 15 | 1 |
| x26_burden | 16 | 2 |
| x26_buyer_switch | 18 | 4 |
| x26_make_next | 17 | 3 |
| x26_rss_setup | 16 | 2 |
| x26_site_sharing | 6 | 3 |
| x26_verification | 12 | 4 |

**The same words in two tests** (25 groups, 43 tests). Nearly all look at another product or another shop picture, so they are no doubles. Not merged.
Two pairs are real doubles and may lose one of the two when their owner likes: in `llm_router` two names for "the second AI answers when the
first fails"; in `oc1_reportpdf` "six pages" twice, the second one with "empty database" in its name but the same database.
