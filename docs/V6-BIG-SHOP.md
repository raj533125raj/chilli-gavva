# One robot run in a shop with 200 products

Played on the Mac with `tools/month_rehearsal.py` (its "already for sale" start): 206 packs, 186 of them already for sale,
one morning run with the shop, the cards, the team parts and the sales. No real shop, no internet.
"Work" is processor seconds, measured with a profiler on, so the real numbers are a little lower.

| | As it is today | With the patches |
|---|---|---|
| The whole run | 2,019 s | 525 s |

The three slowest steps:

| Step | Today | With the patches | Why it was slow | Patch |
|---|---|---|---|---|
| "Is this pack ready to sell?" | 806 s | 70 s | 128 answers are kept, but the shop has 206 packs: every walk threw out what the next one needed | big-shop, faster-drawing |
| Making listings and checking their files | 591 s | 215 s | the same ZIP was read again and again | read-once, faster-drawing |
| Finding the shop link of one pack | 433 s | 14 s | the titles of all packs were cleaned to find one link, 16,830 times | big-shop |

The steps overlap (one calls the other), so the savings cannot be added up.

- With 60 packs: 374 s → 270 s (the picture part of big-shop was not in yet).
- "With the patches" = faster-drawing, read-once, words-once, title-brand and big-shop together (`docs/V6-HANDOFF-*.patch`).
- Every answer that is kept belongs to the exact file content or file state. A changed file is always checked again.
- Not checked: the time on GitHub's own machines, and waiting for the real shop.
