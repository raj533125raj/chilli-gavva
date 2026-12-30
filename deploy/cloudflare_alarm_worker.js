// Chilli Gavva alarm clock + door bell — a Cloudflare Worker on the FREE plan.
// Setup: docs/ALWAYS_ON.md. Paste this whole file into the Worker editor.
//
// Every minute (Cron Trigger "* * * * *"):
//   1. If the Mac worker sent a heartbeat in the last 12 minutes -> do nothing (one writer at a time).
//   2. Door bell: peek at Telegram (getUpdates WITHOUT offset, so nothing is consumed). A new message
//      OR button press from the owner chat starts the GitHub workflow at once. The peek always asks for
//      both kinds: Telegram only keeps the kinds a bot last asked for.
//   3. Alarm: if no run was started for 30 minutes, start the GitHub workflow.
//      A monthly minutes budget (default 20000) remains an owner-configurable guard for public free runners.
//
// Settings (Worker -> Settings -> Variables and Secrets):
//   Secrets : GITHUB_TOKEN (fine-grained, this repo only, Actions read/write), WORKER_SECRET,
//             TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID (optional, turns on the door bell)
//   Binding : KV namespace bound as STATE
// Nothing here posts, publishes or sells anything. Tokens are only sent in request headers / the
// Telegram URL and are never logged or returned.

const CODE_HASH = "f51aecc6ab35";
const REPO = "raj533125raj/chilli-gavva";
const WORKFLOW = "agent.yml";
const MINUTE = 60 * 1000;

export function settings(env) {
  return {
    repo: env.GITHUB_REPO || REPO,
    alarmMinutes: Math.max(30, Number(env.ALARM_MINUTES) || 30), // 30 minutes is the fastest allowed
    macStaleMinutes: Number(env.MAC_STALE_MINUTES) || 12,
    budget: Number(env.MONTHLY_MINUTES_BUDGET) || 20000,
    hardCap: Number(env.MONTHLY_MINUTES_HARD_CAP) || 30000,
    runTimeoutMinutes: 15,
  };
}

// ---- small KV helpers: three keys so writers never overwrite each other ----------------
//   "mac"   heartbeat time (written by the Mac every ~5 min)
//   "clock" {lastDispatch, lastUpdateId}  (written only by the cron, and only when it changes)
//   "runs"  {month, minutes, runs, runStarted, runEnded}  (written only by the workflow)
async function getJson(env, key) {
  try {
    return JSON.parse((await env.STATE.get(key)) || "{}");
  } catch {
    return {};
  }
}

export function monthKey(now) {
  return new Date(now).toISOString().slice(0, 7);
}

export function monthFraction(now) {
  const d = new Date(now);
  const start = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1);
  const end = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1);
  return (now - start) / (end - start);
}

export function monthMinutes(runs, now) {
  return runs.month === monthKey(now) ? Number(runs.minutes) || 0 : 0;
}

// Alarm runs stay on pace: used minutes may not run ahead of the share of the month gone by.
export function alarmAllowed(used, now, s) {
  return used < s.budget && used <= s.budget * monthFraction(now) + 20;
}

export function macAlive(macValue, now, s) {
  const t = Number(macValue);
  return Boolean(t) && now - t < s.macStaleMinutes * MINUTE;
}

export function runInProgress(runs, now, s) {
  return Boolean(runs.runStarted) && runs.runStarted > (runs.runEnded || 0)
    && now - runs.runStarted < s.runTimeoutMinutes * MINUTE;
}

// ---- outside calls -----------------------------------------------------------------------
export const ALLOWED_UPDATES = ["message", "edited_message", "callback_query", "my_chat_member"]; // same list as telegram_inbox.py

export function updateChat(u) {
  // "The bot became channel admin" has the channel as its chat: the person who did it is the owner check.
  if (u.my_chat_member) return u.my_chat_member.from ? String(u.my_chat_member.from.id) : "";
  const m = u.edited_message || u.message || (u.callback_query && u.callback_query.message) || null;
  return m && m.chat ? String(m.chat.id) : "";
}

export async function answerPendingButton(env, query, fetchFn, now = Date.now()) {
  if (!query || typeof query.id !== "string" || !query.id || query.id.length > 256) return false;
  // Telegram's callback message.date is the age of the original message, not
  // the press. Keep our first observation for honest end-to-end timing.
  const seenKey = `button-seen:${query.id}`;
  if (!(await env.STATE.get(seenKey))) await env.STATE.put(seenKey, String(now), { expirationTtl: 604800 });
  const key = `answered-button:${query.id}`;
  if (await env.STATE.get(key)) return false;
  try {
    const response = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ callback_query_id: query.id, text: "Andindi ✅ Robot ~10 min lo chestundi" }),
    });
    const reply = response.ok ? await response.json() : null;
    if (!reply || reply.ok !== true) return false;
    await env.STATE.put(key, "1", { expirationTtl: 86400 });
    return true;
  } catch {
    // A failed acknowledgement must not prevent the real robot from processing the press.
    return false;
  }
}

