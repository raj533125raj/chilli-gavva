// Offline tests for cloudflare_alarm_worker.js. Run: node --test deploy/cloudflare_alarm_worker.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { tick, handle, alarmAllowed, settings, telegramTokenOk, instantText, answerFromCard, validateCard, newestOwnerUpdate, answerNicheCards, safeTick } from "./cloudflare_alarm_worker.js";

const MIN = 60 * 1000;
const T0 = Date.UTC(2026, 9, 15, 12, 0); // 15 Oct 2026, about half the month gone

function kv() {
  const data = new Map();
  const log = { puts: 0, deletes: 0 };
  return {
    data, log,
    async get(k) { return data.has(k) ? data.get(k) : null; },
    async put(k, v) { log.puts++; data.set(k, v); },
    async delete(k) { log.deletes++; data.delete(k); },
  };
}

function env(extra = {}) {
  return { STATE: kv(), GITHUB_TOKEN: "gh-secret", WORKER_SECRET: "s3cret", ...extra };
}

function fakeFetch(updates = []) {
  const calls = [];
  const fn = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    if (String(url).includes("api.telegram.org")) {
      return new Response(JSON.stringify({ ok: true, result: updates }), { status: 200 });
    }
    return new Response(null, { status: 204 });
  };
  fn.calls = calls;
  fn.dispatches = () => calls.filter((c) => c.url.includes("/dispatches")).map((c) => JSON.parse(c.init.body).inputs.reason);
  return fn;
}

const msg = (id, chat) => ({ update_id: id, message: { chat: { id: chat }, text: "/list" } });

test("alarm starts a run, then waits 30 minutes", async () => {
  const e = env(), f = fakeFetch();
  assert.equal((await tick(e, T0, f)).action, "alarm");
  assert.equal((await tick(e, T0 + 10 * MIN, f)).action, "idle");
  assert.equal((await tick(e, T0 + 30 * MIN, f)).action, "alarm");
  assert.deepEqual(f.dispatches(), ["alarm", "alarm"]);
  const call = f.calls.find((c) => c.url.includes("/dispatches"));
  assert.match(call.url, /repos\/raj533125raj\/chilli-gavva\/actions\/workflows\/agent.yml\/dispatches$/);
  assert.equal(call.init.headers.Authorization, "Bearer gh-secret");
  assert.equal(JSON.parse(call.init.body).ref, "main");
});

test("idle ticks never write to KV", async () => {
  const e = env(), f = fakeFetch();
  await tick(e, T0, f);
  const puts = e.STATE.log.puts;
  for (let i = 1; i < 20; i++) await tick(e, T0 + i * MIN, f);
  assert.equal(e.STATE.log.puts, puts);
});

test("nothing starts while the Mac worker is alive; cloud takes over when it goes quiet", async () => {
  const e = env({ TELEGRAM_BOT_TOKEN: "tg", TELEGRAM_CHAT_ID: "42" }), f = fakeFetch([msg(5, 42)]);
  await e.STATE.put("mac", String(T0 - 4 * MIN));
  assert.equal((await tick(e, T0, f)).action, "mac-alive");
  assert.equal(f.calls.length, 0); // not even a Telegram peek
  assert.equal((await tick(e, T0 + 9 * MIN, f)).action, "doorbell"); // heartbeat now 13 min old
});

test("door bell: owner message starts a run once; others are ignored; nothing is consumed", async () => {
  const e = env({ TELEGRAM_BOT_TOKEN: "tg", TELEGRAM_CHAT_ID: "42" });
  await e.STATE.put("clock", JSON.stringify({ lastDispatch: T0 - 5 * MIN }));
  const stranger = fakeFetch([msg(7, 99)]);
  assert.equal((await tick(e, T0, stranger)).action, "idle");
  const owner = fakeFetch([msg(7, 99), msg(8, 42)]);
  assert.equal((await tick(e, T0 + MIN, owner)).action, "doorbell");
  assert.equal((await tick(e, T0 + 2 * MIN, owner)).action, "idle"); // same message, no second run
  const peek = owner.calls.find((c) => c.url.includes("getUpdates")).url;
  assert.ok(!peek.includes("offset"), "peek must not confirm updates");
  assert.deepEqual(owner.dispatches(), ["doorbell"]);
});

