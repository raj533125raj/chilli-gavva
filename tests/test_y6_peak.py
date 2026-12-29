"""Y6-G-1: name, file, pictures and refund days of one product are one place of the day; the pages people open most come first."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest

import gumroad_autolist as auto
import money_count
from marketing import pack_numbers
from tools import sell_peak

NOW = dt.datetime(2026, 12, 26, 5, tzinfo=dt.timezone.utc)


class Peak(unittest.TestCase):
    def test_each_product_is_finished_on_one_day_and_the_busiest_first(self):
        out = sell_peak.play(count=7, last=dt.date(2026, 12, 29))
        self.assertEqual(out['problems'], [])
        self.assertEqual([len(d['changed']) for d in out['days']], [3, 3, 1, 0])
        self.assertTrue(all({'file', 'name', 'pictures', 'refund'} <= set(kinds) for d in out['days'] for kinds in d['changed'].values()), out['days'])
        order = [a for d in out['days'] for a in d['changed']]
        self.assertEqual([a for a in order if a in out['order']], sorted(out['order'], key=out['order'].get))
        self.assertEqual((sell_peak.finished(out), out['codes'][0][1][:10], out['codes'][0][2][:10]), ('2026-12-28', '2026-12-26', '2027-01-11'))

    def test_the_order_uses_only_counted_visits(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            self.assertEqual(money_count.busiest(db, NOW), {})
            with auto.connect(db) as conn:
                pack_numbers.schema(conn)
                for aid, first, last in ((1, 900, 901), (2, 5, 25), (3, 7, 7)):              # 1 has many old visits, but only one new
                    conn.executemany('INSERT INTO pack_numbers VALUES(?,?,?,0)', [(aid, '2026-12-01', first), (aid, '2026-12-25', last)])
            order = money_count.busiest(db, NOW)
            self.assertEqual(order, {2: 0, 1: 1})
            self.assertEqual(sorted((3, 1, 2, 9), key=lambda a: money_count.turn(a, order)), [2, 1, 3, 9])


if __name__ == '__main__':
    unittest.main()
