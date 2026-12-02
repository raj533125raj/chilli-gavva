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


def run(workdir):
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

    patches = [mock.patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', 'owner')),
               mock.patch.object(notify, '_post', side_effect=fake_post),
               mock.patch.object(telegram_inbox, '_call', side_effect=fake_call),
               mock.patch('notification_hours.quiet', return_value=False)]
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
        for hour, minute, kind, step in steps:
            clock['now'] = at(hour, minute)
            clock['reply'] = kind == 'reply'
            with mock.patch('notification_hours.local_now',
                            side_effect=lambda now=None: (now or clock['now']).astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))):
                step()
        message_diet.DATABASE.reset(token)
    finally:
        for p in patches:
            p.stop()
    automatic = [text for kind, method, text in sent if kind == 'auto' and method.startswith('send')]
    replies = [text for kind, method, text in sent if kind == 'reply']
    return {'automatic': automatic, 'replies': replies, 'card_waiting': message_diet.details(db, at(15))}


def main():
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
