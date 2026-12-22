"""Three read-only product suggestions from saved scores, snapshots and the buying calendar."""
import datetime as dt
import guardrails
import niche_scores
import niche_weights
import season


def recommendations(db_path=None, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    weights = niche_weights.weights(db_path)
    candidates = {}
    for row, scored in zip(niche_scores.CANDIDATES, niche_scores.results(weights)):
        candidates[row['idea'].casefold()] = dict(idea=row['idea'], niche=row['niche'], score=scored['score_35'])
    import niche_topics
    for niche, ideas in niche_topics.PRIORITY_SEEDS.items():
        for idea in ideas:
            candidates.setdefault(idea.casefold(), dict(idea=idea, niche=niche, score=None))
    for _key, _start, _end, niche, idea in season.BUYING_2027:
        if idea in season.buying_ideas(niche, now):
            candidates.setdefault(idea.casefold(), dict(idea=idea, niche=niche, score=None))
    with guardrails.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute('SELECT name FROM sqlite_master')}
        if 'scout_ideas' in tables:
            for idea, niche, total in conn.execute("SELECT idea,niche,total_score FROM scout_ideas WHERE status!='rejected' ORDER BY id"):
                if idea and niche and type(total) is int and 0 <= total <= 100:
                    candidates[idea.casefold()] = dict(idea=idea, niche=niche, score=round(total*35/100))
        attribution = ' LEFT JOIN sale_sources a ON a.sale_id=g.sale_id' if 'sale_sources' in tables else ''
        real = ' AND COALESCE(a.real,1)=1' if attribution else ''
        channels = conn.execute('SELECT s.aid,s.channel,COUNT(*) FROM sale_channels s '
                                'JOIN gumroad_sales g ON g.sale_id=s.sale_id' + attribution +
                                ' WHERE g.active=1' + real + ' AND s.day BETWEEN ? AND ? '
                                'GROUP BY s.aid,s.channel',
                                ((now.date()-dt.timedelta(days=6)).isoformat(), now.date().isoformat())).fetchall() if {'sale_channels', 'gumroad_sales'} <= tables else []
    import selltest
    latest = {}
    for row in selltest.stats(db_path, now, refresh=False):
        if (now.date()-dt.timedelta(days=6)).isoformat() <= row['day'] <= now.date().isoformat():
            aid = int(row['id'])
            if aid not in latest or row['day'] > latest[aid]['day']:
                latest[aid] = row
    numbers = {}
    for aid, row in latest.items():
        niche = niche_weights.niche_of_aid(aid, db_path)
        item = numbers.setdefault(niche, dict(views=None, sales=0, sources={}))
        if row.get('views_unknown'):
            item['unknown_views'] = True
        if not row.get('views_unknown'):
            item['views'] = (item['views'] or 0)+int(row['views'])
        item['sales'] += int(row['sales'])
    for aid, channel, count in channels:
        niche = niche_weights.niche_of_aid(aid, db_path)
        item = numbers.setdefault(niche, dict(views=None, sales=0, sources={}))
        item['sources'][channel] = item['sources'].get(channel, 0)+count
    import cowork_gate
    for item in numbers.values():
        if item.get('unknown_views'):
            item['views'] = None
    out = []
    for row in candidates.values():
        if cowork_gate.sentence_problems(row['idea']):
            continue
        evidence = numbers.get(row['niche'])
        seasonal = row['idea'] in season.buying_ideas(row['niche'], now) or season.in_season(row['idea'], now)
        row = dict(row, evidence=evidence, seasonal=seasonal)
        row['rank'] = ((evidence or {}).get('sales', 0), int(seasonal), row['score'] or 0,
                       (evidence or {}).get('views') or 0)
        out.append(row)
    return sorted(out, key=lambda r: (tuple(-x for x in r['rank']), r['idea'].casefold()))[:3]


def text(db_path=None, now=None):
    rows = recommendations(db_path, now)
    lines = ['Next 3 ideas — latest saved numbers batti:']
    for i, row in enumerate(rows, 1):
        ev = row['evidence']
        why = ('no data yet' if ev is None else
               f"{ev['views'] if ev['views'] is not None else '?'} views, {ev['sales']} sales; utm "
               + (', '.join(f'{key}:{n}' for key, n in sorted(ev['sources'].items())) or '?'))
        title = ' '.join(row['idea'].split()[:12])
        lines.append(f"{i}. {title} · {row['score'] if row['score'] is not None else '?'}/35 · {why}"
                     + (' · season' if row['seasonal'] else ''))
    if not rows:
        lines.append('no data yet — idea pool inka ledu.')
    lines.append('Next: idea nachithe /new; normal approval tarvata build.')
    return '\n'.join(lines)


def sunday_line(db_path=None, now=None):
    rows = recommendations(db_path, now)
    return 'Next 3: ' + ' · '.join(' '.join(r['idea'].split()[:3])[:22].rstrip() for r in rows) + ' — /next'
