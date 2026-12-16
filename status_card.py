"""Small allowlisted facts for the alarm Worker's owner-only cached replies."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parent
IST = dt.timezone(dt.timedelta(minutes=330))
MAX_BYTES = 2048


def utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now).astimezone(dt.timezone.utc)


def owner_day(value):
    try:
        stamp = dt.datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return utc(stamp).astimezone(IST).date().isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


def query(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall() if conn else []
    except sqlite3.Error:
        return []


def snapshot(db_path=None, now=None, root=ROOT, health_path=None):
    import guardrails
    import state_store
    now = utc(now); today = owner_day(now.isoformat())
    database = Path(db_path or guardrails.DB_PATH).resolve()
    conn = None
    try:
        conn = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=1)
    except sqlite3.Error:
        pass
    try:
        listed = query(conn, 'SELECT listed_ts FROM listed_packs')
        built = query(conn, "SELECT ts FROM product_builds WHERE status='built'")
        waiting = query(conn, "SELECT a.status, COALESCE(d.status,'') FROM approvals a "
                        "LEFT JOIN product_deliveries d ON d.approval_id=a.id "
                        "WHERE a.kind='public_draft' AND (a.status='pending' OR "
                        "(a.status='approved' AND COALESCE(d.status,'') NOT IN ('ready','prepared'))) "
                        "ORDER BY a.ts,a.id LIMIT 3")
        if not query(conn, "SELECT name FROM sqlite_master WHERE type='table' AND name='product_deliveries'"):
            waiting = [(r[0], '') for r in query(conn, "SELECT status FROM approvals WHERE kind='public_draft' "
                       "AND status IN ('pending','approved') ORDER BY ts,id LIMIT 3")]
        settings = dict(query(conn, "SELECT key,value FROM gumroad_settings WHERE key IN ('enabled','probe','owner_off')"))
        board_open = query(conn, "SELECT COUNT(*) FROM agent_board_threads WHERE state IN ('open','awaiting_owner','working','exhausted')")
        board_questions = query(conn, "SELECT COUNT(*) FROM agent_board_posts WHERE kind='question'")
        board_owner = query(conn, "SELECT COUNT(*) FROM agent_board_threads WHERE state='needs_owner'")
        try:
            enabled = json.loads(settings.get('enabled', 'false')) is True
            probe = json.loads(settings.get('probe', '{}'))
            enabled = (enabled and isinstance(probe, dict) and probe.get('ok') is True
                       and json.loads(settings.get('owner_off', 'false')) is not True)
        except (ValueError, TypeError):
            enabled = False
    finally:
        if conn:
            conn.close()
    health = 'Robot record ledu'
    if health_path is None:
        import runtime_health
        health_path = runtime_health.state_path(str(database))
    try:
        record = json.loads(Path(health_path).read_text())
        if record.get('status') in ('success', 'failure'):
            health = 'Robot pani chestondi' if record['status'] == 'success' else 'Robot malli try chestondi'
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    labels = []
    for decision, delivery in waiting:
        labels.append('Draft approval kosam' if decision == 'pending' else
                      'Pack fix kosam' if delivery in ('failed', 'needs_fix', 'parked', 'stuck') else 'Pack build kosam')
    card = dict(version=1, listed=len(listed), built_today=sum(owner_day(r[0]) == today for r in built),
                listed_today=sum(owner_day(r[0]) == today for r in listed), health=health,
                storage=state_store.health_line(root), last_run=now.isoformat(timespec='seconds'),
                waiting=labels[:3], autolist=enabled,
                agent_counts=dict(open=board_open[0][0] if board_open else 0,
                                  questions=board_questions[0][0] if board_questions else 0,
                                  needs_owner=board_owner[0][0] if board_owner else 0))
    if len(json.dumps(card).encode()) > MAX_BYTES:
        raise ValueError('Status card exceeded its public contract')
    return card


def write(card, path):
    from atomic_state import write_bytes
    data = (json.dumps(card, sort_keys=True) + '\n').encode()
    if len(data) > MAX_BYTES:
        raise ValueError('Status card too large')
    write_bytes(Path(path), data)
    return Path(path)


def publish(card, call=None):
    import always_on
    reply = (call or always_on.call)('/status-card', card)
    return isinstance(reply, dict) and reply.get('ok') is True


def run(db_path=None, now=None, path=None, call=None):
    import chores
    chores.run(db_path=db_path, now=now)
    import agent_board
    agent_board.run(db_path=db_path, now=now)
    try:   # P3-E-1: weekly public trend scout; >= 25/35 topics become niche proposals in /list
        import trend_scout
        trend_scout.weekly(db_path, now)
        import earning_digest   # P3-F-1: once a month, 10 creator RSS feeds -> 5 free methods
        earning_digest.monthly(db_path, now)
    except Exception:
        pass   # one failing feed reader never stops the status card
    import niche_scout
    niche_scout.run(db_path=db_path, now=now)
    card = snapshot(db_path, now)
    if path is None:
        identity = hashlib.sha256(str(db_path or ROOT).encode()).hexdigest()[:12]
        path = Path(os.environ.get('RUNNER_TEMP') or tempfile.gettempdir()) / ('robot-status-card-' + identity + '.json')
    write(card, path)
    published = publish(card, call)
    # Proposal copy is private owner content; it never enters the status card.
    import always_on
    (call or always_on.call)('/niche-cards', dict(version=1, last_run=card['last_run'],
                                               proposals=niche_scout.pending_cards(db_path)))
    return dict(card=card, published=published)


def main():
    try:
        result = run()
        print('Status card: ' + ('Worker updated' if result['published'] else 'local card saved; optional endpoint unavailable'))
    except (OSError, ValueError, sqlite3.Error):
        print('Status card unavailable; next run retries')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
