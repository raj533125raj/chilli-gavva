"""brain_memory.py - what the firm learned from every no (and every yes), and the five lessons that fit the next piece of work.

Sources: owner's rejects, council objections, pre-checks, stage gates, removed claims, buyer themes, repairs, sales. One row per lesson and
topic: seen again = stronger. The text search is SQLite's own (FTS5) over a temporary copy, so nothing about the saved format is new for older
code. A lesson fades with age, is refuted when work that followed it failed the same way, or when the owner says yes to what it forbids.
"""
import datetime as dt
import hashlib
import math
import re
import sqlite3

import brain_trace

LIMIT = 5
MAX_LESSONS = 2000
HALF_LIFE = 60           # days until a lesson counts half
FORGET_DAYS = 200
MAX_WORDS = 28
# Who may learn from whom: a lesson for the writer is also useful for the critic, but not for the scheduler.
READS = {'writer': ('writer', 'truth', 'compliance'), 'critic': ('writer', 'critic', 'truth'), 'why_us': ('writer', 'critic'), 'last_gate': ('writer', 'critic', 'truth'),
         'ranker': ('ranker', 'writer'), 'rivals': ('ranker', 'writer'), 'title': ('title', 'compliance'), 'doctor': ('doctor',), 'updater': ('updater', 'truth')}
_STOP = set('a an and are as at be by draft for from has in is it its missing no not of on or that the this to too was with your you v1 v2 v3 llm rules agent'.split())
# Outages, limits and other states of the robot are no lesson about the work.
_NO_LESSON = re.compile(r'(?i)\bai (?:is )?(?:down|answer|unavailable)|waiting|quota|timeout|not configured|killed|paused|owner decision|^ok$|no critical weak|meet quality|evaluation complete|'
                        r'no major fixes|unchanged|healed \d|weekly summary|reported to owner|copy and structure checks clean')


def _schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS brain_lessons(id INTEGER PRIMARY KEY, key TEXT UNIQUE, role TEXT NOT NULL, topic TEXT, lesson TEXT NOT NULL, source TEXT, '
                 "proof TEXT, first_ts TEXT, last_ts TEXT, seen INTEGER DEFAULT 1, helped INTEGER DEFAULT 0, hurt INTEGER DEFAULT 0, state TEXT DEFAULT 'on')")
    conn.execute('CREATE TABLE IF NOT EXISTS brain_lessons_used(item TEXT, lesson_id INTEGER, ts TEXT, done INTEGER DEFAULT 0, PRIMARY KEY(item, lesson_id))')
    return conn


def connect(db_path=None):
    return _schema(brain_trace.connect(db_path))


def words(text):
    return [w for w in re.findall(r'[a-z][a-z0-9]{2,}', str(text or '').lower()) if w not in _STOP]


def _plain(text):
    """One safe short sentence: no private value, no instruction to an AI, no numbers that belong to one draft only."""
    import injection_guard
    import secret_guard
    text = secret_guard.scrub_text(' '.join(str(text or '').split()))
    text = re.sub(r'\s*\((?:rewritten|v\d+[^)]*)\)|#\d+|\b\d+/\d+\b|https?://\S+|\S+@\S+', '', text).strip(' -;|')
    if len(text) < 6 or _NO_LESSON.search(text):
        return ''
    try:
        if injection_guard.scan_text(text):
            return ''
    except Exception:
        return ''
    return ' '.join(text.split()[:MAX_WORDS])


def topic_words(text):
    text = re.sub(r'(?i)^\s*(?:draft:|\[[^\]]*\])\s*', '', str(text or ''))
    return ' '.join(dict.fromkeys(words(text)))[:160]


def learn(role, topic, reason, source, proof='', db_path=None, now=None, conn=None):
    """Remember one reason. Returns the lesson id, or None when there is nothing to learn."""
    lesson, topic = _plain(reason), topic_words(topic)
    if not lesson:
        return None
    # the same reason about the same kind of work is one lesson that gets stronger
    key = hashlib.sha1('|'.join((role, ' '.join(sorted(set(words(re.sub(r'\d+', '', lesson))))[:12]), ' '.join(sorted(topic.split()[:4])))).encode()).hexdigest()[:20]
    own = conn is None
    conn = conn or connect(db_path)
    stamp = brain_trace.stamp(now)
    try:
        conn.execute("INSERT INTO brain_lessons(key,role,topic,lesson,source,proof,first_ts,last_ts) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                     "seen=seen+1, last_ts=MAX(last_ts,excluded.last_ts), proof=excluded.proof, state=CASE WHEN state='old' THEN 'on' ELSE state END",
                     (key, role, topic, lesson, source, str(proof)[:40], stamp, stamp))
        found = conn.execute('SELECT id FROM brain_lessons WHERE key=?', (key,)).fetchone()[0]
        if own:
            conn.commit()
        return found
    finally:
        if own:
            conn.close()


def _weight(row, today):
    age = max(0, (today - dt.date.fromisoformat(row['last_ts'][:10])).days)
    return 0.5 ** (age / HALF_LIFE) * (1 + math.log(row['seen'])) * (1 + row['helped']) / (1 + 2 * row['hurt'])


