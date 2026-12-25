"""V6-G-1: the month rehearsal's own rules. The month itself is played by hand (tools/month_rehearsal.py), not here."""
import collections
import datetime as dt
import json
from pathlib import Path
import sys
import unittest
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import month_rehearsal as month  # noqa: E402

NOON = month.START + dt.timedelta(hours=10)


class Month(unittest.TestCase):
    def report(self, phone=(), changes=(), sizes=((100, 200, 3),), crashes=(), plugs=False, plugged=(), names=('One',), started=True):
        world = month.World()
        world.changes = list(changes)
        world.api.products = {str(number): {'name': name} for number, name in enumerate(names)}
        answer = month.report(world, list(phone), [1.0, 3.0], collections.Counter(shop=4.0), collections.Counter(crashes), [], collections.Counter(),
                              collections.Counter(plugged), list(sizes), [], [201], started, 1, plugs)
        return answer, ' | '.join(answer['problems'])

    def test_a_good_day_has_no_problem(self):
        answer, problems = self.report(phone=[(NOON, 'Good evening')], changes=[(NOON, 'POST', 'new', '', ()), (NOON, 'PUT', '0', 'enable', ())])
        self.assertEqual(problems, '')
        self.assertEqual((answer['seconds per run'], answer['slowest run'], answer['new listings']), (2.0, 3.0, 1))

    def test_every_broken_limit_is_named(self):
        for wanted, facts in (('the listing robot did not start', dict(started=False)), ('crash (1x): shop', dict(crashes=['shop'])),
                              ('3 new listings', dict(changes=[(NOON, 'POST', 'new', '', ())] * 3)),
                              ('4 products changed', dict(changes=[(NOON, 'PUT', str(number), '', ()) for number in range(4)])),
                              ('told twice', dict(phone=[(NOON, 'Hello')] * 2)),
                              ('quiet hours', dict(phone=[(month.START + dt.timedelta(hours=20), 'Hello')])),
                              ('two listings with one name', dict(names=('One', 'One'))),
                              ('app_desk ran 0 times, not 5', dict(plugs=True)),
                              ('grows without end', dict(sizes=[(100, 1, 1)] * 10 + [(2_000_000, 1, 1)]))):
            self.assertIn(wanted, self.report(**facts)[1])

    def test_the_shop_writes_down_each_change(self):
        world = month.World()
        world.now = NOON
        def call(method, path, data=None):
            return json.loads(world.open(Request('https://api.gumroad.com/v2/' + path, method=method, data=json.dumps(data).encode() if data else None)).read())
        call('POST', 'products/7/offer_codes', {'name': 'spring', 'amount_off': 20})
        self.assertEqual(call('GET', 'products/7/offer_codes')['offer_codes'][0]['percent_off'], 20)
        self.assertEqual(world.changes, [(NOON, 'POST', '7', 'offer_codes', ('amount_off', 'name'))])

    def test_a_stand_in_tells_its_line_once(self):
        log = collections.Counter()
        part = month.stand_in('app_desk', log)
        part.run(now=NOON)
        part.run(now=NOON)
        self.assertEqual((log['app_desk'], part.evening_line()), (2, 'app: kotha page ready 1'))
        part.mark_reported()
        self.assertEqual(part.evening_line(), '')


if __name__ == '__main__':
    unittest.main()
