#!/usr/bin/env python3
"""R1-F-1: read-only list of unsafe product titles (doubled words, health condition words) in packs, Drafts and live names.

  python3 tools/title_scan.py [--db PATH] [--products PATH]

Changes nothing and uses no network. Repairs go through the existing guarded path (gumroad_retitle, 3 a day).
"""
import argparse
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def problems(title):
    import title_safety
    return (['doubled word'] if title_safety.doubled_words(title) else []) + \
           (['health word'] if title_safety.condition_words(title) else [])


def scan(db_path=None, products_dir=None):
    """[(where, id, title, [problem, ...])]; a missing database or folder is simply not listed."""
    import listing_fields
    from draft_uniqueness import field
    rows = []
    upload = Path(products_dir) / 'upload' if products_dir else None
    if upload and upload.is_dir():
        for listing in sorted(upload.glob('*/listing.txt')):
            title = listing_fields.parse_fields(listing.read_text(encoding='utf-8', errors='replace'))['title']
            rows.append(('pack', listing.parent.name.split('-')[0], title))
    if db_path and Path(db_path).is_file():
        with closing(sqlite3.connect(f'file:{Path(db_path).resolve()}?mode=ro', uri=True)) as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if 'approvals' in tables:
                for aid, title, payload in conn.execute(
                        "SELECT id,title,payload FROM approvals WHERE kind='public_draft' AND status='pending'"):
                    rows += [('draft', str(aid), t) for t in dict.fromkeys(
                        (title, field(payload or '', ('PRODUCT NAME',)), field(payload or '', ('LISTING TITLE',)))) if t]
            if 'gumroad_attempts' in tables:
                rows += [('live', str(aid), title) for aid, title in conn.execute(
                    "SELECT aid,title FROM gumroad_attempts WHERE state='listed'")]
    return [(where, aid, title, problems(title)) for where, aid, title in rows if problems(title)]


def main(argv=None):
    import guardrails
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default=str(guardrails.DB_PATH))
    parser.add_argument('--products', default=str(ROOT / 'exported_content' / 'products'))
    args = parser.parse_args(argv)
    found = scan(args.db, args.products)
    for where, aid, title, why in found:
        print(f"{where} #{aid}: {title} -> {', '.join(why)}")
    print(f'{len(found)} unsafe titles')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