export async function newestOwnerUpdate(env, fetchFn, now = Date.now()) {
  // No offset => Telegram only shows pending updates and does NOT mark them as read,
  // so telegram_inbox.py still receives every command and button press.
  const allowed = encodeURIComponent(JSON.stringify(ALLOWED_UPDATES));
  const r = await fetchFn(
    `https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getUpdates?timeout=0&limit=100&allowed_updates=${allowed}`);
  if (!r.ok) return null;
  const data = await r.json();
  let newest = null;
  for (const u of data.result || []) {
    if (updateChat(u) === String(env.TELEGRAM_CHAT_ID)) {
      try { await answerNicheCards(env, u, fetchFn); } catch { /* Normal inbox remains available. */ }
      try { await answerFromCard(env, u, fetchFn, now); } catch { /* Cache trouble cannot block the inbox path. */ }
      if (u.callback_query) await answerPendingButton(env, u.callback_query, fetchFn, now);
      if (Number.isInteger(u.update_id) && (newest === null || u.update_id > newest)) newest = u.update_id;
    }
  }
  return newest;
}

function validNicheCards(card, now) {
  return card && card.version === 1 && Object.keys(card).sort().join(",") === "last_run,proposals,version"
    && typeof card.last_run === "string" && card.last_run.length <= 32
    && Number.isFinite(Date.parse(card.last_run)) && Date.parse(card.last_run) <= now + MINUTE
    && Array.isArray(card.proposals) && card.proposals.length <= 3
    && card.proposals.every(p => p && Object.keys(p).sort().join(",") === "id,text"
      && Number.isSafeInteger(p.id) && p.id > 0 && p.id <= 1000000000
      && typeof p.text === "string" && p.text.length <= 900 && p.text.split("\n").length <= 5
      && (p.text.match(/Next:/g) || []).length === 1);
}

export async function answerNicheCards(env, update, fetchFn) {
  if (!env.TELEGRAM_BOT_TOKEN || updateChat(update) !== String(env.TELEGRAM_CHAT_ID)
      || !Number.isInteger(update.update_id) || typeof update.message?.text !== "string"
      || !/^\/list(?:@\w+)?\s*$/i.test(update.message.text.trim())) return false;
  const cards = await getJson(env, "niche-cards");
  if (!validNicheCards(cards, Date.now())) return false;
  for (const proposal of cards.proposals) {
    const key = `niche-update:${update.update_id}:${proposal.id}`;
    if (await env.STATE.get(key)) continue;
    await env.STATE.put(key, "reserved", { expirationTtl: 604800 });
    try {
      await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
        method:"POST", headers:{"Content-Type":"application/json"}, signal:AbortSignal.timeout(1800),
        body:JSON.stringify({chat_id:env.TELEGRAM_CHAT_ID,text:proposal.text,
          reply_markup:{inline_keyboard:[[{text:"Approve",callback_data:`a:${proposal.id}`},
            {text:"Reject",callback_data:`r:${proposal.id}`}]]}}),
      });
    } catch { /* Existing /approve ID and /reject ID remain the recovery path. */ }
  }
  return cards.proposals.length > 0;
}

const CARD_HEALTH = new Set(["Robot record ledu", "Robot pani chestondi", "Robot malli try chestondi"]);
const CARD_WAITING = new Set(["Draft approval kosam", "Pack fix kosam", "Pack build kosam"]);
const CARD_KEYS = ["version", "listed", "built_today", "listed_today", "health", "storage", "last_run", "waiting", "autolist", "agent_counts"];

export function validateCard(card, now = Date.now()) {
  if (!card || typeof card !== "object" || Array.isArray(card)
      || Object.keys(card).some(k => !CARD_KEYS.includes(k))
      || JSON.stringify(card).length > 2048 || card.version !== 1) return null;
  for (const key of ["listed", "built_today", "listed_today"]) {
    if (!Number.isSafeInteger(card[key]) || card[key] < 0 || card[key] > 10000000) return null;
  }
  if (card.agent_counts !== undefined && (!card.agent_counts || typeof card.agent_counts !== "object"
      || Object.keys(card.agent_counts).sort().join(",") !== "needs_owner,open,questions"
      || Object.values(card.agent_counts).some(n => !Number.isSafeInteger(n) || n < 0 || n > 10000000))) return null;
  if (!CARD_HEALTH.has(card.health) || typeof card.autolist !== "boolean"
      || !Array.isArray(card.waiting) || card.waiting.length > 3 || card.waiting.some(w => !CARD_WAITING.has(w))) return null;
  if (typeof card.storage !== "string" || !/^Products: (?:storage record ledu|Release OK; (?:dual|release) \d+|Release (?:HTTP [1-5]\d\d|credentials unavailable|upload unavailable|not confirmed); parts backup)$/.test(card.storage)) return null;
  if (typeof card.last_run !== "string" || card.last_run.length > 32 || !/T/.test(card.last_run)) return null;
  const stamp = Date.parse(card.last_run);
  if (!Number.isFinite(stamp) || stamp > now + MINUTE) return null;
  return card;
}

