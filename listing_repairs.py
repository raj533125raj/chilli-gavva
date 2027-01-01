"""Durable, at-most-three-product maintenance through the guarded Gumroad client."""
import contextvars
import datetime as dt
import hashlib
import html
import json
import re
from pathlib import Path
import sqlite3

import guardrails
import gumroad_autolist as auto
from gumroad_api import APIError
import listing_audit as audit

RENDERED = contextvars.ContextVar("shop_report_rows", default=None)


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS listing_repairs '
                 '(key TEXT PRIMARY KEY, product_id TEXT, day TEXT, state TEXT, expected TEXT)')
    if 'reported' not in {row[1] for row in conn.execute('PRAGMA table_info(listing_repairs)')}:
        conn.execute('ALTER TABLE listing_repairs ADD COLUMN reported INTEGER NOT NULL DEFAULT 0')
    return conn


def used_products(conn, day):
    used = set()
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='listing_repairs'").fetchone():
        used.update(r[0] for r in conn.execute("SELECT product_id FROM listing_repairs WHERE day=? AND state!='refused'", (day,)))
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='listing_retitles'").fetchone():
        used.update(r[0] for r in conn.execute('SELECT product_id FROM listing_retitles WHERE day=?', (day,)))
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='design_reviews'").fetchone():   # B12-A: /pics uploads
        used.update(str(r[0]) for r in conn.execute('SELECT product_id FROM design_reviews WHERE applied_day=?', (day,)))
    return used


def allowed(db_path):
    return auto.enabled(db_path) and guardrails.automation_allowed(db_path)


def sample_url(aid, db_path):
    row = auto.one('SELECT url FROM sell_test_sample_links WHERE approval_id=?', (aid,), db_path)
    from gumroad_api import https_url
    return row[0] if row and https_url(row[0]) else ''


def image_paths(pack):
    """Use the checked kit's actual cover and previews; never fabricate preview pages."""
    from PIL import Image
    folder = Path(pack)
    paths = [folder/'cover.png'] + [next((folder/name for name in (f'preview-{i}.png',f'preview_{i}.png') if (folder/name).is_file()), folder/f'preview-{i}.png') for i in range(1,4)]
    for p in paths:
        if p.is_symlink() or not p.is_file():
            raise ValueError('Real preview image missing')
        with Image.open(p) as image:
            image.verify()
    return paths


def repair_plan(product, pack, db_path, client=None, catalog=None):
    checks = audit.audit_product(product, pack.pack)['checks']
    fields, images = {}, []
    if not checks['title']:
        fields['name'] = pack.name
    description = str(product.get('description') or '')
    if any(not checks[key] for key in audit.SECTIONS):
        description += '\n' + pack.description
    if not checks['sample']:
        link = sample_url(pack.aid, db_path)
        if link:
            description += '<p><a href="' + html.escape(link, quote=True) + '">Free sample</a></p>'
    if description != str(product.get('description') or ''):
        fields['description'] = description
    if not checks['tags']:
        fields['tags'] = audit.clean_tags(list(product.get('tags') or []) + list(pack.tags))
    if not checks['cover'] or not checks['previews']:
        paths = image_paths(pack.pack)
        count = len(audit.image_urls(product))
        images = paths if not count else paths[1:1 + max(0, 4-count)]
    thumb = None
    if not checks['thumbnail']:
        # Derive the thumbnail from the verified real cover; keep it outside buyer files.
        thumb = Path(pack.pack)/'cover.png'
    summary = ' '.join(str(getattr(pack, 'summary', '') or '').split())[:200]
    if summary_gap(product):   # S1-D: the sentence only this pack can have, else the build's own
        import listing_truth
        summary = true_summary(pack.pack) or ('' if listing_truth.shared_line(summary) else summary)
    if summary and summary_gap(product):   # B12-I: the short summary under the title (official API field)
        fields['custom_summary'] = summary
    if client is not None and catalog is not None:
        import listing_discovery
        try:
            fields.update(listing_discovery.fields(product, pack, client, rows=catalog))
        except (APIError, AttributeError, TypeError, ValueError):
            pass  # Catalog outage leaves the category gap for the next guarded run.
    return fields, images, thumb


def extra_plan(product, folder, role, db_path=None, products_dir=None, live=(), catalog=None):
    """S1-B-2: what a live free sample or bundle page misses and its own real files can give: pictures, and a sample
    name that was cut in the middle of a word. Of its text only a bundle's item names change (to the current live
    titles). Same return as repair_plan."""
    row = audit.audit_live(product, db_path, products_dir)
    fields, images, thumb = {}, [], None
    count = len(audit.image_urls(product))
    if role == 'sample':
        found = [Path(folder) / n for n in ('cover.png', 'preview-1.png', 'preview-2.png', 'preview-3.png')]
        if 'title' in row['missing'] and row['title_evidence'] == 'checked':
            name = sample_name(folder)
            if name and name != product.get('name'):
                fields['name'] = name
    else:
        import gumroad_bundles
        aid = _aid(folder)
        members = next((r['members'] for r in gumroad_bundles.rows(db_path) if r['aid'] == aid), [])
        products = Path(folder).parent.parent
        covers = [p for m in members for p in sorted((products / 'upload').glob(f'{int(m)}-*/cover.png'))]
        found = [Path(folder) / 'cover.png'] + covers[:3]
        items = bundle_item_fix(product.get('description'), live)
        if items:
            fields['description'] = items
        if any(key in audit.SECTIONS for key in row['missing']):
            gumroad_bundles.queue_text(aid, db_path)     # its text is rewritten by the guarded bundle repair
    if catalog and not product.get('taxonomy_id'):
        fields.update(extra_category(product, folder, role, catalog))
    if 'tags' in row['missing']:                 # Y6-B: nobody repaired the search words of a bundle or a free sample
        tags = extra_tags(product, folder, role)
        if tags:
            fields['tags'] = tags
    if ('previews' in row['missing'] or 'cover' in row['missing']) and all(_real_image(p) for p in found):
        images = found[count:4]
    if 'thumbnail' in row['missing'] and _real_image(found[0]):
        thumb = found[0]
    return fields, images, thumb


def extra_tags(product, folder, role):
    """Search words for a bundle (from its files) or a free sample (from the full pack it previews); [] when nothing honest is found."""
    import file_facts
    import listing_truth
    import zipfile
    try:
        facts = listing_truth._paid_pack_facts(folder) if role == 'sample' else file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        facts = None
    good = audit.clean_tags(product.get('tags'))
    tags = audit.clean_tags(file_facts.honest_tags(facts, good)) if facts else good
    return tags if tags and tags != product.get('tags') else []


