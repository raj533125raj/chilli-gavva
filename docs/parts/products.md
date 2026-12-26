# Products

Turns an approved draft into real files: planners, workbooks, books, pictures.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 146 | 49,235 | 281 | 33 | 12 |

## When it works in a run

- Step 35, Build product files from approved drafts: `product_builder.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `product_builder.py` | 3,358 | 70 | 146 | Product Builder agent |
| `mockups.py` | 744 | 48 | 65 | listing images made from the REAL product files (free tools only) |
| `pdf_design.py` | 1,503 | 40 | 33 | printable planner pages in the owner-approved design (mockups of 2026-10-16) |
| `design_review.py` | 513 | 27 | 11 | the owner sees new designs FIRST; nothing changes on Gumroad until Approve |
| `india_kit.py` | 1,223 | 27 | 7 | the engine of the Indian workbooks |
| `pdf_themes.py` | 1,005 | 26 | 5 | Premium PDF Planner Design System |
| `india_books.py` | 608 | 25 | 6 | what is inside the Indian workbooks |
| `india_packs.py` | 173 | 22 | 3 | the Indian workbooks as packs for the shop (plug point of proven_specs_p1), and the builder that makes their files |
| `planner_pages.py` | 178 | 14 | 1 | the page library of the deep planners (T2-E) |
| `sheet_check.py` | 746 | 14 | 17 | Read-only XLSX truth checks, using a bounded stdlib formula interpreter |
| `planner_kinds.py` | 300 | 12 | 1 | more pages and an ink-saving copy for the packs with their own builder (V1-G) |
| `format_registry.py` | 330 | 11 | 26 | Discovers and registers product format builders |

## What the owner can type

`/eventplanner` `/wallart`

## What it remembers

| Table | Made in |
|---|---|
| `bundle_builds` | `product_builder.py` |
| `dated_rebuild_queue` | `year_fresh.py` |
| `design_reviews` | `design_review.py` |
| `design_scores` | `design_check.py` |
| `pack_upgrades` | `pack_upgrade.py` |
| `product_builds` | `product_builder.py` |
| `q1_cover_style` | `cover_styles.py` |
| `seasonal_drafts` | `seasonal_queue.py` |
| `sheet_audits` | `sheet_check.py` |
| `spec_revisions` | `product_builder.py` |
| `truth_checks` | `product_builder.py` |
| `year_planner_drafts` | `planner_2027_shop.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `cover_sheet.py`, 502 lines
- `ebook_covers_two.py`, 229 lines
- `es_sheets.py`, 183 lines
- `india_art.py`, 182 lines
- `india_books_two.py`, 542 lines
- `india_film.py`, 144 lines
- `india_more_bakery.py`, 112 lines
- `india_more_bookshop.py`, 85 lines
- `india_more_cable.py`, 84 lines
- `india_more_dance.py`, 103 lines
- `india_more_daycare.py`, 82 lines
- `india_more_driving.py`, 107 lines
- `india_more_flower.py`, 113 lines
- `india_more_gym.py`, 98 lines
- `india_more_library.py`, 91 lines
- `india_more_medical.py`, 101 lines
- `india_more_mobile.py`, 105 lines
- `india_more_ngo.py`, 93 lines
- `india_more_photocopy.py`, 113 lines
- `india_more_pickle.py`, 87 lines
- `india_more_sports.py`, 101 lines
- `india_more_travel.py`, 105 lines
- `india_more_vegetable.py`, 76 lines
- `india_more_village.py`, 87 lines
- `india_words.py`, 52 lines
- `planner_2027_groups.py`, 222 lines
- `planner_2027_life.py`, 235 lines
- `planner_2027_more.py`, 295 lines
- `planner_2027_skills.py`, 189 lines
- `proven_specs_q1.py`, 53 lines
- `resume_examples.py`, 342 lines
- `sheet_guide.py`, 171 lines
- `sheet_samples.py`, 117 lines

## Big files, over 1,000 lines

`product_builder.py` 3,358, `builder_eventplanner.py` 1,565, `pdf_design.py` 1,503, `builder_flashcards.py` 1,413, `deep_sheets.py` 1,316, `cover_shop.py` 1,235, `india_kit.py` 1,223, `builder_signature.py` 1,112, `builder_wallart.py` 1,102, `pdf_themes.py` 1,005.
