"""One ordered setup list, derived from observed robot state; no publishing here."""
import gumroad_autolist as auto

BIO = 'Printable planners, trackers and worksheets. Check the preview pages and included file details before choosing.'
GOOGLE = 'https://search.google.com/search-console'
BING = 'https://www.bing.com/webmasters/'


SHOP_NAME = 'Chilli Gavva'


def observe_store(page, db_path=None):
    """S1-H-1: what a visitor sees on the public store page ticks the step; nothing is ever un-ticked here."""
    import html
    import re
    text = ' '.join(html.unescape(html.unescape(str(page or ''))).split()).casefold()
    seen = []
    if BIO.split('.')[0].casefold() in text:
        auto.put('setup_bio_done', True, db_path)
        seen.append('bio')
    name = re.escape(SHOP_NAME.casefold())
    if re.search(r'"name"\s*:\s*"' + name + r'"|<title>\s*' + name + r'\b|<h1[^>]*>\s*' + name + r'\s*<', text):
        auto.put('setup_name_done', True, db_path)
        seen.append('name')
    return seen


def optional_step(db_path=None):
    """S1-H-1: the shop display name. Never counted and never before a real step; the owner decides."""
    if auto.get('setup_name_done', False, db_path):
        return None
    return {'text': 'Optional: shop peru "' + SHOP_NAME + '" ani pettala? Mee istam.\n'
                    'Gumroad → Settings → Profile → Name → ' + SHOP_NAME + ' → Update settings\n'
                    'https://gumroad.com/settings/profile\nNext: pettaka Done, vaddu ante Skip.',
            'keyboard': {'inline_keyboard': [[{'text': 'Done', 'callback_data': 'Setup done name'},
                                              {'text': 'Skip', 'callback_data': 'Setup skip name'}]]}}


def steps(db_path=None):
    import google_verification as verification
    import owner_todo
    import pinterest_rss
    import public_channel
    import public_store
    import selltest_site
    import site_health
    import site_launch_check
    base = selltest_site.base_url(db_path).rstrip('/')
    live = site_health.saved(db_path).get('state') == 'live'
    done = owner_todo._done(db_path)
    tags = site_launch_check.saved(db_path).get('verify', {})
    feeds = pinterest_rss.live_feeds(db_path)   # S1-G-1: only a feed that a GET of the live site really read
    hidden = (auto.get(public_store.STATE_KEY, {}, db_path) or {}).get('hidden') or []
    # Behind the 'Load more' button = on the page; there is nothing to set.
    manual = [e for e in hidden if not str(e.get('reason', '')).startswith('unpublished') and 'load more' not in str(e.get('reason', '')).lower()]
    rows = [
        dict(key='site', done=live, ready=True, text='Website live avvali\nhttps://github.com/raj533125raj/chilli-gavva/settings/pages\nSource → GitHub Actions; robot next run lo check chestundi.\nCopy: '+base+'/'),
        dict(key='channel', done=bool(auto.get('connected_public_channel', '', db_path) or public_channel.username(db_path)), ready=True,
             text='Telegram → New Message → New Channel → name → Public Channel → username → Create.\nChannel name → Edit → Administrators → Add Admin → @chilligavvabot → Post Messages ON → Save.\nCopy: @chilligavvabot — https://t.me/chilligavvabot'),
        dict(key='bio', done=bool(auto.get('setup_bio_done', False, db_path)), ready=True,
             text='Store bio paste chesi Save nokkandi.\nhttps://gumroad.com/settings/profile\nCopy: '+BIO),
        dict(key='pins', done=('pinsrss', 'connect') in done, ready=live and bool(feeds),
             text='Pinterest → Settings → Bulk create Pins → Auto-publish → Connect RSS feed\nhttps://www.pinterest.com/settings/bulk-create-pins\nCopy: '+('\nCopy: '.join(f['url'] for f in feeds[:1]) if feeds else 'feed inka ready kaaledu')),
        dict(key='google', done=bool(verification.meta(db_path)) and tags.get('google') == 'live', ready=live,
             text='Google → Add property → URL prefix → HTML tag; whole tag ikkada paste cheyandi.\n'+GOOGLE+'\nCopy: '+base+'/'),
        dict(key='bing', done=bool(auto.get('setup_bing_done', False, db_path)) or bool(verification.bing_meta(db_path)) and tags.get('bing') == 'live', ready=live,
             text='Bing → Import from Google Search Console → site select → Import; ayyaka Done nokkandi.\nLeda Add site → HTML Meta Tag; whole tag ikkada paste cheyandi.\n'+BING+'\nCopy: '+base+'/'),
        dict(key='hidden', done=not manual, ready=True,
             text='Gumroad → Profile → Products section → products select → Save.\nhttps://gumroad.com/settings/profile\nCopy: '+', '.join(str(e.get('name') or 'Product') for e in manual)[:700])]
    if auto.get('instagram_drafts_ready', 0, db_path) or auto.get('instagram_enabled', False, db_path):
        import os
        rows.append(dict(key='instagram',done=bool(os.environ.get('INSTAGRAM_ACCESS_TOKEN') and os.environ.get('INSTAGRAM_ACCOUNT_ID')),
            ready=True,text='Instagram → Settings and activity → Account type and tools → Switch to professional account; Edit profile → Links → '+base+'/.\n'
            'Meta → Create app (Business) → Instagram → API setup with Instagram business login → Generate token: https://developers.facebook.com/apps/\n'
            'GitHub → Settings → Secrets and variables → Actions → New repository secret. Name box lo INSTAGRAM_ACCOUNT_ID, tarvata inkoti INSTAGRAM_ACCESS_TOKEN.\n'
            'Chat lo token pampakandi. Posting OFF; secrets add chesaka /setup.'))
    return rows


