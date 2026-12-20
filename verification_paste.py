"""Strict public verification tags; bare codes require a known engine prompt."""
import re
from html.parser import HTMLParser
import google_verification as verification
import gumroad_autolist as auto

LINKS = {'google': 'https://search.google.com/search-console', 'bing': 'https://www.bing.com/webmasters/'}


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
        engine = {'google-site-verification': 'google', 'msvalidate.01': 'bing'}.get(str(attrs.get('name')).lower())
        code = attrs.get('content') or ''
    else:
        engine, code = expected, text
    pattern = verification.BING_RX if engine == 'bing' else r'[A-Za-z0-9_-]{8,256}'
    if engine not in LINKS or not re.fullmatch(pattern, code) or verification.secret_guard.scan_text(code):
        return None
    return engine, code


def observe(body, db_path=None, now=None, notify=True):
    """Use the existing home probe response; no second HTTP request."""
    import message_diet
    import site_launch_check
    head = str(body).split('</head>', 1)[0]
    row = site_launch_check.saved(db_path)
    states = dict(row.get('verify') or {})
    for engine, getter, key in [('google', verification.meta, verification.KEY), ('bing', verification.bing_meta, verification.BING_KEY)]:
        tag = getter(db_path)
        if not tag:
            continue
        states[engine] = 'live' if tag in head else 'missing'
        code = auto.get(key, '', db_path)
        if notify and states[engine] == 'live' and auto.get('verification_told_'+engine, '', db_path) != code:
            name = 'Google' if engine == 'google' else 'Bing'
            message_diet.enqueue('Ippudu '+name+' lo Verify nokkandi\n'+LINKS[engine], db_path, now)
            auto.put('verification_told_'+engine, code, db_path)
    row['verify'] = states
    auto.put(site_launch_check.STATE_KEY, row, db_path)
    return states
