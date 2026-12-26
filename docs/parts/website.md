# Website

Builds the free public website, its pages, tools and samples.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 76 | 20,412 | 118 | 23 | 6 |

## When it works in a run

- Step 32, Export approved content: `content_export.py`
- Step 43, Publish listed product pages after saved state: `listed_site.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `site_extras.py` | 423 | 25 | 18 | Extra pages of the public site (job T4) |
| `site_seo.py` | 742 | 15 | 29 | CXLB-1/2: the public website publishes itself (only after the owner's /site auto on) and is easy for Google and Bing ... |
| `site_health.py` | 318 | 14 | 13 | CUA-1 / CUA-2: is the public website really alive? |
| `free_sample.py` | 259 | 13 | 12 | Private free-sample upload kits, generated only from selected real products |
| `free_sheets.py` | 571 | 12 | 3 | 60 small free spreadsheets for the public site (job V2) |
| `utm.py` | 38 | 11 | 4 | One canonical, idempotent source-tag helper for Gumroad product links |
| `answer_pages.py` | 509 | 10 | 2 | Short answers |
| `google_verification.py` | 80 | 10 | 11 | Public Search Console verification tags |
| `free_printables.py` | 502 | 9 | 4 | Free one-page printables of the public site |
| `listed_site.py` | 447 | 9 | 29 | Owner-authorized public product pages, separate from general approved articles |
| `site_articles.py` | 533 | 9 | 11 | CUC-1 / CUC-2: imported how-to articles (site_articles/*.md, gated by tools/import_cowork_articles.py) as ... |
| `free_tools.py` | 508 | 8 | 7 | Free tools of the public site |

## What it remembers

| Table | Made in |
|---|---|
| `offline_app_drafts` | `app_shop.py` |
| `sell_test_sample_links` | `free_sample.py` |
| `site_article_queue` | `site_articles.py` |
| `site_blog` | `site_seo.py` |
| `site_pages` | `site_builder.py` |
| `tool_pages` | `tool_builder.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `answer_dates.py`, 97 lines
- `answer_lists.py`, 66 lines
- `answer_lookup.py`, 49 lines
- `answer_more.py`, 112 lines
- `answer_next.py`, 479 lines
- `answer_sums.py`, 94 lines
- `app_packs.py`, 7 lines
- `app_shop_more.py`, 194 lines
- `app_specs.py`, 132 lines
- `app_specs_more.py`, 127 lines
- `free_docs_lists.py`, 444 lines
- `free_docs_texts.py`, 249 lines
- `free_sheets_events.py`, 139 lines
- `free_sheets_home.py`, 90 lines
- `free_sheets_money.py`, 183 lines
- `free_sheets_next.py`, 951 lines
- `free_sheets_office.py`, 214 lines
- `free_sheets_school.py`, 115 lines
- `free_sheets_work.py`, 335 lines
- `tools/make_u3_assets.py`, 229 lines
- `tools/make_v2_assets.py`, 272 lines
- `which_ask.py`, 198 lines
- `which_compare.py`, 202 lines