_MORE = re.compile(r'(?i)\b(?:too (?:few|short|thin|little|simple|small|cheap|empty)|not enough|missing|lacks?|needs? (?:more|an?|some)|no|add|more|longer|bigger|without)\b')
_LESS = re.compile(r'(?i)\b(?:too (?:many|long|much|complex|big|crowded|full|expensive|detailed)|remove|drop|cut|fewer|less|shorter|smaller|crowded)\b')
_THING = set('draft product buyer buyers page pages title description list text more less make adds needs too few many long short much'.split())


def against(one, other):
    """True when one lesson asks for more and the other for less of the same thing ("too few examples" - "too many examples")."""
    ways = [(bool(_MORE.search(t)), bool(_LESS.search(t))) for t in (one, other)]
    if ways[0] == ways[1] or not all(a != b for a, b in ways):
        return False                          # the same direction, or one that says both
    things = [{re.sub(r'(?:es|s)$', '', w) for w in words(_LESS.sub(' ', _MORE.sub(' ', t))) if w not in _THING} for t in (one, other)]
    named = [{re.sub(r'(?:es|s)$', '', w) for w in words(t)} & {'title', 'description', 'list', 'page', 'text'} for t in (one, other)]
    shared = things[0] & things[1]
    if not things[0] or not things[1]:        # "too long title" - "title too short": only the common thing is left
        return bool(named[0] & named[1])
    return things[0] == things[1] or len(shared) >= max(2, 0.5 * max(len(things[0]), len(things[1])))


def recall(role, work, db_path=None, now=None, limit=LIMIT):
    """The lessons that fit this work best: [{'id','lesson','date','proof','score','topic'}]"""
    wanted = list(dict.fromkeys(words(work)))[:40]
    if not wanted:
        return []
    today = brain_trace.utc(now).date()
    conn = connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        reads = READS.get(role, (role,))
        rows = {r['id']: r for r in conn.execute(f"SELECT * FROM brain_lessons WHERE state='on' AND role IN ({','.join('?' * len(reads))})", reads)}
        if not rows:
            return []
        conn.execute('CREATE VIRTUAL TABLE temp.brain_find USING fts5(topic, lesson, tokenize="porter ascii")')
        conn.executemany('INSERT INTO temp.brain_find(rowid,topic,lesson) VALUES(?,?,?)', [(i, r['topic'], r['lesson']) for i, r in rows.items()])
        hits = conn.execute('SELECT rowid, -bm25(brain_find, 3.0, 1.0) FROM temp.brain_find WHERE brain_find MATCH ?',
                            (' OR '.join(f'"{w}"' for w in wanted),)).fetchall()
    except sqlite3.Error:
        return []
    finally:
        conn.close()
    found, seen = [], set()
    for number, match in sorted(((i, (0.2 + max(0, m)) * _weight(rows[i], today)) for i, m in hits), key=lambda h: (-h[1], h[0])):
        kind = frozenset(words(rows[number]['lesson']))
        if any(len(kind & other) >= 0.7 * max(1, min(len(kind), len(other))) for other in seen):
            continue                                                             # the same advice in other words
        if any(against(rows[number]['lesson'], f['lesson']) for f in found):
            continue                                                             # the opposite of a stronger or newer lesson: never both at once
        seen.add(kind)
        row = rows[number]
        found.append(dict(id=number, lesson=row['lesson'], date=row['last_ts'][:10], proof=row['proof'], topic=row['topic'], score=round(match, 3), seen=row['seen'], role=row['role']))
        if len(found) >= limit:
            break
    return found


def used(item, found, db_path=None, now=None):
    """Remember which lessons a piece of work was given: harvest() later sees whether they helped."""
    if item is None or not found:
        return
    conn = connect(db_path)
    try:
        with conn:
            conn.executemany('INSERT OR IGNORE INTO brain_lessons_used(item,lesson_id,ts) VALUES(?,?,?)', [(str(item), f['id'], brain_trace.stamp(now)) for f in found])
    finally:
        conn.close()


def known_mistake(role, work, db_path=None, now=None, least=2):
    """For choosers without an AI: the lesson that already stopped nearly the same work (most topic words equal, seen often enough), else None."""
    mine = set(topic_words(work).split())
    for found in recall(role, work, db_path, now, limit=20):
        if found['role'] != role:
            continue
        other = set(found['topic'].split())
        if other and len(mine & other) >= 0.75 * min(len(mine), len(other)) and len(mine & other) >= 3 and found['seen'] >= least:
            return found
    return None


# ---- collecting, once a day -----------------------------------------------------------------------------------------------------------
def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except sqlite3.Error:
        return []                              # that part of the robot has not worked yet


