"""T5-C-2: one short video a day in the owner's chat, shared by hand in 2 taps.

/shorts                what is next and whether the daily video is ON
/shorts daily on|off   default OFF: one video a day with a ready caption, 5 hashtags and the product link
/shorts N now          the video of product N at once
The robot uploads nothing anywhere: it only sends the file to the owner (press Share on the video, pick the app).
"""
import datetime as dt
import os
import re
import tempfile
from pathlib import Path

import gumroad_autolist as auto

COMMANDS = [{'cmd': '/shorts', 'category': 'Posts', 'words': ['shorts'],
             'help_en': '/shorts daily on|off - one ready short video a day in this chat; /shorts N now - video of product N',
             'help_te': '/shorts daily on - rojuki okka ready short video ee chat ki; /shorts 12 now - Pack 12 video ippude'}]
SWITCH = 'shorts_daily'
WANTED = 'shorts_wanted'   # "/shorts N now" that met a run without the video tool: the next run installs it and sends the video
TEXT = re.compile(r'/?shorts(?:@\w+)?(?:\s+(?:daily\s+(on|off)|#?(\d{1,9})\s+now|status))?', re.I)
SHARE = 'Video open chesi Share nokkandi → YouTube Shorts leda Reels.'


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS shorts_sent (day TEXT NOT NULL, aid INTEGER NOT NULL, script TEXT NOT NULL, '
                 'automatic INTEGER NOT NULL, state TEXT NOT NULL)')
    return conn


def is_on(db_path=None):
    return auto.get(SWITCH, False, db_path) is True


def products(db_path=None, products_dir=None, now=None):
    """[(aid, title, link)] of listed, not-hidden products: least shown first, then in-season first."""
    import channel_plan
    import season
    rows = [(int(i['ref'].split(':')[1]), i['text'].split('\n')[0]) for i in channel_plan.products(db_path, products_dir)]
    with connect(db_path) as conn:
        seen = dict(conn.execute('SELECT aid,COUNT(*) FROM shorts_sent GROUP BY aid').fetchall())
    day = dt.date.fromisoformat(auto.local_day(now))
    return sorted(season.peak_first(rows, lambda r: r[1], day), key=lambda r: seen.get(r[0], 0))


def link(aid, db_path=None):
    import tg_listed
    import utm
    url = auto.records(db_path).get(int(aid), {}).get('url') or (tg_listed.get_listed(int(aid), db_path) or {}).get('url')
    clean = tg_listed.validate_url(url)[0] if url else None
    return utm.tag(clean, 'video') if clean else ''


def build(aid, folder, db_path=None, products_dir=None, now=None, env=None, runner=None):
    """Make the video of one product. Returns (result of short_video.make, caption, script key)."""
    import design_review
    import file_facts
    import gumroad_samples
    import pin_ready
    import short_scripts
    from tools import short_video
    pack = design_review.pack_folder(aid, products_dir)
    url = link(aid, db_path)
    if pack is None or not url:
        raise ValueError('not listed')
    try:
        facts = file_facts.read(pack)
    except (OSError, ValueError, KeyError):
        facts = None
    title = pin_ready.read_listing(pack).get('title') or pack.name
    with connect(db_path) as conn:
        used = [r[0] for r in conn.execute('SELECT script FROM shorts_sent')]
    day = dt.date.fromisoformat(auto.local_day(now))
    script = short_scripts.for_topic(title, day, used, facts) or short_scripts.for_link(url, facts)
    sample = bool(gumroad_samples.lead_link(int(aid), db_path))
    if runner is None:                                       # U4-A: the product's own sheet fills itself (real ffmpeg only)
        made = _filling(pack, folder, title, script, env)
        if made:
            return made, video_caption(made, script, url, aid, db_path, now), (script or {}).get('key', '')
    options = {} if runner is None else {'runner': runner}
    result = short_video.make(pack, folder, sample, env=env, script=script, **options)
    import gumroad_offers
    offer = gumroad_offers.mention(int(aid), db_path, now)   # T5-I-1: only while the code really runs
    caption = short_video.caption_text(result['texts'], script, result['title'], url + ('\n' + offer if offer else ''))
    return result, caption, (script or {}).get('key', '')


