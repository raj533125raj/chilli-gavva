"""Y2-D-2: guards of pins, channel posts, upload kits and quality checks that no test watched (found by tools/test_mutants.py).

No network, no real clock, no real shop."""
import json
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from PIL import Image

import auto_approve
import claim_check
import gumroad_autolist as auto
import gumroad_handoff
import gumroad_offers
import gumroad_sales
import listing_lint
import listing_truth
import live_check
import pinterest_api
import product_builder
import product_repair
import public_channel
import public_export
import qa_checklist
import sell_ready
import state_store
import truth_check
from tests.u6_store import NOW, Shop


class Pins(Shop):
    def client(self):
        return pinterest_api.Client('fixture', 'board', lambda *a, **k: self.fail('nothing may leave'))

    def test_a_pin_with_a_price_or_a_secret_is_never_sent(self):
        picture = self.root / 'pin.png'
        Image.new('RGB', (80, 100)).save(picture)
        for money, secret in ((True, []), (None, ['found'])):
            with mock.patch.object(sell_ready, 'check_money_text', return_value=money), mock.patch('secret_guard.scan_text', return_value=secret):
                with self.assertRaisesRegex(pinterest_api.APIError, 'safe kaadu'):
                    self.client().create_pin('Planner', 'Files', 'https://gumroad.com/l/planner', picture)

    def test_pictures_with_a_known_problem_are_not_pinned(self):
        import pin_ready
        import post_planner
        import tg_listed
        self.products.mkdir(parents=True, exist_ok=True)
        picture = self.products / 'pin.png'
        Image.new('RGB', (80, 100)).save(picture)
        self.add(1, 'Planner', listed=False)
        link = 'https://gumroad.com/l/planner'
        tg_listed.set_listed(1, link, self.db, NOW)
        row = dict(day=1, date=auto.local_day(NOW), channel='pinterest', status='todo', ready=True, title='Planner', description='Files',
                   link=link, asset=str(picture), pack_id='1-planner')
        post_planner.save_plan([row], post_planner.plan_path_for(self.products))
        (self.products / pin_ready.META_FILE).write_text(json.dumps({'pins': [dict(row, file='pin.png')]}))
        env, client = {'PINTEREST_ACCESS_TOKEN': 'fixture', 'PINTEREST_BOARD_ID': 'board'}, mock.Mock()
        client.create_pin.return_value = 'pin-1'
        for problems, count in ((['blurred'], 0), ([], 1)):
            with mock.patch.object(post_planner, 'refresh_ready_plan'), mock.patch.object(pin_ready, 'check_pins', return_value=problems):
                pinterest_api.run(self.db, self.products, NOW, env, client, lambda text: True)
            self.assertEqual(client.create_pin.call_count, count)

    def test_a_board_that_may_exist_already_is_not_made_twice(self):
        client = self.client()
        writes = []
        def answer(method, path, data=None):
            if method == 'POST':
                writes.append(path)
                raise pinterest_api.APIError('lost')          # no status: nobody knows whether it was made
            return {'items': []}
        client._request = answer
        for _ in range(2):
            with self.assertRaises(pinterest_api.APIError):
                client.ensure_board('meals', self.db)
        self.assertEqual(len(writes), 1)


class Channel(Shop):
    def setUp(self):
        super().setUp()
        self.products.mkdir(parents=True, exist_ok=True)
        self.link = 'https://gumroad.com/l/one'
        self.sent = []

    def post(self, size, money=None, secret=()):
        Image.new('RGB', (size, 300)).save(self.products / 'cover.png')
        with public_channel.connect(self.db) as conn:
            conn.execute('DELETE FROM channel_posts')
            conn.execute("INSERT INTO channel_posts(channel,product,aid,caption,cover,state) VALUES('@shop_packs','" + 'a' * 64 + "',1,?,'cover.png','pending')",
                         ('One\nTwo\nThree\n' + self.link,))
        self.sent.clear()
        with mock.patch.object(public_channel, 'username', return_value='@shop_packs'), mock.patch('channel_plan.product_allowed', return_value=True), \
                mock.patch.object(public_channel.auto, 'records', return_value={1: {'state': 'listed', 'url': self.link}}), \
                mock.patch.object(sell_ready, 'check_money_text', return_value=money), mock.patch('secret_guard.scan_text', return_value=list(secret)), \
                mock.patch('cycle_safety.paused', return_value=False):
            public_channel.run(self.db, self.products, NOW, lambda *a: self.sent.append(a) or True)
        return len(self.sent)

    def test_only_clean_words_and_a_picture_of_100_points_go_out(self):
        self.assertEqual(self.post(100), 1)
        self.assertEqual(self.post(99), 0)
        self.assertEqual(self.post(100, money='x'), 0)
        self.assertEqual(self.post(100, secret=['x']), 0)