def harvest(db_path=None, now=None):
    """Read what is new since the last time in every place where somebody said no, yes or bought. Returns the number of lessons touched."""
    marks = brain_trace.load('memory_marks', db_path, default={}) or {}
    conn, count, new = connect(db_path), 0, dict(marks)

    def take(name, sql, role, source, proof='draft #{}'):
        """sql gives (row number, topic, reason, id for the proof); only rows after the saved mark."""
        nonlocal count
        for number, topic, reason, item in _rows(conn, sql, (marks.get(name, 0),)):
            new[name] = max(new.get(name, 0), number)
            for part in re.split(r'\s*[;|]\s+', str(reason or ''))[:4]:
                count += learn(role, topic, part, source, proof.format(item), db_path, now, conn) is not None
    try:
        with conn:
            take('council', "SELECT c.id, a.title, c.reasons, a.id FROM council_debates c JOIN approvals a ON a.id=c.approval_id WHERE c.id>? AND "
                 "((c.stage='critic' AND c.verdict='FLAGGED') OR (c.stage='judge' AND c.verdict<>'PASS')) ORDER BY c.id LIMIT 500", 'writer', 'council')
            take('precheck', 'SELECT p.id, a.title, p.reasons, a.id FROM council_prechecks p JOIN approvals a ON a.id=p.approval_id WHERE p.id>? AND p.ok=0 ORDER BY p.id LIMIT 500', 'writer', 'pre-check')
            take('stage', 'SELECT s.id, a.title, s.reason, a.id FROM stage_gate_events s JOIN approvals a ON a.id=s.aid WHERE s.id>? AND s.ok=0 ORDER BY s.id LIMIT 500', 'truth', 'stage gate', 'pack #{}')
            take('claims', 'SELECT id, sentence, reason, id FROM claim_removals WHERE id>? ORDER BY id LIMIT 300', 'compliance', 'claim check', 'removed sentence')
            take('themes', "SELECT p.id, a.title, 'Buyers asked about ' || p.theme || ': ' || p.task, a.id FROM product_update_tasks p JOIN approvals a ON a.id=p.aid WHERE p.id>? ORDER BY p.id LIMIT 100", 'updater', 'buyers', 'pack #{}')
            take('doctor', "SELECT id, step || ' ' || COALESCE(error_class,''), COALESCE(diagnosis,'') || ': ' || COALESCE(remedy,''), id FROM doctor_cases WHERE id>? ORDER BY id LIMIT 200", 'doctor', 'doctor', 'case {}')
            decided = _rows(conn, "SELECT id, title, status, COALESCE(reason,''), decided_ts FROM approvals WHERE kind='public_draft' AND status IN ('approved','rejected') AND decided_ts>? ORDER BY decided_ts LIMIT 500",
                            (marks.get('decided', ''),))
            for aid, title, status, reason, when in decided:
                new['decided'] = max(new.get('decided', ''), when)
                code = brain_trace.code(reason)
                if status == 'rejected':
                    count += learn('ranker', title, reason, 'owner', f'draft #{aid}', db_path, now, conn) is not None
                for lesson_id, lesson in _rows(conn, 'SELECT l.id, l.lesson FROM brain_lessons_used u JOIN brain_lessons l ON l.id=u.lesson_id WHERE u.item=? AND u.done=0', (str(aid),)):
                    if status == 'approved':
                        conn.execute('UPDATE brain_lessons SET helped=helped+1 WHERE id=?', (lesson_id,))
                    elif code and brain_trace.code(lesson) == code:
                        conn.execute('UPDATE brain_lessons SET hurt=hurt+1 WHERE id=?', (lesson_id,))
                conn.execute('UPDATE brain_lessons_used SET done=1 WHERE item=?', (str(aid),))
                if status == 'approved':       # the owner wants what an old owner lesson forbids: his newest word counts
                    mine = set(topic_words(title).split())
                    for lesson_id, topic in _rows(conn, "SELECT id, topic FROM brain_lessons WHERE role='ranker' AND state='on'"):
                        other = set(topic.split())
                        if len(mine & other) >= 0.8 * max(1, len(mine | other)):
                            conn.execute("UPDATE brain_lessons SET state='refuted' WHERE id=?", (lesson_id,))
            _fade(conn, now)
    finally:
        conn.close()
    brain_trace.save('memory_marks', new, db_path, now)
    brain_trace.note('feedback', True, db_path=db_path, now=now)
    return count


def _fade(conn, now):
    old = brain_trace.stamp(brain_trace.utc(now) - dt.timedelta(days=FORGET_DAYS))
    conn.execute("UPDATE brain_lessons SET state='refuted' WHERE state='on' AND hurt>=3 AND hurt>2*helped")
    conn.execute('DELETE FROM brain_lessons WHERE last_ts<?', (old,))
    conn.execute('DELETE FROM brain_lessons_used WHERE ts<?', (old,))
    conn.execute('DELETE FROM brain_lessons WHERE id IN (SELECT id FROM brain_lessons ORDER BY last_ts DESC, id DESC LIMIT -1 OFFSET ?)', (MAX_LESSONS,))


def numbers(db_path=None):
    conn = connect(db_path)
    try:
        return dict(conn.execute('SELECT state, COUNT(*) FROM brain_lessons GROUP BY state'))
    finally:
        conn.close()