def _filling(pack, folder, title, script, env=None):
    """The "it fills itself" video from the pack's own workbook, or None: no video tool, or no workbook that can be shown."""
    import sell_ready
    import short_kinds
    from tools import short_video
    ffmpeg = short_video.ffmpeg_path(env)
    if not ffmpeg:
        return None
    clip = short_kinds.for_pack(pack, title, (script or {}).get('hook', ''))
    if clip is None or any(sell_ready.check_money_text(t) for t in clip.texts()):
        return None
    video = short_kinds.encode(clip, Path(folder) / short_video.VIDEO_FILE, ffmpeg)
    return dict(video=str(video), frames=[], texts=clip.texts()[:-1], title=short_video.short_title(title), total=clip.seconds, reason='', kind='sheet')


def video_caption(made, script, url, aid, db_path=None, now=None):
    import gumroad_offers
    from tools import short_video
    offer = gumroad_offers.mention(int(aid), db_path, now)
    return short_video.caption_text(made['texts'], script, made['title'], 'The entries are made up.\n' + url + ('\n' + offer if offer else ''))


def _senders(ctx=None):
    """(send_video, send_album) to the owner's own chat, or None without a token."""
    if ctx and ctx.get('send_video'):
        return ctx['send_video'], ctx.get('send_media_group')
    import notify
    import telegram_inbox as inbox
    _ok, token, owner = notify._telegram_configured()
    if not token or not owner:
        return None

    def video(path, caption):
        fields = {'chat_id': owner, 'caption': caption, 'supports_streaming': 'true', 'width': 1080, 'height': 1920}
        reply = inbox._call_multipart(token, 'sendVideo', fields, {'video': (Path(path).name, Path(path).read_bytes())})
        return isinstance(reply, dict) and reply.get('ok') is True
    return video, lambda paths, caption='': inbox.send_media_group(token, owner, paths, caption=caption)


def deliver(aid, senders, db_path=None, products_dir=None, now=None, automatic=False, env=None, runner=None):
    """Make and send. Returns 'video', 'pictures' (no ffmpeg here) or '' (nothing reached the owner)."""
    send_video, send_album = senders
    day = auto.local_day(now)
    with tempfile.TemporaryDirectory() as folder:
        result, caption, script = build(aid, folder, db_path, products_dir, now, env, runner)
        if result['video']:
            kind, ok = 'video', send_video(result['video'], caption)
        else:
            kind, ok = 'pictures', send_album(result['frames'], caption) if send_album else False
    ok = ok is not False and bool(ok)
    with connect(db_path) as conn:
        conn.execute('INSERT INTO shorts_sent VALUES(?,?,?,?,?)', (day, int(aid), script, int(automatic), 'sent' if ok else 'uncertain'))
    return kind if ok else ''


def due(db_path=None, now=None):
    """May this run send a video? GitHub's Ubuntu image has no ffmpeg, so the workflow installs it only when this is true."""
    import guardrails
    import notification_hours
    if not guardrails.automation_allowed(db_path) or notification_hours.quiet(now):
        return False
    if auto.get(WANTED, None, db_path):
        return True
    import social_week                                       # U4-C: the weekly pack needs the same tool
    if auto.get(social_week.WANTED, None, db_path) or social_week.due(db_path, now):
        return True
    if not is_on(db_path):
        return False
    with connect(db_path) as conn:
        return not conn.execute('SELECT 1 FROM shorts_sent WHERE day=? AND automatic=1', (auto.local_day(now),)).fetchone()


def _tool(env=None):
    from tools import short_video
    return bool(short_video.ffmpeg_path(env))


def _wanted(senders, db_path=None, products_dir=None, now=None, env=None, runner=None):
    """The one video the owner asked for in a run without the video tool. Tried once, then forgotten."""
    aid = auto.get(WANTED, None, db_path)
    if not aid or not _tool(env):
        return None
    auto.put(WANTED, None, db_path)
    try:
        return aid if deliver(int(aid), senders, db_path, products_dir, now, False, env, runner) else None
    except (OSError, ValueError, KeyError, RuntimeError):
        return None


