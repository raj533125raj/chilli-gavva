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
