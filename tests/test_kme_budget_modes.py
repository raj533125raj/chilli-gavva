"""KME: council budget pressure modes - normal/light/critical_only."""
import os
import tempfile
import unittest
from unittest import mock

import guardrails
import product_council


class KMEBudgetModesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False)
        self.tmp.close()
        self.db = self.tmp.name
        guardrails.connect(self.db).close()

    def tearDown(self):
        if os.path.exists(self.db):
            os.remove(self.db)

    def test_budget_mode_normal(self):
        with mock.patch.object(guardrails, "daily_cap", return_value=100), \
             mock.patch.object(guardrails, "calls_today", return_value=10), \
             mock.patch.object(guardrails, "weekly_cap", return_value=500), \
             mock.patch.object(guardrails, "weekly_calls", return_value=50):
            self.assertEqual(product_council._budget_mode(), "normal")

    def test_budget_mode_light(self):
        with mock.patch.object(guardrails, "daily_cap", return_value=100), \
             mock.patch.object(guardrails, "calls_today", return_value=85), \
             mock.patch.object(guardrails, "weekly_cap", return_value=500), \
             mock.patch.object(guardrails, "weekly_calls", return_value=50):
            self.assertEqual(product_council._budget_mode(), "light")

    def test_budget_mode_critical(self):
        with mock.patch.object(guardrails, "daily_cap", return_value=100), \
             mock.patch.object(guardrails, "calls_today", return_value=96), \
             mock.patch.object(guardrails, "weekly_cap", return_value=500), \
             mock.patch.object(guardrails, "weekly_calls", return_value=50):
            self.assertEqual(product_council._budget_mode(), "critical_only")

    def test_critical_mode_limits_rounds_and_calls(self):
        calls = {"n": 0}
        def fake_ask(*a, **k):
            calls["n"] += 1
            return '{"verdict":"PASS","reasons":[],"top_fix":"ok"}'
        ctx = {"llm": fake_ask}
        with mock.patch.object(product_council, "_budget_mode", return_value="critical_only"), \
             mock.patch.object(guardrails, "is_killed", return_value=False), \
             mock.patch.object(guardrails, "can_call_llm", return_value=True):
            res = product_council.run_council(None, "PRODUCT NAME: X\nBUYER: Y\nPRICE: 7\nPLATFORM: Gumroad\nWHAT'S INSIDE: A\nHOW TO USE: B\nLISTING TITLE: T\nLISTING DESCRIPTION: D\nSEARCH TAGS: a,b,c,d,e", "Topic", ctx=ctx, db_path=self.db, max_rounds=3, max_ai_calls=8)
        self.assertEqual(res["rounds"], 1)
        self.assertLessEqual(res["ai_calls"], 1)
        self.assertEqual(res["budget_mode"], "critical_only")


if __name__ == "__main__":
    unittest.main()
