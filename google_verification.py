"""Public Search Console verification tags; never accepts account credentials."""
import html
import re
import secret_guard
import gumroad_autolist as auto

KEY = 'google_site_verification'
BING_KEY = 'bing_site_verification'
BING_RX = r'[A-Fa-f0-9]{32}'


def set_code(code, db_path=None):
    code = str(code).strip()
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,256}', code) or secret_guard.scan_text(code):
        raise ValueError('HTML tag content code matrame ivvandi; login details vaddu')
    auto.put(KEY, code, db_path)
    return code


def meta(db_path=None):
    code = auto.get(KEY, '', db_path)
    if not isinstance(code, str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,256}', code):
        return ''
    return '<meta name="google-site-verification" content="' + html.escape(code, quote=True) + '">'


def set_bing(code, db_path=None):
    """CUB-2: Bing Webmaster Tools 'HTML Meta Tag' (msvalidate.01) content: 32 hex characters, public, not a secret."""
    code = str(code).strip().strip('"\'')
    if not re.fullmatch(BING_RX, code) or secret_guard.scan_text(code):
        raise ValueError('Bing msvalidate.01 content code (32 letters/numbers) matrame ivvandi')
    auto.put(BING_KEY, code.upper(), db_path)
    return code.upper()


def bing_meta(db_path=None):
    code = auto.get(BING_KEY, '', db_path)
    if not isinstance(code, str) or not re.fullmatch(BING_RX, code):
        return ''
    return '<meta name="msvalidate.01" content="' + html.escape(code, quote=True) + '">'


def metas(db_path=None):
    """Every verification meta tag the owner gave (Google + Bing), for the home page head."""
    return meta(db_path) + bing_meta(db_path)


def guide(db_path=None):
    import selltest_site
    base = selltest_site.base_url(db_path)
    return ('Google Search Console → Add property → URL prefix → ' + base + '/ → Continue.\n'
            'Other verification methods → HTML tag → content="..." lo code copy cheyandi.\n'
            '/google CODE Telegram lo pampandi; robot home page head lo tag pedutundi.\n'
            'GitHub → Actions → publish-content green ayyaka Search Console → Verify nokkandi.\n'
            'Sitemaps → Add a new sitemap → sitemap.xml → Submit.\n'
            'Tag ni remove cheyakandi; Google tarvata malli check chestundi.\n'
            'Next: /google CODE')
