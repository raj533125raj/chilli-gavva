"""CXLD-2: /youtube — owner switch for automatic YouTube Shorts uploads (default OFF, max 1 a day)."""
import os
import re

COMMANDS = [{'cmd': '/youtube', 'category': 'Posts', 'words': ['youtube'],
             'help_en': '/youtube on|off|status - automatic YouTube Shorts (after one-time setup)',
             'help_te': '/youtube on - ready videos YouTube Shorts ki robot upload chestundi (rojuki 1)'}]
_SLASH = re.compile(r'^/youtube(?:@\w+)?(?:\s+(\S+))?\s*$', re.I)


def handle(text, ctx):
    text = str(text or '').strip()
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
    if word == 'on':
        youtube_upload.set_on(True, db)
        extra = '' if youtube_upload.configured() else '\nSetup inka ledu: docs/YOUTUBE-TENGLISH.md (okkasari).'
        return {'text': 'YouTube auto ON ✅ ready video rojuki 1 upload chestanu.' + extra + '\nNext: /youtube off (undo)'}
    if word == 'off':
        youtube_upload.set_on(False, db)
        return {'text': 'YouTube auto OFF; videos ready files ga untayi.\nNext: /youtube on'}
    return {'text': youtube_upload.status_text(db)}
