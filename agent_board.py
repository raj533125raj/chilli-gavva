"""Private bounded work-item discussions, fed by real council/build DB events."""
import hashlib
import json
from pathlib import Path
import sqlite3

import guardrails
from status_card import query, utc

MAX_ROUNDS = 3


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.executescript('''
      CREATE TABLE IF NOT EXISTS agent_board_events(source TEXT PRIMARY KEY,aid INTEGER,stage TEXT,author TEXT,text TEXT,ts TEXT,seen INTEGER DEFAULT 0);
      CREATE TABLE IF NOT EXISTS agent_board_threads(item TEXT PRIMARY KEY,aid INTEGER,owner TEXT,round INTEGER DEFAULT 0,state TEXT DEFAULT 'open',task_id INTEGER,notified INTEGER DEFAULT 0);
      CREATE TABLE IF NOT EXISTS agent_board_posts(id INTEGER PRIMARY KEY,item TEXT,round INTEGER,author TEXT,kind TEXT,text TEXT,source TEXT UNIQUE,ts TEXT);
    ''')
    return conn


def install_hooks(db_path=None):
    import product_builder
    import product_council
    product_council.connect(db_path).close(); product_builder.connect(db_path).close()
    with connect(db_path) as conn:
        # One database hook per event source, without changing another worker's
        # Python files. INSERT OR REPLACE builds use the insert hook as well.
        conn.execute("CREATE TRIGGER IF NOT EXISTS cx19_council_board AFTER INSERT ON council_debates WHEN NEW.approval_id IS NOT NULL AND NEW.stage='council_summary' AND NEW.verdict IN ('RETRY','REJECT','NEEDS YOU') BEGIN INSERT OR IGNORE INTO agent_board_events(source,aid,stage,author,text,ts) VALUES('council:'||NEW.id,NEW.approval_id,'draft','council',substr(NEW.reasons,1,500),NEW.ts); END")
        for operation in ('INSERT', 'UPDATE'):
            conn.execute(f"CREATE TRIGGER IF NOT EXISTS cx19_builder_board_{operation.lower()} AFTER {operation} ON product_builds WHEN NEW.status IN ('failed','needs_fix','stuck') BEGIN INSERT OR IGNORE INTO agent_board_events(source,aid,stage,author,text,ts) VALUES('builder:'||NEW.approval_id||':'||NEW.tries||':'||NEW.ts,NEW.approval_id,'pack','builder',substr(NEW.note,1,500),NEW.ts); END")
        # Capture failures already present before the first installation, but
        # only the latest council summary and the current build failure.
        conn.execute("INSERT OR IGNORE INTO agent_board_events(source,aid,stage,author,text,ts) SELECT 'council:'||id,approval_id,'draft','council',substr(reasons,1,500),ts FROM council_debates WHERE stage='council_summary' AND verdict IN ('RETRY','REJECT','NEEDS YOU') AND id IN (SELECT MAX(id) FROM council_debates WHERE stage='council_summary' GROUP BY approval_id)")
        conn.execute("INSERT OR IGNORE INTO agent_board_events(source,aid,stage,author,text,ts) SELECT 'builder:'||approval_id||':'||tries||':'||ts,approval_id,'pack','builder',substr(note,1,500),ts FROM product_builds WHERE status IN ('failed','needs_fix','stuck')")


def post(aid, author, text, source, db_path=None, stage='draft', now=None):
    import secret_guard
    if author not in ('council', 'builder', 'writer', 'Orchestrator') or stage not in ('draft', 'pack'):
        raise ValueError('Unknown board participant or work item')
    if type(aid) is not int or aid <= 0 or not guardrails.get_approval(aid, db_path):
        raise ValueError('Work item not found')
    item, owner = stage + ':' + str(aid), 'writer' if stage == 'draft' else 'builder'
    text = secret_guard.scrub_text(str(text))[:500].strip()
    if not text:
        raise ValueError('Question text required')
    with connect(db_path) as conn:
        conn.execute('INSERT OR IGNORE INTO agent_board_threads(item,aid,owner) VALUES(?,?,?)', (item, aid, owner))
        row = conn.execute('SELECT round,state FROM agent_board_threads WHERE item=?', (item,)).fetchone()
        if row[1] in ('resolved', 'decided', 'needs_owner') or conn.execute('SELECT 1 FROM agent_board_posts WHERE source=?', (source,)).fetchone():
            return None
        if row[0] >= MAX_ROUNDS:
            conn.execute("UPDATE agent_board_threads SET state='exhausted' WHERE item=?", (item,))
            return None
        number = row[0] + 1
        conn.execute("UPDATE agent_board_threads SET round=?,state='awaiting_owner',task_id=NULL WHERE item=?", (number, item))
        conn.execute("INSERT INTO agent_board_posts(item,round,author,kind,text,source,ts) VALUES(?,?,?,'question',?,?,?)",
                     (item, number, author, text, source, utc(now).isoformat()))
    return item


def answer(item, actor, text, db_path=None, now=None, state='working', task_id=None):
    import secret_guard
    if state not in ('working', 'resolved', 'decided', 'needs_owner'):
        raise ValueError('Invalid board decision')
    with connect(db_path) as conn:
        row = conn.execute('SELECT owner,round,state FROM agent_board_threads WHERE item=?', (item,)).fetchone()
        if not row or actor not in (row[0], 'Orchestrator'):
            raise ValueError('Only the item owner or Orchestrator can answer')
        if row[2] in ('resolved', 'decided') or (row[2] == 'needs_owner' and
                not (actor == 'Orchestrator' and state in ('resolved', 'decided'))):
            return False
        conn.execute("INSERT INTO agent_board_posts(item,round,author,kind,text,ts) VALUES(?,?,?,'answer',?,?)",
                     (item, row[1], actor, secret_guard.scrub_text(str(text))[:500], utc(now).isoformat()))
        conn.execute('UPDATE agent_board_threads SET state=?,task_id=? WHERE item=?', (state, task_id, item))
    return True


