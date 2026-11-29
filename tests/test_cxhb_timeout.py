from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import run_failure as failure
from tools import last_green

class TimeoutFallback(unittest.TestCase):
    def test_successful_green_timeout_not_failure_once_until_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp)/'state';summary=Path(temp)/'summary'
            failure.write_summary(summary,'tests',failure.PENDING)
            send=Mock(return_value=True);dispatch=Mock()
            for now in (100000,100001,200000):
                self.assertEqual(failure.finish('success',state,summary,send,{'ROBOT_FALLBACK':'fallback'},dispatch,now),0)
            failure.finish('cancelled',state,summary,send,{},now=200001)
            failure.finish('success',state,summary,send,{'ROBOT_FALLBACK':'fallback'},now=200001)
            send.assert_called_once_with(failure.TEST_TIMEOUT_FALLBACK);dispatch.assert_not_called()
            summary.unlink();failure.finish('success',state,summary,send,{},now=200001)
            failure.write_summary(summary,'tests',failure.PENDING)
            failure.finish('success',state,summary,send,{'ROBOT_FALLBACK':'fallback'},now=200002)
            self.assertEqual(send.call_count,2)

    def test_failed_delivery_retried_and_failed_cycle_not_masked(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp)/'state';summary=Path(temp)/'summary'
            failure.write_summary(summary,'tests',failure.PENDING)
            send=Mock(side_effect=[False,True])
            for now in (100000,100001):
                failure.finish('success',state,summary,send,{'ROBOT_FALLBACK':'fallback'},now=now)
            self.assertEqual(send.call_count,2)
            self.assertEqual(failure.finish('failure',state,summary,Mock(),{'ROBOT_FALLBACK':'fallback'},now=100002),1)

    def test_real_timeout_selection_runs_green_then_saves_today_state(self):
        # Reuse the real git/state fixture; the runtime is executed, not stubbed.
        from tests.test_cxea_last_green import Fallback
        import subprocess
        case=Fallback();case.setUp()
        try:
            (case.repo/'app.py').write_text('bad test bytes')
            self.assertEqual(last_green.select(case.repo,case.work,'failure',case.baseline),'fallback')
            output=subprocess.check_output(['python3','-c',
                "from pathlib import Path; assert Path('app.py').read_text()=='green'; Path('agent_data.db').write_text('cycle finished')"],cwd=case.repo)
            last_green.restore_code(case.repo,case.work)
            self.assertEqual((case.repo/'agent_data.db').read_text(),'cycle finished')
        finally:case.doCleanups()
