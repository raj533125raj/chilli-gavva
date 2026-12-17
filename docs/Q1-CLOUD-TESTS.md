# Q1 — tests that need poppler (pdftoppm / pdftotext)

GitHub CI installs `poppler-utils` (see `.github/workflows/*.yml`), so all of these run in the cloud.
A Mac without poppler skips them or, worse, runs them on less input. This Mac now has poppler
(`/opt/homebrew/bin/pdftoppm`), so on 17 Dec every test below ran here too.

Why no pure-Python fallback: these tests check real page pictures (listing images, visual QA of every
page). A home-made PDF painter would draw something different from the real renderer, so a pass would
prove nothing. Instead each skip now says exactly what it needs, and the one silent gap is made visible.

List any time: `python tools/q1_cloud_tests.py --prefix test_p1_` (`--prefix test_` for every test file).

| Test | Kind | Needs poppler for |
|---|---|---|
| test_p1_january_products.py `test_new_year_2027_planner` | skip | listing pictures of a PDF pack are real pages from pdftoppm; the kit stage stops without them |
| test_p1_january_types.py `test_habit_tracker_end_to_end` | skip | same: 2027 habit tracker PDF listing pictures |
| test_p1_planner_quality.py `test_visual_qa_zero_flags` | skip | visual QA renders every page (pdftoppm) and reads its text (pdftotext) |
| test_p1_pack_stops.py `week_supply` (7-day buffer test) | silent | without poppler the PDF planner kinds are left out, so the 7-day test runs on sheets + Notion only |
| test_p1_pack_stops.py `test_week_supply_has_the_pdf_kinds` | skip | new: makes the silent gap above show up as a skip |

Lesson from Q1-0B: the silent gap hid 3 real bugs that only the cloud saw (the money check reading a teacher planner
title with the year as rupees, file names cut to "exam-and", and the Checker reading "pages for 2027" as a buyer
phrase). When a test needs poppler, prefer a visible skip with its reason over quietly using less input.

51 test files in the whole repo touch poppler gates (`python tools/q1_cloud_tests.py`); the ones outside
`test_p1_*` belong to other chats and are listed by the tool, not changed here.
