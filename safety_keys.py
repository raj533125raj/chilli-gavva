"""safety_keys.py - the robot knows its keys: what each one is for, when it ends, what stops then and how to make a new one.

  python3 safety_keys.py check     (one step of a robot run, at most once a day; a refused key is asked again in every run)

Only names stand here and in the database, never a value. Every question to a service is a harmless read. "Refused" is believed after
two runs; a service that does not answer says nothing about the key. Warnings come 21, 7 and 1 days before the end, each once.
Where the end dates come from (pages read on 30 December 2026):
  Pinterest 30 days    https://developers.pinterest.com/docs/getting-started/set-up-authentication-and-authorization/
  Instagram 60 days    https://developers.facebook.com/docs/instagram-platform/reference/refresh_access_token/
  YouTube              no fixed end when the app is "In production", 7 days in "Testing": https://developers.google.com/identity/protocols/oauth2
  Cloudflare           expires_on in https://developers.cloudflare.com/api/resources/user/subresources/tokens/methods/verify/
  OpenRouter           expires_at in https://openrouter.ai/docs/api/api-reference/api-keys/get-current-api-key
  GitHub key of the alarm clock: its answer header (not found in GitHub's pages; without it the owner is asked)
"""
import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request

NEVER = 'never'
WARN = (21, 7, 1)
TIMEOUT = 4
TABLE = ('CREATE TABLE IF NOT EXISTS safety_keys(id TEXT PRIMARY KEY, ends TEXT NOT NULL DEFAULT "", source TEXT NOT NULL DEFAULT "", '
         'state TEXT NOT NULL DEFAULT "", refused INTEGER NOT NULL DEFAULT 0, checked TEXT NOT NULL DEFAULT "", told TEXT NOT NULL DEFAULT "[]")')
REPO = 'GitHub repo > Settings > Secrets and variables > Actions > '
# id: (names in the settings, what for, what stops without it, where a new one is made, end: 'auto' = no end by design, 'service' = the service tells it, 'ask')
KEYS = {
    'clock': ((), 'Alarm clock ki GitHub key', 'prathi 30 nimishala start aagipotundi (3 gantala backup untundi)',
              'GitHub > Settings > Developer settings > Fine-grained tokens (ee repo, Actions: Read and write); Cloudflare > chilli-gavva-clock > Settings > GITHUB_TOKEN', 'service'),
    'cloudflare': (('CF_API_TOKEN', 'CF_ACCOUNT_ID'), 'Cloudflare key', 'alarm clock update, okka free AI', 'dash.cloudflare.com > My Profile > API Tokens; ' + REPO + 'CF_API_TOKEN', 'service'),
    'openrouter': (('OPENROUTER_API_KEY',), 'OpenRouter AI key', 'okka free AI; migathavi pani chestayi', 'openrouter.ai > Keys; ' + REPO + 'OPENROUTER_API_KEY', 'service'),
    'groq': (('GROQ_API_KEY',), 'Groq AI key', 'okka free AI; migathavi pani chestayi', 'console.groq.com > API Keys; ' + REPO + 'GROQ_API_KEY', 'ask'),
    'gemini': (('GEMINI_API_KEY',), 'Gemini AI key', 'okka free AI; migathavi pani chestayi', 'aistudio.google.com > Get API key; ' + REPO + 'GEMINI_API_KEY', 'ask'),
    'gemini2': (('GEMINI_API_KEY_2',), 'Gemini AI key 2', 'Gemini rendo limit', 'aistudio.google.com > Get API key; ' + REPO + 'GEMINI_API_KEY_2', 'ask'),
    'gumroad': (('GUMROAD_ACCESS_TOKEN',), 'Gumroad shop key', 'listing, sales chudatam; shop lo unna Packs ammudu avutayi', 'gumroad.com > Settings > Advanced > Applications > Generate access token; ' + REPO + 'GUMROAD_ACCESS_TOKEN', 'ask'),
    'pinterest': (('PINTEREST_ACCESS_TOKEN',), 'Pinterest key', 'kotha Pins', 'developers.pinterest.com > My apps > Generate token; ' + REPO + 'PINTEREST_ACCESS_TOKEN', 'ask'),
    'instagram': (('INSTAGRAM_ACCESS_TOKEN',), 'Instagram key', 'Instagram posts', 'developers.facebook.com > app > Instagram > Generate token; ' + REPO + 'INSTAGRAM_ACCESS_TOKEN', 'ask'),
    'youtube': (('YOUTUBE_REFRESH_TOKEN', 'YOUTUBE_CLIENT_ID', 'YOUTUBE_CLIENT_SECRET'), 'YouTube key', 'kotha videos', 'console.cloud.google.com > app "In production", malli login; ' + REPO + 'YOUTUBE_REFRESH_TOKEN', 'ask'),
    # Made by ourselves or valid until somebody withdraws them: there is no end date to miss.
    'telegram': (('TELEGRAM_BOT_TOKEN',), 'Telegram bot key', 'meeto matladatam; list chestu untundi', 'Telegram > BotFather > /token; ' + REPO + 'TELEGRAM_BOT_TOKEN; Cloudflare > chilli-gavva-clock lo kuda', 'auto'),
    'database': (('DB_KEY',), 'Database key', 'antha (robot start avvadu)', 'kothadi cheyakudadu: paatha DB_KEY ne malli pettali; ' + REPO + 'DB_KEY', 'auto'),
    'clock_secret': (('ALWAYS_ON_SECRET',), 'Alarm clock password', 'nimishala lekka, Mac tho maata', 'docs/ALWAYS_ON.md A3, A4', 'auto'),
}


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now.astimezone(dt.timezone.utc)


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute(TABLE)
    return conn


