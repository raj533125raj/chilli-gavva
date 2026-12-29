import {test} from 'node:test';
import assert from 'node:assert/strict';
import {handle,tick,webhookSecret,queuedUpdates} from './cloudflare_alarm_worker.js';

const NOW=Date.UTC(2026,11,7,7);
const owner=String(Number('1234'+'5678'));
function env(){
  const values=new Map();
  return {WORKER_SECRET:'unused-test-worker-secret',TELEGRAM_BOT_TOKEN:'unused-test-bot-token',TELEGRAM_CHAT_ID:owner,GITHUB_TOKEN:'unused-test-github-token',STATE:{
    values,async get(k){return values.get(k)||null;},async put(k,v){values.set(k,v);},async delete(k){values.delete(k);},
    async list({prefix,limit}){return {keys:[...values.keys()].filter(k=>k.startsWith(prefix)).sort().slice(0,limit).map(name=>({name})),list_complete:true};}
  }};
}
function request(path,body,headers={}) {return new Request('https://clock.example'+path,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json',...headers},body:body===undefined?undefined:JSON.stringify(body)});}
const privateHeaders=e=>({Authorization:'Bearer '+e.WORKER_SECRET});
const row=(id,text='/status',edited=false)=>({update_id:id,[edited?'edited_message':'message']:{chat:{id:Number(owner)},message_id:id,text,edit_date:100+id}});
function fetcher(){
  const calls=[];
  const fn=async(url,init={})=>{calls.push({url:String(url),init});return String(url).includes('api.telegram.org')?Response.json({ok:true,result:true}):new Response(null,{status:204});};
  fn.calls=calls;return fn;
}
async function post(e,update,f=fetcher()) {return handle(request('/telegram-webhook',update,{'X-Telegram-Bot-Api-Secret-Token':await webhookSecret(e)}),e,NOW,f);}
const card={version:1,listed:12,listed_today:0,built_today:14,health:'Robot pani chestondi',storage:'Products: storage record ledu',waiting:[],autolist:false,last_run:new Date(NOW).toISOString()};

test('default OFF; separate Telegram secret; outsiders and malformed updates ignored safely',async()=>{
 const e=env(),f=fetcher();
 assert.equal((await post(e,row(1),f)).status,503);
 await e.STATE.put('telegram-webhook-enabled','true');
 assert.equal((await handle(request('/telegram-webhook',row(1),privateHeaders(e)),e,NOW,f)).status,401);
 const outsider=row(2);outsider.message.chat.id=999;
 assert.equal((await post(e,outsider,f)).status,200);
 assert.equal((await queuedUpdates(e)).length,0);
 assert.equal((await post(e,{update_id:'bad'},f)).status,400);
 assert.equal(f.calls.length,0);
});

test('opt-in registers webhook without dropping updates; disabling preserves queue',async()=>{
 const e=env(),f=fetcher();
 const response=await handle(request('/telegram-mode',{enabled:true},privateHeaders(e)),e,NOW,f);
 assert.equal(response.status,200);
 const body=JSON.parse(f.calls[0].init.body);
 assert.equal(body.drop_pending_updates,false);assert.equal(body.max_connections,1);
 assert.equal(body.url,'https://clock.example/telegram-webhook');
 assert.deepEqual(body.allowed_updates,['message','edited_message','callback_query','my_chat_member']);
 assert.equal(body.secret_token,await webhookSecret(e));
 await post(e,row(1,'/ideas'),f);
 await handle(request('/telegram-mode',{enabled:false},privateHeaders(e)),e,NOW,f);
 assert.equal((await queuedUpdates(e)).length,1);
 assert.equal(e.STATE.values.get('telegram-webhook-enabled'),'false');
});

test('every required cached answer is immediate, queued, labelled last run, and acknowledged explicitly',async()=>{
 const e=env(),f=fetcher();await e.STATE.put('telegram-webhook-enabled','true');await e.STATE.put('status-card',JSON.stringify(card));
 let id=1;
 for(const command of ['/status','/today','/listed','/autolist status']) {
  assert.equal((await post(e,row(id,command),f)).status,200);
  id++;
 }
 const rows=await queuedUpdates(e);assert.equal(rows.length,4);assert.ok(rows.every(r=>r.instant_answered));
 const sent=f.calls.filter(c=>c.url.endsWith('/sendMessage'));assert.equal(sent.length,4);
 for(const c of sent){const text=JSON.parse(c.init.body).text;assert.match(text,/last run/);assert.ok(text.split('\n').length<=5);assert.equal((text.match(/Next:/g)||[]).length,1);}
 await handle(request('/telegram-ack',{ids:[1,3]},privateHeaders(e)),e,NOW,f);
 assert.deepEqual((await queuedUpdates(e)).map(r=>r.update.update_id),[2,4]);
 await post(e,row(1),f);assert.equal((await queuedUpdates(e)).length,2);
 assert.equal((await handle(request('/telegram-updates'),e,NOW,f)).status,401);
});

test('edits, callbacks, late lower IDs and failed cached sends all reach Python queue',async()=>{
 const e=env(),f=fetcher();await e.STATE.put('telegram-webhook-enabled','true');await e.STATE.put('status-card',JSON.stringify(card));
 await post(e,row(90,'/ideas',true),f);
 const cb={update_id:88,callback_query:{id:'query-fixture',data:'a:7',message:{chat:{id:Number(owner)}}}};
 await post(e,cb,f);await post(e,row(89,'/keywords'),f);
 let rows=await queuedUpdates(e);assert.deepEqual(rows.map(r=>r.update.update_id),[88,89,90]);
 assert.equal(rows[0].update.callback_query.data,'a:7');assert.ok(rows[2].update.edited_message);
 const failed=async()=>Response.json({ok:false});
 await post(e,row(91),failed);await post(e,row(91),f);
 rows=await queuedUpdates(e);assert.equal(rows.find(r=>r.update.update_id===91).instant_answered,false);
});

test('failed queue write refuses delivery so Telegram retries; webhook cron never polls and alarm remains active',async()=>{
 const e=env(),f=fetcher();await e.STATE.put('telegram-webhook-enabled','true');
 const put=e.STATE.put;e.STATE.put=async(k,v)=>{if(k.startsWith('telegram-queued:'))throw Error('unavailable');return put(k,v);};
 assert.equal((await post(e,row(1),f)).status,503);
 assert.equal(f.calls.length,0);
 e.STATE.put=put;
 assert.equal((await tick(e,NOW,f)).action,'alarm');
 assert.equal(f.calls.some(c=>c.url.includes('getUpdates')),false);
 await post(e,row(3,'/ideas'),f);
 await tick(e,NOW+2*60000,f);
 assert.equal(f.calls.some(c=>c.url.includes('getUpdates')),false);
});

test('a stuck finger: 2,000 presses of four buttons stay far below the daily 1,000 writes, other buttons still count',async()=>{
 const e=env(),f=fetcher();await e.STATE.put('telegram-webhook-enabled','true');
 let writes=0;const put=e.STATE.put;e.STATE.put=async(...a)=>{writes++;if(writes>1000)throw new Error('KV put() limit exceeded for the day.');return put(...a);};
 const press=(id,data,message=70)=>({update_id:id,callback_query:{id:'q'+id,data,message:{message_id:message,chat:{id:Number(owner)}}}});
 for(let n=0;n<2000;n++) assert.equal((await post(e,press(5000+n,'cmd:/x'+n%4),f)).status,200);
 assert.ok(writes<60,String(writes));
 assert.equal((await post(e,press(8000,'a:9'),f)).status,200);
 assert.equal((await post(e,press(8001,'cmd:/x1',71),f)).status,200);
 const queued=await queuedUpdates(e);assert.equal(queued.length,10);
 assert.ok(queued.some(r=>r.update.update_id===8000)&&queued.some(r=>r.update.update_id===8001));
});
