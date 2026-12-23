# S1-SUPPLY: 2 new products a day, checked with 14 simulated days

Tool: `python3 tools/supply_sim.py` (options `--days --seed --ai good|weak|down --json`). It runs the robot's real code, step by step,
on a temporary database. Only the clock, the AI answers and the Gumroad shop are stand-ins. No network, no owner clicks.

**Read this first.** The stand-in AI is a model, not a measurement of the real AI. These numbers compare the old code with the new
code. They do not promise 2 listings a day in the real shop: that also needs Autolist ON, a working AI and enough new ideas.
Both versions were run with the same simulator, same seeds, and the AI down on days 6 and 7. While tuning, the stand-in AI also got more
ideas and more varied sentences; the "before" runs use that same improved stand-in. "Sellable" is counted as "kit passed", it is not a
separate measurement. An idea kept for tomorrow is counted again in the "idea" column.

## Result

| run | days with 2 listed, before (5e87fa54) | after | days with 4 or more packs waiting, after | fewest waiting from day 5, after |
|---|---|---|---|---|
| good AI, seed 7 | 7 of 14 | 13 of 14 | 9 | 3 |
| good AI, seed 11 | 6 of 14 | 13 of 14 | 10 | 4 |
| good AI, seed 23 (not used while tuning) | 6 of 14 | 13 of 14 | 8 | 2 |
| weak AI, seed 7 | 4 of 14 | 13 of 14 | 3 | 0 |

Day 1 can never list: every Draft waits 24 hours before the robot may approve it, and the simulation starts with an empty shelf.

## How many got through each stage in 14 days (good AI, seed 7)

| stage | idea | draft | council | approval | build | kit | sellable | listed |
|---|---|---|---|---|---|---|---|---|
| before | 41 | 34 | 28 | 15 | 15 | 14 | 14 | 15 |
| after | 107 | 38 | 35 | 26 | 26 | 26 | 26 | 26 |

**Narrowest stage before: approval.** Many Drafts came on one night and none on the next. Two a day can be approved, so the extra ones of
a busy night were rejected and quiet nights gave nothing. The second narrow place was **listing**: finished packs waited because our own
text or name failed the shop's truth check.

## What changed (no rule weaker, no cap changed, approval rules unchanged)

1. Ideas are spread: when today already has enough good Drafts, the next idea waits for tomorrow. Nothing is lost.
2. A short shelf makes the night pick up to 6 ideas (3 before), also from the next niche. A niche the owner switched off is never used.
3. Reviews run before new Drafts, and a Draft that never got a review gets one.
4. One question without an AI answer no longer stops the whole run. Two in a row still means "AI down".
5. A failed rewrite keeps the earlier score. Facts the robot knows itself (paper direction, licence, delivery) are filled in.
6. A Draft that copies another one, or has an unfinished sentence, is refused while it is written, so it is rewritten at once.
7. January Drafts come 2 a day, not 4 at once.
8. Truth check: the year 2027 is no longer read as a count, and CSV files inside the pack's own ZIP count as real files.
9. New names use the order a person writes, and a parked pack says which check refused it.

## Still open

- "4 packs always waiting" is **not** reached on every day. It is reached on the days counted above, not on the first days, and a weak AI
  keeps the shelf lower.
- Similar ideas are still refused, as the owner's rule says. More different ideas in the niche lists is what would raise supply next.

## Good AI, seed 7

Before (2 listed on 7 of 14 days; fewest ready packs waiting after day 3: 0):

| day | ai | idea | draft | council | approval | build | kit | sellable | listed | ready_waiting |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | up | 3 | 8 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 |
| 3 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 1 |
| 4 | up | 3 | 3 | 3 | 1 | 1 | 1 | 1 | 2 | 1 |
| 5 | up | 3 | 5 | 2 | 1 | 1 | 1 | 1 | 2 | 1 |
| 6 | down | 3 | 0 | 0 | 1 | 1 | 1 | 1 | 2 | 1 |
| 7 | down | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| 8 | up | 3 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 1 |
| 10 | up | 3 | 1 | 1 | 2 | 2 | 1 | 1 | 0 | 1 |
| 11 | up | 2 | 2 | 2 | 1 | 1 | 1 | 1 | 0 | 2 |
| 12 | up | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 2 |
| 13 | up | 3 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 2 |
| 14 | up | 3 | 0 | 0 | 2 | 2 | 2 | 2 | 2 | 2 |

After (2 listed on 13 of 14 days; fewest ready packs waiting after day 3: 3):

| day | ai | idea | draft | council | approval | build | kit | sellable | listed | ready_waiting |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | up | 11 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | up | 14 | 2 | 2 | 4 | 4 | 4 | 4 | 2 | 2 |
| 3 | up | 8 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 3 |
| 4 | up | 8 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 3 |
| 5 | up | 7 | 5 | 5 | 2 | 2 | 2 | 2 | 2 | 4 |
| 6 | down | 6 | 5 | 2 | 2 | 2 | 2 | 2 | 2 | 5 |
| 7 | down | 4 | 3 | 3 | 0 | 0 | 0 | 0 | 2 | 3 |
| 8 | up | 7 | 4 | 4 | 2 | 2 | 2 | 2 | 2 | 5 |
| 9 | up | 14 | 2 | 2 | 4 | 4 | 4 | 4 | 2 | 7 |
| 10 | up | 11 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 8 |
| 11 | up | 6 | 1 | 1 | 2 | 2 | 2 | 2 | 2 | 8 |
| 12 | up | 5 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 7 |
| 13 | up | 2 | 2 | 2 | 1 | 1 | 1 | 1 | 2 | 5 |
| 14 | up | 4 | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 5 |

