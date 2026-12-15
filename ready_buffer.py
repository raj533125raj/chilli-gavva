"""Refill a four-pack reserve from owner-approved niche topics, without approvals."""
import datetime as dt
import json
from pathlib import Path

TARGET = 4
AGENTS = {'niche_budget_sheets': 'Budget Sheets Agent',
          'niche_freelancer_trackers': 'Freelancer Trackers Agent',
          'niche_adhd_planners': 'ADHD Planners Agent',
          'niche_planners_2027': '2027 Planners Agent',
          'niche_resume_bundle': 'Resume Bundle Agent',
          'niche_notion_templates': 'Notion Templates Agent'}


def ready_count(db_path=None, products_dir=None):
    import design_review
    import guardrails
    import product_builder as pb
    import sell_ready
    listed = {r[0] for r in design_review.live_packs(db_path)}
    count = 0
    for aid, _title, path in sell_ready.find_all_ready_packs(products_dir):
        saved = guardrails.get_approval(aid, db_path) if aid else None
        if not saved or saved['status'] != 'approved' or aid in listed or pb.is_held(aid, db_path):
            continue
        if sell_ready.evaluate_pack(path)['status'] == sell_ready.STATUS_SELLABLE:
            count += 1
            if count >= TARGET:
                break
    return count


def refill(db_path=None, products_dir=None, now=None):
    """Enqueue only the shortage; pending owner decisions cover it until decided.

    Topics must have source owner-niche (the existing approved niche proposal
    path). A rejected product is not retried; another unused approved topic can
    replace it. No topic, no invented draft. The owner still approves each pack.
    """
    import guardrails
    import niche_topics
    import product_pipeline as pipeline
    import workforce
    if not pipeline._allowed(db_path):
        return {'ready': 0, 'queued': 0, 'reason': 'owner controls'}
    ready = ready_count(db_path, products_dir)
    niche_topics.connect(db_path).close()
    workforce.connect(db_path).close()
    pipeline.connect(db_path).close()
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    with guardrails.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        pending = conn.execute("SELECT COUNT(*) FROM approvals a WHERE kind='public_draft' "
                               "AND status IN ('pending','approved') AND NOT EXISTS "
                               "(SELECT 1 FROM product_deliveries d WHERE d.approval_id=a.id "
                               "AND d.status IN ('ready','prepared','parked'))").fetchone()[0]
        tasks = conn.execute("SELECT COUNT(*) FROM tasks WHERE kind='draft' AND status IN ('queued','running')").fetchone()[0]
        room = max(0, TARGET - ready - pending - tasks)
        rows = conn.execute("SELECT niche,idea FROM niche_topics WHERE status='new' AND source='owner-niche' "
                            "ORDER BY ts,rowid").fetchall()
        queued = 0
        for niche, idea in rows:
            if queued >= room:
                break
            agent = AGENTS.get(niche)
            if not agent or workforce.off_limits(idea):
                continue
            topic = f'[{agent}] {idea}, sold on Gumroad as a digital download'
            conn.execute("INSERT INTO tasks(ts,kind,payload,priority) VALUES(?,'draft',?,2)",
                         (stamp, json.dumps({'agent': agent, 'topic': topic, 'buffer': True})))
            conn.execute("UPDATE niche_topics SET status='used',used_ts=? WHERE niche=? AND idea=?",
                         (stamp, niche, idea))
            queued += 1
    reason = 'ready' if ready >= TARGET else 'owner approval/build pending' if pending + tasks + queued else 'approved topics needed'
    return {'ready': ready, 'queued': queued, 'inflight': pending + tasks + queued, 'reason': reason}