def extra_category(product, folder, role, catalog):
    """The official category of a bundle, or of the full pack a free sample previews; {} when none fits."""
    from types import SimpleNamespace
    import listing_discovery
    folder = Path(folder)
    if role == 'sample':
        found = sorted((folder.parent.parent / 'upload').glob(f"{folder.name.split('-', 1)[0]}-*"))
        if len(found) != 1:
            return {}
        folder = found[0]
    try:
        profile = json.loads((folder / auto.listing_builder.PROFILE).read_text())
    except (OSError, ValueError):
        profile = {}
    subject = SimpleNamespace(pack=folder, taxonomy_id=profile.get('taxonomy_id', '') if isinstance(profile, dict) else '')
    try:
        return listing_discovery.category_fields(product, subject, catalog)
    except (APIError, AttributeError, TypeError, ValueError, KeyError, OSError):
        return {}


def promised_pictures(product, folder, db_path=None):
    """Y6-B: the pack's own cover and previews again, only while its ZIP is still the very file they were made for (the digest kept at the upload)."""
    import file_upgrade
    archive, count = Path(folder) / file_upgrade.FILE_NAME, len(audit.image_urls(product))
    aid = _aid(folder)
    if aid is None or count >= 4 or not archive.is_file() or auto.get(f'upload_digest_{aid}', '', db_path) != file_upgrade.digest(archive):
        return []
    try:
        return image_paths(folder)[count:4]
    except (OSError, ValueError, SyntaxError):
        return []


def sample_name(folder):
    """The sample's own name in whole words, from the full pack it previews ('' when unreadable or not true)."""
    import free_sample
    try:
        paid = str(json.loads((Path(folder) / 'sample.json').read_text()).get('full_pack_title') or '')
    except (OSError, ValueError, AttributeError):
        return ''
    name = free_sample.sample_title(paid) if paid else ''
    return name if name and audit._names_the_files(name, folder, 'sample') else ''


def _real_image(path):
    from PIL import Image
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        return False
    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except (OSError, ValueError, SyntaxError):
        return False


def files_polish(product, folder, db_path=None, catalog=None):
    """P2-H-1: tags / category / summary / thumbnail / sample link for a live product whose full listing build is not
    possible: only what the real files back. Returns (fields, images, thumbnail path) like repair_plan; images are
    never made up here (no previews without the real build)."""
    import file_facts
    import listing_truth
    import zipfile
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return {}, [], None
    checks = audit.audit_product(product, folder)['checks']
    fields, thumb = {}, None
    unbacked = [t for t in product.get('tags') or [] if not file_facts.tag_backed(t, facts)]   # Q2-E-1
    if not checks['tags'] or len(product.get('tags') or []) < TAGS_MIN or unbacked:
        # Q2-B-1: 5-10 honest tags from the files (topic, formats, buyer, real tab names), old ones kept if backed
        tags = file_facts.honest_tags(facts, product.get('tags') or [])
        if tags and tags != product.get('tags') and (len(tags) > len(product.get('tags') or []) or not checks['tags']
                                                      or unbacked):
            fields['tags'] = tags
    if summary_gap(product):
        first = re.match(r'(.+?[.!?])(?:\s|$)', ' '.join(file_facts.description(facts).split()))
        if first:
            fields['custom_summary'] = first.group(1)[:200]
    if not checks['thumbnail'] and _real_image(Path(folder) / 'cover.png'):
        thumb = Path(folder) / 'cover.png'
    if not checks['sample']:
        link = sample_url(_aid(folder), db_path)
        if link:
            fields['description'] = str(product.get('description') or '') + \
                '<p><a href="' + html.escape(link, quote=True) + '">Free sample</a></p>'
    if catalog is not None:
        from types import SimpleNamespace
        import listing_discovery
        try:
            profile = json.loads((Path(folder) / auto.listing_builder.PROFILE).read_text())
        except (OSError, ValueError, AttributeError):
            profile = {}
        subject = SimpleNamespace(pack=Path(folder), taxonomy_id=(profile if isinstance(profile, dict) else {})
                                  .get('taxonomy_id', ''))
        try:   # Q2-E-1: missing OR wrong (no word in common with the pack's product name) -> the official fit
            wrong = listing_discovery.wrong_category(product, subject, catalog)
            found = listing_discovery.category_fields(product, subject, catalog) if wrong else None
        except (APIError, AttributeError, TypeError, ValueError, KeyError):
            found = None
        fields.update(found or {})
        if found == {} and (not product.get('category') or wrong):   # no official category fits: the owner picks it, once
            owner_store_item(product, folder, 'category', 'Gumroad → Products → ' + str(product.get('name') or '')[:50]
                             + ' → Edit → Product → Category lo saripoye okati select cheyandi → Save', db_path)
    return fields, promised_pictures(product, folder, db_path), thumb


STORE_TODO_KEY = 'store_todo'
TAGS_MIN = 5     # Q2-B-1: fewer honest tags than this -> the files give more


def more_tags(product, folder):
    """{'tags': [...]} when the real files back more search words than the live page has (the shop takes ten), else {}."""
    import file_facts
    import zipfile
    have = [t for t in product.get('tags') or [] if isinstance(t, str)]
    try:
        tags = file_facts.honest_tags(file_facts.read(folder), have)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return {}
    return {'tags': tags} if len(tags) > len(have) else {}


def true_summary(folder, limit=200):
    """Q2-B-1: the first sentence of the robot's own description from the real files, if it passes the claim gate."""
    import claim_check
    import file_facts
    import zipfile
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return ''
    first = re.match(r'(.+?[.!?])(?:\s|$)', ' '.join(file_facts.description(facts).split()))
    if not first or len(first.group(1)) > limit:
        return ''
    kept, removed = claim_check.check(first.group(1), facts)
    return '' if removed else kept


def close_store_items(aid, db_path=None, now=None):
    """Q2-F-1: the owner did this pack's Gumroad page parts: exactly THESE parts are done (a part found later is
    a new /todo row). Returns how many parts were closed."""
    items = auto.get(STORE_TODO_KEY, [], db_path) or []
    n = 0
    for item in items:
        if item.get('aid') == int(aid) and not item.get('done'):
            item['done'] = auto.local_day(now)
            n += 1
    if n:
        auto.put(STORE_TODO_KEY, items, db_path)
    return n


def summary_gap(product):
    """True only when the API shows the summary field and it is empty, broken, or the template line many products
    shared (S1-D: 18 live products had one of two lines): then the robot can write AND confirm it."""
    import listing_lint
    import listing_truth
    if 'custom_summary' not in product:
        return False
    summary = str(product.get('custom_summary') or '').strip()
    return not summary or listing_truth.shared_line(summary) or bool(listing_lint.garble_issues(summary))


def remaining(product, fields, folder, live=()):
    """The truth reasons this product would still have after `fields` are written."""
    import file_facts
    import listing_truth
    facts = file_facts.read(folder)
    facts['delivered'] = file_facts.delivered(product)
    peers = [p for p in live if str(p.get('id')) != str(product.get('id'))]
    return listing_truth.check(str(fields.get('name') or product.get('name') or ''),
                               str(fields.get('description') or product.get('description') or ''), facts, peers, facts['delivered'])


