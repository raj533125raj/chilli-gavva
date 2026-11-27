from pathlib import Path
import shutil
import subprocess
import unittest
import daily_report


class Defaults(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'),'Node required')
    def test_worker_real_node_suite(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run(['node','--test',str(root/'deploy/cloudflare_alarm_worker.test.mjs')],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
    def test_report_uses_only_measured_run_count(self):
        self.assertEqual(daily_report._minutes(reply={'month_runs':7}),'GitHub runs: 7 this month (public repo — free)')
        self.assertIn('unknown',daily_report._minutes(reply={'month_minutes':7}))