export function instantText(text, card, now = Date.now()) {
  if (typeof text !== "string" || !validateCard(card, now)) return null;
  const command = text.trim().toLowerCase().replace(/^\/(\w+)@\w+(?=\s|$)/, "/$1");
  if (!["/status", "/autolist status", "/today", "/listed", "/help", "/health"].includes(command)) return null;
  const time = new Date(Date.parse(card.last_run) + 330 * MINUTE).toISOString().slice(11, 16);
  const stamp = `(last run ${time})` + (now - Date.parse(card.last_run) > 1440 * MINUTE ? " · paata card" : "");
  if (command === "/help") return `Help ${stamp}\n/status · /today · /listed\n/autolist status · /health\nNext: Kavalsina command pampandi.`;
  if (command === "/health") return `Health ${stamp}\n${card.health}\n${card.storage}\nNext: /logs tho details chudandi.`;
  if (command === "/listed") return `Listed ${card.listed} ${stamp}\nEe roju listed ${card.listed_today}\nNext: Pack links kosam /packs pampandi.`;
  if (command === "/autolist status") return `Autolist ${card.autolist ? "ON" : "OFF"} ${stamp}\n${card.health}\nNext: /autolist tho details chudandi.`;
  return `${command === "/today" ? "Ee roju" : "Status"} ${stamp}\nListed ${card.listed} · Built ${card.built_today} · Ee roju listed ${card.listed_today} · Auto ${card.autolist ? "ON" : "OFF"}\n${card.health} · Agent questions ${card.agent_counts?.open || 0}\nWaiting: ${card.waiting.join(" · ") || "ledu"}\nNext: /packs tho Packs chudandi.`;
}

// Y3-E-1: finished answers of the robot (phone_card.py). Only a whole known word gets one; buttons turn its pages or open a relative.
const PHONE_BUTTON = /^go:(\/[a-z_]{2,30})$/, PHONE_PAGE = /^pc:(\/[a-z_]{2,30}):(\d)$/;
export function validatePhoneCard(card, now = Date.now()) {
  if (!card || typeof card !== "object" || card.version !== 1 || Object.keys(card).sort().join(",") !== "answers,last_run,version,words") return null;
  const stamp = Date.parse(card.last_run);
  if (typeof card.last_run !== "string" || card.last_run.length > 32 || !Number.isFinite(stamp) || stamp > now + MINUTE) return null;
  const answers = card.answers && typeof card.answers === "object" && !Array.isArray(card.answers) ? Object.entries(card.answers) : [];
  if (!answers.length || answers.length > 120) return null;
  for (const [command, a] of answers) {
    if (!/^\/[a-z_]{2,30}$/.test(command) || !a || !Array.isArray(a.p) || !a.p.length || a.p.length > 6 || a.p.some(t => typeof t !== "string" || !t || t.length > 1600)
        || !Array.isArray(a.b) || a.b.length > 6 || a.b.some(x => !Array.isArray(x) || typeof x[0] !== "string" || x[0].length > 48 || !PHONE_BUTTON.test(x[1]))) return null;
  }
  const words = card.words && typeof card.words === "object" ? Object.entries(card.words) : [];
  if (words.length > 900 || words.some(([w, c]) => w.length > 60 || !Object.hasOwn(card.answers, c))) return null;
  return card;
}

export function phoneAnswer(update, card, now = Date.now()) {
  const text = (update.message || update.edited_message)?.text, data = update.callback_query?.data;
  let command = "", page = 0;
  if (typeof text === "string") {
    const said = text.trim().toLowerCase().replace(/^\/(\w+)@\w+(?=\s|$)/, "/$1").replace(/\s+/g, " ").replace(/[ ?.!]+$/, "");
    if (Object.hasOwn(card.words, said)) command = card.words[said];
  } else if (typeof data === "string") {
    const open = PHONE_BUTTON.exec(data), turn = PHONE_PAGE.exec(data);
    if (open) command = open[1];
    if (turn) [command, page] = [turn[1], Number(turn[2])];
  }
  if (!command || !Object.hasOwn(card.answers, command) || !card.answers[command].p[page]) return null;
  const a = card.answers[command], made = Date.parse(card.last_run), lines = a.p[page].split("\n");
  const time = new Date(made + 330 * MINUTE).toISOString().slice(11, 16);
  const stamp = now - made > 1440 * MINUTE ? "(paata lekka, robot kothadi chestondi)" : `(${time} ki chusinadi)`;
  lines[0] += " " + stamp;
  const buttons = [];
  if (a.p[page + 1]) buttons.push([{ text: `➕ Inka chupinchu (${a.p.length - page - 1})`, callback_data: `pc:${command}:${page + 1}` }]);
  if (page === 0) for (const [label, to] of a.b) buttons.push([{ text: label, callback_data: to }]);
  return { text: lines.join("\n"), buttons };
}

// He wrote something the card cannot answer: he hears at once that it arrived; the robot run brings the answer.
export async function sayGotIt(env, update, fetchFn, now = Date.now()) {
  const m = update.message;
  if (!m || !["text", "photo", "voice", "audio", "document"].some(k => k in m) || now - Number(m.date || 0) * 1000 > 10 * MINUTE) return false;
  const key = `got-it:${update.update_id}`;
  if (await env.STATE.get(key)) return false;
  await env.STATE.put(key, "1", { expirationTtl: 604800 });
  try {
    const r = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "Content-Type": "application/json" },
      signal: AbortSignal.timeout(1800), body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text: "Andindi ✅ Robot chustondi, 1-3 nimishallo answer vastundi.\nNext: emi cheyakkarledu." }) });
    return r.ok;
  } catch { return false; }
}

