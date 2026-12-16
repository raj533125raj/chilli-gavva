"""W6 add-on (lead 16 Dec evening): the hidden-row wording says 'konaru' (they WILL buy is 'konaru', not 'kontaru')
and /todo still shows at most five items with the hidden store-page rows in it."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import doctor_proposals  # noqa: E402
import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import owner_lines_check  # noqa: E402
import owner_todo  # noqa: E402
import public_store  # noqa: E402
from test_b11_f_todo import call  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 18, 0, tzinfo=dt.timezone.utc)
UNPUB = "unpublished (API lo published kaadu)"
FACTS = {"agent": "publisher", "step": "agent cycle", "error_class": "RuntimeError",
         "error_message": "GEMINI_API_KEY_2: EMPTY second Gemini key is missing in the workflow run"}


class KonaruWording(unittest.TestCase):
    def test_hidden_row_says_konaru_and_the_word_kontaru_is_gone_from_the_code(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(db).close()
        auto.put(public_store.STATE_KEY, {"api": 3, "public": 2, "day": "2026-12-16",
                                          "hidden": [{"id": "p1", "name": "Pack 1", "reason": UNPUB}]}, db)
        rows = owner_todo._hidden(db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["why"], "buyers chudaleru, konaru")
        self.assertIn("konaru", owner_lines_check.TELUGU)
        source = (ROOT / "owner_todo.py").read_text(encoding="utf-8")
        self.assertNotIn("kontaru", source)


class TodoStaysWithinFive(unittest.TestCase):
    def test_many_hidden_rows_plus_doctor_rows_still_show_five_and_count_the_rest(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(db).close()
        hidden = [{"id": f"p{n}", "name": f"Pack {n}", "reason": UNPUB} for n in range(8)]
        auto.put(public_store.STATE_KEY, {"api": 9, "public": 1, "day": "2026-12-16", "hidden": hidden}, db)
        for n in range(3):
            step = f"step {n}"
            doctor_proposals.note_failure(dict(FACTS, step=step), db, NOW)
            doctor_proposals.note_failure(dict(FACTS, step=step), db, NOW)
        reply = call("todo", db, NOW)
        numbered = [line for line in reply["text"].splitlines() if line[:2].rstrip(".").isdigit()]
        self.assertLessEqual(len(numbered), 5)
        self.assertLessEqual(len(reply["keyboard"]), 5)
        self.assertIn("/todo all", reply["text"])


if __name__ == "__main__":
    unittest.main()
