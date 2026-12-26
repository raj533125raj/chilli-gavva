# Do our tests notice a mistake?

One small wrong change at a time was made in a copy of the 39 most important files (a guard taken out, `and` instead of `or`, one number more, the other answer).
Then the tests that run that very line were played. Red = noticed. Tool: tools/test_mutants.py. 26 December 2026.

**First round: 429 changes, 274 noticed, 155 not noticed.** After the new tests (tests/test_y2_watched_*.py) the same 155 changes were played again: **16 not noticed, 90 % fewer**.

What this does not say: these are the same changes, not new ones. In the first round tests over 25 seconds were left out and each change got at most 150 seconds; a change marked "not noticed" there may be noticed by a slow test.

| File | Changes | Not noticed before | Not noticed now |
|---|---|---|---|
| price_advice.py | 11 | 7 | 0 |
| product_repair.py | 11 | 7 | 0 |
| qa_checklist.py | 11 | 7 | 0 |
| auto_approve.py | 11 | 6 | 0 |
| gumroad_autolist.py | 11 | 6 | 1 |
| listing_fields.py | 11 | 6 | 0 |
| product_pipeline.py | 11 | 6 | 3 |
| webhook_inbox.py | 11 | 6 | 1 |
| cycle_safety.py | 11 | 5 | 0 |
| file_upgrade.py | 11 | 5 | 0 |
| gumroad_handoff.py | 11 | 5 | 0 |
| sell_ready.py | 11 | 5 | 0 |
| truth_check.py | 11 | 5 | 1 |
| backup_check.py | 11 | 4 | 1 |
| claim_check.py | 11 | 4 | 2 |
| control_inbox.py | 11 | 4 | 1 |
| golive.py | 11 | 4 | 0 |
| guardrails.py | 11 | 4 | 2 |
| live_check.py | 11 | 4 | 0 |
| pinterest_api.py | 11 | 4 | 0 |
| price_writer.py | 11 | 4 | 1 |
| publisher.py | 11 | 4 | 0 |
| sanitize_state.py | 11 | 4 | 0 |
| state_store.py | 11 | 4 | 0 |
| gumroad_api.py | 11 | 3 | 1 |
| gumroad_sales.py | 11 | 3 | 0 |
| listing_lint.py | 11 | 3 | 0 |
| listing_truth.py | 11 | 3 | 0 |
| public_channel.py | 11 | 3 | 1 |
| public_export.py | 11 | 3 | 0 |
| save_check.py | 11 | 3 | 0 |
| secret_guard.py | 11 | 3 | 0 |
| listing_repairs.py | 11 | 2 | 0 |
| public_store.py | 11 | 2 | 1 |
| refund_choice.py | 11 | 2 | 0 |
| scripts/db_crypt.py | 11 | 2 | 0 |
| state_guard.py | 11 | 2 | 0 |
| gumroad_offers.py | 11 | 1 | 0 |
| stage_gate.py | 11 | 0 | 0 |
| **together** | **429** | **155** | **16** |

## The ones that are left

| Place | Change | Why it stays |
|---|---|---|
| backup_check:28 | one more | open: small, goes on in the endless list |
| claim_check:162 | guard removed | open: small, goes on in the endless list |
| claim_check:252 | comparison turned | open: small, goes on in the endless list |
| control_inbox:188 | and / or | open: small, goes on in the endless list |
| guardrails:31 | comparison turned | only decides where a test keeps its database |
| guardrails:37 | and / or | open: small, goes on in the endless list |
| gumroad_api:120 | one more | open: small, goes on in the endless list |
| gumroad_autolist:552 | comparison turned | open: small, goes on in the endless list |
| price_writer:77 | and / or | open: small, goes on in the endless list |
| product_pipeline:393 | comparison turned | open: small, goes on in the endless list |
| product_pipeline:480 | one more | open: small, goes on in the endless list |
| product_pipeline:606 | one more | open: small, goes on in the endless list |
| public_channel:133 | and / or | two checks, both refuse alone; the test for one of them needs a better case |
| public_store:63 | guard removed | no effect: the next lines catch it and give the same answer |
| truth_check:298 | guard removed | no effect: the lines below give the same answer |
| webhook_inbox:52 | comparison turned | no effect: the branch does nothing on purpose |