export async function answerFromCard(env, update, fetchFn, now = Date.now()) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID
      || updateChat(update) !== String(env.TELEGRAM_CHAT_ID) || !Number.isInteger(update.update_id)) return false;
  const phone = validatePhoneCard(await getJson(env, "phone-card"), now);
  const ready = phone && phoneAnswer(update, phone, now);
  const typed = (update.message || update.edited_message)?.text;
  const text = ready ? ready.text : typeof typed === "string" ? instantText(typed, await getJson(env, "status-card"), now) : null;
  if (!text) return false;
  const key = `instant-update:${update.update_id}`;
  const previous = await env.STATE.get(key);
  if (previous) return previous === "sent";
  // Reserve before sending. An ambiguous transport cannot send another copy
  // next minute; the unchanged Telegram queue remains the recovery path.
  await env.STATE.put(key, "reserved", { expirationTtl: 604800 });
  try {
    const response = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      signal: AbortSignal.timeout(1800), body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text,
        ...(ready && ready.buttons.length ? { reply_markup: { inline_keyboard: ready.buttons } } : {}) }),
    });
    const sent = response.ok && (await response.json()).ok === true;
    if (sent) {
      await env.STATE.put(key, "sent", { expirationTtl: 604800 });
      await env.STATE.put(`instant-at:${update.update_id}`, String(Date.now()), { expirationTtl: 604800 });   // for the measured answer time
    }
    return sent;
  } catch { return false; }
}

// "yes" when Telegram accepts the token saved in this Worker, "no" when it is rejected (for example an
// old token after the bot token was renewed), "not set" when the door bell secrets are missing.
// The token itself is never returned or logged.
export async function telegramTokenOk(env, fetchFn) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return "not set";
  try {
    const r = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getMe`);
    if (!r.ok) return "no";
    const data = await r.json();
    return data && data.ok ? "yes" : "no";
  } catch {
    return "no";
  }
}

export async function dispatch(env, s, reason, fetchFn, now = Date.now(), workflow = WORKFLOW) {
  let status = 0, ends = null;
  try {
    const r = await fetchFn(`https://api.github.com/repos/${s.repo}/actions/workflows/${workflow}/dispatches`, {
      method: "POST",
      headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "chilli-gavva-clock", "Content-Type": "application/json" },
      body: JSON.stringify({ ref: "main", inputs: workflow === WORKFLOW ? { reason } : {} }),
    });
    status = r.status;
    ends = r.headers?.get("github-authentication-token-expiration");
  } catch { /* The fixed reason below never includes request URLs or credentials. */ }
  // A note that can not be written (KV limit) never makes a started run look failed.
  await noteGithubKey(env, status, ends, now).catch(() => {});
  return status === 204;
}

// ---- the GitHub key of this clock ----------------------------------------------------------
// GitHub names the end date of a key in an answer header. Written only when something changed (KV has a daily limit).
export async function noteGithubKey(env, status, header, now) {
  if (status !== 204 && ![401, 403, 404].includes(status)) return;   // an outage of GitHub says nothing about the key
  const old = await getJson(env, "github-key");
  const day = /^\d{4}-\d\d-\d\d/.exec(header || "");
  const ends = day ? day[0] : status === 204 ? null : old.ends || null;
  const refused = status === 204 ? null : old.refused || now;
  if (old.status === status && (old.ends || null) === ends && (old.refused || null) === refused) return;
  await env.STATE.put("github-key", JSON.stringify({ status, ends, refused, told: refused ? old.told || null : null }));
}

export const KEY_TEXT = "Alarm clock GitHub key pani cheyatledu; robot runs start avvatledu.\n"
  + "1. GitHub: Settings > Developer settings > Fine-grained tokens > kotha key (ee okka repo, Actions: Read and write).\n"
  + "2. Cloudflare: chilli-gavva-clock > Settings > GITHUB_TOKEN lo kotha key pettandi.\n"
  + "Next: kotha key pettaka robot tanantata tane start avutundi.";

// The normal outage message is reserved on GitHub with this same key. So a dead key must be told without GitHub: once, then weekly.
export async function keyNotice(env, now, fetchFn) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return false;
  const key = await getJson(env, "github-key");
  if (!key.refused || now - key.refused < (key.status === 401 ? 10 : 180) * MINUTE) return false;
  if (key.told && now - key.told < 7 * 1440 * MINUTE) return false;
  await env.STATE.put("github-key", JSON.stringify({ ...key, told: now }));   // first the note: never twice after an unclear answer
  try {
    const response = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text: KEY_TEXT }) });
    return response.ok;
  } catch { return false; }
}

