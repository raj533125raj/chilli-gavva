"""Optional setup facts are shown only inside Sunday's existing card/details."""
import json
import os
import sqlite3
from pathlib import Path

import guardrails
import notification_hours


def value(db_path,table,key):
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return None
    try:
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
            row=conn.execute('SELECT value FROM '+table+' WHERE key=?',(key,)).fetchone()
        if row:
            try:return json.loads(row[0])
            except (ValueError,TypeError):return row[0]
    except sqlite3.Error:pass
    return None


def lines(db_path=None,now=None,env=None):
    if notification_hours.local_now(now).weekday()!=6:return []
    env=os.environ if env is None else env
    result=[]
    if value(db_path,'worker_deploy_state','status')=='permission_needed' or not env.get('CF_API_TOKEN'):
        result.append('Optional: Door bell update — Cloudflare token ki Workers Scripts:Edit permission ivvandi')
    if not env.get('OPENROUTER_API_KEY'):result.append('Optional: OpenRouter setup')
    if not env.get('FREELLMAPI_KEY'):result.append('Optional: FreeLLMAPI setup')
    if value(db_path,'gumroad_settings','optional:pinterest') is not True and not env.get('PINTEREST_ACCESS_TOKEN'):
        ready=ready_pins(db_path)
        result.append('Optional: Pinterest setup'+(f' ({ready} Pins ready files)' if ready else ''))
    if value(db_path,'gumroad_settings','affiliate_owner_done') is not True and value(db_path,'gumroad_settings','enabled') is True:
        result.append('Optional: Gumroad affiliates (docs/AFFILIATE-TENGLISH.md)')
    if not value(db_path,'gumroad_settings','google_site_verification') and not value(db_path,'gumroad_settings','google_site_file'):
        result.append('Optional: Google code setup')
    return result


def ready_pins(db_path=None):
    """Pins the marketing team saved as ready files (no Pinterest token yet)."""
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return 0
    try:
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
            return conn.execute("SELECT COUNT(*) FROM marketing_jobs WHERE cube='pinterest' AND state='done' "
                                "AND detail LIKE 'ready file%'").fetchone()[0]
    except sqlite3.Error:
        return 0


def summary(db_path=None,now=None,env=None):
    return '; '.join(lines(db_path,now,env))