test("door bell resets the alarm timer", async () => {
  const e = env({ TELEGRAM_BOT_TOKEN: "tg", TELEGRAM_CHAT_ID: "42" });
  await e.STATE.put("clock", JSON.stringify({ lastDispatch: T0 - 29 * MIN }));
  await tick(e, T0, fakeFetch([msg(1, 42)]));
  assert.equal((await tick(e, T0 + 2 * MIN, fakeFetch())).action, "idle");
});

test("budget pacing and hard cap", async () => {
  const s = settings({ MONTHLY_MINUTES_BUDGET: 1700, MONTHLY_MINUTES_HARD_CAP: 1900 });
  assert.equal(alarmAllowed(800, T0, s), true);    // ~half the budget by mid-month is fine
  assert.equal(alarmAllowed(1100, T0, s), false);  // ahead of pace -> wait
  assert.equal(alarmAllowed(1700, Date.UTC(2026, 9, 31, 23), s), false);
  const e = env({ TELEGRAM_BOT_TOKEN: "tg", TELEGRAM_CHAT_ID: "42", MONTHLY_MINUTES_BUDGET: 1700, MONTHLY_MINUTES_HARD_CAP: 1900 });
  await e.STATE.put("runs", JSON.stringify({ month: "2026-10", minutes: 1950 }));
  const f = fakeFetch([msg(3, 42)]);
  assert.equal((await tick(e, T0, f)).action, "budget-wait");
  assert.deepEqual(f.dispatches(), []);
});

test("a run in progress blocks the alarm", async () => {
  const e = env();
  await e.STATE.put("runs", JSON.stringify({ runStarted: T0 - 2 * MIN, runEnded: T0 - 40 * MIN }));
  assert.equal((await tick(e, T0, fakeFetch())).action, "run-in-progress");
  assert.equal((await tick(e, T0 + 20 * MIN, fakeFetch())).action, "alarm"); // stale after 15 min
});

const req = (path, { method = "GET", body, secret = "s3cret" } = {}) =>
  new Request("https://clock.example" + path, {
    method, body: body ? JSON.stringify(body) : undefined,
    headers: secret ? { Authorization: `Bearer ${secret}` } : {},
  });

test("endpoints need the secret", async () => {
  const e = env();
  assert.equal((await handle(req("/status", { secret: "" }), e, T0)).status, 401);
  assert.equal((await handle(req("/status", { secret: "wrong!" }), e, T0)).status, 401);
  assert.equal((await handle(req("/status"), e, T0)).status, 200);
  assert.equal((await handle(req("/status"), { ...e, WORKER_SECRET: "" }, T0)).status, 401);
  assert.equal((await handle(req("/", { secret: "" }), e, T0)).status, 200);
});

test("heartbeat, run start/end and status", async () => {
  const e = env();
  await handle(req("/heartbeat", { method: "POST", body: {} }), e, T0);
  let r = await (await handle(req("/run", { method: "POST", body: { phase: "start" } }), e, T0)).json();
  assert.equal(r.mac_alive, true);
  await handle(req("/heartbeat", { method: "POST", body: { stopping: true } }), e, T0);
  r = await (await handle(req("/run", { method: "POST", body: { phase: "start" } }), e, T0)).json();
  assert.equal(r.mac_alive, false);
  let st = await (await handle(req("/status"), e, T0 + MIN)).json();
  assert.equal(st.run_in_progress, true);
  await handle(req("/run", { method: "POST", body: { phase: "end", minutes: 2 } }), e, T0 + 2 * MIN);
  await handle(req("/run", { method: "POST", body: { phase: "end", minutes: 999 } }), e, T0 + 3 * MIN);
  st = await (await handle(req("/status"), e, T0 + 3 * MIN)).json();
  assert.equal(st.run_in_progress, false);
  assert.equal(st.month_minutes, 32); // 2 + capped 30
  assert.equal(st.month_runs, 2);
  const text = JSON.stringify(st);
  assert.ok(!text.includes("gh-secret") && !text.includes("s3cret"));
  // a new month starts from zero
  await handle(req("/run", { method: "POST", body: { phase: "end", minutes: 1 } }), e, Date.UTC(2026, 10, 1, 1));
  st = await (await handle(req("/status"), e, Date.UTC(2026, 10, 1, 2))).json();
  assert.equal(st.month_minutes, 1);
});