// The alarm shares the Python sender's independent text/day and four urgent slots.
export async function reserveOwnerNotice(env, s, text, now, fetchFn) {
  const day = new Date(now + 330 * MINUTE).toISOString().slice(0, 10);
  const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
  const digest = [...bytes].map(n => n.toString(16).padStart(2, "0")).join("");
  const base = `https://api.github.com/repos/${s.repo}`;
  const headers = { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json",
    "Content-Type": "application/json", "User-Agent": "chilli-gavva-clock" };
  try {
    const head = await fetchFn(base + "/git/ref/heads/main", {headers});
    if (!head.ok) return false;
    const sha = (await head.json()).object.sha;
    const reserve = async key => {
      const ref = `refs/tags/robot-message/${day}/${key}`;
      const response = await fetchFn(base + "/git/refs", {method:"POST",headers,body:JSON.stringify({ref,sha})});
      if (response.status === 201) return (await response.json()).ref === ref;
      if (response.status === 422) return false;
      throw new Error("receipt unavailable");
    };
    if (!(await reserve("text-" + digest))) return false;
    for (let slot = 1; slot <= 4; slot++) if (await reserve("urgent-" + slot)) return true;
  } catch { /* Uncertain permission or timeout cannot authorize another message. */ }
  return false;
}

export async function outageNotice(env, s, runs, now, fetchFn) {
  const reference = lastGood(runs) || Number(runs.firstSeen) || Number(runs.runStarted) || 0;
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID || !reference || now-reference <= 180*MINUTE) return;
  // Q4-A-1: during a save incident the robot still runs (old code) and the owner already has ONE
  // "Save aagindi" message; "Robot 3 gantalu aagindi" then was a false, confusing third message.
  if (saveIncidentRunning(runs, now)) return;
  const text = "Robot 3 gantalu aagindi; malli start try chestondi.\nNext: /health chudandi.";
  if (!(await reserveOwnerNotice(env,s,text,now,fetchFn))) return;
  try {
    const response = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({chat_id:env.TELEGRAM_CHAT_ID,text})});
    if (response.ok && (await response.json()).ok === true) {
      const day = new Date(now + 330 * MINUTE).toISOString().slice(0,10);
      const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text)));
      const digest = [...bytes].map(n=>n.toString(16).padStart(2,"0")).join("");
      const base = `https://api.github.com/repos/${s.repo}`;
      const headers = {Authorization:`Bearer ${env.GITHUB_TOKEN}`,Accept:"application/vnd.github+json",
        "Content-Type":"application/json","User-Agent":"chilli-gavva-clock"};
      const head = await fetchFn(base+"/git/ref/heads/main",{headers});
      if(head.ok) await fetchFn(base+"/git/refs",{method:"POST",headers,body:JSON.stringify({
        ref:`refs/tags/robot-message/${day}/sent-${digest}`,sha:(await head.json()).object.sha})});
    }
  } catch { /* The durable reservation remains even after an ambiguous response. */ }
}

// The robot reported a save incident on a run that ended within the last 3 hours: it is running, not stopped.
export function saveIncidentRunning(runs, now) {
  const ended = Number(runs.runEnded) || 0;
  return Boolean(runs.saveIncident) && ended > 0 && now - ended <= 180 * MINUTE;
}

export function lastGood(runs) {
  if (Object.prototype.hasOwnProperty.call(runs, "lastSuccess")) return Number(runs.lastSuccess) || 0;
  return Number(runs.runEnded) || 0; // compatible with the previous Worker record
}

// The memory (KV) has a daily write limit. First the note, then the bell: a note that failed after the bell let it ring every minute.
// Without a memory the clock rings only at the full and the half hour. A refused start is tried again after ten minutes.
export async function ring(env, s, clock, change, reason, fetchFn, now) {
  const minutes = s.alarmMinutes, noted = await env.STATE.put("clock", JSON.stringify({ ...clock, ...change, lastDispatch: now })).then(() => true, () => false);
  if (!noted && Math.floor(now / MINUTE) % minutes) return "memory-full";
  if (await dispatch(env, s, reason, fetchFn, now)) return reason;
  // A press of the owner gets one quick second try in the next minute; after that it waits ten minutes like the alarm.
  const press = change.lastUpdateId, quick = press !== undefined && clock.failedPress !== press;
  if (noted) await env.STATE.put("clock", JSON.stringify(quick ? { ...clock, failedPress: press }
    : { ...clock, ...change, lastDispatch: now - Math.max(0, minutes - 10) * MINUTE })).catch(() => {});
  return reason + "-failed";
}

// A memory that can not even be read: the bell at the full and the half hour is all that is left.
export async function safeTick(env, now, fetchFn = fetch) {
  try { return await tick(env, now, fetchFn); } catch {
    const s = settings(env);
    if (Math.floor(now / MINUTE) % s.alarmMinutes) return { action: "memory-full" };
    return { action: (await dispatch(env, s, "alarm", fetchFn, now)) ? "alarm" : "alarm-failed" };
  }
}

