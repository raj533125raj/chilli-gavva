# Do our tests notice a mistake?

One small wrong change at a time was made in a copy of the 39 most important files (a guard taken out, `and` instead of `or`, one number more, the other answer).
Then the tests that run that very line were played. Red = noticed. Tool: tools/test_mutants.py. 26 December 2026.

**First round: 429 changes, 274 noticed, 155 not noticed.** After the new tests (tests/test_y2_watched_*.py) the same 155 changes were played again: **11 not noticed, 93 % fewer**.

What this does not say: these are the same changes, not new ones. In the first round tests over 25 seconds were left out and each change got at most 150 seconds; a change marked "not noticed" there may be noticed by a slow test.

| File | Changes | Noticed | Not noticed |
|---|---|---|---|
| product_pipeline.py | 11 | 8 | 3 |
| claim_check.py | 11 | 9 | 2 |
| guardrails.py | 11 | 10 | 1 |
| gumroad_autolist.py | 11 | 10 | 1 |
| public_channel.py | 11 | 10 | 1 |
| public_store.py | 11 | 10 | 1 |
| truth_check.py | 11 | 10 | 1 |
| webhook_inbox.py | 11 | 10 | 1 |
| auto_approve.py | 11 | 11 | 0 |
| backup_check.py | 11 | 11 | 0 |
| control_inbox.py | 11 | 11 | 0 |
| cycle_safety.py | 11 | 11 | 0 |
| file_upgrade.py | 11 | 11 | 0 |
| golive.py | 11 | 11 | 0 |
| gumroad_api.py | 11 | 11 | 0 |
| gumroad_handoff.py | 11 | 11 | 0 |
| gumroad_offers.py | 11 | 11 | 0 |
| gumroad_sales.py | 11 | 11 | 0 |
| listing_fields.py | 11 | 11 | 0 |
| listing_lint.py | 11 | 11 | 0 |
| listing_repairs.py | 11 | 11 | 0 |
| listing_truth.py | 11 | 11 | 0 |
| live_check.py | 11 | 11 | 0 |
| pinterest_api.py | 11 | 11 | 0 |
| price_advice.py | 11 | 11 | 0 |
| price_writer.py | 11 | 11 | 0 |
| product_repair.py | 11 | 11 | 0 |
| public_export.py | 11 | 11 | 0 |
| publisher.py | 11 | 11 | 0 |
| qa_checklist.py | 11 | 11 | 0 |
| refund_choice.py | 11 | 11 | 0 |
| sanitize_state.py | 11 | 11 | 0 |
| save_check.py | 11 | 11 | 0 |
| scripts/db_crypt.py | 11 | 11 | 0 |
| secret_guard.py | 11 | 11 | 0 |
| sell_ready.py | 11 | 11 | 0 |
| stage_gate.py | 11 | 11 | 0 |
| state_guard.py | 11 | 11 | 0 |
| state_store.py | 11 | 11 | 0 |
| **together** | **429** | **418** | **11** |

## The ones that are left

| Place | Change | Why it stays |
|---|---|---|
| claim_check:162 | guard removed | open: no sentence found where it matters |
| claim_check:252 | comparison turned | no effect: a line with one sentence comes out the same both ways |
| guardrails:31 | comparison turned | only decides where a test keeps its database |
| gumroad_autolist:552 | comparison turned | open: one second more or less in a time limit |
| product_pipeline:393 | comparison turned | no effect: the table always has more columns than these three |
| product_pipeline:480 | one more | open: needs a whole build run on a Sunday |
| product_pipeline:606 | one more | open: score 70 or 71 of the picture check |
| public_channel:133 | and / or | two checks, both refuse alone; the test for one of them needs a better case |
| public_store:63 | guard removed | no effect: the next lines catch it and give the same answer |
| truth_check:298 | guard removed | no effect: the lines below give the same answer |
| webhook_inbox:52 | comparison turned | no effect: the branch does nothing on purpose |

# The next 40 files

The same tool with `--second`: 392 new changes in 40 more files (samples, bundles, Pins, sell test, alarms, limits, the robot that repairs itself, text from strangers).
**Not noticed: 171. After 106 new tests (tests/test_y2_second_*.py, about 2 seconds together) and more checks in two older ones: 29.** No fault of the robot was found on the way; the rules were right, they
were only not watched. Now watched, for example: a listed bundle keeps its members, a replacement counts only when the store shows that very file, a page
changed after the approval is never published, a message that did not go out never counts as sent, the last try of a repair is never repeated.

