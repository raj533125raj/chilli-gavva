"""Strict public verification tags; bare codes require a known engine prompt."""
import re
from html.parser import HTMLParser
import google_verification as verification
import gumroad_autolist as auto

LINKS = {'google': 'https://search.google.com/search-console', 'bing': 'https://www.bing.com/webmasters/',
         'pinterest': 'https://www.pinterest.com/settings/'}


class Tag(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.bad = False

    def handle_starttag(self, tag, attrs):
        names = [k for k, v in attrs]
        if tag != 'meta' or len(set(names)) != len(names) or set(names) != {'name', 'content'}:
            self.bad = True
        self.tags.append(dict(attrs))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        self.bad = True

    def handle_data(self, data):
        if data.strip():
            self.bad = True

    def handle_comment(self, data):
        self.bad = True

    def handle_decl(self, decl):
        self.bad = True


def extract(text, expected=''):
    text = str(text).strip()
    if text.startswith('<'):
        tag = Tag()
        try:
            tag.feed(text)
            tag.close()
        except ValueError:
            return None
        if tag.bad or len(tag.tags) != 1:
            return None
        attrs = tag.tags[0]
        engine = {'google-site-verification': 'google', 'msvalidate.01': 'bing', 'p:domain_verify': 'pinterest'}.get(str(attrs.get('name')).lower())
        code = attrs.get('content') or ''
    else:
        engine, code = expected, text
    pattern = {'bing': verification.BING_RX, 'pinterest': verification.PINTEREST_RX}.get(engine, r'[A-Za-z0-9_-]{8,256}')
    if engine not in LINKS or not re.fullmatch(pattern, code) or verification.secret_guard.scan_text(code):
        return None
    return engine, code


def live_text(engine):
    if engine == 'pinterest':
        return ('Pinterest tag LIVE ✅. Ippudu Pinterest lo Verify nokkandi.\nSettings → Link to Pinterest → Websites: Claim → Continue → address → Verify'
                + '\nNext: Verify ayyaka /pinterest start')
    name = verification.ENGINES[engine][0]
    return f'{name} tag LIVE ✅. Ippudu {name} lo Verify nokkandi\nNext: {LINKS[engine]}'


def tell_live(engine, db_path=None, now=None):
    """R1-B-2: ONE phone message through the shared daily budget. False = quiet hours, ask again on the next run.
    An evening-card event (the old way) told the owner up to a day later."""
    import message_diet
    import notification_hours
    import notify
    if notification_hours.quiet(now):
        return False
    text = live_text(engine)
    configured, token, chat_id = notify._telegram_configured()
    if configured:   # over the daily limit -> the budget itself moves it to the card
        message_diet.dispatch(text, lambda value: notify._post(token, chat_id, value), db_path, now, kind='urgent')
    else:
        message_diet.enqueue(text, db_path, now)
    return True


def already_verified(engine, db_path=None):
    """Pinterest was claimed at 22:40 and the phone asked for the claim at 07:35 the next morning."""
    if engine != 'pinterest':
        return False
    import tg_pinterest
    return dict(tg_pinterest.progress(db_path))['claim']


def observe(body, db_path=None, now=None, notify=True):
    """Use the existing home probe response; no second HTTP request."""
    import site_launch_check
    head = str(body).split('</head>', 1)[0]
    row = site_launch_check.saved(db_path)
    states = dict(row.get('verify') or {})
    for engine, (_name, key, getter, _save) in verification.ENGINES.items():
        tag = getter(db_path)
        if not tag:
            continue
        states[engine] = 'live' if tag in head else 'missing'
        code = auto.get(key, '', db_path)
        if notify and states[engine] == 'live' and auto.get('verification_told_'+engine, '', db_path) != code:
            if already_verified(engine, db_path) or tell_live(engine, db_path, now):
                auto.put('verification_told_'+engine, code, db_path)
    row['verify'] = states
    auto.put(site_launch_check.STATE_KEY, row, db_path)
    return states
