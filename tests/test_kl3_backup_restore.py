"""KPC: backup restore check uses copies in temp, never touches real files."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

import backup_restore_check
from scripts import db_crypt


class TestKL3BackupRestore(unittest.TestCase):
    def _make_state(self, root: Path, key="test-key"):
        root.mkdir(parents=True, exist_ok=True)
        db = root / "agent_data.db"
        with sqlite3.connect(db) as conn:
            conn.execute("CREATE TABLE product_builds(id INTEGER PRIMARY KEY, status TEXT)")
            conn.execute("INSERT INTO product_builds(status) VALUES ('built')")
            conn.execute("INSERT INTO product_builds(status) VALUES ('built')")
            conn.execute("CREATE TABLE approvals(id INTEGER PRIMARY KEY, status TEXT)")
            conn.execute("INSERT INTO approvals(status) VALUES ('approved')")
        products = root / "exported_content" / "products"
        (products / "1-pack").mkdir(parents=True)
        (products / "1-pack" / "file.txt").write_text("ok", encoding="utf-8")
        (products / "2-pack").mkdir(parents=True)
        (products / "2-pack" / "file.txt").write_text("ok2", encoding="utf-8")
        env = {"DB_KEY": key}
        db_crypt.encrypt(str(db), str(root / "agent_data.db.enc"), environ=env)
        db_crypt.pack_products(str(products), str(root / "products.tar.gz.enc"), environ=env)
        return env

    def test_restore_check_ok_with_fake_state(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env = self._make_state(root)
            res = backup_restore_check.check_restore(root=root, db_path=str(root / "agent_data.db"), environ=env)
            self.assertTrue(res["ok"], res)
            self.assertEqual(backup_restore_check.owner_line(res), "")

    def test_restore_check_detects_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env = self._make_state(root)
            # mutate live db after backup
            with sqlite3.connect(root / "agent_data.db") as conn:
                conn.execute("INSERT INTO product_builds(status) VALUES ('built')")
            res = backup_restore_check.check_restore(root=root, db_path=str(root / "agent_data.db"), environ=env)
            self.assertFalse(res["ok"])
            self.assertIn("product_builds", res["reason"])
            self.assertIn("Backup restore check", backup_restore_check.owner_line(res))

    def test_weekly_runs_once(self):
        import datetime
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env = self._make_state(root)
            db = str(root / "agent_data.db")
            sunday = datetime.datetime(2026, 12, 6, tzinfo=datetime.timezone.utc)
            r1 = backup_restore_check.run_weekly(db_path=db, now=sunday, root=root, environ=env)
            self.assertTrue(r1["ran"])
            r2 = backup_restore_check.run_weekly(db_path=db, now=sunday, root=root, environ=env)
            self.assertFalse(r2["ran"])

    def test_does_not_touch_real_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            env = self._make_state(root)
            real_db = root / "agent_data.db"
            real_enc = root / "agent_data.db.enc"
            real_prod = root / "products.tar.gz.enc"
            before = {
                "db": real_db.read_bytes(),
                "enc": real_enc.read_bytes(),
                "prod": real_prod.read_bytes(),
            }
            res = backup_restore_check.check_restore(root=root, db_path=str(real_db), environ=env)
            self.assertTrue(res["ok"])
            self.assertEqual(before["db"], real_db.read_bytes())
            self.assertEqual(before["enc"], real_enc.read_bytes())
            self.assertEqual(before["prod"], real_prod.read_bytes())

    def test_missing_key_reports_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._make_state(root)
            res = backup_restore_check.check_restore(root=root, db_path=str(root / "agent_data.db"), environ={})
            self.assertFalse(res["ok"])
            self.assertIn("DB_KEY", res["reason"])


if __name__ == "__main__":
    unittest.main()
