"""B12-U5: Codex BIG-24 handoffs applied (draft writer buyer use, live-rebuild evening line, /files current version)."""
import datetime as dt
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")


class DraftWriterHandoff(unittest.TestCase):
    def test_saas_founders_is_a_buyer_not_an_app(self):
        import draft_writer
        self.assertIsNone(draft_writer.UNBUILDABLE.search("Budget tracker for SaaS founders"))
        self.assertIsNone(draft_writer.UNBUILDABLE.search("SaaS MRR log spreadsheet"))
        self.assertIsNotNone(draft_writer.UNBUILDABLE.search("A SaaS for invoices"))
        self.assertIsNotNone(draft_writer.UNBUILDABLE.search("mobile app planner"))

    def test_prompt_and_rules_draft_carry_the_start_here_guide(self):
        import buyer_use
        import draft_writer
        fid = next(iter(draft_writer.SPECS)) if hasattr(draft_writer, "SPECS") else None
        block = draft_writer.prompt_block(fid) if fid else draft_writer.prompt_block("sheets")
        self.assertTrue(block.startswith(buyer_use.PROMPT))
        self.assertIn("DRAFT RULES", block)


class EveningHandoff(unittest.TestCase):
    def test_live_rebuild_line_joins_the_shop_line_once(self):
        import live_rebuild
        import message_diet
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "robot.db")
            with live_rebuild.connect(db) as conn:
                conn.execute("INSERT INTO live_rebuilds(aid,revision,day,state,reason) VALUES(7,'r1','2026-12-16','ready','')")
            now = dt.datetime(2026, 12, 16, 14, 0, tzinfo=dt.timezone.utc)
            with mock.patch("message_diet.fit", side_effect=lambda lines, *a: lines):
                card = message_diet.card("evening", db, now)
            self.assertIn("Pack #7 kotha ZIP ready; /files 7 lo teesukondi", card)
            live_rebuild.mark_reported(db)
            self.assertEqual(live_rebuild.evening_line(db), "")


class FilesVersionHandoff(unittest.TestCase):
    def test_current_built_folder_wins_over_an_older_one(self):
        import tg_files
        with tempfile.TemporaryDirectory() as tmp:
            products = Path(tmp) / "products"
            for name in ("9-a-old-version", "9-b-current-version"):
                pack = products / "upload" / name
                pack.mkdir(parents=True)
                (pack / "product.zip").write_bytes(b"zip")
                (pack / "listing.txt").write_text("Title: x")
            db = Path(tmp) / "robot.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE product_builds (approval_id INTEGER PRIMARY KEY, status TEXT, folder TEXT)")
            conn.execute("INSERT INTO product_builds VALUES (9, 'built', '9-b-current-version')")
            conn.commit()
            conn.close()
            ctx = {"products_dir": str(products), "db_path": str(db)}
            self.assertEqual(tg_files.find_ready_pack_dir(9, ctx).name, "9-b-current-version")
            # No database row (legacy store): the old discovery still finds a pack.
            self.assertEqual(tg_files.find_ready_pack_dir(9, {"products_dir": str(products),
                                                              "db_path": str(Path(tmp) / "none.db")}).name,
                             "9-a-old-version")


if __name__ == "__main__":
    unittest.main()
