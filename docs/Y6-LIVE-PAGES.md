# The shop as a buyer sees it, 30 December 2026

Read once from the public pages, without login: `https://rajster3184.gumroad.com/` and each `/l/<page>` below. The shop shows **34** products, not 26.
The files themselves are not in this folder, so "file" means the list of files and the size that the page itself shows. **Not checked: the inside of the files.**

| Page | What a buyer notices |
|---|---|
| pack-294 | good: 8 pictures, 8 tabs, guide in A4 and Letter |
| pack-295 (sample) | good |
| pack-285 | good: 12 tabs, filled example |
| pack-177 | text says "expense and receipt **t** spreadsheet" |
| pack-42 | title says time-block planner, the file has one work tab: Income Log |
| pack-34 | title is fine, text speaks of a "remote team" |
| pack-8 | good words, small file |
| pack-250 | good: 4 pages, A4 and Letter |
| pack-223 | good words, small file |
| pack-167 (bundle) | good, lists three packs |
| pack-165 (bundle) | good, lists four packs |
| pack-110 | title starts with "**and** Small Online Shop Owners Pack", text "An and small online ..."; one work tab: Income Log |
| pack-36 | good words, small file |
| pack-39 | a tab is called "Dashboard 2"; "Kit with Tracker" in one title |
| pack-37 | a tab is called "Dashboard 2" |
| pack-31 | title says "Owners Expense Tracker", the file is about pet care |
| pack-90 | good words, small file |
| pack-35 | title says event budget, the only work tab is a vendor list |
| pack-89 | good words, small file |
| pack-32 | good: dashboard, list, calendar |
| pack-57 | good words, small file |
| pack-17 | good: 5 tabs |
| pack-58 | old text, no square picture |
| pack-16 | old text, no square picture, "Students Expense" |
| pack-56 | old text, no square picture |
| pack-15 | old text, no square picture |
| pack-150 (sample) | **no picture at all**, name cut: "Organizing Job App" |
| pack-13 | old text, no square picture |
| pack-30 | old text, no square picture, title without a clear thing |
| pack-143 (sample) | **no picture at all** |
| pack-142 (sample) | **no picture at all**, name cut: "Organizing Dail" |
| pack-22 | old text, no square picture |
| pack-12 | good: debts, payments, summary |
| lbfcae (made by the owner) | good: 14 pages, A4 and Letter |

In numbers: 3 of 34 pages have no picture, 10 have no square picture, 8 still have the old text, 23 paid files are smaller than 12 KB, no page shows a refund rule.

Repaired in the robot now: its own word rules did not see "and Small ...", "An and small ..." and "receipt t spreadsheet". They do now (`listing_truth.title_shape`,
`listing_lint.garble_issues`), so these pages go into the daily repairs. The cut sample names were made by older code; new names are cut between words.
No page was changed by this work: the robot changes at most 3 products a day, after the merge.

What only the owner can do: choose the refund rule (`/refund 14`), then every page shows it.
