import datetime as dt
import io
import json
import os
from pathlib import Path
import re
import ast
import tempfile
import unittest
from unittest.mock import patch
import cycle_safety
import message_diet as diet
import run_failure
import runtime_health
from tools import auto_rollback, workflow_rehearsal as workflow


class OwnerNotices(unittest.TestCase):
    def check(self,text):
        self.assertLessEqual(len(text.splitlines()),5,text)
        self.assertEqual(text.count('Next:'),1,text)
        self.assertNotRegex(text,r'\b\w+_\w+\b|\b\w+\.(?:py|yml|json|db)\b|\b[A-Za-z]+Error\b')

    def test_every_day_morning_evening_and_sunday_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/'robot.db')
            for day in range(7):
                now=dt.datetime(2026,11,23+day,7,tzinfo=dt.timezone.utc)
                for group in ('robot','draft','post','trend','council','proposal','optional'):
                    diet.enqueue('Useful update',db,now,group=group)
                for kind in ('morning','evening'):
                    with self.subTest(day=day,kind=kind): self.check(diet.card(kind,db,now))

    def test_all_failure_repair_save_and_rollback_templates(self):
        notices=[run_failure.TENGLISH_STARTED,run_failure.TENGLISH_SETUP,run_failure.TENGLISH_TRIED,
                 run_failure.TENGLISH_NOT_STARTED,run_failure.TENGLISH_REPAIR_STOPPED,
                 run_failure.TEST_TIMEOUT_FALLBACK,run_failure.FIXED,auto_rollback.NOTICE]
        notices += [line for _,line in run_failure.TENGLISH_LINES]
        tree=ast.parse((workflow.ROOT/'tools/last_green.py').read_text())
        selected=[node.args[0].value for node in ast.walk(tree) if isinstance(node,ast.Call)
                  and isinstance(node.func,ast.Attribute) and node.func.attr=='send_notice'
                  and node.args and isinstance(node.args[0],ast.Constant)]
        self.assertTrue(selected)
        notices += [text+'\nNext: /health chudandi.' for text in
                    (cycle_safety.SAVE_PAUSED,cycle_safety.SAVE_RECOVERED,*selected)]
        for text in notices:
            with self.subTest(text=text):self.check(text)
        worker=(workflow.ROOT/'deploy/cloudflare_alarm_worker.js').read_text()
        text=re.search(r'const text = ("Robot 3 gantalu.*?");',worker)[1]
        self.check(json.loads(text))

    def test_real_listing_sale_and_sample_templates(self):
        import gumroad_autolist, gumroad_sales
        self.check(gumroad_autolist.listing_notice(1,'Useful Pack','https://gumroad.com/l/useful'))
        for sample in (False,True):self.check(gumroad_sales.sale_notice('Useful Pack',sample))

    def test_health_every_failure_step_is_plain_and_short(self):
        data=dict(last_good_save=None,last_failed_reason='ModuleNotFoundError: a required Python module is missing.',
                  fallback_count_today=2,test_minutes=12,messages_sent_today=4)
        for step in [None,*run_failure.STEPS]:
            with patch.object(runtime_health,'snapshot',return_value=dict(data,last_failed_step=step)):
                text=runtime_health.card()
                self.check(text)
                self.assertNotRegex(text,r'\b(?:decrypt|unpack|scheduler|workflow)\b')

    def test_both_candidate_outcomes_use_real_workflow_template(self):
        jobs=workflow.workflow_jobs(workflow.ROOT/'.github/workflows/preflight.yml',required=())
        script=jobs['notify']['steps'][0]['run'].split("<<'PY'\n",1)[1].rsplit('PY',1)[0]
        for live in ('true','false'):
            sent=[]
            def send(request,**kwargs):
                sent.append(json.loads(request.data)['text']);return io.BytesIO(b'{"ok":true}')
            with patch.dict(os.environ,{'LIVE':live,'TELEGRAM_BOT_TOKEN':'fixture',
                                       'TELEGRAM_CHAT_ID':str(int('1234' '5678'))}),patch('urllib.request.urlopen',side_effect=send):
                exec(compile(script,'candidate owner notice','exec'),{})
            self.assertEqual(len(sent),1);self.check(sent[0])

    def test_actual_urgent_transport_bounds_dynamic_titles_keeps_links_and_one_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/'robot.db');sent=[]
            text=('Gumroad lo pettanu ✅ Useful Pack\nlast_green.py RuntimeError\n'
                  'https://gumroad.com/l/useful_pack\nUndo: /unlist 1\nextra\nNext: /autolist status\nNext: /logs')
            self.assertTrue(diet.dispatch(text,lambda value:sent.append(value) or True,db,
                              dt.datetime(2026,11,30,7,tzinfo=dt.timezone.utc)))
            self.assertEqual(len(sent),1)
            self.assertLessEqual(len(sent[0].splitlines()),5)
            self.assertEqual(sent[0].count('Next:'),1)
            self.assertIn('https://gumroad.com/l/useful_pack',sent[0])
            self.assertIn('Undo: /unlist 1',sent[0])
            self.assertNotIn('last_green.py',sent[0]);self.assertNotIn('RuntimeError',sent[0])

    def test_adding_next_never_exceeds_existing_telegram_length_limit(self):
        text=diet.short_notice('Sale vachindi: '+ 'A'*5000+'\nNext: '+ 'B'*5000)
        self.assertLessEqual(len(text),3500)
        self.assertTrue(text.startswith('Sale vachindi: '))
        self.check(text)


if __name__=='__main__':unittest.main()