class Sales(Shop):
    def test_a_free_sale_counts_as_zero_and_an_odd_price_as_unknown(self):
        self.add(1, 'One')
        client = mock.Mock()
        client.list_sales.return_value = {'sales': [
            {'id': key, 'product_id': 'p1', 'created_at': '2026-12-24T01:00:00Z', 'price': price, 'currency': 'usd'}
            for key, price in (('a', 0), ('b', 1), ('c', -1), ('d', '5'))]}
        gumroad_sales.watch(self.db, now=NOW, client=client, send=lambda text: True)
        with auto.connect(self.db) as conn:
            found = dict(conn.execute('SELECT g.sale_id,s.amount FROM gumroad_sales g JOIN sales s ON s.id=g.ledger_id'))
        self.assertEqual(found, {'a': 0, 'b': .01, 'c': None, 'd': None})

    def test_a_ledger_that_cannot_be_read_proves_nothing(self):
        self.assertIs(gumroad_sales._telegram_works_since('2026-12-01', str(self.root / 'empty.db')), False)

    def test_a_pack_for_the_smallest_price_still_gets_its_launch_offer(self):
        asked = []
        for price in (0, 1):
            pack = types.SimpleNamespace(aid=1, price=price, sample_parent=None, pack=self.root)
            with mock.patch.object(auto, 'choices', return_value=[pack]), mock.patch.object(auto, 'records', return_value={1: {'state': 'listed'}}), \
                    mock.patch('tg_listed.all_listed', return_value=[{'id': 1, 'listed_ts': '2026-12-24T00:00:00Z'}]), \
                    mock.patch.object(gumroad_offers.json, 'loads', side_effect=lambda text, load=json.loads: (asked.append(price) or {}) if text == '[7]' else load(text)):
                (self.root / gumroad_offers.listing_builder.PROFILE).write_text('[7]')
                gumroad_offers.sync(self.db, self.products, NOW, mock.Mock(), lambda text: True)
        self.assertEqual(set(asked), {1})


class Kit(Shop):
    """gumroad_handoff.build with its text checks answered, so only the file guards decide."""
    def setUp(self):
        super().setUp()
        self.pack = self.root / 'pack'
        self.pack.mkdir()
        for name in gumroad_handoff.FILES:
            if name in gumroad_handoff.SIZES:
                Image.new('RGB', gumroad_handoff.SIZES[name], 'red').save(self.pack / name)
            else:
                (self.pack / name).write_text('x')
        self.zip({'a.txt': 'x'})

    def zip(self, files):
        with zipfile.ZipFile(self.pack / 'product.zip', 'w') as archive:
            for name, text in files.items():
                archive.writestr(name, text)

    def make(self):
        with mock.patch.object(listing_lint, 'quality_report', return_value={'ok': True}), \
                mock.patch.object(sell_ready, 'evaluate_pack', return_value={'status': sell_ready.STATUS_SELLABLE}), \
                mock.patch.object(sell_ready, 'truth_source', return_value=self.root / 'source'), \
                mock.patch('selltest_listings.make', return_value={}), mock.patch('selltest_listings.render', side_effect=lambda copy, variant: 'Active title: ' + variant):
            return gumroad_handoff.build(self.pack)

    def test_an_empty_zip_is_never_a_product(self):
        self.zip({})
        with self.assertRaisesRegex(ValueError, 'ZIP'):
            self.make()

    def test_the_chosen_title_stays_when_the_kit_is_made_again(self):
        import selltest_listings
        folder = self.make()
        self.assertEqual((folder / selltest_listings.FILE).read_text(), 'Active title: A')
        (folder / selltest_listings.FILE).write_text('Active title: B')
        self.assertEqual((self.make() / selltest_listings.FILE).read_text(), 'Active title: B')

    def test_a_small_picture_comes_from_a_real_file_only(self):
        source = self.root / 'source'
        source.mkdir()
        (self.pack / 'thumbnail.png').unlink()
        self.make()                                              # none in the source: the cover is used
        self.assertEqual(Image.open(self.pack / 'thumbnail.png').getpixel((5, 5)), (255, 0, 0))
        (self.pack / 'thumbnail.png').unlink()
        Image.new('RGB', (900, 900), 'blue').save(self.root / 'other.png')
        (source / 'thumbnail.png').symlink_to(self.root / 'other.png')
        self.make()                                              # a link in the source is not followed
        self.assertEqual(Image.open(self.pack / 'thumbnail.png').getpixel((5, 5)), (255, 0, 0))
        (self.pack / 'thumbnail.png').unlink()
        (self.pack / 'cover.png').replace(self.root / 'cover.png')
        (self.pack / 'cover.png').symlink_to(self.root / 'cover.png')
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.make()


