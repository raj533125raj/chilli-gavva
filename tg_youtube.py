"""CXLD-2: /youtube — owner switch for automatic YouTube Shorts uploads (default OFF, max 1 a day)."""
import os
import re

# CUI-1: /videos (the last 3 short video drafts) shares this menu entry so the one-page /menu stays short.
COMMANDS = [{'cmd': '/youtube', 'category': 'Posts', 'words': ['youtube', 'videos'],
             'help_en': '/youtube on|off|status - automatic YouTube Shorts (after one-time setup); '
                        '/videos - the last 3 short video drafts',
             'help_te': '/youtube on - ready videos YouTube Shorts ki robot upload chestundi (rojuki 1); '
                        '/videos - chivari 3 short videos'}]
_SLASH = re.compile(r'^/youtube(?:@\w+)?(?:\s+(\S+))?\s*$', re.I)
_VIDEOS = re.compile(r'^/?videos(?:@\w+)?\s*$', re.I)


def videos_text(db_path=None, limit=3):
    """CUI-1: the last 3 short-video drafts (real pages + checked words); upload state from youtube_upload."""
    import tg_listed
    import youtube_upload
    from marketing import team
    with team.connect(db_path) as conn:
        rows = conn.execute("SELECT aid, detail, ts FROM marketing_jobs WHERE cube='short_video' AND job='video' "
                            "AND state='done' ORDER BY ts DESC LIMIT ?", (int(limit),)).fetchall()
    upload = 'ON (rojuki 1)' if youtube_upload.is_on(db_path) else 'OFF'
    if not rows:
        return ('Short videos inka levu; listed pack ki robot real pages tho chestundi.\n'
                f'YouTube upload: {upload}.\nNext: /team plan')
    lines = [f'Chivari {len(rows)} short videos (real pages, music ledu; YouTube upload {upload}):']
    for aid, detail, ts in rows:
        title = ((tg_listed.get_listed(aid, db_path) or {}).get('title') or f'Pack #{aid}')[:45]
        made = 'video ready' if str(detail).startswith('video') else 'frames + caption ready (video kosam ffmpeg)'
        state = youtube_upload.state(aid, db_path)
        posted = ' · YouTube lo undi' if state and state[0] == 'uploaded' else ''
        lines.append(f'#{aid} {title}: {made}, {str(ts)[:10]}{posted}')
    lines.append('Next: /youtube on (upload kavali ante) leda Reels lo meere post cheyandi')
    return '\n'.join(lines)


def video_files(db_path=None, products_dir=None, limit=3):
    """The real files of the last 3 drafts: short.mp4, or the hook frame when ffmpeg was missing."""
    from marketing import runners, team
    with team.connect(db_path) as conn:
        aids = [r[0] for r in conn.execute("SELECT aid FROM marketing_jobs WHERE cube='short_video' AND job='video' "
                                           "AND state='done' ORDER BY ts DESC LIMIT ?", (int(limit),))]
    ctx = {'db_path': db_path, 'products_dir': products_dir, 'cache': {}}
    files = []
    for aid in aids:
        try:
            pack = runners.pack_dir(aid, ctx)
            folder = runners.short_dir(pack, ctx) if pack else None
        except (OSError, ValueError):
            folder = None
        for name in ('short.mp4', 'frame-1.png'):
            if folder and (folder / name).is_file():
                files.append(folder / name)
                break
    return files


def handle(text, ctx):
    text = str(text or '').strip()
    if _VIDEOS.match(text):
        owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
        if not owner or str(ctx.get('chat_id')) != owner:
            return None
        text = videos_text(ctx.get('db_path'))
        send = ctx.get('send_document')
        for path in video_files(ctx.get('db_path'), ctx.get('products_dir')) if callable(send) else []:
            send(str(path), caption=f'Short video draft: {path.parent.parent.name}'[:200])
        return {'text': text}
    match = _SLASH.match(text)
    if not match and text.lower() != 'youtube':
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not owner or str(ctx.get('chat_id')) != owner:
        return None
    import youtube_upload
    db = ctx.get('db_path')
    word = (match[1] if match else '') or 'status'
    word = word.lower()
    if word == 'test':                                       # after a locked test: try one more video
        auto_state = youtube_upload.test_state(db).get('state')
        if auto_state == 'wait':
            return {'text': youtube_upload.status_text(db)}
        youtube_upload.auto.put(youtube_upload.TEST, {}, db)
        word = 'on'
    if word == 'on':
        if youtube_upload.test_state(db).get('state') in ('locked', 'wait'):
            return {'text': youtube_upload.status_text(db)}
        youtube_upload.set_on(True, db)
        if youtube_upload.test_state(db).get('state') != 'public':
            extra = '' if youtube_upload.configured() else '\nSetup inka ledu: docs/YOUTUBE-STEPS.md (okkasari).'
            return {'text': 'YouTube auto ON ✅ modata okka test video matrame veltundi; 24 gantala tarvata public ga undo ledo cheptanu.' + extra
                    + '\nNext: /youtube off (undo)'}
        extra = '' if youtube_upload.configured() else '\nSetup inka ledu: docs/YOUTUBE-STEPS.md (okkasari).'
        return {'text': 'YouTube auto ON ✅ ready video rojuki 1 upload chestanu.' + extra + '\nNext: /youtube off (undo)'}
    if word == 'off':
        youtube_upload.set_on(False, db)
        return {'text': 'YouTube auto OFF; videos ready files ga untayi.\nNext: /youtube on'}
    return {'text': youtube_upload.status_text(db)}
