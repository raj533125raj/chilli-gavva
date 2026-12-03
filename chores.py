"""Daily secret-free health facts and one Sunday/known-expiry reminder."""
import datetime as dt
import importlib
import json
import os

import guardrails
from status_card import IST, query, utc

NAMES = {
    'gumroad': ('GUMROAD_ACCESS_TOKEN',), 'cloudflare': ('CF_API_TOKEN', 'CF_ACCOUNT_ID'),
    'pinterest': ('PINTEREST_ACCESS_TOKEN',),
    'youtube': ('YOUTUBE_CLIENT_ID', 'YOUTUBE_CLIENT_SECRET', 'YOUTUBE_REFRESH_TOKEN'),
    'telegram': ('TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID'), 'github': ('GITHUB_TOKEN',),
}


def configured(service, env=None):
    env = os.environ if env is None else env
    # Hosted jobs always define secret variable names, even when the secret is
    # empty. Their explicit non-secret presence flags avoid that ambiguity.
    flag = 'CHORES_' + service.upper() + '_CONFIGURED'
    names = frozenset(env)
    if flag in names:
        return env[flag] == 'true'
    return all(name in names for name in NAMES[service])


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS chores_checks(day TEXT PRIMARY KEY,data TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS chores_notices(identity TEXT PRIMARY KEY)')
    conn.execute('CREATE TABLE IF NOT EXISTS chores_configuration(service TEXT PRIMARY KEY,configured INTEGER,health TEXT,at TEXT)')
    conn.commit()
    return conn


def expiration(headers):
    if not hasattr(headers, 'items'):
        return None
    raw = next((v for k, v in headers.items() if str(k).lower() == 'github-authentication-token-expiration'), None)
    if not isinstance(raw, str) or len(raw) > 80:
        return None
    try:
        return utc(dt.datetime.fromisoformat(raw.strip().replace(' UTC', '+00:00').replace('Z', '+00:00'))).isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


def gumroad_live_probe():
    import gumroad_api
    import gumroad_autolist
    gumroad_api.Client(gumroad_autolist.configured_token()).check_token()
    return True


def record_configuration(db_path=None, env=None, now=None, gumroad_check=None):
    """Run only in the existing credential-bearing autolist step; save facts only."""
    now = utc(now)
    rows = []
    for service in ('gumroad', 'pinterest', 'youtube'):
        present = configured(service, env)
        health = 'configured' if present else 'not configured'
        if service == 'gumroad' and present:
            try:
                health = 'OK' if (gumroad_check or gumroad_live_probe)() is True else 'check failed'
            except Exception:
                health = 'check failed'
        rows.append((service, int(present), health, now.isoformat()))
    with connect(db_path) as conn:
        conn.executemany('INSERT INTO chores_configuration VALUES(?,?,?,?) ON CONFLICT(service) DO UPDATE SET '
                         'configured=excluded.configured,health=excluded.health,at=excluded.at', rows)
    return {row[0]: bool(row[1]) for row in rows}


def gumroad_record(db_path=None, now=None):
    import optional_steps
    now = utc(now)
    with connect(db_path) as conn:
        row = conn.execute("SELECT health,at FROM chores_configuration WHERE service='gumroad'").fetchone()
    if row:
        health, stamp = row
        ok = True if health == 'OK' else False if health == 'check failed' else None
    else:
        record = optional_steps.value(db_path, 'gumroad_settings', 'probe')
        if not isinstance(record, dict) or type(record.get('ok')) is not bool:
            return None
        ok, stamp = record['ok'], record.get('at')
    try:
        age = now - utc(dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00')))
        return ok if dt.timedelta(0) <= age <= dt.timedelta(days=1) else None
    except (ValueError, TypeError, OverflowError):
        return None


def telegram_probe():
    import always_on
    reply = always_on.status()
    value = reply.get('telegram_token_ok') if isinstance(reply, dict) else None
    return True if value == 'yes' else False if value == 'no' else None


def backup_result(db_path=None):
    # Kilo's optional module is never created or required by this job.
    try:
        module = importlib.import_module('backup_restore_check')
    except ImportError:
        return None
    reader = getattr(module, 'last_result', None)
    if not callable(reader):
        return None
    result = reader(db_path=db_path)
    return result.get('ok') if isinstance(result, dict) and type(result.get('ok')) is bool else None


def collect(db_path=None, now=None, env=None, probes=None):
    import optional_steps
    import state_store
    env = os.environ if env is None else env
    now = utc(now); probes = probes or {}
    result = {name: 'configured' if configured(name, env) else 'not configured' for name in NAMES}
    with connect(db_path) as conn:
        saved = {r[0]: r[1] for r in conn.execute('SELECT service,configured FROM chores_configuration')}
    for service in ('gumroad', 'pinterest', 'youtube'):
        if 'CHORES_' + service.upper() + '_CONFIGURED' not in frozenset(env):
            result[service] = ('configured' if saved[service] == 1 else 'not configured') if service in saved else 'unknown'
    # Existing clients perform authentication; no secret value is inventoried,
    # inspected, put into this record, or included in exception text.
    for name, default in (('gumroad', lambda: gumroad_record(db_path, now)), ('telegram', telegram_probe)):
        if result[name] == 'not configured':
            continue
        try:
            value = probes.get(name, default)()
            result[name] = 'OK' if value is True else 'check failed' if value is False else 'unknown'
        except Exception:
            result[name] = 'check failed'
    permission = optional_steps.value(db_path, 'worker_deploy_state', 'status')
    result['cloudflare_edit'] = 'permission needed' if permission == 'permission_needed' else 'OK' if permission == 'latest' else 'unknown'
    try:
        result['backup'] = {True: 'OK', False: 'check failed', None: 'unknown'}[probes.get('backup', lambda: backup_result(db_path))()]
    except Exception:
        result['backup'] = 'unknown'
    try:
        result['github_expiry'] = expiration(probes.get('github', state_store.authentication_headers)()) if configured('github', env) else None
    except Exception:
        result['github_expiry'] = None
    result['checked_at'] = now.isoformat(timespec='seconds')
    return result


def sunday_line(data):
    gumroad = 'Gumroad ' + data.get('gumroad', 'unknown')
    cloudflare = ('Cloudflare edit permission ledu (optional)' if data.get('cloudflare_edit') == 'permission needed'
                  else 'Cloudflare ' + data.get('cloudflare', 'unknown') + ' (optional)')
    return ('Chores: ' + gumroad + ' · ' + cloudflare + ' · Pinterest ' + data.get('pinterest', 'unknown')
            + ' · YouTube ' + data.get('youtube', 'unknown') + ' · Telegram ' + data.get('telegram', 'unknown')
            + ' · Backup ' + data.get('backup', 'unknown'))


def run(db_path=None, now=None, env=None, probes=None):
    import message_diet
    now = utc(now); day = now.astimezone(IST).date().isoformat()
    def notice(key, text, group):
        with connect(db_path) as conn:
            if conn.execute('SELECT 1 FROM chores_notices WHERE identity=?', (key,)).fetchone():
                return False
        # The existing message outbox deduplicates text before any delivery.
        # Record completion only after it durably accepted the reminder.
        if not message_diet.enqueue(text, db_path, now, group=group):
            return False
        with connect(db_path) as conn:
            conn.execute('INSERT OR IGNORE INTO chores_notices VALUES(?)', (key,))
        return True
    with connect(db_path) as conn:
        row = conn.execute('SELECT data FROM chores_checks WHERE day=?', (day,)).fetchone()
    if row:
        data = json.loads(row[0])
    else:
        data = collect(db_path, now, env, probes)
        with connect(db_path) as conn:
            conn.execute('INSERT OR IGNORE INTO chores_checks VALUES(?,?)', (day, json.dumps(data)))
            conn.execute('DELETE FROM chores_checks WHERE day < ?', ((now.astimezone(IST).date() - dt.timedelta(days=35)).isoformat(),))
    expiry = expiration({'github-authentication-token-expiration': data.get('github_expiry')})
    if expiry:
        days = (dt.datetime.fromisoformat(expiry) - now).total_seconds() / 86400
        key = 'github-expiry:' + expiry
        if days <= 14:
            text = 'GitHub token ' + (str(max(0, int(days))) + ' rojullo expire avuthundi' if days > 0 else 'expire ayyindi')
            notice(key, text + '. Next: GitHub token renew cheyandi.', 'Token renew reminder')
    if now.astimezone(IST).weekday() == 6:
        key = 'sunday:' + day
        line = sunday_line(data)
        notice(key, line + '\nNext: /more lo Chores chudandi.', line + ' · checks')
    return data