| File | Changes | Not noticed before | Not noticed now |
|---|---|---|---|
| selltest_listings.py | 10 | 8 | 4 |
| selltest_site.py | 10 | 7 | 4 |
| gumroad_samples.py | 10 | 6 | 4 |
| pin_factory.py | 10 | 7 | 3 |
| prompt_guard.py | 10 | 7 | 2 |
| listed_site.py | 10 | 6 | 2 |
| llm_provider_state.py | 10 | 4 | 2 |
| free_sample.py | 10 | 6 | 1 |
| injection_guard.py | 8 | 6 | 1 |
| pin_ready.py | 10 | 6 | 1 |
| product_council.py | 10 | 6 | 1 |
| notify.py | 10 | 5 | 1 |
| recipe_runner.py | 10 | 5 | 1 |
| post_planner.py | 10 | 4 | 1 |
| upload_pack.py | 10 | 3 | 1 |
| autofix_retry.py | 10 | 7 | 0 |
| doctor.py | 10 | 7 | 0 |
| buyer_check.py | 10 | 6 | 0 |
| selltest_posts.py | 10 | 6 | 0 |
| worker_daemon.py | 10 | 6 | 0 |
| aftersale_drafts.py | 10 | 5 | 0 |
| cowork_channel.py | 10 | 5 | 0 |
| promise_check.py | 10 | 5 | 0 |
| product_qa_deep.py | 10 | 4 | 0 |
| gumroad_bundles.py | 10 | 3 | 0 |
| llm_router.py | 10 | 3 | 0 |
| owner_todo.py | 10 | 3 | 0 |
| pin_queue.py | 10 | 3 | 0 |
| run_failure.py | 10 | 3 | 0 |
| scheduler.py | 10 | 3 | 0 |
| tg_sell.py | 10 | 3 | 0 |
| gumroad_retitle.py | 10 | 2 | 0 |
| replacement_delivery.py | 10 | 2 | 0 |
| sale_sources.py | 10 | 2 | 0 |
| selltest.py | 10 | 2 | 0 |
| title_safety.py | 10 | 2 | 0 |
| cloud_runner.py | 4 | 1 | 0 |
| message_diet.py | 10 | 1 | 0 |
| selltest_today.py | 10 | 1 | 0 |
| site_health.py | 10 | 0 | 0 |
| **together** | **392** | **171** | **29** |

Still open, by place: gumroad_samples:182, gumroad_samples:161, gumroad_samples:102, gumroad_samples:165, post_planner:94, pin_ready:757, pin_factory:100, pin_factory:156, pin_factory:413, product_council:564, llm_provider_state:292, llm_provider_state:271, recipe_runner:191, notify:52, selltest_listings:121, selltest_listings:88, selltest_listings:87, selltest_listings:87, selltest_site:335, selltest_site:348, selltest_site:350, selltest_site:22, listed_site:381, listed_site:196, upload_pack:78, free_sample:62, injection_guard:231, prompt_guard:46, prompt_guard:35.
Most of them choose letter sizes, bold letters or between two good titles; several have no effect because a line before or after says the same (for example post_planner:94, listed_site:381).

(Later the same evening: 26 of the 392 are still open; llm_provider_state:292, selltest_site:22 and prompt_guard:46 have a test now, tests/test_y2_third.py.)

## The third list: 40 more files (tools/test_mutants.py --third --named)

400 changes, **157 not noticed, after the new tests (tests/test_y2_third_rest.py, 71 tests, 0.2 s) 55**. To save time only test files of at most 8 seconds that name one of
these files were played, and each change got at most 40 seconds. So both numbers are too high: a slower test may notice some of the 55.