def _rules():
    """The fingerprint of the rules themselves: a kept verdict never outlives a change of one of them."""
    root, found = Path(__file__).resolve().parent, hashlib.sha256()
    for path in sorted([*root.glob('listing_*.py'), *root.glob('title_*.py'), *root.glob('gumroad_[brs]*.py'), root / 'claim_check.py', root / 'file_facts.py']):
        found.update(path.read_bytes())
    return found.hexdigest()


def _seen(product, folder, rules):
    """One number for a page, its file and the rules it was judged by."""
    file = Path(folder) / 'product.zip' if folder is not None else None
    inside = hashlib.sha256(file.read_bytes()).hexdigest() if file is not None and file.is_file() else ''
    return hashlib.sha256(json.dumps([product, str(folder and Path(folder).name), inside, rules], sort_keys=True, default=str).encode()).hexdigest()


def promise_first(details, folder_of, db_path=None):
    """S1-D: pages that promise what the files or the shop do not give are repaired before any other page."""
    import file_facts
    import listing_truth
    import zipfile

    def weight(reason):   # a service nobody gives, then a file / count that is not in the ZIP, then a big word
        if 'not in store policy' in reason or reason.startswith(listing_truth.UNREADABLE):
            return 3
        if reason.startswith(('claim: format not in files', 'claim: count not in files', 'claim: bonus not in files')):
            return 0 if 'image file' in reason else 2
        return 1 if reason.startswith('promise:') else 0

    def broken(product):
        folder = folder_of(product)
        if folder is None:
            return 0
        try:
            reasons = listing_truth.check(str(product.get('name') or ''), str(product.get('description') or ''),
                                          file_facts.read(folder))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            return 0
        total = sum(map(weight, reasons))
        return total if total >= 3 else 0      # one small slip waits its turn in the store-page order
    # Y6-H-1: a page is judged again only when it, its file or a rule changed (the robot looks 8 times a day at every page).
    kept, rules, now_kept = auto.get('promise_weights', {}, db_path) if db_path else {}, _rules(), {}
    for product in details:
        pid = str(product.get('id'))
        key = _seen(product, folder_of(product), rules)
        now_kept[pid] = [key, kept[pid][1] if (kept.get(pid) or [''])[0] == key else broken(product)]
    if db_path and now_kept != kept:
        auto.put('promise_weights', now_kept, db_path)
    return sorted(details, key=lambda p: -now_kept[str(p.get('id'))][1])      # stable: equal pages keep the store-page order


def owner_store_item(product, folder, what, click, db_path=None, now=None):
    """B12-I: one /todo item with the exact Gumroad clicks for a page part the official API cannot set or confirm.
    Saved once per (product, what); never repeated after the owner marks it done."""
    try:
        aid = int(Path(folder).name.split('-', 1)[0])
    except (TypeError, ValueError):
        return False
    items = auto.get(STORE_TODO_KEY, [], db_path) or []
    if any(i.get('aid') == aid and i.get('what') == what for i in items):
        return False
    items.append({'aid': aid, 'product_id': str(product.get('id') or ''), 'what': what,
                  'name': str(product.get('name') or '')[:60], 'click': click[:300], 'day': auto.local_day(now)})
    auto.put(STORE_TODO_KEY, items, db_path)
    return True


def _html(text):
    return '\n'.join('<p>' + html.escape(block).replace('\n', '<br>') + '</p>'
                     for block in str(text).split('\n\n') if block.strip())


BUNDLE_LINE = re.compile(r'(\d+\.\s+)(.+?)(\s+-\s+single pack page:\s*)(https?://[^\s<"\']+)')


def bundle_item_fix(description, live=()):
    """P2-A-2: a bundle page keeps its item list and links; each item name becomes the CURRENT live title of
    the single page it links to. '' when nothing changes (no items, or every name is already current)."""
    by_url = {}
    for other in live:
        for key in ('short_url', 'url'):
            if other.get(key) and other.get('name'):
                by_url[str(other[key])] = html.escape(str(other['name']), quote=False)
    text = str(description or '')
    fixed = BUNDLE_LINE.sub(lambda m: m.group(1) + by_url.get(m.group(4), m.group(2)) + m.group(3) + m.group(4), text)
    return fixed if fixed != text else ''


def truth_plan(product, folder, live=()):
    """CTE-1: when the live text fails TB/TC/TD/TF (garbled, a claim the files do not back, a wrong or
    duplicate title, a page about another topic), rebuild title + description from the real files.
    Returns (fields, reasons); ({}, []) when the live listing already tells the truth or facts are unreadable."""
    fields, reasons, _note = truth_plan_full(product, folder, live)
    return fields, reasons


def truth_plan_full(product, folder, live=()):
    """truth_plan + the owner note: {'suggest': title} when the title is wrong but no true title the robot may
    write fits (taken by another listing, or a word the robot never writes itself); None otherwise."""
    import file_facts
    import listing_truth
    import zipfile
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return {}, [], None
    peers = [p for p in live if str(p.get('id')) != str(product.get('id'))]
    old_name = str(product.get('name') or '')
    old_description = str(product.get('description') or '')
    facts['delivered'] = file_facts.delivered(product)   # CTI-1: what the buyer really downloads
    reasons = listing_truth.check(old_name, old_description, facts, peers, facts['delivered'])
    taken = [p.get('name', '') for p in peers]
    aid = _aid(folder)
    if not reasons:
        import title_options   # P2-B-1: a true title over 60 characters -> the best gated short option
        # Q2-B-1: also a title with padding or a word the files do not back ('Rent Utilities Kit'). Never for a
        # title whose only problem is a safety word (an owner's own 'Income' title stays the owner's).
        junk = [r for r in title_options.reasons(old_name, facts, taken)
                if r.startswith(('padding word', 'word not in the files'))]
        why = (f'title longer than {title_options.MAX_CHARS} characters' if len(old_name) > title_options.MAX_CHARS
               else 'title ' + junk[0] if junk else '')
        short = title_options.best(aid, facts, taken) if aid is not None and why else ''
        return ({'name': short}, [why], None) if short and short != old_name else ({}, [], None)
    fields, note = {}, None
    import title_options
    junk = [r for r in title_options.reasons(old_name, facts, taken)
            if r.startswith(('padding word', 'word not in the files'))]   # Q2-B-1
    if (listing_truth.wrong_words(old_name, facts) or any('title' in r for r in reasons)
            or listing_truth.topic_mismatch(old_name, facts) or junk):
        # P2-B-1: the cowork short title that sells first, else the robot's true title
        title = (title_options.best(aid, facts, taken) if aid is not None else '') or \
            listing_truth.true_title(facts, taken)
        if title and title != old_name:
            fields['name'] = title
        elif not title:   # P2-A-2: the owner gets one /todo item with a suggestion instead of a stuck queue
            fit = [t for t in listing_truth.candidates(facts) if len(t) <= listing_truth.TITLE_MAX
                   and not listing_truth.wrong_words(t, facts) and not listing_truth.title_shape(t)]
            note = {'suggest': fit[0] if fit else ''}
    stale_items = bundle_item_fix(old_description, live)
    if stale_items and all(r.startswith('bundle item is not a live title') for r in reasons):
        fields['description'] = stale_items   # P2-A-2: only the item names change; list + links stay
        return fields, reasons, note
    text = file_facts.description(facts)
    sample = [a for a in re.findall(r'<a\s[^>]*>[^<]*</a>', old_description) if 'sample' in a.lower()]
    description = _html(text) + ''.join('\n<p>' + a + '</p>' for a in sample[:1])
    import listing_crosssell   # Q2-D-1: the one 'Goes well with' line stays at the end
    items = [m.group(0) for m in BUNDLE_LINE.finditer(stale_items or old_description)]
    if items:   # a bundle page keeps its numbered list of single-pack links
        description += '\n<p>' + '<br>'.join(items) + '</p>'
    kept = listing_crosssell.LINE_RX.search(old_description)
    if kept:
        description += '\n' + kept.group(0).strip()
    if description != old_description:
        fields['description'] = description
    return fields, reasons, note