def counts(db_path=None):
    with connect(db_path) as conn:
        return dict(open=conn.execute("SELECT COUNT(*) FROM agent_board_threads WHERE state IN ('open','awaiting_owner','working','exhausted')").fetchone()[0],
                    questions=conn.execute("SELECT COUNT(*) FROM agent_board_posts WHERE kind='question'").fetchone()[0],
                    needs_owner=conn.execute("SELECT COUNT(*) FROM agent_board_threads WHERE state='needs_owner'").fetchone()[0])


def run(db_path=None, now=None, take_actions=True):
    now = utc(now)
    install_hooks(db_path)
    with connect(db_path) as conn:
        events = conn.execute('SELECT source,aid,stage,author,text FROM agent_board_events WHERE seen=0 ORDER BY ts,source LIMIT 100').fetchall()
    for source, aid, stage, author, text in events:
        if guardrails.get_approval(aid, db_path) and text:
            post(aid, author, text, source, db_path, stage, now)
        with connect(db_path) as conn:
            conn.execute('UPDATE agent_board_events SET seen=1 WHERE source=?', (source,))
    with connect(db_path) as conn:
        threads = conn.execute("SELECT item,aid,owner,round,state,task_id FROM agent_board_threads WHERE state IN ('open','awaiting_owner','working','exhausted','needs_owner')").fetchall()
    for item, aid, owner, number, state, task_id in threads:
        approval = guardrails.get_approval(aid, db_path)
        with connect(db_path) as conn:
            ready = query(conn, "SELECT status FROM product_deliveries WHERE approval_id=? AND status IN ('ready','prepared')", (aid,)) if owner == 'builder' else query(conn, "SELECT verdict FROM council_debates WHERE approval_id=? AND stage='council_summary' ORDER BY id DESC LIMIT 1", (aid,))
            text = conn.execute("SELECT text FROM agent_board_posts WHERE item=? AND kind='question' ORDER BY id DESC LIMIT 1", (item,)).fetchone()[0]
            task = query(conn, 'SELECT status,error FROM tasks WHERE id=?', (task_id,)) if task_id else []
        if ready and (owner == 'builder' or ready[0][0] == 'PASS'):
            answer(item, 'Orchestrator', 'Verified work-item quality result is ready', db_path, now, 'resolved')
            continue
        if approval and (approval['status'] == 'rejected' or (owner == 'writer' and approval['status'] == 'approved')):
            answer(item, 'Orchestrator', 'Existing owner decision retained', db_path, now, 'decided')
            continue
        if state == 'needs_owner':
            continue
        if state == 'exhausted':
            if approval and approval['status'] == 'pending':
                guardrails.decide(aid, False, db_path, reason='Three agent repair rounds failed quality checks')
                answer(item, 'Orchestrator', 'Rejected after three unsuccessful quality rounds', db_path, now, 'decided')
            else:
                answer(item, 'Orchestrator', 'Three repair rounds exhausted; owner choice required', db_path, now, 'needs_owner')
            continue
        if not take_actions or guardrails.is_paused(db_path) or guardrails.is_killed():
            continue
        if state == 'working':
            if task and task[0][0] == 'failed':
                post(aid, owner, 'Repair task failed: ' + str(task[0][1] or 'no result'), 'task:' + str(task_id), db_path,
                     'draft' if owner == 'writer' else 'pack', now)
            continue
        if owner == 'writer' and approval and approval['status'] == 'pending':
            import workforce
            task_id = workforce.enqueue('rewrite', {'approval_id': aid, 'topic': approval['title'], 'issues': [text], 'retries': number}, db_path=db_path)
            answer(item, owner, 'Queued rewrite task ' + str(task_id), db_path, now, task_id=task_id)
        elif owner == 'builder' and approval and approval['status'] == 'approved':
            import product_pipeline
            with product_pipeline.connect(db_path) as conn:
                conn.execute("INSERT INTO product_deliveries(approval_id,status,force_fallback,reason) VALUES(?,'needs_fix',1,'Agent board requests deterministic spec') ON CONFLICT(approval_id) DO UPDATE SET force_fallback=1 WHERE status NOT IN ('ready','prepared')", (aid,))
            answer(item, owner, 'Requested deterministic spec through the existing guarded builder', db_path, now)
    with connect(db_path) as conn:
        new = conn.execute("SELECT item,aid FROM agent_board_threads WHERE state='needs_owner' AND notified=0").fetchall()
    if new:
        import message_diet
        ids = ', '.join('#' + str(row[1]) for row in new[:3])
        accepted = message_diet.enqueue('Agent board: Pack ' + ids + ' ki owner choice kavali.\nNext: /view '
                                       + str(new[0][1]) + ' pampandi; Pack chudandi.',
                                       db_path, now, group='Agent board: owner choice kavali')
        if accepted:
            with connect(db_path) as conn:
                conn.executemany('UPDATE agent_board_threads SET notified=1 WHERE item=?', [(row[0],) for row in new[:3]])
    return counts(db_path)
