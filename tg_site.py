"""Owner entry point for private landing-page drafts."""
import os
import re
import selltest_site

# B11-H-1: /traffic (tg_traffic) shares this menu entry so the one-page /menu stays under its limit.
COMMANDS = [{'cmd': '/site', 'words': ['site', 'traffic', '/traffic'], 'help_en': 'Website: /site auto on|off, /site status, /site help, /site verify google|bing CODE, /site prepare N; /traffic = 4 traffic switches',
             'help_te': 'Website auto publish: /site auto on; /traffic = 4 switches ✅/❌.'}]


def handle(text, ctx):
    if isinstance(text, str) and re.fullmatch(r'/?traffic(?:@\w+)?', text.strip(), re.I):
        import tg_traffic   # lead fix push132: /traffic shares this menu entry; answer it here too
        return tg_traffic.handle(text, ctx)
    if not isinstance(text, str) or not re.match(r'^/?site(?:@\w+)?(?:\s|$)', text.strip(), re.I):
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '')
    if owner and str(ctx.get('chat_id')) != owner:
        return None
    args = text.strip().split()[1:]
    if args in (['auto'], ['status'], ['auto', 'status']):
        import site_seo
        return {'text': site_seo.status_text(ctx.get('db_path'))}
    if args and args[0].lower() == 'help':
        return {'text': help_card(ctx.get('db_path'))}
    if args and args[0].lower() == 'verify':
        return {'text': verify(args[1:], ctx)}
    if len(args) == 2 and args[0].lower() == 'auto' and args[1].lower() in ('on', 'off'):
        import site_seo
        on = site_seo.set_auto(args[1].lower() == 'on', ctx.get('db_path'))
        if on:
            return {'text': 'Site auto ON ✅ kotha listing tarvata (leda roju marpu unte) robot website publish chestundi.\n'
                            'Pages setup okkasari: docs/PAGES-TENGLISH.md\nNext: /site auto off (undo)'}
        return {'text': 'Site auto OFF; pages private ga ready avtayi, publish cheyanu.\nNext: /site auto on'}
    try:
        if len(args) in (2, 3) and args[0] == 'preview' and args[1].isdigit() and (len(args) == 2 or args[2] == 'sample'):
            path = selltest_site.preview(int(args[1]), len(args) == 3, ctx.get('products_dir'), ctx.get('db_path'))
            sender = ctx.get('send_document') or ctx.get('send_photo')
            if not callable(sender) or sender(str(path), caption='Landing Draft content PNG; HTML layout kosam /site prepare N tho Draft chudandi.') is False:
                return {'text':'Page PNG send avvaledu.\nNext: /site preview '+args[1]+' malli pampandi.'}
            return {'handled':True}
        if len(args) == 2 and args[0] == 'base':
            selltest_site.set_base(args[1], ctx.get('db_path'))
            return {'text':'Site URL save chesanu; pages malli review cheyandi.\nNext: /site prepare pampandi.'}
        if args == ['prepare'] or len(args) == 2 and args[0] == 'prepare' and args[1].isdigit():
            aid = int(args[1]) if len(args) == 2 else None
            lines = selltest_site.prepare(aid, ctx.get('products_dir'), ctx.get('db_path'))
            return {'text': '\n'.join(lines or ['Sell test inka ledu.'])+
                    '\nNext: /view ID tho Draft chudandi; approve ayyaka publish-content ni meere run cheyandi.'}
        return {'text': 'Landing Draft kosam /site prepare N pampandi.\nNext: /selltest list lo Pack number chudandi.'}
    except (OSError, ValueError, ImportError):
        return {'text': 'Landing Draft ready kaaledu.\nNext: /upload N tho Pack files check cheyandi.'}


def help_card(db_path=None):
    """CUB-2: Google + Bing setup in one card (steps from the Cowork K-1 note, checked against our own commands)."""
    import selltest_site
    url = selltest_site.base_url(db_path) + '/'
    return ('Mundu: /site status lo "Website check: LIVE ✅" vachaka matrame cheyandi.\n'
            'Google: Search Console → Add property → URL prefix → ' + url + ' → HTML tag → content="..." copy → '
            '/site verify google CODE\n'
            'Bing: Webmaster Tools → Import from Google Search Console (leda HTML Meta Tag → /site verify bing CODE)\n'
            'Next publish tarvata Verify nokki, Sitemaps → sitemap.xml → Submit; 2 vaaralu wait, paid links / fake traffic vaddu.\n'
            'Next: /site verify google CODE')


def verify(args, ctx):
    """/site verify google|bing CODE: the PUBLIC verification code (not a secret, never a login)."""
    import google_verification
    db = ctx.get('db_path')
    if len(args) < 2 or args[0].lower() not in ('google', 'bing'):
        return 'Ila pampandi: /site verify google CODE leda /site verify bing CODE.\nNext: /site help'
    engine, code = args[0].lower(), ' '.join(args[1:])   # a pasted whole <meta ...> tag has spaces
    match = re.search(r'content=["\']?([^"\'\s>]+)', code)
    code = match.group(1) if match else code
    try:
        if engine == 'google':
            google_verification.set_code(code, db)
        else:
            google_verification.set_bing(code, db)
    except ValueError as exc:
        return str(exc) + '\nNext: /site help'
    try:
        import listed_site
        listed_site.prepare(db, ctx.get('products_dir'))
    except (OSError, ValueError):
        pass
    name = 'Google' if engine == 'google' else 'Bing'
    return (name + ' code save chesanu; next Site build lo home page head lo meta tag untundi.\n'
            'Website publish ayyaka ' + name + ' lo Verify nokkandi.\nNext: /site status')
