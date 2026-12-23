"""T1-I-1: one real live pack goes the whole way: simple workbook -> deep workbook waits beside it -> store takes it -> folders swap."""
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import depth_gate
import file_upgrade
import live_rebuild
from tools import live_rebuild_proof as proof

AID = 12


class OneLivePack(unittest.TestCase):
    def test_buyers_files_stay_until_the_store_has_the_new_ones(self):
        with tempfile.TemporaryDirectory() as temp:
            db, products, shop = proof.setup(Path(temp), (AID,))
            pack = next((products / 'upload').glob(f'{AID}-*'))
            digest = lambda: hashlib.sha256((pack / 'product.zip').read_bytes()).hexdigest()
            old, old_tabs = digest(), depth_gate.check(pack)
            self.assertFalse(old_tabs[0])                                      # the live pack is too thin today
            (pack / 'listing-profile.private.json').write_text('{"kept": true}', encoding='utf-8')
            quiet = lambda *a, **k: print(*a, file=io.StringIO())

            real = file_upgrade.run
            try:                                                               # day 1 with the uploader away: only built and parked
                file_upgrade.run = lambda *a, **k: []
                (_day, built, _sent), = proof.days(db, products, shop, 1, log=quiet)
            finally:
                file_upgrade.run = real
            self.assertEqual([(r['id'], r['state']) for r in built], [(AID, 'ready')])
            waiting = live_rebuild.staged(AID, products)
            self.assertEqual((digest(), depth_gate.check(waiting)), (old, (True, [])))
            new = hashlib.sha256((waiting / 'product.zip').read_bytes()).hexdigest()

            days = proof.days(db, products, shop, 3, proof.dt.datetime(2027, 1, 5, 9, tzinfo=proof.dt.timezone.utc), log=quiet)
            self.assertEqual(shop.writes.count(f'p{AID}'), 1)                  # one upload, never a second
            self.assertEqual([r for _d, rebuilt, _s in days for r in rebuilt], [])
            self.assertEqual(digest(), new)
            self.assertIsNone(live_rebuild.staged(AID, products))
            self.assertEqual((pack / 'listing-profile.private.json').read_text(encoding='utf-8'), '{"kept": true}')


if __name__ == '__main__':
    unittest.main()