## Good AI, seed 11

Before (2 listed on 6 of 14 days; fewest ready packs waiting after day 3: 0):

| day | ai | idea | draft | council | approval | build | kit | sellable | listed | ready_waiting |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | up | 3 | 7 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 0 |
| 3 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 |
| 4 | up | 3 | 3 | 3 | 1 | 1 | 1 | 1 | 2 | 0 |
| 5 | up | 3 | 5 | 2 | 1 | 1 | 1 | 1 | 2 | 0 |
| 6 | down | 3 | 0 | 0 | 1 | 1 | 1 | 1 | 2 | 0 |
| 7 | down | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 8 | up | 3 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 |
| 10 | up | 3 | 1 | 1 | 2 | 2 | 2 | 2 | 1 | 0 |
| 11 | up | 2 | 0 | 0 | 1 | 1 | 1 | 1 | 0 | 1 |
| 12 | up | 3 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 1 |
| 13 | up | 3 | 1 | 1 | 2 | 2 | 2 | 2 | 2 | 1 |
| 14 | up | 3 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 1 |

After (2 listed on 13 of 14 days; fewest ready packs waiting after day 3: 3):

| day | ai | idea | draft | council | approval | build | kit | sellable | listed | ready_waiting |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | up | 10 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | up | 13 | 2 | 2 | 4 | 4 | 4 | 4 | 2 | 2 |
| 3 | up | 10 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 3 |
| 4 | up | 8 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 3 |
| 5 | up | 5 | 5 | 5 | 2 | 2 | 2 | 2 | 2 | 5 |
| 6 | down | 10 | 4 | 1 | 2 | 2 | 2 | 2 | 2 | 5 |
| 7 | down | 3 | 2 | 2 | 0 | 0 | 0 | 0 | 2 | 4 |
| 8 | up | 6 | 4 | 4 | 2 | 2 | 2 | 2 | 2 | 4 |
| 9 | up | 16 | 2 | 2 | 4 | 4 | 4 | 4 | 2 | 7 |
| 10 | up | 11 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 6 |
| 11 | up | 10 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 6 |
| 12 | up | 8 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 6 |
| 13 | up | 5 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 5 |
| 14 | up | 7 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 5 |

## Weak AI, seed 7

Before (2 listed on 4 of 14 days; fewest ready packs waiting after day 3: 0):

| day | ai | idea | draft | council | approval | build | kit | sellable | listed | ready_waiting |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | up | 3 | 7 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 |
| 3 | up | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 |
| 4 | up | 3 | 3 | 3 | 1 | 0 | 0 | 0 | 2 | 0 |
| 5 | up | 3 | 5 | 2 | 1 | 1 | 1 | 1 | 2 | 0 |
| 6 | down | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 7 | down | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 8 | up | 3 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9 | up | 3 | 0 | 0 | 2 | 2 | 2 | 2 | 0 | 1 |
| 10 | up | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 11 | up | 2 | 0 | 0 | 1 | 1 | 1 | 1 | 0 | 2 |
| 12 | up | 3 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 2 |
| 13 | up | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| 14 | up | 3 | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 2 |

After (2 listed on 13 of 14 days; fewest ready packs waiting after day 3: 0):

| day | ai | idea | draft | council | approval | build | kit | sellable | listed | ready_waiting |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | up | 6 | 7 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | up | 14 | 6 | 5 | 3 | 3 | 3 | 3 | 2 | 1 |
| 3 | up | 12 | 2 | 3 | 2 | 2 | 2 | 2 | 2 | 2 |
| 4 | up | 5 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 3 |
| 5 | up | 10 | 7 | 5 | 2 | 2 | 2 | 2 | 2 | 4 |
| 6 | down | 12 | 0 | 0 | 2 | 2 | 2 | 2 | 2 | 5 |
| 7 | down | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 2 | 4 |
| 8 | up | 4 | 3 | 3 | 0 | 0 | 0 | 0 | 2 | 3 |
| 9 | up | 6 | 5 | 5 | 1 | 1 | 1 | 1 | 2 | 2 |
| 10 | up | 9 | 6 | 6 | 1 | 1 | 1 | 1 | 2 | 1 |
| 11 | up | 6 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 1 |
| 12 | up | 10 | 4 | 4 | 1 | 1 | 1 | 1 | 2 | 0 |
| 13 | up | 13 | 3 | 3 | 4 | 4 | 4 | 4 | 2 | 3 |
| 14 | up | 6 | 4 | 4 | 2 | 2 | 2 | 2 | 2 | 3 |
