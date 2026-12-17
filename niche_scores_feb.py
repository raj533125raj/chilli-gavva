"""Q1-B-1: February season (Valentine's Day, wedding season planning, new-month self-care) product types, scored
with the same scorer as niche_scores (>= 25/35 only).

- Couples Savings Goals Tracker (Google Sheets / Excel; couples_budget builder; Budget Sheets Agent)
- Wedding Budget Planner (Google Sheets / Excel; Budget Sheets Agent)
- 2027 Self-Care Habit Tracker (printable dated PDF planner; 2027 Planners Agent) - no health claims

Timing: February listings must be ready before 20 Jan, so the ideas join their niche agent's topic pool from
15 Dec to 7 Feb only (SEASON_START..SEASON_END, owner time not needed: dates only). Each goes the normal path:
rules writer draft (proven_specs_q1) -> pre-check -> council -> OWNER APPROVAL -> build -> truth -> kit.
Nothing is built, listed or posted here. Keyword volumes are NOT verified (written in each reason).
"""
import datetime as dt
from pathlib import Path

import niche_scores

ROOT = Path(__file__).resolve().parent
DOC = ROOT / "docs" / "NICHE-SCORES-FEB.md"
SOURCE = "research-score-feb"
READY_BY = (1, 20)          # (month, day): a February pack should be ready to list before 20 Jan
SEASON_START = (12, 15)     # seeding window, inclusive, crosses the new year
SEASON_END = (2, 7)

CANDIDATES = [
    {"key": "couples_savings", "niche": "niche_budget_sheets", "category": "Templates", "format": "sheets",
     "audience": "couples",
     "idea": "Couples Savings Goals Tracker",
     "topic": "Google Sheets couples savings goals tracker for partners saving together for shared goals, with "
              "monthly contributions per partner and goal progress, ready before Valentine's Day",
     "demand_score": 20, "competition_score": 15, "fit_score": 25, "effort_score": 23,
     "reasons": {
         "demand": "Couples money planning rises around Valentine's Day and the new year; volume not verified.",
         "competition": "Many couples budgets exist; few track shared savings goals per partner; the live store has "
                        "only a shared-bills sheet.",
         "fit": "builder_couples_budget makes the real workbook with formulas.",
         "effort": "Existing builder and a proven spec (proven_specs_q1); no new code path.",
     }},
    {"key": "wedding_budget", "niche": "niche_budget_sheets", "category": "Templates", "format": "sheets",
     "audience": "engaged couples",
     "idea": "Wedding Budget Planner",
     "topic": "Google Sheets wedding budget planner for engaged couples with budget categories, vendors, deposit "
              "dates and a payment schedule",
     "demand_score": 21, "competition_score": 14, "fit_score": 24, "effort_score": 23,
     "reasons": {
         "demand": "Engagements peak in December-February and wedding budgets are planned right after; volume not "
                   "verified.",
         "competition": "Crowded on marketplaces; a plain planned-vs-paid sheet with a vendor deposit schedule is "
                        "still a clear job; the live store has no wedding product.",
         "fit": "The sheets builder makes the tabs from the proven spec.",
         "effort": "Proven spec + existing sheets builder.",
     }},
    {"key": "selfcare_2027", "niche": "niche_planners_2027", "category": "Printables", "format": "dated_planner",
     "audience": "adults",
     "idea": "2027 Self-Care Habit Tracker",
     "topic": "printable 2027 self-care habit tracker planner with a self-care habit list, a monthly self-care grid "
              "and a weekly reflection page for busy adults",
     "demand_score": 20, "competition_score": 14, "fit_score": 24, "effort_score": 23,
     "reasons": {
         "demand": "Self-care and habit planners sell in January-February (new month, Valentine's self-gifting); "
                   "volume not verified.",
         "competition": "Crowded; dated 2027 with a weekly reflection page narrows it. No health claims anywhere.",
         "fit": "The dated planner builder already exists; proven spec in proven_specs_q1.",
         "effort": "No new code path.",
     }},
]


def results(weights=None):
    return [niche_scores.score(c, weights) for c in CANDIDATES]


def in_season(now=None):
    """True from 15 Dec to 7 Feb (UTC date), the window in which February ideas are drafted."""
    day = (now or dt.datetime.now(dt.timezone.utc)).date()
    key = (day.month, day.day)
    return key >= SEASON_START or key <= SEASON_END


def ready_by(now=None):
    """The 'ready before' date for the coming February (20 Jan of the next February's year)."""
    day = (now or dt.datetime.now(dt.timezone.utc)).date()
    year = day.year + 1 if day.month >= 3 else day.year
    return dt.date(year, *READY_BY)


def seeds_for(niche, weights=None):
    import workforce
    return [row["topic"] for row in results(weights)
            if row["passed"] and row["niche"] == niche and not workforce.off_limits(row["topic"])]


def seed(db_path=None, now=None):
    """In season only: put each passing February idea into its niche agent's topic pool once. Returns the count."""
    if not in_season(now):
        return 0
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
    lines = ["# Niche scores — February season (Q1-B-1)", "",
             "Same scorer as docs/NICHE-SCORES-DEC.md (`scout.score_candidate`, /35 = round(total x 35 / 100), "
             "pass 25/35). Ideas join their niche agent's pool from 15 Dec to 7 Feb so the packs can be ready "
             "before 20 Jan; every draft still needs the owner's approval. Keyword volumes are NOT verified.", ""]
    for row in results():
        lines += [f"## {row['idea']}", "",
                  f"- Score: **{row['score_35']}/35** ({row['total_score']}/100) — "
                  + ("PASS: goes to the factory as a normal draft" if row["passed"] else "below 25/35: not built"),
                  f"- Niche agent: `{row['niche']}`, format `{row['format']}`",
                  f"- Topic: {row['topic']}"]
        lines += [f"- {k.title()} {row[k + '_score']}/25: {row['reasons'][k]}"
                  for k in ("demand", "competition", "fit", "effort")] + [""]
    lines += ["Record-keeping tools only: no financial advice, no health or medical claims.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    if "--doc" in sys.argv:
        DOC.write_text(doc_text(), encoding="utf-8")
    for row in results():
        print(f"{row['score_35']}/35 {'PASS' if row['passed'] else 'no'}  {row['idea']}")
