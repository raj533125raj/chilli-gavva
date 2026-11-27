"""Private owner sales card; public exports continue to contain counts only."""
import datetime as dt
import json
import os
import tempfile
from pathlib import Path

import gumroad_autolist as auto
import gumroad_sales
import selltest
import tg_listed
from owner_titles import owner_title

IDEAS = (
    ('title', 'Main buyer benefit ni Title mundu petti kotha variant test cheyandi.'),
    ('cover', 'Cover lo actual first-page preview peddaga chupinche variant test cheyandi.'),
    ('price', 'Private profile lo introductory price experiment idea note chesi review cheyandi.'),
)


def snapshot(db_path=None, products_dir=None, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    today=dt.date.fromisoformat(auto.local_day(now))
    records=auto.records(db_path)
    listed=set(tg_listed.listed_ids(db_path)) | {aid for aid,r in records.items() if r['state']=='listed'}
    active=selltest.active(db_path) or {}
    packs={p['id']:p for p in active.get('packs',[])}
    sales=gumroad_sales.counts(db_path)
    rows=[]
    suggestions=[]
    products=selltest.products_root(products_dir)
    for aid in sorted(listed):
        record=records.get(aid,{})
        pack=packs.get(aid,{})
        try:
            start=dt.date.fromisoformat(pack.get('start_day') or record.get('day') or today.isoformat())
        except ValueError:
            start=today
        age=max(1,(today-start).days+1)
        end=min(today,start+dt.timedelta(days=13))
        per_pack=[s for s in sales if s['id']==aid]
        sales_today=sum(int(s['sales'] or 0) for s in per_pack if s['day']==today.isoformat())
        sales_test=sum(int(s['sales'] or 0) for s in per_pack if start.isoformat()<=s['day']<=end.isoformat())
        title=owner_title({'title':record.get('title') or pack.get('title') or f'Pack {aid}'})
        rows.append({'id':aid,'title':title,'today':sales_today,'test_sales':sales_test,'day':min(age,14)})
        if age>=7 and sales_test==0:
            kind,idea=IDEAS[aid%len(IDEAS)]
            suggestion={'id':aid,'kind':kind,'idea':idea,'day':today.isoformat()}
            suggestions.append(suggestion)
            profiles=list((products/'upload').glob(f'{aid}-*/listing-profile.private.json'))
            if len(profiles)==1 and not profiles[0].is_symlink():
                from selltest_site import safe_path
                try:
                    path=safe_path(products,profiles[0].relative_to(products))
                    profile=json.loads(path.read_text())
                    if isinstance(profile,dict) and profile.get('money_loop_review')!=suggestion:
                        profile['money_loop_review']=suggestion
                        with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False,encoding='utf-8') as output:
                            temporary=Path(output.name)
                            json.dump(profile,output,indent=2)
                            output.flush()
                            os.fsync(output.fileno())
                        try:
                            os.replace(temporary,path)
                        finally:
                            temporary.unlink(missing_ok=True)
                except (OSError,ValueError):
                    pass
    best=max(rows,key=lambda p:(p['test_sales'],-p['id'])) if rows else None
    if best and not best['test_sales']:best=None
    auto.put('money_loop_suggestions',suggestions,db_path)
    return {'listed_total':len(listed),'listed_today':auto.listed_today(db_path,now),
            'sales_today':sum(int(s['sales'] or 0) for s in sales if s['day']==today.isoformat()),
            'packs':rows,'best':best,'suggestions':suggestions}


def text(db_path=None, products_dir=None, now=None):
    result=snapshot(db_path,products_dir,now)
    lines=['Ammakalu — mee private card',
           f"Listed: {result['listed_total']} total; ee roju {result['listed_today']}; Sales ee roju: {result['sales_today']}"]
    for pack in result['packs']:
        lines.append(f"Pack #{pack['id']} {pack['title']}: ee roju {pack['today']}; 14-day test {pack['test_sales']} (day {pack['day']}/14)")
    best=result['best']
    lines.append('Best Pack: '+(f"#{best['id']} {best['title']}" if best else 'sales proof inka ledu'))
    for idea in result['suggestions']:
        lines.append(f"Pack #{idea['id']} — 7+ days sales levu: {idea['idea']} (private profile idea maatrame)")
    lines.append('Next: /autolist status')
    return '\n'.join(lines)


def maybe_send(send, get_state, set_state, db_path=None, products_dir=None, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:now=now.replace(tzinfo=dt.timezone.utc)
    local=now.astimezone(dt.timezone(dt.timedelta(hours=5,minutes=30)))
    if local.hour<9 or local.hour>=22:
        return False
    day=local.date().isoformat()
    if get_state('money_loop_day',None,db_path)==day:
        return False
    from tg_menu import owner_reply_pages
    pages=owner_reply_pages(text(db_path,products_dir,now))
    for index,page in enumerate(pages):
        key='money_loop_page:'+str(index)
        if get_state(key,None,db_path)==day:
            continue
        if send(page) is False:
            return False
        set_state(key,day,db_path)
    set_state('money_loop_day',day,db_path)
    return True
