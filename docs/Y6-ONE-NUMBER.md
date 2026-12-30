# One place counts, the others ask it

`python3 tools/sell_numbers.py --months 1000 --jobs 3` plays 1,000 random months on a stand-in shop: paid, free, test and gift orders, samples, bundle
parts, products made by hand, refunds weeks later, sales at midnight, days without a number, our own page reads. No network.

| | Before | Now |
|---|---|---|
| Months with a difference between two pages | not measured page by page; 16 kinds of difference found by reading the code | 0 of 1,000 on the pages of this branch |
| Pages that wait for `docs/Y6-HANDOFF-one-number.patch` | 3 (sales by channel, price advice, Sunday visits) | 0 differences in 8 months with the patch in |

- `money_count.py` says what a sale, a day, a week and a visit are. Not counted = `None`, never 0.
- `gumroad_sales.counts` keeps the sales; every page asks one of the two.
- Checked pages: /money (1, 7, 30 days and visits), "how many sold?", /sales (today, week, month), score line, daily list, evening card, the after-sale card, /keep,
  sell test, health page. With the patch also: sales by channel, price advice, Sunday visits.
- `/salesfile` (private, owner's chat only): two table files for the accountant. Sales, shop fees and refunds per month and per sale, only from the shop's
  list. A refund stands in the month the robot saw it. The amount of a part refund is "not known", because the shop's list does not tell it.

Not checked: real sales. There was none yet.