| File | Changes | Not noticed at first | Not noticed now |
|---|---|---|---|
| order_read.py | 10 | 8 | 1 |
| live_rebuild.py | 10 | 7 | 2 |
| tg_menu.py | 10 | 7 | 3 |
| order_resume.py | 10 | 6 | 2 |
| sales_ledger.py | 10 | 6 | 2 |
| daily_report.py | 10 | 4 | 3 |
| sheet_check.py | 10 | 4 | 4 |
| today_card.py | 10 | 7 | 2 |
| checker.py | 10 | 4 | 3 |
| title_truth.py | 10 | 4 | 3 |
| file_facts.py | 10 | 3 | 3 |
| autofix.py | 10 | 5 | 2 |
| cubes.py | 10 | 4 | 1 |
| telegram_inbox.py | 10 | 4 | 2 |
| kdp_rules.py | 10 | 3 | 2 |
| listing_audit.py | 10 | 3 | 1 |
| repair_holds.py | 10 | 3 | 2 |
| rest_window.py | 10 | 3 | 2 |
| robot_health.py | 10 | 3 | 2 |
| selltest_auto.py | 10 | 2 | 2 |
| site_launch_check.py | 10 | 7 | 1 |
| partners.py | 10 | 4 | 1 |
| pinterest_rss.py | 10 | 4 | 1 |
| receipts.py | 10 | 4 | 1 |
| always_on.py | 10 | 3 | 1 |
| channel_queue.py | 10 | 3 | 1 |
| tg_settings.py | 10 | 3 | 1 |
| workforce.py | 10 | 3 | 1 |
| product_counts.py | 10 | 2 | 1 |
| utm.py | 10 | 2 | 1 |
| store_kits.py | 10 | 1 | 1 |
| tg_listed.py | 10 | 1 | 0 |
| order_build.py | 10 | 9 | 0 |
| store_write.py | 10 | 5 | 0 |
| chat_brain.py | 10 | 4 | 0 |
| review_miner.py | 10 | 4 | 0 |
| newyear_offer.py | 10 | 3 | 0 |
| supply.py | 10 | 3 | 0 |
| google_verification.py | 10 | 2 | 0 |
| next_step.py | 10 | 0 | 0 |
| **together** | **400** | **157** | **55** |

Still open, by place: telegram_inbox:1089, telegram_inbox:58, tg_menu:535, tg_menu:131, file_facts:769, tg_menu:115, workforce:130, file_facts:423, file_facts:300, cubes:278, sheet_check:564, store_kits:489, sheet_check:675, sheet_check:92, sheet_check:597, rest_window:19, rest_window:18, utm:27, today_card:232, today_card:419, checker:475, checker:178, checker:178, title_truth:114, title_truth:114, title_truth:148, daily_report:416, partners:329, daily_report:131, daily_report:360, pinterest_rss:115, site_launch_check:24, receipts:44, product_counts:87, always_on:26, kdp_rules:231, kdp_rules:208, listing_audit:51, order_read:343, order_resume:440, order_resume:404, sales_ledger:234, live_rebuild:398, sales_ledger:539, live_rebuild:356, tg_settings:193, autofix:361, autofix:333, channel_queue:186, repair_holds:143, repair_holds:38, selltest_auto:175, robot_health:50, robot_health:17, selltest_auto:31.
Most of them are one more in a limit, a word in a card, or a line that a later line repeats.

Seen on the way: chat_brain.py takes "5 books" for an approval of draft 5 (the letters "ok") and "12 notes" for a rejection of draft 12 (the letters "no"). By the code nothing is
decided by that, because a yes is always asked for first; but the owner gets a question instead of an answer. Repair: Y2-HANDOFF-words.patch.

Seen on the way, too: the order desk (order_read.py) read eight usual orders wrongly. "Tab Orders with date, customer and tab Stock with item, quantity" became one tab with a
column "Tab Orders with date"; "with sections:", "with 2 tabs:" or "only these tabs:" became the name of a page or a tab; "for my lessons with student, date, fee" became a column "Lessons with
student". Repair with tests: Y2-HANDOFF-orders.patch. Of 355 sentences in the tests one is read differently with it, and that one was wrong before.

A second look with twenty more everyday orders (same patch): columns in brackets, "orders (customer, cake, pickup date, price)", were replaced by our own; "with budget page, guest list page" and
"these pages: goals, notes" gave one page instead of several; "50 pages", "no dates" and the title became columns or boxes; a paper log with a number of pages was not known as paper; "my
expenses" had no topic. The test sentences read differently with the patch were looked at one by one. Still plain: a page called "Budget" has only lines until the client says more.

Owner sentences: "don't approve 12", "approve cheyaku 12" and "don't pause" were answered with "Next: /approve 12" or "/pause", the opposite. Nothing was ever done without a tap or a command.
Repair with tests: Y2-HANDOFF-donot.patch (after words): the answer says that nothing changes.
