"""brain_manager.py - the pipeline manager plans every run: what brings the next listing or repair fastest, and what the free AI calls still allow.

The queue works deepest first (review and rewrite, then draft, then research); work without AI (packing, pictures) has its own step beside it.
Tried and taken back on 28 December 2026: holding ideas until today's calls can carry them to their review. In 8 simulated days with 14 calls a day
the shop got 10 listings instead of 13, because an idea without calls is written by the ready-made writer anyway. So the plan holds nothing.
"""
import json

import brain_trace

COST = 8                                       # AI calls of one idea until its review is done, until the diary knows better
REVIEW = 4                                     # calls of one waiting review or rewrite


def cost(db_path=None, now=None):
    """Median number of AI calls that a draft of the last 14 days really took."""
    rows = brain_trace._ask("SELECT COUNT(*) FROM brain_trace WHERE company<>'' AND ts>=? AND item GLOB '[0-9]*' GROUP BY item ORDER BY 1", (brain_trace._since(14, now),), db_path)
    return max(3, min(15, rows[len(rows) // 2][0])) if len(rows) >= 5 else COST


def queue(db_path=None):
    """[(id, kind)] of the waiting product work, deepest first."""
    import supply
    import workforce
    with workforce.connect(db_path) as conn:
        rows = conn.execute("SELECT id,kind,payload FROM tasks WHERE status='queued' AND kind IN ('review','rewrite','draft','research') ORDER BY priority,id").fetchall()
    return [(number, kind) for number, kind, payload in rows if '"not_before"' not in (payload or '') or supply.due(json.loads(payload))]


def shelf_short(db_path=None):
    """Like supply.short, but a pack that the shop check holds back is no stock: six of them made the shelf look full, and nothing new started."""
    import guardrails
    import ready_buffer
    import supply
    try:
        with guardrails.connect(db_path) as conn:
            held = conn.execute("SELECT COUNT(*) FROM gumroad_settings WHERE key LIKE 'truth_hold_%' AND value LIKE '{%reasons%' AND CAST(substr(key,12) AS INTEGER) "
                                "IN (SELECT id FROM approvals WHERE kind='public_draft' AND status='approved')").fetchone()[0]
    except Exception:
        held = 0                    # no shop table yet
    try:
        return supply.shelf(db_path) - held < ready_buffer.TARGET + supply.daily_limit(db_path)
    except Exception:
        return False


def spare_idea(db_path=None, now=None):
    """Nobody has work and no AI finds a new idea: start one proven recipe that nobody used yet, while today still has room.
    Only with the ready-made way ON (/cube ready on). It takes the normal road: research, Draft, council, checker, 24 hours."""
    import brain_gate
    import brain_rights
    import draft_writer
    import guardrails
    import supply
    import workforce
    if not (brain_gate.is_on(db_path) and supply.room_today(db_path, now) and shelf_short(db_path)
            and workforce.active_draft_backlog(db_path) < workforce.MAX_PENDING_APPROVALS and brain_rights.may('manager', 'queue_work', None, db_path)):
        return ''
    topic, _, _ = draft_writer.spare_draft(db_path, None, now)
    if topic:
        workforce.enqueue('research', {'topic': topic}, priority=5, db_path=db_path)
    return topic or ''


def plan(db_path=None, now=None):
    """What this run does first, what runs beside it, and for how many ideas today's calls still last. Saved for the owner's page."""
    import guardrails
    import supply
    calls = max(0, guardrails.daily_cap(db_path) - guardrails.calls_today(db_path))
    waiting = [kind for _, kind in queue(db_path)]
    open_work, ideas = sum(k in ('review', 'rewrite') for k in waiting), sum(k in ('draft', 'research') for k in waiting)
    each = cost(db_path, now)
    fit = max(0, calls - REVIEW * open_work) // each
    result = {'calls': calls, 'cost': each, 'first': 'review' if open_work else 'draft' if 'draft' in waiting else 'research' if ideas else 'nothing',
              'later': max(0, ideas - fit), 'beside': ['pack', 'pictures', 'listing check'] if supply.shelf(db_path) or open_work else ['new ideas']}
    if not ideas and not open_work:
        spare = spare_idea(db_path, now)
        if spare:
            result.update(first='research', spare=spare)
    brain_trace.save('manager_plan', result, db_path, now)
    brain_trace.note('manager', True, None, db_path=db_path, now=now)
    return result


def line(db_path=None):
    """The last plan in one owner line."""
    got = brain_trace.load('manager_plan', db_path, max_days=2)
    if not got:
        return 'Manager plan inka ledu.'
    words = {'review': 'mundu review', 'draft': 'mundu kotha Draft', 'research': 'mundu kotha idea', 'nothing': 'pani emi waiting ledu'}
    return f"Manager: {words[got['first']]}, AI calls migilinavi {got['calls']}" + (f", {got['later']} ideas AI lekunda." if got['later'] else '.')
