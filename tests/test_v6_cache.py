"""V6-B-1: finished test packs are kept safely."""
import copy
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

import test_cache

ROOT = Path(__file__).resolve().parents[1]


def _child(args):
    place, log = args
    os.environ['CHILLI_TEST'], os.environ[test_cache.PLACE] = '1', place

    def make(folder):
        with open(log, 'a') as handle:
            handle.write('made\n')
        time.sleep(.3)
        (folder / 'a.txt').write_text('x' * 1000)
        return 'a'
    files, value = test_cache.keep(['two at once'], make)
    return (files / 'a.txt').read_text() == 'x' * 1000 and value == 'a'


class CacheTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        patch = mock.patch.dict(os.environ, {'CHILLI_TEST': '1', test_cache.PLACE: str(self.home / 'kept')})
        patch.start()
        self.addCleanup(patch.stop)
        self.made = 0

    def make(self, folder):
        self.made += 1
        (folder / 'deep').mkdir()
        (folder / 'deep' / 'a.txt').write_text('hello')
        return {'name': 'a'}

    def code(self):
        root = self.home / 'code'
        (root / 'fonts').mkdir(parents=True)
        for name in ('builder_x.py', 'words.json', 'fonts/face.ttf'):
            (root / name).write_text('one')
        return root

    def test_only_settings_that_change_a_pack_are_in_its_name(self):
        name = test_cache.key(['x'])
        with mock.patch.dict(os.environ, {'CHILLI_PRODUCTS_DIR': '/one', 'CHILLI_MARKETING_DIR': '/two'}):
            self.assertEqual(test_cache.key(['x']), name)
        with mock.patch.dict(os.environ, {'CHILLI_NEW_SWITCH': 'on'}):
            self.assertNotEqual(test_cache.key(['x']), name)

    def test_the_same_recipe_is_made_once(self):
        first, value = test_cache.keep(['x', 1], self.make)
        second, again = test_cache.keep(['x', 1], self.make)
        self.assertEqual((first, value, self.made), (second, again, 1))
        test_cache.keep(['x', 2], self.make)
        self.assertEqual(self.made, 2)

    def test_changed_code_picture_or_text_makes_a_new_pack(self):
        root = self.code()
        test_cache.keep(['x'], self.make, root)
        for number, name in enumerate(('builder_x.py', 'words.json', 'fonts/face.ttf'), 2):
            (root / name).write_text('two ')
            test_cache.keep(['x'], self.make, root)
            test_cache.keep(['x'], self.make, root)
            self.assertEqual(self.made, number, name)
        (root / 'builder_new.py').write_text('')
        test_cache.keep(['x'], self.make, root)
        self.assertEqual(self.made, 5)

    def test_a_change_of_the_same_length_counts_too(self):
        root = self.code()
        before = test_cache.code_mark(root)
        (root / 'builder_x.py').write_text('eno')
        os.utime(root / 'builder_x.py', ns=(1, 1))
        self.assertNotEqual(before, test_cache.code_mark(root))

    def test_the_day_and_the_switches_count(self):
        before = test_cache.key(['x'])
        with mock.patch.dict(os.environ, {'CHILLI_SOMETHING': 'on'}):
            self.assertNotEqual(before, test_cache.key(['x']))
        self.assertEqual(before, test_cache.key(['x']))
        old = test_cache.surroundings()
        with mock.patch.object(test_cache, 'surroundings', return_value=old[:3] + ['2027-02-28'] + old[4:]):
            self.assertNotEqual(before, test_cache.key(['x']))

    def test_a_broken_copy_is_thrown_away(self):
        for number, harm in enumerate((lambda f: (f / 'deep' / 'a.txt').write_text('hellO'),
                                       lambda f: (f / 'deep' / 'a.txt').unlink(),
                                       lambda f: (f / 'more.txt').write_text('x'),
                                       lambda f: (f.parent / 'paper.json').write_text('{')), 2):
            files, _ = test_cache.keep(['x'], self.make)
            harm(files)
            files, _ = test_cache.keep(['x'], self.make)
            self.assertEqual((self.made, (files / 'deep' / 'a.txt').read_text(), (files / 'more.txt').exists()),
                             (number, 'hello', False))

    def test_a_failed_build_keeps_nothing(self):
        def fail(folder):
            (folder / 'half.txt').write_text('x')
            raise ValueError('no')
        with self.assertRaises(ValueError):
            test_cache.keep(['x'], fail)
        self.assertEqual([p.name for p in (self.home / 'kept').iterdir() if p.is_dir()], [])
        test_cache.keep(['x'], self.make)
        self.assertEqual(self.made, 1)

    def test_two_processes_at_once_make_one_pack(self):
        log = self.home / 'log'
        with multiprocessing.get_context('fork').Pool(2) as pool:
            good = pool.map(_child, [(str(self.home / 'kept'), str(log))] * 2, chunksize=1)
        self.assertEqual((good, log.read_text()), ([True, True], 'made\n'))

    def test_not_for_the_robot(self):
        with mock.patch.dict(os.environ, {'CHILLI_TEST': ''}):
            with self.assertRaises(test_cache.NotATest):
                test_cache.keep(['x'], self.make)
        users = [path.name for path in ROOT.glob('*.py') if path.name != 'test_cache.py'
                 and 'import test_cache' in path.read_text(encoding='utf-8')]
        self.assertEqual(users, [])
        for flow in (ROOT / '.github' / 'workflows').glob('*.yml'):
            self.assertNotIn(test_cache.PLACE, flow.read_text())

    def test_a_real_pack_is_the_same_and_the_copy_is_free(self):
        import product_builder
        import sys
        sys.path.insert(0, str(ROOT / 'tools'))
        import sell_proof
        spec = sell_proof.spec_for('sheets')
        untouched = copy.deepcopy(spec)
        real, one, two = (self.home / name for name in ('real', 'one', 'two'))
        name = product_builder.build_product(spec, 7, out_dir=str(real))
        self.assertEqual(name, test_cache.build_product(spec, 7, out_dir=str(one)))
        self.assertEqual(spec, untouched)
        self.assertEqual(sorted(test_cache.contents(real)), sorted(test_cache.contents(one)))
        texts = [p for p in test_cache.contents(real) if p.endswith(('.md', '.txt', '.json', '.png'))]
        self.assertTrue(texts)
        for path in texts:
            self.assertEqual((real / path).read_bytes(), (one / path).read_bytes(), path)
        (one / name / 'listing.md').write_text('broken by a test')
        with mock.patch.object(product_builder, 'build_product', side_effect=AssertionError('built again')):
            test_cache.build_product(spec, 7, out_dir=str(two))
        self.assertEqual((real / name / 'listing.md').read_bytes(), (two / name / 'listing.md').read_bytes())
        self.assertNotIn(str(self.home), json.dumps((two / name / 'README.md').read_text()))
        # Another number and another folder name: the same as a real one, without building again.
        three, four = self.home / 'three', self.home / 'four'
        product_builder.build_product(spec, 471, out_dir=str(three), folder_name='own-name')
        with mock.patch.object(product_builder, 'build_product', side_effect=AssertionError('built again')):
            self.assertEqual(test_cache.build_product(spec, 471, out_dir=str(four), folder_name='own-name'), 'own-name')
        self.assertEqual(test_cache.contents(three), test_cache.contents(four))
        self.assertIn('#471.', (four / 'own-name' / 'listing.md').read_text())

    def test_numbers_that_change_a_pack_are_kept_apart(self):
        import next_step
        import product_builder
        import resume_profiles
        asked = []

        def build(spec, number, out_dir=None, folder_name=None):
            asked.append(number)
            folder = Path(out_dir) / (folder_name or f'{number}-x')
            folder.mkdir(parents=True, exist_ok=True)
            return folder.name
        self.assertIn(57, resume_profiles.BY_ID)
        with mock.patch.object(product_builder, 'build_product', build):
            for number in (57, 5, 6, 58, 57):
                test_cache.build_product({'kind': 'x', 'short_name': 'x'}, number, out_dir=str(self.home / 'out'))
            self.assertEqual(asked, [57, test_cache.NUMBER, 58])
            with mock.patch.object(next_step, 'is_on', return_value=True):
                test_cache.build_product({'kind': 'x', 'short_name': 'x'}, 5, out_dir=str(self.home / 'out'))
        self.assertEqual(asked[-1], 5)

    def test_a_pack_that_hides_its_number_elsewhere_is_built_for_real(self):
        import product_builder
        asked = []

        def build(spec, number, out_dir=None, folder_name=None):
            asked.append(number)
            folder = Path(out_dir) / (folder_name or f'{number}-x')
            folder.mkdir(parents=True)
            (folder / 'guide.txt').write_text(f'number {number}')
            return folder.name
        with mock.patch.object(product_builder, 'build_product', build):
            name = test_cache.build_product({'kind': 'x', 'short_name': 'x'}, 5, out_dir=str(self.home / 'out'))
        self.assertEqual(asked, [test_cache.NUMBER, 5])
        self.assertEqual((self.home / 'out' / name / 'guide.txt').read_text(), 'number 5')


