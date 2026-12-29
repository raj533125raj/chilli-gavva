# The first sale, forty times

Played with `tools/sell_first_sale.py`: 40 of 40 cases right.

| | Case | Result |
|---|---|---|
| 1 | opened the page, nothing more | right |
| 2 | left at the checkout | right |
| 3 | bought | right |
| 4 | bought twice | right |
| 5 | two products in one order | right |
| 6 | a bundle, its parts listed without a price | right |
| 7 | a bundle, its parts listed with a share | right |
| 8 | a free sample, two days later a sale | right |
| 9 | a code used | right |
| 10 | a code for the whole price | right |
| 11 | a sale after the code ended | right |
| 12 | another currency | right |
| 13 | tax added by the shop | right |
| 14 | refund on the same day | right |
| 15 | refund before the robot saw the sale | right |
| 16 | refund after 20 days | right |
| 17 | refund after 70 days | right |
| 18 | a part of the money back | right |
| 19 | dispute, then won | right |
| 20 | dispute, lost | right |
| 21 | a gift | right |
| 22 | a buyer without a name or source | right |
| 23 | a sale while the robot is off for a day | right |
| 24 | a sale the shop shows two days late | right |
| 25 | the shop's visitor number is later than the sale | right |
| 26 | a sale in the night | right |
| 27 | the owner looks at the sell test first | right |
| 28 | the phone's answer got lost | right |
| 29 | no phone for a day | right |
| 30 | the shop is down for a day | right |
| 31 | seven sales in one day | right |
| 32 | six sales of one product at once | right |
| 33 | a school buys 20 copies | right |
| 34 | a product the owner made by hand | right |
| 35 | a buyer from a pin | right |
| 36 | a buyer from the website | right |
| 37 | the same buyer comes back | right |
| 38 | two sales around midnight | right |
| 39 | two sales around the end of the year | right |
| 40 | money back, then another sale | right |

Before the repairs of 29 December 2026 28 of 40 were right. What was wrong, and is repaired now:

- A sale in the Indian night, or while Telegram was down, or after the owner opened the sell test, used up the "first sale" message without showing it.
- Six sales of one product were told over five days; now the first is told alone and three or more others come together in one message.
- Money that went back was never told, its drafts kept waiting, and the sell test kept the sale. Now one evening line says it and every number follows.
- A refund or lost dispute later than 60 days was never seen; once a week the robot now reads 200 days back.
- The parts of a bundle would count as sales of their own when the shop gives them a price.
- A sale of a product that the owner made by hand was not counted and not told.

Field names come from the shop's public code (github.com/antiwork/gumroad, sales_controller.rb and purchase.rb, read on 29 December 2026). Not proven there: whether
the parts of a bundle carry a price, so both ways are played. Not checked: a real sale, real Telegram.

Forty further cases (`--forty`): New Year codes at the turn of the year, a code of last year, buyers from India, a school that buys 20 or gives them back, money back
while the robot, the shop or the phone is off, a sale every hour. All 40 were right without a change of the robot; two reds were mistakes of the rehearsal itself.