class Quality(Shop):
    def test_three_failed_listing_rules_stop_a_pack_and_two_do_not(self):
        for fails, stopped in ((2, False), (3, True)):
            with mock.patch.object(listing_lint, 'lint_folder', return_value=([(f'rule {n}', 'FAIL', 'x') for n in range(fails)], False)):
                self.assertIs(bool(sell_ready.inspect_listing_lint(self.root)['hard_fail']), stopped)

    def test_marketing_files_are_found_by_the_pack_number(self):
        base = self.root / 'marketing'
        for name in ('12-other', '1-old-name'):
            (base / name).mkdir(parents=True)
        (base / '1').write_text('a file, not a folder')
        self.assertEqual(sell_ready.find_marketing_dir(self.root / '1-new-name', base), base / '1-old-name')

    def test_the_pack_card_changes_colour_exactly_at_its_borders(self):
        def card(count, score):
            return sell_ready.format_pack_card({'approval_id': 1, 'title': 'x', 'pack_name': 'x', 'status': sell_ready.STATUS_SELLABLE, 'score': 1,
                                                'checks': {'marketing': {'found_count': count}, 'preview_images': {'image_count': 1, 'score': score}}})
        for count, icon in ((2, '❌'), (3, '🟡'), (4, '🟡'), (5, '✅')):
            self.assertIn(f'{icon} Marketing Assets: {count}/6', card(count, 0))
        self.assertIn('❌ Previews', card(0, 79))
        self.assertIn('✅ Previews', card(0, 80))

    def test_tags_and_titles_get_the_right_advice(self):
        def advice(title, found):
            with mock.patch.object(listing_lint, 'lint_text', return_value=[found]):
                return ' '.join(listing_lint.suggest_for(f'TITLE: {title}\n\nDESCRIPTION:\nPlan meals with printable pages today.\n\nTAGS: a\n'))
        self.assertIn('fewer than', advice('x', ('tags', 'FAIL', '9 tags; must be exactly 13')))
        self.assertNotIn('fewer than', advice('x', ('tags', 'FAIL', '15 tags; must be exactly 13')))
        self.assertIn('cut at a word', advice('A ' + 'b' * 300, ('title', 'FAIL', 'long')))
        self.assertIn('single long word', advice('b' * 300, ('title', 'FAIL', 'long')))

    def test_a_listing_md_is_read_when_there_is_no_txt(self):
        def text(names):
            folder = Path(tempfile.mkdtemp(dir=self.root))
            for name in names:
                (folder / name).write_text(name)
            seen = []
            with mock.patch.object(listing_lint, 'quality_checks', side_effect=lambda words, *a: seen.append(words) or []):
                listing_lint.quality_report(folder)
            return seen
        self.assertEqual([text(['listing.md']), text(['listing.txt']), text(['listing.txt', 'listing.md']), text([])],
                         [['listing.md'], ['listing.txt'], ['listing.txt'], ['']])

    def test_a_short_title_grows_only_with_a_true_page_count(self):
        title = 'Weekly Meal Planner For Busy Fam'
        with mock.patch.object(listing_truth, 'wrong_words', return_value=[]):
            self.assertEqual(listing_truth.fit_title(title, {'pages': {'a.pdf': 2}}), title + ', 2 Pages')
            self.assertEqual(listing_truth.fit_title(title, {'pages': {'a.pdf': 1}}), title)

    def test_two_titles_that_are_only_nearly_the_same(self):
        rows = [dict(id=1, name='A'), dict(id=2, name='B')]
        for overlap, found in ((.79, []), (.8, [('1', '2', 'same title')])):
            with mock.patch.object(listing_truth, 'title_overlap', return_value=overlap):
                self.assertEqual(listing_truth.uniqueness_problems(rows), found)

    def test_a_page_about_another_topic(self):
        with mock.patch.object(listing_truth, 'FOREIGN_TOPICS', {'pets': r'\bpets?\b'}), mock.patch.object(listing_truth.file_facts, 'core_evidence', return_value='budget'), \
                mock.patch.object(listing_truth.file_facts, 'thing_name', return_value='Budget'):
            for text, found in (('pets pets budget budget', ['pets']), ('pets budget', []), ('pets', ['pets']), ('pets pets budget budget budget', [])):
                self.assertEqual(listing_truth.topic_mismatch(text, {}), found, text)

    def test_days_are_no_page_count_and_a_kept_line_stays_whole(self):
        facts = {'buyer_files': ['a.pdf'], 'sheets': {}, 'pages': {'a.pdf': 2}}
        self.assertEqual(claim_check.check('A 30-day page plan.', facts)[1], [])
        self.assertEqual(claim_check.check('- One line stays.', facts)[0], '- One line stays.')
        self.assertTrue(claim_check._count_ok(4, 'sheets', dict(facts, sheet_count=4, sheets={'a.xlsx': ['One']})))

    def test_the_problem_points_at_their_border(self):
        def item(text):
            return next((got, why) for name, got, _most, why in qa_checklist.score(text)['items'] if name == 'problem it solves')
        got, why = item('## Buyer\nParents who struggle to keep track of meals')
        self.assertEqual(got, 10)
        self.assertIn('steps', why)
        title = lambda words: next(got for name, got, _most, _why in qa_checklist.score('## Listing title\n' + words)['items'] if name == 'listing title')
        self.assertEqual(title('Weekly meal planner for busy parents') - title('Weekly meal planner with many pages'), 2)
        self.assertEqual(title('Weekly meal planner with many pages') - title('Weekly meal things with many pages'), 1)

    def test_a_picture_file_under_500_letters_is_a_broken_picture(self):
        def look(size):
            walk = types.SimpleNamespace(judged=set(), ids={}, get=lambda url: (200, 'image/png', b'x' * size),
                                         text=lambda url: (200, json.dumps(dict(name='One', covers=[{'url': 'https://x/c.png'}], price_cents=1))))
            return 'picture' in str(live_check.look_product(walk, dict(url=URL, name='One'), {}))
        self.assertEqual([look(499), look(500)], [True, False])

    def test_no_picture_file_means_no_picture(self):
        done = mock.Mock(poll=lambda: 0, wait=lambda: 0)
        with mock.patch('subprocess.Popen', return_value=done):
            self.assertIs(live_check.phone_picture('https://example.com', self.root / 'x.png', browser='browser'), False)

    def test_a_robot_seen_last_when_its_last_task_ended(self):
        import workforce
        import office_agents
        with workforce.connect(self.db) as conn:
            columns = [row[1] for row in conn.execute('PRAGMA table_info(tasks)')]
            for name, end in (('one', '2026-12-24T02:00:00Z'), ('two', None)):
                values = {key: value for key, value in dict(agent=name, kind='x', status='done', ts='2026-12-24T00:00:00Z',
                                                             started_ts='2026-12-24T01:00:00Z', finished_ts=end, payload='{}').items() if key in columns}
                conn.execute(f"INSERT INTO tasks({','.join(values)}) VALUES({','.join('?' * len(values))})", list(values.values()))
        with mock.patch.object(office_agents, 'registered', return_value=[{'name': 'one'}, {'name': 'two'}]):
            rows = {row['name']: row['last_seen'] for row in public_export.get_public_workers(self.db)}
        self.assertEqual(rows, {'one': '2026-12-24T02:00:00Z', 'two': '2026-12-24T01:00:00Z'})

    def test_the_numbers_of_the_rules_are_the_agreed_ones(self):
        """A changed number here is a changed rule: change this test only together with the owner's decision."""
        self.assertEqual((auto_approve.CHECKER_WAIT_HOURS, truth_check.RED_FLAG, live_check.MAX_REQUESTS, auto.PICTURE_WAIT), (72, 95, 40, 8))


