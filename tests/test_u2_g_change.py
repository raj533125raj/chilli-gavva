"""U2-G: change wishes in the client's words alter the order, and the proof looks for the changed points."""
import datetime as dt
import tempfile
import unittest

import order_build
import order_change
import order_check
import order_read
from tests.test_u2_d_resume import PEOPLE

DAY = dt.date(2026, 12, 24)
SHEET = 'Excel for my orders: date, customer, item, quantity, price, status (new, sent). One tab for stock too, totals per month.'
PLAN = 'Printable garden planner, one page per week from 1 March 2027, 6 weeks, sections weather, planted, harvest, to do. A4'


class Changes(unittest.TestCase):
    def prove(self, text, *changes, left=(), service=''):
        order = order_read.read(text, DAY, service)
        for change in changes:
            self.assertEqual(order_change.apply(order, change, DAY), list(left), change)
        numbers = [r['n'] for r in order['reqs']]
        self.assertEqual(len(numbers), len(set(numbers)))
        source = '\n'.join((text,) + changes)
        with tempfile.TemporaryDirectory() as temp:
            built = order_build.build(order, temp, DAY)
            result = order_check.check(order, temp, built, source)
        bad = [r['text'] + ': ' + r['where'] for r in result['rows'] + result['extra'] if not r['ok']]
        return order, bad

    def names(self, order):
        return {t['name']: [c['name'] for c in t['columns']] for t in order['spec']['tabs']}

    def test_columns_and_tabs(self):
        order, bad = self.prove(SHEET, 'Please add a column phone and a column notes to orders. Rename customer to buyer. Remove the column quantity.',
                                'rename the tab Stock to Shelf; colour green; amounts in euro; add a tab Suppliers with name, email, phone')
        names = self.names(order)
        self.assertEqual(names['Orders'], ['Date', 'buyer', 'Item', 'Price', 'Status', 'Phone', 'Notes'])
        self.assertIn('Shelf', names)
        self.assertEqual(names['Suppliers'], ['Name', 'Email', 'Phone'])
        self.assertEqual((order['spec']['colour'], order['spec']['currency']), ('green', '€'))
        self.assertEqual(bad, [])

    def test_an_unclear_change_stays_open(self):
        order, bad = self.prove(SHEET, 'make it dance a bit', left=['make it dance a bit'])
        self.assertEqual(len(bad), 1)
        self.assertIn('dance', bad[0])

    def test_planner(self):
        order, bad = self.prove(PLAN, 'Add a section watering, remove harvest, rename planted to sown, US Letter instead, start on 5 April 2027, title "My Green Year"')
        self.assertEqual([s['heading'] for s in order['spec']['pages'][0]['sections']], ['Weather', 'sown', 'To do', 'Watering'])
        self.assertEqual((order['spec']['papers'], order['spec']['start'], order['spec']['title']), (['Letter'], '2027-04-05', 'My Green Year'))
        self.assertEqual(bad, [])

    def test_resume(self):
        order, bad = self.prove(PEOPLE[0], 'Replace Receptionist with Front desk assistant. My phone: 555-0199. Remove Welsh. Skills: stock lists. A4 please', service='resume')
        import order_resume
        text = '\n'.join(order_resume.lines(order['spec']['person']))
        for word in ('Front desk assistant', '555-0199', 'Stock lists', 'Booking software'):
            self.assertIn(word, text)
        for word in ('Welsh', '555-0144', 'Receptionist'):
            self.assertNotIn(word, text)
        self.assertEqual((order['spec']['paper'], bad), ('A4', []))


if __name__ == '__main__':
    unittest.main()
