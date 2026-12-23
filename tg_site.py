"""Owner entry point for private landing-page drafts."""
import os
import re
import selltest_site

COMMANDS = [{'cmd': '/site', 'words': ['site'], 'help_en': 'Website: /site auto on|off, /site status, /site help, /site verify google|bing CODE, /site verify (status), /site indexnow on|off, /site prepare N',
             'help_te': 'Website auto publish: /site auto on.'}]


def handle(text, ctx):
    if not isinstance(text, str) or not re.match(r'^/?site(?:@\w+)?(?:\s|$)', text.strip(), re.I):
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '')
    if owner and str(ctx.get('chat_id')) != owner:
        return None
    args = text.strip().split()[1:]
    if not args:
        return {'text': short_card(ctx.get('db_path'), ctx.get('now'))}
    if args in (['auto'], ['status'], ['auto', 'status']):
        import site_seo
        return {'text': site_seo.status_text(ctx.get('db_path'))}
    if args and args[0].lower() == 'help':
        return {'text': help_card(ctx.get('db_path'))}
    if len(args) == 2 and args[0].lower() == 'indexnow' and args[1].lower() in ('on', 'off'):
        import site_seo   # Q3-C-1: free IndexNow ping after each publish, OFF by default
        if site_seo.set_indexnow(args[1].lower() == 'on', ctx.get('db_path')):
            return {'text': 'IndexNow ON ✅ prati site publish tarvata Bing/Yandex ki kotha pages cheptanu (free, login ledu).\n'
                            'Next: /site indexnow off (undo)'}
        return {'text': 'IndexNow OFF; search engines ki ping cheyanu.\nNext: /site indexnow on'}
    if args and args[0].lower() == 'verify':
        return {'text': verify(args[1:], ctx)}
    if len(args) == 2 and args[0].lower() == 'auto' and args[1].lower() in ('on', 'off'):
        import site_seo
        on = site_seo.set_auto(args[1].lower() == 'on', ctx.get('db_path'))
        if on:
            site_seo.request(ctx.get('db_path'), ctx.get('now'))   # R1-B-1: a tag saved while OFF goes live now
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
        return {'text': 'Ee /site command ledu; spelling chudandi.\nNext: /site help'}
    except (OSError, ValueError, ImportError):
        return {'text': 'Landing Draft ready kaaledu.\nNext: /upload N tho Pack files check cheyandi.'}


def short_card(db_path=None, now=None):
    """R1-D-1: "/site" alone: is the site live, is the tag live, the last publish, one Next. Saved checks only."""
    import google_verification
    import selltest_site
    import site_health
    import site_launch_check
    import site_seo
    state = site_health.saved(db_path).get('state')
    url = selltest_site.base_url(db_path) + '/'
    first = {'live': 'Website LIVE ✅ ' + url, None: 'Website inka check cheyaledu: ' + url}.get(
        state, 'Website ippudu open avvatledu ❌ ' + url)
    live = site_launch_check.saved(db_path).get('verify') or {}
    saved = {'google': google_verification.meta(db_path), 'bing': google_verification.bing_meta(db_path)}
    words = []
    for engine, name in (('google', 'Google'), ('bing', 'Bing')):
        if not saved[engine]:
            if engine == 'google':
                words.append('Google tag inka ivvaledu')
        elif live.get(engine) == 'live':
            words.append(name + ' tag LIVE ✅')
        else:
            words.append(name + ' tag save ayyindi, live site lo inka ledu')
    waiting = [e for e in saved if saved[e] and live.get(e) != 'live']
    if not site_seo.auto_on(db_path):
        step = '/site auto on'
    elif site_health.setup_missing(db_path):
        step = '/setup'
    elif state != 'live':
        step = '/site status'
    elif waiting:
        step = 'emi cheyakkarledu; tag LIVE ayyaka message pampistanu.'
    else:
        step = '/site verify' if saved['google'] else '/site help'
    import listed_site   # S1-E-1: every live product has a page, or its reason is here
    pages = listed_site.pages_line(db_path)
    return '\n'.join([first, '; '.join(words) + '.', site_seo.result_line(db_path)] + ([pages] if pages else [])
                     + ['Next: ' + step])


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
    if not args or [a.lower() for a in args] == ['status']:   # P3-H-1: where each code is (saved / built / live)
        import site_launch_check
        lines = site_launch_check.verify_lines(db, ctx.get('products_dir'))
        nxt = next((l.split('→ ')[-1] for l in lines if '→ /site verify' in l), '/site status')
        return '\n'.join(lines) + '\nNext: ' + nxt
    if len(args) < 2 or args[0].lower() not in ('google', 'bing'):
        return 'Ila pampandi: /site verify google CODE leda /site verify bing CODE.\nNext: /site help'
    engine, code = args[0].lower(), ' '.join(args[1:])   # a pasted whole <meta ...> tag has spaces
    if code.lstrip().startswith('<'):
        import verification_paste
        parsed = verification_paste.extract(code)
        if not parsed or parsed[0] != engine:
            return 'Google/Bing verification meta tag matrame pampandi.\nNext: /site help'
        code = parsed[1]
    try:
        if engine == 'google':
            google_verification.set_code(code, db)
        else:
            google_verification.set_bing(code, db)
    except ValueError as exc:
        return str(exc) + '\nNext: /site help'
    built = False
    try:
        import listed_site
        import selltest
        listed_site.prepare(db, ctx.get('products_dir'))
        home = selltest.products_root(ctx.get('products_dir')) / 'listed-site' / 'index.html'
        tag = (google_verification.meta if engine == 'google' else google_verification.bing_meta)(db)
        built = bool(tag) and home.is_file() and tag in home.read_text(encoding='utf-8').split('</head>')[0]
    except (OSError, ValueError):
        pass
    name = 'Google' if engine == 'google' else 'Bing'
    first = (name + ' code save chesanu; site build home page head lo tag undi ✅.' if built else
             name + ' code save chesanu; next Site build lo home page head lo meta tag untundi.')
    import site_seo   # R1-B-1: ask for the publish now; LIVE is checked and told by the robot
    return first + '\n' + site_seo.tag_saved_note(name, db, ctx.get('now'))
