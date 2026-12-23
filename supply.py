"""supply.py - spread new Drafts over the days (S1-A-2). Decides only HOW MANY ideas start; it approves nothing.

The 24-hour rule (auto_approve) approves at most `daily_limit` Drafts a UTC day and rejects the others of that day.
Before, one night could make eight Drafts (six were lost to the limit) and the next nights none. Now:
  - a short shelf starts more ideas, a full shelf the usual three,
  - once enough good Drafts wait for the same decision day, the other ideas wait in the queue for the next day.
No rule, score, cap or owner decision is changed here.
"""
import datetime as dt
import json

SPARE = 0            # a Draft is reviewed before the next idea starts, so a refused one frees its place at once
PICK_SHORT = 6       # ideas for one night while the shelf is short


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.astimezone(dt.timezone.utc) if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def daily_limit(db_path=None):
    import auto_approve
    return max(1, int(auto_approve.effective_settings(db_path).get('daily_limit') or auto_approve.DEFAULT_DAILY_LIMIT))


def good_today(db_path=None, now=None, exclude=None):
    """Waiting product Drafts of this UTC day (all decided on the same later day) that nothing has refused yet."""
    import auto_approve
    import guardrails
    day, threshold, count = _utc(now).date(), auto_approve.effective_settings(db_path)['threshold'], 0
    for row in guardrails.pending(db_path):
        item = guardrails.get_approval(row['id'], db_path)
        if not item or item['id'] == exclude or item.get('status') != 'pending' or not auto_approve.is_product_draft(item):
            continue
        made = auto_approve._parse_item_time(item.get('ts'))
        if not made or _utc(made).date() != day:
            continue
        review = item.get('review') or ''
        if review and (auto_approve.checker_blocks(review) or auto_approve.get_draft_score(item, db_path) < threshold):
            continue
        if auto_approve.is_similar_to_recent_draft(f"{item.get('title') or ''} {item.get('payload') or ''}", item['id'],
                                                   db_path, _utc(now))[0]:
            continue   # an edition of a decided Draft: only the owner can approve it, so it holds no place
        count += 1
    return count


def room_today(db_path=None, now=None, spare=SPARE):
    """How many more Drafts of today can still be approved on their decision day."""
    return max(0, daily_limit(db_path) + spare - good_today(db_path, now))


def shelf(db_path=None):
    """Packs with a finished kit that are not listed yet (from the database; no file is opened)."""
    import product_pipeline
    import tg_listed
    listed = set(tg_listed.listed_ids(db_path))
    with product_pipeline.connect(db_path) as conn:
        rows = conn.execute("SELECT d.approval_id FROM product_deliveries d JOIN approvals a ON a.id=d.approval_id "
                            "WHERE d.status IN ('ready','prepared') AND a.status='approved'").fetchall()
    return sum(aid not in listed for (aid,) in rows)


def short(db_path=None):
    """True while the shelf holds less than the reserve plus one day of listings."""
    import ready_buffer
    try:
        return shelf(db_path) < ready_buffer.TARGET + daily_limit(db_path)
    except Exception:
        return False   # not readable: the usual three ideas


def waiting_ideas(db_path=None):
    """Niche ideas already in the queue (research or draft, not started or kept for tomorrow)."""
    import niche_topics
    import workforce
    with workforce.connect(db_path) as conn:
        rows = conn.execute("SELECT payload FROM tasks WHERE kind IN ('research','draft') AND status='queued'").fetchall()
    return sum(bool(niche_topics.split_topic(json.loads(p or '{}').get('topic', ''))) for (p,) in rows)


def tonight(db_path=None):
    """How many new ideas the night starts: None = the usual three; a short shelf fills up to PICK_SHORT."""
    return max(0, PICK_SHORT - waiting_ideas(db_path)) if short(db_path) else None


def tomorrow(task, db_path=None, now=None):
    """Keep a niche idea for the next decision day when today is full. None when this task must run now."""
    import niche_topics
    payload = task.get('payload') or {}
    if payload.get('buffer') or payload.get('service_request_id') or not niche_topics.split_topic(payload.get('topic', '')):
        return None
    if room_today(db_path, now):
        return None
    start = dt.datetime.combine(_utc(now).date() + dt.timedelta(days=1), dt.time(0), dt.timezone.utc)
    return {'summary': 'Ee roju ki saripada Drafts unnayi; ee idea repu Draft avutundi.',
            'next': [{'kind': task['kind'], 'payload': dict(payload, not_before=start.isoformat())}]}


def due(payload, now=None):
    """False while an idea waits for its day (an unreadable date never blocks a task)."""
    stamp = (payload or {}).get('not_before')
    try:
        return not stamp or _utc(dt.datetime.fromisoformat(stamp)) <= _utc(now)
    except (TypeError, ValueError):
        return True
