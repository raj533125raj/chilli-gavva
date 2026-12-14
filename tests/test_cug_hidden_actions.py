"""CUG-1: /hidden shows each hidden product with two buttons; 'Store lo chupinchu N' publishes through the official
API only when the product is unpublished (else the exact Gumroad click path), 'Hidden unlist N' unlists (robot
packs through the existing /unlist path). Near-copies: keep the better design + truth score. Nothing changes
without the owner's button. Fake API only."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import hidden_actions  # noqa: E402
import public_store  # noqa: E402

NOW = dt.datetime(2026, 12, 14, 7, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")
KIT = ("Resume kit with a one-page resume, a matching cover letter and an application tracker. Edit the resume "
       "headings, add your experience, track every application with dates, follow-up notes and status columns. ")
ROWS = [
    {"id": "p30", "name": "Resume Bundle Thirty", "published": True, "short_url": "https://example.gumroad.com/l/pack-30",
     "description": KIT + "Use the cover letter for each application."},
    {"id": "p56", "name": "Resume Bundle Fifty Six", "published": True, "short_url": "https://example.gumroad.com/l/pack-56",
     "description": KIT + "Use the cover letter for each application. Costs $5."},
    {"id": "p12", "name": "Debt Payoff Tracker", "published": False, "short_url": "https://example.gumroad.com/l/pack-12",
     "description": "Debt payoff sheet with a payment log, balances by month and a summary tab for every debt."},
    {"id": "p31", "name": "Pet Expense Tracker", "published": True, "short_url": "https://example.gumroad.com/l/pack-31",
     "description": "Pet costs sheet with supplies, grooming and vet rows plus a monthly total for each category."},
]
for code, name, text in (("pack-16", "Textbook Tracker", "College textbook costs by term with rental dates and resale notes."),
                         ("pack-35", "Event Vendor List", "Event vendors with quotes, deposits, contacts and due dates."),
                         ("pack-17", "Home Upkeep Sheet", "Seasonal home maintenance tasks with costs and due months.")):
    ROWS.append({"id": "p" + code[5:], "name": name, "published": True, "description": text,
                 "short_url": "https://example.gumroad.com/l/" + code})
PAGE = "".join(f'<a href="https://example.gumroad.com/l/pack-{n}">x</a>' for n in (30, 31, 16, 35, 17))


def call(text, db, client):
    import telegram_inbox
    fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
            "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
    real = telegram_inbox.build_plugin_ctx

    def ctx(*a, **k):
        c = real(*a, **k)
        c.update(fake)
        return c
    with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
            mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx), \
            mock.patch.object(hidden_actions, "_client", return_value=client):
        handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=db, now=NOW)
    assert handled, text
    return reply


class Hidden(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.client = mock.Mock()
        self.client.list_products.return_value = [dict(r) for r in ROWS]
        self.client.get_product.side_effect = lambda pid: next(dict(r) for r in ROWS if r["id"] == pid)

        def fetch(url):
            return "User-agent: *\nAllow: /\n" if url.endswith("robots.txt") else PAGE
        with mock.patch("gumroad_retitle.live_products", return_value=[dict(r) for r in ROWS if r["published"]]):
            public_store.run(self.db, self.client, NOW, fetch)
        self.client.reset_mock()

    def hidden(self):
        return auto.get(public_store.STATE_KEY, {}, self.db)["hidden"]

    def test_list_has_two_buttons_each_and_near_copy_advice(self):
        reply = call("/hidden", self.db, self.client)
        names = [h["name"] for h in self.hidden()]
        self.assertEqual(set(names), {"Resume Bundle Fifty Six", "Debt Payoff Tracker"})
        self.assertEqual(reply["keyboard"], [["Store lo chupinchu 1", "Hidden unlist 1"],
                                             ["Store lo chupinchu 2", "Hidden unlist 2"]])
        self.assertIn("near-copy of Resume Bundle Thirty", reply["text"])
        self.assertIn("'Resume Bundle Thirty' unchala manchidi", reply["text"])   # better truth score
        self.assertTrue(reply["text"].splitlines()[-1].startswith("Next:"))
        self.client.assert_not_called()                                          # nothing changed by a list
        self.assertEqual(self.client.method_calls, [])

    def test_show_unpublished_uses_official_enable(self):
        n = [h["id"] for h in self.hidden()].index("p12") + 1
        reply = call(f"Store lo chupinchu {n}", self.db, self.client)
        self.client.enable.assert_called_once_with("p12")
        self.assertIn("publish chesanu", reply["text"])

    def test_show_section_hidden_gives_click_path_no_api_write(self):
        n = [h["id"] for h in self.hidden()].index("p56") + 1
        reply = call(f"Store lo chupinchu {n}", self.db, self.client)
        self.assertIn("Edit profile", reply["text"])
        self.assertEqual(self.client.method_calls, [])

    def test_unlist_non_robot_product_disables_it(self):
        n = [h["id"] for h in self.hidden()].index("p56") + 1
        reply = call(f"Hidden unlist {n}", self.db, self.client)
        self.client.disable.assert_called_once_with("p56")
        self.assertIn("unpublish chesanu", reply["text"])

    def test_unlist_robot_pack_uses_existing_unlist_path(self):
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(56,1,'2026-12-13','listed','p56',"
                         "'https://example.gumroad.com/l/pack-56','paid','Resume')")
        n = [h["id"] for h in self.hidden()].index("p56") + 1
        with mock.patch.object(auto, "change_listing", return_value="Pack #56 Gumroad lo disable chesanu ✅") as change:
            reply = call(f"Hidden unlist {n}", self.db, self.client)
        change.assert_called_once()
        self.assertEqual(change.call_args.args[:2], (56, False))
        self.assertIn("Pack #56", reply["text"])

    def test_kill_switch_blocks_buttons(self):
        with mock.patch.object(guardrails, "automation_allowed", return_value=False):
            reply = call("Hidden unlist 1", self.db, self.client)
        self.assertIn("pause", reply["text"])
        self.assertEqual(self.client.method_calls, [])

    def test_design_score_from_design_check_table(self):
        import design_check
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(30,1,'2026-12-13','listed','p30',"
                         "'https://example.gumroad.com/l/pack-30','paid','Resume')")
        with design_check.connect(self.db) as conn:
            conn.execute("INSERT INTO design_scores VALUES('2026-12-01',30,'x',61,3,'[]','t')")
            conn.execute("INSERT INTO design_scores VALUES('2026-12-10',30,'x',84,3,'[]','t')")
        self.assertEqual(hidden_actions.design_score(30, self.db), 84)          # latest score
        self.assertIsNone(hidden_actions.design_score(12, self.db))

    def test_wrong_number(self):
        self.assertIn("list lo ledu", call("Hidden unlist 9", self.db, self.client)["text"])


if __name__ == "__main__":
    unittest.main()
