# Faults that nobody hears of

`except Exception` with nothing behind it: the robot goes on, and no line in the log says that something was lost. Counted on 26 December 2026 in the robot files (without tests and tools).

| | Number |
|---|---|
| `except Exception` in all | 884 |
| of them silent (no print, no log, no message) | 590 |
| silent, without a comment that says why | 563 |
| of these: something is written, sent or saved in the tried lines | 87 |

Most of the 563 only read something and go on with "unknown"; that is fine. The 87 are the list below, longest block first.

## The ten worst, repaired in Y2-HANDOFF-quiet.patch

The robot goes on as before; it now writes one line with the kind of the fault, never its text. Tested while applied: 241 files, 2,095 tests, 0 red.

| File | What was lost without a word | Who applies it |
|---|---|---|
| chat_brain.py | You say "pause", the publish stop is not saved, the answer still says "Paused". Now the answer says it. Same for "resume". | Y3 |
| gumroad_sales.py | a sale message | Y6 |
| gumroad_autolist.py | a "listed" message | Y6 |
| selltest_auto.py | a new title, a new cover, a whole change of the sell test (three places) | Y6 |
| product_repair.py | the summary of the daily repair, and the round that limits repairs per day | Y6 |
| product_pipeline.py | the message that a pack was rejected | Y6 |
| doctor.py | "wait", "tomorrow" or "needs the owner" was not written to a task (three places) | Y5 |
| daily_receipts.py | the receipt that a message was sent (without it the same message can come twice) | Y1 |
| workforce.py | the message that no AI answers | Y4 |
| topic_pool.py | topics that never reached the queue | Y4 |

## All 87

