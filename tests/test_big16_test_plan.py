"""FAST is bounded; FULL baselines are independent of saved-cycle green revisions."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import run_tests_chunked as chunks, ci_test_plan, ci_fast_suite
from tests.test_cxde_workflow_order import yaml, RUBY

ROOT=Path(__file__).resolve().parents[1]


class TestSplit(unittest.TestCase):
    def test_fast_keeps_all_required_guards_and_critical_units(self):
        modules=set(ci_fast_suite.FAST_MODULES)
        self.assertTrue({'tests.test_r22_markdown_currency','tests.test_secret_guard',
            'tests.test_autofix_control_copy','tests.test_cycle_safety','tests.test_cxea_last_green'}<=modules)
        self.assertLess(len(modules),30)
        for module in modules:self.assertTrue((ROOT/(module.replace('.','/')+'.py')).is_file())

    def test_real_chunk_measurements_are_serialized_with_modules_and_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/'times.json'
            def runner(cmd,**kwargs):
                return subprocess.CompletedProcess(cmd,0,'Ran 2 tests in 0.010s\n\nOK\n','')
            with patch.object(chunks,'discover_test_modules',return_value=['tests.test_cycle_safety']):
                self.assertEqual(chunks.run_all_chunked(runner=runner,log_func=lambda _:None,report=report),0)
            data=json.loads(report.read_text())
            self.assertEqual(data['tests'],2);self.assertTrue(data['passed'])
            self.assertEqual(data['chunks'][0]['modules'],['tests.test_cycle_safety'])
            self.assertGreaterEqual(data['chunks'][0]['seconds'],0)

    def test_full_parity_includes_live_shape_driver_and_sunday_clock(self):
        from tools import ci_parity
        source=Path(ci_parity.__file__).read_text()
        self.assertIn('tools/big16_rehearsal.py',[row[3][0] for row in ci_parity.REHEARSALS])
        self.assertIn('ok = rehearsal(name, work, repo, hosted, env) and ok',source)
        self.assertIn('2026-11-29T06:30:00+00:00',ci_parity.CLOCKS)
        self.assertEqual(len(ci_parity.CLOCKS),4)

    def test_live_selling_days_have_independent_timeout_budgets(self):
        split=chunks.split_slow_chunks([['tests.test_big16_sell_day']])
        self.assertEqual(len(split),2)
        self.assertTrue(all(len(chunk)==1 for chunk in split))
        self.assertIn('test_normal_saved_day',split[0][0])
        self.assertIn('test_timeout_saved_day',split[1][0])

    @unittest.skipUnless(yaml is not None or RUBY,'YAML parser required')
    def test_workflow_tests_every_cycle_but_uses_separate_full_pass_baseline(self):
        from tests.test_cxde_workflow_order import parse_workflow
        steps=parse_workflow()['jobs']['cycle']['steps']
        tests=next(s for s in steps if s.get('id')=='tests')
        self.assertNotIn('test_plan.outputs.run',tests['if'])
        self.assertIn('--suite',tests['run']);self.assertIn('--report',tests['run'])
        self.assertNotIn('git checkout',tests['run'])
        self.assertNotIn('DB_KEY',tests.get('env',{}))
        plan=next(s for s in steps if s.get('id')=='test_plan')
        self.assertIn('robot-full-sha.txt',plan['run'])
        remember=next(s for s in steps if s.get('id')=='full_pass')
        self.assertIn("steps.tests.outcome == 'success'",remember['if'])
        self.assertIn("steps.test_plan.outputs.run == 'true'",remember['if'])
        nightly=(ROOT/'.github/workflows/nightly-tests.yml').read_text()
        self.assertIn('workflow_dispatch:',nightly)
        self.assertIn('scripts/ci_parity.sh',nightly)
        self.assertIn('30 20 * * *',nightly)


if __name__=='__main__':unittest.main()
