"""Owner-only Search Console setup without Google account access."""
import os
import re
import google_verification
from tg_menu import owner_reply

COMMANDS = [{'cmd': '/google', 'words': ['google'], 'category': 'Sell',
             'help_en': 'Search Console guide or public verification code',
             'help_te': 'Google Search Console setup kosam /google guide pampandi.'}]


@owner_reply
def handle(text, ctx):
    match = re.fullmatch(r'/?google(?:@\w+)?(?:\s+(.+))?', str(text).strip(), re.I)
    if not match:
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not owner or str(ctx.get('chat_id')) != owner:
        return None
    code = (match[1] or 'guide').strip()
    db = ctx.get('db_path')
    if code.lower() in ('guide', 'status'):
        return {'text': google_verification.guide(db)}
    if re.fullmatch(r'(?:file\s+)?google[a-zA-Z0-9]{8,64}\.html', code):
        import site_seo
        site_seo.set_google_file(code.split()[-1], db)
        if site_seo.auto_on(db):
            site_seo.request(db, ctx.get('now'))
            return {'text': 'Google HTML file save chesanu; Site publish adigesanu ✅\n'
                            'Pages publish ayyaka (sumaru 1 ganta) Search Console lo Verify nokkandi.\nNext: /site status'}
        return {'text': 'Google HTML file save chesanu.\n' + site_seo.tag_saved_note('Google', db, ctx.get('now'))}
    try:
        google_verification.set_code(code, db)
    except ValueError:
        return {'text': 'Search Console HTML tag content code matrame pampandi.\nNext: /google guide'}
    import listed_site
    try:
        listed_site.prepare(db, ctx.get('products_dir'))
    except (OSError, ValueError):
        return {'text': 'Code save chesanu; Site refresh next run retry chestondi.\nNext: /google guide'}
    import site_seo
    return {'text': 'Google tag Site Draft (Pages) lo pettanu.\n' + site_seo.tag_saved_note('Google', db, ctx.get('now'))}
