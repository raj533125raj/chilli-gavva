"""R1-PATH-A: held packs never stop the good pack behind them; the 2-a-day cap and every check stay."""
import datetime as dt
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import guardrails
import gumroad_autolist as auto
import owner_todo
import ready_queue
import sell_ready
import selltest
import store_kits
import test_cache
import tg_listed
from gumroad_api import APIError
from listing_builder import Listing, PROFILE

NOW = dt.datetime(2026, 12, 22, 7, tzinfo=dt.timezone.utc)
NAMES = ['Budget Workbook', 'Pet Care Log', 'Invoice Register', 'Study Timetable', 'Chore Chart', 'Garden Journal',
         'Travel Checklist', 'Reading Diary']


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


class Shelf(unittest.TestCase):
    """Real choices() selection over pack folders; only the slow quality engines are replaced."""
    COUNT = 6

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.products = Path(temp.name) / 'products'
        self.db = str(Path(temp.name) / 'robot.db')
        self.messages = []
        self.packs = {}
        guardrails.connect(self.db).close()
        for aid in range(1, self.COUNT + 1):
            folder = self.products / 'upload' / f'{aid}-pack'
            folder.mkdir(parents=True)
            for name in ('product.zip', 'listing.txt', 'cover.png', PROFILE):
                (folder / name).write_text('x')
            self.packs[aid] = Listing(aid, folder, NAMES[aid - 1], '<p>Checked files</p>', 100, 'usd', ('budget',),
                                      folder / 'product.zip', folder / 'cover.png', 'sheets', 'Real files')
            with guardrails.connect(self.db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft','Pack','{}','approved')", (aid,))
        self.held, self.broken = set(), set()
        self.client = Mock()
        self.client.list_products.return_value = []
        self.client.create_product.side_effect = lambda **kw: {
            'id': kw['permalink'], 'short_url': 'https://gumroad.com/l/' + kw['permalink']}

        def build(path, *a):
            aid = int(Path(path).name.split('-')[0])
            if aid in self.broken:
                raise ValueError('Listing text virigindi: x')
            return self.packs[aid]

        def candidates(db=None, products=None, now=None, include=None):
            return [{'id': a, 'folder': f'{a}-pack'} for a in sorted(include or self.packs) if a in self.packs]
        for target, name, value in (
                (store_kits, 'gumroad_product_type', Mock(return_value='sheets')),
                (store_kits, 'parse_listing_file', Mock(return_value={})),
                (__import__('product_builder'), 'is_held', lambda aid, db=None: False),   # fixture ids 4 and 6 are real owner holds
                (selltest, 'candidates', candidates), (selltest, 'start_listed', Mock()),
                (auto.listing_builder, 'build', build), (auto, 'final_buyer_check', Mock()),
                (auto, 'truth_hold', lambda pack, *a: ['same title as another listing'] if pack.aid in self.held else [])):
            self.enterContext(patch.object(target, name, value))
        self.enterContext(patch('gumroad_samples.choices', return_value=[]))
        self.enterContext(patch('gumroad_bundles.choices', return_value=[]))
        self.enterContext(patch.object(auto, '_ensure_profiles'))
        self.enterContext(patch('shop_pictures.before_publish'))   # T3-A-1: fake packs here have no pictures; that gate has its own tests
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)

    def go(self, now=NOW, **kw):
        return auto.run(self.db, self.products, now, self.client, self.messages.append, **kw)


