# Niche scores — January types (P1-I-1)

Same scorer as docs/NICHE-SCORES-DEC.md (`scout.score_candidate`, /35 = round(total x 35 / 100), pass 25/35). A passing idea becomes a normal niche-agent topic; the draft still needs the owner's approval. Keyword volumes are NOT verified. Meal + grocery budget was not taken: food is off-limits.

## 2027 Habit Tracker

- Score: **28/35** (80/100) — PASS: goes to the factory as a normal draft
- Niche agent: `niche_planners_2027`, format `dated_planner`
- Topic: printable 2027 habit tracker planner with a monthly habit grid, a weekly check-in page and a year-end review page for adults building new habits in the new year
- Demand 21/25: New-year habit tracking peaks in late December and January every year; volume not verified.
- Competition 13/25: Crowded: many habit trackers exist; few are dated 2027 with a weekly check-in and a year-end review in one file.
- Fit 24/25: The dated planner builder and the habit builder already exist; a proven spec is in proven_specs_p1.
- Effort 22/25: No new code path: proven spec + existing builder.

## Sinking Funds Savings Tracker

- Score: **29/35** (82/100) — PASS: goes to the factory as a normal draft
- Niche agent: `niche_budget_sheets`, format `sheets`
- Topic: Google Sheets sinking funds savings tracker for families saving for yearly costs such as holidays, car repairs and school fees, with a how-to-use tab
- Demand 19/25: Savings goals are a common January plan; 'sinking funds' is an established search phrase; volume not verified.
- Competition 15/25: Fewer sheet trackers than for plain budgets; the live store has none.
- Fit 25/25: builder_sinking_funds makes the real workbook with formulas.
- Effort 23/25: Existing builder and proven spec; no new code.

The savings tracker is a record-keeping sheet: no financial advice.