def pending(db_path=None):
    return [r for r in steps(db_path) if not r['done']]


def robots_turn(row, db_path=None):
    """R1-E-1: True when the owner already did this step and only the robot's publish / check is left."""
    import google_verification as verification
    import site_health
    import site_seo
    if row['key'] == 'google':
        return bool(verification.meta(db_path))
    if row['key'] == 'bing':
        return bool(verification.bing_meta(db_path))
    if row['key'] == 'site':
        result = auto.get(site_seo.RESULT_KEY, None, db_path)
        return (isinstance(result, dict) and result.get('state') in ('started', 'running', 'live')
                and not site_health.setup_missing(db_path))
    return False


def owner_now(db_path=None):
    """Setup steps the owner can really do now: open, ready, and not waiting for the robot."""
    return [r for r in pending(db_path) if r.get('ready', True) and not robots_turn(r, db_path)]


def card_line(db_path=None):
    rows = steps(db_path)
    n = sum(bool(r['done']) for r in rows)
    return f'Setup {n}/{len(rows)} — /setup' if n < len(rows) else ''


def _reply(db_path=None, page=0):
    rows = pending(db_path)
    if not rows and optional_step(db_path):
        return optional_step(db_path)
    if not rows:
        total = len(steps(db_path))
        return {'text': f'Setup {total}/{total} ✅ anni ayyayi.'}
    row = next((r for r in rows if not robots_turn(r, db_path)), None)   # R1-E-1: never ask twice for a saved tag
    if row is None:
        return {'text': card_line(db_path) + '\nMee setup pani ayyindi ✅ migilinadi robot check chestundi.\nNext: /site'}
    text = card_line(db_path)+'\n'+row['text'] if row['ready'] else card_line(db_path)+'\n'+row['key']+' kosam site/feed check inka ready kaaledu; robot malli check chestundi.'
    if row['key'] == 'pins' and row['ready']:
        import pinterest_rss
        feeds = pinterest_rss.live_feeds(db_path)
        page = max(0, min(int(page), (len(feeds)-1)//2))
        selected = feeds[page*2:page*2+2]
        import tg_pinterest   # U3-D: account, tag, claim, feeds; each tick comes from its own check or Done button
        ticks = sum(done for _key, done in tg_pinterest.progress(db_path))
        text = (card_line(db_path)+f'\nPinterest {ticks}/4 ✅ Business account + claimed website kavali: /pinterest start\n'
                'Settings → Create Pins in bulk → Auto-publish → Connect RSS feed → board → Save\n'
                +'\n'.join('Copy: '+f['url'] for f in selected))
        buttons = [{'text': 'Done', 'callback_data': 'Setup done pins'}]
        if (page+1)*2 < len(feeds):
            buttons.insert(0, {'text': 'Next feeds', 'callback_data': 'Setup rss '+str(page+1)})
        if page:
            buttons.insert(0, {'text': 'Previous feeds', 'callback_data': 'Setup rss '+str(page-1)})
        return {'text': text, 'keyboard': {'inline_keyboard': [buttons]}}
    if row['key'] in ('google', 'bing') and row['ready']:
        auto.put('setup_verification_engine', row['key'], db_path)
    result = {'text': text}
    if row['key'] in ('bio', 'pins', 'bing') and row['ready']:
        result['keyboard'] = {'inline_keyboard': [[{'text': 'Done', 'callback_data': 'Setup done '+row['key']}]]}
    return result


def reply(db_path=None, page=0):
    """lead 21 Dec: every owner reply ends with exactly one Next: line (reply style rule)."""
    result = _reply(db_path, page)
    lines = str(result.get('text', '')).rstrip().splitlines()
    if not any(line.startswith('Next:') for line in lines):
        if '✅ anni ayyayi.' in result['text']:
            nxt = 'Next: /todo'
        elif result.get('keyboard'):
            nxt = 'Next: step chesi Done nokkandi.'
        else:
            nxt = 'Next: ee step chesaka /setup — robot tick chestundi.'
        if len(lines) + 1 > 5 and lines and lines[0].startswith('Setup '):
            nxt += ' (' + lines[0].split(' — ')[0] + ')'   # keep <= 5 lines: the count moves into the Next line
            lines = lines[1:]
        result['text'] = '\n'.join(lines + [nxt])
    return result


def burden_line(db_path=None, now=None):
    """R1-E-1: only what the owner must really do now: ready setup steps + the (max 5) rows /todo shows.

    Drafts the 24 h rule decides, old rows and steps waiting for the robot are never counted as owner work."""
    import owner_todo
    setup = owner_now(db_path)
    todo, _rest = owner_todo.shown_and_rest(db_path, now)
    # Setup owns profile/RSS; Todo's hidden rows concern API publication only.
    # Use the canonical merged Todo rows, never raw reasons for one product.
    minutes = {'site': 2, 'channel': 3, 'bio': 2, 'pins': 3, 'google': 2, 'bing': 2, 'hidden': 3, 'instagram': 5}
    n = len(set(r['key'] for r in setup)) + len({(r['kind'], r['key']) for r in todo})
    if not n:
        return ''
    estimate = sum(minutes[r['key']] for r in setup) + sum(3 if r['kind'] == 'upgrade' else 2 for r in todo)
    return f'Mee pani: {n} steps, ~{estimate} min — /setup'
