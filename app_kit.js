// app_kit.js: one page that keeps lists in the browser. SPEC (a plain object from app_specs.py) says which lists and pages.
(() => {
"use strict";
const SPEC = window.SPEC, L = Logic, KEY = "kit:" + SPEC.key, CHUNK = 100, MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const $ = (s, root = document) => root.querySelector(s);
const today = () => L.iso(new Date());
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

// ---- building the page: text is always set as text, never as HTML ----
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value") el.value = v; else if (k === "checked") el.checked = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat(3).filter(x => x !== null && x !== undefined && x !== false));
  return el;
}
const button = (words, onclick, cls = "", more = {}) => h("button", { type: "button", class: cls, onclick, ...more }, words);

// ---- the memory ----
let state, last = "", undo = [], damaged = "", keeps = true, timer = 0, wrote = "";
const empty = () => ({ kit: 1, app: SPEC.key, lists: Object.fromEntries(SPEC.lists.map(l => [l.key, []])), ticks: {}, set: { size: 1, sign: "", week: 1, ...(SPEC.settings || {}) }, saved: "", changes: 0 });
function shape(data) {
  const e = empty();
  return { ...e, ...data, lists: { ...e.lists, ...data.lists }, set: { ...e.set, ...data.set }, ticks: data.ticks && typeof data.ticks === "object" ? data.ticks : {} };
}
function load() {
  try {
    localStorage.setItem(KEY + ":try", "1"); keeps = localStorage.getItem(KEY + ":try") === "1"; localStorage.removeItem(KEY + ":try");
    const text = localStorage.getItem(KEY);
    if (text) { const r = L.backup(text, SPEC.key); if (r.data) { state = shape(r.data); last = wrote = text; return; }
      damaged = text; localStorage.setItem(KEY + ":damaged", text); }
  } catch { keeps = false; }
  state = empty(); last = JSON.stringify(state);
}
function write() {
  clearTimeout(timer); timer = 0;
  if (last === wrote) return;
  try { localStorage.setItem(KEY, last); wrote = last; keeps = true; }
  catch { keeps = false; notices(); }
}
function change(words, fn, quiet) {
  const before = last;
  fn(state);
  state.changes++;
  last = JSON.stringify(state);
  undo.push(before); if (undo.length > 15) undo.shift();
  clearTimeout(timer); timer = setTimeout(write, 120);
  draw();
  if (!quiet) toast(words, true);
}
function goBack() {
  if (!undo.length) return toast("There is nothing to undo.");
  last = undo.pop(); state = shape(JSON.parse(last)); write(); draw(); toast("Undone.");
}
addEventListener("pagehide", write);
document.addEventListener("visibilitychange", () => document.hidden && write());
addEventListener("beforeunload", e => { write(); if (!keeps && state.changes) e.preventDefault(); });
addEventListener("storage", e => {
  if (e.key !== KEY || !e.newValue || e.newValue === last) return;
  const r = L.backup(e.newValue, SPEC.key);
  if (r.data) { clearTimeout(timer); state = shape(r.data); last = wrote = e.newValue; undo = []; draw(); toast("Changed in another window. This page shows the newest version."); }
});

let toastTimer = 0;
function toast(words, withUndo) {
  const t = $("#toast"); t.replaceChildren(h("span", {}, words), withUndo ? button("Undo", goBack, "small") : ""); t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, withUndo ? 8000 : 5000);
}

// ---- values ----
const list = key => state.lists[key];
const listSpec = key => SPEC.lists.find(l => l.key === key);
const byId = (key, id) => list(key).find(r => r.id === id);
const money = v => v === undefined || v === null || v === "" ? "" : (v < 0 ? "-" : "") + state.set.sign + (Math.abs(v) / 100).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const plainMoney = v => v === undefined || v === null || v === "" ? "" : (v / 100).toFixed(2);
const nice = d => d ? day(d) : "";
const day = d => `${DAYS[L.day(d).getDay()]} ${L.day(d).getDate()} ${MONTHS[L.day(d).getMonth()]}${d.slice(0, 4) === today().slice(0, 4) ? "" : " " + d.slice(0, 4)}`;
const longDay = d => d ? L.day(d).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : "";
const SUMS = ["total", "hours", "earned", "yearly"], isNum = f => ["money", "number"].includes(f.type) || SUMS.includes(f.type);
function amountOf(f, row) {                                   // the number behind a field, also when it is worked out from others
  if (f.type === "total") return L.invoice(row).total;
  if (f.type === "hours") return L.worked(row.from, row.to, row.pause) || 0;
  if (f.type === "earned") return Math.round((L.worked(row.from, row.to, row.pause) || 0) * ((byId("clients", row.client) || {}).rate || 0) / 60);
  if (f.type === "yearly") return L.perYear(row.price, row.every);
  return row[f.k] || 0;
}
const amountText = (f, n) => f.type === "hours" ? L.hours(n) : f.type === "number" ? String(Math.round(n * 100) / 100) : money(n);
const fits = (rule, row) => !rule || [].concat(rule).every(o => o.v.includes(row[o.k]));
function shown(f, row) {
  const v = row[f.k];
  if (f.type === "money") return money(v);
  if (f.type === "date") return nice(v);
  if (f.type === "check") return v ? "yes" : "";
  if (f.type === "ref") { const other = byId(f.list, v); return other ? String(other[listSpec(f.list).name]) : ""; }
  if (SUMS.includes(f.type)) return f.type === "hours" && !row.to ? "running" : amountText(f, amountOf(f, row));
  if (f.type === "month") return v ? `${MONTHS[+v.slice(5) - 1]} ${v.slice(0, 4)}` : "";
  if (f.type === "lines") return (row[f.k] || []).map(x => x.what).filter(Boolean).join(", ");
  return v === undefined || v === null ? "" : String(v);
}
function sorter(f) {
  if (["money", "number"].includes(f.type)) return r => r[f.k] === "" || r[f.k] === undefined || r[f.k] === null ? -Infinity : Number(r[f.k]);
  if (SUMS.includes(f.type)) return r => amountOf(f, r);
  if (f.type === "month") return r => r[f.k] || "9999";
  if (f.type === "date") return r => r[f.k] || "9999";
  if (f.type === "choice") return r => f.options.indexOf(r[f.k]);
  return r => shown(f, r).toLowerCase();
}
const nameOf = (key, row) => shown(listSpec(key).fields.find(f => f.k === listSpec(key).name), row) || "(no name)";
const isDone = (spec, row) => spec.done ? (spec.done.is ? spec.done.is.includes(row[spec.done.k]) : !!row[spec.done.k]) : false;
const limit = key => (SPEC.limits || {})[key];

function full(key, more = 1) {
  const max = limit(key), own = list(key).filter(r => !r.example).length;
  if (max === undefined || own + more <= max) return false;
  const box = h("div", { class: "in" }, h("h2", {}, `The free edition holds ${max} ${max === 1 ? listSpec(key).one.toLowerCase() : listSpec(key).many.toLowerCase()}`),
    h("p", {}, "The full edition has no limit. Your entries come along: save a backup file here and open it there."),
    h("div", { class: "bar" }, button("Save a backup file", () => { close(); saveBackup(); }, "main"), button("Close", close)));
  open(box); return true;
}

// ---- the small window for one entry ----
const dialog = () => $("#window");
function open(content) { const d = dialog(); d.replaceChildren(content); if (!d.open) d.showModal(); const first = d.querySelector("input:not([type=hidden]),select,textarea,button"); if (first) first.focus(); }
function close() { const d = dialog(); if (d.open) d.close(); d.replaceChildren(); }

