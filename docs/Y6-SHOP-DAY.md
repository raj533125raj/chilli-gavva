# Shop and robot book: sixty differences

Played by `python3 tools/sell_shop_day.py` on a stand-in shop: 61 of 61 right.

| # | Difference | Result |
|---|---|---|
| 1 | a product deleted by hand | right |
| 2 | a deleted product that the list still shows as deleted | right |
| 3 | the free sample deleted by hand | right |
| 4 | a bundle deleted by hand | right |
| 5 | a product switched off by hand | right |
| 6 | a bundle switched off by hand | right |
| 7 | switched off, and the owner wants it back | right |
| 8 | two products deleted on one day | right |
| 9 | six products missing at once: nothing is believed | right |
| 10 | six products missing, and the owner says it is true | right |
| 11 | deleted by hand, and the owner wants it back | right |
| 12 | switched on again by hand after /unlist | right |
| 13 | a true new name by hand stays | right |
| 14 | a bundle renamed by hand stays | right |
| 15 | a name by hand, and the owner wants the old one | right |
| 16 | a name by hand that the files do not hold | right |
| 17 | a name changed by hand twice | right |
| 18 | two of the robot's products get one name by hand | right |
| 19 | the owner copies a product: same name twice | right |
| 20 | a product of the owner's own | right |
| 21 | a higher price by hand stays | right |
| 22 | a lower price by hand stays | right |
| 23 | a bundle price by hand stays | right |
| 24 | a price by hand, and the owner wants the old one | right |
| 25 | another currency by hand | right |
| 26 | made free by hand | right |
| 27 | true words added by hand stay | right |
| 28 | the page text emptied by hand | right |
| 29 | a page that says something the file does not hold | right |
| 30 | words by hand, and the owner wants the old ones | right |
| 31 | a pack without search words | right |
| 32 | a bundle without search words | right |
| 33 | the free sample without search words | right |
| 34 | search words with a brand and far too long | right |
| 35 | other true search words by hand | right |
| 36 | a pack without a category | right |
| 37 | a bundle without a category | right |
| 38 | the file is gone, the file switch is OFF | right |
| 39 | the file is gone, the file switch is ON | right |
| 40 | the file is gone, the owner says /shopday back | right |
| 41 | the file of a bundle is gone, the switch is ON | right |
| 42 | another file by hand stays | right |
| 43 | another file by hand, and the owner wants the old one | right |
| 44 | a second file added by hand stays | right |
| 45 | file gone, but the robot's copy is not the promised one | right |
| 46 | a pack without pictures | right |
| 47 | one picture deleted by hand | right |
| 48 | a bundle without a picture | right |
| 49 | both bundles without a picture | right |
| 50 | the free sample without pictures | right |
| 51 | the small square picture is gone | right |
| 52 | the refund rule changed by hand against the owner's own choice | right |
| 53 | the launch code deleted by hand | right |
| 54 | a launch code that ends as promised | right |
| 55 | the launch code made longer by hand | right |
| 56 | a code by hand that never ends | right |
| 57 | a new address by hand | right |
| 58 | the shop does not answer for two days | right |
| 59 | one product does not answer for a day | right |
| 60 | hidden on the shop page by the shop | right |
| 61 | nothing is different | right |

First round on 30 December 2026: 52 of 61 right. Repaired since then:

- One lost shop answer while a "Goes well with" line or a second title was written stopped every page repair from that day on: the ledger row
  held a plain word that the daily check could not read. Now it can, and both writers save what a later look can confirm.
- A bundle or a free sample without search words or without a category stayed like that for ever.
- Pictures that disappeared from a pack whose listing cannot be built again did not come back. Now the pack's own pictures return, only while
  its file is still the one that was uploaded.
- The robot replaced untrue words on a page without telling the owner whose words they were. Now he hears it once.

Not checked: the real shop. How it shows a deleted product, a product without a file or a changed address is taken from its public code and
from the robot's own client.

## Sixty more: two things changed by hand on one day

`python3 tools/sell_shop_day.py --sixty`. First round: 42 of 60 right, now 60 of 60. Two robot faults, both repaired:

- A true sentence that a person added to a page with a short text was taken away again, because the robot thought "details are missing" although all its own lines stood there.
- A repair that had worked once was never done a second time. When somebody emptied the search words again, they stayed empty for ever. Now the same repair may come
  back after seven days, never sooner, so nothing can go round in a loop.

The other reds were mistakes of the rehearsal (names that the files do not back, codes that are read only once a week).