const press = (id, chat) => ({ update_id: id, callback_query: { id: "q", data: "v:4", from: { id: 5 },
  message: { chat: { id: chat } } } });

test("door bell also rings for a button press from the owner chat, and asks for button presses", async () => {
  const e = env({ TELEGRAM_BOT_TOKEN: "tg", TELEGRAM_CHAT_ID: "42" });
  await e.STATE.put("clock", JSON.stringify({ lastDispatch: T0 - 5 * MIN }));
  const other = fakeFetch([press(9, 99)]);
  assert.equal((await tick(e, T0, other)).action, "idle");
  const owner = fakeFetch([press(10, 42)]);
  assert.equal((await tick(e, T0 + MIN, owner)).action, "doorbell");
  const peek = decodeURIComponent(owner.calls.find((c) => c.url.includes("getUpdates")).url);
  assert.ok(peek.includes('allowed_updates=["message","edited_message","callback_query","my_chat_member"]'));
  assert.ok(!peek.includes("offset"));
});

test("status says whether the Telegram token works, never shows it", async () => {
  const fetchOk = async (url) => new Response(JSON.stringify({ ok: String(url).includes("/botGOOD/") }),
    { status: String(url).includes("/botGOOD/") ? 200 : 401 });
  assert.equal(await telegramTokenOk(env(), fetchOk), "not set");
  assert.equal(await telegramTokenOk(env({ TELEGRAM_BOT_TOKEN: "OLD", TELEGRAM_CHAT_ID: "42" }), fetchOk), "no");
  const good = env({ TELEGRAM_BOT_TOKEN: "GOOD", TELEGRAM_CHAT_ID: "42" });
  assert.equal(await telegramTokenOk(good, fetchOk), "yes");
  assert.equal(await telegramTokenOk(good, async () => { throw new Error("net"); }), "no");
  const st = await (await handle(req("/status"), good, T0, fetchOk)).json();
  assert.equal(st.telegram_token_ok, "yes");
  assert.equal(st.door_bell, true);
  const text = JSON.stringify(st);
  assert.ok(!text.includes("GOOD") && !text.includes("42"));
});

test("public defaults retain owner overrides", () => {
  assert.equal(settings({}).budget, 20000);
  assert.equal(settings({}).hardCap, 30000);
  assert.equal(settings({MONTHLY_MINUTES_BUDGET: "500", MONTHLY_MINUTES_HARD_CAP: "600"}).budget, 500);
});

test("02:00 IST dispatches separate full tests once per night", async () => {
  const e = env(), f = fakeFetch();
  const at = Date.UTC(2026, 10, 28, 20, 30);
  await tick(e, at - MIN, f);
  assert.equal(f.calls.filter(c => c.url.includes('nightly-tests.yml')).length, 0);
  await tick(e, at, f);
  await tick(e, at + MIN, f);
  let full = f.calls.filter(c => c.url.includes('nightly-tests.yml'));
  assert.equal(full.length, 1);
  assert.deepEqual(JSON.parse(full[0].init.body), { ref: 'main', inputs: {} });
  await tick(e, at + 24 * 60 * MIN, f);
  assert.equal(f.calls.filter(c => c.url.includes('nightly-tests.yml')).length, 2);
});

const card = () => ({version:1, listed:4, built_today:2, listed_today:1,
  health:"Robot pani chestondi", storage:"Products: Release OK; dual 4",
  last_run:new Date(T0).toISOString(), waiting:["Pack build kosam"], autolist:true});

