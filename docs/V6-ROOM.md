# Room: today and later

Measured 2026-12-24 by tools/room.py. "Later" = 180 days on, when the last two weeks go on the same way.
Dry run: nothing was deleted or changed.

| What | Today | Per day | Later |
|---|---|---|---|
| Database (one encrypted file) | 6.4 MB | +0.2 MB | 33.6 MB |
| Finished packs (one encrypted file, kept outside git) | 287.3 MB | +5.7 MB | 1.3 GB |
| All database saves together in the git history (counted, not read from GitHub) | 11.1 GB | 100 saves | 373.9 GB |
| Files in git: products.tar.gz.enc.parts (6) | 206.9 MB | not measured | not measured |
| Files in git: site_assets (690) | 45.5 MB | not measured | not measured |
| Files in git: docs (373) | 17.4 MB | not measured | not measured |
| Files in git: main folder (542) | 14.6 MB | not measured | not measured |
| Files in git: tests (842) | 7.0 MB | not measured | not measured |
| Files in git: fonts (4) | 1.2 MB | not measured | not measured |

The packs file reaches the 2 GB limit of one GitHub file in about 324 days.

## Rules

The files of today are small. The history is not: every save writes the whole database into git once more, and git keeps every one.
GitHub advises at most 10 GB for a repository (https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits,
read as a search result on 24 December 2026). The counted sum is already above it. The real size on GitHub was not checked.

| Rule | What it does | What it keeps | State |
|---|---|---|---|
| 1. One save per run | Between 17 and 23 December 295 of 591 database saves were a second copy made by the door bell step, although it had only said "permission needed" again. It now saves only when it wrote something new. | Everything: a real change is still saved before and after an upload | Patch docs/old/V6-HANDOFF-one-save.patch, tested, not switched on in the live robot |
| 2. Squeeze before encryption | A rehearsal database became 11 times smaller. The real one was not opened, so its number is not known. | The same bytes come back; both forms are readable | Patch docs/old/V6-HANDOFF-db-squeeze.patch; writing is OFF until DB_SQUEEZE=1. Switch on only after the code that can read it is also the "last good" code |
| 3. Database next to the packs, outside git | The packs already moved out of git (state_store.py); the database can go the same way with the last three kept | One saved pair per day should stay in git for a restore | Idea only, a decision for the lead |
| 4. Old copy of the packs in git | products.tar.gz.enc.parts is a second, older copy and has not changed since the packs moved | It is the way back when the release files are gone, so it stays | Nothing to do; it does not grow |
| 5. Packs file under 2 GB | A warning at 1.5 GB is already in the code | All packs | Look again when the warning comes |

Rules 1 and 2 stop new growth. The history that is already there gets smaller only by rewriting it, which needs the owner's yes and is not proposed here.
