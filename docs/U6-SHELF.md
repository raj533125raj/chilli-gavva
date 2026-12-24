# U6: which products should a stranger see first

Read from the public shop page on 24 December 2026 (gumroad.com, seller page). Numbers are the pack numbers in the links.

First 8, in this order: they have a picture, fit January, and each does a different job.

| Place | Pack | What it is | Why here |
|---|---|---|---|
| 1 | 12 | Debt payoff | January: people start to plan their debts |
| 2 | 58 | Resume and job tracker | January: people look for a new job |
| 3 | 22 | Student goal planner | new term |
| 4 | 223 | Freelancer set-aside | end of the year, own records |
| 5 | 13 | Invoice | used every month |
| 6 | 39 | College rent | new term |
| 7 | 16 | Student expenses | new term |
| 8 | 15 | Order tracker | small shops |

The robot makes this list new every time from its own data: `/shelf` for the owner, `shelf.public_rows()` or
`python3 shelf.py --out shelf.json` for the website (pack, title, url; nothing else). Bundles and the family budget pack
move up by themselves when their picture is live.

One question to the owner: packs 90, 89 and 57 have the same name in the shop. Keep one and take the other two off?
`/shelf` asks it with two buttons. A pack that is part of a live bundle is never offered for taking off.

For the lead: the order of the Gumroad profile page is set by hand in the profile; no API field for it was found.
