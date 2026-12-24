"""U4-D: everything a new YouTube channel and Instagram profile needs, once: names, two pictures, descriptions, links, playlists, first comment."""
import tempfile
from pathlib import Path

import gumroad_autolist as auto

SENT = 'social_kit_sent'
NAMES = [('Chilli Gavva Planners', 'the same name as the Telegram channel'), ('Chilli Gavva Sheets', 'when the spreadsheets come first'),
         ('Plan With Chilli Gavva', 'sounds like a person who shows things'), ('Chilli Gavva Paper Desk', 'when the printable pages come first'),
         ('One Page by Chilli Gavva', 'fits the short videos: one page, one idea')]
ABOUT = ('Small planners, budget sheets and lists, shown in short videos.\n\n'
         'What you see here:\n- pages being filled in, line by line\n- sheets that add up by themselves\n- three small steps for bills, study weeks, job search and habits\n\n'
         'The entries in the videos are made up. Nothing here is financial, tax or legal advice.\n')
BIO = 'Planners, budget sheets and lists\nOne page, one idea, a few seconds\nFree pages: link below'
BIO_NO_SITE = 'Planners, budget sheets and lists\nOne page, one idea, a few seconds'
PLAYLISTS = [('Fill one page with me', 'Printable pages being filled in, one small idea per video.', ('page', 'before')),
             ('Sheets that add up', 'Type a line and watch the total follow.', ('sheet',)),
             ('Three small steps', 'Bills, study, job search and habits in three steps.', ('tips',))]
COMMENT = 'Which page should we fill in next: budget, study week or habits? The free pages are linked on our profile.'
COMMENT_NO_SITE = 'Which page should we fill in next: budget, study week or habits?'


def links(db_path=None):
    """[(name, address)] for the profile; only places that really answer."""
    import public_channel
    import selltest_site
    import social_week
    out = []
    if social_week.site_live(db_path):
        base = selltest_site.base_url(db_path).rstrip('/')
        out.append(('Free pages and tools', base + '/?utm_source=video&utm_medium=social&utm_campaign=profile'))
    channel = public_channel.link(db_path)
    if channel:
        out.append(('Telegram channel', channel))
    return out


def texts(db_path=None):
    """[(what it is, text to copy)]; each one becomes its own message."""
    import social_week
    site, found = social_week.site_live(db_path), links(db_path)
    out = [('YouTube description', ABOUT + ('\nFree pages to print: ' + found[0][1] if site else '')),
           ('Instagram bio', BIO if site else BIO_NO_SITE)]
    out += [('Link: ' + name, url) for name, url in found]
    out += [('Playlist ' + str(n), name + '\n' + about) for n, (name, about, _kinds) in enumerate(PLAYLISTS, 1)]
    out.append(('Modati pinned comment', COMMENT if site else COMMENT_NO_SITE))
    return [(name, text.strip()) for name, text in out]


def send(ctx, again=False):
    """Two picture files, the five names and every text in its own message. Sent once; '/week kit again' repeats it."""
    import social_art
    db = ctx.get('db_path')
    if auto.get(SENT, None, db) and not again:
        return 'Channel kit already pampanu; paina chat lo undi.\nNext: /week kit again (malli kavali ante)'
    with tempfile.TemporaryDirectory() as folder:
        top, mark = Path(folder) / 'youtube-banner-2560x1440.png', Path(folder) / 'profile-picture-800x800.png'
        social_art.banner(top)
        social_art.round_picture(mark)
        ok = [ctx['send_document'](str(top), 'YouTube banner. Studio → Customization → Profile → Banner image.'),
              ctx['send_document'](str(mark), 'Profile picture: YouTube, Instagram, Facebook annitiki ide.')]
    ok.append(ctx['send_text']('Peru ideas (5):\n' + '\n'.join(f'{n}. {name} – {why}' for n, (name, why) in enumerate(NAMES, 1))
                               + '\nPeru free ga undo ledo check cheyaledu.'))
    for name, text in texts(db):
        ok += [ctx['send_text'](name + ' ↓'), ctx['send_text'](text)]
    if not all(o is not False for o in ok):
        return 'Kit lo konni messages velladam kudaraledu.\nNext: /week kit again'
    auto.put(SENT, auto.local_day(ctx.get('now')), db)
    return 'Channel kit paina undi ✅: 2 pictures, 5 perlu, description, links, 3 playlists, comment.\nPictures ni file laga save cheyandi.\nNext: /week videos'
