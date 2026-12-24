"""U4-C: /week on|off, /week videos, /week done, /week skip 3, /week send 3 (the weekly video pack, social_week.py).
Ready things to paste: /week kit, facebook, linkedin, invite, answers [words], loop 3. Learning: /week seen 3 1200.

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
TEXT = re.compile(r'/week(?:@\w+)?(?:\s+(on|off|videos|status|done|help|facebook|linkedin|invite|answers(?: .{1,200})?|loop \d{1,2}|seen #?\d{1,3} [\d,.]{1,12}k?|kit(?: again)?|(?:skip|send)\s+#?(\d{1,3})))?', re.I)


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
        return text + f'Video {lost} mee chat ki vachinda ledo robot ki teliyaledu.\nNext: /week send {lost}'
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


def _each(ctx, texts):
    """Every text in its own message. Returns how many arrived."""
    import social_week as week
    return sum(week._ok(ctx['send_text'](t)) for t in texts)


def facebook(ctx, _rest):
    import tempfile
    import social_art
    import social_texts as t
    db = ctx.get('db_path')
    posts = [p for p in (t.filled(p, db, 'facebook') for p in t.FACEBOOK_POSTS) if p]
    with tempfile.TemporaryDirectory() as folder:
        ctx['send_document'](social_art.facebook_cover(os.path.join(folder, 'facebook-cover.png')), 'Facebook cover picture.')
    _each(ctx, [f'{name}:\n{value}' for name, value in t.FACEBOOK])
    count = _each(ctx, posts)
    return (f'Facebook page kit + {count} posts paina unnayi.\nMee sontha page lo rojuki okati chaalu; vere groups lo okesari anni pettakandi.\n'
            'Profile picture: /week kit lo undi.\nNext: /week done')


def linkedin(ctx, _rest):
    import social_texts as t
    count = _each(ctx, [p for p in (t.filled(p, ctx.get('db_path'), 'linkedin') for p in t.LINKEDIN) if p])
    return f'LinkedIn ki {count} posts (job search gurinchi) paina unnayi.\nVaaraniki okati chaalu.\nNext: /week status'


def invite(ctx, _rest):
    import tempfile
    import social_qr
    import social_texts as t
    db = ctx.get('db_path')
    place = t.places(db)
    link = place['channel'] or place['site'].replace('{from_}', 'qr')
    if not link:
        return 'Pampadaniki link inka ledu: channel leda website kavali.\nNext: /channel status'
    with tempfile.TemporaryDirectory() as folder:
        ctx['send_photo'](social_qr.picture(link, os.path.join(folder, 'qr.png'), 'Chilli Gavva Planners', 'Point your phone camera at the square'), 'QR picture: status lo leda print lo.')
    count = _each(ctx, [x for x in (t.filled(text, db, 'invite') for _lang, text in t.INVITES) if x])
    _each(ctx, ['Ekkada pettocchu:\n' + '\n'.join(f'{n}. {name}: {how}' for n, (name, how) in enumerate(t.GROUPS, 1))])
    return f'QR + {count} invitation texts paina unnayi (Telugu, Hindi, English).\nOkko group ki okkasari matrame; andariki okesari pampakandi.\nNext: /channel status'


def answers(ctx, rest):
    import social_texts as t
    found = t.answers(rest, ctx.get('db_path'))
    if rest and not found:
        return 'Daaniki ready answer ledu.\nNext: /week answers (anni chudandi)'
    if rest:
        ctx['send_text'](found[0][1])
        return f'Paina answer copy cheyandi ("{found[0][0]}" ki).\nNext: /week answers (anni chudandi)'
    pages = [found[i:i + 10] for i in range(0, len(found), 10)]
    _each(ctx, ['\n\n'.join(f'❓ {q}\n{a}' for q, a in page) for page in pages])
    return f'{len(found)} answers paina unnayi. Okate kavali ante comment lo oka maata rayandi.\nNext: /week answers link'


def loop(ctx, rest):
    """The six-second loop and the pin still of one video of the pack."""
    import tempfile
    import social_sets
    import social_week as week
    db = ctx.get('db_path')
    row = (week.rows(db, 'no=?', (int(rest),)) or [None])[0]
    if row is None:
        return f'Video {rest} ee list lo ledu.\nNext: /week status'
    with tempfile.TemporaryDirectory() as folder:
        try:
            clip = week.prepare(row, db, ctx.get('products_dir'), ctx.get('now'))['clip']
            ctx['send_document'](social_sets.loop(clip, os.path.join(folder, f'loop-{rest}.gif')), '6-second loop: channel, website.')
            ctx['send_document'](social_sets.pin_still(clip, os.path.join(folder, f'pin-{rest}.jpg')), 'Pinterest video pin cover (1000x1500).')
        except (OSError, ValueError, KeyError):
            return f'Video {rest} loop cheyadam kudaraledu.\nNext: /week status'
    return f'Video {rest}: loop + pin picture paina unnayi.\nNext: /week status'


def seen(ctx, rest):
    """'3 1200': video 3 had 1200 views."""
    import social_week as week
    db = ctx.get('db_path')
    number, views = rest.lstrip('#').split(' ', 1)
    thousand = views.lower().endswith('k')
    digits = views.lower().rstrip('k')
    try:
        count = int(float(digits.replace(',', '')) * 1000) if thousand else int(re.sub(r'[,.]', '', digits))
    except ValueError:
        return 'Number ardam kaaledu.\nNext: /week seen 3 1200'
    if not week.rows(db, "no=? AND state IN ('sent','done','uncertain')", (int(number),)):
        return f'Video {number} inka pampaledu.\nNext: /week status'
    week._set(int(number), db, views=count)
    every, scores, best = week.rows(db, 'views IS NOT NULL'), week.score(db), week.winner(db)
    names = {'page': 'page nimpe videos', 'before': 'before/after videos', 'tips': '3 tips videos', 'sheet': 'sheet videos'}
    text = f'Video {int(number)}: {count} views rasukunna ({len(every)} videos ki numbers unnayi).\n'
    if not scores:
        return text + 'Inka tondaraga undi (too early): 6 videos, okko rakam lo 2 kavali.\nNext: /week seen 4 (views)'
    if not best:
        return text + 'Teda peddaga ledu; anni rakalu kalipe chestanu.\nNext: /week status'
    return text + f'Ekkuva chustunnavi: {names[best]}. Next pack lo avi ekkuva untayi.\nNext: /week status'


EXTRA = {'facebook': facebook, 'linkedin': linkedin, 'invite': invite, 'answers': answers, 'loop': loop, 'seen': seen}


def handle(text, ctx):
    clean = ' '.join(str(text or '').split())
    match = TEXT.fullmatch('/week videos' if clean.lower() == 'week videos' else clean)
    if clean.lower() in ('/weekpack', 'weekpack'):           # the name in the help list; always answered here
        match = TEXT.fullmatch('/week status')
    if not match or not _owner(ctx):
        return None
    import social_week as week
    first = (match[1] or '').lower().split(' ')[0]
    if first in EXTRA:
        return {'text': EXTRA[first](ctx, match[1][len(first):].strip())}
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
