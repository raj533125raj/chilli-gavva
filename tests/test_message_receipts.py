"""A restored stale DB cannot restore permission to send the same message."""
import datetime as dt
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import daily_receipts
import message_diet as diet


class Refs:
    def __init__(self):self.refs=set()
    def call(self,method,path,data=None):
        if path=='/git/ref/heads/main':return {'object':{'sha':'a'*40}}
        if path.startswith('/git/matching-refs/'):
            prefix='refs/'+path.removeprefix('/git/matching-refs/')
            return [{'ref':ref} for ref in self.refs if ref.startswith(prefix)]
        if method=='POST':
            if data['ref'] in self.refs:raise OSError('existing reference')
            self.refs.add(data['ref']);return {'ref':data['ref']}
        ref='refs/'+path.removeprefix('/git/ref/')
        if ref not in self.refs:raise OSError('unavailable')
        return {'ref':ref}


class DurableMessages(unittest.TestCase):
    def test_offline_workflow_world_runs_the_actual_git_ref_http_protocol(self):
        import autofix
        from tools import robot_sim_world as world
        with tempfile.TemporaryDirectory() as tmp,patch.object(world,'SIM_DIR',tmp),patch('urllib.request.urlopen',side_effect=world.fake_urlopen):
            api=autofix.GitHub({'GITHUB_REPOSITORY':'fixture/robot','GITHUB_TOKEN':'fixture'})
            for letter in ('a','b','c','d'):
                self.assertTrue(daily_receipts.message_claim('2026-11-29',letter*64,'urgent',env={},api=api))
                self.assertTrue(daily_receipts.confirm_message('2026-11-29',letter*64,env={},api=api))
            self.assertFalse(daily_receipts.message_claim('2026-11-29','e'*64,'urgent',env={},api=api))
            self.assertEqual(len(daily_receipts.confirmed_messages('2026-11-29',env={},api=api)),4)

    def test_confirmed_hash_count_combines_robot_and_worker_without_text(self):
        api=Refs();day='2026-11-29'
        for digest in ('a'*64,'b'*64):
            self.assertTrue(daily_receipts.message_claim(day,digest,'urgent',env={},api=api))
            self.assertTrue(daily_receipts.confirm_message(day,digest,env={},api=api))
        self.assertTrue(daily_receipts.message_claim(day,'c'*64,'urgent',env={},api=api))
        self.assertEqual(daily_receipts.confirmed_messages(day,env={},api=api),{'a'*64,'b'*64})
        self.assertEqual(daily_receipts.confirmed_messages('2026-11-30',env={},api=api),set())

    def test_three_failed_saves_each_card_once_local_and_remote(self):
        for remote in (False,True):
            with self.subTest(remote=remote),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);db=root/'robot.db';old=root/'before.db'
                with diet.connect(str(db)):pass
                shutil.copy2(db,old)
                sent=[];api=Refs()
                real=daily_receipts.message_claim
                def claim(day,digest,kind,db_path,env=None):
                    return real(day,digest,kind,db_path,env={},api=api if remote else None)
                with patch.object(daily_receipts,'message_claim',side_effect=claim):
                    for crash in range(3):
                        shutil.copy2(old,db)
                        for hour in (3,14):
                            now=dt.datetime(2026,11,29,hour,tzinfo=dt.timezone.utc)
                            diet.scheduled(lambda text:sent.append(text) or True,str(db),now)
                self.assertEqual(len(sent),2)
                self.assertEqual([s.splitlines()[0] for s in sent],['Ee roju','Ee roju em ayyindi'])
                self.assertEqual(len(api.refs),4 if remote else 0)

    def test_restored_budget_caps_distinct_urgent_messages_at_four(self):
        api=Refs();day='2026-11-29'
        for number in range(8):
            digest=hashlib.sha256(('sale receipt '+str(number)).encode()).hexdigest()
            self.assertEqual(daily_receipts.message_claim(day,digest,'urgent',env={},api=api),number<4)
        for kind in ('morning','evening'):
            self.assertTrue(daily_receipts.message_claim(day,hashlib.sha256(kind.encode()).hexdigest(),kind,env={},api=api))
        text='\n'.join(api.refs)
        self.assertNotIn('sale receipt',text)
        self.assertNotIn('token',text)

    def test_unavailable_or_ambiguous_ledger_suppresses_delivery(self):
        class Ambiguous(Refs):
            def call(self,*args,**kwargs):
                result=super().call(*args,**kwargs)
                if args[0]=='POST':raise TimeoutError('write may have succeeded')
                return result
        digest='a'*64
        for api in (Ambiguous(),None):
            self.assertFalse(daily_receipts.message_claim('2026-11-29',digest,'morning',
                env={'GITHUB_ACTIONS':'true'},api=api))

    def test_next_day_has_fresh_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            for day in ('2026-11-29','2026-11-30'):
                self.assertTrue(daily_receipts.message_claim(day,'a'*64,'morning',str(Path(tmp)/'db'),env={}))
                self.assertFalse(daily_receipts.message_claim(day,'a'*64,'morning',str(Path(tmp)/'db'),env={}))


if __name__=='__main__':unittest.main()
