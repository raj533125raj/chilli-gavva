import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import deploy_worker
import gumroad_autolist as auto
import message_diet
import optional_steps
from tests.test_cxec_deploy_worker import Fake

SUNDAY=dt.datetime(2026,11,29,14,tzinfo=dt.timezone.utc)


class OptionalSetup(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'db')

    def test_five_missing_steps_only_in_sunday_card_and_details(self):
        with patch.dict('os.environ',{},clear=True):
            lines=optional_steps.lines(self.db,SUNDAY,env={})
            self.assertEqual(len(lines),5)
            self.assertTrue(all(line.startswith('Optional:') for line in lines))
            for offset in range(7):
                now=SUNDAY+dt.timedelta(days=offset)
                text=message_diet.card('evening',self.db,now)
                self.assertLessEqual(len(text.splitlines()),5)
                self.assertNotIn('Optional:',text)   # B11-E-1: Sunday extras live in /more sunday
                self.assertEqual('/more sunday' in text,offset==0)
                self.assertEqual('Optional:' in message_diet.sunday_details(self.db,now),offset==0)
                self.assertEqual('Optional:' in message_diet.details(self.db,now),offset==0)

    def test_working_optional_steps_do_not_create_missing_setup_lines(self):
        auto.put('optional:pinterest',True,self.db)
        auto.put('google_site_verification','public-code',self.db)
        self.assertEqual(optional_steps.lines(self.db,SUNDAY,{
            'CF_API_TOKEN':'fixture','OPENROUTER_API_KEY':'fixture','FREELLMAPI_KEY':'fixture'}),[])

    def test_cloudflare_permission_is_queued_without_any_send_each_day(self):
        source=self.root/'worker.js';source.write_text('export default {};')
        client=Fake();client.status=403;sent=[]
        env={'CF_API_TOKEN':'fixture','CF_ACCOUNT_ID':'a'*32,'ALWAYS_ON_URL':'https://clock.example'}
        for offset in range(7):
            now=SUNDAY+dt.timedelta(days=offset)
            self.assertEqual(deploy_worker.deploy(self.db,source,env,client,sent.append,now),'permission_needed')
        self.assertEqual(sent,[])
        self.assertTrue(any('Workers Scripts:Edit' in line for line in optional_steps.lines(self.db,SUNDAY,env)))
        self.assertEqual(optional_steps.lines(self.db,SUNDAY+dt.timedelta(days=1),env),[])


if __name__=='__main__':unittest.main()
