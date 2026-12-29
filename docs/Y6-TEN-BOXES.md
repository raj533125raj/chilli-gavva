# The money part in ten boxes (for the lead)

One robot run goes from box 1 to box 10. All changes in the shop share one ledger: **at most 3 products changed and 2 new listings a day**.
New switches are OFF until the owner turns them on. The robot never moves money.

| | Box | What it does | Main files | Stops itself when | Played by |
|---|---|---|---|---|---|
| 1 | Idea and pack | makes a pack from a checked idea | supply, product_pipeline | the stock is full, no AI key answers | tools/sell_way.py |
| 2 | Truth gate | compares every sentence with the file; an untrue one goes | listing_truth, listing_lint, promise_check | a word has no proof in the file | tools/sell_shop_day.py |
| 3 | Listing | puts at most two packs a day into the shop, reads them back | gumroad_autolist, gumroad_api, shop_plug | an answer got lost: it looks first and never sends blindly again | tools/sell_way.py, sell_second_shop.py |
| 4 | Daily look | compares the shop with the robot's book; what a person changed stays | shop_day, `/shopday` | too many products missing at once: asks the owner | tools/sell_shop_day.py (62 + 60 cases) |
| 5 | Page repairs | words, search words, pictures, files | listing_repairs, shop_pictures, file_upgrade | an earlier write is not confirmed yet | tools/sell_peak.py, sell_year.py |
| 6 | Doors | pins, website, channel, video, Instagram, partners | pinterest_*, public_*, `/golive doors` | three failed days in a row: the door closes itself and says why | tools/sell_doors.py |
| 7 | Sales | reads sales and refunds, tells each one once | gumroad_sales, sale_sources | the shop does not answer: goes on in the next run | tools/sell_first_sale.py (40 + 40 cases) |
| 8 | After the sale | thank-you words and the review question as drafts; the owner sends them | aftersale_drafts, second_pack, review_* | the money went back | tools/sell_first_sale.py |
| 9 | Numbers | one truth for every page and for the accountant | money_count, money_card, `/money`, `/salesfile` | a number is not known: says "not known", never 0 | tools/sell_numbers.py |
| 10 | Rest and prices | what sells stays, what nobody opens rests; prices only with the owner's yes | shelf_rest, keep_or_stop, price_writer | sold in 180 days, in a bundle, has a live sample, fewer than 12 products | tests/test_y6_shelf_rest.py, test_y6_money_walls.py |

**Four gates** are measured on every day in `/golive`: G1 first sale (money_watch), G2 shop and book agree (shop_day), G3 days with two listings (listing_days),
G4 doors with proof (switch_board).

**Where to look when something is wrong:** the shop differs from the book -> `/shopday`; a door is silent -> `/golive doors`; two pages say different numbers ->
`python3 tools/sell_numbers.py`; an unconfirmed write -> `/fixes`.
