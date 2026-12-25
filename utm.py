"""One canonical, idempotent source-tag helper for Gumroad product links."""
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SOURCES = frozenset({'site', 'pins', 'channel', 'video', 'community', 'sample'})   # P2-F-1: free sample -> paid

SITE_MEDIUMS = ('tool', 'printable', 'guide', 'topic', 'template', 'answer')   # T4-J: which kind of free page of our site sent the visit

ALIASES = {'pinterest': 'pins', 'telegram': 'channel', 'youtube': 'video'}   # older source names in the code


def tag(url, source, campaign='store', medium=None):
    """B12-B: product_url for a Gumroad product link; any other link (our own site page, a profile root) unchanged."""
    try:
        return product_url(url, ALIASES.get(source, source), campaign, medium)
    except ValueError:
        return url


def product_url(url, source, campaign='store', medium=None):
    if source not in SOURCES:
        raise ValueError('Unknown source')
    if medium is not None and medium not in SITE_MEDIUMS:
        raise ValueError('Unknown medium')
    if not isinstance(campaign, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', campaign):
        raise ValueError('Campaign must be a short tag without personal data')
    if not isinstance(url, str) or any(c.isspace() or ord(c) < 32 for c in url):
        raise ValueError('Invalid product URL')
    parsed = urlsplit(url)
    host = (parsed.hostname or '').lower()
    if (parsed.scheme != 'https' or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or not (host == 'gumroad.com' or host.endswith('.gumroad.com'))
            or not re.fullmatch(r'/l/[^/?#]+/?', parsed.path)):
        raise ValueError('Expected an HTTPS Gumroad product URL')
    kept = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
            if key.lower() not in ('utm_source', 'utm_medium', 'utm_campaign')]
    kept += [('utm_source', source), ('utm_medium', medium or ('website' if source == 'site' else 'social')), ('utm_campaign', campaign)]
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(kept), parsed.fragment))