def after_rename(aid, product, title, actual, db_path=None, now=None):
    """P2-E-1: a confirmed title change by this repair is told to the rest of the robot exactly like a tournament
    retitle (gumroad_retitle.run): the title ledger listing_retitles (bundle text reads live titles from it), the
    listing record, and every bundle that holds the pack gets its description queued for the guarded repair.
    The ledger row is marked reported: the evening card already says 'N listings sari chesanu'."""
    import gumroad_retitle
    if aid is None:
        return []
    url = str(actual.get('short_url') or actual.get('url') or '')
    with gumroad_retitle.connect(db_path) as conn:
        conn.execute('INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,state,reported) '
                     "VALUES(?,?,?,?,?,?,?,'done',1) ON CONFLICT(product_id) DO UPDATE SET aid=excluded.aid, "
                     'day=excluded.day, old_title=excluded.old_title, new_title=excluded.new_title, '
                     "description=excluded.description, url=excluded.url, state='done', reported=1",
                     (str(product.get('id')), int(aid), auto.local_day(now), str(product.get('name') or ''), title,
                      str(actual.get('description') or ''), url))
    with auto.connect(db_path) as conn:
        conn.execute('UPDATE gumroad_attempts SET title=? WHERE aid=?', (title, int(aid)))
    try:
        import gumroad_bundles
        return gumroad_bundles.queue_member_change(int(aid), db_path, now)
    except (ImportError, OSError, ValueError, sqlite3.Error):
        return []


def unique_name(product, folder, first, live, client, db_path, exclude_aid):
    """P2-A-2: the first true title the guarded write accepts (first, then the next true candidates); '' when
    every one is too close to another live title. A catalog read error still stops (fails closed)."""
    import file_facts
    import gumroad_retitle
    import listing_truth
    taken = [p.get('name', '') for p in live if str(p.get('id')) != str(product.get('id'))]
    try:
        import title_options
        facts = file_facts.read(folder)
        others = title_options.gated(exclude_aid, facts, taken) + listing_truth.true_titles(facts, taken)
    except (OSError, ValueError, KeyError):
        others = []
    for title in dict.fromkeys([first] + others):
        try:
            gumroad_retitle.require_unique(title, client, db_path, exclude_product=product['id'],
                                           exclude_aid=exclude_aid)
            return title
        except APIError as exc:
            if not str(exc).startswith('Title vere live listing'):
                raise
    return ''


def title_todo(product, folder, note, db_path=None, now=None):
    """One /todo item: the title is wrong and the robot cannot write a true one itself."""
    suggest = (note or {}).get('suggest') or ''
    click = ('Gumroad → Products → ' + str(product.get('name') or '')[:50] + ' → Edit → Name lo ' +
             (f'"{suggest}" laanti nijamaina peru' if suggest else 'files ki saripoye peru') + ' pettandi → Save')
    return owner_store_item(product, folder, 'title', click, db_path, now)


def save_fix(product, fields, reasons, db_path=None, now=None):
    """CTE-2: before/after text of a confirmed truth repair, kept in the private DB only."""
    import listing_truth
    with connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS listing_truth_fixes(id INTEGER PRIMARY KEY, product_id TEXT, day TEXT, '
                     'old_title TEXT, new_title TEXT, old_text TEXT, new_text TEXT, reasons TEXT, reported INTEGER DEFAULT 0)')
        conn.execute('INSERT INTO listing_truth_fixes(product_id,day,old_title,new_title,old_text,new_text,reasons) '
                     'VALUES(?,?,?,?,?,?,?)',
                     (str(product.get('id')), auto.local_day(now), str(product.get('name') or ''),
                      str(fields.get('name') or product.get('name') or ''),
                      listing_truth._plain(product.get('description'))[:4000],
                      listing_truth._plain(fields.get('description') or product.get('description'))[:4000],
                      json.dumps(reasons[:10])))


def already_ours(product, db_path=None):
    """True while the live title and text are still exactly what the robot's last truth fix wrote: a reason that
    remains then (e.g. two packs with the same files) cannot be fixed from the files, so never rewrite in a loop."""
    import listing_truth
    row = auto.one('SELECT new_title,new_text FROM listing_truth_fixes WHERE product_id=? ORDER BY id DESC LIMIT 1', (str(product.get('id')),), db_path)
    return bool(row) and row[0] == str(product.get('name') or '') and \
        row[1] == listing_truth._plain(product.get('description'))[:4000]


