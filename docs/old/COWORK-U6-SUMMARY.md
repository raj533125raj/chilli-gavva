# COWORK-U6: shop money

1. **What a visitor sees now:** nothing new yet. The robot changes the shop only after this branch is merged, and every new switch is off.
2. **Prices:** `/prices` shows one table with advice from the real files. One yes changes at most 3 products a day; undo brings the old price back.
3. **New things to sell:** three "Start 2027" kits (money, job, study) from packs we already have, and a free January kit that leads to a full pack.
   After the merge the robot lists the kits by itself like other bundles, when `/autolist` is on; the January kit waits for `/samples on`.
4. **Second pack:** `/second on` puts one honest "next pack" line in new files. `/second yes 10` makes a code that only buyers get in their receipt.
5. **Order in the shop:** `/shelf` lists the 8 products to show first, and asks one question about three packs with the same name.
6. **Every Sunday:** `/keep` gives one decision per product. Under 100 real visits it says "too early" and how many are missing.
7. **Every day:** `/money` is one private card: visitors, checkouts, sales, second sales, best product and one next step. An unknown number is "?", never 0.
8. **Two shop features, off:** `/extras facts on` (a small facts table on product pages) and `/extras auto on` (the New Year code needs no typing).
9. **The owner decides:** the prices, the New Year percent, the second-pack percent, the packs with one name, and both extras.
10. **Not checked:** the real Gumroad account, the real Telegram chat and a real checkout. Everything was tested with a fake shop, including a whole month. Views per product come only from the store or from numbers the owner pastes.

For the lead: apply `docs/old/U6-HANDOFF-autolist.patch` (without it the season kits wait behind single packs) and
`docs/old/U6-HANDOFF-next-step.patch` (without it the "next pack" line is in no file). For U3: `docs/old/U6-HANDOFF-january-kit.md`.
The number of command files in `tests/test_cxg_reply_style.py` is now 64; other chats that add commands must add theirs.
The `/help` list is full: one or two more commands and it no longer fits in one Telegram message, so `tg_menu.py` needs a shorter list.
Pictures: `docs/old/u6-pictures/` (4 files).