class HeldPacks(Shelf):
    def test_first_five_held_sixth_is_listed(self):
        self.held = {1, 2, 3, 4, 5}
        self.assertEqual(self.go(), [6])
        self.assertEqual(self.client.create_product.call_count, 1)

    def test_two_a_day_cap_holds_with_held_packs_between(self):
        self.held = {1, 3}
        self.assertEqual(self.go(), [2, 4])
        self.assertEqual(self.go(), [])
        self.assertEqual(self.client.enable.call_count, 2)
        self.assertEqual(self.go(NOW + dt.timedelta(days=1)), [5, 6])

    def test_same_title_as_live_listing_moves_on_to_the_next_pack(self):
        self.client.list_products.return_value = [
            {'id': 'live', 'name': n, 'published': True} for n in NAMES[:5]]
        self.assertEqual(self.go(), [6])

    def test_all_held_stops_and_says_the_one_reason(self):
        self.held = set(self.packs)
        self.assertEqual(self.go(), [])
        self.client.upload_file.assert_not_called()
        self.assertEqual(ready_queue.why_not_listed(self.db, NOW), '6 packs title same undi')
        self.assertEqual(ready_queue.log_line(self.db, NOW), 'Autolist: listed 0/2 - 6 packs title same undi')
        self.assertIn('0 (ee roju, max 2) — 6 packs title same undi', auto.status(self.db, self.products, NOW))
        self.assertLessEqual(len(auto.status(self.db, self.products, NOW).splitlines()), 5)

    def test_long_held_row_is_bounded_and_the_next_run_starts_with_untried_packs(self):
        self.held = {1, 2, 3, 4, 5}
        with patch.object(auto, 'MAX_HELD', 4):
            self.assertEqual(self.go(), [])
            self.assertEqual(self.go(), [6])

    def test_pack_whose_text_fails_is_counted_not_hidden(self):
        self.broken = set(self.packs)
        self.assertEqual(self.go(), [])
        self.assertEqual(ready_queue.why_not_listed(self.db, NOW), '6 packs listing text sari ledu')

    def test_named_pack_is_found_behind_the_first_two(self):
        self.assertEqual(self.go(only_id=5), [5])


class Reasons(Shelf):
    def why(self):
        return ready_queue.why_not_listed(self.db, NOW)

    def test_each_silent_stop_has_its_own_words(self):
        self.assertIn('inka run avvaledu', self.why())
        auto.put('autolist_started', auto.local_day(NOW), self.db)
        self.assertIn('madhyalo aagindi', self.why())
        self.client.list_products.side_effect = APIError('API timeout leda network ledu')
        self.go()
        self.assertIn('Gumroad list chadavaledu', self.why())
        auto.put('enabled', False, self.db)
        self.assertEqual(self.why(), 'Autolist OFF lo undi')
        auto.put('probe', {'ok': False, 'reason': 'token ledu: GitHub secret X'}, self.db)
        self.assertEqual(self.why(), 'Gumroad test OK kaaledu: token ledu')
        auto.put('owner_off', True, self.db)
        self.assertEqual(self.why(), '/autolist meeru OFF chesaru')
        guardrails.set_paused(True, self.db)
        self.assertEqual(self.why(), 'robot pause lo undi')

    def test_failed_tries_use_the_slots_and_say_so(self):
        self.client.upload_file.side_effect = APIError('API request fail ayindi', 500)
        self.go()
        self.assertEqual(self.why(), '2 pack try fail ayyindi: API request fail ayindi')

    def test_nothing_to_explain_after_a_listing(self):
        self.go()
        self.assertEqual(self.why(), '')

    def test_empty_shelf(self):
        with patch.object(sell_ready, 'find_all_ready_packs', return_value=[]):
            self.go()
        self.assertEqual(self.why(), 'kotha ready pack ledu')


