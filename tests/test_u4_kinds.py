"""U4-A: the four kinds of video. Pictures are really drawn; ffmpeg is a fake (the real files are made by hand, see the summary)."""
import io
import tempfile
import unittest
from pathlib import Path

try:
    from PIL import Image, ImageChops
except ImportError:
    Image = None
import mockups
import short_hand


def workbook(folder, kind='debt'):
    """A real workbook from the builder that makes our products."""
    import deep_sheets
    import money_sheets
    col = lambda n, t='text': {'name': n, 'type': t}
    tabs = {'debt': ('Credit Card Debt Tracker', [
                ('Cards', [col('Card'), col('Starting Balance', 'money'), col('Interest Rate', 'number'), col('Minimum Payment', 'money')]),
                ('Card Payments', [col('Date', 'date'), col('Card'), col('Payment Amount', 'money'), col('Notes')]),
                ('Payoff Progress', [col('Card'), col('Total Paid', 'money'), col('Balance Left', 'money')])]),
            'budget': ('2027 Paycheck Budget', [
                ('Spending Log', [col('Date', 'date'), col('Store'), col('Category'), col('Amount', 'money')]),
                ('Category Plan', [col('Category'), col('Planned Amount', 'money'), col('Spent Amount', 'money')])])}[kind]
    spec = {'name': tabs[0], 'short_name': kind, 'listing': {'title': tabs[0]}, 'sheets': [{'name': n, 'columns': c, 'rows': []} for n, c in tabs[1]]}
    _book, design = deep_sheets.design(spec)
    design.pop('guide')
    return Path(folder) / money_sheets.build(design, str(folder), spec)[0]


class Hand(unittest.TestCase):
    def test_every_word_on_the_pages_can_be_written(self):
        import short_pages
        for slug in short_pages.FILLS:
            items = short_pages.fill(slug)
            self.assertGreater(len(items), 4, slug)
            for item in items:
                if item[0] == 'write':
                    self.assertTrue(short_hand.known(item[3]), item)
                self.assertTrue(40 <= item[1] <= 555 and 48 <= item[2] <= 720, (slug, item))      # on the page, under the title band
            self.assertTrue(short_pages.path(slug).is_file())

    def test_same_word_is_always_the_same_and_unknown_letters_stop(self):
        self.assertEqual(short_hand.strokes('Rent', 0, 0, 10, 2), short_hand.strokes('Rent', 0, 0, 10, 2))
        with self.assertRaises(ValueError):
            short_hand.strokes('5 €', 0, 0, 10)


class FakeFfmpeg:
    """Takes the raw pictures and writes a file, like the real one."""
    def __init__(self, command, stdin=None, **_other):
        self.command, self.stdin, self.target, self.got = command, self, command[-1], 0
        FakeFfmpeg.last = self

    def write(self, data):
        self.got += len(data)

    def close(self):
        Path(self.target).write_bytes(b'x' * 2048)

    def wait(self, timeout=None):
        return 0


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Clips(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import short_kinds
        cls.k = short_kinds
        cls.temp = tempfile.TemporaryDirectory()
        cls.debt = workbook(cls.temp.name)
        tips = [('Write it down', ['Gym 18:00', '- maybe later']), ('Give it a time', ['o Monday 8:00', '+ done']), ('Look once a week', ['# 1 2 3', '[x] Sunday', '> 40'])]
        cls.clips = {'sheet': short_kinds.SheetClip(cls.debt, 'debt', 'Watch the debt line go down', ['One line', 'It follows'], 'Link is on our page'),
                     'page': short_kinds.PageClip('habit-grid', 'habits', 'Colour one box a day', ['Three habits', 'Every day'], 'Free page'),
                     'before': short_kinds.BeforeClip(short_kinds.Page('week-planner'), ['milk', '-gym?', 'call Sam'], 'calendar', 'A clear week', ['Before', 'After'], 'Free page'),
                     'tips': short_kinds.TipsClip(tips, 'study', 'Three small steps', 'Save this for later')}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_size_length_and_the_end_leads_into_the_start(self):
        for name, clip in self.clips.items():
            first, last = clip.frame(0), clip.frame(clip.seconds - .01)
            self.assertEqual(first.size, (1080, 1920))
            self.assertTrue(12 <= clip.seconds <= 22, (name, clip.seconds))
            self.assertIsNone(ImageChops.difference(first, last).getbbox(), name)

    def test_nothing_important_under_the_buttons_of_the_apps(self):
        for name, clip in self.clips.items():
            for t in (0, clip.seconds * .3, clip.seconds * .8):
                diff = ImageChops.difference(clip.frame(t), clip.back).getbbox()
                self.assertGreaterEqual(diff[1], 220, (name, t))
                self.assertLessEqual(diff[3], 1512, (name, t))

    def test_something_moves_in_the_middle(self):
        for name, clip in self.clips.items():
            keys = {clip.key(i / 30) for i in range(int(clip.seconds * 30))}
            self.assertGreater(len(keys), 100, name)

    def test_the_sheet_counts_with_its_own_formulas(self):
        sheet = self.clips['sheet'].sheet
        totals = [round(s['total'], 2) for s in sheet.states]
        self.assertEqual(totals, sorted(totals, reverse=True))
        paid = [row[sheet.amount] for row in sheet.rows]
        self.assertAlmostEqual(totals[0] - totals[-1], sum(paid), places=1)
        with tempfile.TemporaryDirectory() as folder:
            up = self.k.Sheet(workbook(folder, 'budget'))
        self.assertAlmostEqual(up.states[-1]['total'], sum(r[up.amount] for r in up.rows), places=2)
        self.assertEqual(up.states[0]['total'], 0)

    def test_words_are_big_and_a_long_headline_stops(self):
        with self.assertRaises(ValueError):
            self.k.Clip('debt', [(0, 'a headline that never ends ' * 9)])
        self.assertGreaterEqual(self.k.MIN_WORDS, 64)

    def test_encode_has_no_sound_and_leaves_no_half_file(self):
        clip = self.clips['tips']
        target = Path(self.temp.name) / 'a.mp4'
        self.k.encode(clip, target, 'ffmpeg', fps=2, popen=FakeFfmpeg)
        self.assertIn('-an', FakeFfmpeg.last.command)
        self.assertEqual(FakeFfmpeg.last.got, 1080 * 1920 * 3 * int(round(clip.seconds * 2)))

        class Broken(FakeFfmpeg):
            def wait(self, timeout=None):
                return 1
        with self.assertRaises(RuntimeError):
            self.k.encode(clip, Path(self.temp.name) / 'b.mp4', 'ffmpeg', fps=1, popen=Broken)
        self.assertEqual([p.name for p in Path(self.temp.name).glob('*b.mp4')], [])

    def test_a_product_without_example_tab_keeps_the_page_video(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(self.k.for_pack(folder, 'Debt tracker'))
            (Path(folder) / 'x.xlsx').write_bytes(b'not a workbook')
            self.assertIsNone(self.k.for_pack(folder, 'Debt tracker'))
        clip = self.k.for_pack(self.debt.parent, 'Credit Card Debt Tracker')
        self.assertEqual(clip.texts()[0], 'Watch the debt line go down')


if __name__ == '__main__':
    unittest.main()