def daily(db_path=None, now=None, senders=None, products_dir=None, env=None, runner=None):
    """One automatic video a day while the switch is ON. Returns the product number or None."""
    import guardrails
    import notification_hours
    if not guardrails.automation_allowed(db_path) or notification_hours.quiet(now):
        return None
    if not is_on(db_path) and not auto.get(WANTED, None, db_path):
        return None
    if senders is None:
        senders = _senders() if guardrails._TEST_DATABASE is None else None
        if senders is None:
            return None
    asked = _wanted(senders, db_path, products_dir, now, env, runner)
    if not is_on(db_path):
        return asked
    with connect(db_path) as conn:
        if conn.execute('SELECT 1 FROM shorts_sent WHERE day=? AND automatic=1', (auto.local_day(now),)).fetchone():
            return None
    rows = products(db_path, products_dir, now)[:3]
    if rows:
        import message_diet                                  # V5-E-1: the video counts as one of the 6 messages of the day
        if not getattr(message_diet, 'claim', lambda *a: True)('short video', db_path, now):
            return None
    for aid, _title in rows:
        try:
            deliver(aid, senders, db_path, products_dir, now, True, env, runner)
            return aid
        except (OSError, ValueError, KeyError, RuntimeError):
            continue                                         # this product has no usable pictures: try the next one
    return None


def status_text(db_path=None, products_dir=None, now=None):
    from tools import short_video
    rows = products(db_path, products_dir, now)
    with connect(db_path) as conn:
        sent = conn.execute("SELECT COUNT(*) FROM shorts_sent WHERE state='sent'").fetchone()[0]
    on = is_on(db_path)
    after = f'Tarvata: #{rows[0][0]} {short_video.short_title(rows[0][1])[:50]}.' if rows else 'Listed product ki pictures inka ready kaaledu.'
    return (f"Rojuki 1 short video: {'ON' if on else 'OFF'}; ippativaraku {sent} pampanu.\n{after}\n"
            'Robot ekkada upload cheyadu; meere Share cheyali.\n'
            + ('Next: /shorts daily off (aapali ante)' if on else 'Next: /shorts daily on'))


def handle(text, ctx):
    match = TEXT.fullmatch(' '.join(str(text or '').split()))
    if not match:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db, now, root = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    if match[1]:
        if not str(text).strip().startswith('/'):
            return {'text': 'Owner command pampandi.\nNext: /shorts daily ' + match[1].lower()}
        auto.put(SWITCH, match[1].lower() == 'on', db)
        if match[1].lower() == 'off':
            return {'text': 'Roju video OFF.\nNext: /shorts daily on (malli kavali ante)'}
        return {'text': 'Roju 1 short video ON ✅; caption, 5 hashtags, link tho ee chat ki vastundi.\n' + SHARE
                + '\nNext: /shorts daily off (aapali ante)'}
    if match[2]:
        aid = int(match[2])
        senders = _senders(ctx)
        env = ctx.get('env') or os.environ
        if senders and not _tool(env) and env.get('GITHUB_ACTIONS') == 'true' and link(aid, db):
            auto.put(WANTED, aid, db)
            return {'text': f'#{aid} video tayaru chestunna; next round lo vastundi (~30 nimishalu).\nNext: /shorts'}
        try:
            kind = deliver(aid, senders, db, root, now, False, ctx.get('env'), ctx.get('ffmpeg_runner')) if senders else ''
        except ValueError:
            return {'text': f'#{aid} ki video cheyalenu: listed kaadu leda page pictures levu.\nNext: /listed'}
        except (OSError, KeyError, RuntimeError):
            kind = ''
        if kind == 'video':
            return {'text': f'#{aid} video paina undi ✅ (music ledu).\n{SHARE}\nNext: /shorts daily on (roju okati)'}
        if kind == 'pictures':
            return {'text': f'#{aid}: ee computer lo video tool (ffmpeg) ledu; pictures + caption pampanu.\n'
                            'GitHub robot lo ayithe video vastundi.\nNext: /shorts'}
        return {'text': f'#{aid} video pampadam kudaraledu.\nNext: /shorts {aid} now'}
    return {'text': status_text(db, root, now)}


if __name__ == '__main__':   # agent.yml: "python3 tg_shorts.py --due" (exit 0 = install the video tool in this run)
    import sys
    sys.exit(0 if sys.argv[1:] == ['--due'] and due() else 1)
