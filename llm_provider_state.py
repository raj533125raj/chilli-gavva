"""Private router counters; public diagnostics use only the fixed vocabulary below.

Model caps count every reserved HTTP attempt, including retries and failed requests.
SQLite transactions share caps and half-open probes across workers/cloud runs. Tests
without an explicit database use an isolated in-memory store, never the state file.
"""
import datetime
import json
import os
import sys
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path


REASONS = {
    "quota": "Daily provider allocation exhausted",
    "rate_limit": "Provider request rate exceeded",
    "capacity": "Provider temporarily out of capacity",
    "invalid_model": "Model unavailable or retired",
    "request_too_large": "Request exceeds model context or payload limit",
    "authentication": "Provider credentials or permissions rejected",
    "timeout": "Provider request timed out",
    "network": "Provider connection failed",
    "response_parse": "Provider returned an invalid response",
    "empty_response": "Provider returned no answer",
    "provider_error": "Provider request failed",
}
BREAKER_FAILURES = 3
BREAKER_SECONDS = 300
PROBE_SECONDS = 120
RECENT_SECONDS = 86400
RECENT_LIMIT = 20

_memory = sqlite3.connect(":memory:", check_same_thread=False)
_lock = threading.RLock()
_REAL_DB = Path(__file__).resolve().with_name("agent_data.db")


def running_tests():
    """Plain unittest/pytest invocations are tests even without CHILLI_TEST."""
    return (os.environ.get("CHILLI_TEST") == "1"
            or "unittest" in sys.modules or "pytest" in sys.modules)


def safe_path(path):
    """Never open the checkout's live state file from a test, even explicitly."""
    if path and not isinstance(path, sqlite3.Connection) and running_tests():
        if Path(path).resolve() == _REAL_DB.resolve():
            return _memory
    return path


@contextmanager
def _connection(path):
    # Serialize the shared in-memory connection. File databases additionally use
    # BEGIN IMMEDIATE to serialize reservations across processes.
    path = safe_path(path)
    with _lock:
        memory = isinstance(path, sqlite3.Connection) or not path
        conn = (path if path else _memory) if memory else sqlite3.connect(path, timeout=5)
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS llm_model_health ("
                         "provider TEXT, model TEXT, data TEXT NOT NULL, PRIMARY KEY(provider, model))")
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                yield conn
        finally:
            if not memory:
                conn.close()


def _read(conn, provider, model):
    row = conn.execute("SELECT data FROM llm_model_health WHERE provider=? AND model=?",
                       (provider, model)).fetchone()
    return json.loads(row[0]) if row else {
        "day": "", "calls": 0, "kind": "", "streak": 0, "until": 0,
        "probe_until": 0, "last_kind": "", "failures": {}, "recent": {},
    }


def _write(conn, provider, model, state):
    conn.execute("INSERT INTO llm_model_health VALUES (?, ?, ?) "
                 "ON CONFLICT(provider, model) DO UPDATE SET data=excluded.data",
                 (provider, model, json.dumps(state)))


def reserve(provider, model, cap, path=None):
    """Reserve before IO. A broken state store fails closed, rather than ignoring caps."""
    now = time.time()
    day = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date().isoformat()
    try:
        with _connection(path) as conn:
            state = _read(conn, provider, model)
            if state["day"] != day:
                state.update(day=day, calls=0)
            if state["calls"] >= cap or max(state["until"], state["probe_until"]) > now:
                return False
            if state["until"]:
                state["probe_until"] = now + PROBE_SECONDS
            state["calls"] += 1
            _write(conn, provider, model, state)
            return True
    except (sqlite3.Error, ValueError, KeyError, TypeError):
        return False