test("status card endpoint uses existing secret and rejects private or stale data", async () => {
  const e = env();
  const request = (data, secret = "s3cret") => new Request("https://clock.example/status-card", {
    method:"POST", headers:{Authorization:`Bearer ${secret}`, "Content-Type":"application/json"}, body:JSON.stringify(data)});
  assert.equal((await handle(request(card(), "wrong"),e,T0)).status,401);
  assert.equal((await handle(request({...card(), token:"private"}),e,T0)).status,400);
  assert.equal((await handle(request({...card(), waiting:["private title"]}),e,T0)).status,400);
  assert.equal((await handle(request(card()),e,T0)).status,200);
  const older = {...card(),last_run:new Date(T0-1000).toISOString()};
  assert.equal((await handle(request(older),e,T0)).status,409);
  assert.deepEqual(JSON.parse(e.STATE.data.get("status-card")),card());
});

test("all cached commands render short Tenglish with one Next and IST run time", () => {
  for (const command of ["/status","/autolist status","/today","/listed","/help","/health","/status@sample_bot"]) {
    const started = performance.now();
    const text = instantText(command,card(),T0);
    assert.ok(performance.now()-started < 2000);
    assert.match(text,/\(last run 17:30\)/);
    assert.ok(text.split("\n").length <= 5);
    assert.equal((text.match(/Next:/g)||[]).length,1);
  }
  assert.equal(instantText("/autolist off",card(),T0),null);
  assert.equal(instantText("/listed 3 remove",card(),T0),null);
  assert.equal(instantText("/status",{...card(),autolist:"true"},T0),null);
  assert.equal(validateCard({...card(),health:"private diagnostic"},T0),null);
  assert.match(instantText("/today",card(),T0+1500*MIN),/paata card/);
});

test("cached answers are owner only and repeated peeks send one response", async () => {
  const owner = String(Number("1234"+"5678"));
  const e = env({TELEGRAM_CHAT_ID:owner,TELEGRAM_BOT_TOKEN:"sample-bot"});
  e.STATE.data.set("status-card",JSON.stringify(card()));
  const f = fakeFetch();
  const update = {update_id:901,message:{chat:{id:owner},text:"/status"}};
  assert.equal(await answerFromCard(e,{...update,message:{...update.message,chat:{id:"outsider"}}},f,T0),false);
  assert.equal(await answerFromCard(e,update,f,T0),true);
  assert.equal(await answerFromCard(e,update,f,T0),true);
  const sends=f.calls.filter(c=>c.url.endsWith("/sendMessage"));
  assert.equal(sends.length,1);
  assert.equal(JSON.parse(sends[0].init.body).chat_id,owner);
  assert.ok(sends[0].init.signal instanceof AbortSignal);
});

test("cached replies preserve every queued command and callback without consuming updates", async () => {
  const owner=String(Number("1234"+"5678"));
  const e=env({TELEGRAM_CHAT_ID:owner,TELEGRAM_BOT_TOKEN:"sample-bot"});
  e.STATE.data.set("status-card",JSON.stringify(card()));
  const updates=[{update_id:100,message:{chat:{id:owner},text:"/today"}},
    {update_id:101,message:{chat:{id:owner},text:"build my Pack"}},
    {update_id:102,callback_query:{id:"sample-query",message:{chat:{id:owner}},data:"a:1"}}];
  const f=fakeFetch(updates);
  assert.equal(await newestOwnerUpdate(e,f,T0),102);
  assert.equal(f.calls.filter(c=>c.url.endsWith("/sendMessage")).length,1);
  assert.ok(f.calls.some(c=>c.url.endsWith("/answerCallbackQuery")));
  assert.ok(f.calls.filter(c=>c.url.includes("/getUpdates")).every(c=>!c.url.includes("offset=")));
});

