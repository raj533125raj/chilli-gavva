"""CXLC-1: three Pin variants over three days (was in tests/test_cxlc_channels.py)."""
import datetime as dt
import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import gumroad_autolist as auto
import pinterest_api
from marketing import captain, channels, team
from tests.only_own import only_own_tests
from tests import test_cxlc_channels as pins
from tests.test_cxlc_channels import NOW, FakePinterest


@only_own_tests
class ThreeDays(pins.Marketing):
    def test_three_pin_variants_over_three_days_with_keyword_boards_and_utm(self):
        self.add_sample(51)
        network = FakePinterest()
        client = pinterest_api.Client('token-' + 'fake', '', opener=network)
        for day in range(4):
            now = NOW + dt.timedelta(days=day)
            captain.run_day(self.db, str(self.products), now, self.context(now, pinterest_client=client))
            self.assertEqual(pinterest_api.run(self.db, self.products, now, env={'PINTEREST_ACCESS_TOKEN': 'x',
                                                                                   'PINTEREST_BOARD_ID': 'y'}), [])
        self.assertEqual(len(network.pins), 6)                   # 2 products x 3 variants, then nothing more
        posted = team.jobs(None, self.db, cube='pinterest', state='done')
        self.assertEqual(sorted((r['aid'], r['job'], r['day']) for r in posted)[:3],
                         [(51, 'pin-1', '2026-11-26'), (51, 'pin-2', '2026-11-27'), (51, 'pin-3', '2026-11-28')])
        images = {pin['media_source']['data'] for pin in network.pins}
        self.assertEqual(len(images), 6)                         # every Pin is a different picture
        for pin in network.pins:
            query = parse_qs(urlsplit(pin['link']).query)
            self.assertEqual(query['utm_source'], ['pins'])
            self.assertIn(pin['board_id'], network.boards.values())
        sample_pins = [p for p in network.pins if 'free51' in p['link']]
        self.assertEqual(len(sample_pins), 3)                    # pack 51 has a free sample -> sample link
        self.assertTrue(all(p['description'].startswith(channels.FUNNEL) for p in sample_pins))
        self.assertTrue(all('/l/p52' in p['link'] for p in network.pins if p not in sample_pins))
        self.assertTrue(all(name.startswith('Chilli Gavva - ') for name in network.boards))
        import message_diet
        texts = [r[0] for r in message_diet.connect(self.db).execute('SELECT text FROM message_events')]
        self.assertEqual(sum('Pinterest Pin pettanu' in t for t in texts), 6)


if __name__ == '__main__':
    unittest.main()
