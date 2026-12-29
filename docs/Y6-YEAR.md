# Y6-H and I: a year with everything ON, and a shop with 600 products

`python3 tools/sell_year.py` plays the money part on a stand-in shop. The buyers are made up: few visits at first, about one visit in a hundred buys,
about one sale in thirty goes back, more in January and from August to October, the shop is off for three days in May. **This is no forecast of sales.**

## The three slowest parts (computer seconds, 150 products, 8 runs, old and new code side by side)

| Part | before | after |
|---|---|---|
| page repairs | 24.6 | 13.6 |
| pictures | 9.3 | 4.2 |
| whole run | 7.1 | 4.9 |

What was slow: the database was opened about 7,000 times in one run, every page was compared with every other page word by word again and again, and the same page
was judged again although nothing had changed. Now a verdict is kept until the page, its file or a rule changes. The page repairs are 1.8 times as fast, not quite 2.
The evening cards ask the marketing switches 12 times for every product: `docs/Y6-HANDOFF-first_week.patch` stops that for products older than two weeks (not my file).

## 600 products and 50 sales a day: what did not fit any more

| What | Before | Now |
|---|---|---|
| Looking back over old sales (refunds) | stopped after 100 pages = 20 days, with an error message every day | goes on in the next run where it stopped |
| Questions to the shop in one run | 2,481 | 1,284 |
| Public shop page | from about 400 products too large, never renewed again | every shelf shows its newest ones and says how many more there are |
| Price table as a picture | 1080 x 44,590 points, Telegram takes at most 10,000 wide plus high | 60 rows a picture: `docs/Y6-HANDOFF-many_prices.patch` (not my file) |
| Changes a day | 3 | 3 (a rule, not a fault): with 600 products one round through the shop takes 200 days |

Written down, not repaired: one run needs about 21 computer seconds with 600 products, plus 1,284 answers of the shop. How long the real shop takes for that is not measured.
