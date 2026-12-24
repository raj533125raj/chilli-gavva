# The 2027 year planner in numbers (measured 24 December 2026, on the owner's Mac)

| Edition | Paper | Look | Day pages | Pages | Links | Size | Build time |
|---|---|---|---|---|---|---|---|
| everyday | A4 | calm | yes | 512 | 10622 | 3.9 MB | 1.1 s |
| everyday | US Letter | calm | yes | 512 | 10624 | 3.9 MB | 1.0 s |
| everyday | A5 | calm | yes | 512 | 10622 | 3.9 MB | 0.9 s |
| everyday | Half Letter | calm | yes | 512 | 10624 | 3.8 MB | 1.0 s |
| everyday | A4 | bold | yes | 512 | 10622 | 3.9 MB | 1.0 s |
| everyday | A4 | ink | yes | 512 | 10622 | 3.8 MB | 0.9 s |
| everyday | A4 | ink | no | 147 | 3324 | 1.7 MB | 0.3 s |
| wedding | A4 | calm | yes | 508 | 10670 | 4.0 MB | 1.1 s |

Limits of the job: under 90 seconds, under 15 MB, no empty page, no cut text. All rows are inside.

How it is checked: tests/test_v1_planner_2027.py follows every link of three whole files, compares every month grid
with the calendar, and measures every word against the paper edge.
Own pages: everyday 26, student 26, teacher 26, freelancer 26, family 25, wedding 29, small shop 26, job search 26.
Two editions share at most half of their non-calendar pages (tested).

Not checked: real printer, real tablet app.

The page numbers include the seven "problem solver" pages added later (V1-I); words, size and time were measured before them.
