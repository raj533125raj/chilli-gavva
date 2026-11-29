"""Compare draft titles and actual ideas with the entire private product history."""
import re
import json
from pathlib import Path
import guardrails


def field(text, names):
    for name in names:
        match = re.search(r'(?im)^\s*(?:\*\*)?' + name + r'\s*:\s*(.+)', str(text or ''))
        if match:
            return match.group(1).strip().strip('*')
    return ''


def tokens(text):
    return set(re.findall(r'[a-z0-9]+', str(text).casefold()))


def identity(text, fallback=''):
    try:
        data=json.loads(text) if isinstance(text,str) and text.lstrip().startswith('{') else None
    except (ValueError,TypeError):
        data=None
    if isinstance(data,dict):
        listing=data.get('listing') if isinstance(data.get('listing'),dict) else {}
        title=data.get('name') or data.get('title') or listing.get('title') or fallback
        inside=data.get('whats_inside') or data.get('core_idea') or listing.get('description') or ''
        idea=str(inside)+' '+str(data.get('buyer') or listing.get('buyer') or '')
        return tokens(title),tokens(idea)
    title = field(text, ('PRODUCT NAME', 'LISTING TITLE', 'TITLE', 'NAME')) or fallback
    # Required delivery, license and orientation say nothing about a product's idea.
    idea = ' '.join(field(text, (name,)) for name in
                    (r"WHAT['’]?S INSIDE", 'BUYER', 'PROBLEM', 'CORE IDEA'))
    if not idea.strip():idea=field(text, ('LISTING DESCRIPTION','DESCRIPTION'))
    return tokens(title), tokens(idea)


def overlap(left, right):
    return len(left & right) / len(left | right) if left and right else 0


def references(db_path=None, products_dir=None, exclude_id=None):
    with guardrails.connect(db_path) as conn:
        for aid, title, payload in conn.execute(
                "SELECT id,title,payload FROM approvals WHERE kind IN ('public_draft','scout_idea')"):
            if aid != exclude_id:
                yield identity(payload, title)
    import product_builder
    root = Path(products_dir or product_builder.PRODUCTS_DIR)
    for path in root.rglob('listing.txt'):
        if path.is_symlink():
            continue
        if exclude_id is not None and path.parent.name.startswith(str(exclude_id) + '-'):
            continue
        yield identity(path.read_text(errors='replace'))


def validate(text, db_path=None, products_dir=None, exclude_id=None):
    title, idea = identity(text)
    for old_title, old_idea in references(db_path, products_dir, exclude_id):
        if overlap(title, old_title) >= .8 or overlap(idea, old_idea) >= .8:
            return ['duplicate: title or core idea already exists; use a different buyer job and angle']
    return []