function field(f, row, inputs) {
  const id = "f-" + f.k; let input;
  const v = row[f.k];
  if (f.type === "long") input = h("textarea", { id, value: v ?? "" });
  else if (f.type === "check") input = h("input", { id, type: "checkbox", checked: !!v });
  else if (f.type === "choice") input = h("select", { id }, (f.empty ? [""] : []).concat(f.options).map(o => h("option", { value: o }, o || "–")));
  else if (f.type === "ref") input = h("select", { id }, h("option", { value: "" }, "–"), [...list(f.list)].sort((a, b) => nameOf(f.list, a).localeCompare(nameOf(f.list, b))).map(r => h("option", { value: r.id }, nameOf(f.list, r))));
  else if (f.type === "month") { const at = v || today().slice(0, 7), d = L.day(at + "-15"), some = Array.from({ length: 49 }, (_, i) => { const x = new Date(d.getFullYear(), d.getMonth() - 24 + i, 15, 12); return L.iso(x).slice(0, 7); }); input = h("select", { id }, some.map(x => h("option", { value: x }, shown(f, { [f.k]: x })))); input.value = at; }
  else if (f.type === "lines") input = lineEditor(id, v || [], f);
  else input = h("input", { id, type: f.type === "date" ? "date" : f.type === "time" ? "time" : "text", inputmode: ["money", "number"].includes(f.type) ? "decimal" : undefined, value: f.type === "money" ? plainMoney(v) : v ?? "", list: f.suggest ? "s-" + f.k : undefined, autocomplete: "off" });
  if (["choice", "ref"].includes(f.type)) input.value = v ?? (f.empty || f.type === "ref" ? "" : f.options[0]);
  inputs[f.k] = input;
  const words = f.suggest ? [...new Set(list(f.suggest).map(r => r[f.from || f.k]).filter(Boolean))].slice(0, 300) : [];
  return h("div", { class: f.wide || f.type === "long" || f.type === "lines" ? "wide" : "" }, h(f.type === "lines" ? "span" : "label", f.type === "lines" ? { class: "label" } : { for: id }, f.label), input,
    f.suggest ? h("datalist", { id: "s-" + f.k }, words.map(w => h("option", { value: w }))) : "", f.help ? h("small", { class: "muted" }, f.help) : "");
}
function lineEditor(id, lines, f) {
  const box = h("div", { id });
  const one = x => {
    const row = h("div", { class: "lines" }, h("input", { "aria-label": "What", placeholder: "What", value: x.what || "", list: "s-items" }), h("input", { "aria-label": "How many", placeholder: "How many", inputmode: "decimal", value: x.qty ?? 1 }), h("input", { "aria-label": "Price of one", placeholder: "Price of one", inputmode: "decimal", value: plainMoney(x.price) }),
      button("×", () => row.remove(), "small", { "aria-label": "Take this line away" }));
    row.firstChild.addEventListener("change", e => { const known = f.items && list(f.items).find(r => nameOf(f.items, r) === e.target.value); if (known && !row.children[2].value) row.children[2].value = plainMoney(known.price); });
    return row;
  };
  const rows = h("div", {}, (lines.length ? lines : [{}]).map(one));
  box.append(rows, f.items ? h("datalist", { id: "s-items" }, list(f.items).map(r => h("option", { value: nameOf(f.items, r) }))) : "", button("+ Line", () => { const r = one({}); rows.append(r); r.firstChild.focus(); }, "small"));
  box.read = () => {
    const out = [];
    for (const r of rows.children) {
      const [what, qty, price] = [...r.querySelectorAll("input")].map(i => i.value.trim());
      if (!what && !price) continue;
      const q = L.cents(qty || "1"), p = L.cents(price || "0");
      if (q === null || p === null) return { error: `Please check the numbers in the line "${what}".` };
      out.push({ what, qty: q / 100, price: p });
    }
    return { value: out };
  };
  return box;
}
function edit(key, row, more) {
  const spec = listSpec(key), fresh = !row;
  if (fresh && full(key)) return;
  const start = { ...Object.fromEntries(spec.fields.filter(f => f.start !== undefined).map(f => [f.k, f.start === "today" ? today() : typeof f.start === "string" && f.start.startsWith("today+") ? L.add(today(), +f.start.slice(6)) : f.start === "next" ? L.nextNumber(list(key).filter(r => key === "tables" || !r.example).map(r => r[f.k]), key === "tables" ? "Table 1" : today().slice(0, 4) + "-001") : f.start])), ...(row || {}), ...(more || {}) };
  const inputs = {}, problem = h("p", { class: "bad", role: "alert" });
  const form = h("form", { onsubmit: e => {
    e.preventDefault(); const out = {};
    for (const f of spec.fields) {
      if (SUMS.includes(f.type)) continue;
      const i = inputs[f.k]; let v;
      if (f.type === "check") v = i.checked;
      else if (f.type === "lines") { const r = i.read(); if (r.error) { problem.textContent = r.error; return; } v = r.value; }
      else v = i.value.trim();
      if (["money", "number"].includes(f.type) && v !== "") { const c = L.cents(v); if (c === null) { problem.textContent = `${f.label}: please write a number.`; i.focus(); return; } v = f.type === "money" ? c : c / 100; }
      if (f.need && (v === "" || (Array.isArray(v) && !v.length))) { problem.textContent = `Please fill in: ${f.label}.`; (i.focus ? i : i.querySelector("input")).focus(); return; }
      out[f.k] = v;
    }
    close();
    change(fresh ? `${spec.one} saved.` : "Changed.", s => { if (fresh) s.lists[key].push({ id: uid(), ...more, ...out }); else { const r = s.lists[key].find(r => r.id === row.id); Object.assign(r, out); delete r.example; } });
  } }, h("h2", {}, fresh ? "New: " + spec.one : spec.one), problem, h("div", { class: "fields" }, spec.fields.filter(f => !SUMS.includes(f.type)).map(f => field(f, start, inputs))),
    h("div", { class: "bar" }, h("button", { class: "main", type: "submit" }, "Save"), button("Cancel", close), !fresh && spec.copy ? button("Copy", () => { close(); const c = { ...row }; delete c.id; delete c.example; spec.fields.filter(f => f.start === "next").forEach(f => delete c[f.k]); edit(key, null, c); }) : "",
      !fresh ? button("Delete", () => remove(key, row), "danger") : ""));
  open(form);
}
function remove(key, row) {
  const used = SPEC.lists.flatMap(l => l.fields.filter(f => f.type === "ref" && f.list === key).flatMap(f => list(l.key).filter(r => r[f.k] === row.id))).length;
  if (used && !confirm(`${used} ${used === 1 ? "entry uses" : "entries use"} "${nameOf(key, row)}". They stay, but without this name. Delete it?`)) return;
  close(); change(`${listSpec(key).one} deleted.`, s => { s.lists[key] = s.lists[key].filter(r => r.id !== row.id); delete (s.ticks[key] || {})[row.id]; });
}

// ---- pages ----
const views = {}, memory = {};                             // memory: search words, open month and so on, for each page
const remember = (page, start) => memory[page.key] ??= { ...start };

views.table = page => {
  const spec = listSpec(page.list), m = remember(page, { words: "", pick: "", sort: spec.sort || spec.name, down: !!spec.down, show: CHUNK });
  const fields = spec.fields.filter(f => f.show), choice = spec.fields.find(f => f.k === spec.filter);
  const body = h("tbody"), count = h("p", { class: "muted", role: "status" }), more = h("div", { class: "bar noprint" }), foot = h("tfoot"), headRow = h("tr");
  const fill = () => {
    const f = spec.fields.find(f => f.k === m.sort) || fields[0], value = sorter(f), words = m.words.toLowerCase().split(/\s+/).filter(Boolean);
    let rows = list(page.list);
    if (m.pick) rows = rows.filter(r => (choice.type === "ref" ? r[choice.k] === m.pick : r[choice.k] === m.pick));
    if (words.length) rows = rows.filter(r => { const all = spec.fields.map(f => shown(f, r)).join(" ").toLowerCase(); return words.every(w => all.includes(w)); });
    rows = rows.map(r => [value(r), r]).sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0) * (m.down ? -1 : 1)).map(x => x[1]);
    headRow.replaceChildren(...fields.map(c => h("th", { "aria-sort": c.k === m.sort ? (m.down ? "descending" : "ascending") : undefined, class: isNum(c) ? "num" : "" }, button(c.label + (c.k === m.sort ? (m.down ? " ↓" : " ↑") : ""), () => { m.down = m.sort === c.k ? !m.down : false; m.sort = c.k; fill(); }))));
    body.replaceChildren(...rows.slice(0, m.show).map(r => h("tr", { class: "click", onclick: e => { if (!e.target.closest("button,input")) edit(page.list, r); } }, fields.map((c, i) => {
      const words = shown(c, r), late = c.type === "date" && c.due && r[c.k] && r[c.k] < today() && !isDone(spec, r);
      return h("td", { "data-label": c.label, class: (isNum(c) ? "num" : "") + (late ? " bad" : "") }, i === 0 ? button(words || "(open)", () => edit(page.list, r), "small") : c.type === "choice" && words ? h("span", { class: "tag" }, words) : words + (late ? " · late" : ""));
    }))));
    const sums = fields.filter(c => c.sum);
    foot.replaceChildren(sums.length && rows.length ? h("tr", { class: "sum" }, fields.map((c, i) => h("td", { "data-label": c.label, class: "num" }, c.sum ? amountText(c, rows.reduce((n, r) => n + amountOf(c, r), 0)) : i === 0 ? "Total" : ""))) : "");
    count.textContent = `${rows.length} ${rows.length === 1 ? spec.one.toLowerCase() : spec.many.toLowerCase()}` + (rows.length > m.show ? `, the first ${m.show} are shown` : "");
    more.replaceChildren(...(rows.length > m.show ? [button(`Show ${Math.min(CHUNK, rows.length - m.show)} more`, () => { m.show += CHUNK; fill(); }), button("Show all", () => { m.show = 1e9; fill(); })] : []));
  };
  const box = h("section", {}, h("div", { class: "bar" }, button(`+ ${spec.one}`, () => edit(page.list), "main", { "data-new": "" }), h("div", { class: "grow" }, h("input", { type: "search", placeholder: "Search", "aria-label": "Search", value: m.words, "data-search": "", oninput: e => { m.words = e.target.value; m.show = CHUNK; fill(); } })),
    choice ? h("select", { "aria-label": choice.label, onchange: e => { m.pick = e.target.value; m.show = CHUNK; fill(); } }, h("option", { value: "" }, choice.label + ": all"), choice.type === "ref" ? list(choice.list).map(r => h("option", { value: r.id, selected: r.id === m.pick }, nameOf(choice.list, r))) : choice.options.map(o => h("option", { value: o, selected: o === m.pick }, o))) : ""),
    count, h("div", { class: "scroll" }, h("table", { class: "cards" }, h("thead", {}, headRow), body, foot)), more);
  fill();
  return box;
};

views.board = page => {
  const spec = listSpec(page.list), f = spec.fields.find(f => f.k === page.by), m = remember(page, { words: "", show: {} });
  const board = h("div", { class: "board" });
  const move = (id, to) => change(`Moved to "${to}".`, s => { const r = s.lists[page.list].find(r => r.id === id); r[f.k] = to; if (page.stamp && page.stamp[to] && !r[page.stamp[to]]) r[page.stamp[to]] = today(); });
  const fill = () => {
    const words = m.words.toLowerCase(), all = list(page.list).filter(r => !words || spec.fields.map(f => shown(f, r)).join(" ").toLowerCase().includes(words));
    const key = page.date ? r => r[page.date] || "9999" : () => 0;
    board.replaceChildren(...f.options.map((name, at) => {
      const rows = all.filter(r => (r[f.k] || f.options[0]) === name).sort((a, b) => key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0), max = m.show[name] || 30;
      const col = h("section", { class: "col", "aria-label": name, ondragover: e => { e.preventDefault(); col.classList.add("over"); }, ondragleave: () => col.classList.remove("over"), ondrop: e => { e.preventDefault(); const id = e.dataTransfer.getData("text/plain"); const r = byId(page.list, id); if (r && r[f.k] !== name) move(id, name); else col.classList.remove("over"); } },
        h("h3", {}, `${name} (${rows.length})`), rows.slice(0, max).map(r => { const late = page.date && r[page.date] && r[page.date] < today() && !isDone(spec, r);
          return h("article", { class: "card", draggable: "true", ondragstart: e => e.dataTransfer.setData("text/plain", r.id) }, button(nameOf(page.list, r), () => edit(page.list, r), "title"), page.lines.map(k => shown(spec.fields.find(f => f.k === k), r)).filter(Boolean).map(t => h("div", { class: "muted" }, t)),
            page.date && r[page.date] ? h("div", { class: late ? "bad" : "" }, nice(r[page.date]) + (late ? " · late" : "")) : "",
            h("div", { class: "row noprint" }, at ? button("←", () => move(r.id, f.options[at - 1]), "small", { "aria-label": `Move to ${f.options[at - 1]}` }) : "", at < f.options.length - 1 ? button("→", () => move(r.id, f.options[at + 1]), "small", { "aria-label": `Move to ${f.options[at + 1]}` }) : "")); }),
        rows.length > max ? button(`${rows.length - max} more`, () => { m.show[name] = max + 100; fill(); }, "small") : "");
      return col;
    }));
  };
  fill();
  return h("section", {}, h("div", { class: "bar" }, button(`+ ${spec.one}`, () => edit(page.list), "main", { "data-new": "" }), h("div", { class: "grow" }, h("input", { type: "search", placeholder: "Search", "aria-label": "Search", "data-search": "", value: m.words, oninput: e => { m.words = e.target.value; fill(); } }))), board);
};

