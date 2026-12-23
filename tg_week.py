"""U4-C: /week on|off, /week videos, /week done, /week skip 3, /week send 3 (the weekly video pack, social_week.py).

Plain "/week" stays the weekly summary while the video week is OFF; when it is ON it shows and starts the video pack
(the summary is then still there as "/post week"). Everything else after /week belongs to this file.
"""
import os
import re

import gumroad_autolist as auto

PRIORITY = 1
COMMANDS = [{'cmd': '/weekpack', 'category': 'Posts', 'words': ['week videos'],
             'help_en': '/week on - 7 ready videos a week with title, description, tags; /week done, /week skip 3',
             'help_te': '/week on - vaaraniki 7 ready videos + title, description, tags; /week done, /week skip 3'}]
TEXT = re.compile(r'/week(?:@\w+)?(?:\s+(on|off|videos|status|done|help|kit(?: again)?|(?:skip|send)\s+#?(\d{1,3})))?', re.I)


def _owner(ctx):
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id')) == str(owner)


def status(db_path=None, now=None):
    import social_week as week
    every = week.rows(db_path)
    if not every:
        return ('Vaaraniki okasari 7 ready videos vastayi: video + title + description + tags.\nRobot upload cheyadu; meere schedule cheyali.\n'
                f"Ippudu {'ON' if week.is_on(db_path) else 'OFF'}.\nNext: {'/week videos' if week.is_on(db_path) else '/week on'}")
    last = [r for r in every if r['pack'] == every[-1]['pack']]
    count = {s: sum(r['state'] == s for r in last) for s in ('planned', 'sent', 'uncertain', 'done', 'skip')}
    lost = next((r['no'] for r in last if r['state'] == 'uncertain'), None)
    first, end = week.when(last[0])[0], week.when(last[-1])[0]
    text = (f'Videos {first} – {end}: {count["sent"] + count["done"]} vachayi, {count["planned"]} inka tayaru avvali.\n'
            f'Schedule ayinavi {count["done"]}, vadilesinavi {count["skip"]}.\n')
    if lost:
        return text + f'Video {lost} sarigga vachindo ledo teliyadu.\nNext: /week send {lost}'
    if count['planned']:
        return text + 'Next: /week videos'
    if count['sent']:
        return text + 'Next: /week done (schedule chesaka)'
    return text + ('30 videos anni ayipoyayi.\n' if week.finished(db_path) else 'Kotha pack mundu roju vastundi.\n') + 'Next: /week off (aapali ante)'


def videos(ctx):
    """Start or go on with the pack: here when the video tool is ready, else in the next robot run."""
    import social_week as week
    from tools import short_video
    db, now = ctx.get('db_path'), ctx.get('now')
    if not week.rows(db, "state='planned'"):
        if not week.pack_due(db, now) or not week.plan_pack(db, now):
            return status(db, now)
    env = ctx.get('env') or os.environ
    tool, send = short_video.ffmpeg_path(env), week.senders(ctx)
    if not tool or not send:
        auto.put(week.WANTED, True, db)
        return '7 videos tayaru chestunna; next round lo ravadam start avutundi (~30 nimishalu).\nNext: /week status'
    sent = week.deliver(send, tool, db, ctx.get('products_dir'), now, ctx.get('make_video'))
    left = len(week.rows(db, "state='planned'"))
    if left:
        auto.put(week.WANTED, True, db)
        return f'{len(sent)} videos paina unnayi, migilina {left} next round lo vastayi.\nNext: /week status'
    return status(db, now)


def handle(text, ctx):
    clean = ' '.join(str(text or '').split())
    match = TEXT.fullmatch('/week videos' if clean.lower() == 'week videos' else clean)
    if clean.lower() in ('/weekpack', 'weekpack'):           # the name in the help list; always answered here
        match = TEXT.fullmatch('/week status')
    if not match or not _owner(ctx):
        return None
    import social_week as week
    db, now, word = ctx.get('db_path'), ctx.get('now'), (match[1] or '').lower()
    if not word and not week.is_on(db):
        return None                                          # the weekly summary answers, as before
    if word in ('on', 'off'):
        auto.put(week.SWITCH, word == 'on', db)
        if word == 'off':
            auto.put(week.WANTED, None, db)
            return {'text': 'Vaaram video pack OFF.\nNext: /week on (malli kavali ante)'}
        return {'text': 'Vaaram video pack ON ✅\nVaaraniki okasari 7 videos + title, description, tags ee chat ki vastayi.\n'
                        'Robot ekkada upload cheyadu.\nNext: /week videos (ippude start)'}
    if word == 'status':
        return {'text': status(db, now)}
    if word == 'help':
        import tempfile
        import social_art
        with tempfile.TemporaryDirectory() as folder:
            ok = all([week._ok(ctx['send_photo'](social_art.steps_card(key, os.path.join(folder, key + '.png')), title))
                      for key, (title, _steps) in social_art.STEPS.items()])
        return {'text': ('Rendu pictures paina unnayi: YouTube, Instagram + Facebook.' if ok else 'Pictures pampadam kudaraledu.') + '\nNext: /week status'}
    if word.startswith('kit'):
        import social_kit
        return {'text': social_kit.send(ctx, word.endswith('again'))}
    if word == 'done':
        ready = week.rows(db, "state='sent'")
        for row in ready:
            week._set(row['no'], db, state='done')
        return {'text': f'{len(ready)} videos schedule ayinattu rasukunna ✅\nNext: /week status' if ready
                else 'Schedule cheyalsina videos emi levu.\nNext: /week status'}
    if match[2]:
        number = int(match[2])
        row = (week.rows(db, 'no=?', (number,)) or [None])[0]
        if row is None:
            return {'text': f'Video {number} ee list lo ledu.\nNext: /week status'}
        if word.startswith('skip'):
            week._set(number, db, state='skip')
            return {'text': f'Video {number} vadilesanu.\nNext: /week status'}
        week._set(number, db, state='planned')
    return {'text': videos(ctx)}
