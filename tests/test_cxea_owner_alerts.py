import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock
import run_failure as f


class Alerts(unittest.TestCase):
    def test_plain_fallback_one_incident_and_fixed_once(self):
        with tempfile.TemporaryDirectory() as d:
            state, summary = Path(d)/'state', Path(d)/'failure'
            f.write_summary(summary,'tests',f.ERRORS['AssertionError'])
            out=[]
            def send(text):
                out.append(f.owner_text(text))
                return True
            env={'ROBOT_FALLBACK':'fallback'}
            for now in (100000,100010,125000,186000):
                f.finish('success',state,summary,send,env,now=now)
            self.assertEqual(out,[f.TENGLISH_STARTED])
            f.finish('success',state,summary,send,env,now=186411)
            self.assertEqual(out,[f.TENGLISH_STARTED])  # X26-O: no next-day reminder for the same incident.
            summary.unlink()
            f.finish('success',state,summary,send,env,now=186420)
            f.finish('success',state,summary,send,env,now=186430)
            self.assertEqual(out[-1],f.FIXED)
            self.assertEqual(out.count(f.FIXED),1)
            for text in out:
                for forbidden in ('paste','Codex','worker','runbook','test_run_failure'):
                    self.assertNotIn(forbidden,text)
    def test_different_problem_gets_its_own_notice(self):
        with tempfile.TemporaryDirectory() as d:
            state, summary = Path(d)/'state', Path(d)/'failure'
            send=Mock(return_value=True)
            for step,now in (('tests',100000),('tests',100001),('build',100002)):
                f.write_summary(summary,step,f.UNKNOWN)
                f.finish('failure',state,summary,send,{},now=now)
            self.assertEqual(send.call_count,2)

    def test_recovery_allows_one_notice_for_a_new_incident(self):
        with tempfile.TemporaryDirectory() as d:
            state, summary = Path(d)/'state', Path(d)/'failure'
            out=Mock(return_value=True)
            f.write_summary(summary,'tests',f.UNKNOWN)
            for now in (100000,100001):
                f.finish('failure',state,summary,out,{},now=now)
            summary.unlink()
            f.finish('success',state,summary,out,{},now=100002)
            f.write_summary(summary,'tests',f.UNKNOWN)
            for now in (100003,100004):
                f.finish('failure',state,summary,out,{},now=now)
            self.assertEqual(out.call_count,3)  # original notice, recovery, then one new-incident notice

    def test_exhausted_problem_never_starts_a_fourth_attempt_next_day(self):
        import autofix_retry as retries
        with tempfile.TemporaryDirectory() as d:
            state, summary = Path(d)/'state', Path(d)/'failure'
            f.write_summary(summary,'tests',f.UNKNOWN)
            safe=f.read_summary(summary)
            retry=retries.start_request(safe,{'GITHUB_RUN_ID':'10'})
            retry.update(attempt=3,phase='exhausted')
            retries.save_retry(state,retry)
            dispatch=Mock(return_value=True)
            outcome=f.start_autofix(state,summary,safe,5,True,{'GITHUB_TOKEN':'fixture'},200000,dispatch)
            self.assertEqual(outcome,f.autofix_not_started('lead check kavali'))
            dispatch.assert_not_called()
