# Modules the robot does not reach

Taken out on 26 December 2026 with their tests (Y2-F-1): slow_tests, festival_calendar, seasonal_ideas, publish_schedule, run_engine, archive/.
They stay in the git history.

Looked at on 25 December 2026: 606 Python files outside the tests. Starting points: every file named in a workflow, script or
settings file, every `tg_*.py` and every `builder_*.py` (they are found by their name). From there every module name that a file
mentions anywhere counts as "used". So this list is careful: a file stands here only when no reachable file even names it.

| File | Lines | Last change | What it is | Suggestion |
|---|---|---|---|---|
| example_pages.py | 67 | 23 Dec | Picks the pages of a pack that show a buyer the most | **Connected by** docs/Y2-HANDOFF-pages.patch (for the lead) |
| listing_live_check.py | 61 | 16 Dec | Runs the truth gate over the text of every live listing | Leave it: listing_repairs asks the same truth gate for every live listing already; two tests use this file |
| owner_lines_check.py | 107 | 16 Dec | Checks owner lines for spoken Tenglish; 6 test files use it | Keep (it is a test helper) |
| approvals_ledger.py | 235 | 6 Nov | Reads the approvals, started by hand | Owner tool; keep if used |
| pack_report.py | 138 | 12 Nov | Report of the packs, named in two Tenglish guides | Keep, the guides name it |
| pack_timing.py | 94 | 17 Dec | One measurement of pack speed | Keep: tests/test_q1_pack_speed.py counts with it that every page is drawn once |
| log_validation.py | 75 | 12 Oct | From the first weeks | Keep: the dashboard page (web/index.html) names it |
| scripts/check_upload_packs.py, scripts/make_office_fixture.py | 648 | Nov | Started by hand | Keep if used |

- 27 files in `tools/` are started by hand or by a test only; that is what they are for.
- Before removing one: its own test has to go with it, and one full test run has to pass.
- Limit: a name put together from pieces at run time is not seen.
