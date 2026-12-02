"""Lead fix push127: give every finished pack its PRIVATE listing profile so the robot can really list it.

Before this, nothing in the robot wrote listing-profile.private.json, so /autolist status said
"SELLABLE Pack leda private listing profile ledu" for every pack (30 Nov) and the robot could never list.
The profile stays private: it lives beside the buyer ZIP (never inside it) and is saved only in the
encrypted products archive. An existing profile (owner's own price) is never changed.
"""
import json
import os
from pathlib import Path

PROFILE = 'listing-profile.private.json'
DEFAULT_PRICE_CENTS = 500  # owner's launch price for the first product (16 Oct); owner can change it in the private DB
NEEDED = ('product.zip', 'listing.txt', 'cover.png')


def _price(db_path=None):
    try:
        import gumroad_autolist
        value = gumroad_autolist.get('default_price_cents', None, db_path)
    except Exception:
        value = None
    if type(value) is int and 0 < value <= 100000:
        return value
    return DEFAULT_PRICE_CENTS


def ensure(products_dir=None, db_path=None):
    """Write a private profile for each complete pack that has none. Returns the pack folder names written."""
    import selltest
    upload = Path(selltest.products_root(products_dir)) / 'upload'
    if not upload.is_dir() or upload.is_symlink():
        return []
    price = None
    written = []
    for pack in sorted(upload.iterdir()):
        if pack.is_symlink() or not pack.is_dir() or not pack.name.split('-', 1)[0].isdigit():
            continue
        target = pack / PROFILE
        if target.exists() or target.is_symlink():
            continue
        if any((pack / name).is_symlink() or not (pack / name).is_file() for name in NEEDED):
            continue
        if price is None:
            price = _price(db_path)
        tmp = pack / (PROFILE + '.tmp')
        tmp.write_text(json.dumps({'price_cents': price, 'currency': 'usd', 'auto': True}, sort_keys=True))
        os.replace(tmp, target)
        written.append(pack.name)
    return written
