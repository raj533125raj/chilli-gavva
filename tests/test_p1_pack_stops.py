"""P1-A: why packs stopped ("Packs 0 build") and the fix: an owner-approved Draft whose rules council and the
Checker's own rules both pass is built while the AI is down. Every check stays: truth check, kit, risky words.
All files live in temporary folders."""
import test_cache  # a pack another test already built is only copied
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import checker
import draft_writer
import guardrails
import mockups
import product_council
import product_pipeline
import p1_pack_stops

SHEET_TOPICS = [t for t in p1_pack_stops.recipe_topics() if "Google Sheets" in t and "bundle" not in t]


class World(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = os.path.join(temp.name, "robot.db")
        self.out = os.path.join(temp.name, "products")
        os.makedirs(self.out)
        for target, value in (("guardrails.is_killed", False), ("rest_window.in_rest_window", False),
                              ("guardrails.can_call_llm", False)):
            patch = mock.patch(target, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)

    def approved_draft(self, topic, now=None):
        text, why = draft_writer.write_rules_draft(topic, self.db, self.out, now=now)
        self.assertTrue(text, why)
        aid = guardrails.request_approval("public_draft", f"Draft: {topic[:60]} (v1, rules)", text, db_path=self.db)
        self.assertEqual(product_council.precheck(text, topic, aid, self.db), [])
        guardrails.decide(aid, True, self.db, reason="owner")
        return aid

    def run_day(self, day):
        with test_cache.through():
            return product_pipeline.run_pending(self.db, self.out, llm=lambda *_a, **_k: None,
                                                notify_fn=lambda _t: True, day=day, max_time_seconds=3600)


class CheckerStage(World):
    def test_ai_down_approved_draft_becomes_a_prepared_pack(self):
        aid = self.approved_draft(SHEET_TOPICS[0])
        results = self.run_day("2026-12-16")
        self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        review = guardrails.get_approval(aid, self.db)["review"]
        self.assertIn("CHECKER: PASS (rules; AI down)", review)
        self.assertNotIn("(AI ", review)          # never claims an AI check that did not happen
        self.assertTrue(checker.review_passes(review))

    def test_checker_rules_revise_still_stops_the_draft(self):
        aid = self.approved_draft(SHEET_TOPICS[0])
        weak = {"score": 55, "verdict": "revise", "reasons": ["Buyer is vague"], "passed": False, "fallback": True}
        with mock.patch("checker.check_draft", return_value=weak):
            results = self.run_day("2026-12-16")
        mine = [r for r in results if r["id"] == aid]
        self.assertEqual(len(mine), 1)
        self.assertNotEqual(mine[0]["status"], "prepared")
        self.assertIn("Checker did not pass", mine[0]["reason"])

    def test_ai_checker_answer_is_never_replaced_by_rules(self):
        aid = self.approved_draft(SHEET_TOPICS[0])
        ai_revise = {"score": 75, "verdict": "revise", "reasons": ["AI: weak example"], "passed": False,
                     "fallback": False}
        with mock.patch("checker.check_draft", return_value=ai_revise):
            results = self.run_day("2026-12-16")
        self.assertNotEqual([r["status"] for r in results if r["id"] == aid], ["prepared"])

    def test_risky_words_still_stop_after_rules_pass(self):
        aid = self.approved_draft(SHEET_TOPICS[0])
        with mock.patch("workforce.review_text", return_value=(None, ["risky: income promise"])):
            results = self.run_day("2026-12-16")
        self.assertIn("Checker did not pass", [r for r in results if r["id"] == aid][0]["reason"])

    def test_rules_review_words(self):
        text = product_pipeline.rules_checker_review({"score": 94, "reasons": ["Clear audience", "Value"]})
        self.assertEqual(text, "score 94/100 | Checker: 94/100 | CHECKER: PASS (rules; AI down) | top: "
                               "Clear audience; Value")


AGENT_OF = {"sheets": "Budget Sheets Agent", "notion": "Notion Templates Agent", "resume": "Resume Bundle Agent",
            "planner": "ADHD Planners Agent", "dated_planner": "2027 Planners Agent"}


def week_supply():
    """Distinct real-shape Drafts: one per proven spec (first buyer angle), in the robot's own Draft format.
    Two angles of one spec are near-duplicates that the Checker rightly stops. PDF kinds only where poppler
    makes their listing pictures (the robot's cloud run installs it). The resume bundle waits for the truth
    check's DOCX reading (docs/old/P1-HANDOFF-truth-docx.patch)."""
    import mockups
    kinds = {"sheets", "notion"} | ({"planner", "dated_planner"} if mockups.available() else set())
    drafts = []
    for spec in draft_writer.PROVEN:
        if spec["kind"] in kinds:
            drafts.append((AGENT_OF[spec["kind"]], draft_writer.compose(spec, spec["angles"][0])))
    return drafts


class Week(World):
    """Seven faked days in three parts: each one starts with the Drafts and the buffer that the days before leave behind."""
    LEFT_A_DAY = 2          # four new packs, two of them listed

    def setUp(self):
        super().setUp()
        import proven_specs_p1
        proven_specs_p1.install(draft_writer)
        self.addCleanup(proven_specs_p1.uninstall, draft_writer)

    def owner_approves(self, supply, first, last):
        for agent, text in supply[first * 4:last * 4]:
            title = text.splitlines()[0].split(": ", 1)[1]
            aid = guardrails.request_approval("public_draft", f"Draft: [{agent}] {title} (v1, rules)", text, db_path=self.db)
            guardrails.decide(aid, True, self.db, reason="owner")
            yield aid

    def play(self, days):
        """Each faked day: up to four new owner-approved Drafts, one build run with the AI down, two packs listed.
        Every day with four new Drafts gets 4 packs 'prepared' (ready to list); the unlisted buffer is never empty."""
        start = dt.datetime(2026, 12, 16, 21, 0, tzinfo=dt.timezone.utc)
        supply = week_supply()
        self.assertGreaterEqual(len(supply), 16)
        buffer, listed, per_day = [], 0, []
        if days[0]:             # the packs of the days before: built, not listed yet
            for aid in list(self.owner_approves(supply, 0, days[0])):
                with product_pipeline.connect(self.db) as conn:      # the line the robot itself writes for a finished pack
                    conn.execute("INSERT INTO product_deliveries (approval_id, status, folder, lease_until) VALUES (?, 'prepared', ?, 0)",
                                 (aid, f"earlier-{aid}"))
                buffer.append(aid)
            buffer = buffer[-self.LEFT_A_DAY * days[0]:]
        for offset in days:
            now = start + dt.timedelta(days=offset)
            list(self.owner_approves(supply, offset, offset + 1))
            with mock.patch("product_pipeline.datetime") as clock:
                clock.datetime.now.return_value = now
                clock.timezone = dt.timezone
                clock.date = dt.date
                results = self.run_day(now.date().isoformat())
            ready = [r["id"] for r in results if r["status"] == "prepared"]
            per_day.append(len(ready))
            buffer += ready
            listed_today = buffer[:2]          # autolist: max two a day
            buffer = buffer[2:]
            listed += len(listed_today)
            self.assertTrue(buffer, f"day {offset + 1}: buffer empty after listing (ready {per_day})")
        days_with_supply = sum(offset < len(supply) // 4 for offset in days)
        self.assertTrue(all(n >= 4 for n in per_day[:days_with_supply]), per_day)
        self.assertEqual(sum(per_day), len(supply[days[0] * 4:(days[-1] + 1) * 4]), per_day)      # no approved Draft stopped
        self.assertEqual(listed, 2 * len(days))
        self.assertEqual(len(buffer), self.LEFT_A_DAY * (days[0] + days_with_supply) - 2 * (len(days) - days_with_supply))


class SevenDays(Week):
    def test_three_faked_days_buffer_never_empty(self):
        """The other four days: tests/test_y2_pack_stops_2.py and _3.py."""
        self.play(range(3))

    @unittest.skipUnless(mockups.available(),
                         "needs poppler pdftoppm: without it week_supply leaves the PDF planner kinds out, so the "
                         "7-day test above runs on sheets + Notion only (Q1-0B: 3 bugs hid there; see "
                         "docs/Q1-CLOUD-TESTS.md)")
    def test_week_supply_has_the_pdf_kinds(self):
        """Made visible: the 7-day buffer test covers the PDF planners only where poppler exists."""
        agents = {agent for agent, _text in week_supply()}
        self.assertIn(AGENT_OF["planner"], agents)
        self.assertIn(AGENT_OF["dated_planner"], agents)


class Reproducer(unittest.TestCase):
    def test_counts_every_stage_without_build(self):
        with mock.patch("guardrails.can_call_llm", return_value=False):
            report = p1_pack_stops.run(build=False, styles=("rules",))
        self.assertGreaterEqual(report["drafts"], 10)
        self.assertEqual(report["precheck_ok"], report["drafts"])      # the robot's own rules Drafts pass
        self.assertTrue(all(row["stage"] in ("writer", "precheck") for row in report["rows"]))

    def test_ai_like_shape_keeps_fields(self):
        text = "PRODUCT NAME: X\nSEARCH TAGS: a b, c\nLISTING DESCRIPTION: One. Two. Three.\n"
        shaped = p1_pack_stops.ai_like(text)
        self.assertIn("**PRODUCT NAME:** X", shaped)
        self.assertIn("#ab #c", shaped)
        self.assertIn("One. Two.", shaped)
        self.assertNotIn("Three", shaped)


if __name__ == "__main__":
    unittest.main()
