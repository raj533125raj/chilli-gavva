# Could an old saved state be brought back?

The last save of each period, looked at without any key.

| Period | Day | Commit | Database | Products |
|---|---|---|---|---|
| 2026-10 | 2026-10-31 | cc8698a4b | good: whole, 1.4 MB | good: one whole file, 31 MB |
| 2026-11 | 2026-11-30 | ff4f39b77 | good: whole, 2.9 MB | good: all parts, check sum right, 123 MB |
| 2026-12 | 2026-12-23 | 1a047cdc0 | good: whole, 6.4 MB | good: parts of an older save are whole (207 MB); the newest is in a GitHub release: products-692e993ae1adf009.tar.gz.enc |

Not checked: whether the key opens a file, what is inside, and the files in GitHub releases.
Looked at week by week as well (10 weeks, 25 October to 23 December): every database and every products copy in git is whole.

**The weak place.** Since the products live in GitHub releases, `state_store.prune` keeps only the 3 newest archives. So:

- Going back a few saves works: database and products together.
- Going back further brings back the right database, but the products only from the last copy in git (207 MB; today's has 287 MB).
- Suggestion for the lead: keep one archive of each month as well. Nothing was changed.