def observe(provider, model, ok, kind="", task="general", path=None):
    """Persist outcomes only; callers must never pass exception or prompt text."""
    kind = kind if kind in REASONS else "provider_error"
    now = time.time()
    try:
        with _connection(path) as conn:
            state = _read(conn, provider, model)
            state["probe_until"] = 0
            sequence = max((json.loads(raw).get("observed_seq", 0) for (raw,) in
                            conn.execute("SELECT data FROM llm_model_health")), default=0) + 1
            state.update(last_ok=bool(ok), observed_at=now, observed_seq=sequence)
            if ok:
                state.update(kind="", streak=0, until=0, failure_since=0, last_success=now)
            else:
                if not state.get("failure_since"):
                    state["failure_since"]=now
                state["streak"] = state["streak"] + 1 if state["kind"] == kind else 1
                state.update(kind=kind, last_kind=kind)
                state["failures"][kind] = state["failures"].get(kind, 0) + 1
                if state["streak"] >= BREAKER_FAILURES or state["until"]:
                    state["until"] = now + BREAKER_SECONDS
            recent = state["recent"]
            recent[task] = ([item for item in recent.get(task, [])
                             if item[0] > now - RECENT_SECONDS] + [[now, bool(ok)]])[-RECENT_LIMIT:]
            _write(conn, provider, model, state)
    except (sqlite3.Error, ValueError, KeyError, TypeError):
        pass


def snapshots(path=None):
    path = safe_path(path)
    conn = None
    try:
        with _lock:
            if path and not isinstance(path, sqlite3.Connection):
                conn = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
                source = conn
            else:
                source = path if path else _memory
            return [(provider, model, json.loads(data)) for provider, model, data in
                    source.execute("SELECT provider, model, data FROM llm_model_health")]
    except (sqlite3.Error, ValueError, TypeError):
        return []
    finally:
        if conn is not None:
            conn.close()


def order(providers, task, path=None):
    """Best success fraction in the last day/20 attempts; original order breaks ties.

    Unobserved providers have a neutral prior, so a failing incumbent cannot block
    an untried fallback. Only bounded task labels supplied by the router are stored.
    """
    recent = {}
    now = time.time()
    for provider, _, state in snapshots(path):
        recent.setdefault(provider, []).extend(
            item for item in state["recent"].get(task, []) if item[0] > now - RECENT_SECONDS)
    scores = {}
    for provider, items in recent.items():
        items = sorted(items, key=lambda item: item[0])[-RECENT_LIMIT:]
        if items:
            scores[provider] = sum(bool(item[1]) for item in items) / len(items)
    return sorted(providers, key=lambda item: -scores.get(item[0], 0.5))


def health(provider, model, cap, path=None):
    state = next((state for p, m, state in snapshots(path) if (p, m) == (provider, model)), None)
    state = state or {"day": "", "calls": 0, "until": 0, "probe_until": 0,
                      "streak": 0, "last_kind": "", "failures": {}}
    now = time.time()
    day = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date().isoformat()
    calls = state["calls"] if state["day"] == day else 0
    breaker = ("open" if state["until"] > now else
               "half_open" if state["until"] else "closed")
    kind = state["last_kind"]
    return {"model": model, "calls_today": calls, "daily_cap": cap,
            "capped": calls >= cap, "breaker": breaker,
            "consecutive_failures": state["streak"],
            "failure_kind": kind, "reason": REASONS.get(kind, ""),
            "last_ok": state.get("last_ok"), "observed_at": state.get("observed_at", 0),
            "failure_reasons": {k: {"count": count, "reason": REASONS[k]}
                                for k, count in state["failures"].items() if k in REASONS}}


def model_order(provider, models, path=None):
    """Remember successful models across processes; retired models follow untried ones."""
    states = {m: s for p, m, s in snapshots(path) if p == provider}
    def rank(model):
        state = states.get(model, {})
        return (state.get("last_kind") == "invalid_model" and not state.get("last_ok"),
                -state.get("observed_at", 0) if state.get("last_ok") else 0,
                -state.get("observed_seq", 0) if state.get("last_ok") else 0)
    return sorted(dict.fromkeys(models), key=rank)


def cached_reply(key, path=None):
    """Only hashed prompt identities and scrubbed replies, inside encrypted state."""
    try:
        with _connection(path) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS llm_reply_cache(key TEXT PRIMARY KEY,reply TEXT,expires REAL)')
            conn.execute('DELETE FROM llm_reply_cache WHERE expires<=?', (time.time(),))
            row = conn.execute('SELECT reply FROM llm_reply_cache WHERE key=?', (key,)).fetchone()
            return row[0] if row else None
    except (sqlite3.Error, ValueError, TypeError):
        return None


