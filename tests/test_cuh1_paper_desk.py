"""CUH-1: paper trading desk with fake prices: virtual ledger only, never a broker, off by default."""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import paper_desk

DAY0 = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cuh1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")

    def days(self, series, start=DAY0):
        """Run one paper day per price row {symbol: price}."""
        out = []
        for i, row in enumerate(series):
            def price(symbol, row=row):
                if symbol not in row:
                    raise paper_desk.NoPrices("missing")
                return row[symbol]
            out.append(paper_desk.run_day(self.db, start + dt.timedelta(days=i), price))
        return out


class DeskTests(Base):
    def test_off_by_default(self):
        self.assertFalse(paper_desk.is_on(self.db))
        self.assertEqual(self.days([{"SPY": 100}])[0]["status"], "off")
        self.assertEqual(paper_desk.sunday_line(self.db, DAY0), "")

    def test_rules_buy_over_average_sell_under_and_week_line(self):
        paper_desk.set_on(True, self.db)
        rising = [{"SPY": 100 + i} for i in range(6)]            # day 6 above the 5-day average -> buy
        falling = [{"SPY": 90}]                                    # far under the average -> sell
        results = self.days(rising + falling)
        self.assertEqual([r["trades"] for r in results], [0, 0, 0, 0, 0, 1, 1])
        with paper_desk.connect(self.db) as conn:
            trades = conn.execute("SELECT symbol, side, qty, price FROM paper_trades ORDER BY id").fetchall()
        self.assertEqual([(s, side) for s, side, _, _ in trades], [("SPY", "buy"), ("SPY", "sell")])
        self.assertAlmostEqual(trades[0][2] * trades[0][3], paper_desk.START_BALANCE * paper_desk.MAX_WEIGHT, delta=1)
        held, cash = paper_desk.positions(self.db)
        self.assertEqual(held, {})
        expected = (cash - paper_desk.START_BALANCE) / paper_desk.START_BALANCE * 100
        line = paper_desk.sunday_line(self.db, DAY0 + dt.timedelta(days=6))
        self.assertEqual(line, f"Paper: {expected:+.1f}% week")
        self.assertRegex(line, r"^Paper: [+-]\d+\.\d% week$")             # a percentage, never an amount

    def test_once_a_day(self):
        paper_desk.set_on(True, self.db)
        self.assertEqual(paper_desk.run_day(self.db, DAY0, lambda s: 100.0)["status"], "traded")
        self.assertEqual(paper_desk.run_day(self.db, DAY0 + dt.timedelta(hours=2), lambda s: 100.0)["status"],
                         "done_already")

    def test_no_price_source_skips_honestly(self):
        paper_desk.set_on(True, self.db)
        with mock.patch.dict(os.environ, {"ALPHAVANTAGE_API_KEY": ""}):
            result = paper_desk.run_day(self.db, DAY0)
        self.assertEqual(result["status"], "skipped")
        self.assertIn("Ee roju skip", paper_desk.status_text(self.db, DAY0))
        with paper_desk.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM paper_prices").fetchone()[0], 0)

    def test_official_free_api_shape(self):
        seen = []

        def opener(req, timeout=None):
            seen.append(req.full_url)
            return io.BytesIO(json.dumps({"Global Quote": {"01. symbol": "SPY", "05. price": "612.3400"}}).encode())
        with mock.patch.dict(os.environ, {"ALPHAVANTAGE_API_KEY": "demo-test"}):
            self.assertEqual(paper_desk.alpha_vantage("SPY", opener), 612.34)
            self.assertTrue(seen[0].startswith("https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=SPY"))
            with self.assertRaises(paper_desk.NoPrices):
                paper_desk.alpha_vantage("SPY", lambda req, timeout=None: io.BytesIO(b'{"Note": "rate limit"}'))

    def test_never_a_broker(self):
        source = (ROOT / "paper_desk.py").read_text().lower()
        code = "\n".join(line for line in source.splitlines() if not line.strip().startswith(("#", '"', "*")))
        for word in ("zerodha", "kite", "upstox", "alpaca", "robinhood", "interactive brokers", "place_order", "submit_order"):
            self.assertNotIn(word, code)
        self.assertEqual(re.findall(r"https://[\w./-]+", source), ["https://www.alphavantage.co/query"])

    def test_paper_switch_through_call_plugins(self):
        import telegram_inbox
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "send_text", return_value=True):
            reply = telegram_inbox.call_plugins("/paper on", "t", SAMPLE_CHAT_ID, db_path=self.db)[1]
        self.assertIn("Paper desk: ON (virtual matrame", reply["text"])
        self.assertNotRegex(reply["text"], r"100,?000|\$")
        self.assertTrue(paper_desk.is_on(self.db))

    def test_wired_into_inbox_run_and_sunday_card(self):
        root = Path(__file__).resolve().parent.parent
        inbox = (root / "telegram_inbox.py").read_text(encoding="utf-8")
        diet = (root / "message_diet.py").read_text(encoding="utf-8")
        self.assertIn("paper_desk.run_day(db_path)", inbox)
        guard = inbox.rindex('if os.environ.get("CHILLI_TEST") != "1"', 0, inbox.index("paper_desk.run_day"))
        self.assertIn("rd_scout.weekly", inbox[guard:inbox.index("paper_desk.run_day")])   # same test-skipped block
        self.assertIn("paper_desk.sunday_line(db_path,now)", diet)


if __name__ == "__main__":
    unittest.main()
