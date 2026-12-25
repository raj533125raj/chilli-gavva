"""R1-PATH-E: "Mee pani" counts only what the owner must really do now (21 Dec evening said 45 steps, about 6 were real)."""
import datetime as dt
import re
from unittest.mock import patch

import google_verification
import gumroad_autolist as auto
import owner_setup
import owner_todo
from tests.test_x26_setup import Setup as _Setup
from tests.only_own import only_own_tests

NOW = dt.datetime(2026, 12, 21, 14, tzinfo=dt.timezone.utc)


def row(kind, key, bucket="owner", value=50):
    return dict(owner_todo._item(kind, key, value, f"{kind} {key}", "", "", "", "", ""), bucket=bucket)


@only_own_tests
class OwnerWork(_Setup):
    def steps(self, now=NOW):
        found = re.search(r"Mee pani: (\d+) steps", owner_setup.burden_line(self.db, now))
        return int(found.group(1)) if found else 0

    def setup_done(self):
        auto.put("site_health", {"state": "live"}, self.db)
        auto.put("connected_public_channel", "@example", self.db)
        auto.put("setup_bio_done", True, self.db)
        owner_todo.mark_done("pinsrss", "connect", self.db)

    def test_forty_old_rows_never_become_forty_steps(self):
        rows = [row("hold", n) for n in range(20)] + [row("store", n) for n in range(100, 115)] + \
               [row(kind, "x") for kind in ("doctor", "rd", "hands", "health", "dirs", "outside")]
        self.setup_done()
        google_verification.set_code("public-code-example", self.db)
        google_verification.set_bing("AB" * 16, self.db)
        with patch("owner_todo._all", return_value=rows):
            self.assertEqual(self.steps(), owner_todo.MAX_SHOWN)

    def test_rows_the_robot_decides_do_not_count(self):
        self.setup_done()
        google_verification.set_code("public-code-example", self.db)
        google_verification.set_bing("AB" * 16, self.db)
        with patch("owner_todo._all", return_value=[row("draft", 1, "auto"), row("hold", 2, "stale"), row("rd", 3, "done")]):
            self.assertEqual(owner_setup.burden_line(self.db, NOW), "")

    def test_steps_that_are_not_ready_do_not_count(self):
        with patch("owner_todo._all", return_value=[]):
            keys = [r["key"] for r in owner_setup.owner_now(self.db)]
        for waiting in ("pins", "google", "bing"):      # these need the live site first
            self.assertNotIn(waiting, keys)

    def test_saved_tag_is_the_robots_turn_and_is_never_asked_again(self):
        self.setup_done()
        self.assertEqual([r["key"] for r in owner_setup.owner_now(self.db)], ["google", "bing"])
        google_verification.set_code("public-code-example", self.db)
        self.assertEqual([r["key"] for r in owner_setup.owner_now(self.db)], ["bing"])
        self.assertIn("Bing", self.call("/setup")["text"])
        google_verification.set_bing("AB" * 16, self.db)
        text = self.call("/setup")["text"]
        self.assertIn("Mee setup pani ayyindi", text)
        self.assertNotIn("paste", text)
        self.assertLessEqual(len(text.splitlines()), 5)


del _Setup
