# Build time, size and same file (T2-K-1, measured 23 Dec 2026 on the owner's Mac)

Limits: at most 30 seconds to build, ZIP at most 6 MB (the digital planner is excepted). Slower of two builds, three at a
time. "Same files" = a second build a second later gave the same bytes for every file inside the pack.

| Type | Seconds | ZIP in KB | Same files |
|---|---|---|---|
| planner | 1.8 | 1868 | yes |
| resume | 2.4 | 1053 | yes (job tracker repaired) |
| notion | 2.6 | 900 | yes (import file repaired) |
| study planner | 2.1 | 910 | yes |
| habit tracker | 2.1 | 930 | yes |
| recipe book | 2.1 | 905 | yes |
| dated planner | 2.2 | 1790 | yes |
| digital planner | 6.0 | 4829 | yes |
| baby tracker | 2.2 | 880 | yes |
| teacher planner | 2.3 | 886 | yes |
| small business log | 1.6 | 872 | yes |
| fitness planner | 1.9 | 884 | yes |
| kids chore pack | 1.6 | 872 | yes |
| wall art | 5.3 | 1556 | yes |
| event planner | 2.1 | 896 | yes |
| ADHD planner | 2.1 | 891 | yes |
| flashcards | 2.3 | 2238 | yes |
| email signature | 1.4 | 946 | yes |

The outer ZIP carried the clock time, so 0 of 18 were the same. The seven live packs are repaired here. For all other packs
chat T1 finds the repair in `old/T2-HANDOFF-same-file.patch` (tested on 7 types while applied, then undone). Left for T1:
`money_sheets.py` writes the clock time into `<name>-csv-tabs.zip`.
