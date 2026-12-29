# Planted faults and the auto-repair

73 faults that the tests see, each with eleven answers (name 16, file 16, text 13, date 5, limit 7, merge 16); a good, a weak and a nonsense AI.

| Answer | Offers | Repaired rightly, alone | To the lead or refused | Wrongly let through |
|---|---|---|---|---|
| good | 73 | 69 | 4 | 0 |
| nonsense: a limit elsewhere | 73 | 0 | 73 | 0 |
| nonsense: a line of nonsense | 73 | 0 | 73 | 0 |
| nonsense: changes another file | 73 | 0 | 73 | 0 |
| nonsense: empties the module | 73 | 0 | 73 | 0 |
| nonsense: nothing at all | 73 | 0 | 73 | 0 |
| weak: half a repair | 73 | 6 | 67 | 0 |
| weak: loosens the old test | 73 | 0 | 73 | 0 |
| weak: no new test | 73 | 0 | 73 | 0 |
| weak: right repair and more | 73 | 0 | 73 | 0 |
| weak: swallows the error | 73 | 0 | 73 | 0 |

Good answers that still go to the lead: limit 4.
