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
**Not noticed: 171. After 73 new tests (tests/test_y2_second_*.py, 1.4 seconds together): 71.** No fault of the robot was found on the way; the rules were right, they
were only not watched. Now watched, for example: a listed bundle keeps its members, a replacement counts only when the store shows that very file, a page
changed after the approval is never published, a message that did not go out never counts as sent, the last try of a repair is never repeated.

| File | Changes | Not noticed before | Not noticed now |
|---|---|---|---|
| selltest_listings.py | 10 | 8 | 6 |
| selltest_site.py | 10 | 7 | 5 |
| doctor.py | 10 | 7 | 4 |
| gumroad_samples.py | 10 | 6 | 4 |
| pin_factory.py | 10 | 7 | 3 |
| buyer_check.py | 10 | 6 | 3 |
| free_sample.py | 10 | 6 | 3 |
| injection_guard.py | 8 | 6 | 3 |
| listed_site.py | 10 | 6 | 3 |
| product_council.py | 10 | 6 | 3 |
| selltest_posts.py | 10 | 6 | 3 |
| post_planner.py | 10 | 4 | 3 |
| product_qa_deep.py | 10 | 4 | 3 |
| owner_todo.py | 10 | 3 | 3 |
| upload_pack.py | 10 | 3 | 3 |
| prompt_guard.py | 10 | 7 | 2 |
| promise_check.py | 10 | 5 | 2 |
| recipe_runner.py | 10 | 5 | 2 |
| llm_provider_state.py | 10 | 4 | 2 |
| run_failure.py | 10 | 3 | 2 |
| tg_sell.py | 10 | 3 | 2 |
| pin_ready.py | 10 | 6 | 1 |
| worker_daemon.py | 10 | 6 | 1 |
| notify.py | 10 | 5 | 1 |
| llm_router.py | 10 | 3 | 1 |
| pin_queue.py | 10 | 3 | 1 |
| gumroad_retitle.py | 10 | 2 | 1 |
| title_safety.py | 10 | 2 | 1 |
| autofix_retry.py | 10 | 7 | 0 |
| aftersale_drafts.py | 10 | 5 | 0 |
| cowork_channel.py | 10 | 5 | 0 |
| gumroad_bundles.py | 10 | 3 | 0 |
| scheduler.py | 10 | 3 | 0 |
| replacement_delivery.py | 10 | 2 | 0 |
| sale_sources.py | 10 | 2 | 0 |
| selltest.py | 10 | 2 | 0 |
| cloud_runner.py | 4 | 1 | 0 |
| message_diet.py | 10 | 1 | 0 |
| selltest_today.py | 10 | 1 | 0 |
| site_health.py | 10 | 0 | 0 |
| **together** | **392** | **171** | **71** |

Still open, by place: gumroad_samples:182, gumroad_samples:161, gumroad_samples:102, gumroad_retitle:57, gumroad_samples:165, post_planner:877, title_safety:316, post_planner:94, post_planner:695, pin_ready:757, pin_queue:59, pin_factory:100, pin_factory:156, promise_check:73, promise_check:115, pin_factory:413, buyer_check:93, buyer_check:129, buyer_check:120, product_council:564, product_council:171, llm_router:1344, product_council:370, llm_provider_state:292, llm_provider_state:271, run_failure:372, run_failure:372, doctor:747, doctor:745, doctor:796, doctor:1026, recipe_runner:191, recipe_runner:130, worker_daemon:105, notify:52, owner_todo:188, owner_todo:530, owner_todo:315, selltest_listings:121, selltest_listings:88, selltest_listings:89, selltest_listings:87, selltest_listings:87, selltest_site:294, selltest_site:335, selltest_site:348, selltest_listings:117, selltest_site:350, selltest_site:22, selltest_posts:113, selltest_posts:109, selltest_posts:68, listed_site:381, listed_site:196, listed_site:230, upload_pack:131, upload_pack:177, upload_pack:78, free_sample:149, free_sample:62, injection_guard:185, injection_guard:185, injection_guard:231, prompt_guard:46, prompt_guard:35, free_sample:52, product_qa_deep:746, product_qa_deep:1054, product_qa_deep:1054, tg_sell:384, tg_sell:385. Most of them choose words, letter sizes or a board; some have no effect because a second check says the same.
