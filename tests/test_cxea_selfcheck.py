import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import guardrails
import telegram_inbox as inbox
import telegram_selfcheck as check


class SelfCheck(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=str(Path(self.tmp.name)/'owner.db')
        guardrails.connect(self.db).close()
    def test_validator_flags_each_real_problem(self):
        for messages,crash,reason in (([],False,'no_reply'),(['x'],False,'missing_next'),
            (['x\n'*16+'Next: /status'],False,'long_reply'),
            (['tg_bad\nNext: /status'],False,'inside_name'),(['Next: /status'],True,'crash')):
            self.assertEqual(check.check_reply(messages,crash),reason)
        self.assertEqual(check.check_reply(['Bagundi\nNext: /status']),'')
    def test_registry_contains_every_declared_command_and_phrase(self):
        import tg_menu
        values=check.cases()
        for entry in tg_menu.collect_all_commands():
            self.assertIn(entry['cmd'],values)
            for word in entry.get('words',[]):self.assertIn(word,values)
        self.assertTrue(set(check.TALK)<=set(values))
    def test_real_isolated_run_reports_actual_counts_and_preserves_owner_rows(self):
        report=check.run(self.db,dt.datetime(2026,11,27,tzinfo=dt.timezone.utc))
        self.assertEqual(report['ok']+len(report['problems']),report['total'])
        self.assertGreater(report['total'],38)
        self.assertIn('tg_autolist',report['handlers_seen'])
        # Only the report was saved in the owner DB; sandbox command mutations never escape.
        self.assertFalse(guardrails.is_paused(self.db))
        with guardrails.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM approvals').fetchone()[0],0)
        same=check.run(self.db,dt.datetime(2026,11,27,tzinfo=dt.timezone.utc),runner=lambda *a,**k:self.fail('already checked'))
        self.assertEqual(report,same)
    def test_inbox_plugin_is_reachable_with_fake_run(self):
        with patch.object(check,'run',return_value={}) as run:
            handled,result=inbox.call_plugins('/selfcheck','fixture',int('1234' '5678'),db_path=self.db)
        self.assertTrue(handled);run.assert_not_called()        # Y3-A: he never waits for it; the next robot run plays it
        import phone_later
        self.assertEqual(phone_later.waiting(self.db),['selfcheck'])
        self.assertIn('Next:',result['text'])
    def test_core_handler_exception_is_friendly_and_logged_without_secret(self):
        private='selfcheck-fixture-private'
        with patch.dict(os.environ,{'GUMROAD_ACCESS_TOKEN':private}),patch.object(inbox,'status_text',side_effect=RuntimeError(private)):
            reply=inbox.handle_command('status',[],db_path=self.db)
        self.assertEqual(reply,check.FRIENDLY)
        self.assertNotIn(private,json.dumps(inbox.plugin_crashes(self.db)))

    def test_cached_failures_keep_the_repair_problem_reachable(self):
        import run_failure
        report={'day':'2026-11-27','total':2,'ok':1,'problems':[{'case':12,'problem':'missing_next'}]}
        inbox.set_state(check.KEY,json.dumps(report),self.db)
        with patch.dict(os.environ,{'RUNNER_TEMP':self.tmp.name}):
            result=check.run(self.db,dt.datetime(2026,11,27,tzinfo=dt.timezone.utc),runner=lambda *a,**k:self.fail('cached'))
        summary=run_failure.read_summary(Path(self.tmp.name)/'failure.txt')
        self.assertIn('Telegram self-check failed cases: 12',summary)
        import autofix
        self.assertIn('telegram_selfcheck.cases()',autofix.build_prompt(summary,'1'))

    def test_checker_timeout_is_saved_as_a_repair_problem(self):
        import subprocess
        with patch.dict(os.environ,{'RUNNER_TEMP':self.tmp.name}):
            result=check.run(self.db,runner=lambda *a,**k: (_ for _ in ()).throw(subprocess.TimeoutExpired('check',180)))
        self.assertEqual(result['problems'][0]['problem'],'checker_failed')
        import run_failure
        self.assertIn('Telegram self-check could not finish.',run_failure.read_summary(Path(self.tmp.name)/'failure.txt'))

    def test_registry_load_failure_reaches_repair_without_raw_module_details(self):
        import run_failure
        report={'problems':[{'case':999,'phrase':'tg_broken','problem':'load_error'}]}
        with patch.dict(os.environ,{'RUNNER_TEMP':self.tmp.name}):
            check.publish_problem(report)
        summary=run_failure.read_summary(Path(self.tmp.name)/'failure.txt')
        self.assertIn('Telegram self-check could not finish.',summary)
        self.assertNotIn('tg_broken',summary)
        self.assertEqual(run_failure.safe_detail('Telegram self-check failed cases: private'),run_failure.UNKNOWN)

    def test_actual_child_cannot_open_owner_database_or_write_through_directory_fd(self):
        import subprocess
        import sys
        outside=Path(self.tmp.name)/'outside.db'
        marker=Path(self.tmp.name)/'marker'
        marker.write_text('keep')
        sandbox=Path(self.tmp.name)/'sandbox';sandbox.mkdir()
        code="""
import os, sqlite3, sys
from pathlib import Path
import telegram_selfcheck as check
fd=os.open(sys.argv[2],os.O_RDONLY)
sys.addaudithook(check.audit_guard(Path(sys.argv[1])))
blocked=0
for operation in (lambda: sqlite3.connect(sys.argv[3]),lambda: os.remove('marker',dir_fd=fd)):
    try: operation()
    except PermissionError: blocked+=1
assert blocked==2
"""
        env=dict(os.environ,PYTHONPATH=str(Path(check.__file__).parent),PYTHONDONTWRITEBYTECODE='1')
        result=subprocess.run([sys.executable,'-c',code,str(sandbox),self.tmp.name,str(outside)],cwd=sandbox,env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(outside.exists());self.assertEqual(marker.read_text(),'keep')