views.today = page => {
  const now = today(), end = L.add(now, page.days || 7), out = [];
  for (const rule of page.rules) {
    const spec = listSpec(rule.list), rows = list(rule.list).filter(r => r[rule.date] && r[rule.date] <= end && !isDone(spec, r) && fits(rule.only, r)).sort((a, b) => a[rule.date] < b[rule.date] ? -1 : 1);
    const part = (title, some, cls) => some.length ? h("div", { class: "box" }, h("h2", { class: cls }, title), some.slice(0, 40).map(r => h("div", { class: "card" }, button(nameOf(rule.list, r), () => edit(rule.list, r), "title"), h("div", { class: "muted" }, [nice(r[rule.date]), ...(rule.lines || []).map(k => shown(spec.fields.find(f => f.k === k), r))].filter(Boolean).join(" · ")), rule.roll ? h("div", { class: "row noprint" }, button(rule.roll, () => change("The next date is set.", s => { const x = s.lists[rule.list].find(x => x.id === r.id); x.keep = +(x.keepOf === x[rule.date] ? x.keep : x[rule.date].slice(8)); x[rule.date] = L.nextDate(x[rule.date], x.every, x.keep); x.keepOf = x[rule.date]; delete x.example; }), "small")) : "")), some.length > 40 ? h("p", { class: "muted" }, `and ${some.length - 40} more`) : "") : "";
    out.push(rule.soon ? "" : part(`${rule.title}: late`, rows.filter(r => r[rule.date] < now), "bad"), part(`${rule.title}: today`, rows.filter(r => r[rule.date] === now)), part(`${rule.title}: next ${page.days || 7} days`, rows.filter(r => r[rule.date] > now)));
  }
  const cards = (page.facts || []).map(f => { const spec = listSpec(f.list), rows = list(f.list).filter(r => fits(f.only, r) && (!f.month || (r[f.month] || "").slice(0, 7) === now.slice(0, 7)));
    return h("div", {}, h("span", { class: "muted" }, f.label), h("b", {}, f.sum ? (c => amountText(c, Math.round(rows.reduce((n, r) => n + amountOf(c, r), 0) / (f.per || 1))))(spec.fields.find(x => x.k === f.sum)) : String(rows.length)), spec ? "" : ""); });
  return h("section", {}, h("p", { class: "muted" }, day(now)), cards.length ? h("div", { class: "facts" }, cards) : "", out.some(Boolean) ? out : h("div", { class: "box" }, h("p", {}, page.calm || "Nothing is due in the next days.")),
    h("div", { class: "bar" }, (page.add || []).map((k, i) => button(`+ ${listSpec(k).one}`, () => edit(k), i ? "" : "main", i ? {} : { "data-new": "" }))));
};

views.months = page => {
  const now = today(), m = remember(page, { year: now.slice(0, 4) }), spec = listSpec(page.list), rows = list(page.list).filter(r => r[page.date] && fits(page.only, r));
  const years = [...new Set([now.slice(0, 4), ...rows.map(r => r[page.date].slice(0, 4))])].sort(), of = c => spec.fields.find(f => f.k === c.sum), value = (r, c) => c.sum === "count" ? 1 : c.less ? (r[c.sum] || 0) - (r[c.less] || 0) : amountOf(of(c), r);
  const table = MONTHS.map((name, i) => { const some = rows.filter(r => r[page.date].slice(0, 7) === m.year + "-" + String(i + 1).padStart(2, "0")); return [name, page.cols.map(c => some.reduce((n, r) => n + value(r, c), 0))]; });
  const top = Math.max(1, ...table.map(r => Math.abs(r[1][0]))), show = (c, v) => c.sum === "count" ? String(v) : amountText(of(c), v);
  const by = page.group && (() => { const f = spec.fields.find(f => f.k === page.group), map = new Map(); rows.filter(r => r[page.date].startsWith(m.year)).forEach(r => { const k = shown(f, r) || "(open)"; map.set(k, (map.get(k) || 0) + value(r, page.cols[0])); }); return [...map].sort((a, b) => b[1] - a[1]).slice(0, 20); })();
  return h("section", {}, h("div", { class: "bar" }, h("label", {}, "Year ", h("select", { onchange: e => { m.year = e.target.value; draw(); } }, years.map(y => h("option", { selected: y === m.year }, y))))),
    h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Month"), page.cols.map(c => h("th", { class: "num" }, c.label)), h("th", {}, h("span", { class: "sr" }, "Bar")))), h("tbody", {}, table.map(r => h("tr", {}, h("td", {}, r[0]), r[1].map((v, i) => h("td", { class: "num" }, v ? show(page.cols[i], v) : "")), h("td", {}, h("div", { class: "meter", "aria-hidden": "true" }, h("i", { style: `width:${Math.max(0, r[1][0]) / top * 100}%` }))))), h("tr", { class: "sum" }, h("td", {}, "Year"), page.cols.map((c, i) => h("td", { class: "num" }, show(c, table.reduce((n, r) => n + r[1][i], 0)))), h("td", {}))))),
    by && by.length ? h("div", { class: "box", style: "margin-top:1rem" }, h("h2", {}, page.groupTitle), h("table", {}, h("tbody", {}, by.map(([k, v]) => h("tr", {}, h("td", {}, k), h("td", { class: "num" }, show(page.cols[0], v))))))) : "");
};

views.week = page => {
  const now = today(), first = state.set.week, m = remember(page, { from: L.monday(now, first) }), spec = listSpec(page.list), days = Array.from({ length: 7 }, (_, i) => L.add(m.from, i));
  const put = (id, d) => change(d ? `Moved to ${day(d)}.` : "Moved to no day.", s => { s.lists[page.list].find(r => r.id === id)[page.date] = d; });
  const col = (d, title) => {
    const rows = list(page.list).filter(r => (r[page.date] || "") === d && (d || !isDone(spec, r))), quick = h("input", { placeholder: "+ " + spec.one, "aria-label": `New for ${title}`, "data-key": "q" + d });
    const el = h("section", { class: "col" + (d === now ? " today" : ""), "aria-label": title, ondragover: e => { e.preventDefault(); el.classList.add("over"); }, ondragleave: () => el.classList.remove("over"), ondrop: e => { e.preventDefault(); const r = byId(page.list, e.dataTransfer.getData("text/plain")); if (r && (r[page.date] || "") !== d) put(r.id, d); else el.classList.remove("over"); } },
      h("h3", {}, title), rows.slice(0, 60).map(r => h("article", { class: "card", draggable: "true", ondragstart: e => e.dataTransfer.setData("text/plain", r.id) }, h("div", { class: "row", style: "margin:0;flex-wrap:nowrap" }, spec.done && !spec.done.is ? h("input", { type: "checkbox", checked: !!r[spec.done.k], "aria-label": "Done: " + nameOf(page.list, r), onchange: () => change("Changed.", s => { const x = s.lists[page.list].find(x => x.id === r.id); x[spec.done.k] = !x[spec.done.k]; }, true) }) : "", button(nameOf(page.list, r), () => edit(page.list, r), "title" + (isDone(spec, r) ? " done" : ""))),
        (page.lines || []).map(k => shown(spec.fields.find(f => f.k === k), r)).filter(Boolean).map(t => h("div", { class: "muted" }, t)),
        h("div", { class: "row noprint" }, d ? [button("←", () => put(r.id, L.add(d, -1)), "small", { "aria-label": "One day earlier" }), button("→", () => put(r.id, L.add(d, 1)), "small", { "aria-label": "One day later" })] : button("Today", () => put(r.id, now), "small")))),
      h("form", { class: "noprint", onsubmit: e => { e.preventDefault(); const t = quick.value.trim(); if (!t || full(page.list)) return; focusNext = "q" + d; change("Saved.", s => s.lists[page.list].push({ id: uid(), [spec.name]: t, [page.date]: d }), true); } }, quick));
    return el;
  };
  return h("section", {}, h("div", { class: "bar" }, button("← Week", () => { m.from = L.add(m.from, -7); draw(); }), button("This week", () => { m.from = L.monday(today(), state.set.week); draw(); }), button("Week →", () => { m.from = L.add(m.from, 7); draw(); }), h("b", {}, `${day(days[0])} to ${day(days[6])}`)),
    h("div", { class: "week" }, days.map(d => col(d, day(d))), col("", "No day yet")));
};

