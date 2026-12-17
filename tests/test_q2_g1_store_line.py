"""Q2-G-1: one Sunday line 'Store: X visible / 25, Y need fix' from the daily public check (store_health), and the
handoff patch docs/Q2-HANDOFF-card.patch really puts it into the Sunday card parts (message_diet.sunday_extras)."""
import datetime as dt
import importlib.util
import re
import sys
import tempfile
import unittest
from pathlib import Path

import gumroad_autolist as auto
import guardrails
import store_health

ROOT = Path(__file__).resolve().parents[1]
SUNDAY = dt.datetime(2026, 12, 20, 15, 0, tzinfo=dt.timezone.utc)


def saved(day, problems):
    return {"day": day, "listed": 25, "checked": 21, "visible": 9,
            "products": [{"id": f"p{i}", "aid": i, "name": f"Pack {i}", "problems": p} for i, p in enumerate(problems)]}


class StoreLine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def test_line_shapes(self):
        self.assertEqual(store_health.sunday_line(self.db, SUNDAY), "")                     # no check yet
        auto.put(store_health.STATE_KEY, saved("2026-12-20", [["cover"]] * 7 + [["title"]] * 5 + [[]] * 9), self.db)
        line = store_health.sunday_line(self.db, SUNDAY)
        self.assertEqual(line, "Store: 9 visible / 25, 12 need fix — /todo")
        self.assertNotRegex(line, r"[$₹]|\d+\.\d\d")                                         # no money
        auto.put(store_health.STATE_KEY, saved("2026-12-20", [[]] * 21), self.db)
        self.assertEqual(store_health.sunday_line(self.db, SUNDAY), "Store: 9 visible / 25, 0 need fix ✅")
        auto.put(store_health.STATE_KEY, saved("2026-12-10", [[]] * 21), self.db)
        self.assertIn("check paatha", store_health.sunday_line(self.db, SUNDAY))             # never old numbers as new

    def test_handoff_patch_puts_the_line_in_the_sunday_card(self):
        patch = (ROOT / "docs" / "Q2-HANDOFF-card.patch").read_text()
        self.assertIn("+++ b/message_diet.py", patch)
        added = [line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")]
        anchor = "    parts.append(listing_discovery.sunday_line(db_path,now))\n"
        source = (ROOT / "message_diet.py").read_text()
        self.assertEqual(source.count(anchor), 1)
        patched = source.replace(anchor, anchor + "\n".join(added) + "\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "message_diet_q2_patched.py"
            path.write_text(patched)
            spec = importlib.util.spec_from_file_location("message_diet_q2_patched", path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            try:
                spec.loader.exec_module(module)
                auto.put(store_health.STATE_KEY, saved("2026-12-20", [["cover"]] * 3 + [[]] * 18), self.db)
                parts = module.sunday_extras(self.db, SUNDAY, "evening")
            finally:
                sys.modules.pop(spec.name, None)
        self.assertIn("Store: 9 visible / 25, 3 need fix — /todo", parts)
        self.assertEqual(len([p for p in parts if re.match(r"Store: ", p)]), 1)


if __name__ == "__main__":
    unittest.main()
