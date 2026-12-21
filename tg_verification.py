"""Recognize whole verification meta tags pasted into the owner's normal chat."""
import os
import re
import verification_paste
import gumroad_autolist as auto

COMMANDS = [{'cmd': '/verifytag', 'words': ['verifytag'], 'help_en': 'How to paste a Google/Bing verify tag',
             'help_te': 'Google/Bing verify tag ela pampali'}]
PRIORITY = 20


def handle(text, ctx):
    if re.fullmatch(r'/?verifytag(?:@\w+)?', str(text).strip(), re.I):   # lead: the plugin's one command (help only)
        return {'text': 'Google leda Bing "HTML tag" (<meta ...>) ni motham copy chesi ikkada paste cheyandi; nenu site lo pettanu.\nNext: /setup'}
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db = ctx.get('db_path')
    expected = auto.get('setup_verification_engine', '', db)
    parsed = verification_paste.extract(text, expected)
    if parsed is None:
        if str(text).lstrip().startswith('<meta'):
            return {'text': 'Google/Bing verification meta tag matrame pampandi.\nNext: /setup'}
        return None
    engine, code = parsed
    import tg_site
    text = tg_site.verify([engine, code], ctx)
    auto.put('setup_verification_engine', '', db)
    # Build first, request publication only through the existing owner switch.
    import site_seo
    site_seo.request(db, ctx.get('now'))
    import site_health
    row = site_health.probe(db, ctx.get('now'), notify_verification=False)
    if row and row.get('state') == 'live':
        import site_launch_check
        if site_launch_check.saved(db).get('verify', {}).get(engine) == 'live':
            auto.put('verification_told_'+engine, auto.get(verification_paste.verification.KEY if engine == 'google' else verification_paste.verification.BING_KEY, '', db), db)
            name = 'Google' if engine == 'google' else 'Bing'
            return {'text': 'Ippudu '+name+' lo Verify nokkandi\n'+verification_paste.LINKS[engine]}
    return {'text': text}
