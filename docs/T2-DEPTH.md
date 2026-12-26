# T2 — How deep are our document, PDF and workspace packs?

Measured with doc_depth.py from the real product.zip of one test build per type (23 Dec). "Different pages" counts a page design once, without its dates and numbers.

## Before

| Type | Files | Pages | Different pages | Words | Resume layouts | Letters | Tables | Under the minimum |
|---|---|---|---|---|---|---|---|---|
| adhd_planner | 5 | 25 | 9 | 1439 | 0 | 0 | 0 | no |
| baby_tracker | 5 | 41 | 7 | 1889 | 0 | 0 | 0 | no |
| dated_planner | 6 | 15 | 4 | 1329 | 0 | 0 | 0 | no |
| digital_planner | 9 | 458 | 12 | 26265 | 0 | 0 | 0 | no |
| email_signature | 16 | 7 | 7 | 789 | 0 | 0 | 0 | no |
| event_planner | 4 | 14 | 13 | 2193 | 0 | 0 | 0 | no |
| fitness_planner | 5 | 24 | 13 | 968 | 0 | 0 | 0 | no |
| flashcards | 13 | 9 | 9 | 805 | 0 | 0 | 0 | no |
| habit_tracker | 5 | 5 | 5 | 658 | 0 | 0 | 0 | needs 24 different useful pages, has 5 |
| kids_chore_reward | 5 | 24 | 12 | 630 | 0 | 0 | 0 | no |
| notion | 6 | 5 | 5 | 834 | 0 | 0 | 2 | needs 8 workspace pages, has 2; needs 4 tables, has 2; needs 12 example rows in every table, has 5; needs 4 tables that point to each other, has 2 |
| planner | 4 | 3 | 3 | 127 | 0 | 0 | 0 | needs 24 different useful pages, has 3 |
| recipe_book | 5 | 8 | 8 | 736 | 0 | 0 | 0 | no |
| resume | 5 | 0 | 0 | 40 | 0 | 0 | 0 | needs 4 different resume layouts, has 0; needs 4 filled resume examples, has 0; needs 6 complete cover letters, has 0; needs 20 pages of help, has 0 |
| small_business_log | 5 | 35 | 8 | 898 | 0 | 0 | 0 | no |
| study_planner | 5 | 6 | 6 | 327 | 0 | 0 | 0 | needs 24 different useful pages, has 6 |
| teacher_planner | 5 | 49 | 10 | 2299 | 0 | 0 | 0 | no |
| wall_art | 19 | 3 | 3 | 73 | 0 | 0 | 0 | no |

## After (same measuring, 23 Dec, all 18 types "ready")

| Type | Files | Pages | Different pages | Words | Resume layouts | Letters | Tables | Under the minimum |
|---|---|---|---|---|---|---|---|---|
| adhd_planner | 5 | 25 | 9 | 1439 | 0 | 0 | 0 | no |
| baby_tracker | 5 | 41 | 7 | 1889 | 0 | 0 | 0 | no |
| dated_planner | 6 | 15 | 4 | 1329 | 0 | 0 | 0 | no |
| digital_planner | 9 | 458 | 12 | 26265 | 0 | 0 | 0 | no |
| email_signature | 16 | 7 | 7 | 789 | 0 | 0 | 0 | no |
| event_planner | 4 | 14 | 13 | 2193 | 0 | 0 | 0 | no |
| fitness_planner | 5 | 24 | 13 | 967 | 0 | 0 | 0 | no |
| flashcards | 13 | 9 | 9 | 805 | 0 | 0 | 0 | no |
| habit_tracker | 5 | 26 | 26 | 2112 | 0 | 0 | 0 | no |
| kids_chore_reward | 5 | 24 | 14 | 650 | 0 | 0 | 0 | no |
| notion | 6 | 17 | 17 | 4408 | 0 | 0 | 4 | no |
| planner | 6 | 33 | 32 | 2021 | 0 | 0 | 0 | no |
| recipe_book | 5 | 25 | 25 | 1664 | 0 | 0 | 0 | no |
| resume | 8 | 23 | 23 | 9717 | 5 | 6 | 0 | no |
| small_business_log | 5 | 35 | 8 | 898 | 0 | 0 | 0 | no |
| study_planner | 5 | 32 | 31 | 1742 | 0 | 0 | 0 | no |
| teacher_planner | 5 | 49 | 10 | 2299 | 0 | 0 | 0 | no |
| wall_art | 19 | 3 | 3 | 71 | 0 | 0 | 0 | no |

The fifth resume layout is the simple empty resume on top of the pack. The workspace pack has 8 pages and 12 example rows in each table.
Before | after pictures: docs/old/t2-pictures/.

## The minimum (data: doc_depth.MINIMUM)

- Resume kit: 4 complete layouts with a filled example each, 6 complete letters, 20 pages of help.
- Planner: 24 different useful pages.
- Workspace pack: 8 pages, 4 tables that point to each other, 12 example rows in each.

Types without a minimum here (cards, wall art, signatures, dated planners) are only measured.