const few = (marks, n) => marks.filter(n).map(x => `${x} ${n(x)}`).join(" · ");
views.grid = page => {
  const now = today(), m = remember(page, { month: now.slice(0, 7) }), pick = page.pick && listSpec(page.list).fields.find(f => f.k === page.pick), rows = list(page.list).filter(r => !pick || !m.pick || r[pick.k] === m.pick).sort((a, b) => page.pick ? nameOf(page.list, a).localeCompare(nameOf(page.list, b)) : 0), marks = page.marks || ["✓"], count = new Date(+m.month.slice(0, 4), +m.month.slice(5), 0).getDate(), days = Array.from({ length: count }, (_, i) => m.month + "-" + String(i + 1).padStart(2, "0"));
  const step = n => { const d = L.day(m.month + "-15"); d.setMonth(d.getMonth() + n); m.month = L.iso(d).slice(0, 7); draw(); };
  const tick = (id, d) => { focusNext = id + d; change("Changed.", s => { const t = (s.ticks[page.list] ??= {})[id] ??= {}, next = marks[marks.indexOf(t[d]) + 1]; if (next) t[d] = next; else delete t[d]; }, true); };
  return h("section", {}, h("div", { class: "bar" }, button("← Month", () => step(-1)), h("b", {}, `${MONTHS[+m.month.slice(5) - 1]} ${m.month.slice(0, 4)}`), button("Month →", () => step(1)), button(`+ ${listSpec(page.list).one}`, () => edit(page.list), "main", { "data-new": "" }),
      pick ? h("select", { "aria-label": pick.label, onchange: e => { m.pick = e.target.value; draw(); } }, h("option", { value: "" }, pick.label + ": all"), list(pick.list).map(r => h("option", { value: r.id, selected: r.id === m.pick }, nameOf(pick.list, r)))) : "",
      page.all && rows.length && m.month === now.slice(0, 7) ? button(page.all, () => change("Today is filled in. Change the ones who are not here.", s => { const t = s.ticks[page.list] ??= {}; rows.forEach(r => { (t[r.id] ??= {})[now] ??= marks[0]; }); })) : ""),
    page.legend ? h("p", { class: "muted" }, page.legend) : "",
    rows.length ? h("div", { class: "scroll" }, h("table", { class: "grid" }, h("thead", {}, h("tr", {}, h("th", {}, listSpec(page.list).one), h("th", {}, "Month"), page.streak ? h("th", {}, "In a row") : "", page.year ? h("th", {}, "Year") : "", days.map(d => h("th", { class: d === now ? "now" : "" }, DAYS[L.day(d).getDay()][0], h("br"), String(+d.slice(8)))))),
      h("tbody", {}, rows.map(r => { const t = (state.ticks[page.list] || {})[r.id] || {}; return h("tr", {}, h("td", {}, button(nameOf(page.list, r), () => edit(page.list, r), "title small", { style: "width:auto;justify-content:flex-start;background:none;color:inherit" })), h("td", { class: "nb" }, marks.length > 1 ? few(marks, x => days.filter(d => t[d] === x).length) : `${days.filter(d => t[d]).length}${r.goal ? " of " + r.goal * Math.round(count / 7) : ""}`), page.streak ? h("td", {}, String(L.streak(t, now))) : "", page.year ? h("td", { class: "nb" }, few(marks.slice(1), x => Object.keys(t).filter(d => d.startsWith(m.month.slice(0, 4)) && t[d] === x).length)) : "", days.map(d => h("td", { class: d === now ? "now" : "" }, button(t[d] || "", () => tick(r.id, d), "", { "aria-pressed": t[d] ? "true" : "false", "data-m": String(marks.indexOf(t[d])), "aria-label": `${nameOf(page.list, r)}, ${day(d)}${t[d] ? ": " + t[d] : ""}`, "data-key": r.id + d })))); })))) : h("div", { class: "box" }, h("p", {}, page.empty || "Nothing here yet.")));
};

// ---- a list to tick in the shop: grouped, and things you often need come back with one press ----
views.check = page => {
  const spec = listSpec(page.list), by = spec.fields.find(f => f.k === page.by), m = remember(page, { shop: "" }), shop = spec.fields.find(f => f.k === page.pick), all = list(page.list);
  const on = all.filter(r => r.on && (!m.shop || r[shop.k] === m.shop)), groups = by.options.map(o => [o, on.filter(r => (r[by.k] || by.options[by.options.length - 1]) === o)]).filter(g => g[1].length);
  const quick = h("input", { placeholder: "Write and press Enter: milk, 2 l", "aria-label": "New on the list", "data-key": "quick", "data-search": "", list: "s-known", autocomplete: "off" }), shops = [...new Set(all.map(r => r[shop.k]).filter(Boolean))].sort();
  const add = e => { e.preventDefault(); const [name, ...rest] = quick.value.split(","), t = name.trim(), much = rest.join(",").trim(); if (!t) return; const old = all.find(r => nameOf(page.list, r).toLowerCase() === t.toLowerCase()); if (!old && full(page.list)) return; focusNext = "quick";
    change("On the list.", s => { if (old) { const x = s.lists[page.list].find(x => x.id === old.id); x.on = true; x.got = false; if (much) x.much = much; } else s.lists[page.list].push({ id: uid(), [spec.name]: t, much, [by.k]: by.options[by.options.length - 1], [shop.k]: m.shop, on: true, got: false }); }, true); };
  const usual = all.filter(r => !r.on && r.often), got = on.filter(r => r.got);
  return h("section", {}, h("form", { class: "bar noprint", onsubmit: add }, h("div", { class: "grow" }, quick, h("datalist", { id: "s-known" }, all.map(r => h("option", { value: nameOf(page.list, r) })))), h("button", { class: "main", type: "submit" }, "Put on the list"),
      shops.length > 1 ? h("select", { "aria-label": "Shop", onchange: e => { m.shop = e.target.value; draw(); } }, h("option", { value: "" }, "All shops"), shops.map(x => h("option", { value: x, selected: x === m.shop }, x))) : "", got.length ? button(`Take ${got.length} ticked away`, () => change("Bought things are off the list. The app remembers them.", s => s.lists[page.list].forEach(r => { if (r.on && r.got && (!m.shop || r[shop.k] === m.shop)) { r.on = r.got = false; r.last = today(); } }))) : ""),
    h("p", { class: "muted", role: "status" }, on.length ? `${on.length - got.length} of ${on.length} still to get` : "The list is empty."),
    h("div", { class: "aisles" }, groups.map(([name, rows]) => h("div", { class: "box" }, h("h2", {}, name), rows.map(r => h("div", { class: "row pick" }, h("label", { class: r.got ? "done" : "" }, h("input", { type: "checkbox", checked: !!r.got, "data-key": "g" + r.id, onchange: () => change("Changed.", s => { const x = s.lists[page.list].find(x => x.id === r.id); x.got = !x.got; }, true) }), " ", nameOf(page.list, r), r.much ? h("span", { class: "muted" }, " · " + r.much) : ""), button("…", () => edit(page.list, r), "small noprint", { "aria-label": "Change " + nameOf(page.list, r) })))))),
    usual.length ? h("div", { class: "box noprint" }, h("h2", {}, "Often needed"), h("div", { class: "bar", style: "margin:0" }, usual.map(r => button("+ " + nameOf(page.list, r), () => change("On the list.", s => { const x = s.lists[page.list].find(x => x.id === r.id); x.on = true; x.got = false; }, true), "small")))) : "");
};

// ---- the same rows, put together by one field, with sums: made for printing ----
views.groups = page => {
  const spec = listSpec(page.list), m = remember(page, { by: page.by[0] }), f = spec.fields.find(x => x.k === m.by), cols = page.cols.map(k => spec.fields.find(x => x.k === k)), rows = list(page.list).filter(r => fits(page.only, r)), map = new Map(), sums = cols.filter(c => c.sum);
  (f.type === "ref" ? [...list(f.list)].sort((a, b) => nameOf(f.list, a).localeCompare(nameOf(f.list, b), undefined, { numeric: true })).map(r => nameOf(f.list, r)) : f.options || []).forEach(k => map.set(k, []));
  rows.forEach(r => { const k = shown(f, r) || page.none || "Without a group"; map.set(k, [...(map.get(k) || []), r]); });
  const line = (name, some, cls) => h("tr", { class: cls || "sum" }, cols.map((c, i) => h("td", { class: isNum(c) ? "num" : "" }, c.sum ? amountText(c, some.reduce((n, r) => n + amountOf(c, r), 0)) : i === 0 ? name : "")));
  return h("section", {}, h("div", { class: "bar noprint" }, page.by.length > 1 ? h("label", {}, "Put together by ", h("select", { onchange: e => { m.by = e.target.value; draw(); } }, page.by.map(k => h("option", { value: k, selected: k === m.by }, spec.fields.find(x => x.k === k).label)))) : "", button("Print or save as PDF", () => print(), "main")),
    [...map].filter(([, some]) => some.length).map(([name, some]) => h("div", { class: "box keep" }, h("h2", {}, name, " ", h("small", { class: "muted" }, `${some.length} ${some.length === 1 ? spec.one.toLowerCase() : spec.many.toLowerCase()}`)), h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, cols.map(c => h("th", { class: isNum(c) ? "num" : "" }, c.label)))),
      h("tbody", {}, some.sort((a, b) => nameOf(page.list, a).localeCompare(nameOf(page.list, b))).map(r => h("tr", {}, cols.map((c, i) => h("td", { class: isNum(c) ? "num" : "" }, i ? shown(c, r) : button(shown(c, r) || "(open)", () => edit(page.list, r), "small"))))), sums.length ? line("Together", some) : ""))))),
    rows.length ? sums.length ? h("div", { class: "facts" }, sums.map(c => h("div", {}, h("span", { class: "muted" }, "All: " + c.label), h("b", {}, amountText(c, rows.reduce((n, r) => n + amountOf(c, r), 0)))))) : "" : h("div", { class: "box" }, h("p", {}, "Nothing here yet."), button(`+ ${spec.one}`, () => edit(page.list), "main", { "data-new": "" })));
};

