# Modules the robot does not reach (list only, nothing was removed)

Looked at on 25 December 2026: 606 Python files outside the tests. Starting points: every file named in a workflow, script or
settings file, every `tg_*.py` and every `builder_*.py` (they are found by their name). From there every module name that a file
mentions anywhere counts as "used". So this list is careful: a file stands here only when no reachable file even names it.

| File | Lines | Last change | What it is | Suggestion |
|---|---|---|---|---|
| example_pages.py | 67 | 23 Dec | Picks the pages of a pack that show a buyer the most | **Connect it**: the preview pictures still show "Contents" and "Start here" |
| listing_live_check.py | 61 | 16 Dec | Runs the truth gate over the text of every live listing | Connect it, or leave it to `live_check` |
| owner_lines_check.py | 107 | 16 Dec | Checks owner lines for spoken Tenglish; 6 test files use it | Keep (it is a test helper) |
| slow_tests.py | 309 | 8 Nov | Older list of slow tests | `tools/test_times.py` does more; can go |
| approvals_ledger.py | 235 | 6 Nov | Reads the approvals, started by hand | Owner tool; keep if used |
| pack_report.py | 138 | 12 Nov | Report of the packs, named in two Tenglish guides | Keep, the guides name it |
| pack_timing.py | 94 | 17 Dec | One measurement of pack speed | Can go |
| festival_calendar.py + seasonal_ideas.py | 1,104 | 12 Nov | Season ideas, started by hand | Can go, or connect to the ideas list |
| publish_schedule.py | 53 | 22 Oct | Old plan for publishing | Can go |
| log_validation.py, run_engine.py | 89 | 12 Oct | From the first weeks | Can go |
| scripts/check_upload_packs.py, scripts/make_office_fixture.py | 648 | Nov | Started by hand | Keep if used |
| archive/ (2 files) | 381 | 12 Oct | Already put away | Can go |

- 27 files in `tools/` are started by hand or by a test only; that is what they are for.
- Before removing one: its own test has to go with it, and one full test run has to pass.
- Limit: a name put together from pieces at run time is not seen.
