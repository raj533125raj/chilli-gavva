"""CTH-1: TB + TC + TD run before every NEW autolist and every free sample; a fail is held (no upload, no store
write) and the reason shows in /why N."""
import datetime as dt
import html
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_truth  # noqa: E402
import truth_packs  # noqa: E402

NOW = dt.datetime(2026, 12, 9, 7, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


def as_html(text):
    return "\n".join("<p>" + html.escape(b).replace("\n", "<br>") + "</p>" for b in text.split("\n\n") if b.strip())


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.db = os.path.join(tmp.name, "robot.db")
        self.packs = truth_packs.make_all(self.root)
        # These packs are only names of tabs, made for the text gate; how deep a pack is has its own tests (test_y0_shop_door).
        deep = mock.patch("stage_gate.deep_pack", return_value=(True, []))
        deep.start()
        self.addCleanup(deep.stop)

    def pack(self, aid, name=None, description=None, sample_parent=0):
        folder = self.packs[aid]
        facts = file_facts.read(folder)
        return SimpleNamespace(aid=aid, pack=folder, zip_path=folder / "product.zip", kind="sheets",
                               name=name or listing_truth.true_title(facts),
                               description=description or as_html(file_facts.description(facts)),
                               sample_parent=sample_parent, bundle_members=())

    def test_clean_new_listing_passes(self):
        self.assertEqual(auto.truth_hold(self.pack(31), [], self.db, NOW), [])

    def test_each_problem_type_is_held(self):
        cases = {
            "garbled": self.pack(32, description="<p>Purchase the product on and download.</p>"),
            "claim": self.pack(58, description="<p>Download the PDF guide and printable flashcards.</p>"),
            "title": self.pack(31, name="Families Budget Spreadsheet Template"),
            "topic": self.pack(57, description="<p>Optimize your social media profiles. A content calendar with "
                                               "post ideas and hashtags, plus an analytics tracker.</p>"),
        }
        for label, pack in cases.items():
            self.assertTrue(auto.truth_hold(pack, [], self.db, NOW), label)

    def test_duplicate_of_a_live_listing_is_held(self):
        pack = self.pack(31)
        live = [{"id": "x", "name": pack.name, "description": "<p>Something else.</p>"}]
        self.assertIn("same title as another listing", auto.truth_hold(pack, live, self.db, NOW))
        live = [{"id": "x", "name": "Another Thing", "description": pack.description}]
        self.assertIn("same first sentence as another listing", auto.truth_hold(pack, live, self.db, NOW))

    def test_free_sample_full_version_line_is_not_checked_against_sample_files(self):
        pack = self.pack(62, sample_parent=31)
        pack.description += '<p>Full version: <a href="https://example.gumroad.com/l/pack-31">Pack with 40 pages</a></p>'
        self.assertEqual(auto.truth_hold(pack, [], self.db, NOW), [])
        pack.description += "<p>This sample has 40 pages.</p>"
        self.assertTrue(auto.truth_hold(pack, [], self.db, NOW))

    def test_hold_is_saved_then_cleared(self):
        bad = self.pack(31, name="Families Budget Spreadsheet Template")
        auto.truth_hold(bad, [], self.db, NOW)
        self.assertTrue(auto.get("truth_hold_31", None, self.db)["reasons"])
        auto.truth_hold(self.pack(31), [], self.db, NOW)
        self.assertIsNone(auto.get("truth_hold_31", None, self.db))

    def _run(self, pack):
        auto.put("enabled", True, self.db)
        auto.put("probe", dict(ok=True), self.db)
        client = mock.Mock()
        client.list_products.return_value = []
        client.upload_file.side_effect = auto.APIError("stop after the gate in this test")
        with mock.patch.object(auto, "available", return_value=[pack]), \
                mock.patch.object(auto, "_ensure_profiles"), mock.patch("listing_discovery.weekly_check"):
            auto.run(self.db, self.root, NOW, client, send=lambda text: True, only_id=pack.aid)
        return client

    def test_autolist_run_holds_before_any_upload_and_why_shows_reason(self):
        client = self._run(self.pack(31, name="Families Budget Spreadsheet Template"))
        client.upload_file.assert_not_called()
        client.create_product.assert_not_called()
        import telegram_inbox
        fake = {"send_text": lambda text, keyboard=None: True, "send_document": lambda p, caption="": True,
                "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins("/why 31", "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
        self.assertTrue(handled)
        self.assertIn("#31 shop lo pettaledu", reply["text"])
        self.assertIn("Families", reply["text"])
        self.assertLessEqual(len(reply["text"].splitlines()), 5)

    def test_autolist_run_clean_pack_reaches_upload(self):
        client = self._run(self.pack(31))
        client.upload_file.assert_called_once()

    def test_why_without_hold(self):
        import phone_story
        self.assertIn("dorakaledu", phone_story.product(77, self.db, NOW))


if __name__ == "__main__":
    unittest.main()
