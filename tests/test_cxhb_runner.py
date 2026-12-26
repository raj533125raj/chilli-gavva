import os
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from tools import run_tests_chunked as runner

class RunnerCapacity(unittest.TestCase):
    def test_four_cpu_default_and_small_machine_and_override_cap(self):
        with patch.object(os,'cpu_count',return_value=4):
            self.assertEqual(runner.default_jobs({'GITHUB_ACTIONS':'true'}),4)
        for cores,want in ((None,1),(1,1),(2,2),(3,2),(4,4),(32,4)):
            with patch.object(os,'cpu_count',return_value=cores):
                self.assertEqual(runner.default_jobs({}),want)
        self.assertEqual(runner.default_jobs({'CHILLI_TEST_JOBS':'20'}),4)

    def test_splits_cover_every_format_exactly_once_and_keep_shared_fixtures(self):
        from tools.sell_proof import FORMAT_ORDER
        from tests.shared_out import FAMILIES,part
        for family,parts in FAMILIES.items():
            self.assertEqual(sorted(kind for n in range(parts) for kind in part(FORMAT_ORDER,n,family)),sorted(FORMAT_ORDER),family)
        source=['tests.test_cxw_product_integration','tests.test_cce_robot_day',
                'tests.test_ocg_all_commands_real_packs','tests.test_och_secret_sweep']
        chunks=runner.split_slow_chunks([[m] for m in source])
        self.assertEqual(len(chunks),3)  # X26: both sweeps share the real-pack cache process; Y2-B: the others have files of their own
        self.assertIn(source[2:],chunks)
        self.assertEqual(sum(chunk.count(source[2]) for chunk in chunks),1)
        self.assertEqual(sum(chunk.count(source[3]) for chunk in chunks),1)

    def test_four_workers_really_overlap_and_output_keeps_input_order(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ('a','b','c','d'):(Path(temp)/('test_'+name+'.py')).write_text('')
            gate=threading.Barrier(4);seen=[];logs=[]
            def run(cmd,**kw):
                seen.append(cmd[-1]);gate.wait(timeout=5)
                return subprocess.CompletedProcess(cmd,0,stdout='Ran 1 test in 0.001s\nOK\n')
            rc=runner.run_all_chunked(tests_dir=temp,jobs=4,runner=run,log_func=logs.append)
            self.assertEqual(rc,0);self.assertEqual(len(seen),4)
            outputs=[s for s in logs if s.startswith('[Chunk')]
            self.assertTrue(all('[Chunk '+str(n)+'/4]' in outputs[n-1] for n in range(1,5)),outputs)
