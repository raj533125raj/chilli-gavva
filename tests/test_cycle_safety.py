"""Repeated save failures suppress automatic cards independently of a stale DB."""
import datetime as dt
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import cycle_safety as safety
import message_diet as diet


class SaveSafety(unittest.TestCase):
    def test_ten_failed_saves_one_notice_then_one_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'safety.json';db=Path(tmp)/'state.db';old=Path(tmp)/'old.db'
            now=dt.datetime(2026,11,29,6,30,tzinfo=dt.timezone.utc)
            with diet.connect(db):pass
            shutil.copy2(db,old)
            sent=[]
            with patch.object(safety,'path_for',return_value=state):
                for attempt in range(10):
                    shutil.copy2(old,db)
                    safety.record_save('failure','fallback',path=state,send=sent.append)
                    if attempt:
                        self.assertFalse(diet.scheduled(lambda text:sent.append(text) or True,db,now))
                        self.assertFalse(diet.dispatch('Draft waiting',lambda t:sent.append(t) or True,db,now))
                self.assertEqual(sent,[safety.SAVE_PAUSED])
                self.assertTrue(safety.paused(db))
                safety.record_save('success','current',path=state,send=sent.append)
                safety.record_save('success','current',path=state,send=sent.append)
                self.assertEqual(sent,[safety.SAVE_PAUSED,safety.SAVE_RECOVERED])
                self.assertFalse(safety.paused(db))
                self.assertTrue(diet.scheduled(lambda t:sent.append(t) or True,db,now))

    def test_urgent_and_manual_replies_still_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'safety.json';db=Path(tmp)/'state.db'
            safety.write(state,{'save_failures':2})
            sent=[]
            with patch.object(safety,'path_for',return_value=state):
                # A sale bypasses the save pause in daytime; Y3: a sale is the one message of the night.
                daytime=dt.datetime(2026,11,29,6,30,tzinfo=dt.timezone.utc)
                self.assertTrue(diet.dispatch('Sale vachindi: Pack',lambda t:sent.append(t) or True,db,daytime))
                quiet=daytime.replace(hour=18)
                alarms=[]
                self.assertTrue(diet.dispatch('Sale vachindi: Quiet Pack',lambda t:sent.append(t) or True,db,quiet))
                self.assertFalse(diet.dispatch('Save failed: verified alarm',lambda t:alarms.append(t) or True,db,quiet,kind='urgent'))
                self.assertTrue(diet.dispatch('Save failed: verified alarm',lambda t:alarms.append(t) or True,db,daytime+dt.timedelta(days=1),kind='urgent'))
                self.assertEqual(len(alarms),1)
                self.assertTrue(alarms[0].startswith('Save aagindi'))
                import telegram_inbox as inbox
                with patch.object(inbox,'_call',return_value={'ok':True}) as api:
                    inbox.send_text('fixture',int('1234' '5678'),'Manual command reply')
                    api.assert_called_once()
        self.assertEqual(len(sent),2)          # the sale of the day and the sale of the night
        self.assertEqual(sent[0].splitlines()[0],'Sale vachindi: Pack')
        self.assertEqual(sent[0].count('Next:'),1)
        self.assertLessEqual(len(sent[0].splitlines()),5)

    def test_skipped_save_not_an_attempt_and_unreadable_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'safety.json'
            safety.record_save('skipped','current',path=state)
            self.assertFalse(state.exists())
            state.write_text('{')
            self.assertEqual(safety.read(state)['save_failures'],2)
            state.write_text('{"save_failures":"broken"}')
            self.assertEqual(safety.read(state)['fallback_failures'],2)

    def test_runner_failure_cache_cannot_pause_isolated_unit_test_databases(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict('os.environ',{'RUNNER_TEMP':tmp}):
            safety.write(Path(tmp)/'robot-cycle-safety.json',{'save_failures':2})
            self.assertFalse(safety.paused(str(Path(tmp)/'isolated.db')))

    def test_notice_reservation_survives_ambiguous_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'safety.json'
            safety.record_save('failure','current',path=state)
            def failed(_):raise TimeoutError('ambiguous')
            with self.assertRaises(TimeoutError):
                safety.record_save('failure','current',path=state,send=failed)
            sent=[]
            safety.record_save('failure','current',path=state,send=sent.append)
            self.assertEqual(sent,[])


if __name__=='__main__':unittest.main()
