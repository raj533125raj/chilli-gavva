"""Plug points for the parallel jobs T1-T4: a new module is used as soon as its file exists, and a problem in it
never stops today's listings, the product pages or the simple builders."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

import gumroad_autolist as auto
import listed_site
import product_builder
import test_cache
from gumroad_api import APIError
from tests.test_r1_a_listing_flow import Shelf


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


def plug(name, **functions):
    """A fake plug-in module, removed again after the test."""
    module = types.ModuleType(name)
    for key, value in functions.items():
        setattr(module, key, value)
    return patch.dict(sys.modules, {name: module})


def missing(*names):
    """The module file does not exist (also when a job's branch already brought it)."""
    return patch.dict(sys.modules, {name: None for name in names})


class Listing(Shelf):
    COUNT = 3

    def go_quiet(self):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            done = self.go()
        return done, shown.getvalue()

    def test_pictures_are_on_the_draft_before_it_goes_live(self):
        order = []
        self.client.enable.side_effect = lambda pid: order.append(('enable', pid))
        with plug('shop_pictures', run=Mock(),
                  before_publish=lambda client, pid, pack, db, products: order.append(('pictures', pid))):
            self.assertEqual(self.go_quiet()[0], [1, 2])
        self.assertEqual(order, [('pictures', 'pack-1'), ('enable', 'pack-1'), ('pictures', 'pack-2'), ('enable', 'pack-2')])

    def test_no_pictures_means_it_stays_a_draft_today(self):
        refuse = Mock(side_effect=APIError('Photo pettaledu', 403))
        with plug('shop_pictures', run=Mock(), before_publish=refuse, covers_of=lambda product: []):
            self.assertEqual(self.go_quiet()[0], [])
        self.client.enable.assert_not_called()
        self.assertEqual({row['state'] for row in auto.records(self.db).values()}, {'failed'})
        self.assertTrue(auto.enabled(self.db))                  # a token without the picture right never stops the shop

    def test_one_picture_is_enough_and_a_slow_store_is_asked_twice(self):
        slow = Mock(side_effect=[APIError('square picture ledu'), None, APIError('x'), APIError('Store lo pictures 1/4')])
        with plug('shop_pictures', run=Mock(), before_publish=slow, covers_of=lambda product: [('c1', 'u')]):
            done, shown = self.go_quiet()
        self.assertEqual(done, [1, 2])
        self.assertEqual(slow.call_count, 4)
        self.assertEqual(shown.count('are not complete'), 1)

    def test_the_second_try_goes_live_even_without_a_picture(self):
        """A pack has two tries in all: a picture trouble that lasts must not keep good packs off the shop (18-22 Dec)."""
        self.client.get_product.side_effect = lambda pid: {'id': pid, 'short_url': 'https://gumroad.com/l/' + pid}
        with plug('shop_pictures', run=Mock(), before_publish=Mock(side_effect=APIError('Photo pettaledu', 500)),
                  covers_of=lambda product: []):
            self.assertEqual(self.go_quiet()[0], [])
            with auto.connect(self.db) as conn:                 # the next day
                conn.execute("UPDATE gumroad_attempts SET day='2026-01-01'")
                conn.execute('DELETE FROM gumroad_daily')
            self.assertEqual(self.go_quiet()[0], [1, 2])

    def test_daily_plugs_run_once_and_a_broken_one_never_stops_the_listings(self):
        upgrade, page = Mock(side_effect=ValueError('x')), Mock()
        with plug('file_upgrade', run=upgrade), plug('shop_page', run=page), missing('shop_pictures'):
            done, shown = self.go_quiet()
        self.assertEqual(done, [1, 2])
        self.assertEqual((upgrade.call_count, page.call_count), (1, 1))
        self.assertIs(upgrade.call_args.args[3], self.client)
        self.assertEqual(shown.count('Plug-in file_upgrade: skipped (ValueError)'), 1)

    def test_without_the_files_everything_works_as_before(self):
        with missing(*auto.DAILY_PLUGS):
            self.assertEqual(self.go_quiet(), ([1, 2], ''))


class Builders(unittest.TestCase):
    PLACES = (('deep_sheets', 'build_sheets', product_builder._build_sheets),
              ('deep_planner', 'build_planner', product_builder._build_planner),
              ('deep_notion', 'build_notion', product_builder._build_notion),
              ('deep_docs', 'build_resume', product_builder._build_resume))

    def test_the_richer_builder_is_used_when_it_answers(self):
        for module, function, build in self.PLACES:
            with self.subTest(module), plug(module, **{function: lambda folder, spec: (['deep.file'], ['Open it.'])}):
                self.assertEqual(build('/nowhere', {'short_name': 'x'}), (['deep.file'], ['Open it.']))

    def test_none_or_no_file_keeps_the_simple_builder(self):
        spec = {'short_name': 'simple', 'name': 'Simple', 'instructions': [], 'listing': {'title': 'Simple'},
                'sheets': [{'name': 'Log', 'columns': [{'name': 'Item', 'type': 'text', 'options': []}], 'rows': [['a']]}]}
        for state in (missing('deep_sheets'), plug('deep_sheets', build_sheets=lambda folder, spec: None)):
            with state, tempfile.TemporaryDirectory() as temp:
                files, _steps = product_builder._build_sheets(temp, spec)
                self.assertEqual(files, ['simple.xlsx'])
                self.assertTrue((Path(temp) / 'simple.xlsx').is_file())

    def test_a_missing_part_inside_the_new_module_is_not_hidden(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / 'deep_sheets.py').write_text('import a_module_that_does_not_exist\n')
            sys.modules.pop('deep_sheets', None)
            with patch.object(sys, 'path', [temp] + sys.path), self.assertRaises(ModuleNotFoundError):
                product_builder._build_sheets(temp, {'short_name': 'x'})
            sys.modules.pop('deep_sheets', None)


class Site(unittest.TestCase):
    def test_extra_pages_and_their_links(self):
        seen = []
        with plug('site_extras', build=lambda *a: seen.append(('build', len(a))) or ['https://x.example/tools/'],
                  after_render=lambda *a: seen.append(('after', len(a)))):
            self.assertEqual(listed_site._extras('build', 1, 2, 3, 4, 5), ['https://x.example/tools/'])
            listed_site._extras('after_render', 1, 2, 3, 4, 5)
        self.assertEqual(seen, [('build', 5), ('after', 5)])

    def test_a_broken_or_missing_extra_never_stops_the_site(self):
        with self.assertLogs('listed_site', 'WARNING'), plug('site_extras', build=Mock(side_effect=ValueError('x'))):
            self.assertIsNone(listed_site._extras('build'))
        with missing('site_extras'):
            self.assertIsNone(listed_site._extras('build'))


if __name__ == '__main__':
    unittest.main()
