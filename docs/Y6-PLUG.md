# The shop is a plug

`shop_plug.LIST` is everything the robot wants from a shop: 30 things. `gumroad_api.Client` does them for Gumroad.
Before, 13 calls in 8 files spoke Gumroad's own words by hand; now none does (tests/test_y6_plug.py reads the code).

Proof: `tools/sell_second_shop.py`, a stand-in shop with other habits (numbers as ids, money as text, words in one line, changes that show only at the
second look, sales two at a time).

| | First shop | Second shop |
|---|---|---|
| A month of 31 days, 8 products: book, words to the owner, prices, code, refund days | right | the same |
| Sales counted (10 sold, 1 went back) | 9 | 9 |
| Real packs in 5 days: listed / open with file, pictures and words | - | 8 / 8 |

An old, unused way in `publisher.py` could still have posted to the shop past every check. It is closed now.

What a real second shop still needs (not in this round): an account; a wider address check, because the link checks (`tg_listed`, `utm`, `site_health`,
`robot_visits`, `live_check` and others) accept only gumroad.com on purpose; the words for the owner that name Gumroad's buttons.
