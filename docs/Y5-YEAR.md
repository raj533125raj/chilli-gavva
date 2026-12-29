# A year in one hour

30 December 2026. Played with `python3 tools/safety_year.py`: the robot's own code with patch y6, a fake outside world, 1 June 2027 to 31 May 2028.

**In it:** five runs a day (real: about fifty), all parts on, 40 sales, 4 refunds, every week another service in trouble for one to nine runs, a dead Pinterest key for three days, seven days without any internet, New Year, 29 February 2028. Trouble as often as in the book of failures: 125 of 1,830 runs did not start (53), died in the middle (22) or could not save (50).

| | First year | After the repairs |
|---|---|---|
| Days without one good run, outside the week without internet | 0 | 0 |
| Good runs that crashed afterwards because of an earlier failure | 0 | 0 |
| Most lost runs in a row | 2 (two failures one after the other) | 2 |
| Products twice in the shop, pins twice | 0, 0 | 0, 0 |
| **Sales the robot never knew of** | **not looked at; only 11 counted** | **0 of 40** |
| Paid sales, not refunded: counted | 11 (how many there were was not measured) | 17 of 17 |
| Same sale told twice | not looked at | 1 (the run that told it could not save) |
| Owner told about the dead key | no | yes, once, evening card |
| Messages: in the year, most in one day | 717, 4 | 724, 4 |
| Messages in the quiet hours | 0 | 0 |
| 29 February 2028, 1 January 2028 | normal | normal |
| Database | 852 to 1,332 KB | 844 to 1,196 KB |

**Goal "never more than one run lost per failure": reached.** Every failure cost its own run and no later one.

## What the year found

1. **The robot forgot its own product.** A run listed it and could not save. The shop had it, the robot did not know it: sales never counted, never told. Now it knows it again (`safety_adopt.py`, needs patch y6).
2. **The message about a dead key never reached the owner.** It was sent, but the message filter only counted it. Now it stands on the evening card; with patch y3 always in the first place, because on a full card it could wait behind "+N /more" day after day.

## What it does not show

Only three packs were ready, so the shelf stays at six products. The outside world is made up: real answers of the shop can differ. The posting part ran once a day. How long a real GitHub machine needs is not measured.
