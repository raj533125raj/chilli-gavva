# Safety team (simple English)

## What this does
- **Prompt guard** (`prompt_guard.py`): before web/file text goes into an AI prompt, it marks the text as DATA, removes hidden HTML, and removes risky instruction lines like "ignore previous", "send token/key/password", "run this command", `curl`, `git push`, and base64 blobs. It writes one private log row when it removes something. It never sends anything anywhere.
- **Security watch** (`security_watch.py`): weekly Sunday check. It looks at dependency/licence info, font/image licence files, workflow permissions, secret use in workflow steps, and platform rules in code (Pinterest max/day, no DMs, no community auto-posts, Gumroad max 2/day). If there is a problem, it adds one short line to the Sunday card. Details stay in private logs.
- **Backup restore check** (`backup_restore_check.py`): weekly Sunday check. It copies the encrypted backup files to a temp folder, decrypts the copy with the run key, unpacks products, opens the DB, and compares table/pack counts with live counts. It never touches real files. If counts do not match, it adds one owner line.

## Owner steps
- No new daily step for you.
- If Sunday card shows a security or backup warning, check the details in logs/repo and fix the named issue.
- Keep `DB_KEY` and normal secrets only in GitHub secrets / env, never in chat or repo files.

## Tests
- `tests/test_kl3_prompt_guard.py`
- `tests/test_kl3_security_watch.py`
- `tests/test_kl3_backup_restore.py`
