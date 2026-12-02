"""KMF: doctor detects selltest/listing/backup/hook/price/channel signals."""
import os
import tempfile
import time
import unittest
from unittest import mock

import doctor
import guardrails


class KMFDoctorSignalsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False)
        self.tmp.close()
        self.db = self.tmp.name
        guardrails.connect(self.db).close()

    def tearDown(self):
        if os.path.exists(self.db):
            os.remove(self.db)

    def test_detects_backup_stale(self):
        # CNA-2: checked only where a backup can be checked (key in this run + single archive).
        with mock.patch("backup_check.verify", side_effect=RuntimeError("Backup missing")), \
                mock.patch.object(doctor, "_backup_checkable", return_value=True):
            items = doctor.detect_all_stuck_items(db_path=self.db, now_ts=time.time())
        self.assertTrue(any(i["category_type"] == "backup" for i in items))

    def test_no_backup_key_in_this_run_is_not_an_owner_item(self):
        with mock.patch.dict("os.environ", {}, clear=False) as env:
            env.pop("DB_KEY", None)
            items = doctor.detect_all_stuck_items(db_path=self.db, now_ts=time.time())
        self.assertFalse(any(i["category_type"] == "backup" for i in items))

    def test_detects_selltest_missing(self):
        fake_run = {"packs": [{"id": 7, "listed_url": "", "sample_url": ""}]}
        with mock.patch("selltest.active", return_value=fake_run), \
             mock.patch("selltest.day_number", return_value=1), \
             mock.patch("selltest.stats", return_value=[]):
            items = doctor.detect_all_stuck_items(db_path=self.db, now_ts=time.time())
        self.assertTrue(any(i["category_type"] == "selltest" and i["ident"] == 7 for i in items))

    def test_detects_listing_blocked_table(self):
        conn = guardrails.connect(self.db)
        conn.execute("CREATE TABLE listing_blocked (id INTEGER PRIMARY KEY, approval_id INTEGER, reason TEXT)")
        conn.execute("INSERT INTO listing_blocked (approval_id, reason) VALUES (9, 'missing image')")
        conn.commit()
        conn.close()
        items = doctor.detect_all_stuck_items(db_path=self.db, now_ts=time.time())
        self.assertTrue(any(i["category_type"] == "listing_blocked" for i in items))


if __name__ == "__main__":
    unittest.main()
