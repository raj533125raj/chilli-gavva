"""One compact owner checklist from durable test, listing and post records."""
import post_planner
import selltest


def checklist(db_path=None, products_dir=None, now=None):
    import free_sample
    import tg_listed
    run = selltest.active(db_path)
    if not selltest.running(run,now):
        return ''
    root = selltest.products_root(products_dir)
    day = post_planner.owner_today(now).isoformat()
    paid = {p['id'] for p in tg_listed.all_listed(db_path)}
    samples = free_sample.links(db_path)
    measured = {r['id'] for r in selltest.stats(db_path, now=now) if r['day'] == day}
    posts = [r for r in post_planner.load_plan(post_planner.plan_path_for(root)) if r.get('date') == day]
    label = f"day {selltest.day_number(run, now)}/14" if len({p.get("start_day",run["start_day"]) for p in run["packs"]})==1 else "prathi Pack own day"
    lines = ["Ee roju 10 nimishala pani | "+label]
    for pack in run['packs']:
        if not 1 <= selltest.day_number(run,now,pack) <= selltest.DAYS: continue
        aid = pack['id']
        tasks = []
        if aid in paid:
            tasks.append('✅ /listed '+str(aid))
        else:
            tasks.append(f'/upload {aid} → Gumroad lo meere pettandi; /listed {aid} <link>')
        if aid in samples:
            tasks.append('✅ sample link')
        else:
            tasks.append(f'/upload {aid} sample → meere pettandi; /selltest sample {aid} <link>')
        pack_posts = [(i, row) for i, row in enumerate(posts, 1) if row.get('pack_id') == pack['folder']]
        pending = [str(i) for i, row in pack_posts
                   if row.get('channel') != 'action' and row.get('status') != 'done']
        blocked = [row for _, row in pack_posts if row.get('channel') == 'action' and row.get('status') != 'done']
        if any(row.get('selltest_stopped') for row in blocked):
            tasks.append('Pins aapamu; /selltest learn lo listing fix chudandi')
        elif blocked:
            tasks.append('/post today lo missing Post steps chudandi')
        if pending:
            tasks.append('/post today → meere post chesi ' + ', '.join('/posted '+i for i in pending))
        if pack_posts and all(row.get('status') == 'done' for _, row in pack_posts):
            tasks.append('✅ Posts')
        if aid in measured:
            tasks.append('✅ stats')
        else:
            tasks.append('/selltest list lo API sync ayina results chudochu; teliyani counts ni robot malli check chestondi')
        lines.append(f"Pack #{aid}: day {selltest.day_number(run,now,pack)}/14 | " + ' → '.join(tasks or ['Ee roju pani poorthi.']))
    lines.append('Next: /post today pampandi; ready Posts techukondi; missing upload/link steps paina chudandi.')
    return '\n'.join(lines)
