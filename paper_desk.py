"""paper_desk.py — PAPER trading desk: virtual money only, never a broker, never a real order (CUH-1).

The owner wants AI trading tried on paper until the shop earns. This desk:
  * starts with a virtual balance of 100,000 points (numbers stay in the private DB; messages show
    only percentages, never an amount),
  * once a day (IST) reads free, delayed public prices of a few index ETFs through an OFFICIAL free
    API (Alpha Vantage GLOBAL_QUOTE, free key ALPHAVANTAGE_API_KEY from the environment); no key or
    the API not reachable -> the day is skipped honestly, nothing is guessed,
  * makes rules-based paper trades (no AI needed): buy an ETF when its price is above its 5-day
    average (max 30% of the start balance per ETF), sell it when the price falls 2% under that average,
  * keeps a ledger (paper_trades, paper_prices, paper_equity) in the private database,
  * adds one Sunday line "Paper: +1.2% week".
It never imports or calls any broker, exchange or payment API and has no order code at all.
Off by default: /paper on | off | status.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.parse
import urllib.request

import guardrails

START_BALANCE = 100_000.0
SYMBOLS = ("SPY", "QQQ", "NIFTYBEES.BSE")     # US index ETFs + an India Nifty 50 ETF (BSE listing)
MAX_WEIGHT = 0.30
AVG_DAYS = 5
SELL_BELOW = 0.98
API = "https://www.alphavantage.co/query"
TIMEOUT = 20


class NoPrices(Exception):
    """No official free price source is configured or reachable."""


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS paper_prices (day TEXT, symbol TEXT, price REAL, PRIMARY KEY(day, symbol))")
    conn.execute("CREATE TABLE IF NOT EXISTS paper_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, symbol TEXT, "
                 "side TEXT CHECK(side IN ('buy','sell')), qty REAL, price REAL, reason TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS paper_equity (day TEXT PRIMARY KEY, equity REAL)")
    conn.execute("CREATE TABLE IF NOT EXISTS paper_settings (key TEXT PRIMARY KEY, value TEXT)")
    return conn


def _get(key, default=None, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT value FROM paper_settings WHERE key=?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def _put(key, value, db_path=None):
    with connect(db_path) as conn:
        conn.execute("INSERT INTO paper_settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (key, json.dumps(value)))


def is_on(db_path=None):
    return bool(_get("on", False, db_path))          # OFF by default


def set_on(on, db_path=None):
    _put("on", bool(on), db_path)


def local_day(now=None):
    import notification_hours
    return notification_hours.local_now(now).date().isoformat()


def alpha_vantage(symbol, opener=None):
    """Delayed price from Alpha Vantage's official free API, or raises NoPrices."""
    key = os.environ.get("ALPHAVANTAGE_API_KEY", "").strip()
    if not key:
        raise NoPrices("no key")
    url = API + "?" + urllib.parse.urlencode({"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": key})
    req = urllib.request.Request(url, headers={"User-Agent": "ChilliGavvaBot/1.0"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read(200_000).decode("utf-8"))
    except Exception as exc:
        raise NoPrices(type(exc).__name__) from None
    raw = ((data or {}).get("Global Quote") or {}).get("05. price")
    try:
        price = float(raw)
    except (TypeError, ValueError):
        raise NoPrices("no price") from None
    if price <= 0:
        raise NoPrices("bad price")
    return price


def positions(db_path=None):
    """{symbol: qty} and cash from the ledger."""
    cash, held = START_BALANCE, {}
    with connect(db_path) as conn:
        for symbol, side, qty, price in conn.execute("SELECT symbol, side, qty, price FROM paper_trades ORDER BY id"):
            sign = 1 if side == "buy" else -1
            held[symbol] = held.get(symbol, 0.0) + sign * qty
            cash -= sign * qty * price
    return {s: q for s, q in held.items() if q > 1e-9}, cash


def _average(symbol, db_path=None, before=None):
    with connect(db_path) as conn:
        rows = conn.execute("SELECT price FROM paper_prices WHERE symbol=? AND day<? ORDER BY day DESC LIMIT ?",
                            (symbol, before, AVG_DAYS)).fetchall()
    return sum(r[0] for r in rows) / len(rows) if len(rows) >= AVG_DAYS else None


def run_day(db_path=None, now=None, price_fn=None):
    """One paper day. Returns {'status': 'off'|'done_already'|'skipped'|'traded', 'trades': n, 'reason': str}."""
    if not is_on(db_path):
        return {"status": "off", "trades": 0, "reason": ""}
    day = local_day(now)
    if _get("last_day", "", db_path) == day:
        return {"status": "done_already", "trades": 0, "reason": ""}
    price_fn = price_fn or alpha_vantage
    prices, missing = {}, []
    for symbol in SYMBOLS:
        try:
            prices[symbol] = float(price_fn(symbol))
        except NoPrices as exc:
            missing.append(f"{symbol}: {exc}")
    _put("last_day", day, db_path)
    if not prices:
        _put("last_skip", {"day": day, "reason": "; ".join(missing)}, db_path)
        return {"status": "skipped", "trades": 0, "reason": "free price source ledu leda reach avvaledu"}
    held, cash = positions(db_path)
    trades = []
    for symbol, price in prices.items():
        avg = _average(symbol, db_path, before=day)
        if avg is None:
            continue                      # not enough history yet: only record the price
        qty = held.get(symbol, 0.0)
        if qty <= 0 and price > avg:
            budget = min(START_BALANCE * MAX_WEIGHT, cash)
            buy = round(budget / price, 4)
            if buy > 0:
                trades.append((symbol, "buy", buy, price, f"price over {AVG_DAYS}-day average"))
                cash -= buy * price
        elif qty > 0 and price < avg * SELL_BELOW:
            trades.append((symbol, "sell", qty, price, f"price {int((1 - SELL_BELOW) * 100)}% under {AVG_DAYS}-day average"))
            cash += qty * price
    with connect(db_path) as conn:
        for symbol, price in prices.items():
            conn.execute("INSERT OR REPLACE INTO paper_prices VALUES(?,?,?)", (day, symbol, price))
        conn.executemany("INSERT INTO paper_trades(day,symbol,side,qty,price,reason) VALUES(?,?,?,?,?,?)",
                         [(day,) + t for t in trades])
    held, cash = positions(db_path)
    equity = cash + sum(q * _last_price(s, db_path) for s, q in held.items())
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO paper_equity VALUES(?,?)", (day, equity))
    return {"status": "traded", "trades": len(trades), "reason": "; ".join(missing)}


def _last_price(symbol, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT price FROM paper_prices WHERE symbol=? ORDER BY day DESC LIMIT 1", (symbol,)).fetchone()
    return row[0] if row else 0.0


def week_change(db_path=None, now=None):
    """Percent change of the paper equity over the last 7 days, or None without two points."""
    day = dt.date.fromisoformat(local_day(now))
    with connect(db_path) as conn:
        rows = conn.execute("SELECT day, equity FROM paper_equity WHERE day<=? ORDER BY day", (day.isoformat(),)).fetchall()
    if not rows:
        return None
    week_ago = (day - dt.timedelta(days=7)).isoformat()
    before = [e for d, e in rows if d <= week_ago]
    start = before[-1] if before else START_BALANCE
    return (rows[-1][1] - start) / start * 100


def sunday_line(db_path=None, now=None):
    if not is_on(db_path):
        return ""
    change = week_change(db_path, now)
    if change is None:
        return "Paper: inka prices raledu"
    return f"Paper: {change:+.1f}% week"


def status_text(db_path=None, now=None):
    state = "ON" if is_on(db_path) else "OFF"
    held, cash = positions(db_path)
    change = week_change(db_path, now)
    total = None
    with connect(db_path) as conn:
        row = conn.execute("SELECT equity FROM paper_equity ORDER BY day DESC LIMIT 1").fetchone()
    if row:
        total = (row[0] - START_BALANCE) / START_BALANCE * 100
    skip = _get("last_skip", {}, db_path) or {}
    lines = [f"Paper desk: {state} (virtual matrame; broker ledu, real orders levu).",
             f"Holdings: {', '.join(sorted(held)) or 'emi levu'}; week {'teliyadu' if change is None else f'{change:+.1f}%'}; "
             f"start nunchi {'teliyadu' if total is None else f'{total:+.1f}%'}."]
    if skip.get("day") == local_day(now):
        lines.append("Ee roju skip: free price source (ALPHAVANTAGE_API_KEY) ledu leda reach avvaledu.")
    lines.append("Next: " + ("/paper off tho aapandi." if state == "ON" else "/paper on tho start cheyandi."))
    return "\n".join(lines)
