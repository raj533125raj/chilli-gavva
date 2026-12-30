# Y6-J: the robot can never move money

`tests/test_y6_money_walls.py` (12 tests, about 5 seconds) reads every Python file of the robot and then makes 60 tries to get around the rules.

| Rule | How the test knows |
|---|---|
| The shop client cannot refund, pay out, transfer or charge | every sending call of `gumroad_api.py` is listed; the only one with "refund" is the refund rule of the page |
| No file speaks to a bank or a payment company | every address in the code is read |
| A price has one door | only `price_writer.py` sends it, only a page the owner uses can say yes, `set_fields` refuses every price word |
| The refund rule has one door | only `refund_choice.py` sends it, only `/refund` chooses it |

The 60 tries: 15 strangers and other words, 5 old buttons, 12 wrong numbers, 8 broken answers of the shop, 5 switches and limits, 7 refund words, 8 messages of buyers.

Found and closed: a price that was not a whole number of cents was accepted as "yes" and would have waited for ever; `set_fields` could have carried a price.

What the test cannot show: what a person does by hand in the shop.
