"""Read-only card extraction, privacy, timezone boundaries and optional delivery."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import status_card


class StatusCardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / 'fixture.db'
        self.now = dt.datetime(2026, 12, 3, 20, 0, tzinfo=dt.timezone.utc)
        with sqlite3.connect(self.db) as conn:
            conn.executescript('CREATE TABLE listed_packs(approval_id INTEGER,store_url TEXT,listed_ts TEXT);'
                               'CREATE TABLE product_builds(status TEXT,ts TEXT);'
                               'CREATE TABLE approvals(id INTEGER,kind TEXT,status TEXT,title TEXT,payload TEXT,ts TEXT);'
                               'CREATE TABLE product_deliveries(approval_id INTEGER,status TEXT);'
                               'CREATE TABLE gumroad_settings(key TEXT,value TEXT);')
            conn.executemany('INSERT INTO listed_packs VALUES(?,?,?)', [(1, 'private-url', '2026-12-03T19:00:00Z'), (2, 'private-url', '2026-12-03T12:00:00Z')])
            conn.execute("INSERT INTO product_builds VALUES('built','2026-12-03T19:00:00Z')")
            for number in range(1, 6):
                conn.execute("INSERT INTO approvals VALUES(?,'public_draft','pending','private title','private payload',?)", (number, str(number)))
            conn.executemany('INSERT INTO gumroad_settings VALUES(?,?)', [('enabled', 'true'), ('probe', '{"ok":true}')])
        self.health = self.root / 'health.json'; self.health.write_text('{"status":"success","reason":"private detail"}')

    def card(self):
        return status_card.snapshot(self.db, self.now, self.root, self.health)

    def test_counts_use_owner_day_and_no_private_content_is_serialized(self):
        before = self.db.read_bytes()
        card = self.card()
        self.assertEqual((card['listed'], card['listed_today'], card['built_today']), (2, 1, 1))
        self.assertTrue(card['autolist'])
        self.assertEqual(len(card['waiting']), 3)
        self.assertNotIn('private', json.dumps(card))
        self.assertEqual(self.db.read_bytes(), before)
        self.assertLess(len(json.dumps(card).encode()), 2048)

    def test_missing_database_is_not_created(self):
        missing = self.root / 'missing.db'
        card = status_card.snapshot(missing, self.now, self.root, self.health)
        self.assertEqual(card['listed'], 0)
        self.assertFalse(missing.exists())

    def test_optional_endpoint_missing_or_old_is_cleanly_skipped(self):
        for response in (None, {}, {'error': 'not found'}):
            self.assertFalse(status_card.publish(self.card(), lambda path, payload: response))
        calls = []
        self.assertTrue(status_card.publish(self.card(), lambda *args: calls.append(args) or {'ok': True}))
        self.assertEqual(calls[0][0], '/status-card')

    def test_atomic_output_and_storage_failure_remain_honest(self):
        self.health.write_text('{"status":"failure"}')
        card = self.card(); path = self.root / 'card.json'
        status_card.write(card, path)
        self.assertEqual(json.loads(path.read_text()), card)
        self.assertEqual(card['health'], 'Robot malli try chestondi')
        self.assertEqual(card['storage'], 'Products: storage record ledu')

    def test_ready_items_are_not_reported_waiting_and_probe_failure_is_off(self):
        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET status='approved'")
            conn.executemany("INSERT INTO product_deliveries VALUES(?,'ready')", [(n,) for n in range(1, 6)])
            conn.execute("UPDATE gumroad_settings SET value='{}' WHERE key='probe'")
        self.assertFalse(self.card()['autolist'])
        self.assertEqual(self.card()['waiting'], [])