def last_fixes(db_path=None, limit=5):
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return []
    with connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='listing_truth_fixes'").fetchone():
            return []
        rows = conn.execute('SELECT product_id,day,old_title,new_title,old_text,new_text,reasons FROM listing_truth_fixes '
                            'ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
    keys = ('product_id', 'day', 'old_title', 'new_title', 'old_text', 'new_text', 'reasons')
    return [dict(zip(keys, row), reasons=json.loads(row[6] or '[]')) for row in rows]


TRUTH_PROGRESS_KEY = 'truth_progress'


def store_page_first(details, db_path=None):
    """W6-B-1: products the public store page shows come first, then the ones only a direct link reaches
    (from the once-a-day public check; no check yet = the API order). Stable inside each group."""
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    if 'api' not in saved:
        return list(details)
    hidden = {str(h.get('id')) for h in saved.get('hidden') or []}
    return sorted(details, key=lambda product: str(product.get('id')) in hidden)


def buyer_first(details, db_path=None):
    """V6-F-2: products a buyer stumbled over in the daily walk (live_check) come before every other repair."""
    try:
        import live_check
        wanted = set(live_check.wanted(db_path))
    except Exception:
        return list(details)
    return sorted(details, key=lambda product: str(product.get('id')) not in wanted)


def _aid(folder):
    try:
        return int(Path(folder).name.split('-', 1)[0])
    except (TypeError, ValueError):
        return None


def _title_reason(reason):
    return 'title' in reason or reason.startswith('buyer word')


def open_title_items(db_path=None):
    """Pack ids with a /todo 'title' item (the robot could not write a true, unique title itself)."""
    return {i.get('aid') for i in auto.get(STORE_TODO_KEY, [], db_path) or [] if i.get('what') == 'title'}


def close_title_item(aid, db_path=None):
    items = auto.get(STORE_TODO_KEY, [], db_path) or []
    keep = [i for i in items if not (i.get('aid') == aid and i.get('what') == 'title')]
    if len(keep) != len(items):
        auto.put(STORE_TODO_KEY, keep, db_path)
        return True
    return False


def save_truth_progress(details, db_path=None, products_dir=None, now=None):
    """B12-E / W6-B-2: how many live listings tell the truth about their files today: 'N/<all live listings>'.
    A listing whose files are not on this robot (or cannot be read) cannot be judged: it counts as NOT passing
    and is listed in /fixes with that reason."""
    total, left, unknown = 0, [], 0
    titles_open = open_title_items(db_path)
    for product in details:
        if product.get('published') not in (True, 'true') or product.get('deleted'):
            continue
        total += 1
        name = str(product.get('name') or '')[:80]
        folder, role, _members = audit.live_folder(product, db_path, auto.selltest.products_root(products_dir))
        if folder is not None and role != 'pack':   # S1-B-2: a sample / bundle is judged by its own rule
            if bundle_item_fix(product.get('description'), details):
                left.append({'id': str(product.get('id')), 'name': name, 'reason': 'bundle item is not a live title'})
            elif not audit._names_the_files(product.get('name'), folder, role):
                left.append({'id': str(product.get('id')), 'name': name, 'reason': 'title does not match its files'})
            continue
        if folder is None:
            unknown += 1
            left.append({'id': str(product.get('id')), 'name': name, 'reason': 'pack files not on this robot (not judged)'})
            continue
        try:
            fields, reasons = truth_plan(product, folder, details)
        except (OSError, ValueError, KeyError):
            unknown += 1
            left.append({'id': str(product.get('id')), 'name': name, 'reason': 'pack files could not be read (not judged)'})
            continue
        aid = _aid(folder)
        if fields and (not already_ours(product, db_path) or bundle_item_fix(product.get('description'), details)):
            left.append({'id': str(product.get('id')), 'name': name, 'reason': (reasons or ['text'])[0]})
        elif aid in titles_open:   # P2-A-2: our text is live but the title waits for the owner -> not passing
            if any(_title_reason(r) for r in reasons):
                left.append({'id': str(product.get('id')), 'name': name,
                             'reason': 'title: owner /todo lo (Gumroad lo peru marchandi)'})
            else:
                close_title_item(aid, db_path)   # the owner renamed it: the /todo item goes away
    previous = auto.get(TRUTH_PROGRESS_KEY, {}, db_path) or {}
    row = dict(total=total, passing=total - len(left), left=left, unknown=unknown, day=auto.local_day(now))
    if not left and total and previous.get('left'):
        row['all_since'] = row['day']
    elif not left:
        row['all_since'] = previous.get('all_since', '')
    auto.put(TRUTH_PROGRESS_KEY, row, db_path)
    return row


def truth_progress(db_path=None):
    row = auto.get(TRUTH_PROGRESS_KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def truth_progress_line(db_path=None, now=None):
    """'Listings truth fix: 14/19' every evening until all pass; '19/19 ✅' once, the day it gets there."""
    row = truth_progress(db_path)
    if not row.get('total'):
        return ''
    if row.get('left'):
        return f"Listings truth fix: {row['passing']}/{row['total']} (/fixes)"
    return f"Listings truth fix: {row['total']}/{row['total']} ✅" if row.get('all_since') == auto.local_day(now) else ''


def truth_evening_line(db_path=None, now=None):
    """One evening part: 'N listings sari chesanu' for today's confirmed truth repairs + the B12-E progress."""
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return ''
    progress = truth_progress_line(db_path, now)
    with connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='listing_truth_fixes'").fetchone():
            return progress
        n = conn.execute('SELECT COUNT(DISTINCT product_id) FROM listing_truth_fixes WHERE day=?',
                         (auto.local_day(now),)).fetchone()[0]
    done = f'{n} listings sari chesanu' if n else ''
    if done and progress:
        return done + '; ' + progress
    return done + (' (/fixes)' if done else '') or progress


def repairable(product, folder, db_path, catalog=None):
    """Cheap evidence first; re-run full gates only for a change we can actually make."""
    checks = audit.audit_product(product,folder)['checks']
    if any(not ok for key,ok in checks.items() if key not in ('sample','price')):
        return True
    if catalog is not None:
        from types import SimpleNamespace
        import listing_discovery
        try:
            profile = json.loads((folder/auto.listing_builder.PROFILE).read_text())
        except (OSError,ValueError):
            profile = {}
        profile = profile if isinstance(profile,dict) else {}
        subject = SimpleNamespace(pack=folder,taxonomy_id=profile.get('taxonomy_id',''))
        if listing_discovery.category_fields(product,subject,catalog):
            return True
    aid = int(folder.name.split('-',1)[0])
    return (not checks['sample'] and bool(sample_url(aid,db_path))
            or not product.get('taxonomy_id') or not product.get('category'))


def invariant(product):
    result = {key: product.get(key) for key in ('id', 'short_url', 'url', 'price', 'currency', 'published')}
    result['files'] = [{k: f.get(k) for k in ('id','name','size','filetype')} for f in product.get('files') or []]
    return result


def _guarded_write(client, product, fields, images, thumb, db_path=None, now=None):
    """The one path every page repair uses: 3 products a day, a reservation row first, the switches before each
    call, and a GET read-back. Returns the confirmed product; False = this exact write was tried before (skip it);
    None = stop today's repairs (daily limit, or the read-back does not match)."""
    import tempfile
    expected = dict(before=invariant(product), fields=fields,
                    covers=len(audit.image_urls(product))+len(images), thumbnail=bool(thumb))
    key = str(product['id']) + ':' + hashlib.sha256(json.dumps(expected,sort_keys=True).encode()).hexdigest()
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = used_products(conn, auto.local_day(now))
        if str(product['id']) not in used and len(used) >= 3:
            return None
        # Y6: a repair that was confirmed and is needed again a week later (the owner emptied the search words by hand) is done again; never more often: no loop.
        week_ago = (dt.date.fromisoformat(auto.local_day(now)) - dt.timedelta(days=7)).isoformat()
        conn.execute("UPDATE listing_repairs SET key=key||':'||day WHERE key=? AND state='done' AND day<=?", (key, week_ago))
        if conn.execute('SELECT 1 FROM listing_repairs WHERE key=?', (key,)).fetchone():
            return False
        conn.execute('INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)',
                     (key,str(product['id']),auto.local_day(now),'reserved',json.dumps(expected)))
    def check_switch():
        if not allowed(db_path):
            raise APIError('Autolist OFF leda robot pause ayyindi')
    check_switch()
    if fields:
        try:
            client.update_listing(str(product['id']), **fields)
        except APIError as exc:
            if not getattr(exc, 'refused', False):
                raise
            # Lead push139: a clear "no" from the shop changed nothing. It used to look like a lost answer and stopped every
            # page repair for two days; now this exact text is not sent again and the next product goes on.
            with connect(db_path) as conn:
                conn.execute("UPDATE listing_repairs SET state='refused' WHERE key=?", (key,))
            return False
    for image in images:
        check_switch()
        client.upload_image(str(product['id']), image)
    if thumb:
        with tempfile.TemporaryDirectory() as tmp:
            # T3: the whole name stays readable (ImageOps.fit cut it: "esume / e")
            import shop_pictures
            target = shop_pictures.square_from_cover(thumb, product.get('name'), Path(tmp)/'thumbnail.png')
            check_switch()
            client.upload_image(str(product['id']), target, thumbnail=True)
    actual = client.get_product(str(product['id']))
    if invariant(actual) != invariant(product) or not _shown(actual, fields) or len(audit.image_urls(actual)) < expected['covers'] or (thumb and not actual.get('thumbnail_url')):
        return None
    with connect(db_path) as conn:
        conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
    return actual


def run(db_path=None, products_dir=None, now=None, client=None):
    with audit.one_look():
        return _run(db_path, products_dir, now, client)


def _run(db_path, products_dir, now, client):
    if not allowed(db_path) or (client is None and not auto.configured_token()):
        return []
    client = client or auto.Client(auto.configured_token())
    import gumroad_retitle
    try:
        live = gumroad_retitle.live_products(client)
        details = [auto.read_page(client, str(p['id'])) for p in live]
        if not all(isinstance(p, dict) for p in details):
            raise APIError('Product read-back sari ledu')
        # An ambiguous write is never blindly repeated, including after a process restart.
        # B11-A-2: reconcile by GET; a write still unknown after 2 days goes to the owner ('owner' state, exact
        # Gumroad click in /fixes) instead of blocking every repair and the shop check forever.
        blocked = reconcile(details, db_path, now)
        if blocked:
            auto.put('shop_check_error', dict(day=auto.local_day(now), reason='pending'), db_path)
        import listing_discovery
        try:
            catalog = listing_discovery.categories(client)
        except (APIError,AttributeError,TypeError,ValueError):
            catalog = None
        changed = []
        import money_count
        busy = money_count.busiest(db_path, now)          # Y6-G-1: today's products first (one place for name, file, text), then the most opened pages
        with connect(db_path) as conn:
            today = used_products(conn, auto.local_day(now))
        details.sort(key=lambda p: (str(p.get('id')) not in today, money_count.turn(gumroad_retitle.matching_aid(p, db_path), busy) if busy else 0))
        for product in ([] if blocked else buyer_first(promise_first(store_page_first(details, db_path), lambda p: audit.local_pack(
                p, db_path, auto.selltest.products_root(products_dir)), db_path), db_path)):   # a young unconfirmed write: read-only check today
            if product.get('published') not in (True, 'true') or product.get('deleted'):
                continue
            folder, role, _members = audit.live_folder(product, db_path, auto.selltest.products_root(products_dir))
            if folder is None:
                continue
            try:
                if role != 'pack':   # S1-B-2: a free sample or a bundle: only pictures and a cut name, never its text
                    with connect(db_path) as conn:
                        used = used_products(conn, auto.local_day(now))
                    if str(product['id']) not in used and len(used) >= 3:
                        continue
                    fields, images, thumb = extra_plan(product, folder, role, db_path,
                                                       auto.selltest.products_root(products_dir), details, catalog)
                    if not fields and not images and thumb is None:
                        continue
                    actual = _guarded_write(client, product, fields, images, thumb, db_path, now)
                    if actual is None:
                        break
                    if actual is False:
                        continue
                    if fields:   # before/after text stays in the private DB
                        save_fix(product, fields, ['name cut in the middle of a word' if fields.get('name') else
                                                   'bundle item is not a live title' if fields.get('description') else 'search words or category missing'], db_path, now)
                    product.update(actual)
                    if fields.get('name'):
                        with auto.connect(db_path) as conn:
                            conn.execute('UPDATE gumroad_attempts SET title=? WHERE product_id=?',
                                         (fields['name'], str(product['id'])))
                    changed.append(str(product['id']))
                    continue
                # (no store change: not counted in the 3 a day)
                if 'custom_summary' not in product:   # B12-I: the API cannot show it -> the owner's exact clicks, once
                    line = true_summary(folder)   # Q2-B-1: the real sentence to paste, from the files
                    owner_store_item(product, folder, 'summary',
                                     'Gumroad → Products → ' + str(product.get('name') or '')[:50] +
                                     ' → Edit → Product → Summary box lo ' +
                                     (f'ee line: "{line}"' if line else '1 line (/files ' +
                                      folder.name.split('-', 1)[0] + ' listing.txt first line)') + ' pettandi → Save',
                                     db_path, now)
                with connect(db_path) as conn:
                    used = used_products(conn,auto.local_day(now))
                if str(product['id']) not in used and len(used)>=3:
                    continue
                truth_fields, reasons, note = truth_plan_full(product, folder, details)
                # never rewrite our own fix in a loop; a bundle whose member was renamed since is not a loop
                ours = already_ours(product, db_path) and not bundle_item_fix(product.get('description'), details)
                if ours and truth_fields and not remaining(product, truth_fields, folder, details):
                    ours = False   # S1-D: rules got stricter since our last write and the new text passes them all: no loop
                if ours:
                    wrong = [r for r in reasons if r.startswith(('claim:', 'promise:', 'garbled:', 'page talks about'))]
                    if wrong:   # S1-D: written from the files already and still not true: the owner decides, once
                        owner_store_item(product, folder, 'offshop',
                                         'Idi files tho nijam cheyyalekapothunna: Gumroad → Products → ' +
                                         str(product.get('name') or '')[:50] + ' → Unpublish (manchi files vache varaku)',
                                         db_path, now)
                    truth_fields, reasons = {}, []
                elif note is not None:
                    title_todo(product, folder, note, db_path, now)   # (no store change: not counted)
                if not truth_fields and not ours:
                    import listing_information
                    truth_fields = listing_information.plan(product, folder, details)
                    if truth_fields:
                        reasons = ['buyer file details missing']
                needs_pack = repairable(product,folder,db_path,catalog) or summary_gap(product)
                if not truth_fields and not needs_pack:
                    continue
                pack = None   # CTE-1: the text fix needs only the real files, not the full listing build
                if needs_pack:
                    try:
                        pack = auto.listing_builder.build(folder, db_path, products_dir)
                    except ValueError:
                        pack = None   # P2-H-1: no full build -> polish what the real files can back
                if pack:
                    fields, images, thumb = repair_plan(product, pack, db_path, client, catalog)
                elif needs_pack:
                    fields, images, thumb = files_polish(product, folder, db_path, catalog)
                else:
                    fields, images, thumb = {}, [], None
                if ours:   # the truth text stays; the old repair may still add pictures, tags or a category
                    fields.pop('name', None); fields.pop('description', None)
                sample = re.findall(r'<a\s[^>]*>[^<]*</a>', str(fields.get('description') or ''))
                sample = [a for a in sample if 'sample' in a.lower()]
                fields.update(truth_fields)
                if sample and 'description' in truth_fields and not any(
                        'sample' in a.lower() for a in re.findall(r'<a\s[^>]*>[^<]*</a>', truth_fields['description'])):
                    fields['description'] = truth_fields['description'] = \
                        truth_fields['description'] + '\n<p>' + sample[0] + '</p>'   # keep the sample link
                if not fields and not images and thumb is None:
                    continue
                if fields and 'tags' not in fields:      # the page changes anyway: its missing search words travel along
                    fields.update(more_tags(product, folder))
                if fields.get('name'):   # P2-A-2: a taken title never stops the queue for every other product
                    name = unique_name(product, folder, fields['name'], details, client, db_path,
                                       pack.aid if pack else int(folder.name.split('-', 1)[0]))
                    if name:
                        fields['name'] = name
                        if 'name' in truth_fields:
                            truth_fields['name'] = name
                    else:
                        fields.pop('name')
                        truth_fields.pop('name', None)
                        title_todo(product, folder, {'suggest': ''}, db_path, now)
                        if not fields and not images and thumb is None:
                            continue
                actual = _guarded_write(client, product, fields, images, thumb, db_path, now)
                if actual is None:
                    break
                if actual is False:
                    continue
                if truth_fields:
                    save_fix(product, {k: actual.get(k) for k in truth_fields}, reasons, db_path, now)
                if fields.get('name') and actual.get('name') == fields['name']:
                    after_rename(_aid(folder), product, fields['name'], actual, db_path, now)
                changed.append(str(product['id']))
                product.update(actual)
            except (APIError, OSError, ValueError, KeyError, sqlite3.Error, ImportError):
                break
        if not blocked:   # W6-C-1: queued bundle descriptions, through the same caps and read-back
            try:
                import gumroad_bundles
                changed += gumroad_bundles.repair_queued(client, db_path, products_dir, now)
            except (APIError, OSError, ValueError, KeyError, sqlite3.Error, ImportError):
                pass
            try:   # Q2-C-1: title round 2 by real views, after every truth repair, same cap and read-back
                import title_round2
                changed += [pid for pid, _what in title_round2.run(client, details, db_path, products_dir, now)]
            except (APIError, OSError, ValueError, KeyError, sqlite3.Error, ImportError):
                pass
            try:   # Q2-D-1: one 'Goes well with' line to a product visible on the store page, same cap
                import listing_crosssell
                changed += listing_crosssell.run(client, details, db_path, products_dir, now)
            except (APIError, OSError, ValueError, KeyError, sqlite3.Error, ImportError):
                pass
        # Y6-H-1: the same pages, files, rules, samples and owner steps on the same day give the same numbers: not counted again.
        rules, root = _rules(), auto.selltest.products_root(products_dir)
        same = hashlib.sha256(json.dumps([auto.local_day(now), [_seen(p, audit.live_folder(p, db_path, root)[0], rules) for p in details],
                                          auto.get(STORE_TODO_KEY, [], db_path), auto.one('SELECT COUNT(*),MAX(rowid) FROM sell_test_sample_links', (), db_path),
                                          auto.one('SELECT COUNT(*),MAX(rowid) FROM listing_truth_fixes', (), db_path)], sort_keys=True, default=str).encode()).hexdigest()
        if auto.get('shop_check_seen', '', db_path) == same and auto.get('shop_check', {}, db_path):
            if not blocked:
                auto.put('shop_check_error', {}, db_path)
            return changed
        save_truth_progress(details, db_path, products_dir, now)   # B12-E
        # Snapshot only counts actually read and confirmed. No hardcoded live product count.
        rows = [audit.audit_live(p, db_path, auto.selltest.products_root(products_dir)) for p in details]
        auto.put('shop_check', dict(total=len(rows),ready=sum(r['ready'] for r in rows),day=auto.local_day(now),
                                    reasons=audit.reason_counts(rows)), db_path)
        auto.put('shop_check_seen', same, db_path)
        if not blocked:
            auto.put('shop_check_error', {}, db_path)
        return changed
    except (APIError, OSError, ValueError, KeyError, sqlite3.Error) as exc:
        auto.put('shop_check_error', dict(day=auto.local_day(now), reason=type(exc).__name__), db_path)
        return []


STUCK_DAYS = 2


def _age(day, now=None):
    import datetime as dt
    try:
        return (dt.date.fromisoformat(auto.local_day(now)) - dt.date.fromisoformat(str(day))).days
    except ValueError:
        return STUCK_DAYS


def _shown(actual, fields):
    """True when the shop shows what was written. It keeps tags in small letters and in its own order."""
    def plain(key, value):
        if key == 'tags' and isinstance(value, (list, tuple)):
            return sorted({' '.join(str(tag).split()).casefold() for tag in value})
        return value
    return all(plain(k, actual.get(k)) == plain(k, v) for k, v in fields.items())


def _matches(actual, expected):
    if 'before' not in expected:   # S1-B-2: an old bundle-text record; it used to stop the shop check every day
        return False
    return (invariant(actual) == expected['before'] and _shown(actual, expected['fields'])
            and len(audit.image_urls(actual)) >= expected['covers'] and (not expected['thumbnail'] or actual.get('thumbnail_url')))


def expected_of(value):
    """What a ledger row says was sent. Y6-B: two writers kept a plain word here; one lost answer of theirs then stopped every page
    repair for ever, because the word could not be read. Such a row is only unknown: it waits its two days and goes to the owner."""
    try:
        row = json.loads(value)
    except (ValueError, TypeError):
        row = None
    return row if isinstance(row, dict) else {}


def expect(product, fields):
    """The ledger text for a write of these fields: a later read of the shop can confirm it."""
    return json.dumps({'before': invariant(product), 'fields': fields, 'covers': len(audit.image_urls(product)), 'thumbnail': False})


def reconcile(details, db_path=None, now=None):
    """GET read-back of every unconfirmed write. Confirmed -> done. Still unknown after STUCK_DAYS days -> 'owner'
    (shown with the product and the exact Gumroad click; never retried by itself). Returns True while a younger
    unknown write must still block new writes today."""
    blocked = False
    with connect(db_path) as conn:
        pending = conn.execute("SELECT key,product_id,expected,day FROM listing_repairs WHERE state='reserved'").fetchall()
        for key, pid, value, day in pending:
            expected = expected_of(value)
            actual = next((p for p in details if str(p.get('id')) == pid), {})
            if actual and _matches(actual, expected):
                conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
            elif _age(day, now) >= STUCK_DAYS:
                conn.execute("UPDATE listing_repairs SET state='owner' WHERE key=?", (key,))
            else:
                blocked = True
    return blocked


def _gumroad_name(pid, expected, db_path=None):
    rows = auto.records(db_path)
    row = next((r for r in rows.values() if str(r.get('product_id')) == str(pid)), None)
    return ((row or {}).get('title') or expected.get('fields', {}).get('name') or f'product {pid}')[:50], \
        (row or {}).get('aid')


def stuck(db_path=None, now=None):
    """Writes still unknown after STUCK_DAYS days: [{n, key, product_id, aid, name, click}] (oldest first)."""
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return []
    with connect(db_path) as conn:
        rows = conn.execute("SELECT key,product_id,expected,day,state FROM listing_repairs "
                            "WHERE state IN ('reserved','owner') ORDER BY day,key").fetchall()
    out = []
    for key, pid, value, day, state in rows:
        if state == 'reserved' and _age(day, now) < STUCK_DAYS:
            continue
        expected = expected_of(value)
        name, aid = _gumroad_name(pid, expected, db_path)
        what = [{'name': 'title', 'description': 'description', 'tags': 'tags'}.get(k, k)
                for k in expected.get('fields', {})]
        if not what:
            what.append('cover pictures')
        click = (f'Gumroad → Products → "{name}" → Edit → ' + (', '.join(what) or 'listing') +
                 ' chudandi; sari unte "Fix chusanu" nokkandi')
        out.append(dict(n=len(out) + 1, key=key, product_id=pid, aid=aid, name=name, day=day, click=click))
    return out


def owner_seen(n, db_path=None, now=None):
    """Owner button 'Fix chusanu N': the owner checked the product on Gumroad; close that unknown write."""
    items = stuck(db_path, now)
    item = next((i for i in items if i['n'] == int(n)), None)
    if item is None:
        return 'Aa number list lo ledu.\nNext: /fixes'
    with connect(db_path) as conn:   # the key is freed, so the next guarded run may read and repair it once more
        conn.execute("UPDATE listing_repairs SET state='owner_ok', key=? WHERE key=?",
                     (item['key'] + ':owner_ok', item['key']))
    return f'{item["name"]}: close chesanu; next run lo malli chustanu.\nNext: /fixes'


def skip_reason(db_path=None, now=None):
    """Why today's shop check did not run, in owner words."""
    if get_flag_off(db_path):
        return 'Autolist OFF (/autolist on)'
    if not guardrails.automation_allowed(db_path):
        return 'robot pause lo undi (/resume)'
    if not auto.configured_token():
        return 'Gumroad token ledu (GitHub secret GUMROAD_ACCESS_TOKEN)'
    error = auto.get('shop_check_error', {}, db_path) or {}
    if error.get('reason') == 'pending':
        return 'paata update confirm kaaledu'
    if error:
        return 'Gumroad read kaaledu; repu malli try'
    return 'Gumroad run ee roju inka jaragaledu'


def get_flag_off(db_path=None):
    return not auto.enabled(db_path)


def _say_once(reason, db_path=None, now=None):
    """The same 'why' is told on one day only; a new reason is told again."""
    day = auto.local_day(now)
    said = auto.get('shop_check_said', {}, db_path) or {}
    if said.get('reason') == reason and said.get('day') != day:
        return False
    if said.get('reason') != reason:
        auto.put('shop_check_said', dict(reason=reason, day=day), db_path)
    return True


REASON_WORDS = dict(cover='cover picture ledu', thumbnail='chinna square picture ledu', previews='preview pictures takkuva',
                    tags='Tags sari levu', price='rate field sari ledu', sample='sample link ledu', title='peru files tho kalavatledu',
                    files='Pack files robot daggara levu', contents="'What you get' text ledu", audience="'Who it is for' text ledu",
                    instructions="'How to use' text ledu", format='file format text ledu', licence='License text ledu',
                    faq='FAQ text ledu')


def top_reason(facts):
    """S1-B-2: the most common reason a listing is not ready, with its count ('' when all are ready)."""
    counts = (facts or {}).get('reasons') or {}
    if not counts:
        return ''
    key = max(sorted(counts), key=lambda k: (counts[k], audit.WEIGHTS.get(k, 0)))
    return f"{REASON_WORDS.get(key, key)}: {counts[key]}"


def evening_line(db_path=None, now=None):
    facts = auto.get('shop_check', {}, db_path)
    day = auto.local_day(now)
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return ''
    with connect(db_path) as conn:
        rows = conn.execute("SELECT key,day FROM listing_repairs WHERE state='done' AND reported=0").fetchall()
        fixed = conn.execute("SELECT COUNT(DISTINCT product_id) FROM listing_repairs WHERE state='done' AND day=?", (day,)).fetchone()[0]
        reserved = conn.execute("SELECT day FROM listing_repairs WHERE state='reserved'").fetchall()
    pending = sum(1 for (stamp,) in reserved if _age(stamp, now) < STUCK_DAYS)
    late = len(stuck(db_path, now))
    rendered = RENDERED.get()
    if rendered is not None:
        rendered.update(key for key,stamp in rows)
    parts = []
    if facts.get('day') == day:
        parts.append(f"Shop check: {facts['ready']}/{facts['total']} ready" + (f" ({why})" if (why := top_reason(facts)) else '')
                     + f", {fixed} ee roju sari chesanu")
    elif facts or rows or pending or late:
        # B11-A-3: never "paata check" every evening; say WHY once, then stay quiet until the reason changes.
        why = skip_reason(db_path, now)
        if _say_once(why, db_path, now):
            parts.append(f'Shop check ee roju jaragaledu: {why}')
        if fixed:
            parts.append(f'{fixed} ee roju sari chesanu')
    older = len({key for key,stamp in rows if stamp != day})
    if older:
        parts.append(f'{older} paata updates sari ayyayi')
    if pending:
        parts.append(f'{pending} update confirm kaaledu')
    if late:
        parts.append(f'{late} update 2+ rojulu confirm kaaledu — /fixes lo Gumroad click')
    return '; '.join(parts)


def mark_reported(keys, db_path=None):
    if not keys:
        return
    with connect(db_path) as conn:
        conn.executemany("UPDATE listing_repairs SET reported=1 WHERE key=? AND state='done'", [(key,) for key in keys])
