import json
import unittest
from unittest.mock import patch
import always_on
import daily_report
import tests.test_cxo_alarm_worker as cxo_alarm_worker_tests
from tests.only_own import only_own_tests


def _isolated_last_run_line(reply):
    """Lead fix push126: on GitHub RUNNER_TEMP holds the real run state and agent_data.db is the real database, so
    these honesty checks must not read them (runs #1091-#1102 kept running old code because of that)."""
    import os, tempfile
    from unittest import mock
    import guardrails
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "empty.db")
        guardrails.connect(db).close()
        env = {k: v for k, v in os.environ.items() if k != "RUNNER_TEMP"}
        with mock.patch.dict(os.environ, env, clear=True):
            return daily_report.last_run_line(reply, db_path=db, state_path=os.path.join(tmp, "missing.json"))


@only_own_tests
class Watchdog(cxo_alarm_worker_tests.AlarmButtonTests):
    def test_ninety_minutes_without_success_dispatches_at_most_each_thirty(self):
        self.run_case(r"""
updates=[];
values.set('runs',JSON.stringify({month:'2026-11',minutes:19999,lastSuccess:now-90*60000,runEnded:now-5*60000}));
assert.equal((await worker.tick(env,now,fetchFn)).action,'watchdog');
assert.equal((await worker.tick(env,now+29*60000,fetchFn)).action,'idle');
assert.equal((await worker.tick(env,now+30*60000,fetchFn)).action,'watchdog');
assert.deepEqual(dispatchCalls().map(x=>JSON.parse(x.options.body).inputs.reason),['watchdog','watchdog']);
""")
    def test_mac_and_owner_hard_cap_still_win(self):
        self.run_case(r"""
updates=[];
values.set('runs',JSON.stringify({lastSuccess:now-120*60000,month:'2026-11',minutes:30000}));
assert.equal((await worker.tick(env,now,fetchFn)).action,'budget-wait');
values.set('mac',String(now));
assert.equal((await worker.tick(env,now,fetchFn)).action,'mac-alive');
assert.equal(dispatchCalls().length,0);
""")
    def test_refusal_reserves_cooldown_and_waits_for_three_hour_outage(self):
        self.run_case(r"""
updates=[];dispatchOK=false;
values.set('runs',JSON.stringify({lastSuccess:now-120*60000}));
assert.equal((await worker.tick(env,now,fetchFn)).action,'watchdog-failed');
await worker.tick(env,now+60000,fetchFn);
await worker.tick(env,now+30*60000,fetchFn);
const notices=calls.filter(c=>c.url.includes('/sendMessage'));
assert.equal(notices.length,0); // outage is still below three hours
assert.equal(dispatchCalls().length,2);
""")
    def test_only_successful_end_advances_good_run_even_across_month(self):
        self.run_case(r"""
env.WORKER_SECRET='fixture';
const end=async(body,time)=>worker.handle(new Request('https://clock.example/run',{method:'POST',headers:{Authorization:'Bearer fixture'},body:JSON.stringify({phase:'end',minutes:2,...body})}),env,time,fetchFn);
await end({success:true},now);
await end({success:false},now+120*60000);
assert.equal(JSON.parse(values.get('runs')).lastSuccess,now);
const response=await worker.handle(new Request('https://clock.example/status',{headers:{Authorization:'Bearer fixture'}}),env,now+121*60000,fetchFn);
assert.equal((await response.json()).minutes_since_last_success,121);
""")


class Report(unittest.TestCase):
    def test_success_is_reported_only_when_cycle_really_ran(self):
        for status,ran,expected in [('success','true',True),('failure','true',False),('success','false',False)]:
            with patch.object(always_on,'run_finished',return_value={'ok':True}) as finish:
                always_on.main(['report'],env={'CYCLE_STATUS':status,'ROBOT_RAN':ran})
            self.assertEqual(finish.call_args.kwargs['success'],expected)
    def test_actual_age_and_unknown_are_honest(self):
        self.assertEqual(_isolated_last_run_line({'minutes_since_last_success':95}),'Last good run: 95 min ago')
        self.assertIn('successful run timestamp ledu',_isolated_last_run_line({'minutes_since_last_run':2}))