// ---- guests at tables ----
views.seats = page => {
  const guests = list("guests").filter(g => g.answer !== "No"), tables = [...list("tables")].sort((a, b) => nameOf("tables", a).localeCompare(nameOf("tables", b), undefined, { numeric: true })), m = remember(page, { words: "" });
  const put = (id, table) => change(table ? `Sits at ${nameOf("tables", byId("tables", table))}.` : "Has no seat now.", s => { s.lists.guests.find(g => g.id === id).table = table; });
  const col = (id, title, seats, note) => {
    const some = guests.filter(g => (byId("tables", g.table) ? g.table : "") === id).sort((a, b) => (a.group || "").localeCompare(b.group || "") || nameOf("guests", a).localeCompare(nameOf("guests", b))), need = some.reduce((n, g) => n + (Number(g.people) || 1), 0), over = id && need > seats;
    const found = some.filter(g => !m.words || nameOf("guests", g).toLowerCase().includes(m.words.toLowerCase()));
    const el = h("section", { class: "col", "aria-label": title, ondragover: e => { e.preventDefault(); el.classList.add("over"); }, ondragleave: () => el.classList.remove("over"), ondrop: e => { e.preventDefault(); const g = byId("guests", e.dataTransfer.getData("text/plain")); if (g && (g.table || "") !== id) put(g.id, id); else el.classList.remove("over"); } },
      h("h3", {}, id ? button(title, () => edit("tables", byId("tables", id)), "title") : title), h("p", { class: over ? "bad" : "muted", style: "margin:.2rem 0" }, id ? (over ? `${need - seats} too many: ${need} for ${seats} seats` : `${need} of ${seats} seats` + (need < seats ? `, ${seats - need} free` : ", full")) : `${need} without a seat`), note ? h("p", { class: "muted", style: "margin:.2rem 0" }, note) : "",
      found.map(g => h("article", { class: "card", draggable: "true", ondragstart: e => e.dataTransfer.setData("text/plain", g.id) }, button(nameOf("guests", g) + (Number(g.people) > 1 ? ` (${g.people})` : ""), () => edit("guests", g), "title"), [g.group, g.eats, g.answer === "Open" ? "no answer yet" : ""].filter(Boolean).map(t => h("div", { class: "muted" }, t)),
        h("select", { class: "small noprint", "aria-label": "Table for " + nameOf("guests", g), "data-key": "t" + g.id, onchange: e => put(g.id, e.target.value) }, h("option", { value: "" }, "No seat yet"), tables.map(t => h("option", { value: t.id, selected: t.id === id }, nameOf("tables", t)))))));
    return el;
  };
  const people = guests.reduce((n, g) => n + (Number(g.people) || 1), 0), seats = tables.reduce((n, t) => n + (Number(t.seats) || 0), 0);
  return h("section", {}, h("div", { class: "bar noprint" }, button("+ Guest", () => edit("guests"), "main", { "data-new": "" }), button("+ Table", () => edit("tables")), h("div", { class: "grow" }, h("input", { type: "search", placeholder: "Search a guest", "aria-label": "Search a guest", "data-search": "", "data-key": "find", value: m.words, onchange: e => { m.words = e.target.value; draw(); } }))),
    h("div", { class: "facts" }, h("div", {}, h("span", { class: "muted" }, "People to seat"), h("b", {}, String(people))), h("div", {}, h("span", { class: "muted" }, "Seats"), h("b", { class: seats < people ? "bad" : "" }, String(seats))), h("div", {}, h("span", { class: "muted" }, "No answer yet"), h("b", {}, String(guests.filter(g => g.answer === "Open").length)))),
    h("div", { class: "board" }, col("", "No seat yet", 0), tables.map(t => col(t.id, nameOf("tables", t), Number(t.seats) || 0, t.note))));
};

// ---- a clock and one week of work ----
views.clock = page => {
  const now = today(), first = state.set.week, m = remember(page, { from: L.monday(now, first) }), rows = list("work"), open = rows.find(r => r.from && !r.to), hhmm = () => new Date().toTimeString().slice(0, 5), days = Array.from({ length: 7 }, (_, i) => L.add(m.from, i));
  const last = rows[rows.length - 1] || {}, who = h("select", { "aria-label": "Client" }, h("option", { value: "" }, "No client"), list("clients").map(c => h("option", { value: c.id, selected: c.id === last.client }, nameOf("clients", c)))), what = h("input", { placeholder: "What are you doing?", "aria-label": "What are you doing?", list: "s-what" }), hrs = { type: "hours" };
  const sum = some => some.reduce((n, r) => n + (r.to ? amountOf(hrs, r) : 0), 0), week = rows.filter(r => r.date >= days[0] && r.date <= days[6]);
  return h("section", {}, h("div", { class: "box noprint" }, open ? h("div", { class: "bar", style: "margin:0" }, h("b", {}, `Running since ${open.from}`), h("span", { class: "grow" }, [open.date === now ? "" : nice(open.date), open.what, shown({ k: "client", type: "ref", list: "clients" }, open)].filter(Boolean).join(" · ")), button("Stop", () => { change("Saved. You can add a break or a note.", s => { const x = s.lists.work.find(r => r.id === open.id); x.to = hhmm(); }); edit("work", byId("work", open.id)); }, "main", { "data-new": "" }))
      : h("form", { class: "bar", style: "margin:0", onsubmit: e => { e.preventDefault(); if (full("work")) return; change("The clock runs. You can close this page; it goes on.", s => s.lists.work.push({ id: uid(), date: now, from: hhmm(), to: "", pause: "", client: who.value, what: what.value.trim() })); } }, h("button", { class: "main", type: "submit" }, "Start"), h("div", { class: "grow" }, what, h("datalist", { id: "s-what" }, [...new Set(rows.map(r => r.what).filter(Boolean))].slice(0, 200).map(w => h("option", { value: w })))), who, button("+ Earlier work", () => edit("work"), "", { "data-new": "" }))),
    h("div", { class: "bar" }, button("← Week", () => { m.from = L.add(m.from, -7); draw(); }), button("This week", () => { m.from = L.monday(today(), state.set.week); draw(); }), button("Week →", () => { m.from = L.add(m.from, 7); draw(); }), h("b", {}, `${day(days[0])} to ${day(days[6])}`)),
    h("div", { class: "facts" }, h("div", {}, h("span", { class: "muted" }, "This week"), h("b", {}, L.hours(sum(week)))), state.set.goal ? h("div", {}, h("span", { class: "muted" }, `Goal ${state.set.goal}:00`), h("b", { class: sum(week) >= state.set.goal * 60 ? "good" : "" }, sum(week) >= state.set.goal * 60 ? "+" + L.hours(sum(week) - state.set.goal * 60) : L.hours(state.set.goal * 60 - sum(week)) + " to go")) : "", h("div", {}, h("span", { class: "muted" }, "Earned"), h("b", {}, money(week.reduce((n, r) => n + (r.to ? amountOf({ type: "earned" }, r) : 0), 0))))),
    h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["Day", "From, to", "Client", "What"].map(x => h("th", {}, x)), h("th", { class: "num" }, "Hours"))), h("tbody", {}, days.flatMap(d => { const some = week.filter(r => r.date === d).sort((a, b) => a.from < b.from ? -1 : 1); return [...some.map((r, i) => h("tr", {}, h("td", {}, i ? "" : day(d)), h("td", {}, button(`${r.from} to ${r.to || "…"}`, () => edit("work", r), "small"), r.pause ? h("span", { class: "muted" }, ` break ${r.pause} min`) : ""), h("td", {}, shown({ k: "client", type: "ref", list: "clients" }, r)), h("td", {}, r.what || ""), h("td", { class: "num" }, r.to ? L.hours(amountOf(hrs, r)) : "running"))), some.length !== 1 ? h("tr", { class: some.length ? "sum" : "" }, h("td", {}, some.length ? "" : day(d)), h("td", {}, some.length ? "Together" : "–"), h("td", {}), h("td", {}), h("td", { class: "num" }, some.length ? L.hours(sum(some)) : "")) : ""]; })))),
    h("p", { class: "noprint" }, h("label", {}, "Hours I want to work in a week ", h("input", { style: "width:5rem", inputmode: "numeric", value: state.set.goal || "", "data-key": "goal", onchange: e => { const v = Math.min(120, Math.max(0, Math.round(Number(e.target.value)) || 0)); change("Changed.", s => { s.set.goal = v; }, true); } }))));
};

// ---- rent: one row for each home, one box for each month ----
views.rent = page => {
  const now = today(), m = remember(page, { year: now.slice(0, 4) }), homes = list("homes"), pays = list("pays").filter(p => p.kind === "Rent"), years = [...new Set([now.slice(0, 4), ...[...pays.map(p => p.month), ...homes.map(h => h.start)].map(x => (x || "").slice(0, 4)).filter(Boolean)])].sort();
  const cell = (r, i) => { const k = m.year + "-" + String(i + 1).padStart(2, "0"), paid = pays.filter(p => p.home === r.id && p.month === k).reduce((n, p) => n + (p.amount || 0), 0), rent = (r.rent2 && r.from2 && r.from2.slice(0, 7) <= k ? r.rent2 : r.rent) || 0, live = (!r.start || r.start.slice(0, 7) <= k) && (!r.end || r.end.slice(0, 7) >= k), due = k + "-" + String(Math.min(28, Math.max(1, Number(r.day) || 1))).padStart(2, "0");
    return { k, paid, rent, live, state: !live && !paid ? "" : paid >= rent && rent ? "paid" : paid ? "part" : due < now ? "late" : "open", left: live ? Math.max(0, rent - paid) : 0, due }; };
  const all = homes.map(r => ({ r, cells: MONTHS.map((_, i) => cell(r, i)) })), late = all.flatMap(x => x.cells.filter(c => c.left && c.due < now)).reduce((n, c) => n + c.left, 0), got = all.flatMap(x => x.cells).reduce((n, c) => n + c.paid, 0);
  const NAMES = { paid: "paid", part: "part", late: "late", open: "open", "": "" };
  return h("section", {}, h("div", { class: "bar" }, h("label", {}, "Year ", h("select", { onchange: e => { m.year = e.target.value; draw(); } }, years.map(y => h("option", { selected: y === m.year }, y)))), button("+ Payment", () => edit("pays"), "main", { "data-new": "" }), button("+ Home", () => edit("homes"))),
    h("div", { class: "facts" }, h("div", {}, h("span", { class: "muted" }, "Rent paid for " + m.year), h("b", {}, money(got) || "0")), h("div", {}, h("span", { class: "muted" }, "Open and late in " + m.year), h("b", { class: late ? "bad" : "good" }, money(late)))),
    homes.length ? h("div", { class: "scroll" }, h("table", { class: "rent" }, h("thead", {}, h("tr", {}, h("th", {}, "Home"), h("th", { class: "num" }, "Rent"), MONTHS.map(x => h("th", {}, x)), h("th", { class: "num" }, "Paid"))), h("tbody", {}, all.map(({ r, cells }) => h("tr", {}, h("td", {}, button(nameOf("homes", r), () => edit("homes", r), "small"), h("div", { class: "muted" }, r.who || "")), h("td", { class: "num" }, money(r.rent)),
      cells.map((c, i) => h("td", { class: c.state + (c.left && c.due < now ? " over" : "") }, c.live || c.paid ? button(NAMES[c.state], () => c.left ? edit("pays", null, { home: r.id, month: c.k, amount: c.left, kind: "Rent" }) : go("pays"), "small", { "aria-label": `${nameOf("homes", r)}, ${MONTHS[i]}: ${NAMES[c.state]}${c.left ? ", " + money(c.left) + " open" : ""}` }) : "")), h("td", { class: "num" }, money(cells.reduce((n, c) => n + c.paid, 0)))))))) : h("div", { class: "box" }, h("p", {}, "Begin with a home: its name, who lives there, the rent and the day it is due.")),
    h("p", { class: "muted" }, "Press a box to write a payment. The rest of the month is filled in for you."));
};