def rows(db_path=None):
    """{id: row} of every key the robot has seen."""
    import guardrails
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return {}
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        try:
            found = conn.execute('SELECT id,ends,source,state,refused,checked,told FROM safety_keys').fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return {}
    names = ('id', 'ends', 'source', 'state', 'refused', 'checked', 'told')
    return {row[0]: dict(zip(names, row)) for row in found if row[0] in KEYS}


def _write(key, db_path, **values):
    conn = _connect(db_path)
    try:
        with conn:
            conn.execute('INSERT OR IGNORE INTO safety_keys(id) VALUES(?)', (key,))
            for name, value in values.items():
                conn.execute(f'UPDATE safety_keys SET {name}=? WHERE id=?', (value, key))
    finally:
        conn.close()


def set_end(key, ends, source, db_path=None):
    """ends = 'YYYY-MM-DD' or 'never'. A new date starts the warnings anew."""
    if key not in KEYS or ends != NEVER and dt.date.fromisoformat(ends) is None:
        raise ValueError('unknown key')
    old = rows(db_path).get(key, {})
    if old.get('ends') != ends:
        _write(key, db_path, ends=ends, source=source, told='[]')


# ---- asking the services ----------------------------------------------------------------------------------------------------
def _ask(url, headers, data=None):
    """(HTTP status or 0, answer). The answer is never printed."""
    request = urllib.request.Request(url, data=data, headers={'User-Agent': 'robot-key-check', **headers})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
            return reply.status, json.loads(reply.read(262144) or b'{}')
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read(65536) or b'{}')
        except (OSError, ValueError):
            return exc.code, {}
    except (OSError, ValueError):
        return 0, {}


def _day(value):
    match = re.match(r'\d{4}-\d\d-\d\d', str(value or ''))
    return match.group() if match else ''


