"""Public Search Console verification tags; never accepts account credentials."""
import html
import re
import secret_guard
import gumroad_autolist as auto

KEY = 'google_site_verification'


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
