"""A shop with more packs than before: finished pack reports stay, and one product link cleans one title only."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import guardrails
import product_qa_deep
import sell_ready
import tg_listed


class ReportsStay(unittest.TestCase):
    def setUp(self):
        sell_ready.clear_cache()
        self.addCleanup(sell_ready.clear_cache)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.packs = []
        for number in range(300):
            pack = self.root / 'upload' / f'{number}-pack'
            pack.mkdir(parents=True)
            (pack / 'listing.txt').write_text(f'Title: {number}\n')
            self.packs.append(pack)
        (self.root / 'marketing').mkdir()

    def walk(self):
        return [sell_ready.evaluate_pack(pack, self.root / 'marketing') for pack in self.packs]

    def test_a_second_walk_over_300_packs_checks_nothing_again(self):
        made = lambda pack, base=None: {'name': Path(pack).name, 'list': []}
        with patch.object(sell_ready, '_evaluate_pack_uncached', side_effect=made) as check:
            first = self.walk()
            self.assertEqual(check.call_count, 300)
            self.assertEqual(self.walk(), first)
            self.assertEqual(check.call_count, 300)
            (self.packs[7] / 'listing.txt').write_text('Title: changed since\n')
            self.walk()
            self.assertEqual(check.call_count, 301)       # a changed pack is always checked again
            self.walk()[3]['list'].append('mine')
            self.assertEqual(self.walk()[3]['list'], [])   # nobody can change the kept report


class OneLink(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'a.db')
        with guardrails.connect(self.db) as conn:
            conn.executemany("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')",
                             [(number, f'Draft: Budget Planner {number} (v2)') for number in range(1, 41)])
        for number in range(1, 41):
            self.assertTrue(tg_listed.set_listed(number, f'https://gumroad.com/l/pack-{number}', self.db)['ok'])

    def test_the_answer_is_the_same_as_from_the_whole_list(self):
        whole = {item['id']: item for item in tg_listed.all_listed(self.db)}
        self.assertEqual(len(whole), 40)
        self.assertEqual(tg_listed.listed_ids(self.db), sorted(whole))
        for number in (1, 17, 40, '17'):
            self.assertEqual(tg_listed.get_listed(number, self.db), whole[int(number)])
        self.assertIsNone(tg_listed.get_listed(41, self.db))
        self.assertFalse(tg_listed.is_listed(41, self.db))

    def test_one_title_is_cleaned_for_one_link_and_none_for_the_numbers(self):
        with patch.object(tg_listed, 'clean_title', side_effect=str) as clean:
            tg_listed.get_listed(40, self.db)
            self.assertEqual(clean.call_count, 1)
            tg_listed.listed_ids(self.db)
            self.assertEqual(clean.call_count, 1)


class PicturesOnce(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        product_qa_deep._SEEN_PICTURES.clear()

    def test_a_good_picture_is_opened_once_and_a_changed_or_broken_one_again(self):
        from PIL import Image
        path = self.root / 'cover.png'
        Image.new('RGB', (800, 720), 'white').save(path)
        with patch.object(product_qa_deep, '_open_picture', side_effect=product_qa_deep._open_picture) as opened:
            for _ in range(3):
                self.assertEqual(product_qa_deep._read_png_dimensions_and_pixels(str(path)), ((800, 720), True, None))
            self.assertEqual(opened.call_count, 1)
            picture = Image.new('RGB', (800, 720), 'white')
            picture.putpixel((5, 5), (0, 0, 0))
            picture.save(path)
            self.assertEqual(product_qa_deep._read_png_dimensions_and_pixels(str(path)), ((800, 720), False, None))
            path.write_bytes(b'broken')
            for _ in range(2):
                size, _, error = product_qa_deep._read_png_dimensions_and_pixels(str(path))
                self.assertIsNone(size)
                self.assertIn(str(path), error)
            self.assertEqual(opened.call_count, 4)
            self.assertTrue(product_qa_deep._read_png_dimensions_and_pixels(str(self.root / 'missing.png'))[2])


if __name__ == '__main__':
    unittest.main()