URL = 'https://shop.gumroad.com/l/one'


class Repair(unittest.TestCase):
    def facts(self, **values):
        return dict(dict(kind='md', titles=[], headings=[], sheets=[], csv=[], md={}, pages=0, formulas=0, charts=0, validations=0, links={}, page_items=[]), **values)

    def test_a_count_becomes_the_real_count_also_when_it_is_one(self):
        text = product_repair.sanitize_listing_text_for_facts('Get 9 pages for you.', self.facts(kind='pdf', pages=1), 'pdf')
        self.assertIn('1 page', text)
        self.assertNotIn('9', text)

    def test_a_named_part_that_exists_stays_and_an_invented_one_goes(self):
        text = product_repair.sanitize_listing_text_for_facts('It has an Income tab. It has a Rocket tab.', self.facts(kind='sheets', sheets=['Income Log']), 'sheets')
        self.assertIn('Income tab', text)
        self.assertNotIn('Rocket', text)

    def test_a_planner_that_has_a_week_gets_no_second_one(self):
        for title, count in (('My Week', 1), ('Notes', 2)):
            seen = []
            with mock.patch.object(product_builder, 'spec_from_folder', return_value={'kind': 'planner', 'pages': [{'title': title}]}), \
                    mock.patch.object(product_builder, 'build_product', side_effect=lambda spec, *a, **k: seen.append(spec) or (_ for _ in ()).throw(ValueError())):
                product_repair.repair_by_rebuild('/x/1-plan', 1, '/x')
            self.assertEqual(len(seen[0]['pages']), count)


