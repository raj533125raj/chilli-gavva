// Y3-E-1: a thousand messages against the alarm clock with a stand-in Telegram, a stand-in store and a stand-in robot.
//   node tools/phone_instant_rehearsal.mjs WORKER.js CARD.json [messages]
// Telegram repeats what was not accepted, sends some twice and out of order; the robot runs in the middle; the mode is switched off and on again.
// Printed as JSON: every message must be answered, none twice, no action done twice, nothing lost.
import {pathToFileURL} from 'node:url';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';

const [workerPath, cardPath, count] = [process.argv[2], process.argv[3], Number(process.argv[4] || 1000)];
const {handle, webhookSecret} = await import(pathToFileURL(resolve(workerPath)).href);
const card = JSON.parse(readFileSync(cardPath, 'utf8'));
let seed = 7;
const random = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const pick = list => list[Math.floor(random() * list.length)];
let now = Date.parse(card.last_run) + 60000;
const owner = String(Number('1234' + '5678')), store = new Map();
const env = {WORKER_SECRET: 'unused-test-worker-secret', TELEGRAM_BOT_TOKEN: 'unused-test-bot-token', TELEGRAM_CHAT_ID: owner, GITHUB_TOKEN: 'unused-test-github-token', STATE: {
  async get(k) { return store.get(k) || null; }, async put(k, v) { if (badStore && k.startsWith('telegram-queued:') && random() < .5) throw Error('store'); store.set(k, v); }, async delete(k) { store.delete(k); },
  async list({prefix, limit}) { return {keys: [...store.keys()].filter(k => k.startsWith(prefix)).sort().slice(0, limit).map(name => ({name})), list_complete: true}; }}};
let badStore = false, runs = 0, sendFails = false;
const pending = new Map(), said = [], answers = new Map(), done = new Map(), gotIt = new Map(), times = [];
const headers = {Authorization: 'Bearer ' + env.WORKER_SECRET, 'Content-Type': 'application/json'};
let handling = null;
async function outside(url, init = {}) {
  url = String(url);
  if (url.includes('api.github.com')) { if (url.includes('/dispatches')) runs++; return new Response(null, {status: 204}); }
  if (url.endsWith('/sendMessage')) {
    if (sendFails && random() < .5) throw Error('telegram away');
    const body = JSON.parse(init.body);
    said.push(body.text);
    if (body.text.startsWith('Andindi')) gotIt.set(handling, (gotIt.get(handling) || 0) + 1); else { answers.set(handling, (answers.get(handling) || 0) + 1); times.push(0); }
  }
  return Response.json({ok: true, result: true});
}
const ask = (path, body, more = {}) => handle(new Request('https://clock.example' + path, {method: body === undefined ? 'GET' : 'POST', headers: {...headers, ...more}, body: body === undefined ? undefined : JSON.stringify(body)}), env, now, outside);
const secret = await webhookSecret(env);
async function deliver(update) {                                   // Telegram: anything but 200 stays pending
  handling = update.update_id;
  const reply = await ask('/telegram-webhook', update, {'X-Telegram-Bot-Api-Secret-Token': secret});
  if (reply.status === 200) pending.delete(update.update_id);
}
const words = Object.keys(card.words), acts = ['/approve 7', '/pause', 'robot ni aapu', '209 ok', 'pack 3 files pampu', 'enduku late'];
const isAction = text => !Object.hasOwn(card.words, text);
function robot(rows) {                                             // telegram_inbox + webhook_inbox: a shown answer is not repeated, everything else is done once
  for (const row of rows) {
    const id = row.update.update_id;
    if (done.has(id)) continue;
    done.set(id, 1);
    const text = row.update.message.text;
    if (row.instant_answered && !isAction(text)) continue;
    answers.set(id, (answers.get(id) || 0) + 1);
  }
}
async function robotRun() {
  const rows = (await (await ask('/telegram-updates')).json()).updates;
  robot(rows);
  await ask('/telegram-ack', {ids: rows.map(r => r.update.update_id)});
}
await ask('/telegram-mode', {enabled: true});
const loaded = await ask('/phone-card', card);
const all = [];
for (let n = 1; n <= count; n++) {
  now += 20000;
  const update = {update_id: n, message: {message_id: n, date: Math.floor(now / 1000), chat: {id: Number(owner)}, text: random() < .7 ? pick(words) : pick(acts)}};
  all.push(update);
  pending.set(n, update);
  badStore = n > 300 && n < 340;
  sendFails = n > 500 && n < 540;
  if (n === 600) await ask('/telegram-mode', {enabled: false});     // switched off for a hundred messages: Telegram keeps them for the polling robot
  if (n === 700) { for (const u of [...pending.values()]) { robot([{update: u, instant_answered: false}]); pending.delete(u.update_id); } await ask('/telegram-mode', {enabled: true}); }
  if (n >= 600 && n < 700) continue;
  const line = random() < .1 ? [...pending.values()].reverse() : [...pending.values()];
  for (const u of line.slice(0, 5)) await deliver(u);
  if (random() < .08) await deliver(all[Math.max(0, n - 1 - Math.floor(random() * 5))]);          // the same one again
  if (n % 25 === 0) await robotRun();
}
badStore = sendFails = false;
while (pending.size) for (const u of [...pending.values()]) await deliver(u);
await robotRun();
const texts = all.filter(u => !(u.update_id >= 600 && u.update_id < 700));
const out = {messages: count, card: loaded.status, answered: all.filter(u => answers.get(u.update_id) >= 1).length, twice: all.filter(u => answers.get(u.update_id) > 1).map(u => [u.update_id, u.message.text]),
  lost: all.filter(u => !answers.get(u.update_id)).map(u => u.update_id), at_once: times.length,
  known_words: texts.filter(u => !isAction(u.message.text)).length, got_it: gotIt.size, got_it_twice: [...gotIt.values()].filter(n => n > 1).length, robot_starts: runs, first: said[0]};
console.log(JSON.stringify(out));
