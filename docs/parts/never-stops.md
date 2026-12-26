# Never stops

Starts every run, watches time and failures, repairs or goes back to older code.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 31 | 11,624 | 359 | 3 | 14 |

## When it works in a run

- Step 3, Preserve independent rollback control: `tools/auto_rollback.py`
- Step 13, Secret guard (report): `secret_guard.py`
- Step 14, Skip if the Mac worker is running: `always_on.py`
- Step 28, Run scheduled recipe (if slot matches now): `scheduler.py`
- Step 29, Run one agent cycle: `cloud_runner.py`
- Step 37, Gumroad autolist and free traffic: `export_status.py`, `secret_guard.py`
- Step 39, Save state: `secret_guard.py`
- Step 40, Record independent save result: `cycle_safety.py`
- Step 42, Update the alarm Worker after saved state: `deploy_worker.py`
- Step 44, Report minutes to the alarm clock: `always_on.py`
- Step 45, Roll back repeatedly failing new code: `tools/auto_rollback.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `guardrails.py` | 408 | 179 | 286 | Safety layer |
| `secret_guard.py` | 280 | 56 | 20 | stop secrets and private data from being saved to the repository |
| `rest_window.py` | 89 | 14 | 3 | two short daily rest windows (12 minutes a day) |
| `cycle_safety.py` | 102 | 10 | 7 | Small independent cycle record |
| `always_on.py` | 152 | 9 | 4 | talk to the Chilli Gavva "alarm clock" (a free Cloudflare Worker) |
| `run_failure.py` | 845 | 8 | 23 | Safe workflow summaries and a failure streak saved independently of the database |
| `doctor.py` | 1,423 | 5 | 15 | DOCTOR agent for automated failure diagnosis, safe remedies, and auto-fix |
| `autofix.py` | 769 | 4 | 15 | Auto-fix requests contain only the robot's safe failure vocabulary |
| `deploy_worker.py` | 246 | 4 | 8 | Update the existing alarm Worker through the official API, preserving bindings and cron |
| `robot_health.py` | 97 | 4 | 2 | A measured weekly owner scorecard |
| `runtime_health.py` | 121 | 4 | 5 | Public-safe operational facts from the independently saved run ledger |
| `doctor_proposals.py` | 132 | 3 | 2 | when the same step fails twice the same way within 24 hours, the Doctor writes ONE /todo proposal with 1-2 fix notes |

## What the owner can type

`/system`

## What it remembers

| Table | Made in |
|---|---|
| `approvals` | `guardrails.py` |
| `chores_checks` | `chores.py` |
| `chores_configuration` | `chores.py` |
| `chores_notices` | `chores.py` |
| `control` | `guardrails.py` |
| `doctor_cases` | `doctor.py` |
| `doctor_failures` | `doctor_proposals.py` |
| `doctor_proposals` | `doctor_proposals.py` |
| `doctor_recipe_log` | `doctor_recipes/__init__.py` |
| `security_watch` | `security_watch.py` |
| `telegram_state` | `health_check.py` |
| `usage_log` | `guardrails.py` |
| `worker_backup` | `deploy_worker.py` |
| `worker_deploy_state` | `deploy_worker.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `tools/autofix_drill.py`, 1,188 lines
- `tools/bad_days.py`, 330 lines
- `tools/plan_b.py`, 391 lines

## Big files, over 1,000 lines

`doctor.py` 1,423, `tools/autofix_drill.py` 1,188, `tools/robot_sim_world.py` 1,036.