// ---- the every-minute tick ---------------------------------------------------------------
export async function tick(env, now, fetchFn = fetch) {
  const s = settings(env);
  if (macAlive(await env.STATE.get("mac"), now, s)) return { action: "mac-alive" };
  const clock = await getJson(env, "clock");
  const runs = await getJson(env, "runs");
  const used = monthMinutes(runs, now);
  await keyNotice(env, now, fetchFn).catch(() => false);
  await outageNotice(env, s, runs, now, fetchFn);

  // A separate read-only full rehearsal, once per IST night, from 02:00.
  const ist = new Date(now + 330 * MINUTE);
  const night = ist.toISOString().slice(0, 10);
  if (ist.getUTCHours() >= 2 && ist.getUTCHours() < 3 && clock.fullTestDay !== night && used < s.hardCap) {
    if (await dispatch(env, s, "nightly", fetchFn, now, "nightly-tests.yml")) {
      clock.fullTestDay = night;
      await env.STATE.put("clock", JSON.stringify(clock));
    }
  }


  if (env.TELEGRAM_BOT_TOKEN && env.TELEGRAM_CHAT_ID && used < s.hardCap) {
    const webhook = (await env.STATE.get("telegram-webhook-enabled")) === "true";
    if (webhook && (await queuedUpdates(env)).length) {
      await wakeQueued(env,now,fetchFn);
      return {action:"webhook-wait"};
    }
    const newest = webhook ? null : await newestOwnerUpdate(env, fetchFn, now).catch(() => null);
    if (newest !== null && newest > (clock.lastUpdateId ?? -1)) {
      return { action: await ring(env, s, clock, { lastUpdateId: newest }, "doorbell", fetchFn, now) };
    }
  }

  if (now - (clock.lastDispatch || 0) < s.alarmMinutes * MINUTE) return { action: "idle" };
  const reference = lastGood(runs) || Number(runs.firstSeen) || Number(runs.runStarted) || 0;
  if (reference > 0 && now - reference >= 90 * MINUTE && used < s.hardCap
      && now - (clock.lastDispatch || 0) >= 30 * MINUTE && !runInProgress(runs, now, s)) {
    // Reserve even a refused request, bounding watchdog attempts to one per thirty minutes.
    await env.STATE.put("clock", JSON.stringify({ ...clock, lastDispatch: now }));
    const ok = await dispatch(env, s, "watchdog", fetchFn, now);
    return { action: ok ? "watchdog" : "watchdog-failed" };
  }
  // Pacing must not hide a skipped GitHub cron for hours. Reserve a bounded
  // stale-run fallback under the hard monthly cap; successful dispatches cool
  // down even when GitHub fails to start the requested run.
  const lastRun = Math.max(Number(runs.runStarted) || 0, Number(runs.runEnded) || 0);
  const stale = lastRun > 0 && now - lastRun >= 60 * MINUTE
    && now - (clock.lastDispatch || 0) >= 60 * MINUTE;
  if (!alarmAllowed(used, now, s) && !(stale && used < s.hardCap)) return { action: "budget-wait", used };
  if (runInProgress(runs, now, s)) return { action: "run-in-progress" };
  return { action: await ring(env, s, clock, {}, "alarm", fetchFn, now) };
}

// ---- opt-in Telegram webhook: individual keys prevent concurrent queue overwrites --------
const QUEUE_PREFIX = "telegram-queued:";
const queueKey = id => QUEUE_PREFIX + String(id).padStart(16, "0");
const ackKey = id => "telegram-acked:" + String(id);

export async function webhookSecret(env) {
  if (!env.WORKER_SECRET) return "";
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("telegram-webhook:" + env.WORKER_SECRET));
  return Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2,"0")).join("");
}

export async function queuedUpdates(env) {
  const page = await env.STATE.list({prefix:QUEUE_PREFIX,limit:100});
  const rows = [];
  for (const key of page.keys) {
    const row = await getJson(env,key.name);
    const id = row.update?.update_id;
    if (Number.isSafeInteger(id) && !(await env.STATE.get(ackKey(id)))) {
      row.instant_answered = (await env.STATE.get(`instant-update:${id}`)) === "sent";
      if (row.instant_answered) row.instant_at = Number(await env.STATE.get(`instant-at:${id}`)) || null;
      rows.push(row);
    }
  }
  return rows.sort((a,b) => a.update.update_id - b.update.update_id);
}

async function wakeQueued(env, now, fetchFn) {
  const s = settings(env), runs = await getJson(env,"runs"), clock = await getJson(env,"clock");
  if (macAlive(await env.STATE.get("mac"),now,s) || runInProgress(runs,now,s)
      || monthMinutes(runs,now) >= s.hardCap || now - (clock.lastDispatch || 0) < MINUTE) return;
  if (await dispatch(env,s,"doorbell",fetchFn,now)) {
    await env.STATE.put("clock",JSON.stringify({...clock,lastDispatch:now}));
  }
}

// Every press costs five writes and KV allows 1,000 a day. The very same button for the third time within ten minutes is a stuck finger:
// Telegram gets its answer, nothing is stored. Only in this worker's own memory, so a restart merely counts anew.
const pressed = new Map();
export function stuckFinger(query, now) {
  if (!query || typeof query.data !== "string" || !query.message) return false;
  if (pressed.size > 500) pressed.clear();
  const key = `${query.message.chat?.id}:${query.message.message_id}:${query.data}`;
  const old = pressed.get(key);
  const row = old && now - old.at < 10 * MINUTE ? { at: old.at, count: old.count + 1 } : { at: now, count: 1 };
  pressed.set(key, row);
  return row.count > 2;
}

