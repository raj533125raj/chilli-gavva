# Memory

Keeps what the robot knows: the locked database, the private packs, one safe save per run.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 16 | 3,190 | 33 | 1 | 4 |

## When it works in a run

- Step 10, Restore verified products snapshot: `state_store.py`
- Step 11, Open the database: `scripts/db_crypt.py`
- Step 27, Unpack private products: `state_store.py`, `scripts/db_crypt.py`
- Step 36, Pack private products: `scripts/db_crypt.py`
- Step 37, Gumroad autolist and free traffic: `scripts/db_crypt.py`
- Step 39, Save state: `backup_check.py`, `sanitize_state.py`, `save_check.py`, `state_store.py`, `scripts/db_crypt.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `atomic_state.py` | 40 | 9 | 2 | Durable same-directory replacement for saved JSON, pointers and lock contents |
| `state_paths.py` | 15 | 8 | 1 | One lexical boundary for private runtime state, including atomic-write siblings |
| `scripts/db_crypt.py` | 258 | 7 | 7 | Encrypt or decrypt the agent database with the key in the DB_KEY environment variable |
| `state_store.py` | 506 | 7 | 12 | Stream encrypted product snapshots to official GitHub Release assets |
| `daily_receipts.py` | 138 | 4 | 2 | Reserve a daily send before contacting Telegram, independently of the state-save commit |
| `scripts/product_parts.py` | 124 | 2 | 4 | keep the encrypted products archive under GitHub's 100 MB file limit |
| `backup_check.py` | 111 | 1 | 3 | Reopen encrypted backups with the existing run key |
| `backup_restore_check.py` | 191 | 1 | 1 | Weekly backup restore check |
| `db_maintenance.py` | 912 | 1 | 2 | Database health, safe cleanup, backups and schema migrations for the robot DB |
| `maintenance.py` | 141 | 1 | 1 | Housekeeping so the database stays healthy and small |
| `state_guard.py` | 156 | 1 | 3 | start-of-run checks for two quiet bad-day failures (CCE-3) |
| `sanitize_state.py` | 93 | 0 | 4 | Repair stored text with the shared scrubber before the secret guard/encryption |

## What the owner can type

`/dbcare`

## What it remembers

| Table | Made in |
|---|---|
| `backup_restore_check` | `backup_restore_check.py` |
| `drill` | `backup_check.py` |
| `maintenance_log` | `maintenance.py` |
| `telegram_state` | `state_guard.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `tools/room.py`, 131 lines
