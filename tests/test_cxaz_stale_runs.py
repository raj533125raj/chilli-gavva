import tests.test_cxo_alarm_worker as cxo_alarm_worker_tests
from tests.only_own import only_own_tests
import daily_report
import unittest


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
class StaleRunTests(cxo_alarm_worker_tests.AlarmButtonTests):
    def test_old_run_overrides_pacing_but_not_hard_cap_or_dispatch_cooldown(self):
        self.run_case(r"""
updates=[];
env.MONTHLY_MINUTES_BUDGET=1700;env.MONTHLY_MINUTES_HARD_CAP=1900;
values.set('runs',JSON.stringify({month:'2026-11',minutes:1650,runStarted:now-720*60000,runEnded:now-710*60000}));
values.set('clock',JSON.stringify({lastDispatch:now-720*60000}));
assert.equal((await worker.tick(env,now,fetchFn)).action,'watchdog');
assert.equal((await worker.tick(env,now+31*60000,fetchFn)).action,'watchdog');
values.set('runs',JSON.stringify({month:'2026-11',minutes:1900,runEnded:now-720*60000}));
assert.equal((await worker.tick(env,now+211*60000,fetchFn)).action,'budget-wait');
""")

    def test_healthy_run_does_not_bypass_pacing(self):
        self.run_case(r"""
updates=[];
env.MONTHLY_MINUTES_BUDGET=1700;env.MONTHLY_MINUTES_HARD_CAP=1900;
values.set('runs',JSON.stringify({month:'2026-11',minutes:1650,runEnded:now-59*60000}));
assert.equal((await worker.tick(env,now,fetchFn)).action,'budget-wait');
""")

    def test_daily_report_uses_actual_run_age(self):
        self.assertEqual(_isolated_last_run_line({'minutes_since_last_success':720}),'Last good run: 720 min ago')
        self.assertIn('successful run timestamp ledu',_isolated_last_run_line({'minutes_since_last_dispatch':1}))