def probe(key, env, ask=_ask, clock=None):
    """('ok' | 'refused' | 'unknown', end date or '' when the service does not name one)"""
    value = env.get(KEYS[key][0][0], '') if KEYS[key][0] else ''
    bearer = {'Authorization': 'Bearer ' + value}
    if key == 'clock':
        import always_on
        reply = (clock or always_on.status)() or {}
        state = {True: 'ok', False: 'refused'}.get(reply.get('github_key_ok'), 'unknown')
        return state, _day(reply.get('github_key_ends'))
    if key == 'cloudflare':
        for place in ('user', 'accounts/' + urllib.parse.quote(env.get('CF_ACCOUNT_ID', ''), safe='')):
            status, data = ask(f'https://api.cloudflare.com/client/v4/{place}/tokens/verify', bearer)
            found = data.get('result') if isinstance(data, dict) and isinstance(data.get('result'), dict) else {}
            if status == 200 and found.get('status') == 'active':
                return 'ok', _day(found.get('expires_on')) or NEVER
        return ('refused' if status in (400, 401, 403) or found.get('status') in ('expired', 'disabled') else 'unknown'), ''
    if key == 'openrouter':
        status, data = ask('https://openrouter.ai/api/v1/key', bearer)
        found = data.get('data') if isinstance(data, dict) and isinstance(data.get('data'), dict) else {}
        if status == 200:
            return 'ok', _day(found.get('expires_at')) or (NEVER if 'expires_at' in found and found['expires_at'] is None else '')
        return ('refused' if status == 401 else 'unknown'), ''
    if key == 'youtube':
        body = urllib.parse.urlencode({'client_id': env.get('YOUTUBE_CLIENT_ID', ''), 'client_secret': env.get('YOUTUBE_CLIENT_SECRET', ''),
                                       'refresh_token': value, 'grant_type': 'refresh_token'}).encode()
        status, data = ask('https://oauth2.googleapis.com/token', {'Content-Type': 'application/x-www-form-urlencoded'}, body)
        dead = status in (400, 401) and isinstance(data, dict) and data.get('error') in ('invalid_grant', 'invalid_client', 'unauthorized_client')
        return ('ok' if status == 200 else 'refused' if dead else 'unknown'), ''
    if key in ('gemini', 'gemini2'):
        status, data = ask('https://generativelanguage.googleapis.com/v1beta/models?pageSize=1', {'x-goog-api-key': value})
        dead = status in (400, 401, 403) and 'API_KEY_INVALID' in json.dumps(data) or status == 401
        return ('ok' if status == 200 else 'refused' if dead else 'unknown'), ''
    if key == 'telegram':
        status, data = ask('https://api.telegram.org/bot' + value + '/getMe', {})
        return ('ok' if status == 200 else 'refused' if status in (401, 404) else 'unknown'), ''
    address = {'groq': 'https://api.groq.com/openai/v1/models', 'gumroad': 'https://api.gumroad.com/v2/user',
               'pinterest': 'https://api.pinterest.com/v5/user_account', 'instagram': 'https://graph.instagram.com/me?fields=id'}.get(key)
    if not address:
        return 'ok', ''                       # the run itself proves it: without this key there is no run
    status, data = ask(address, bearer)
    dead = status == 401 or key == 'instagram' and isinstance(data, dict) and isinstance(data.get('error'), dict) and data['error'].get('code') == 190
    return ('ok' if status == 200 else 'refused' if dead else 'unknown'), ''


