"""A measured weekly owner scorecard; missing evidence is never a healthy success."""
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3


def utc(now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    return now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now.astimezone(dt.timezone.utc)


def query(db_path, sql, args=()):
    import guardrails
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return []
    try:
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:return conn.execute(sql,args).fetchall()
    except sqlite3.Error:return []


def run_history(now, failure_path=None):
    if failure_path is None:
        directory=os.environ.get('RUNNER_TEMP')
        if not directory:return []
        failure_path=Path(directory)/'robot-failure-state.json'
    try:
        rows=json.loads(Path(failure_path).read_text()).get('run_history',[])
    except (OSError,ValueError,AttributeError):return []
    cutoff=(now-dt.timedelta(days=7)).timestamp();seen={}
    for row in rows if isinstance(rows,list) else []:
        if not isinstance(row,dict):continue
        stamp=row.get('stamp')
        if type(stamp) not in (float,int) or not cutoff<=stamp<=now.timestamp():continue
        if type(row.get('ok')) is not bool or type(row.get('fallback')) is not bool:continue
        seen[str(row.get('id',stamp))]=row
    return list(seen.values())


def snapshot(db_path=None, now=None, failure_path=None):
    now=utc(now);since=(now-dt.timedelta(days=7)).isoformat()
    listed=query(db_path,'SELECT COUNT(*) FROM listed_packs')
    sample_listed=query(db_path,"SELECT COUNT(*) FROM gumroad_samples s JOIN gumroad_attempts a ON a.aid=s.aid WHERE a.state='listed'")
    listed=(listed[0][0] if listed else 0)+(sample_listed[0][0] if sample_listed else 0)
    import gumroad_samples
    niches=gumroad_samples.metrics(db_path,since)
    downloads=sum(v['free_downloads'] for v in niches.values());sales=sum(v['paid_sales'] for v in niches.values())
    best=max(niches,key=lambda n:(niches[n]['paid_sales'],niches[n]['free_downloads'],n)) if any(
        v['paid_sales'] or v['free_downloads'] for v in niches.values()) else None
    council=query(db_path,"SELECT verdict FROM council_debates WHERE id IN (SELECT MAX(id) FROM council_debates "
                  "WHERE stage='council_summary' AND approval_id IS NOT NULL AND julianday(ts)>=julianday(?) "
                  "AND julianday(ts)<=julianday(?) AND verdict IN ('PASS','APPROVED','NEEDS YOU','RETRY','REJECT') GROUP BY approval_id)",
                  (since,now.isoformat()))
    council_rate=sum(r[0] in ('PASS','APPROVED') for r in council)/len(council) if council else None
    providers=query(db_path,'SELECT SUM(ok),SUM(fail) FROM provider_log WHERE day>=? AND day<=?',
                    ((now.date()-dt.timedelta(days=6)).isoformat(),now.date().isoformat()))
    ok,failed=providers[0] if providers and providers[0][0] is not None else (0,0)
    ai_rate=ok/(ok+failed) if ok+failed else None
    runs=run_history(now,failure_path)
    green=sum(r['ok'] and not r['fallback'] for r in runs)
    fallback=sum(r['fallback'] for r in runs)
    green_rate=green/len(runs) if runs else None
    penalties=[]
    def minus(points,reason):
        if points:penalties.append((int(points),reason))
    if listed==0:minus(25,'Listed Packs levu')
    if sales==0:minus(10,'Paid sales inka levu')
    minus(15 if green_rate is None else round(25*(1-green_rate)),
          'Run records levu' if green_rate is None else 'Green runs takkuva')
    minus(10 if council_rate is None else round(20*(1-council_rate)),
          'Council records levu' if council_rate is None else 'Council pass rate takkuva')
    minus(10 if ai_rate is None else round(20*(1-ai_rate)),
          'AI records levu' if ai_rate is None else 'AI answers fail ayyayi')
    if runs:minus(round(15*fallback/len(runs)),'Last-green fallback avasaram ayyindi')
    penalties.sort(key=lambda item:(-item[0],item[1]))
    if listed==0:suggestion='Munduga /autolist status chudandi; oka checked Pack list avvali.'
    elif downloads==0:suggestion='Free sample link tho traffic penchandi: /today chudandi.'
    elif sales==0:suggestion='Buyer preview mariyu full-version link ni /buyercheck tho chudandi.'
    else:suggestion='Best niche kosam next useful Pack ni /list lo chudandi.'
    return dict(listed=listed,free_downloads=downloads,paid_sales=sales,best_niche=best,
                council_rate=council_rate,green_rate=green_rate,fallbacks=fallback,ai_rate=ai_rate,
                runs=len(runs),score=max(0,100-sum(p for p,r in penalties)),penalties=penalties[:3],suggestion=suggestion)


def card(db_path=None,now=None,failure_path=None,compact=False):
    data=snapshot(db_path,now,failure_path)
    rate=lambda value:'unknown' if value is None else f'{value*100:.0f}%'
    minus='; '.join('-'+str(points)+' '+reason for points,reason in data['penalties']) or 'levu'
    lines=['Sunday 9:00 IST — ee vaaram',
        f"Listed {data['listed']}; Free downloads {data['free_downloads']}, paid sales {data['paid_sales']}",
        'Best niche: '+(data['best_niche'].replace('_',' ') if data['best_niche'] else 'inka measured downloads/sales levu'),
        'Council pass rate '+rate(data['council_rate'])+'; Runs green '+rate(data['green_rate']),
        f"Last-green fallbacks {data['fallbacks']} ({data['runs']} recorded runs); AI uptime "+rate(data['ai_rate']),
        f"Robot health {data['score']}/100",'Biggest minus points: '+minus,'Oka suggestion: '+data['suggestion']]
    if compact:lines=['; '.join(lines[:3]),'; '.join(lines[3:5]),'; '.join(lines[5:7]),lines[7]]
    return '\n'.join(lines)