def cache_reply(key, reply, path=None, ttl=900):
    if not isinstance(reply, str) or not reply or len(reply) > 128000:
        return
    try:
        with _connection(path) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS llm_reply_cache(key TEXT PRIMARY KEY,reply TEXT,expires REAL)')
            conn.execute('INSERT OR REPLACE INTO llm_reply_cache VALUES(?,?,?)', (key, reply, time.time() + ttl))
            conn.execute('DELETE FROM llm_reply_cache WHERE key NOT IN (SELECT key FROM llm_reply_cache ORDER BY expires DESC LIMIT 100)')
    except (sqlite3.Error, ValueError, TypeError):
        pass


def request_gap(provider, path=None, interval=0.5, max_wait=1):
    """Atomically spread requests across runs; busy providers yield without a long wait."""
    try:
        with _connection(path) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS llm_request_spacing(provider TEXT PRIMARY KEY,next_at REAL)')
            now = time.time()
            row = conn.execute('SELECT next_at FROM llm_request_spacing WHERE provider=?',(provider,)).fetchone()
            wait = max(0, row[0] - now) if row else 0
            # A clock rollback/corrupt future reservation must never cause a long sleep.
            if wait > max_wait:
                return None
            conn.execute('INSERT OR REPLACE INTO llm_request_spacing VALUES(?,?)',(provider,now + wait + interval))
            return wait
    except (sqlite3.Error, ValueError, TypeError):
        return None


def cloudflare_long_failure(path=None, now=None):
    """Seven days without a success, including legacy per-day provider logs."""
    now=time.time() if now is None else now
    states=[s for p,_,s in snapshots(path) if p=='Cloudflare']
    success=max((s.get('last_success',0) for s in states),default=0)
    if any(s.get('failure_since',0)>success and now-s['failure_since']>=7*86400 for s in states):
        return True
    conn=None
    try:
        if isinstance(path,sqlite3.Connection):source=path
        elif path:
            conn=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True);source=conn
        else:return False
        try:
            lease=source.execute("SELECT next_at FROM llm_weekly_probes WHERE provider='Cloudflare'").fetchone()
        except sqlite3.Error:lease=None
        if lease and success < lease[0]-7*86400:
            return True
        day=datetime.datetime.fromtimestamp(now,datetime.timezone.utc).date()
        rows=source.execute("SELECT day,ok,fail FROM provider_log WHERE provider='Cloudflare' AND day>=? AND day<=?",
                            ((day-datetime.timedelta(days=7)).isoformat(),day.isoformat())).fetchall()
        if success and rows and datetime.datetime.fromtimestamp(success,datetime.timezone.utc).date().isoformat()>=max(r[0] for r in rows):
            return False
        return (len([r for r in rows if r[2]>0])>=7 and not any(r[1]>0 for r in rows)
                and min(r[0] for r in rows)<=(day-datetime.timedelta(days=6)).isoformat())
    except (sqlite3.Error,ValueError,TypeError):return False
    finally:
        if conn is not None:conn.close()


def weekly_probe_allowed(provider,path=None,claim=False,now=None,recovery=False):
    if provider!='Cloudflare' or not cloudflare_long_failure(path,now):return True
    now=time.time() if now is None else now
    if recovery:
        # Other providers did not answer. Permit one bounded recovery attempt per UTC day.
        try:
            with _connection(path) as conn:
                conn.execute('CREATE TABLE IF NOT EXISTS llm_recovery_probes(day TEXT PRIMARY KEY)')
                day=datetime.datetime.fromtimestamp(now,datetime.timezone.utc).date().isoformat()
                if conn.execute('SELECT 1 FROM llm_recovery_probes WHERE day=?',(day,)).fetchone():return False
                if claim:
                    conn.execute('INSERT INTO llm_recovery_probes VALUES(?)',(day,))
                    conn.execute('DELETE FROM llm_recovery_probes WHERE day<?',((datetime.date.fromisoformat(day)-datetime.timedelta(days=8)).isoformat(),))
                return True
        except (sqlite3.Error,ValueError,TypeError):return False
    try:
        with _connection(path) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS llm_weekly_probes(provider TEXT PRIMARY KEY,next_at REAL)')
            row=conn.execute('SELECT next_at FROM llm_weekly_probes WHERE provider=?',(provider,)).fetchone()
            if row and row[0]>now:return False
            if claim:
                conn.execute('INSERT INTO llm_weekly_probes VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET next_at=excluded.next_at',
                             (provider,now+7*86400))
            return True
    except (sqlite3.Error,ValueError,TypeError):return False
