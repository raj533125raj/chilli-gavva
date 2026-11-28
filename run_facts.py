"""Read measured robot run timestamps without creating or changing the ledger."""
import datetime as dt
import json
from pathlib import Path
import sqlite3
import guardrails


def latest(db_path=None, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:now=now.replace(tzinfo=dt.timezone.utc)
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return None
    facts=[]
    try:
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
            queries=(
                ("SELECT value FROM telegram_state WHERE key IN ('last_successful_run','last_success_at')",'successful run ledger'),
                ("SELECT value FROM telegram_state WHERE key='last_cloud_run_ts'",'run ledger'),
                ('SELECT MAX(stamp) FROM promise_cycles','build run ledger'),
                ("SELECT MAX(ts) FROM heartbeat WHERE name='worker'",'worker ledger'),
                ("SELECT MAX(finished_ts) FROM tasks WHERE status='done'",'task ledger'),
            )
            for query,source in queries:
                try:rows=conn.execute(query).fetchall()
                except sqlite3.Error:continue
                for (raw,) in rows:
                    try:
                        if not raw:continue
                        try:value=json.loads(raw)
                        except (ValueError,TypeError):value=raw
                        stamp=(dt.datetime.fromtimestamp(value,dt.timezone.utc) if isinstance(value,(int,float)) else
                               dt.datetime.fromisoformat(str(value).replace('Z','+00:00')))
                        if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=dt.timezone.utc)
                        if stamp<=now:facts.append((stamp,source))
                    except (ValueError,TypeError,OverflowError,OSError):continue
    except sqlite3.Error:return None
    return max(facts,key=lambda row:row[0]) if facts else None