// ---- invoice and quote on paper ----
views.paper = page => {
  const docs = [...list(page.list)].reverse(), m = remember(page, { id: "" }), doc = byId(page.list, m.id) || docs[0], set = state.set;
  if (!doc) return h("section", {}, h("div", { class: "box" }, h("p", {}, "Write the first one; it is shown here as a page to print."), button(`+ ${listSpec(page.list).one}`, () => edit(page.list), "main", { "data-new": "" })));
  const sum = L.invoice(doc), client = byId("clients", doc.client) || {}, quote = doc.kind === "Quote", line = (a, b, cls) => h("tr", { class: cls }, h("td", {}, a), h("td", { class: "num" }, b));
  return h("section", {}, h("div", { class: "bar" }, h("select", { "aria-label": "Which one", class: "grow", onchange: e => { m.id = e.target.value; draw(); } }, docs.map(d => h("option", { value: d.id, selected: d === doc }, `${d.kind} ${d.number} · ${nameOf(page.list, d) === d.number ? shown(listSpec(page.list).fields.find(f => f.k === "client"), d) : nameOf(page.list, d)}`))), button("Print or save as PDF", () => print(), "main"), button("Change", () => edit(page.list, doc)),
      quote ? button("Make an invoice from it", () => { if (full(page.list)) return; const id = uid(); m.id = id; change("Invoice made.", s => { const old = s.lists[page.list].find(r => r.id === doc.id); old.status = "Accepted"; const copy = { ...doc, id, kind: "Invoice", status: "Draft", date: today(), due: L.add(today(), 14), number: L.nextNumber(s.lists[page.list].filter(r => r.kind === "Invoice" && !r.example).map(r => r.number), today().slice(0, 4) + "-001") }; delete copy.example; s.lists[page.list].push(copy); }); }) : "", button("My details", () => mine())),
    h("article", { class: "paper" }, h("div", { class: "two" }, h("div", {}, set.logo ? h("img", { src: set.logo, alt: "Logo" }) : "", h("h2", {}, set.name || "Your name (button: My details)"), h("p", { class: "pre muted" }, set.address || "")), h("div", {}, h("h2", { style: "font-size:1.7rem" }, doc.kind), h("p", { class: "pre" }, `No. ${doc.number}\nDate: ${longDay(doc.date)}${doc.due ? `\n${quote ? "Valid until" : "Please pay by"}: ${longDay(doc.due)}` : ""}`))),
      h("p", { class: "pre" }, h("b", {}, client.name || "Client"), "\n" + (client.address || "")), doc.intro ? h("p", { class: "pre" }, doc.intro) : "",
      h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "What"), h("th", { class: "num" }, "How many"), h("th", { class: "num" }, "Price of one"), h("th", { class: "num" }, "Sum"))), h("tbody", {}, (doc.lines || []).map((l, i) => h("tr", {}, h("td", {}, l.what), h("td", { class: "num" }, String(l.qty)), h("td", { class: "num" }, money(l.price)), h("td", { class: "num" }, money(sum.lines[i])))))),
      h("table", { class: "sums", style: "margin-top:1rem" }, h("tbody", {}, doc.off || doc.tax ? line("Sum", money(sum.sum)) : "", doc.off ? line(`Less ${doc.off} %`, money(-sum.off)) : "", doc.tax ? line(`${set.taxName || "Tax"} ${doc.tax} %`, money(sum.tax)) : "", line("Total", money(sum.total), "sum"))),
      doc.note ? h("p", { class: "pre" }, doc.note) : "", !quote && set.pay ? h("p", { class: "pre" }, set.pay) : ""));
};
function mine() {
  const set = state.set, get = {}, f = (k, label, long, help) => h("div", { class: "wide" }, h("label", { for: "m-" + k }, label), get[k] = h(long ? "textarea" : "input", { id: "m-" + k, value: set[k] || "" }), help ? h("small", { class: "muted" }, help) : "");
  let logo = set.logo || "";
  const words = h("p", { role: "status" }, logo ? "A logo is saved." : "");
  open(h("form", { onsubmit: e => { e.preventDefault(); close(); change("Your details are saved.", s => { for (const k in get) s.set[k] = get[k].value.trim(); s.set.logo = logo; }); } }, h("h2", {}, "My details"), h("p", { class: "muted" }, "They stand at the top of every quote and invoice. They stay in this browser."),
    h("div", { class: "fields" }, f("name", "Your name or shop"), f("address", "Address, phone, e-mail", true), f("pay", "How you want to be paid", true, "Stands at the foot of every invoice. This whole text is stored in the backup file too."), f("taxName", "Name of the tax line", false, "Only the word. Ask your tax office or adviser which percent and which words you need."),
      h("div", { class: "wide" }, h("label", { class: "file" }, "Choose a logo", h("input", { type: "file", accept: "image/png,image/jpeg", class: "sr", onchange: async e => { const file = e.target.files[0]; if (!file) return; logo = await shrink(file); words.textContent = logo ? "The logo is ready." : "This picture could not be read."; } })), " ", button("No logo", () => { logo = ""; words.textContent = "No logo."; }), words)),
    h("div", { class: "bar" }, h("button", { class: "main", type: "submit" }, "Save"), button("Cancel", close))));
}
function shrink(file) {
  return new Promise(done => { const img = new Image(), url = URL.createObjectURL(file); img.onerror = () => { URL.revokeObjectURL(url); done(""); }; img.onload = () => { const k = Math.min(1, 480 / img.width, 200 / img.height), c = document.createElement("canvas"); c.width = Math.max(1, img.width * k); c.height = Math.max(1, img.height * k); c.getContext("2d").drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url); done(c.toDataURL("image/png")); }; img.src = url; });
}