async function receiveWebhook(request,env,now,fetchFn,ctx) {
  if ((await env.STATE.get("telegram-webhook-enabled")) !== "true") return json({error:"webhook off"},503);
  const want = await webhookSecret(env), got = request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "";
  if (!want || want.length !== got.length) return json({error:"unauthorized"},401);
  let diff=0; for(let i=0;i<want.length;i++) diff |= want.charCodeAt(i)^got.charCodeAt(i);
  if(diff) return json({error:"unauthorized"},401);
  // Bound input before parsing or storing private owner text.
  if(Number(request.headers.get("Content-Length")) > 65536) return json({error:"too large"},413);
  const raw = await request.text();
  if(new TextEncoder().encode(raw).length > 65536) return json({error:"too large"},413);
  let update; try { update=JSON.parse(raw); } catch {return json({error:"invalid update"},400);}
  if(!update || typeof update!=="object" || Array.isArray(update) || !Number.isSafeInteger(update.update_id) || update.update_id<0) return json({error:"invalid update"},400);
  if(updateChat(update)!==String(env.TELEGRAM_CHAT_ID)) return json({ok:true});
  if(await env.STATE.get(ackKey(update.update_id))) return json({ok:true});
  if(stuckFinger(update.callback_query,now)) return json({ok:true});
  if(await env.STATE.get(queueKey(update.update_id))) return json({ok:true});   // Telegram sent it twice: it waits already
  try {
    // No expiry: accepted commands survive delayed runs and budget pauses until acknowledged.
    await env.STATE.put(queueKey(update.update_id),JSON.stringify({update}));
  } catch {return json({error:"queue unavailable"},503);}
  let answered = false;
  try {answered = await answerFromCard(env,update,fetchFn,now);} catch { /* Python will answer if cache failed. */ }
  if (!answered) await sayGotIt(env,update,fetchFn,now);
  if(update.callback_query) await answerPendingButton(env,update.callback_query,fetchFn,now);
  const wake=wakeQueued(env,now,fetchFn).catch(()=>{});
  if(ctx) ctx.waitUntil(wake); else await wake;
  return json({ok:true});
}

