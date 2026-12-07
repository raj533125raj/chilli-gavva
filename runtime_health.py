"""Public-safe operational facts from the independently saved run ledger."""
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3

import guardrails
import notification_hours


def state_path(db_path=None):
    directory=os.environ.get('RUNNER_TEMP')
    return Path(directory)/'robot-failure-state.json' if directory else Path(str(db_path or guardrails.DB_PATH)+'.health.json')


def record_step(path,step,status,reason,seconds,now=None):
    import run_failure
    now=now or dt.datetime.now(dt.timezone.utc)
    document=run_failure.state_document(path)
    facts=document.get('operational_health',{})
    facts=facts if isinstance(facts,dict) else {}
    if status:
        facts.update(last_failed_step=step,last_failed_reason=run_failure.safe_detail(reason or run_failure.UNKNOWN),
                     last_failed_at=now.isoformat())
    elif step=='save':facts['last_good_save']=now.isoformat()
    if step=='tests':facts.update(test_minutes=round(max(0,seconds)/60,3),tested_at=now.isoformat())
    document['operational_health']=facts
    run_failure.write_state(path,document)


def record_message(db_path,digest,day,kind):
    import run_failure
    path=state_path(db_path)
    document=run_failure.state_document(path)
    rows=document.get('message_history',[])
    rows=rows if isinstance(rows,list) else []
    cutoff=(dt.date.fromisoformat(day)-dt.timedelta(days=8)).isoformat()
    rows=[r for r in rows if isinstance(r,dict) and cutoff<=str(r.get('day',''))<=day and (r.get('hash'),r.get('day'))!=(digest,day)]
    rows.append({'hash':digest,'day':day,'kind':kind})
    document['message_history']=rows[-100:]
    run_failure.write_state(path,document)


def snapshot(db_path=None,now=None,path=None):
    import run_failure
    import robot_health
    now=robot_health.utc(now);today=notification_hours.local_now(now).date().isoformat()
    path=Path(path) if path else state_path(db_path)
    document=run_failure.state_document(path)
    facts=document.get('operational_health',{})
    facts=facts if isinstance(facts,dict) else {}
    def stamp(value):
        try:
            value=dt.datetime.fromisoformat(str(value).replace('Z','+00:00'))
            if value.tzinfo is None:value=value.replace(tzinfo=dt.timezone.utc)
            return value.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if value<=now else None
        except (ValueError,TypeError,OverflowError):return None
    step=facts.get('last_failed_step')
    step=step if step in run_failure.STEPS else None
    raw_reason=facts.get('last_failed_reason','')
    reason=run_failure.safe_detail(raw_reason if isinstance(raw_reason,str) else '') if step else None
    minutes=facts.get('test_minutes')
    if type(minutes) not in (float,int) or not math.isfinite(minutes) or not 0<=minutes<=1440 or not stamp(facts.get('tested_at')):
        minutes=None
    history=robot_health.run_history(now,path)
    fallback=sum(r['fallback'] for r in history if notification_hours.local_now(r['stamp']).date().isoformat()==today) if history else None
    hashes=set();known=False
    import daily_receipts
    remote=not guardrails._TEST_DATABASE and (os.environ.get('GITHUB_ACTIONS')=='true' or os.environ.get('GITHUB_TOKEN'))
    confirmed=daily_receipts.confirmed_messages(today,db_path,env=None if remote else {})
    if confirmed is not None and (confirmed or remote):
        hashes.update(confirmed);known=True
    rows=document.get('message_history')
    if isinstance(rows,list):
        known=True
        hashes.update(r['hash'] for r in rows if isinstance(r,dict) and r.get('day')==today and re.fullmatch('[a-f0-9]{64}',str(r.get('hash',''))))
    source=Path(db_path or guardrails.DB_PATH)
    if source.is_file():
        try:
            with sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True) as conn:
                rows=conn.execute('SELECT hash FROM message_sends WHERE day=? AND delivered=1',(today,)).fetchall()
                known=True;hashes.update(row[0] for row in rows)
        except sqlite3.Error:pass
    if remote and confirmed is None:known=False
    return dict(last_good_save=stamp(facts.get('last_good_save')),last_failed_step=step,last_failed_reason=reason,
                fallback_count_today=fallback,test_minutes=minutes,messages_sent_today=len(hashes) if known else None)


def card(db_path=None,now=None,path=None):
    data=snapshot(db_path,now,path);show=lambda value:'record ledu' if value is None else str(value)
    reasons={'AssertionError':'Oka check fail ayyindi','Failed tests':'Konni tests fail ayyayi',
             'FileNotFoundError':'Required file ledu','ModuleNotFoundError':'Robot start kaaledu',
             'PermissionError':'Access anumati ledu','TimeoutError':'Request time ayipoyindi',
             'CryptError':'Backup open kaaledu','OperationalError':'DB pani poorthi kaaledu',
             'JSONDecodeError':'Reply chadavalekapoyanu'}
    steps={'key':'Backup key check','decrypt':'Backup open','unpack':'Packs open','health':'AI check',
           'tests':'Code check','scheduler':'Daily plan','cycle':'Robot work','inbox':'Telegram replies',
           'export':'Approved content','build':'Pack build','pack':'Pack backup','save':'Save',
           'report':'Run report','workflow':'Robot start'}
    reason=('record ledu' if data['last_failed_reason'] is None else
            reasons.get(data['last_failed_reason'].split(':',1)[0],'Step poorthi kaaledu'))
    import daily_report
    import state_store
    from owner_words import card as short_card
    bell = daily_report.door_bell_line(daily_report._clock_status())
    return short_card('\n'.join(['Health Card — Save: '+show(data['last_good_save']),
        'Chivari aagina pani: '+steps.get(data['last_failed_step'],'record ledu')+'; '+reason,
        'Ee roju fallback '+show(data['fallback_count_today'])+'; Tests '+show(data['test_minutes'])+' min',
        'Ee roju messages '+show(data['messages_sent_today'])+'; '+state_store.storage_line(),
        bell, 'Next: /logs lo chivari run chudochu.']))


def public_line(db_path=None,now=None,path=None):
    data=snapshot(db_path,now,path);show=lambda value:'unknown' if value is None else str(value)
    return ('Save '+show(data['last_good_save'])+'; last failed '+show(data['last_failed_step'])+
            ' ('+show(data['last_failed_reason'])+'); fallbacks today '+show(data['fallback_count_today'])+
            '; test minutes '+show(data['test_minutes'])+'; messages today '+show(data['messages_sent_today']))
