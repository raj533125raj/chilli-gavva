# Small helpers

Everything else.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 15 | 2,722 | 34 | 0 | 6 |

## When it works in a run

No step starts it directly; other parts call it.

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `recipe_runner.py` | 225 | 3 | 11 | YAML recipe runner — Goose-style one-command job launcher |
| `button_timing.py` | 31 | 2 | 2 | Measure test-button delivery from the clock's first observation, never message creation time |
| `coder.py` | 186 | 2 | 1 | Coder agent |
| `earning_digest.py` | 154 | 2 | 1 | monthly "free earning" digest — which zero-cost ways to reach buyers the creators talk about, and how well each fits ... |
| `fix_reasons.py` | 93 | 2 | 1 | Why approved product drafts are not ready packs yet |
| `optional_steps.py` | 55 | 2 | 3 | Optional setup facts are shown only inside Sunday's existing card/details |
| `ops_dashboard.py` | 632 | 1 | 1 | Self-contained HTML Operations Dashboard for Chilli Gavva robot |
| `weekly_outside.py` | 125 | 1 | 1 | the robot's own Monday outside check of the public store (cowork-out5 path-j, steps 1-4) |
| `weekly_routine.py` | 461 | 1 | 4 | Sunday routine for Chilli Gavva robot (BINNY-V5B) |
| `approvals_ledger.py` | 235 | 0 | 1 | Approvals Ledger Reader |
| `discover_goal.py` | 36 | 0 | 1 | how far the shop is from Gumroad's own recommendations ('Discover') |
| `feeds.py` | 221 | 0 | 2 | Free public API feeds relevant to Chilli Gavva content (Indian food, spices, cooking) |

## What it remembers

| Table | Made in |
|---|---|
| `button_timings` | `button_timing.py` |
| `campaigns` | `record_earning.py` |
| `code_verification` | `coder.py` |
| `earnings_proof` | `record_earning.py` |
| `telegram_state` | `weekly_routine.py` |
| `validation_log` | `log_validation.py` |