test("private niche endpoint authenticates and never exposes proposal copy through status", async () => {
  const e=env();
  const cards={version:1,last_run:new Date(T0).toISOString(),proposals:[{id:901,
    text:"Niche proposal: private buyer\nPani: milestone planning\nFormat: sheets\nFirst Pack: milestone tracker\nNext: Approve leda Reject nokkandi."}]};
  const request=(secret="s3cret")=>new Request("https://clock.example/niche-cards",{
    method:"POST",headers:{Authorization:`Bearer ${secret}`,"Content-Type":"application/json"},body:JSON.stringify(cards)});
  assert.equal((await handle(request("wrong"),e,T0)).status,401);
  assert.equal((await handle(request(),e,T0)).status,200);
  const status=await handle(new Request("https://clock.example/status",{headers:{Authorization:"Bearer s3cret"}}),e,T0,fakeFetch());
  assert.ok(!(await status.text()).includes("private buyer"));
  assert.equal((await handle(new Request("https://clock.example/niche-cards",{headers:{Authorization:"Bearer s3cret"}}),e,T0)).status,404);
});

test("owner list receives real existing approval callbacks once; outsiders receive none", async () => {
  const owner=String(Number("1234"+"5678"));
  const e=env({TELEGRAM_CHAT_ID:owner,TELEGRAM_BOT_TOKEN:"sample-bot"});
  e.STATE.data.set("niche-cards",JSON.stringify({version:1,last_run:new Date(T0).toISOString(),proposals:[{
    id:901,text:"Niche proposal: freelance illustrators\nPani: project milestones\nFormat: sheets\nFirst Pack: milestone tracker\nNext: Approve leda Reject nokkandi."}]}));
  const f=fakeFetch();
  const update={update_id:301,message:{chat:{id:owner},text:"/list"}};
  assert.equal(await answerNicheCards(e,{...update,message:{...update.message,chat:{id:"outsider"}}},f),false);
  assert.equal(await answerNicheCards(e,update,f),true);
  assert.equal(await answerNicheCards(e,update,f),true);
  const sends=f.calls.filter(c=>c.url.endsWith("/sendMessage"));
  assert.equal(sends.length,1);
  const body=JSON.parse(sends[0].init.body);
  assert.equal(body.chat_id,owner);
  assert.deepEqual(body.reply_markup.inline_keyboard[0].map(b=>b.callback_data),["a:901","r:901"]);
});


test("owner message edits ring the door bell; outsider edits stay silent", async () => {
  const e = env({ TELEGRAM_BOT_TOKEN: "tg", TELEGRAM_CHAT_ID: "42" });
  await e.STATE.put("clock", JSON.stringify({ lastDispatch: T0 - 5 * MIN }));
  const edit = (id, chat) => ({ update_id:id, edited_message:{message_id:7,edit_date:100,chat:{id:chat},text:"Promises enti"} });
  assert.equal((await tick(e,T0,fakeFetch([edit(21,99)]))).action,"idle");
  assert.equal((await tick(e,T0+MIN,fakeFetch([edit(22,42)]))).action,"doorbell");
});

// ---- the GitHub key of the clock (Y5-E) ----------------------------------------------------
function githubKey(status, ends) {
  const calls = [];
  const fn = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    if (String(url).includes("api.telegram.org")) return new Response(JSON.stringify({ ok: true, result: [] }), { status: 200 });
    return new Response(status === 204 ? null : "{}", { status, headers: ends ? { "github-authentication-token-expiration": ends } : {} });
  };
  fn.told = () => calls.filter((c) => c.url.includes("/sendMessage")).map((c) => JSON.parse(c.init.body).text);
  return fn;
}
const owner = { TELEGRAM_BOT_TOKEN: "bot", TELEGRAM_CHAT_ID: "42" };
const ask = (e, now) => handle(new Request("https://clock/status", { headers: { Authorization: "Bearer s3cret" } }), e, now, fakeFetch()).then((r) => r.json());

test("the end date of the GitHub key is known and written once", async () => {
  const e = env(), f = githubKey(204, "2027-10-15 12:00:00 UTC");
  assert.equal((await ask(e, T0)).github_key_ok, null);
  await tick(e, T0, f);
  const answer = await ask(e, T0);
  assert.equal(answer.github_key_ok, true);
  assert.equal(answer.github_key_ends, "2027-10-15");
  const puts = e.STATE.log.puts;
  await tick(e, T0 + 30 * MIN, f);
  assert.equal(e.STATE.log.puts, puts + 1); // only the time of the last start
});

