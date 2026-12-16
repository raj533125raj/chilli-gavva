"""P1-I-1: two more January product types, scored with the same scorer as niche_scores (>= 25/35 only).

- 2027 Habit Tracker (printable dated planner, 2027 Planners Agent)
- Sinking Funds Savings Tracker (Google Sheets / Excel workbook, Budget Sheets Agent)
The job's other example, a meal + grocery budget, is NOT taken: food topics are off-limits for this robot.

A passing idea goes once into its normal niche agent's topic pool (source 'research-score-jan'); the agent's
rules writer turns it into a draft from the proven specs (proven_specs_p1), and that draft goes through the
pre-check, the council and the owner's approval like every other draft. Nothing is built or listed here.

Evidence: January demand for new-year habit tracking and savings planning is a yearly pattern; keyword volumes
are NOT verified. No advice: the savings tracker is a record-keeping sheet, not financial advice.
"""
from pathlib import Path

import niche_scores

ROOT = Path(__file__).resolve().parent
DOC = ROOT / "docs" / "NICHE-SCORES-JAN.md"
SOURCE = "research-score-jan"

CANDIDATES = [
    {"key": "habit_2027", "niche": "niche_planners_2027", "category": "Printables", "format": "dated_planner",
     "audience": "adults",
     "idea": "2027 Habit Tracker",
     "topic": "printable 2027 habit tracker planner with a monthly habit grid, a weekly check-in page and a "
              "year-end review page for adults building new habits in the new year",
     "demand_score": 21, "competition_score": 13, "fit_score": 24, "effort_score": 22,
     "reasons": {
         "demand": "New-year habit tracking peaks in late December and January every year; volume not verified.",
         "competition": "Crowded: many habit trackers exist; few are dated 2027 with a weekly check-in and a "
                        "year-end review in one file.",
         "fit": "The dated planner builder and the habit builder already exist; a proven spec is in "
                "proven_specs_p1.",
         "effort": "No new code path: proven spec + existing builder.",
     }},
    {"key": "sinking_funds", "niche": "niche_budget_sheets", "category": "Templates", "format": "sheets",
     "audience": "families",
     "idea": "Sinking Funds Savings Tracker",
     "topic": "Google Sheets sinking funds savings tracker for families saving for yearly costs such as holidays, "
              "car repairs and school fees, with a how-to-use tab",
     "demand_score": 19, "competition_score": 15, "fit_score": 25, "effort_score": 23,
     "reasons": {
         "demand": "Savings goals are a common January plan; 'sinking funds' is an established search phrase; "
                   "volume not verified.",
         "competition": "Fewer sheet trackers than for plain budgets; the live store has none.",
         "fit": "builder_sinking_funds makes the real workbook with formulas.",
         "effort": "Existing builder and proven spec; no new code.",
     }},
]


def results(weights=None):
    return [niche_scores.score(c, weights) for c in CANDIDATES]


def seeds_for(niche, weights=None):
    import workforce
    return [row["topic"] for row in results(weights)
            if row["passed"] and row["niche"] == niche and not workforce.off_limits(row["topic"])]


def seed(db_path=None, now=None):
    """Put each passing January idea into its niche agent's topic pool once. Returns how many were added."""
    import datetime as dt
    import niche_topics
    try:
        import niche_weights
        weights = niche_weights.weights(db_path)
    except Exception:
        weights = None
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    conn = niche_topics.connect(db_path)
    added = 0
    try:
        for niche in sorted({c["niche"] for c in CANDIDATES}):
            for idea in seeds_for(niche, weights):
                added += conn.execute("INSERT OR IGNORE INTO niche_topics (niche, idea, status, source, ts) "
                                      "VALUES (?, ?, 'new', ?, ?)", (niche, idea, SOURCE, stamp)).rowcount
        conn.commit()
    finally:
        conn.close()
    return added


def doc_text():
    lines = ["# Niche scores — January types (P1-I-1)", "",
             "Same scorer as docs/NICHE-SCORES-DEC.md (`scout.score_candidate`, /35 = round(total x 35 / 100), "
             "pass 25/35). A passing idea becomes a normal niche-agent topic; the draft still needs the owner's "
             "approval. Keyword volumes are NOT verified. Meal + grocery budget was not taken: food is off-limits.", ""]
    for row in results():
        lines += [f"## {row['idea']}", "",
                  f"- Score: **{row['score_35']}/35** ({row['total_score']}/100) — "
                  + ("PASS: goes to the factory as a normal draft" if row["passed"] else "below 25/35: not built"),
                  f"- Niche agent: `{row['niche']}`, format `{row['format']}`",
                  f"- Topic: {row['topic']}"]
        lines += [f"- {k.title()} {row[k + '_score']}/25: {row['reasons'][k]}"
                  for k in ("demand", "competition", "fit", "effort")] + [""]
    lines += ["The savings tracker is a record-keeping sheet: no financial advice.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    if "--doc" in sys.argv:
        DOC.write_text(doc_text(), encoding="utf-8")
    for row in results():
        print(f"{row['score_35']}/35 {'PASS' if row['passed'] else 'no'}  {row['idea']}")
