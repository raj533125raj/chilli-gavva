# New Year peak, day by day

`python3 tools/sell_peak.py`, stand-in shop, 26 live products that ALL need a new file, a true name, new pictures and the refund days (the worst case).
The owner's four yes-buttons on the first day: /autofiles on, /pics sheet approve, /newyear, /refund. Names need no button.

| | Before | Now |
|---|---|---|
| Yes on 26 December: all 26 finished | 14 January | 3 January |
| Yes on 31 December: all 26 finished | not by 15 January (6 left) | 8 January |
| Days on which one product takes a place | 2 to 3 | 1 |

Why it was slow: names went in the shop's order, files in another, and the page text was written before the new file arrived. Now the file goes first, then
name, text and pictures of the SAME product on the same day, and the pages people open most come first (`money_count.busiest`). Still at most three products a day.

The code NEWYEAR2027 works from 26 December, 00:00 UTC, to 11 January, 12:00 UTC; our own words about it stop half a day earlier.

![Calendar](y6-pictures/new-year-calendar.png)

Not checked: how many of the real 26 still need a new file, name or picture.