def check(db_path=None, now=None, env=None, ask=_ask, clock=None, only=None):
    """Ask every key that is there (or those named in only), once a day. Returns {id: state}."""
    env = os.environ if env is None else env
    now, found = _utc(now), {}
    known = rows(db_path)
    for key, (names, *_words, kind) in KEYS.items():
        if only and key not in only:
            continue
        old = known.get(key, {})
        if names and not env.get(names[0], '').strip() or key == 'clock' and not env.get('ALWAYS_ON_URL', '').strip():
            if old:
                _write(key, db_path, state='absent')
            continue
        if old.get('checked') == now.date().isoformat() and old.get('state') in ('ok', 'unknown') and not old.get('refused'):
            found[key] = old['state']
            continue
        state, ends = probe(key, env, ask, clock)
        found[key] = state
        refused = old.get('refused', 0) + 1 if state == 'refused' else 0 if state == 'ok' else old.get('refused', 0)
        told = json.loads(old.get('told') or '[]')
        if state == 'ok' and 'dead' in told:
            told = [mark for mark in told if mark not in ('dead', 'dead said')] + ['back']
        _write(key, db_path, state=state, refused=refused, checked=now.date().isoformat(), told=json.dumps(told))
        if ends or kind == 'auto':
            set_end(key, ends or NEVER, 'service' if ends else 'design', db_path)
        if refused >= 2 and 'dead' not in told:
            # Said in the evening card (_news). A message of its own would only be counted there ("Robot updates 1"): the words never came.
            _write(key, db_path, told=json.dumps(told + ['dead']))
    return found


# ---- words ------------------------------------------------------------------------------------------------------------------
def dead_text(key):
    _names, what, stops, place, _kind = KEYS[key]
    return f'{what} pani cheyatledu. Aagindi: {stops}.\nKotha key ikkada cheyandi: {place}.\nMigatha pani nadustondi. Kotha key pettaka robot tanantata tane start chestundi.\nNext: kotha key pettandi.'


def days_left(row, now=None):
    """Days to the end; None = no end or not known."""
    return None if row['ends'] in ('', NEVER) else (dt.date.fromisoformat(row['ends']) - _utc(now).date()).days


def live(db_path=None):
    return {key: row for key, row in rows(db_path).items() if row['state'] not in ('', 'absent')}


def gate(db_path=None, now=None):
    """(words, ok) for S3, or None while no key was checked in the last three days."""
    seen = live(db_path)
    if not any(row['checked'] and 0 <= (_utc(now).date() - dt.date.fromisoformat(row['checked'])).days <= 3 for row in seen.values()):
        return None
    unknown = sum(not row['ends'] for row in seen.values())
    dead = sum(row['refused'] >= 2 for row in seen.values())
    left = [days_left(row, now) for row in seen.values()]
    soon = sum(days is not None and days <= WARN[0] for days in left)
    words = ', '.join(f'{count} {name}' for count, name in ((dead, 'pani cheyatledu'), (soon, 'tvaraga end'), (unknown, 'date teliyadu')) if count)
    return words or f'{len(seen)} lo {len(seen)} OK', not (dead or soon or unknown)


def _news(db_path=None, now=None):
    """(key, mark, line) of the one thing worth a line tonight, most urgent first."""
    seen, found = live(db_path), []
    for key, row in seen.items():
        told, left = json.loads(row['told'] or '[]'), days_left(row, now)
        if 'dead' in told and 'dead said' not in told and key != 'telegram':
            found.append((-1, key, 'dead said', f'{KEYS[key][1]} pani cheyatledu, aagindi: {KEYS[key][2]}. Kotha key: /keys {key}'))
        if 'back' in told:
            found.append((50, key, 'back', f'{KEYS[key][1]} malli pani chestondi.'))
        step = next((limit for limit in reversed(WARN) if left is not None and left <= limit), None)
        if step and not any(isinstance(mark, int) and mark <= step for mark in told):
            when = 'date aipoyindi' if left < 0 else 'eeroju end avutundi' if left == 0 else f'{left} rojullo end avutundi'
            found.append((step, key, step, f'{KEYS[key][1]} {when}. Kotha key: /keys {key}'))
    asked = [key for key, row in seen.items() if not row['ends'] and 'asked' not in json.loads(row['told'] or '[]')]
    if asked:
        found.append((60, ','.join(asked), 'asked', f'{len(asked)} keys end date naaku teliyadu. Okkasari cheppandi: /keys'))
    return min(found)[1:] if found else None


def evening_line(db_path=None, now=None):
    news = _news(db_path, now)
    return news[2] if news else ''


