"""Guarded owner-authorized Gumroad automation; durable state lives in the private DB."""
import argparse
from contextlib import contextmanager
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3

import guardrails
from gumroad_api import APIError, Client
import listing_builder
import selltest

ROOT = Path(__file__).resolve().parent


def configured_token():
    value = os.environ.get('GUMROAD_ACCESS_TOKEN', '').strip()
    if value:
        return value
    try:
        config = json.loads((ROOT/'config.json').read_text())
        return str(config.get('GUMROAD_ACCESS_TOKEN') or config.get('gumroad_access_token') or '').strip()
    except (OSError, ValueError, TypeError):
        return ''


@contextmanager
def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def get(key, default=None, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute('SELECT value FROM gumroad_settings WHERE key=?', (key,)).fetchone()
    return json.loads(row[0]) if row else default


def put(key, value, db_path=None):
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO gumroad_settings VALUES(?,?)', (key, json.dumps(value)))


def report(text, send=None):
    if send is None:
        import notify
        send = notify.send
    send(text)
    return text


def choices(db_path=None, products_dir=None, now=None):
    products = selltest.products_root(products_dir)
    ready = []
    for pack in selltest.candidates(db_path, products, now):
        try:
            ready.append(listing_builder.build(products/'upload'/pack['folder'], db_path, products))
        except (OSError, ValueError, KeyError, RuntimeError, sqlite3.Error):
            continue
    return ready


def probe(db_path=None, products_dir=None, now=None, client=None, send=None):
    client = client or Client(configured_token())
    # A new probe never arms automatic publishing. Owner must explicitly turn it on.
    put('enabled', False, db_path)
    product_id = None
    ok = False
    keys = []
    try:
        client.check_token()
        pending = get('probe_cleanup', None, db_path)
        if pending:
            client.delete(pending)
            put('probe_cleanup', None, db_path)
        packs = choices(db_path, products_dir, now)
        if not packs:
            raise APIError('SELLABLE Pack leda private listing profile ledu; /ready chudandi')
        pack = min(packs, key=lambda p: (p.zip_path.stat().st_size, p.aid))
        file_url = client.upload_file(pack.zip_path)
        product = client.create_product(**pack.create_args(file_url))
        keys = sorted(product)
        product_id = product.get('id')
        if not isinstance(product_id, str) or not product_id:
            raise APIError('Product id ledu; Store drafts owner chudandi')
        put('probe_cleanup', product_id, db_path)
        readback = client.get_product(product_id)
        if readback.get('published') not in (False, 'false'):
            client.disable(product_id)
            raise APIError('Probe draft published=false confirm kaaledu')
        client.delete(product_id)
        product_id = None
        put('probe_cleanup', None, db_path)
        ok, reason = True, 'Gumroad probe OK — /autolist on pampandi'
    except APIError as exc:
        reason = exc.reason
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, sqlite3.Error):
        reason = 'Probe Pack check fail ayindi; /ready chudandi'
    finally:
        if product_id:
            try:
                client.delete(product_id)
                put('probe_cleanup', None, db_path)
            except APIError:
                reason = 'Probe draft cleanup kaaledu; Store drafts chusi probe malli run cheyandi'
                ok = False
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    put('probe', {'ok': ok, 'reason': reason, 'at': stamp, 'product_keys': keys}, db_path)
    report(reason + '\nNext: ' + ('/autolist on' if ok else 'Gumroad setup sari chesi probe malli run cheyandi.'), send)
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['probe'])
    parser.add_argument('--db')
    parser.add_argument('--products')
    args = parser.parse_args(argv)
    return 0 if probe(args.db, args.products) else 1


if __name__ == '__main__':
    raise SystemExit(main())
