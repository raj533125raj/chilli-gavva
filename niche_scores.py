"""CTJ-1: score the two products the 9 Dec research asked for, with the EXISTING scout scorer.

scout.score_candidate adds four factors of 1-25 (demand, competition, fit, effort = /100). The research uses a
35-point scale, so a score is also shown as round(total * 35 / 100). Only an idea with >= 25/35 goes to the factory:
it is put once into its normal niche agent's topic pool (niche_scout.run -> seed), so the robot drafts it on that
agent's night and the draft goes through the normal owner approval. Nothing is listed or built directly.

Evidence (local, 9 Dec): .jobs/cowork/keywords-family-budget.md and keywords-adhd-focus-planner.md each list 30 buyer
and problem keywords (search volume NOT verified); competitor pages exist for both (counts not measured); both
formats already have a real builder. No medical claims: the focus planner is a planning tool only.

    python3 niche_scores.py            # print the scores
    python3 niche_scores.py --doc      # rewrite docs/NICHE-SCORES-DEC.md
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOC = ROOT / "docs" / "NICHE-SCORES-DEC.md"
PASS_35 = 25

CANDIDATES = [
    {"key": "family_budget", "niche": "niche_budget_sheets", "category": "Templates", "format": "sheets",
     "audience": "families",
     "idea": "Family Monthly Budget Spreadsheet",
     "topic": "true monthly family budget spreadsheet: income, fixed bills, spending categories, a monthly "
              "plan-vs-actual tab and a 12-month annual view, for families who want one clear household budget",
     "demand_score": 21, "competition_score": 12, "fit_score": 25, "effort_score": 22,
     "reasons": {
         "demand": "30 buyer / problem keywords in the research (family budget spreadsheet, household budget "
                   "template, monthly budget template ...); volume not verified.",
         "competition": "Crowded: many family budget templates exist; the live store has none that is a TRUE "
                        "monthly family budget (the 'Families Budget' titles were other products).",
         "fit": "The sheets builder already makes real multi-tab workbooks with formulas.",
         "effort": "Existing builder; needs an annual-view tab, no new code path.",
     }},
    {"key": "focus_planner", "niche": "niche_adhd_planners", "category": "Printables", "format": "adhd_planner",
     "audience": "adults",
     "idea": "Focus Planner Printable",   # research name "ADHD / focus planner"; neutral wording (lead ADD-ON)
     "topic": "focus planner printable for adults who lose track of tasks: brain dump page, top 3 priorities, "
              "time blocks and a weekly review; a planning tool only, no medical or health claims",
     "demand_score": 21, "competition_score": 14, "fit_score": 24, "effort_score": 22,
     "reasons": {
         "demand": "30 keywords (adhd planner, adhd focus planner, overwhelmed daily planner ...), 4 how-to "
                   "articles and community questions in the research; volume not verified.",
         "competition": "Many focus planners exist; the live store has none (research gap).",
         "fit": "The adhd_planner builder exists (undated printable pages, A4 + Letter).",
         "effort": "Existing builder and niche agent; planning pages only.",
     }},
]


def score(candidate, weights=None):
    """The existing scout scorer, plus the /35 view. weights ({niche: 0.9..1.1}, niche_weights.update) is the
    small weekly weight from real views/sales/utm; None or a missing niche means 1.0 (no change)."""
    import scout
    result = scout.score_candidate({k: candidate[k] for k in ("category", "idea", "audience", "format", "niche",
                                                              "demand_score", "competition_score", "fit_score",
                                                              "effort_score")}
                                   | {"reason": candidate["topic"]})
    total = result["total_score"]
    import niche_weights
    weight = min(niche_weights.HIGH, max(niche_weights.LOW, float((weights or {}).get(candidate["niche"], 1.0))))
    raw = round(total * 35 / 100)
    score_35 = min(35, round(total * weight * 35 / 100))
    return dict(result, key=candidate["key"], score_35=score_35, passed=score_35 >= PASS_35, score_35_raw=raw,
                weight=weight, topic=candidate["topic"], reasons=candidate["reasons"])


def results(weights=None):
    return [score(c, weights) for c in CANDIDATES]


def seeds_for(niche, weights=None):
    """Topics for a niche agent's pool: only ideas that passed (>= 25/35), never an off-limits topic."""
    import workforce
    out = []
    for row in results(weights):
        if row["passed"] and row["niche"] == niche and not workforce.off_limits(row["topic"]):
            out.append(row["topic"])
    return out


def seed(db_path=None, now=None):
    """Put each passing idea (>= 25/35) into its niche agent's topic pool once ('new', source 'research-score').
    The agent drafts it on its normal night; the draft then waits for the owner's approval as usual."""
    import datetime as dt
    import niche_topics
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    try:   # P1-H-1: this week's small weight from real numbers (no data -> 1.0)
        import niche_weights
        weights = niche_weights.update(db_path, now)
    except Exception:
        weights = None
    conn = niche_topics.connect(db_path)
    added = 0
    try:
        for niche in sorted({c["niche"] for c in CANDIDATES}):
            for idea in seeds_for(niche, weights):
                cur = conn.execute("INSERT OR IGNORE INTO niche_topics (niche, idea, status, source, ts) "
                                   "VALUES (?, ?, 'new', 'research-score', ?)", (niche, idea, stamp))
                added += cur.rowcount
        conn.commit()
    finally:
        conn.close()
    return added


def doc_text():
    lines = ["# Niche scores — December (CTJ-1)", "",
             "Scored with the existing scout scorer (`scout.score_candidate`: demand + competition + fit + effort, "
             "each 1-25 = /100). Research scale: /35 = round(total x 35 / 100). Pass mark: 25/35.",
             "Only a passing idea goes to the factory, as a new topic of its normal niche agent; the draft "
             "still waits for the owner's approval. Keyword volumes are NOT verified.", ""]
    for row in results():
        lines += [f"## {row['idea']}", "",
                  f"- Score: **{row['score_35']}/35** ({row['total_score']}/100) — "
                  + ("PASS: goes to the factory as a normal draft" if row["passed"] else "below 25/35: not built"),
                  f"- Niche agent: `{row['niche']}`, format `{row['format']}`",
                  f"- Topic: {row['topic']}",
                  f"- Demand {row['demand_score']}/25: {row['reasons']['demand']}",
                  f"- Competition {row['competition_score']}/25: {row['reasons']['competition']}",
                  f"- Fit {row['fit_score']}/25: {row['reasons']['fit']}",
                  f"- Effort {row['effort_score']}/25: {row['reasons']['effort']}", ""]
    lines += ["No medical or health claims and no condition words as a promise: the focus planner is a planning tool only.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--doc", action="store_true")
    args = parser.parse_args(argv)
    if args.doc:
        DOC.write_text(doc_text())
        print(f"wrote {DOC.relative_to(ROOT)}")
    for row in results():
        print(f"{row['idea']}: {row['score_35']}/35 ({row['total_score']}/100) {'PASS' if row['passed'] else 'no'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