def mark_reported(db_path=None, now=None):
    news = _news(db_path, now)
    for key in news[0].split(',') if news else ():
        told = json.loads(rows(db_path)[key]['told'] or '[]')
        told = [mark for mark in told if mark != 'back'] if news[1] == 'back' else told + [news[1]]
        _write(key, db_path, told=json.dumps(told))


def reply(words='', db_path=None, now=None):
    """The answer of /keys, /keys NAME, /keys NAME 15-10-2027 and /keys NAME never. At most five lines."""
    parts = str(words or '').lower().split()
    if parts and parts[0] in KEYS:
        key = parts[0]
        if len(parts) > 1:
            date = re.fullmatch(r'(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})', parts[1])
            try:
                ends = NEVER if parts[1] in (NEVER, 'ledu', 'no') else dt.date(int(date[3]), int(date[2]), int(date[1])).isoformat()
            except (TypeError, ValueError):
                return f'Date ila pettandi: /keys {key} 15-10-2027. End lekapothe: /keys {key} never\nNext: date malli pampandi.'
            set_end(key, ends, 'owner', db_path)
            return f'{KEYS[key][1]}: ' + ('end date ledu' if ends == NEVER else f'{parts[1]} varaku') + '. Gurtu pettukunnanu.\nNext: /keys'
        row = rows(db_path).get(key)
        left = days_left(row, now) if row else None
        when = 'end date teliyadu' if not row or not row['ends'] else 'end date ledu' if left is None else f'inka {left} rojulu'
        return f'{KEYS[key][1]}: {when}.\nIdi lekapothe aagedi: {KEYS[key][2]}.\nKothadi: {KEYS[key][3]}.\nNext: end date cheppalante /keys {key} 15-10-2027'
    seen = live(db_path)
    if not seen:
        return 'Keys inka check cheyaledu; tarvata run lo chestanu.\nNext: konchem sepu tarvata /keys'
    unknown = [key for key, row in seen.items() if not row['ends']]
    dated = sorted((days_left(row, now), key) for key, row in seen.items() if days_left(row, now) is not None)
    dead = [key for key, row in seen.items() if row['refused'] >= 2]
    lines = [f'{len(seen)} keys unnayi. ' + ('Anni pani chestunnayi.' if not dead else 'Pani cheyanivi: ' + ', '.join(dead))]
    if dated:
        lines.append('End avutayi: ' + ', '.join(f'{key} {left} rojullo' for left, key in dated[:5]))
    if unknown:
        lines.append('End date teliyanivi: ' + ', '.join(unknown))
        return '\n'.join(lines) + f'\nNext: /keys {unknown[0]} 15-10-2027 (leda never) ani pampandi.'
    return '\n'.join(lines) + '\nNext: ' + (f'/keys {(dead or [dated[0][1]])[0]}' if dead or dated else 'emi cheyyakkarledu.')


# These keys are given to one single step of the workflow and stay there: safety_watch.run() asks them inside that step.
SHOP = ('gumroad', 'pinterest', 'instagram', 'youtube')


def shop(db_path=None, now=None, env=None, **stand_ins):
    """One question per run (safety_watch.run has five seconds): the first key of SHOP that is still open today."""
    env = os.environ if env is None else env
    known, today = rows(db_path), _utc(now).date().isoformat()
    for key in SHOP:
        old = known.get(key, {})
        if env.get(KEYS[key][0][0], '').strip() and (old.get('checked') != today or old.get('refused') == 1):
            return check(db_path, now, env, only=(key,), **stand_ins)
    return {}


def main(argv=None):
    found = check(only=[key for key in KEYS if key not in SHOP])
    import safety_shapes
    odd = [words for words in safety_shapes.daily().values() if words]      # the same services, one more harmless question a day
    print('Answers in a new form: ' + '; '.join(odd) if odd else 'Answers have the known form.')
    print('Keys checked: ' + (', '.join(f'{state} {sum(value == state for value in found.values())}' for state in ('ok', 'refused', 'unknown')) if found else 'none are set'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
