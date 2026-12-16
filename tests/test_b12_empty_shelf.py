"""B12-F: 'Ready to list: 0' always says why (truth hold / council / waiting approval) and the one owner action."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import ready_queue  # noqa: E402


class EmptyShelf(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        self.products = Path(tmp.name) / "products"
        self.products.mkdir()
        import product_builder
        import product_pipeline
        product_builder.connect(self.db).close()
        product_pipeline.connect(self.db).close()

    def hold(self, aid):
        import product_builder
        with product_builder.connect(self.db) as conn:
            conn.execute("INSERT INTO product_builds(approval_id,status,folder,note) VALUES(?,'needs_fix',?,'held')",
                         (aid, f"{aid}-x"))

    def test_robot_work_only_no_owner_action(self):
        self.hold(3)
        self.hold(4)
        auto.put("truth_hold_9", {"day": "2026-12-16", "reasons": ["x"]}, self.db)
        auto.put("truth_hold_10", None, self.db)                       # a cleared hold does not count
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries(approval_id,status,folder) VALUES(5,'waiting_ai','5-x')")
        self.assertEqual(ready_queue.empty_reasons(self.db), {"truth": 3, "council": 1, "approval": 0})
        line = ready_queue.line(self.db, self.products)
        self.assertEqual(line, "Ready to list: 0 — truth hold 3 · council 1; robot fix chestundi, meeru emi cheyakkarledu")

    def test_waiting_drafts_name_the_owner_action(self):
        guardrails.add_approval("public_draft", "Calm Planner", "x", db_path=self.db)
        guardrails.add_approval("self_improvement", "Prompt idea", "x", db_path=self.db)   # not a product Draft
        self.assertEqual(ready_queue.line(self.db, self.products),
                         "Ready to list: 0 — waiting approval 1; meeru: /todo lo Drafts approve cheyandi")

    def test_nothing_to_explain_keeps_the_old_line(self):
        self.assertEqual(ready_queue.line(self.db, self.products), "")


if __name__ == "__main__":
    unittest.main()
