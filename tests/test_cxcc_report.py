"""Exact owner-first daily card for the reported November queue shape."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import daily_report
import guardrails
import product_builder

NOW=dt.datetime(2026,11,26,7,tzinfo=dt.timezone.utc)

class DailyCard(unittest.TestCase):
    def setUp(self):
        # On GitHub RUNNER_TEMP holds the real run state (robot-failure-state.json); this exact-card test must not
        # read it (found by ci_parity --github-like, the same problem as lead push126).
        import os
        env = {k: v for k, v in os.environ.items() if k != 'RUNNER_TEMP'}
        self.enterContext(patch.dict(os.environ, env, clear=True))

    def test_exact_live_shape_and_order(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db');products=Path(temp)/'products'
            with guardrails.connect(db) as conn:
                for i in range(16):
                    conn.execute("INSERT INTO approvals(ts,kind,title,status) VALUES(?,'scout_idea','Research proposal','pending')",(NOW.isoformat(),))
            for i in range(32):
                product_builder._record(db,1000+i,'needs_fix',note='truth_or_build: Failed to parse spec')
            with guardrails.connect(db) as conn:
                conn.execute('UPDATE product_builds SET ts=?',(NOW.isoformat(),))
            measured={'built':0,'upload_ready':9,'packs':[]}
            with patch('product_counts.snapshot',return_value=measured), \
                 patch('product_counts.sell_test_line',return_value='Sell test ready: 8/8 packs'), \
                 patch('llm_router.provider_reason_lines',return_value=['Cloudflare: key ledu; owner setup chudandi.']):
                text=daily_report.daily_text(db,NOW,status_fn=lambda:{},products_dir=products)
            expected='''Meeru cheyali: /gumroad guide — Gumroad Settings → Advanced → Create application → Generate access token; GitHub Settings → Secrets and variables → Actions → New repository secret: GUMROAD_ACCESS_TOKEN.
Chilli Gavva daily report (2026-11-26)
Drafts: 0 made, 0 waiting, 0 approved (last 24h); Auto-decided (last 24h): 0 approved, 0 rejected
Products built: 0; Built products (last 24h): none
Product drafts waiting: 0; Proposals waiting: 16 + 0 Self-Improvement (product drafts kaadu, meere decide); Approved today: 0 (owner 0, auto 0); Built today: 0 / queue 0 / why waiting: queue complete; Needs fix today: 32 (top: truth_or_build: Failed to parse spec) — robot fix chestondi 32, owner decision kavali 0; Council pass rate today: completed reviews levu
Upload packs ready: 9 (send /packs to see them); Listed: 0
Sell test ready: 8/8 packs
GitHub runs: unknown this month (alarm clock not reachable); Door bell: unknown; Last good run: record ledu (alarm/cache lo successful run timestamp ledu)
/buttontest median: measure ledu (last 24h measured press results levu; /buttontest press cheyandi); Button presses received in the last 24h: 0
Errors: none; Telegram self-check: next run lo check chestundi
Next step for owner: Gumroad setup okkasari cheyandi; Next: /gumroad guide — Gumroad Settings → Advanced → Create application → Generate access token; GitHub Settings → Secrets and variables → Actions → New repository secret: GUMROAD_ACCESS_TOKEN.
AI: not used in the last day
Cloudflare: key ledu; owner setup chudandi.'''
            self.assertEqual(text,expected)
            self.assertLessEqual(len(text.splitlines()),20)
    def test_max_twenty_lines_on_sunday_with_real_provider_diagnostics(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db')
            for day in (NOW,NOW+dt.timedelta(days=3)):
                text=daily_report.detailed_report_text(db,day,status_fn=lambda:{},products_dir=Path(temp)/'products')
                self.assertTrue(text.startswith('Meeru cheyali:'))
                self.assertLessEqual(len(text.splitlines()),20,text)
                self.assertGreater(text.index('AI:'),text.index('Products built:'))
