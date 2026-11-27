import datetime as dt
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch,Mock
import notification_hours as n
import notify
import telegram_inbox as inbox
import trend


class Quiet(unittest.TestCase):
    def test_ist_boundaries(self):
        for hour,minute,expected in ((16,29,False),(16,30,True),(1,59,True),(2,0,False)):
            self.assertEqual(n.quiet(dt.datetime(2026,11,27,hour,minute,tzinfo=dt.timezone.utc)),expected)
    def test_nonurgent_notify_defers_but_urgent_errors_and_manual_replies_work(self):
        with patch.object(n,'quiet',return_value=True),patch.object(notify,'_telegram_configured',return_value=(True,'fixture','owner')),patch.object(notify,'_post',return_value=True) as post:
            self.assertFalse(notify.send('16 drafts waiting - /list'))
            post.assert_not_called()
        with patch.object(n,'quiet',return_value=True),patch.object(inbox,'_call',return_value={'ok':True}) as call:
            self.assertTrue(inbox.send_text('fixture','owner','Mee command reply\nNext: /status'))
            marker=inbox._AUTOMATIC_OUTPUT.set(True)
            try:self.assertFalse(inbox.send_text('fixture','owner','Kotha Draft ready'))
            finally:inbox._AUTOMATIC_OUTPUT.reset(marker)
            self.assertEqual(call.call_count,1)
        self.assertTrue(n.urgent('Auto-fix pani chesindi ✅'))
    def test_trend_digest_is_deferred_then_short_and_once_in_day(self):
        with tempfile.TemporaryDirectory() as directory:
            db=str(Path(directory)/'private.db')
            items=[{'id':i,'title':'Budget spreadsheet useful idea','score':90,'why':'Useful buyer format','url':'https://example.com/item'} for i in range(1,6)]
            with patch.object(n,'quiet',return_value=True),patch('telegram_inbox.send_text',return_value=True) as send:
                self.assertFalse(trend.send_telegram_digest(items,db));send.assert_not_called()
            with patch.object(n,'quiet',return_value=False),patch('notify._telegram_configured',return_value=(True,'fixture','owner')),patch('telegram_inbox.send_text',return_value=True) as send:
                self.assertTrue(trend.flush_pending_digest(db))
                self.assertLessEqual(len(send.call_args.args[2].splitlines()),5)
                self.assertFalse(trend.flush_pending_digest(db))
                send.assert_called_once()

    def test_night_runs_keep_working_and_manual_reply_still_reaches_owner(self):
        import auto_approve
        import daily_report
        with tempfile.TemporaryDirectory() as directory:
            db=str(Path(directory)/'private.db')
            methods=[]
            def api(token,method,params):methods.append(method);return {'ok':True}
            def commands(token,chat,db,stats):
                inbox.send_text(token,chat,'Mee command answer\nNext: /status')
                return 1
            with patch.object(n,'quiet',return_value=True),patch('notify._telegram_configured',return_value=(True,'fixture','owner')),patch.object(inbox,'_call',side_effect=api),patch.object(inbox,'check_bot_identity'),patch.object(inbox,'process_updates',side_effect=commands),patch('control_inbox.run'),patch('product_pipeline.notify_ready'),patch('autofix.poll'),patch.object(auto_approve,'run_auto_decisions') as decisions,patch.object(daily_report,'maybe_send',return_value=False):
                result=inbox._run(db)
            self.assertEqual(result['commands'],1)
            decisions.assert_called_once()
            self.assertEqual(methods.count('sendMessage'),1)
            self.assertFalse(inbox._AUTOMATIC_OUTPUT.get())

    def test_explicit_trends_command_has_real_detailed_stored_results(self):
        with tempfile.TemporaryDirectory() as directory:
            db=str(Path(directory)/'private.db')
            conn=trend.connect(db)
            for index in range(4):
                conn.execute("INSERT INTO trend_items(day,title,url,score,why) VALUES('2026-11-27',?,'https://example.com/item',90,'Actual saved reason')",('Useful budget idea '+str(index),))
            conn.commit();conn.close()
            pages=[]
            with patch.object(inbox,'send_text',side_effect=lambda token,chat,text,*a,**k:pages.append(text) or True):
                handled,result=inbox.call_plugins('/trends','fixture',int('1234' '5678'),db_path=db)
            self.assertTrue(handled)
            pages.append(result.get('text',''))
            combined='\n'.join(pages)
            self.assertEqual(combined.count('Score:'),4)
            self.assertIn('Actual saved reason',combined)
            self.assertTrue(all(len(page.splitlines())<=15 for page in pages if page))