// ---- HTTP endpoints (all need "Authorization: Bearer <WORKER_SECRET>") ------------------
function json(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

export function authorized(request, env) {
  const want = `Bearer ${env.WORKER_SECRET || ""}`;
  const got = request.headers.get("Authorization") || "";
  if (!env.WORKER_SECRET || got.length !== want.length) return false;
  let diff = 0;
  for (let i = 0; i < want.length; i++) diff |= want.charCodeAt(i) ^ got.charCodeAt(i);
  return diff === 0;
}

export async function handle(request, env, now, fetchFn = fetch, ctx = null) {
  const url = new URL(request.url);
  if (url.pathname === "/") return new Response("Chilli Gavva clock is running.\n");
  if (url.pathname === "/version") return new Response(CODE_HASH + "\n", {headers: {"Content-Type": "text/plain"}});
  if (url.pathname === "/telegram-webhook" && request.method === "POST") return receiveWebhook(request,env,now,fetchFn,ctx);
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const s = settings(env);
  const body = request.method === "POST" ? await request.json().catch(() => ({})) : {};

  if (url.pathname === "/telegram-mode" && request.method === "GET") {
    return json({ok:true,enabled:(await env.STATE.get("telegram-webhook-enabled")) === "true"});
  }
  if (url.pathname === "/telegram-mode" && request.method === "POST") {
    if(typeof body.enabled !== "boolean" || !env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) return json({error:"invalid mode"},400);
    const enabled=body.enabled;
    const method=enabled ? "setWebhook" : "deleteWebhook";
    const payload=enabled ? {url:url.origin+"/telegram-webhook",secret_token:await webhookSecret(env),
      allowed_updates:ALLOWED_UPDATES,max_connections:1,drop_pending_updates:false} : {drop_pending_updates:false};
    try {
      const response=await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/${method}`,{
        method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if(!response.ok || (await response.json()).ok!==true) return json({error:"Telegram mode unchanged"},502);
      await env.STATE.put("telegram-webhook-enabled",String(enabled));
      return json({ok:true,enabled});
    } catch { return json({error:"Telegram mode unconfirmed"},502); }
  }
  if (url.pathname === "/telegram-updates" && request.method === "GET") return json({ok:true,updates:await queuedUpdates(env)});
  if (url.pathname === "/telegram-ack" && request.method === "POST") {
    if(!Array.isArray(body.ids) || body.ids.length>100 || body.ids.some(id=>!Number.isSafeInteger(id)||id<0)) return json({error:"invalid ids"},400);
    for(const id of body.ids) {
      await env.STATE.put(ackKey(id),"1",{expirationTtl:2592000});
      await env.STATE.delete(queueKey(id));
    }
    return json({ok:true});
  }

  if (url.pathname === "/niche-cards" && request.method === "POST") {
    if (!validNicheCards(body, now)) return json({error:"invalid owner cards"},400);
    const previous=await getJson(env,"niche-cards");
    if (Date.parse(previous.last_run)>Date.parse(body.last_run)) return json({error:"older owner cards"},409);
    await env.STATE.put("niche-cards",JSON.stringify(body));
    return json({ok:true});
  }

  if (url.pathname === "/status-card" && request.method === "POST") {
    const card = validateCard(body, now);
    if (!card) return json({ error: "invalid status card" }, 400);
    const previous = await getJson(env, "status-card");
    if (Date.parse(previous.last_run) > Date.parse(card.last_run)) return json({ error: "older status card" }, 409);
    await env.STATE.put("status-card", JSON.stringify(card));
    return json({ ok: true });
  }

  if (url.pathname === "/phone-card" && request.method === "POST") {
    const card = validatePhoneCard(body, now);
    if (!card || JSON.stringify(card).length > 200000) return json({ error: "invalid phone card" }, 400);
    const previous = await getJson(env, "phone-card");
    if (Date.parse(previous.last_run) > Date.parse(card.last_run)) return json({ error: "older phone card" }, 409);
    await env.STATE.put("phone-card", JSON.stringify(card));
    return json({ ok: true });
  }

  if (url.pathname === "/button-result" && request.method === "POST") {
    const id = body.query_id;
    if (typeof id !== "string" || !id || id.length > 256) return json({ error: "invalid button" }, 400);
    const resultKey = `button-result:${id}`;
    const previous = await env.STATE.get(resultKey);
    if (previous) return json(JSON.parse(previous));
    const observed = Number(await env.STATE.get(`button-seen:${id}`));
    if (!observed || observed > now || now - observed > 604800000) return json({ minutes: null });
    const result = { minutes: (now - observed) / MINUTE };
    await env.STATE.put(resultKey, JSON.stringify(result), { expirationTtl: 604800 });
    return json(result);
  }

  if (url.pathname === "/heartbeat" && request.method === "POST") {
    if (body.stopping) await env.STATE.delete("mac");
    else await env.STATE.put("mac", String(now));
    return json({ ok: true });
  }
  if (url.pathname === "/run" && request.method === "POST") {
    const runs = await getJson(env, "runs");
    if (body.phase === "start") {
      if (macAlive(await env.STATE.get("mac"), now, s)) return json({ mac_alive: true });
      await env.STATE.put("runs", JSON.stringify({ ...runs, runStarted: now }));
      return json({ mac_alive: false });
    }
    if (body.phase === "end") {
      const minutes = Math.min(30, Math.max(1, Math.round(Number(body.minutes) || 1)));
      const month = monthKey(now);
      const fresh = runs.month === month ? runs : { month, minutes: 0, runs: 0 };
      const next = { ...fresh, month, minutes: fresh.minutes + minutes, runs: (fresh.runs || 0) + 1, runEnded: now,
        runStarted: runs.runStarted, firstSeen: runs.firstSeen || runs.runStarted || now,
        lastSuccess: body.success === true ? now : lastGood(runs) || null,
        saveIncident: body.success === true ? false : body.save_incident === true };
      await env.STATE.put("runs", JSON.stringify(next));
      return json({ ok: true, month_minutes: next.minutes });
    }
    return json({ error: "phase must be start or end" }, 400);
  }
  if (url.pathname === "/status" && request.method === "GET") {
    const mac = await env.STATE.get("mac");
    const clock = await getJson(env, "clock");
    const runs = await getJson(env, "runs");
    const key = await getJson(env, "github-key");
    return json({
      code_hash: CODE_HASH,
      github_key_ok: key.status ? key.status === 204 : null,
      github_key_ends: key.ends || null,
      mac_alive: macAlive(mac, now, s),
      mac_last_seen_minutes: mac ? Math.round((now - Number(mac)) / MINUTE) : null,
      run_in_progress: runInProgress(runs, now, s),
      minutes_since_last_dispatch: clock.lastDispatch ? Math.round((now - clock.lastDispatch) / MINUTE) : null,
      minutes_since_last_run: Math.max(runs.runStarted || 0, runs.runEnded || 0)
        ? Math.max(0, Math.round((now - Math.max(runs.runStarted || 0, runs.runEnded || 0)) / MINUTE)) : null,
      minutes_since_last_success: lastGood(runs) ? Math.max(0, Math.round((now - lastGood(runs)) / MINUTE)) : null,
      month_minutes: monthMinutes(runs, now),
      month_runs: runs.month === monthKey(now) ? runs.runs || 0 : 0,
      budget: s.budget,
      door_bell: Boolean(env.TELEGRAM_BOT_TOKEN && env.TELEGRAM_CHAT_ID),
      telegram_token_ok: await telegramTokenOk(env, fetchFn),
    });
  }
  return json({ error: "not found" }, 404);
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(safeTick(env, Date.now())
      .then((r) => console.log(JSON.stringify(r)))
      .catch(() => console.log("Clock tick could not finish; next tick will retry.")));
  },
  async fetch(request, env, ctx) {
    return handle(request, env, Date.now(), fetch, ctx);
  },
};