class Unclear(Shelf):
    def row(self, state='uncertain', pid=None, aid=1, day='2026-12-20', url=None):
        with auto.connect(self.db) as conn:
            conn.execute('INSERT OR REPLACE INTO gumroad_attempts VALUES(?,1,?,?,?,?,?,?)',
                         (aid, day, state, pid, url, 'sheets', NAMES[aid - 1]))

    def product(self, aid=1, published=True, **extra):
        item = dict({'id': f'p{aid}', 'name': NAMES[aid - 1], 'custom_permalink': f'pack-{aid}', 'published': published,
                     'short_url': f'https://gumroad.com/l/pack-{aid}'}, **extra)
        self.client.list_products.return_value = self.client.list_products.return_value + [item]
        self.client.get_product.return_value = item

    def settle(self, now=NOW):
        return auto.settle_unclear(self.db, self.products, now, self.client)

    def only_reads(self):
        for name in ('create_product', 'enable', 'disable', 'delete', 'upload_file'):
            getattr(self.client, name).assert_not_called()

    def test_live_product_is_recorded_as_listed(self):
        self.row()
        self.product()
        self.assertEqual(self.settle(), [1])
        self.only_reads()
        self.assertEqual(auto.records(self.db)[1]['state'], 'listed')
        self.assertTrue(tg_listed.is_listed(1, self.db))

    def test_draft_is_retried_as_the_same_product(self):
        self.row()
        self.product(published=False)
        auto.put('upload_digest_1', hashlib.sha256(b'x').hexdigest(), self.db)
        self.assertEqual(self.settle(), [1])
        self.only_reads()
        self.assertIn(1, self.go())
        self.assertNotIn('pack-1', [c.kwargs['permalink'] for c in self.client.create_product.call_args_list])
        self.client.enable.assert_any_call('p1')

    def test_absent_needs_two_full_checks_six_hours_apart(self):
        self.row()
        self.assertEqual(self.settle(), [])
        self.assertEqual(self.settle(NOW + dt.timedelta(hours=5)), [])
        self.assertEqual(self.settle(NOW + dt.timedelta(hours=7)), [1])
        self.assertEqual(auto.records(self.db)[1]['state'], 'failed')
        self.only_reads()

    def test_two_matches_are_one_owner_row_and_other_packs_go_on(self):
        self.row()
        self.product()
        self.product(id='second')
        self.assertEqual(self.settle(), [])
        rows = [i for i in owner_todo.items(self.db, NOW) if i['kind'] == 'unclear']
        self.assertEqual([i['key'] for i in rows], ['1'])
        self.client.list_products.return_value = []
        self.assertEqual(self.go(), [2, 3])
        import tg_todo
        self.assertIn('teesesanu', tg_todo.handle('Todo done unclear 1', {'db_path': self.db, 'now': NOW})['text'])
        self.assertEqual(auto.records(self.db)[1]['state'], 'disabled')
        self.assertFalse([i for i in owner_todo.items(self.db, NOW) if i['kind'] == 'unclear'])

    def test_api_down_keeps_waiting_and_fresh_working_row_is_not_touched(self):
        self.row()
        self.client.list_products.side_effect = APIError('down', 500)
        self.assertEqual(self.settle(), [])
        self.assertEqual(auto.records(self.db)[1]['state'], 'uncertain')
        self.client.list_products.side_effect = None
        self.row('working')
        self.product()
        self.assertEqual(self.settle(), [])
        self.assertEqual(self.settle(NOW + dt.timedelta(hours=2)), [1])

    def test_owner_unlisted_pack_is_never_relisted_by_the_robot(self):
        self.row(pid='p1', url='https://gumroad.com/l/pack-1')
        self.product(published=False)
        self.settle()
        self.assertEqual(auto.records(self.db)[1]['state'], 'disabled')

    def test_switch_comes_back_after_the_result_is_clear(self):
        self.row()
        self.product()
        auto.put('enabled', False, self.db)
        auto.put('probe', {'ok': False, 'reason': 'x', 'at': NOW.isoformat()}, self.db)
        with patch.object(auto, 'configured_token', return_value='fixture'), \
                patch.object(auto, 'probe', side_effect=lambda db, *a: auto.put('probe', {'ok': True}, db) or True):
            self.assertTrue(auto.maybe_start(self.db, self.products, NOW, self.client, self.messages.append))
        self.assertTrue(auto.enabled(self.db))


class ProbeLink(Shelf):
    def test_probe_never_uses_a_live_packs_own_link(self):
        self.client.get_product.side_effect = lambda pid: {'id': pid, 'published': False}
        self.assertTrue(auto.probe(self.db, self.products, NOW, self.client, self.messages.append))
        self.assertTrue(self.client.create_product.call_args.kwargs['permalink'].startswith('probe-'))


if __name__ == '__main__':
    unittest.main()
