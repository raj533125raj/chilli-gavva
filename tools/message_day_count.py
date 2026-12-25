"""CNE-1: count the owner's real Telegram messages on a live-shaped day (all BIG-15..Kilo-2 features).

One owner day (Wednesday 2 Dec, IST) with everything that happened on 1-2 Dec plus this round's new lines:
two READY packs, two robot listings, one sale, Promise alerts, a Doctor code-error card and a Doctor
retry case, a repaired pack, the ready queue, an auto-rejected Draft, AI providers failing, a trend
digest, marketing (short video ready, first-week owner action), the morning and evening cards, and three
owner commands. The real robot functions send through a fake Telegram transport; nothing leaves this
machine and the real database is never read.

    python3 tools/message_day_count.py      # prints MESSAGE DAY: PASS (automatic <= 6) / FAIL
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DAY = dt.datetime(2026, 12, 2, tzinfo=dt.timezone.utc)
LIMIT = 6


def at(hour, minute=0):
    return DAY + dt.timedelta(hours=hour, minutes=minute)


def switch_everything_on(db):
    """Every switch the owner can press, as after a yes to all of them."""
    import golive
    import gumroad_autolist as auto
    import social_week
    import tg_shorts
    auto.put('probe', {'ok': True}, db)
    auto.put('enabled', True, db)
    for name in (social_week.SWITCH, tg_shorts.SWITCH):
        auto.put(name, True, db)
    golive.apply({'chat_id': 'owner', 'db_path': db, 'now': at(1), 'send_text': lambda *a, **k: True}, True)


def files_by_themselves(db, now, sent):
    """The two parts that send videos without being asked: the real switches and limits, fake files."""
    import social_week
    import tg_shorts

    def keep(kind):
        return lambda *a, **k: sent.append(('auto', 'send' + kind, str(a[-1]) if a else '')) or True
    with mock.patch.object(tg_shorts, 'products', return_value=[(31, 'Budget')]), \
            mock.patch.object(tg_shorts, 'deliver', side_effect=lambda *a, **k: keep('Video')('Short video #31')):
        tg_shorts.daily(db, now, (keep('Video'), keep('Album')))
    with mock.patch.object(tg_shorts, 'products', return_value=[]):
        social_week.run(db, now, {'video': keep('Video'), 'text': keep('Message'), 'photo': keep('Photo')}, '/bin/sh',
                        make=lambda clip, path, tool: Path(path).write_bytes(b'video'))


def run(workdir, live20=False, everything=False, daily_card=False):
    import doctor
    import gumroad_autolist as auto
    import gumroad_sales
    import message_diet
    import notify
    import promise_check
    import telegram_inbox
    import trend
    db = str(Path(workdir) / 'agent_data.db')
    import guardrails
    guardrails.connect(db).close()
    if live20:
        import deploy_worker
        import llm_provider_state
        import tg_listed
        auto.put('probe',{'ok':True},db);auto.put('enabled',True,db)
        with tg_listed._connect(db) as conn:
            for aid in range(1,11):
                conn.execute('INSERT INTO listed_packs VALUES(?,?,?)',(aid,f'https://example.gumroad.com/l/p{aid}',DAY.isoformat()))
        with deploy_worker.connect(db) as conn:
            deploy_worker.put(conn,'status','permission_needed')
        llm_provider_state.observe('Groq','openai/gpt-oss-20b',False,'rate_limit',path=db)
        llm_provider_state.observe('Gemini','gemini-3.8-flash',False,'quota',path=db)
    if everything:
        switch_everything_on(db)
    if daily_card:
        import today_card
        today_card.set_on(True, db)
    sent = []        # every Telegram call: (kind, text)
    clock = {'now': at(0)}

    def fake_call(token, method, params=None, *args, **kwargs):
        params = params or {}
        sent.append(('reply' if clock.get('reply') else 'auto', method, str(params.get('text') or params.get('caption') or '')))
        return {'ok': True, 'result': {'message_id': len(sent)}}

    def fake_post(token, chat_id, text):
        sent.append(('reply' if clock.get('reply') else 'auto', 'sendMessage', text))
        return True

    def say(text):
        return notify.send(text, db_path=db, now=clock['now'])

    patches = [mock.patch('product_builder.PRODUCTS_DIR',str(Path(workdir)/'products')),
               mock.patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', 'owner')),
               mock.patch.object(notify, '_post', side_effect=fake_post),
               mock.patch.object(telegram_inbox, '_call', side_effect=fake_call),
               mock.patch('notification_hours.quiet', return_value=False)]
    if daily_card:       # its sender is silent in tests: give it the same fake Telegram
        patches.append(mock.patch('today_card._sender', return_value=lambda text, keyboard=None: fake_post('', '', text)))
    if live20:
        patches += [mock.patch.dict(os.environ,{'GROQ_API_KEY':'fixture-groq','GEMINI_API_KEY':'fixture-gemini','GUMROAD_ACCESS_TOKEN':'fixture-token','CF_API_TOKEN':'fixture-cf','CF_ACCOUNT_ID':'fixture-account'}),
                    mock.patch('daily_report._clock_status',return_value={})]
    for p in patches:
        p.start()
    try:
        token = message_diet.DATABASE.set(db)
        steps = [
            (2, 0, 'auto', lambda: say('Pack #31 READY ✅ Families Budget & Bills Spreadsheet\nNext: /upload 31')),
            (2, 5, 'auto', lambda: say('Pack #32 READY ✅ Freelancers Invoice & Client Spreadsheet\nNext: /upload 32')),
            (2, 30, 'auto', lambda: auto.report(auto.listing_notice(31, 'Families Budget & Bills Spreadsheet',
                                                                    'https://example.gumroad.com/l/p31'))),
            (2, 31, 'auto', lambda: auto.report(auto.listing_notice(32, 'Freelancers Invoice & Client Spreadsheet',
                                                                    'https://example.gumroad.com/l/p32'))),
            (3, 0, 'auto', lambda: promise_check.send_daily(say, db, str(Path(workdir) / 'products'), clock['now'])),
            (3, 10, 'auto', lambda: doctor.send_doctor_card(1, {'agent': 'Builder', 'step': 'build', 'error_message':
                                                                'KeyError in builder'}, 'code_error', 'Code bug', db)),
            (3, 11, 'auto', lambda: doctor.send_doctor_card(2, {'agent': 'Builder', 'step': 'build', 'error_message':
                                                                'Spec could not be read'}, 'transient', 'Retry later', db)),
            (3, 20, 'auto', lambda: say('Draft #139 auto-rejected: Buyer details inka ready kaaledu. '
                                        'Families Budget & Bills Spreadsheet\nNext: /list')),
            (3, 25, 'auto', lambda: say('AI providers: failing: Groq, Gemini. Robot rules + fallback tho build chestondi.')),
            (3, 30, 'auto', lambda: message_diet.scheduled(lambda text: say(text) or True, db, clock['now'])),
            (4, 0, 'auto', lambda: say('Product repair: 2 Packs READY ayyayi (re-check)')),
            (5, 0, 'auto', lambda: trend.send_telegram_digest([{'id': 1, 'title': 'Budget spreadsheet idea', 'score': 90,
                                                                'why': 'Useful', 'url': 'https://example.com/a'}], db)),
            (6, 0, 'auto', lambda: message_diet.enqueue('Short video ready ✅ Pack #31 (19 s, music ledu)\nNext: /team plan',
                                                        db, clock['now'], group='post')),
            (7, 0, 'auto', lambda: say(gumroad_sales.sale_notice('Families Budget & Bills Spreadsheet'))),
            (8, 0, 'reply', lambda: telegram_inbox.send_text('fixture', 'owner', telegram_inbox.handle_command('status', [], db))),
            (8, 5, 'reply', lambda: telegram_inbox.send_text('fixture', 'owner', telegram_inbox.handle_command('list', [], db))),
            (9, 0, 'auto', lambda: say('Pack #33 READY ✅ Tutors Lesson Payment Log\nNext: /upload 33')),
            (10, 0, 'auto', lambda: say(gumroad_sales.sale_notice('Freelancers Invoice & Client Spreadsheet'))),
            (11, 0, 'reply', lambda: telegram_inbox.send_text('fixture', 'owner', telegram_inbox.handle_command('today', [], db))),
            (14, 0, 'auto', lambda: message_diet.scheduled(lambda text: say(text) or True, db, clock['now'])),
            (15, 0, 'auto', lambda: say(gumroad_sales.sale_notice('Tutors Lesson Payment Log'))),
        ]
        if everything:
            steps.append((3, 40, 'auto', lambda: files_by_themselves(db, clock['now'], sent)))
            steps.sort(key=lambda row: (row[0], row[1]))
        if live20:
            steps += [(4,20,'auto',lambda: say('Cloudflare token ki Workers Scripts:Edit permission kavali')),
                      (4,25,'auto',lambda: trend.send_telegram_digest([
                          {'id':18,'title':'NSA macOS heresy','score':18,'why':'Weak','url':'https://example.com/weak'}],db))]
            steps.sort(key=lambda row:(row[0],row[1]))
        for hour, minute, kind, step in steps:
            clock['now'] = at(hour, minute)
            clock['reply'] = kind == 'reply'
            with mock.patch('notification_hours.local_now',
                            side_effect=lambda now=None: (now or clock['now']).astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))):
                step()
        extra={}
        if live20:
            import daily_report
            import tg_listed
            extra={'daily_report':daily_report.daily_text(db,at(14),status_fn=lambda:{},products_dir=Path(workdir)/'products'),
                   'sunday_card':message_diet.card('evening',db,at(14)+dt.timedelta(days=4)),
                   'sunday_more':message_diet.sunday_details(db,at(14)+dt.timedelta(days=4)),
                   'listed':len(tg_listed.listed_ids(db))}
        message_diet.DATABASE.reset(token)
    finally:
        for p in patches:
            p.stop()
    automatic = [text for kind, method, text in sent if kind == 'auto' and method.startswith('send')]
    replies = [text for kind, method, text in sent if kind == 'reply']
    return {'automatic': automatic, 'replies': replies, 'card_waiting': message_diet.details(db, at(15)), **extra}


def told_twice(messages):
    """Lines (not Next) that reach the owner more than once on the same day."""
    seen, twice = set(), []
    for text in messages:
        for line in {x.strip().lower() for x in text.splitlines() if len(x.strip()) > 12 and not x.startswith('Next:')}:
            (twice.append if line in seen else seen.add)(line)
    return twice


def main():
    if '--all' in sys.argv:          # V5-E-1: everything switched on, without and with the card of the day
        for card in (False, True):
            with tempfile.TemporaryDirectory(prefix='message-day-') as temp:
                found = run(temp, everything=True, daily_card=card)['automatic']
            evening = next((t for t in found if t.startswith('Ee roju em ayyindi')), '')
            print(f"everything ON, daily card {'ON ' if card else 'OFF'}: {len(found)} messages, evening card "
                  f"{len(evening.splitlines())} lines, told twice {len(told_twice(found))}")
            if '-v' in sys.argv:
                print('\n'.join('  | ' + t.replace('\n', '\n  |   ') for t in found if len(found) < 12 or 'Ee roju' in t))
        return 0
    with tempfile.TemporaryDirectory(prefix='message-day-') as temp:
        result = run(temp)
    for text in result['automatic']:
        print('  AUTO: ' + text.splitlines()[0][:90])
    print(f"Automatic messages: {len(result['automatic'])} (limit {LIMIT}); owner replies: {len(result['replies'])}")
    ok = len(result['automatic']) <= LIMIT
    print('MESSAGE DAY: ' + ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
