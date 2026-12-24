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

## Nineteen more editions (endless list, A4, calm look, with day pages)

| Edition | Own pages | Pages | Size | Build time |
|---|---|---|---|---|
| Nurse Shift Planner | 27 | 513 | 4.2 MB | 1.5 s |
| Teacher Grade Book Planner | 28 | 514 | 3.9 MB | 1.3 s |
| Garden Year Planner | 28 | 514 | 4.1 MB | 1.5 s |
| Pet Care Planner | 27 | 513 | 3.9 MB | 1.2 s |
| Fitness Planner | 28 | 514 | 4.0 MB | 1.5 s |
| Reading Year Planner | 27 | 513 | 4.1 MB | 1.2 s |
| Travel Planner | 28 | 514 | 4.0 MB | 1.3 s |
| Baby First Year Planner | 29 | 515 | 3.9 MB | 1.2 s |
| Home Renovation Planner | 27 | 513 | 4.0 MB | 1.4 s |
| Side Job Planner | 25 | 511 | 4.0 MB | 1.4 s |
| Cleaning Year Planner | 27 | 513 | 4.0 MB | 1.3 s |
| Music Practice Planner | 27 | 513 | 4.0 MB | 1.4 s |
| Language Learning Planner | 26 | 512 | 4.0 MB | 1.3 s |
| Exam Year Planner | 27 | 513 | 4.1 MB | 1.6 s |
| Church and Volunteer Planner | 25 | 511 | 3.9 MB | 1.3 s |
| Car and Bike Care Planner | 25 | 511 | 4.0 MB | 1.5 s |
| Moving House Planner | 25 | 511 | 4.1 MB | 1.5 s |
| Party and Event Planner | 25 | 511 | 4.0 MB | 1.5 s |
| Small Farm Planner | 27 | 513 | 4.1 MB | 1.4 s |

All nineteen: a rules-written draft, a built pack, the truth check and the sell check say ready (measured 24 December 2026).
Left out on purpose: "meal planner year", because food and recipes are off limits in this project (CLAUDE.md).
