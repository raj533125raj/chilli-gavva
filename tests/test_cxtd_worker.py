from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('node'),'Node not installed')
class Worker(unittest.TestCase):
    def test_real_node_webhook_and_existing_alarm_suites(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run(['node','--test','deploy/cloudflare_alarm_worker.test.mjs','deploy/telegram_webhook.test.mjs'],cwd=root,capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('pass 25',result.stdout)
