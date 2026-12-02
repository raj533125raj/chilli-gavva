"""Lead fix push127: the robot never wrote the private listing profile, so no pack could be listed (30 Nov /autolist status)."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist
import listing_profile


def _pack(root, name, files=('product.zip', 'listing.txt', 'cover.png')):
    pack = Path(root) / 'upload' / name
    pack.mkdir(parents=True)
    for f in files:
        (pack / f).write_text('x')
    return pack


class ListingProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'products'
        self.db = os.path.join(self.tmp.name, 'empty.db')

    def tearDown(self):
        self.tmp.cleanup()

    def test_complete_pack_gets_private_profile(self):
        pack = _pack(self.root, '35-event-budget')
        self.assertEqual(listing_profile.ensure(self.root, self.db), ['35-event-budget'])
        data = json.loads((pack / listing_profile.PROFILE).read_text())
        self.assertEqual(data, {'price_cents': 500, 'currency': 'usd', 'auto': True})
        self.assertEqual(listing_profile.PROFILE, gumroad_autolist.listing_builder.PROFILE)
        self.assertFalse((pack / (listing_profile.PROFILE + '.tmp')).exists())

    def test_owner_profile_never_changed(self):
        pack = _pack(self.root, '39-rent')
        (pack / listing_profile.PROFILE).write_text('{"price_cents": 900}')
        self.assertEqual(listing_profile.ensure(self.root, self.db), [])
        self.assertEqual((pack / listing_profile.PROFILE).read_text(), '{"price_cents": 900}')

    def test_incomplete_symlink_and_unnumbered_folders_skipped(self):
        _pack(self.root, '40-half', files=('listing.txt',))
        _pack(self.root, 'notes')
        real = _pack(self.root, '41-real')
        os.symlink(real, self.root / 'upload' / '42-link')
        self.assertEqual(listing_profile.ensure(self.root, self.db), ['41-real'])
        self.assertFalse((self.root / 'upload' / '40-half' / listing_profile.PROFILE).exists())

    def test_missing_upload_folder_is_fine(self):
        self.assertEqual(listing_profile.ensure(self.root, self.db), [])

    def test_owner_default_price_from_private_settings(self):
        pack = _pack(self.root, '44-study')
        with mock.patch.object(gumroad_autolist, 'get', return_value=700):
            listing_profile.ensure(self.root, self.db)
        self.assertEqual(json.loads((pack / listing_profile.PROFILE).read_text())['price_cents'], 700)

    def test_probe_writes_profiles_before_choosing_packs(self):
        pack = _pack(self.root, '45-gratitude')
        seen = []

        class Fake:
            def check_token(self):
                return True

        def choices(db_path=None, products_dir=None, now=None, *options):
            # This branch's choices() also takes an options dict (limit/smallest).
            seen.append((pack / listing_profile.PROFILE).is_file())
            return []
        with mock.patch.object(gumroad_autolist, 'choices', choices), \
             mock.patch.object(gumroad_autolist, 'put'), mock.patch.object(gumroad_autolist, 'get', return_value=None), \
             mock.patch.object(gumroad_autolist, 'report'):
            self.assertFalse(gumroad_autolist.probe(self.db, self.root, client=Fake()))
        self.assertEqual(seen, [True])

    def test_fresh_profiles_retry_probe_without_24h_wait(self):
        _pack(self.root, '56-brand')
        import datetime as dt
        now = dt.datetime(2026, 12, 1, 0, 30, tzinfo=dt.timezone.utc)
        store = {'probe': {'ok': False, 'reason': 'SELLABLE Pack leda private listing profile ledu', 'at': now.isoformat()}}
        probes = []
        with mock.patch.object(gumroad_autolist, 'configured_token', return_value='t'), \
             mock.patch.object(gumroad_autolist.guardrails, 'automation_allowed', return_value=True), \
             mock.patch.object(gumroad_autolist, 'records', return_value={}), \
             mock.patch.object(gumroad_autolist, 'get', side_effect=lambda k, d=None, db=None: store.get(k, d)), \
             mock.patch.object(gumroad_autolist, 'put', side_effect=lambda k, v, db=None: store.__setitem__(k, v)), \
             mock.patch.object(gumroad_autolist, 'probe', side_effect=lambda *a, **k: probes.append(1) or False):
            gumroad_autolist.maybe_start(self.db, self.root, now)
            self.assertEqual(probes, [1])
            gumroad_autolist.maybe_start(self.db, self.root, now)  # nothing new -> normal 24 h wait
            self.assertEqual(probes, [1])


if __name__ == '__main__':
    unittest.main()
