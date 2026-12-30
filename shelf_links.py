"""Y6: the page of a product that is not for sale any more.

Pins, posts and other people's links lead to our own page /listed-<number>/. When a product rests or leaves, the site builder takes that page away and every old
link ended at "not found". This writes a small true page in its place: not for sale now, and the nearest packs that are. It asks search engines not to keep it.
"""
import html
from pathlib import Path
import re

import gumroad_autolist as auto


def gone(db_path=None, models=()):
    """{number: old title} of products that had a public page and are off now; a broken or held one keeps its silence."""
    shown = {int(m['pack_id']) for m in models if m.get('pack_id') is not None}
    return {aid: str(row.get('title') or '') for aid, row in auto.records(db_path).items() if row['state'] == 'disabled' and row.get('url') and aid not in shown}


def nearest(title, models, limit=3):
    import listing_truth
    words = listing_truth._tokens(title)
    return sorted((m for m in models if m.get('url')), key=lambda m: (-len(words & listing_truth._tokens(m['title'])), m['pack_id']))[:limit]


def page(aid, title, models, base, db_path=None):
    import public_catalog
    e = lambda value: html.escape(str(value), quote=True)
    rows = ''.join(f'<li><a href="{e(m["url"])}">{e(m["title"])}</a></li>' for m in nearest(title, models))
    body = (f'<p>These packs are available today:</p><ul>{rows}</ul>' if rows else '') + f'<p><a class="button" href="{e(base)}/">See all packs</a></p>'
    return public_catalog.page('This pack is not for sale right now', 'This pack is not for sale right now. See the packs that are available today.',
                               f'{base}/listed-{aid}/', body, extra='<meta name="robots" content="noindex,follow">', base=base, db_path=db_path)


def build(site, models, base, db_path=None):
    """Last step of the site builder. Returns the page folders written; a page of a product that is for sale is never touched."""
    site, done = Path(site), []
    for aid, title in sorted(gone(db_path, models).items()):
        folder = site / f'listed-{aid}'
        if folder.exists() or folder.is_symlink() or not re.fullmatch(r'listed-\d+', folder.name):
            continue
        folder.mkdir()
        (folder / 'index.html').write_text(page(aid, title, models, base, db_path), encoding='utf-8')
        done.append(folder.name)
    return done
