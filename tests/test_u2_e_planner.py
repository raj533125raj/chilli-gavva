"""U2-E: planners and log books in the client's words, on both papers, with his logo and an ink-saving copy."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import order_build
import order_check
import order_files
import order_read

DAY = dt.date(2026, 12, 24)


class Planners(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def make(self, text, logo=''):
        order = order_read.read(text, DAY)
        self.assertEqual(order['service'], 'planner')
        built = order_build.build(order, self.home / 'out', DAY, logo=logo)
        return order, built, order_check.check(order, self.home / 'out', built, text)

    def test_five_wishes_are_proven(self):
        for text in ('Printable log book with columns time, dog, route, minutes. One page per day from 4 January 2027, for 40 days.',
                     'Printable weekly planner from 1 March 2027, 12 weeks, week starts on Sunday, sections goals, meals, to do. Letter paper.',
                     'Visitor log book pdf: name, company, time in, time out. 50 pages, no dates, A4', 'Cleaning checklist to print: kitchen, bathroom, beds, windows',
                     'A printable day planner from 1 June 2027, 40 days, with hours, top three and notes, called "My Calm Year", also a month overview'):
            order, built, result = self.make(text)
            self.assertEqual([r for r in result['rows'] + result['extra'] if not r['ok']], [], text)
            papers = order['spec']['papers']
            self.assertEqual(len(built['files']), 2 * len(papers), built['files'])
            self.assertEqual(sum('ink-saving' in f for f in built['files']), len(papers))

    def test_a_whole_year_has_every_day_once(self):
        import order_planner
        spec = order_read.read('Printable daily planner for 2027, A4, sections notes and tasks', DAY)['spec']
        plan = order_planner.schedule(dict(spec, start=dt.date.fromisoformat(spec['start'])))
        days = [entry[1] for entry in plan]
        self.assertEqual((len(days), len(set(days)), days[0], days[-1]), (365, 365, 'Friday, 1 January 2027', 'Friday, 31 December 2027'))

    def test_logo_is_on_the_cover_or_the_point_stays_open(self):
        text = 'Log book for our forklift, with our logo, A4'
        self.assertFalse(self.make(text)[2]['ok'])
        from PIL import Image
        for mode, name in (('RGBA', 'logo.png'), ('RGB', 'logo.jpg'), ('P', 'small.png')):
            Image.new(mode, (300, 120), 5 if mode == 'P' else (200, 40, 40, 128)[:len(mode)]).save(self.home / name)
            result = self.make(text, str(self.home / name))[2]
            self.assertEqual([r for r in result['rows'] + result['extra'] if not r['ok']], [], name)

    def test_a_broken_logo_is_an_error_in_words(self):
        (self.home / 'logo.png').write_bytes(b'no picture')
        try:
            result = self.make('Log book for our forklift, with our logo, A4', str(self.home / 'logo.png'))[2]
        except ValueError as exc:
            self.assertIn('logo', str(exc).lower())
        else:
            self.assertFalse(result['ok'])

    def test_no_name_of_ours_and_pictures(self):
        _order, built, _result = self.make('Cleaning checklist to print: kitchen, bathroom')
        import shutil
        pages = order_files.pdf_pages(self.home / 'out' / built['files'][0], [1, 3], 300)     # pictures only where Poppler is
        self.assertEqual(len(pages), 2 if shutil.which('pdftoppm') else 0)
        for name in built['files']:
            self.assertNotIn(b'Chilli', (self.home / 'out' / name).read_bytes())



if __name__ == '__main__':
    unittest.main()
