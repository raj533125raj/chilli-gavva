// app_logic.js: the sums of the offline apps, without a page around them (tests run them with node). app_kit.py puts them into the file.
const Logic = (() => {
  const pad = n => String(n).padStart(2, "0");
  const iso = d => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  const day = s => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d, 12); };
  const add = (s, n) => { const d = day(s); d.setDate(d.getDate() + n); return iso(d); };
  const gap = (a, b) => Math.round((day(b) - day(a)) / 864e5);
  const monday = (s, first = 1) => add(s, -((day(s).getDay() - first + 7) % 7));
  const realDate = (y, m, d) => { const x = new Date(y, m - 1, d, 12); return x.getFullYear() === y && x.getMonth() === m - 1 && x.getDate() === d; };

  // An amount in hundredths, or null. Understands 1.234,56 and 1,234.56 and (12.00) and 12.00-.
  function cents(text) {
    let t = String(text ?? "").replace(/[\s\u00a0'’]/g, "").replace(/[−–]/g, "-");
    if (!/\d/.test(t)) return null;
    const minus = /^\(.*\)$/.test(t) || /-/.test(t);
    t = t.replace(/[^\d.,]/g, "").replace(/[.,]+$/, "");
    const dot = t.lastIndexOf("."), comma = t.lastIndexOf(",");
    let at = Math.max(dot, comma);
    if (at >= 0) {
      const mark = t[at], tail = t.length - at - 1, both = dot >= 0 && comma >= 0;
      // one kind of mark: three digits behind it, or several of them, mean thousands
      if (!both && (t.split(mark).length > 2 || (tail === 3 && !/^0?[.,]/.test(t)))) at = -1;
    }
    const whole = (at < 0 ? t : t.slice(0, at)).replace(/[.,]/g, ""), part = at < 0 ? "" : t.slice(at + 1).replace(/[.,]/g, "");
    const value = Math.round(Number((whole || "0") + "." + (part || "0")) * 100);
    return Number.isFinite(value) ? (minus ? -value : value) : null;
  }

  // A date as year-month-day, or "". order: "dmy", "mdy" or "ymd".
  function readDate(text, order = "dmy") {
    const t = String(text ?? "").trim();
    let m = t.match(/^(\d{4})[-./ ]?(\d{1,2})[-./ ]?(\d{1,2})(?!\d)/);
    if (m && realDate(+m[1], +m[2], +m[3])) return `${m[1]}-${pad(m[2])}-${pad(m[3])}`;
    m = t.match(/^(\d{1,2})[-./ ](\d{1,2})[-./ ](\d{4}|\d{2})(?!\d)/);
    if (!m) return "";
    const year = m[3].length === 2 ? 2000 + +m[3] : +m[3], [d, mo] = order === "mdy" ? [+m[2], +m[1]] : [+m[1], +m[2]];
    return realDate(year, mo, d) ? `${year}-${pad(mo)}-${pad(d)}` : "";
  }

  // Which order do these dates have? Counts what each reading understands.
  function dateOrder(values, prefer = "dmy") {
    const good = o => values.filter(v => readDate(v, o)).length, a = good("dmy"), b = good("mdy");
    return a === b ? prefer : a > b ? "dmy" : "mdy";
  }

  // Comma, semicolon or tab file with quotes -> rows of cells.
  function csv(text) {
    text = String(text).replace(/^\ufeff/, "");
    const head = text.split(/\r?\n/).slice(0, 12).join("\n").replace(/"[^"]*"/g, "");
    const mark = [";", "\t", ","].map(c => [head.split(c).length, c]).sort((a, b) => b[0] - a[0])[0][1];
    const rows = []; let row = [], cell = "", inside = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (inside) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else inside = false; } else cell += c; }
      else if (c === '"' && cell.trim() === "") { inside = true; cell = ""; }
      else if (c === mark) { row.push(cell.trim()); cell = ""; }
      else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cell.trim()); if (row.some(Boolean)) rows.push(row); row = []; cell = ""; }
      else cell += c;
    }
    row.push(cell.trim()); if (row.some(Boolean)) rows.push(row);
    return rows;
  }

  // A cell for a spreadsheet: quotes doubled, and nothing a spreadsheet would run as a formula.
  function csvCell(v) {
    let t = String(v ?? "");
    if (/^[=+@\t\r]/.test(t) || (/^-/.test(t) && !/^-[\d.,]+$/.test(t))) t = "'" + t;
    return /[",;\n\r]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t;
  }

  // Guess the columns of a bank file: {head, date, text, amount, out, into}. Numbers are column places, -1 = none.
  function columns(rows) {
    let head = rows.findIndex(r => r.filter(c => /date|datum|amount|betrag|debit|credit|description|payee|withdraw|deposit|text|memo|details|narration|umsatz/i.test(c)).length >= 2);
    const titles = head >= 0 ? rows[head] : [], body = rows.slice(head + 1, head + 40), wide = Math.max(0, ...rows.map(r => r.length));
    const find = rx => titles.findIndex(t => rx.test(t));
    const share = test => Array.from({ length: wide }, (_, i) => body.filter(r => test(r[i] || "")).length / Math.max(1, body.length));
    const best = (list, not = []) => { let at = -1; list.forEach((v, i) => { if (v > .6 && !not.includes(i) && (at < 0 || v > list[at])) at = i; }); return at; };
    const isDate = v => !!(readDate(v, "dmy") || readDate(v, "mdy"));
    let date = find(/date|datum|booked/i); if (date < 0) date = best(share(isDate));
    let out = find(/debit|withdraw|money out|paid out|soll/i), into = find(/credit|deposit|money in|paid in|haben/i);
    let amount = find(/amount|betrag|umsatz|value$/i);
    if (amount >= 0) out = into = -1;
    if (amount < 0 && (out < 0 || into < 0)) { out = into = -1; amount = best(share(v => /\d/.test(v) && cents(v) !== null && !isDate(v)), [date]); }
    let text = find(/description|payee|text|memo|details|narration|purpose|zweck|name|merchant/i);
    if (text < 0) { const long = Array.from({ length: wide }, (_, i) => [date, amount, out, into].includes(i) ? 0 : body.reduce((n, r) => n + (r[i] || "").replace(/[\d.,-]/g, "").length, 0)); text = long.indexOf(Math.max(...long)); }
    return { head, date, text, amount, out, into };
  }

  // Bank rows -> [{date, text, amount}], how many lines could not be read, and which are there already.
  function bank(rows, c, order, there = []) {
    const seen = new Map(), key = r => r.date + "|" + r.text.toLowerCase().replace(/\s+/g, " ") + "|" + r.amount;
    there.forEach(r => seen.set(key(r), (seen.get(key(r)) || 0) + 1));
    const fresh = [], again = [], bad = [];
    rows.slice(c.head + 1).forEach(r => {
      const date = readDate(r[c.date], order), text = (r[c.text] || "").replace(/\s+/g, " ").trim();
      let amount = c.amount >= 0 ? cents(r[c.amount]) : null;
      if (c.amount < 0) { const out = cents(r[c.out]), into = cents(r[c.into]); if (out !== null || into !== null) amount = Math.abs(into || 0) - Math.abs(out || 0); }
      if (!date || amount === null) return void bad.push(r);
      const one = { date, text, amount }, k = key(one), left = seen.get(k) || 0;
      if (left) { seen.set(k, left - 1); again.push(one); } else fresh.push(one);
    });
    return { fresh, again, bad };
  }

  // The group of an earlier line with the same words, for a new line.
  function learn(moves) {
    const words = t => t.toLowerCase().replace(/[\d#*./-]+/g, " ").replace(/\s+/g, " ").trim(), known = new Map();
    moves.forEach(m => { if (m.group && words(m.text)) known.set(words(m.text), m.group); });
    return text => known.get(words(text)) || "";
  }

  // An invoice: every part in hundredths. qty has up to two places, tax and discount are percent.
  function invoice(doc) {
    const lines = (doc.lines || []).map(l => Math.round((Number(l.qty) || 0) * (l.price || 0))), sum = lines.reduce((a, b) => a + b, 0);
    const off = Math.round(sum * (Number(doc.off) || 0) / 100), tax = Math.round((sum - off) * (Number(doc.tax) || 0) / 100);
    return { lines, sum, off, tax, total: sum - off + tax };
  }

  // The next number in the series of the newest one: "2026-009" -> "2026-010".
  function nextNumber(numbers, start) {
    const parts = numbers.map(n => String(n).match(/^(.*?)(\d+)$/)).filter(Boolean), last = parts[parts.length - 1];
    if (!last) return start;
    const best = parts.filter(p => p[1] === last[1]).reduce((a, p) => +p[2] > +a[2] ? p : a);
    return best[1] + String(+best[2] + 1).padStart(best[2].length, "0");
  }

  // A run of days with a tick, ending today (or yesterday, when today is still open).
  function streak(ticks, today) {
    let d = ticks[today] ? today : add(today, -1), n = 0;
    while (ticks[d]) { n++; d = add(d, -1); }
    return n;
  }

  // Spread open topics over the days before each exam. minutes[0..6] = free minutes on Sunday..Saturday.
  // Nearest exam first; a topic longer than a day goes on the next day. Returns {plan: [{day, topic, minutes}], left: [{topic, minutes}]}.
  function study(topics, exams, minutes, today) {
    const free = {}, plan = [], left = [];
    const room = d => free[d] ??= Number(minutes[day(d).getDay()]) || 0;
    const when = new Map(exams.filter(x => x.date).map(x => [x.id, x.date]));
    const open = topics.filter(t => !t.done && when.get(t.exam) > today).map((t, i) => ({ t, i, end: when.get(t.exam) }));
    open.sort((a, b) => a.end < b.end ? -1 : a.end > b.end ? 1 : (b.t.hard || 0) - (a.t.hard || 0) || a.i - b.i);
    for (const { t, end } of open) {
      let need = Number(t.minutes) || 30;
      for (let d = today; d < end && need > 0; d = add(d, 1)) {
        const take = Math.min(room(d), need);
        if (take < Math.min(need, 10)) continue;
        plan.push({ day: d, topic: t.id, minutes: take }); free[d] -= take; need -= take;
      }
      if (need > 0) left.push({ topic: t.id, minutes: need });
    }
    return { plan: plan.sort((a, b) => a.day < b.day ? -1 : a.day > b.day ? 1 : 0), left };
  }

  // Minutes of work between two times, less the break. Past midnight counts on. "" when a time is missing.
  function worked(from, to, pause) {
    const at = t => { const m = String(t || "").match(/^(\d{1,2}):(\d{2})/); return m ? +m[1] * 60 + +m[2] : null; }, a = at(from), b = at(to);
    if (a === null || b === null) return "";
    return Math.max(0, (b < a ? b + 1440 : b) - a - (Number(pause) || 0));
  }
  const hours = min => Math.floor(min / 60) + ":" + pad(Math.round(min % 60));

  // What comes back: how often in a year, and the next date after one. The day of the month stays (31 Jan, 28 Feb, 31 Mar).
  const EVERY = { "Every week": [52, 0], "Every month": [12, 1], "Every 3 months": [4, 3], "Every 6 months": [2, 6], "Every year": [1, 12], "Every 2 years": [.5, 24] };
  const perYear = (price, every) => Math.round((price || 0) * (EVERY[every] || [0])[0]);
  function nextDate(date, every, keep) {
    const n = (EVERY[every] || [0, 0])[1];
    if (every === "Every week") return add(date, 7);
    if (!n) return date;
    const [y, m, d] = date.split("-").map(Number), first = new Date(y, m - 1 + n, 1, 12), end = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
    return iso(new Date(first.getFullYear(), first.getMonth(), Math.min(keep || d, end), 12));
  }

  // Read a backup file. Returns {data} or {error}.
  function backup(text, app) {
    let data;
    try { data = JSON.parse(text); } catch { return { error: "This is not a backup file of this app. Nothing was changed." }; }
    if (!data || typeof data !== "object" || data.kit !== 1) return { error: "This is not a backup file of this app. Nothing was changed." };
    if (data.app !== app) return { error: "This backup belongs to another app. Nothing was changed." };
    if (!data.lists || typeof data.lists !== "object" || Object.values(data.lists).some(l => !Array.isArray(l) || l.some(r => !r || typeof r !== "object" || !r.id))) return { error: "This backup file is damaged. Nothing was changed." };
    return { data };
  }

  return { iso, day, add, gap, monday, cents, readDate, dateOrder, csv, csvCell, columns, bank, learn, invoice, nextNumber, worked, hours, perYear, nextDate, streak, study, backup };
})();
if (typeof module !== "undefined") module.exports = Logic;