test("a dead GitHub key is told once a week without GitHub, and a new key ends it", async () => {
  const e = env(owner), dead = githubKey(401);
  for (let i = 0; i < 300; i++) await tick(e, T0 + i * MIN, dead);
  assert.equal(dead.told().length, 1);
  assert.match(dead.told()[0], /GITHUB_TOKEN/);
  assert.ok(dead.told()[0].split("\n").length <= 5);
  assert.equal((await ask(e, T0 + 300 * MIN)).github_key_ok, false);
  await tick(e, T0 + 8 * 1440 * MIN, dead);
  assert.equal(dead.told().length, 2);
  const fresh = githubKey(204, "2028-01-01 00:00:00 UTC");
  assert.equal((await tick(e, T0 + 8 * 1440 * MIN + 10 * MIN, fresh)).action, "alarm");
  assert.equal((await ask(e, T0 + 8 * 1440 * MIN + 10 * MIN)).github_key_ok, true);
  assert.deepEqual(fresh.told(), []);
});

test("an outage of GitHub says nothing about the key", async () => {
  const e = env(owner), f = githubKey(503);
  for (let i = 0; i < 60; i++) await tick(e, T0 + i * MIN, f);
  assert.deepEqual(f.told(), []);
  assert.equal((await ask(e, T0)).github_key_ok, null);
});

test("a key note that can not be stored never makes a started run look failed", async () => {
  const e = env(), f = githubKey(204, "2027-10-15 12:00:00 UTC"), put = e.STATE.put;
  e.STATE.put = async (k, v) => { if (k === "github-key") throw new Error("limit"); return put(k, v); };
  assert.equal((await tick(e, T0, f)).action, "alarm");
  assert.equal((await tick(e, T0 + MIN, f)).action, "idle");
});

test("a full or dead memory rings twice an hour, never every minute", async () => {
  for (const [broken, extra] of [["put", {}], ["put", { TELEGRAM_BOT_TOKEN: "t", TELEGRAM_CHAT_ID: "42" }], ["get", {}]]) {
    const e = env(extra), f = fakeFetch([msg(7, 42)]);
    e.STATE[broken] = async () => { throw new Error("KV limit exceeded for the day"); };
    for (let i = 0; i < 180; i++) await safeTick(e, T0 + i * MIN, f);
    assert.equal(f.dispatches().length, 6, broken);
  }
});

test("GitHub refuses for three hours: a try every ten minutes, few notes, and it goes on by itself", async () => {
  const e = env(), f = fakeFetch(); let up = false;
  const g = async (url, init) => { const r = await f(url, init); return String(url).includes("/dispatches") && !up ? new Response(null, { status: 503 }) : r; };
  for (let i = 0; i < 180; i++) await safeTick(e, T0 + i * MIN, g);
  assert.ok(f.dispatches().length <= 19, String(f.dispatches().length));
  assert.ok(e.STATE.log.puts <= 40, String(e.STATE.log.puts));
  up = true; let good = 0;
  for (let i = 180; i < 191; i++) if ((await safeTick(e, T0 + i * MIN, g)).action === "alarm") good++;
  assert.equal(good, 1);
});

test("two ticks in the same minute start at most two runs, which GitHub puts in one line", async () => {
  const e = env(), f = fakeFetch();
  await Promise.all([safeTick(e, T0, f), safeTick(e, T0, f)]);
  assert.ok(f.dispatches().length <= 2);
  assert.equal((await safeTick(e, T0 + MIN, f)).action, "idle");
});

test("a press that could not start a run: one quick second try, then every ten minutes (Y5)", async () => {
  const e = env({ TELEGRAM_CHAT_ID: "42" }), rings = [];
  const f = async (url) => {
    if (String(url).includes("/getUpdates")) return Response.json({ ok: true, result: [{ update_id: 5, message: { chat: { id: 42 }, text: "hello" } }] });
    if (String(url).includes("/dispatches")) { rings.push(url); return new Response(null, { status: 503 }); }
    return Response.json({ ok: true, result: true });
  };
  for (let m = 0; m < 60; m++) await tick(e, T0 + m * MIN, f);
  assert.ok(rings.length >= 6 && rings.length <= 8, String(rings.length));
});
