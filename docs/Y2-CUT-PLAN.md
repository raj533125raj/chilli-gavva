# Cut plan for the two biggest files (Y2-G-2)

Only a plan: product_builder.py (3,358 lines) and telegram_inbox.py (3,214 lines) belong to others and were not changed.
Three of the cuts below were tried in a scratch copy on 26 December 2026: **234 test files, 3,482 tests, 0 red**. The others were only counted, not tried.

## How one cut is made

1. Move whole functions, word for word, into the new file. No rename, no repair in the same commit.
2. The old file keeps one line: `from new_file import (every moved name)`. Everybody who writes `product_builder.build_docx` still finds it.
3. A moved piece never imports the old file. If it needs something from there, that small helper moves first.
4. **The trap:** a test that replaces a name in the old file (`patch.object(telegram_inbox, 'send_text', ...)`) no longer reaches the callers that moved.
   So a name that tests replace often moves last or not at all. The column "replaced in" counts the test files that do so.
5. The name of a new file must not begin with `tg_` or `builder_`: the robot loads such files by their name as plug-ins.
6. After each cut: the tests below, the three guards, `tools/code_rules.py --shorter`, `tools/code_map.py`. One cut, one commit.

## product_builder.py: 3,358 lines, about 1,190 stay

| Order | New file | What moves | Lines | Replaced in | Tests that prove it |
|---|---|---|---|---|---|
| 1 **tried** | product_office.py | `_sheet_name` to `build_docx` (Workbook, build_workbook, zip and xlsx styles) and the two-line `_clean` | 340 | 0 | test_kf_deep_qa, test_t2_doc_depth, test_q1_pack_variants, test_truth_check, test_p1_build_fixes |
| 2 | product_spec.py | `_SHEET_EXAMPLE` to `_slug` (question to the AI, its answer, repair, `parse_spec`); first move `NICHES`, `AI_DOWN`, `RISKY_PATTERNS` with it | 895 | 0 | test_p1_build_fixes, test_ccz1_spec_parse, test_planner_2027, test_v6_planner_year, test_cna1_factory |
| 3 | product_notion.py | `_notion_page_text` to `_notion_guide_pdf`; needs 1 and 2 | 207 | 0 | test_b12_truth_gate, test_ccc_sell_proof, test_lead_plug_points |
| 4 | product_variants.py | `_week_start_label` to `_build_dated_planner`, `_calendar_name` | 154 | 0 | test_klb_variants, test_t3a_pdf_meta, test_x25_newyear_planner |
| 5 | product_pictures.py | `_printable_pdfs` to `add_missing_images`; `PRODUCTS_DIR` is replaced in 28 files, so give the folder as an argument | 251 | 4 | test_ccb1_theme_images, test_product_builder, test_kma_repair |
| 6 | product_words.py | `_articles` to `_deeper` (README, listing, proof lines) | 319 | 4 | test_b12_truth_gate, test_ccb2_truth_promises, test_jr_bible_specs, test_p4_upload_ready |
| stays | product_builder.py | `build_product`, `build_pending`, `connect`, holds, records, bundles, `main` | about 1,190 after 6 | 38 and 11 | |

Steps 1 to 4 have no replaced name at all: they are safe and already take out 1,596 lines, so the file falls under 1,800.
Records and bundles use `build_product` and `PRODUCTS_DIR` both ways; cutting them is work without a gain today.

## telegram_inbox.py: 3,214 lines, about 2,010 stay

| Order | New file | What moves | Lines | Replaced in | Tests that prove it |
|---|---|---|---|---|---|
| 1 **tried** | telegram_state.py | `owner_card`, `_state_conn`, `get_state`, `set_state`, `_scrub_outgoing`, `MAX_MESSAGE` | 47 | 2 | test_telegram_inbox, test_cxg_reply_style |
| 2 **tried** | telegram_words.py | `draft_card` to `marketing_text` (all answers that only read and write text) | 753 | 3 | test_s4_telegram, test_cc1_telegram_e2e, test_w5c_week_sim, test_kh_post_telegram, test_o12_marketing_cmd |
| 3 | telegram_confirm.py | `OFFICE_INTENTS` to `execute_confirmed_risky_action`; move `REASON_LABELS` with 1 | 194 | 1 | test_cc1_telegram_e2e, test_kd_owner_text |
| 4 | telegram_rounds.py | `stats_line` to `daily_waiting_line` (morning and reminder messages) | 129 | 5 | test_r22_public_drafts, test_r26_control_inbox, test_cxah_today, test_w5c_week_sim |
| 5 | telegram_buttons.py | `callback_chat_id` to `log_button` | 79 | 1 | test_ccd3_buttons, test_cxrd_truth |
| stays | telegram_inbox.py | sending (`send_text` is replaced in 90 test files, `_call` in 54, `fetch_updates` in 40), the plug-in loader (`build_plugin_ctx` in 66), `process_updates`, `handle_callback`, `run` | about 2,010 | 109 and 82 | |

- `telegram_rounds` calls `send_text`. It has to call `telegram_inbox.send_text` through the module (import inside the function), so that the replaced one is used.
- `process_updates` is one function of 424 lines. Moving it changes nothing; it needs named steps, with a test before and after each step.

## When

Only when no other branch changes these files: right after the six branches of this round are together. Otherwise every open change to a moved line has to be joined by hand.

What was not checked: the slow tests on the trial cuts, and a real run on GitHub.
