"""CXLA-2: the Marketing Captain — picks today's jobs for every LISTED product across the channel cubes.

  plan_day   newest listings first (last 7 days), then best-selling, then older listings; every switched-on
             cube gets jobs up to its free daily limit (one job per product per cube per day)
  run_day    plans (once per day) and runs the planned jobs through the cube runners, under the kill switch
  plan_week  on Sunday: what the team did in the last 7 days and the most each cube can do next week
  evening_line / week_line   the short owner lines for the evening card

    python3 -m marketing.captain            # plan + run today (used by the cloud cycle)
    python3 -m marketing.captain --plan     # show today's plan only
"""
import argparse
import datetime as dt
import json
import sys

from marketing import team

NEW_DAYS = 7
SKIP_IN_LINE = ('captain', 'analytics')


def _now(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def today(now=None):
    import gumroad_autolist
    return gumroad_autolist.local_day(_now(now))


def is_sunday(now=None):
    import notification_hours
    return notification_hours.local_now(_now(now)).weekday() == 6


def allowed(db_path=None):
    import cycle_safety
    import guardrails
    return guardrails.automation_allowed(db_path) and not cycle_safety.paused(db_path) and team.is_on('captain', db_path)


def products(db_path=None, now=None):
    """Listed paid products in Captain order: new (<= 7 days) newest first, then best-selling, then newest."""
    import gumroad_sales
    import tg_listed
    sold = {}
    for row in gumroad_sales.counts(db_path):
        sold[row['id']] = sold.get(row['id'], 0) + int(row['sales'] or 0)
    cutoff = (_now(now) - dt.timedelta(days=NEW_DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')
    items = [dict(item, sales=sold.get(item['id'], 0)) for item in tg_listed.all_listed(db_path)]
    fresh = sorted((p for p in items if (p['listed_ts'] or '') >= cutoff), key=lambda p: (p['listed_ts'], p['id']), reverse=True)
    older = [p for p in items if p not in fresh]
    older.sort(key=lambda p: (p['listed_ts'] or '', p['id']), reverse=True)
    older.sort(key=lambda p: p['sales'], reverse=True)
    try:   # COC-1: among packs with the same sales, in-season packs (fixed calendar) get the jobs first
        import season
        older.sort(key=lambda p: (-p['sales'], not season.in_season(p.get('title', ''), _now(now))))
        older = season.peak_first(older, lambda p: p.get('title', ''), _now(now))   # CUJ-1: Jan-Mar peaks first
    except Exception:
        pass
    return fresh + older


def context(db_path=None, products_dir=None, now=None):
    return {'db_path': db_path, 'products_dir': products_dir, 'now': _now(now), 'day': today(now),
            'sunday': is_sunday(now), 'cache': {}}


def daily_limit(cube_id, db_path=None, now=None):
    """The cube's free daily limit, adjusted by the Captain's weekly channel decision (never above the card)."""
    base = team.limit(cube_id)
    try:
        from marketing import decisions
    except ImportError:
        return base
    return decisions.adjusted_limit(cube_id, base, db_path, now)


def plan_day(db_path=None, products_dir=None, now=None, ctx=None):
    """Plan today's jobs once (idempotent for the day). Returns today's jobs."""
    from marketing import runners
    ctx = ctx or context(db_path, products_dir, now)
    day = ctx['day']
    existing = team.jobs(day, db_path)
    if not allowed(db_path):
        return existing
    ordered = products(db_path, now)
    if existing:
        # CNC-2: a pack listed AFTER today's plan (autolist runs later in the day) gets its launch jobs today
        # too: only products with no job today are added, within each cube's remaining daily limit.
        seen = {row['aid'] for row in existing if row['cube'] != 'captain'}
        cutoff = (_now(now) - dt.timedelta(days=NEW_DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')
        late = [p for p in ordered if p['id'] not in seen and (p.get('listed_ts') or '') >= cutoff]
        if not late:
            return existing
        for cube_id in team.ORDER[1:]:
            spec = runners.RUNNERS.get(cube_id)
            if spec is None or not team.is_on(cube_id, db_path) or team.load_card(cube_id)['scope'] == 'global':
                continue
            count = sum(1 for row in existing if row['cube'] == cube_id)
            cap = daily_limit(cube_id, db_path, now)
            for product in late:
                if count >= cap:
                    break
                for job in (spec['wants'](product, ctx) or [])[:1]:
                    if team.add_job(day, cube_id, product['id'], job, db_path, now):
                        count += 1
        return team.jobs(day, db_path)
    planned = {}
    for cube_id in team.ORDER[1:]:
        spec = runners.RUNNERS.get(cube_id)
        if spec is None or not team.is_on(cube_id, db_path):
            continue
        cap = daily_limit(cube_id, db_path, now)
        scope = team.load_card(cube_id)['scope']
        count = 0
        targets = [None] if scope == 'global' else ordered
        for product in targets:
            if count >= cap:
                break
            wanted = spec['wants'](product, ctx) or []
            for job in (wanted if scope == 'global' else wanted[:1]):
                if count >= cap:
                    break
                if team.add_job(day, cube_id, 0 if product is None else product['id'], job, db_path, now):
                    count += 1
        if count:
            planned[cube_id] = count
    summary = ', '.join(team.unit_text(cube, n) for cube, n in planned.items()) or 'no jobs'
    try:   # CND-1: keep every listed pack's 7-day first-week plan (switched-ON free channels only)
        from marketing import first_week
        first_week.save(db_path, now, ctx.get('env'), ctx)
    except Exception:
        pass
    team.add_job(day, 'captain', 0, 'plan', db_path, now)
    team.finish(day, 'captain', 0, 'plan', 'done', f'{len(ordered)} listed: {summary}', db_path, now)
    if ctx['sunday']:
        plan_week(db_path, products_dir, now, ctx)
    return team.jobs(day, db_path)


RUNNING = 'captain_running'


def run_day(db_path=None, products_dir=None, now=None, ctx=None):
    """Plan if needed, then run every still-planned job of today. Returns {state: count} of this run."""
    from marketing import runners
    ctx = ctx or context(db_path, products_dir, now)
    result = {}
    import gumroad_autolist as auto
    cut = auto.get(RUNNING, None, db_path)   # lead push146: a job that was still running when the workflow's 300 seconds were over
    for job in plan_day(db_path, products_dir, now, ctx):
        if job['state'] != 'planned' or job['cube'] == 'captain':
            continue
        name = [job['day'], job['cube'], job['aid'], job['job']]
        if not allowed(db_path):
            break  # kill switch / pause / Captain OFF in the middle of a run stops the rest
        if not team.is_on(job['cube'], db_path):
            state, detail = 'skipped', 'cube OFF'
        elif cut == name:
            state, detail = 'failed', 'cut by the time limit of the step'   # not again today: it cut every later run too
        else:
            auto.put(RUNNING, name, db_path)
            print(f"Marketing job: {job['cube']} {job['job']} #{job['aid']}", flush=True)
            try:
                state, detail = runners.RUNNERS[job['cube']]['run'](job, ctx)
            except Exception as exc:  # one broken cube never stops the others; the reason is kept privately
                state, detail = 'failed', type(exc).__name__ + ': ' + str(exc)[:200]
        team.finish(job['day'], job['cube'], job['aid'], job['job'], state, detail, db_path, now)
        auto.put(RUNNING, None, db_path)
        result[state] = result.get(state, 0) + 1
    if is_sunday(now) and allowed(db_path):
        try:   # P4-H-1: right hand proposes one improvement, left hand dry-runs it on a copy (proposal only)
            from marketing import hands
            hands.weekly(db_path, products_dir, now)
        except Exception:
            pass
    return result


# ---- owner lines ---------------------------------------------------------------------------------
def _counts(rows, state='done'):
    counts, uploads = {}, 0
    for row in rows:
        if row['state'] != state or row['cube'] in SKIP_IN_LINE:
            continue
        if row['cube'] == 'short_video' and row['job'] == 'youtube':
            uploads += 1
            continue
        counts[row['cube']] = counts.get(row['cube'], 0) + 1
    parts = [team.unit_text(cube, counts[cube]) for cube in team.ORDER if counts.get(cube)]
    return parts + ([f"{uploads} YouTube upload{'s' if uploads != 1 else ''}"] if uploads else [])


def evening_line(db_path=None, now=None):
    """'Marketing: 3 pins, 1 channel post, 2 site pages, 1 video draft' from today's real job results."""
    rows = [r for r in team.jobs(today(now), db_path) if r['cube'] != 'captain']
    if not rows:
        return ''
    done = _counts(rows)
    if done:
        return 'Marketing: ' + ', '.join(done)
    waiting = sum(1 for r in rows if r['state'] == 'planned')
    return f'Marketing: 0 done ({waiting} planned)' if waiting else 'Marketing: 0 done (/team plan)'


def week_key(now=None):
    import notification_hours
    local = notification_hours.local_now(_now(now)).date()
    return (local + dt.timedelta(days=7 - local.weekday())).isoformat()  # the Monday the plan is for


def plan_week(db_path=None, products_dir=None, now=None, ctx=None):
    """Sunday plan: last 7 days done per cube + the most each cube can do next week (limits x remaining work)."""
    from marketing import runners
    ctx = ctx or context(db_path, products_dir, now)
    day = dt.date.fromisoformat(ctx['day'])
    since = (day - dt.timedelta(days=6)).isoformat()
    done = {}
    for row in team.jobs(None, db_path, since=since, until=ctx['day'], state='done'):
        if row['cube'] != 'captain' and not (row['cube'] == 'short_video' and row['job'] == 'youtube'):
            done[row['cube']] = done.get(row['cube'], 0) + 1
    ordered = products(db_path, now)
    from marketing import decisions
    decision = decisions.decide(db_path, now)
    targets = {}
    for cube_id in team.ORDER[1:]:
        spec = runners.RUNNERS.get(cube_id)
        if spec is None or not team.is_on(cube_id, db_path):
            continue
        card = team.load_card(cube_id)
        base = team.limit(cube_id)
        week_cap = decisions.adjusted_limit(cube_id, base, db_path, _now(now) + dt.timedelta(days=1)) * 7
        if card['scope'] == 'global':
            remaining = week_cap if spec.get('weekly') is None else spec['weekly']
        else:
            remaining = sum(spec.get('remaining', lambda p, c: len(spec['wants'](p, c)))(p, ctx) for p in ordered)
        if min(week_cap, remaining):
            targets[cube_id] = min(week_cap, remaining)
    plan = {'week': week_key(now), 'done': done, 'targets': targets, 'products': [p['id'] for p in ordered],
            'best': decisions.best_line(db_path, now, decision), 'choice': decision['choice']}
    with team.connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO marketing_weekly VALUES(?,?,?)',
                     (plan['week'], json.dumps(plan, sort_keys=True), team._stamp(now)))
    return plan


def week_line(db_path=None, now=None):
    with team.connect(db_path) as conn:
        row = conn.execute('SELECT plan FROM marketing_weekly WHERE week=?', (week_key(now),)).fetchone()
    if not row:
        return ''
    plan = json.loads(row[0])
    done = [team.unit_text(c, plan['done'][c]) for c in team.ORDER if plan['done'].get(c) and c not in SKIP_IN_LINE]
    nxt = [team.unit_text(c, plan['targets'][c]) for c in team.ORDER if plan['targets'].get(c) and c not in SKIP_IN_LINE]
    return ('Marketing week: ' + (', '.join(done[:4]) or '0 done') +
            ('; next week up to ' + ', '.join(nxt[:4]) if nxt else '') +
            ('; ' + plan['best'] if plan.get('best') else ''))


def card_line(db_path=None, now=None):
    """The one Marketing part of the evening card: the week plan on Sunday, else today's line."""
    try:
        if is_sunday(now):
            return week_line(db_path, now) or evening_line(db_path, now)
        return evening_line(db_path, now)
    except Exception:
        return ''  # the evening card must never fail because of the marketing part


def plan_text(db_path=None, now=None):
    """/team plan: today's jobs in at most 5 lines."""
    rows = [r for r in team.jobs(today(now), db_path) if r['cube'] != 'captain']
    if not rows:
        return 'Ee roju Marketing plan inka ledu (listed products ledu leda team OFF).\nNext: /team status'
    planned = {}
    for row in rows:
        planned[row['cube']] = planned.get(row['cube'], 0) + 1
    lines = ['Ee roju plan: ' + ', '.join(team.unit_text(c, planned[c]) for c in team.ORDER if planned.get(c))]
    done = _counts(rows)
    lines.append('Done: ' + (', '.join(done) if done else '0'))
    skipped = [r for r in rows if r['state'] in ('skipped', 'failed')]
    if skipped:
        lines.append(f"Skip/fail {len(skipped)}: " + '; '.join(sorted({r['detail'][:60] for r in skipped}))[:200])
    lines.append('Next: /team status')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db')
    parser.add_argument('--products')
    parser.add_argument('--plan', action='store_true')
    args = parser.parse_args(argv)
    if args.plan:
        plan_day(args.db, args.products)
        print(plan_text(args.db))
        return 0
    print(json.dumps(run_day(args.db, args.products), sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