| Place | Function | Lines | Then |
|---|---|---|---|
| public_channel.py:102 | claim | 32 | `return 'unavailable'` |
| public_export.py:560 | get_public_ai_health | 30 | `pass` |
| health_check.py:224 | check_last_run | 28 | `return {'part': 'last_run', 'status': AMBER, 'labe` |
| public_export.py:494 | get_public_pipeline | 27 | `pass` |
| telegram_diagnostics.py:217 | error_gate | 21 | `return (True, text)` |
| newsletter.py:206 | parse_blog_posts | 20 | `continue` |
| selltest_auto.py:255 | run | 20 | `done = done or []` |
| workforce.py:240 | _alert_ai_down | 15 | `return False` |
| builder_flashcards.py:168 | _build_pdf_page | 14 | `return b''` |
| doctor.py:273 | detect_stuck_tasks | 14 | `pass` |
| doctor.py:827 | detect_all_stuck_items | 13 | `pass` |
| daily_receipts.py:80 | confirm_message | 12 | `return False` |
| media_brain.py:441 | _extract_pdf_text | 12 | `pass` |
| newer_code.py:104 | has | 12 | `return False` |
| telegram_diagnostics.py:241 | error_sent | 12 | `pass` |
| telegram_inbox.py:843 | download_telegram_file_to_path | 12 | `return False` |
| tg_settings.py:144 | _write_state_to_db | 12 | `return False` |
| telegram_diagnostics.py:260 | error_queued | 11 | `pass` |
| telegram_selfcheck.py:172 | child | 11 | `problem = 'crash'` |
| auto_approve.py:148 | save_settings | 10 | `return False` |
| gumroad_sales.py:235 | deliver | 10 | `continue` |
| image_optimize.py:133 | optimize_image_bytes | 10 | `pass` |
| tg_listed.py:359 | handle | 10 | `return {'text': '/listed lo Store link details cha` |
| health_check.py:825 | record_owner_action | 9 | `pass` |
| llm_router.py:905 | log_provider | 9 | `pass` |
| doctor.py:359 | _backoff_task | 8 | `pass` |
| health_check.py:113 | format_ist_time | 8 | `return 'unknown'` |
| tg_keyboard.py:234 | _check_session_expired | 8 | `pass` |
| voice_command.py:135 | save_to_media_inbox | 8 | `return None` |
| ab_results.py:158 | find_pack_titles | 7 | `pass` |
| health_check.py:872 | get_last_undoable_action | 7 | `return (None, 'Timestamp verification failed.')` |
| llm_router.py:508 | set_cooldown | 7 | `pass` |
| telegram_inbox.py:1355 | _format_ist_time | 7 | `return 'unknown'` |
| engine.py:213 | generate_with_ollama | 6 | `return None` |
| product_builder.py:3130 | build_bundles | 6 | `pass` |
| product_repair.py:552 | repair_product | 6 | `rounds_after = 1` |
| weekly_routine.py:107 | set_state | 6 | `pass` |
| autofix.py:317 | real_drill_fix_loop | 5 | `(reason, busy) = (PROVIDER_TIMEOUT, True)` |
| control_inbox.py:461 | alert_kv_oserror | 5 | `sent = False` |
| engine.py:196 | generate_with_groq | 5 | `return None` |
| learning_loop.py:93 | _parse_iso | 5 | `return None` |
| product_repair.py:728 | run_daily | 5 | `pass` |
| topic_pool.py:115 | seed_if_idle | 5 | `pass` |
| aftersale_drafts.py:262 | buyer_title | 4 | `pass` |
| auto_approve.py:161 | _parse_item_time | 4 | `return None` |
| doctor.py:369 | _defer_task_24h | 4 | `pass` |
| doctor.py:379 | _mark_needs_owner | 4 | `pass` |
| landing_page.py:278 | get_pack_faq | 4 | `pass` |
| product_qa_deep.py:1122 | check_folder | 4 | `pass` |
| sell_ready.py:619 | inspect_design_theme | 4 | `pass` |
| builder_flashcards.py:899 | theme_tokens | 3 | `pass` |
| money_card.py:160 | after_first_sale | 3 | `return []` |
| public_catalog.py:47 | page | 3 | `pass` |
| robot_visits.py:44 | note | 3 | `pass` |
| scheduler.py:117 | _queue_full | 3 | `return False` |
| weekly_routine.py:96 | set_state | 3 | `pass` |
| channel_plan.py:427 | run | 2 | `ok = False` |
| chat_brain.py:396 | execute_action | 2 | `pass` |
| chat_brain.py:405 | execute_action | 2 | `pass` |
| export_status.py:421 | _write_snapshot | 2 | `pass` |
| gumroad_autolist.py:100 | flush_notices | 2 | `continue` |
| marketing/captain.py:135 | plan_day | 2 | `pass` |
| message_diet.py:390 | parts_reported | 2 | `continue` |
| niche_scores.py:93 | seed | 2 | `weights = None` |
| product_pipeline.py:205 | _marketing_lines | 2 | `return {}` |
| product_pipeline.py:230 | notify_ready | 2 | `sent = False` |
| product_pipeline.py:586 | run_pending | 2 | `pass` |
| product_qa_deep.py:340 | _check_pdf_pure_python | 2 | `pass` |
| selltest_auto.py:251 | run | 2 | `pass` |
| tg_bundle.py:95 | marketing_for | 2 | `return None` |
| tg_talk.py:176 | sell_card_data | 2 | `continue` |
| today_answers.py:124 | packs | 2 | `n = None` |
| autofix_retry.py:129 | notify_terminal | 1 | `delivered = False` |
| channel_queue.py:192 | run | 1 | `ok = False` |
| channel_tips.py:130 | run | 1 | `ok = False` |
| channel_welcome.py:105 | run | 1 | `reply = None` |
| control_inbox.py:468 | alert_kv_oserror | 1 | `pass` |
| control_inbox.py:430 | run | 1 | `pass` |
| marketing/channels.py:226 | channel_post | 1 | `ok = False` |
| pack_changelog.py:356 | update_changelog_markdown | 1 | `existing = ''` |
| run_failure.py:197 | old_code_notice | 1 | `delivered = False` |
| run_failure.py:679 | finish | 1 | `delivered = False` |
| run_failure.py:707 | finish | 1 | `pass` |
| run_failure.py:778 | finish | 1 | `delivered = False` |
| selltest_auto.py:197 | _price_note | 1 | `return False` |
| voice_notes.py:213 | to_text | 1 | `pass` |
| public_channel.py:156 | run | 0 | `ok = False` |