// ---- budget: plan and real numbers of one month, and the whole year ----
views.budget = page => {
  const now = today(), m = remember(page, { month: now.slice(0, 7) }), months = [...new Set([now.slice(0, 7), m.month, ...list("moves").map(r => (r.date || "").slice(0, 7)).filter(Boolean)])].sort(), here = list("moves").filter(r => (r.date || "").slice(0, 7) === m.month);
  const real = id => here.filter(r => r.group === id).reduce((n, r) => n + r.amount, 0), groups = list("groups"), kind = k => groups.filter(g => g.kind === k), loose = here.filter(r => !byId("groups", r.group));
  const plan = kinds => kinds.flatMap(kind).reduce((n, g) => n + (g.plan || 0), 0), done = kinds => kinds.flatMap(kind).reduce((n, g) => n + real(g.id), 0), OUT = ["Fixed bills", "Changing costs", "Saving"];
  const part = name => { const some = kind(name), income = name === "Income"; return some.length ? h("div", { class: "box" }, h("h2", {}, name), h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Group"), h("th", { class: "num" }, "Plan"), h("th", { class: "num" }, "So far"), h("th", { class: "num" }, income ? "Still to come" : "Left"), h("th", {}, h("span", { class: "sr" }, "Bar")))), h("tbody", {}, some.map(g => { const v = income ? real(g.id) : -real(g.id), left = (g.plan || 0) - v; return h("tr", {}, h("td", {}, button(g.name, () => edit("groups", g), "small")), h("td", { class: "num" }, money(g.plan || 0)), h("td", { class: "num" }, money(v)), h("td", { class: "num" + (left < 0 && !income ? " bad" : "") }, money(left)), h("td", {}, h("div", { class: "meter" + (left < 0 && !income ? " over" : ""), "aria-hidden": "true" }, h("i", { style: `width:${Math.min(100, Math.max(0, v) / Math.max(1, g.plan || v || 1) * 100)}%` })))); }))))) : ""; };
  return h("section", {}, h("div", { class: "bar" }, h("select", { "aria-label": "Month", onchange: e => { m.month = e.target.value; draw(); } }, months.map(x => h("option", { value: x, selected: x === m.month }, `${MONTHS[+x.slice(5) - 1]} ${x.slice(0, 4)}`))), button("+ Line", () => edit("moves", null, m.month === now.slice(0, 7) ? {} : { date: m.month + "-01" }), "main", { "data-new": "" }), button("+ Group", () => edit("groups")), button("Open a bank file", () => bankFile())),
    h("div", { class: "facts" }, h("div", {}, h("span", { class: "muted" }, "Came in"), h("b", {}, money(done(["Income"])))), h("div", {}, h("span", { class: "muted" }, "Went out"), h("b", {}, money(-done(OUT)))), h("div", {}, h("span", { class: "muted" }, "Difference"), h("b", { class: done(["Income"]) + done(OUT) < 0 ? "bad" : "good" }, money(done(["Income"]) + done(OUT)))), h("div", {}, h("span", { class: "muted" }, "Plan: income less all groups"), h("b", {}, money(plan(["Income"]) - plan(OUT))))),
    loose.length ? h("div", { class: "note" }, h("b", {}, `${loose.length} ${loose.length === 1 ? "line has" : "lines have"} no group yet. `), loose.length === 1 ? "It is not in the sums above. " : "They are not in the sums above. ", button("Choose groups", () => sortLines(m.month), "small")) : "", ["Income", ...OUT].map(part), groups.length ? "" : h("div", { class: "box" }, h("p", {}, "Begin with your groups: rent, food, pay and so on. Give each a plan for one month.")));
};
views.year = () => {
  const m = remember({ key: "year" }, { year: today().slice(0, 4) }), rows = list("moves").filter(r => r.date), years = [...new Set([today().slice(0, 4), ...rows.map(r => r.date.slice(0, 4))])].sort(), sums = {};
  rows.forEach(r => { if (r.date.startsWith(m.year)) { const g = byId("groups", r.group) ? r.group : ""; ((sums[g] ??= Array(12).fill(0))[+r.date.slice(5, 7) - 1] += r.amount); } });
  const line = (name, v, cls) => h("tr", { class: cls }, h("td", {}, name), v.map(x => h("td", { class: "num" }, x ? money(x) : "")), h("td", { class: "num" }, h("b", {}, money(v.reduce((a, b) => a + b, 0)))));
  return h("section", {}, h("div", { class: "bar" }, h("label", {}, "Year ", h("select", { onchange: e => { m.year = e.target.value; draw(); } }, years.map(y => h("option", { selected: y === m.year }, y))))), h("div", { class: "scroll" }, h("table", { style: "font-size:.85rem" }, h("thead", {}, h("tr", {}, h("th", {}, "Group"), MONTHS.map(x => h("th", { class: "num" }, x)), h("th", { class: "num" }, "Year"))), h("tbody", {}, list("groups").filter(g => sums[g.id]).map(g => line(g.name, sums[g.id])), sums[""] ? line("No group yet", sums[""]) : "", line("Left over", Array.from({ length: 12 }, (_, i) => Object.values(sums).reduce((n, v) => n + v[i], 0)), "sum")))));
};
function sortLines(month) {
  const rows = list("moves").filter(r => (r.date || "").startsWith(month) && !byId("groups", r.group)).slice(0, 60), picks = new Map();
  open(h("form", { onsubmit: e => { e.preventDefault(); close(); const n = [...picks.values()].filter(s => s.value).length; if (n) change(`${n} lines sorted.`, s => picks.forEach((pick, id) => { if (pick.value) s.lists.moves.find(r => r.id === id).group = pick.value; })); } }, h("h2", {}, "Which group?"), h("p", { class: "muted" }, "Next time a line with the same words gets its group by itself."),
    h("table", {}, h("tbody", {}, rows.map(r => { const pick = h("select", { "aria-label": r.text }, h("option", { value: "" }, "–"), list("groups").map(g => h("option", { value: g.id }, g.name))); picks.set(r.id, pick); return h("tr", {}, h("td", {}, nice(r.date)), h("td", {}, r.text), h("td", { class: "num" }, money(r.amount)), h("td", {}, pick)); }))), h("div", { class: "bar", style: "margin-top:.8rem" }, h("button", { class: "main", type: "submit" }, "Save"), button("Cancel", close))));
}
function pickFile(accept, then) {
  const input = h("input", { type: "file", accept }); input.addEventListener("change", async () => { const f = input.files[0]; if (!f) return; const bytes = new Uint8Array(await f.arrayBuffer()); let text; try { text = new TextDecoder("utf-8", { fatal: true }).decode(bytes); } catch { text = new TextDecoder("windows-1252").decode(bytes); } then(text, f.name); }); input.click();
}
function bankFile() { pickFile(".csv,.txt,text/csv", importRows); }
function importRows(text) {
  const rows = L.csv(text), wide = Math.max(0, ...rows.map(r => r.length));
  if (rows.length < 2 || wide < 3) return open(h("div", { class: "in" }, h("h2", {}, "This file could not be read"), h("p", {}, "Please save the list of your bank as a CSV file and try again. A PDF does not work here. Nothing was changed."), button("Close", close, "main")));
  const c = L.columns(rows), start = c.head + 1; let order = L.dateOrder(rows.slice(start).map(r => r[c.date]), "dmy");
  const box = h("div", { class: "in" }), guess = L.learn(list("moves"));
  const names = Array.from({ length: wide }, (_, i) => (rows[c.head] || [])[i] || `Column ${i + 1}: ${(rows[start] || [])[i] || ""}`.slice(0, 40));
  const pick = (label, k, none) => h("div", {}, h("label", { for: "c-" + k }, label), h("select", { id: "c-" + k, onchange: e => { c[k] = +e.target.value; if (k === "amount" && c.amount >= 0) c.out = c.into = -1; show(); } }, none ? h("option", { value: -1, selected: c[k] < 0 }, "–") : "", names.map((n, i) => h("option", { value: i, selected: c[k] === i }, n))));
  const show = () => {
    const r = L.bank(rows, c, order, list("moves"));
    box.replaceChildren(h("h2", {}, "Lines from your bank"), h("p", { class: "muted" }, "The file stays on this computer. Look at the first lines before you take them over."),
      h("div", { class: "fields" }, pick("Date", "date"), pick("Text", "text"), pick("Amount", "amount", true), c.amount < 0 ? [pick("Money out", "out", true), pick("Money in", "into", true)] : "", h("div", {}, h("label", { for: "c-order" }, "Dates are written"), h("select", { id: "c-order", onchange: e => { order = e.target.value; show(); } }, [["dmy", "day, month, year"], ["mdy", "month, day, year"]].map(([v, w]) => h("option", { value: v, selected: v === order }, w))))),
      h("table", {}, h("tbody", {}, r.fresh.slice(0, 5).map(x => h("tr", {}, h("td", {}, nice(x.date)), h("td", {}, x.text), h("td", { class: "num" + (x.amount < 0 ? "" : " good") }, money(x.amount)))))),
      h("p", { role: "status" }, `${r.fresh.length} new lines. ${r.again.length} are here already and are left out. ${r.bad.length} could not be read.`),
      h("div", { class: "bar" }, button(`Take over ${r.fresh.length} lines`, () => { const max = limit("moves"); close(); let some = r.fresh; if (max !== undefined) { const room = Math.max(0, max - list("moves").filter(x => !x.example).length); if (!room) return full("moves"); some = some.slice(0, room); }
        change(`${some.length} lines taken over.`, s => some.forEach(x => s.lists.moves.push({ id: uid(), ...x, group: guess(x.text) })));  }, "main", { disabled: !r.fresh.length }), button("Cancel", close)));
  };
  show(); open(box);
}

// ---- study plan ----
views.study = page => {
  const now = today(), minutes = state.set.minutes || [0, 45, 45, 45, 45, 45, 60], r = L.study(list("topics"), list("exams"), minutes, now), byDay = new Map(), m = remember(page, { all: false });
  r.plan.forEach(p => byDay.set(p.day, [...(byDay.get(p.day) || []), p]));
  const again = list("topics").filter(t => t.done && t.doneOn).flatMap(t => [1, 3, 7, 14].map(n => ({ t, d: L.add(t.doneOn, n) }))).filter(x => x.d >= now && x.d < ((byId("exams", x.t.exam) || {}).date || "0")), days = [...new Set([now, ...byDay.keys(), ...again.map(x => x.d)])].sort();
  const exam = t => { const x = byId("exams", t.exam); return x ? x.name : ""; };
  return h("section", {}, r.left.length ? h("div", { class: "note bad" }, h("b", {}, `${r.left.reduce((n, x) => n + x.minutes, 0)} minutes do not fit before the exams. `), "Give more time to some days, make topics shorter, or leave out the least important one.") : "",
    h("details", { class: "box noprint" }, h("summary", {}, "Minutes for study on each day of the week"), h("div", { class: "bar", style: "margin-top:.6rem" }, [1, 2, 3, 4, 5, 6, 0].map(d => h("label", {}, DAYS[d] + " ", h("input", { style: "width:4.6rem", inputmode: "numeric", value: minutes[d], "data-key": "min" + d, onchange: e => { const v = Math.min(720, Math.max(0, Math.round(Number(e.target.value)) || 0)); change("Changed.", s => { const x = [...(s.set.minutes || minutes)]; x[d] = v; s.set.minutes = x; }, true); } }))))),
    h("div", { class: "bar" }, button("+ Topic", () => edit("topics"), "main", { "data-new": "" }), button("+ Exam", () => edit("exams"))),
    (m.all ? days : days.slice(0, 14)).map(d => { const work = byDay.get(d) || [], rep = again.filter(x => x.d === d); return work.length || rep.length || d === now ? h("div", { class: "box" }, h("h2", {}, d === now ? "Today" : day(d), " ", h("small", { class: "muted" }, work.length ? work.reduce((n, p) => n + p.minutes, 0) + " min" : "")), list("exams").filter(x => x.date === d).map(x => h("p", {}, h("b", {}, "Exam: " + x.name))),
      work.map(p => { const t = byId("topics", p.topic); return h("div", { class: "card" }, h("div", { class: "row", style: "margin:0" }, h("input", { type: "checkbox", "aria-label": "Done: " + t.name, onchange: () => change("Done.", s => { const x = s.lists.topics.find(x => x.id === t.id); x.done = true; x.doneOn = now; }) }), button(t.name, () => edit("topics", t), "title"), h("span", { class: "muted" }, `${p.minutes} min · ${exam(t)}`))); }), rep.map(x => h("p", { class: "muted" }, `Repeat: ${x.t.name} · ${exam(x.t)}`)), !work.length && !rep.length ? h("p", {}, list("topics").length ? "Nothing planned for today." : "Add an exam with its date, then the topics.") : "") : ""; }),
    days.length > 14 && !m.all ? button("Show all days", () => { m.all = true; draw(); }) : "");
};

// ---- help, backup, settings ----
function download(name, text, type) { const a = h("a", { href: URL.createObjectURL(new Blob([text], { type })), download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }
function saveBackup() {
  const name = `${SPEC.key}-backup-${today()}.json`;
  state.saved = today(); state.changes = 0; last = JSON.stringify(state); write();
  download(name, JSON.stringify(state, null, 1), "application/json"); draw(); toast(`Backup saved as ${name}, normally in your Downloads folder.`);
}
function openBackup() {
  pickFile(".json,application/json", text => {
    const r = L.backup(text, SPEC.key);
    if (r.error) return toast(r.error);
    const count = d => SPEC.lists.reduce((n, l) => n + (d.lists[l.key] || []).length, 0), have = count(state);
    const take = () => { close(); change("The backup is open.", () => { state = shape(r.data); }); };
    if (!have) return take();
    open(h("div", { class: "in" }, h("h2", {}, "Open this backup?"), h("p", {}, `The file holds ${count(r.data)} entries, saved ${r.data.saved ? nice(r.data.saved) : "on an unknown day"}. It takes the place of the ${have} entries you see now.`), h("div", { class: "bar" }, button("Open the backup", take, "main"), button("Keep what I have", close))));
  });
}
function saveCsv(key) {
  const spec = listSpec(key), fields = spec.fields;
  download(`${SPEC.key}-${key}-${today()}.csv`, "\ufeff" + [fields.map(f => f.label), ...list(key).map(r => fields.map(f => f.type === "money" ? plainMoney(r[f.k]) : f.type === "hours" ? (amountOf(f, r) / 60).toFixed(2) : SUMS.includes(f.type) ? plainMoney(amountOf(f, r)) : f.type === "date" ? r[f.k] || "" : shown(f, r)))].map(r => r.map(L.csvCell).join(",")).join("\r\n"), "text/csv");
}
function example() {
  const now = today(), date = v => typeof v === "string" && /^@-?\d+$/.test(v) ? L.add(now, +v.slice(1)) : /^@m/.test(v) ? L.iso(new Date(+now.slice(0, 4), +now.slice(5, 7) - 1 + +v.slice(2).split(":")[0], +v.split(":")[1])) : v;
  change("The example is here. You find the button to take it away at the top.", s => {
    for (const [key, rows] of Object.entries(SPEC.example.lists)) rows.forEach((r, i) => s.lists[key].push({ ...Object.fromEntries(Object.entries(r).map(([k, v]) => [k, (listSpec(key).fields.find(f => f.k === k) || {}).type === "month" ? date(v).slice(0, 7) : date(v)])), id: r.id || "ex-" + key + i, example: 1 }));
    for (const [key, rows] of Object.entries(SPEC.example.ticks || {})) for (const [id, days] of Object.entries(rows)) for (const n of days) if (!SPEC.example.workdays || L.day(L.add(now, Array.isArray(n) ? n[0] : n)).getDay() % 6) ((s.ticks[key] ??= {})[id] ??= {})[L.add(now, Array.isArray(n) ? n[0] : n)] = Array.isArray(n) ? n[1] : "✓";
  });
}
const hasExample = () => SPEC.lists.some(l => list(l.key).some(r => r.example));
function noExample() { change("The example is gone.", s => SPEC.lists.forEach(l => { s.lists[l.key].filter(r => r.example).forEach(r => delete (s.ticks[l.key] || {})[r.id]); s.lists[l.key] = s.lists[l.key].filter(r => !r.example); })); }

views.file = () => h("section", {},
  h("div", { class: "box" }, h("h2", {}, "Keep your entries safe"), h("p", {}, "Your entries are stored in this browser on this computer, and nowhere else. If you clear the browser's data, change the browser or move this file, the page starts empty. A backup file brings everything back."), h("div", { class: "bar" }, button("Save a backup file", saveBackup, "main"), button("Open a backup file", openBackup)), h("p", { class: "muted" }, state.saved ? `Last backup: ${nice(state.saved)}, ${state.changes} changes since then.` : "No backup saved yet.")),
  h("div", { class: "box" }, h("h2", {}, "Lists for a spreadsheet"), h("div", { class: "bar" }, SPEC.lists.map(l => button(`${l.many} as CSV`, () => saveCsv(l.key), "", { disabled: !list(l.key).length })))),
  h("div", { class: "box" }, h("h2", {}, "How it looks"), h("div", { class: "bar" }, ["Normal letters", "Big letters", "Very big letters"].map((w, i) => button(w, () => change("Changed.", s => { s.set.size = i + 1; }, true), state.set.size === i + 1 ? "main" : "", { "aria-pressed": String(state.set.size === i + 1) }))),
    h("div", { class: "bar" }, h("label", {}, "The week begins on ", h("select", { onchange: e => { const v = +e.target.value; for (const k in memory) delete memory[k]; change("Changed.", s => { s.set.week = v; }, true); } }, [[1, "Monday"], [0, "Sunday"]].map(([v, w]) => h("option", { value: v, selected: state.set.week === v }, w)))), SPEC.money ? h("label", {}, "Sign in front of amounts ", h("input", { style: "width:5rem", maxlength: 4, value: state.set.sign, placeholder: "none", onchange: e => { const v = e.target.value.trim(); change("Changed.", s => { s.set.sign = v; }, true); } })) : "")),
  h("div", { class: "box" }, h("h2", {}, "Keys"), h("p", {}, "N new entry · / search · 1 to 9 pages · S save a backup · Z undo · P print · Esc close a window")),
  h("div", { class: "box" }, h("h2", {}, "Start again"), h("div", { class: "bar" }, button("Delete everything", () => { if (confirm("Delete all entries in this app? Save a backup file first if you may need them.")) change("Everything is deleted.", () => { const set = state.set; state = empty(); state.set = set; }); }, "danger"))));

// ---- the frame ----
let page = SPEC.pages[0].key, focusNext = "";
const PAGES = [...SPEC.pages, { key: "file", title: "Backup and settings", kind: "file" }];
function notices() {
  const box = $("#notices"); if (!box) return;
  const none = SPEC.lists.every(l => !list(l.key).length), out = [];
  if (!keeps) out.push(h("div", { class: "note bad", role: "alert" }, h("b", {}, "This browser does not keep your entries. "), "Perhaps this is a private window, or its storage is full. Save a backup file before you close the page. ", button("Save a backup file", saveBackup, "small")));
  if (damaged) out.push(h("div", { class: "note bad", role: "alert" }, h("b", {}, "The stored entries could not be read. "), "Open your last backup file. The unreadable text is kept; ", button("Save it as a file", () => download(SPEC.key + "-unreadable.txt", damaged, "text/plain"), "small")));
  if (hasExample()) out.push(h("div", { class: "note" }, "You see an example with invented names. ", button("Take the example away", noExample, "small")));
  else if (none) out.push(h("div", { class: "note" }, h("p", { style: "margin-top:0" }, h("b", {}, "Welcome. "), SPEC.welcome), h("div", { class: "bar", style: "margin:0" }, button("Show me an example", example, "main"), button("Open a backup file", openBackup)), h("p", { class: "muted", style: "margin-bottom:0" }, "You had entries here before? Then the browser has cleared its memory. Open your last backup file.")));
  if (!none && !hasExample() && state.changes >= 25) out.push(h("div", { class: "note" }, `${state.changes} changes since ${state.saved ? "the last backup" : "you began, and no backup yet"}. `, button("Save a backup file", saveBackup, "small")));
  box.replaceChildren(...out);
}
function draw() {
  document.documentElement.dataset.size = state.set.size;
  const here = PAGES.find(p => p.key === page), was = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.key : "";
  $("nav .in").replaceChildren(...PAGES.map(p => button(p.title, () => go(p.key), "", { "aria-current": p.key === page ? "page" : undefined })));
  const tab = $("nav [aria-current]"); if (tab) tab.parentElement.scrollLeft = tab.offsetLeft - 20;
  notices();
  const view = views[here.kind](here), m = memory[here.key] || {}, when = m.month ? `, ${MONTHS[+m.month.slice(5) - 1]} ${m.month.slice(0, 4)}` : m.from ? `, week from ${longDay(m.from)}` : m.year ? ", " + m.year : "";
  $("#page").replaceChildren(h("h2", { class: "sr" + (here.kind === "paper" ? "" : " top"), tabindex: "-1" }, here.title, h("span", { class: "only", "aria-hidden": "true" }, when + " · " + SPEC.title)), view);
  const wide = $(".grid th.now"), box = wide && wide.closest(".scroll");
  if (box && !was) box.scrollLeft = Math.max(0, wide.offsetLeft + wide.offsetWidth - box.clientWidth);
  const back = focusNext || was; focusNext = "";
  if (back) { const el = $(`[data-key="${CSS.escape(back)}"]`); if (el) el.focus(); }
}
function go(key) { page = key; $("#toast").hidden = true; draw(); scrollTo(0, 0); }
document.addEventListener("keydown", e => {
  if (e.ctrlKey || e.metaKey || e.altKey || dialog().open || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
  const k = e.key.toLowerCase(), press = s => { const b = $(s, $("#page")); if (b) { e.preventDefault(); if (b.matches("input")) b.focus(); else b.click(); } };
  if (k === "n") press("[data-new]"); else if (k === "/") press("[data-search]"); else if (k === "s") saveBackup(); else if (k === "z") goBack(); else if (k === "p") { e.preventDefault(); print(); }
  else if (/^[1-9]$/.test(k) && PAGES[k - 1]) go(PAGES[k - 1].key);
});
load();
document.body.append(h("header", {}, h("div", { class: "in" }, h("h1", {}, SPEC.title), button("Undo", goBack, "small"), button("Print", () => print(), "small"), button("Save a backup", saveBackup, "small"))), h("nav", { "aria-label": "Pages" }, h("div", { class: "in" })), h("main", {}, h("div", { id: "notices", class: "noprint" }), h("div", { id: "page" })), h("footer", {}, SPEC.foot), h("dialog", { id: "window", "aria-label": "Entry", oncancel: () => setTimeout(close) }), h("div", { id: "toast", role: "status", hidden: true }));
draw();
window.KIT = { state: () => state, change, write, importRows, edit, go };           // for tests in a browser
})();
