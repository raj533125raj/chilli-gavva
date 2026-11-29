"""The independent alarm uses the same six-message ledger as the robot."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]


class WorkerBudget(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'),'Node required')
    def test_worker_outage_respects_three_hours_and_shared_urgent_slots(self):
        source=(ROOT/'deploy/cloudflare_alarm_worker.js').read_text()
        script="import assert from 'node:assert/strict';\nimport {webcrypto} from 'node:crypto';\nif(!globalThis.crypto)Object.defineProperty(globalThis,'crypto',{value:webcrypto});\n"
        script+="const worker=await import('data:text/javascript;base64,'+Buffer.from("+json.dumps(source)+").toString('base64'));\n"
        script+='''
const refs=new Set(),sent=[],now=Date.UTC(2026,10,29,9),minute=60000;
const env={GITHUB_TOKEN:'fixture',TELEGRAM_BOT_TOKEN:'fixture',TELEGRAM_CHAT_ID:'owner'};
const s={repo:'fixture/robot'};
const fetch=async(url,init={})=>{
 if(url.includes('/sendMessage')) {sent.push(JSON.parse(init.body));return new Response(JSON.stringify({ok:true}));}
 if(url.endsWith('/git/ref/heads/main')) return new Response(JSON.stringify({object:{sha:'a'.repeat(40)}}));
 if(url.endsWith('/git/refs')) {
  const {ref}=JSON.parse(init.body);
  if(refs.has(ref))return new Response('{}',{status:422});
  refs.add(ref);return new Response(JSON.stringify({ref}),{status:201});
 }
 throw new Error('unexpected HTTP');
};
await worker.outageNotice(env,s,{lastSuccess:now-180*minute},now,fetch);
assert.equal(sent.length,0);
await worker.outageNotice(env,s,{lastSuccess:now-181*minute},now,fetch);
await worker.outageNotice(env,s,{lastSuccess:now-182*minute},now,fetch);
assert.equal(sent.length,1);assert.match(sent[0].text,/Robot 3 gantalu/);
assert.equal([...refs].filter(ref=>ref.includes('/sent-')).length,1);
for(let n=0;n<3;n++)assert.equal(await worker.reserveOwnerNotice(env,s,'Sale vachindi '+n,now,fetch),true);
assert.equal(await worker.reserveOwnerNotice(env,s,'Sale vachindi overflow',now,fetch),false);
assert.equal([...refs].filter(ref=>/urgent-/.test(ref)).length,4);
'''
        result=subprocess.run([shutil.which('node'),'--input-type=module','-e',script],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
