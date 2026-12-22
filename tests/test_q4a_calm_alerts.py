"""Q4-A-1: replay of the 16 Dec save incident. One incident = ONE calm Tenglish message (<=5 lines) and ONE
"fixed" message; the Doctor card, the old-code notice and the door-bell "Robot 3 gantalu aagindi" of the same
incident wait for the card (/more) instead of reaching the phone."""
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import always_on
import cycle_safety
import message_diet
import notify

ROOT = Path(__file__).resolve().parents[1]
DAY = dt.datetime(2026, 12, 16, 4, 0, tzinfo=dt.timezone.utc)   # 16 Dec, 09:30 IST


class SaveIncidentReplay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = str(self.root / 'robot.db')
        self.safety = self.root / 'safety.json'
        self.enterContext(patch.dict(os.environ, RUNNER_TEMP=str(self.root)))
        self.enterContext(patch.object(cycle_safety, 'path_for', return_value=self.safety))
        self.phone = []
        self.enterContext(patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', 'owner')))
        self.enterContext(patch.object(notify, '_post', side_effect=lambda token, chat, text: self.phone.append(text) or True))
        self.now = DAY
        token = message_diet.DATABASE.set(self.db)
        self.addCleanup(message_diet.DATABASE.reset, token)

    def urgent(self, text, minutes):
        self.now = DAY + dt.timedelta(minutes=minutes)
        return message_diet.dispatch(text, lambda value: self.phone.append(value) or True, self.db, self.now, 'urgent')

    def save(self, outcome):
        cycle_safety.record_save(outcome, 'fallback', path=self.safety,
                                 send=lambda text: self.urgent(text + '\nNext: /health chudandi.', self.clock))

    def replay_16_dec(self):
        self.clock = 0
        self.save('failure')                       # 09:30 first save fails: no message yet
        self.clock = 30
        self.save('failure')                       # 10:00 second fail -> the ONE incident message
        # the same incident, as it reached the phone on 16 Dec:
        self.urgent('🩺 Doctor Diagnosis:\nProblem: Save\nError: RuntimeError save failed: push rejected '
                    '(non-fast-forward)\nPick an action below:', 35)
        self.urgent('Paatha manchi code dorakaledu — kotha code tho nadipistunna, emi poledu\n'
                    'Next: /health chudandi.', 60)
        self.urgent('Robot 3 gantalu aagindi; malli start try chestondi.\nNext: /health chudandi.', 210)
        self.clock = 240
        self.save('success')                       # 13:30 save works again -> ONE fixed message
        self.clock = 300
        self.save('success')

    def test_one_incident_is_one_message_plus_one_fixed(self):
        self.replay_16_dec()
        self.assertEqual(self.phone, [message_diet.INCIDENT_TEXT, message_diet.FIXED_TEXT], self.phone)
        for text in self.phone:
            self.assertLessEqual(len(text.splitlines()), 5)
            self.assertNotIn('Error', text)
            self.assertNotIn('push rejected', text)
        # nothing is lost: the held alerts wait for the card (/more)
        with message_diet.connect(self.db) as conn:
            held = [row[0] for row in conn.execute('SELECT text FROM message_events')]
        self.assertEqual(len(held), 3)
        self.assertTrue(any('Robot 3 gantalu' in text for text in held))
        state = message_diet.incident_state(self.db)
        self.assertEqual(state['held'], 3)
        self.assertTrue(state['closed'])

    def test_other_urgent_news_still_arrives_during_an_incident(self):
        self.clock = 0
        self.save('failure')
        self.clock = 30
        self.save('failure')
        self.assertTrue(self.urgent('Sale vachindi: fixture pack', 45))
        self.assertEqual(len(self.phone), 2)

    def test_a_new_incident_after_a_fix_gets_its_own_message(self):
        self.replay_16_dec()
        self.urgent('Save aagindi — paatha code tho nadipistunna, emi poledu\nNext: /health chudandi.', 400)
        self.urgent('Save malli OK ✅\nNext: /health chudandi.', 500)
        self.assertEqual(self.phone, [message_diet.INCIDENT_TEXT, message_diet.FIXED_TEXT] * 2)

    def test_still_broken_after_a_day_stays_one_incident(self):
        self.urgent('Save aagindi — paatha code tho nadipistunna, emi poledu', 0)
        for minutes in (60, 120, 600):
            self.urgent('Robot 3 gantalu aagindi; malli start try chestondi.', minutes)
        self.assertEqual(len(self.phone), 1)
        self.urgent('Robot 3 gantalu aagindi; malli start try chestondi.', 24 * 60 + 5)
        self.assertEqual(len(self.phone), 1)  # X26-O: one message until recovery, including later days

    def test_fixed_without_an_incident_is_an_ordinary_line(self):
        self.assertEqual(message_diet.incident_kind('Sale vachindi'), '')
        self.urgent('Save malli OK ✅', 0)
        self.assertEqual(self.phone, ['Save malli OK ✅\nNext: /more pampandi; details chudandi.'])

    def test_run_report_tells_the_door_bell_about_the_incident(self):
        calls = []
        with patch.object(always_on, 'call', side_effect=lambda path, body=None, **kw: calls.append(body) or {'ok': True}):
            self.assertFalse(always_on.save_incident_open(self.safety))
            cycle_safety.write(self.safety, {'save_failures': 2})
            self.assertTrue(always_on.save_incident_open(self.safety))
            env = {'RUN_STARTED': str(int(__import__('time').time())), 'CYCLE_STATUS': 'failure', 'ROBOT_RAN': 'true'}
            always_on.main(['report'], env)
            env['CYCLE_STATUS'] = 'success'
            always_on.main(['report'], env)
        self.assertIs(calls[0]['save_incident'], True)
        self.assertNotIn('save_incident', calls[1])

    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_door_bell_stays_quiet_while_the_robot_runs_with_a_save_incident(self):
        source = (ROOT / 'deploy/cloudflare_alarm_worker.js').read_text()
        script = ("import assert from 'node:assert/strict';\nimport {webcrypto} from 'node:crypto';\n"
                  "if(!globalThis.crypto)Object.defineProperty(globalThis,'crypto',{value:webcrypto});\n"
                  "const worker=await import('data:text/javascript;base64,'+Buffer.from(" + json.dumps(source) +
                  ").toString('base64'));\n")
        script += '''
const refs=new Set(),sent=[],now=Date.UTC(2026,11,16,8),minute=60000;
const env={GITHUB_TOKEN:'fixture',TELEGRAM_BOT_TOKEN:'fixture',TELEGRAM_CHAT_ID:'owner'};
const s={repo:'fixture/robot'};
const fetch=async(url,init={})=>{
 if(url.includes('/sendMessage')) {sent.push(JSON.parse(init.body));return new Response(JSON.stringify({ok:true}));}
 if(url.endsWith('/git/ref/heads/main')) return new Response(JSON.stringify({object:{sha:'a'.repeat(40)}}));
 if(url.endsWith('/git/refs')) {const {ref}=JSON.parse(init.body);
  if(refs.has(ref))return new Response('{}',{status:422});refs.add(ref);return new Response(JSON.stringify({ref}),{status:201});}
 throw new Error('unexpected HTTP');
};
// runs keep ending (old code) but saves fail: no "Robot 3 gantalu aagindi"
await worker.outageNotice(env,s,{lastSuccess:now-240*minute,runEnded:now-20*minute,saveIncident:true},now,fetch);
assert.equal(sent.length,0);
// the robot really stopped (no run for 3 h+): the door bell still rings once
await worker.outageNotice(env,s,{lastSuccess:now-400*minute,runEnded:now-200*minute,saveIncident:true},now,fetch);
assert.equal(sent.length,1);assert.match(sent[0].text,/Robot 3 gantalu/);
assert.equal(worker.saveIncidentRunning({saveIncident:true,runEnded:now-10*minute},now),true);
assert.equal(worker.saveIncidentRunning({saveIncident:false,runEnded:now-10*minute},now),false);
'''
        result = subprocess.run([shutil.which('node'), '--input-type=module', '-e', script],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_run_end_record_sets_and_clears_the_flag(self):
        source = (ROOT / 'deploy/cloudflare_alarm_worker.js').read_text()
        self.assertIn('saveIncident: body.success === true ? false : body.save_incident === true', source)


if __name__ == '__main__':
    unittest.main()