class Through(unittest.TestCase):
    def test_the_robots_own_steps_share_and_the_real_builder_comes_back(self):
        import product_builder
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {'CHILLI_TEST': '1', test_cache.PLACE: home + '/kept'}):
            built = []

            def real(spec, approval_id, out_dir=None, folder_name=None):
                built.append(approval_id)
                folder = Path(out_dir) / (folder_name or f"{approval_id}-{spec['short_name']}")
                folder.mkdir(parents=True)
                (folder / 'listing.md').write_text(f'Draft {approval_id}')
                return folder.name
            with mock.patch.object(product_builder, 'build_product', real):
                with test_cache.through():
                    names = [product_builder.build_product({'short_name': 'plan'}, number, out_dir=home + '/out') for number in (4, 5)]
                    names.append(product_builder.build_product({'short_name': 'plan'}, 6, home + '/out', folder_name='own'))
                self.assertIs(product_builder.build_product, real)
            self.assertEqual(names, ['4-plan', '5-plan', 'own'])
            self.assertEqual([(Path(home) / 'out' / name / 'listing.md').read_text() for name in names], ['Draft 4', 'Draft 5', 'Draft 6'])
            self.assertEqual(built, [test_cache.NUMBER])


class PagesReadOnce(unittest.TestCase):
    def test_every_different_page_is_read_and_a_refused_page_stays_refused(self):
        import selltest_site
        real, read = selltest_site.public_check, []

        def check(text):
            read.append(text)
            real(text)
        bad = '<p>Only ' + chr(36) + '9 today</p>'
        with mock.patch.object(selltest_site, 'public_check', check), test_cache.pages_read_once():
            for _again in range(3):
                selltest_site.public_check('<p>Weekly page</p>')
                selltest_site.public_check('<p>Weekly page.</p>')
                with self.assertRaises(ValueError):
                    selltest_site.public_check(bad)
        self.assertEqual(read, ['<p>Weekly page</p>', '<p>Weekly page.</p>', bad, bad, bad])


if __name__ == '__main__':
    unittest.main()
