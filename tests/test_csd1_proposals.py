"""CC-BIG-6 CSD-1: a Self-Improvement Proposal is sent only with ONE concrete change (before -> after + effect).

Live #11-#13: "Avoid issues causing rejection for '...'" and "Handle operational exceptions and retries
gracefully" named no change. Such problems now stay internal; duplicates are grouped into one proposal."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import guardrails
import improver_loop
import message_diet
import workforce

NOW = dt.datetime(2026, 12, 6, 6, tzinfo=dt.timezone.utc)   # a Sunday
THIN = ("PRODUCT NAME: Families Budget Spreadsheet Organizing Daily Records\nBUYER: people\n"
        "WHAT'S INSIDE: tabs\nLISTING DESCRIPTION: A sheet.\n")
APP = "PRODUCT NAME: Budget Buddy Mobile App\nBUYER: families\nWHAT'S INSIDE: app screens\n"
LIVE_REASONS = ([("Buyer ki use clear ga ledu; Pack details improve cheyali", THIN)] * 21
                + [("Low score (auto): Format the builder cannot make (app/physical/course)", APP)] * 6
                + [("Buyer details inka ready kaaledu; Draft improve cheyali", THIN)] * 4
                + [("Daily approval limit aipoyindi; 24h Draft time complete", THIN)] * 3)


class Proposals(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / "robot.db")
        ts = (NOW - dt.timedelta(days=1)).isoformat()
        with guardrails.connect(self.db) as conn:
            for n, (reason, payload) in enumerate(LIVE_REASONS, 100):
                conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, status, reason, decided_ts) "
                             "VALUES (?, ?, 'public_draft', ?, ?, 'rejected', ?, ?)",
                             (n, ts, f"Draft {n}", payload, reason, ts))
        with workforce.connect(self.db) as conn:
            for _ in range(3):
                conn.execute("INSERT INTO tasks (kind, status, attempts, error, ts) VALUES "
                             "('pack_task', 'failed', 3, 'socket timeout while reading', ?)", (ts,))
        # The live vague proposals still waiting from before.
        with improver_loop.connect(self.db) as conn:
            conn.execute("INSERT INTO learned_rules (id, rule_text, category, problem_key, status, evidence, created_ts) "
                         "VALUES (11, ?, 'writer', ?, 'proposed', '21 occurrence(s)', ?)",
                         ("Avoid issues causing rejection for 'buyer ki use clear ga ledu; pack details improve cheyali'.",
                          "reject:buyer ki use clear ga ledu; pack details improve cheyali", ts))
            conn.execute("INSERT INTO learned_rules (id, rule_text, category, problem_key, status, evidence, created_ts) "
                         "VALUES (13, 'Handle operational exceptions and retries gracefully.', 'general', "
                         "'failed:task_error', 'proposed', '3 occurrence(s)', ?)", (ts,))

    def rules(self):
        with improver_loop.connect(self.db) as conn:
            return {key: (status, text) for key, status, text in
                    conn.execute("SELECT problem_key, status, rule_text FROM learned_rules")}

    def test_only_concrete_grouped_proposals_are_made(self):
        proposals = improver_loop.generate_proposals(self.db, now=NOW)
        keys = [p["problem_key"] for p in proposals]
        self.assertEqual(keys, ["cause:audience", "cause:unbuildable"])
        audience = proposals[0]
        self.assertTrue(audience["evidence"].startswith("25 occurrence(s)"))    # 21 + 4 grouped into one
        for proposal in proposals:
            change = proposal["change"]
            self.assertTrue(change["target"] and change["before"] and change["after"] and change["effect"])
            self.assertNotEqual(change["before"], change["after"])
            self.assertNotIn("Avoid issues causing rejection", proposal["rule_text"])
        self.assertEqual(audience["change"]["before"], "BUYER: people")         # a real Draft line
        self.assertEqual(proposals[1]["change"]["before"], "PRODUCT NAME: Budget Buddy Mobile App")
        rules = self.rules()
        self.assertEqual(rules["failed:task_error"][0], "internal")             # #13 shape: never sent
        self.assertEqual(rules["reject:buyer ki use clear ga ledu; pack details improve cheyali"][0], "internal")
        self.assertEqual(rules["reject:daily approval limit aipoyindi; 24h draft time complete"][0], "internal")
        self.assertEqual(improver_loop.generate_proposals(self.db, now=NOW), [])   # nothing proposed twice

    def test_card_is_short_and_shows_before_after_effect(self):
        proposal = improver_loop.generate_proposals(self.db, now=NOW)[0]
        text, buttons = improver_loop.format_proposal_card(proposal)
        lines = text.splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(lines[1].startswith("Marpu: writer rule: BUYER line"))
        self.assertIn('Mundu: "BUYER: people" → Taruvata: "BUYER: Families who plan', lines[2])
        self.assertTrue(lines[3].startswith("Labham: "))
        self.assertEqual(buttons[0][0][1], f"imp:a:{proposal['id']}")

    def test_weekly_message_never_carries_vague_proposals(self):
        state = {}
        sent = improver_loop.maybe_run_weekly(None, lambda k, d=None, db=None: state.get(k, d),
                                              lambda k, v, db=None: state.__setitem__(k, v), self.db, NOW)
        self.assertEqual(sent, 2)
        with message_diet.connect(self.db) as conn:
            texts = [row[0] for row in conn.execute("SELECT text FROM message_events")]
        body = "\n".join(texts)
        self.assertIn("Marpu:", body)
        self.assertNotIn("Avoid issues causing rejection", body)
        self.assertNotIn("Handle operational exceptions", body)

    def test_cause_classifier(self):
        self.assertEqual(improver_loop.cause_of("Low score (auto): Format the builder cannot make (app/physical/course)"),
                         "unbuildable")
        self.assertEqual(improver_loop.cause_of("Idee lanti Pack already undi; kottha buyer use kavali"), "duplicate")
        self.assertEqual(improver_loop.cause_of("Template title: buyer + pani + format ledu; Draft drop chesamu"),
                         "generic_title")
        for reason in ("Daily approval limit aipoyindi; 24h Draft time complete", "owner time ayipoyindi",
                       "checker problem", "something odd happened"):
            self.assertIsNone(improver_loop.cause_of(reason), reason)


if __name__ == "__main__":
    unittest.main()
