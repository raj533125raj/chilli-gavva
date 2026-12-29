# The way of a pack: from the idea to the shop

Played with `python3 tools/sell_way.py` on a stand-in shop with a stand-in AI, 30 December 2026. The real shop and the real AI were not used.

## The map

idea and Draft -> AI council -> 24-hour rule or the owner's yes -> files built -> kit checked -> ready -> listed.
Every pack stands in exactly one of 16 places (`listing_days.MAP`); each place has a longest time, one who acts and one plain sentence for the owner.

| Day | What happens |
|---|---|
| 1 | idea, Draft and council |
| 2 | approval after 24 hours, files, kit; listed on the same day when a place is free |
| after two weeks | a ready pack waits 4 to 9 days, because only two a day may be listed |

## Two listings a day

| Run | Days with two listings | Fewest ready packs waiting after day 4 |
|---|---|---|
| 14 days, three seeds, 25 listed in each | 12 of 14 | 3 or 4 |
| 16 days with days without AI | 14 of 16 | 0 |
| long run, days 1 to 35 | 33 of 35 | 2, and at the end those were the two that could never be listed |
| long run, days 36 to 41 | 0 of 6 | the same two |

The long run was planned for 60 days and stopped by me on day 41, because its made-up ideas were used up: 59 of 63 had been used, and the other 4 were too similar to them.
**So 60 days in a row are not proven.** How long the real AI finds new ideas can only be seen in the real run.

## Repaired because of the long run

Three of 82 approved Drafts had a name the shop step refuses every time ("sale" and "cost" are money words, "prescription" is a medical word).
Two of them were built, refused every day and counted as good stock. Now:
- the name is asked before the build, with the same rules. None of the 54 listed Drafts that have a name line would have been stopped by this.
  An approved Draft with such a name is set to rejected, with the reason in plain words;
- a pack whose listing text is refused shows its reason and is no longer counted as stock.

## Why the packs of docs/V6-MONTH.md never reached the shop

- "same title as another listing" (two packs): the pack now gets another true title from its own files.
- "buyer word not in the pack: Adults" (one pack): the word that nothing in the files proves goes away.
- Other reasons a Draft stops, and rightly: the idea is already there, the approval limit of the day, too similar, the title is not concrete, the checker says no.

## How long does each step take, and what waits for what?

Computer seconds, five stand-in days with 8 listings; answers of the AI and the shop are not in these numbers.

| Step | Middle | Slowest |
|---|---|---|
| build the files of one product | 2.2 | 3.8 |
| write and check one listing text | 0.3 | 0.3 |
| find out what may be listed | 1.1 | 2.8 |
| the whole listing step of a run | 1.5 | 15.1 |
| the whole building step of a run | 0.1 | 26.0 |

The computer is not what a listing waits for. It waits 24 hours for the approval rule and then for one of the two places of the day.
One listing text was written about 14 times for each listing (110 times for 8), because every check reads it again. That costs about 3.3 seconds a listing and was left as it is.