class Pairs(unittest.TestCase):
    def test_at_most_two_old_pairs_are_remembered(self):
        def pointer(number):
            return {'asset': f'products-{number}', 'sha256': str(number) * 64, 'size': 5, 'revision': str(number) * 40}
        saved = dict(pointer(1), previous=[pointer(2), pointer(3), pointer(4)])
        with mock.patch.object(state_store.subprocess, 'check_output', side_effect=[b'a' * 40, json.dumps(saved).encode()]), \
                mock.patch.object(state_store, 'validate', side_effect=lambda value: value):
            found = state_store.snapshot_references('.', saved, 'products-9')
        self.assertEqual([row['asset'] for row in found], ['products-1', 'products-2'])

    def test_products_of_another_day_are_never_put_beside_a_database(self):
        kept = {'asset': 'products-1', 'sha256': '1' * 64, 'size': 5, 'revision': '1' * 40}
        with tempfile.TemporaryDirectory() as home:
            pointer = Path(home) / state_store.POINTER
            pointer.write_text(json.dumps({'mode': 'parts', 'dual': False, 'last_parts': kept}))
            with mock.patch('tools.last_green.ensure_revision', return_value=True), mock.patch.object(state_store, 'validate', side_effect=lambda value: value), \
                    mock.patch.object(state_store.subprocess, 'check_output', side_effect=[json.dumps(dict(kept, sha256='2' * 64)).encode(), b'database']), \
                    self.assertRaisesRegex(state_store.StoreError, 'mismatch'):
                state_store.restore_archive(home, None, previous=[])


if __name__ == '__main__':
    unittest.main()
