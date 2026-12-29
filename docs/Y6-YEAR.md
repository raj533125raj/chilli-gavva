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

## The whole year: 365 days, 31 products

| What | Measured |
|---|---|
| One run, first and last day (computer seconds) | 1.4 and 1.2; the slowest 2.1 |
| Robot database | 644 KB, at the end 1,692 KB (about 3 KB a day; the biggest table is pack_numbers with 10,730 rows) |
| Messages | 742 in a year, at most 3 a day, at most 5 lines |
| Products changed on one day | at most 3 |
| Weekly keep-or-stop decisions | 30 |
| Problems | on the three days without the shop the picture step ended with an error, 6 times |

The year does not get slower and nothing grows without an end that matters: at this speed the database needs ten years for about 12 MB.

## 600 products and 50 sales a day: what did not fit any more

| What | Before | Now |
|---|---|---|
| Looking back over old sales (refunds) | stopped after 100 pages = 20 days, with an error message every day | goes on in the next run where it stopped |
| Questions to the shop in one run | 2,481 | 1,284 |
| Public shop page | from about 400 products too large, never renewed again | every shelf shows its newest ones and says how many more there are |
| Price table as a picture | 1080 x 44,590 points, Telegram takes at most 10,000 wide plus high | 60 rows a picture: `docs/Y6-HANDOFF-many_prices.patch` (not my file) |
| Changes a day | 3 | 3 (a rule, not a fault): with 600 products one round through the shop takes 200 days |

Written down, not repaired: one run needs about 21 computer seconds with 600 products, plus 1,284 answers of the shop. How long the real shop takes for that is not measured.

## The year again with half of the views

| What | Full views | Half |
|---|---|---|
| Sales in the year (made-up buyers) | 12 | 9 |
| Computer seconds of one run, first and last day | 1.4 and 1.2 | 1.5 and 1.4 |
| Messages, most in one day | 742, 3 | 739, 3 |
| Weekly keep-or-stop decisions | 30 | 30 |
| Products changed on one day, most | 3 | 3 |

Nothing in the robot leans on many visitors. The number of sales is luck at this size and proves nothing.

## A month in which every second answer of the shop is slow

`python3 tools/sell_slow_shop.py` (34 products, two runs a day; the workflow cuts the step after 300 seconds; the clock is made up).

| Every second answer takes | Before: runs cut | Now: runs cut (31 days) | Days with listing and sales | Longest run |
|---|---|---|---|---|
| 10 seconds | 12 of 16 | 0 of 62 | 31 of 31 | 206 s |
| 20 seconds | 16 of 16, no listing, no sales | 0 of 62 | 31 of 31 | 244 s |

Old pages may now use 120 seconds and then stop; today's listing and the sales always come. The price: in such a month the daily look at all pages is never finished on
one day, so the gate for shop and book waits. The look now starts with the product nobody looked at for the longest time. After 12 days every product had been looked at;
the oldest look was one day old (10 seconds) and eight days old (20 seconds).
