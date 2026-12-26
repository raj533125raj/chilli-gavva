"""Y2 endless list: small wrong changes around buyer files, links and pictures that no test noticed (docs/Y2-MUTANTS.md, second list)."""
import base64
import contextlib
import hashlib
import io
import itertools
import json
import string
import sys
import types
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

import buyer_check
import cowork_channel
import free_sample
import gumroad_autolist as auto
import listed_site
import llm_provider_state
import llm_router
import message_diet
import pin_factory
import pin_ready
import product_qa_deep
import prompt_guard
import replacement_delivery
import sale_sources
import selltest
import selltest_listings
import selltest_posts
import selltest_site
import selltest_today
import tg_sell
from tests.test_y2_second_shop import Folder, NOW


class BuyerFiles(Folder):
    def test_a_replacement_is_only_done_when_the_store_shows_that_very_file(self):
        import live_rebuild
        import owner_todo
        import tg_files
        (self.root / 'product.zip').write_bytes(b'new')
        digest = hashlib.sha256(b'new').hexdigest()
        saved = {'product_id': 'p', 'digest': digest, 'name': 'product.zip', 'size': 3}
        self.patches((replacement_delivery, 'live', lambda aid, db: (aid, 'p', 'https://example.com/l/a')), (replacement_delivery, '_pack', lambda *a: self.root),
                     (tg_files, 'find_ready_pack_dir', lambda *a: self.root), (tg_files, '_is_safe_exported_path', lambda *a: True),
                     (tg_files, '_get_base_dirs', lambda ctx: [self.root]), (owner_todo, 'mark_done', mock.Mock()), (live_rebuild, 'adopt', mock.Mock()))
        with contextlib.closing(live_rebuild.connect(self.db)):
            pass
        def ask(files, version=digest[:12]):
            auto.put('replacement_delivery_1', saved, self.db)
            shop = mock.Mock()
            shop.get_product.return_value = {'files': files}
            owner_todo.mark_done.reset_mock()
            text = replacement_delivery.confirm(1, version, {'db_path': self.db, 'gumroad_client': shop, 'now': NOW})['text']
            return owner_todo.mark_done.call_count, text
        self.assertEqual(ask([{'name': 'product.zip', 'size': 3}])[0], 1)
        self.assertEqual(ask([{'name': 'product.zip', 'size': 4}])[0], 0)         # the old file has the same name
        self.assertEqual(ask([{'name': 'other.zip', 'size': 3}])[0], 0)
        self.assertEqual(ask([{'name': 'product.zip', 'size': 3}], 'another file')[0], 0)
        with mock.patch.object(replacement_delivery, 'live', return_value=(1, 'another product', 'x')):
            self.assertEqual(ask([{'name': 'product.zip', 'size': 3}])[0], 0)
        with mock.patch.object(replacement_delivery, 'live', return_value=None):
            self.assertEqual(ask([{'name': 'product.zip', 'size': 3}])[0], 0)

    def test_links_instead_of_files_are_refused(self):
        real = self.root / 'real'
        real.mkdir()
        (real / 'product.zip').write_bytes(b'x')
        (self.root / 'link').symlink_to(real)
        half = self.root / 'half'
        half.mkdir()
        (half / 'product.zip').symlink_to(real / 'product.zip')
        for folder in (self.root / 'link', half):
            with self.assertRaisesRegex(ValueError, 'symlink'):
                selltest_listings.make(folder, 'planner')
            with self.assertRaisesRegex(ValueError, 'symlink'):
                free_sample.validate(folder)
        self.assertTrue(tg_sell._inside(real / 'product.zip', real))
        self.assertFalse(tg_sell._inside(half / 'product.zip', half))
        self.assertFalse(tg_sell._inside(real / 'none', real))
        with mock.patch.object(Path, 'is_symlink', side_effect=OSError):
            self.assertIs(tg_sell._inside(real / 'product.zip', real), False)

    def test_a_listing_needs_three_tags(self):
        import store_kits
        (self.root / 'listing.txt').write_text('Title: T')
        with zipfile.ZipFile(self.root / 'product.zip', 'w') as archive:
            archive.writestr('a.pdf', 'x')
        with mock.patch.object(store_kits, 'gumroad_tags', return_value=['one', 'two', 'TWO', 'x' * 21]), self.assertRaisesRegex(ValueError, 'three real search tags'):
            selltest_listings.make(self.root, 'planner')

    def test_a_folder_name_with_a_way_out_is_refused(self):
        pack = {'id': 1, 'folder': '../1-other', 'format': 'planner'}
        with mock.patch.object(selltest, 'active', return_value={'packs': [pack]}), mock.patch.object(selltest, 'day_number', return_value=8), \
                mock.patch.object(selltest_listings, 'make') as make, self.assertRaisesRegex(ValueError, 'Invalid Pack folder'):
            selltest.swap_title(1, self.db, self.root, NOW)
        make.assert_not_called()

    def test_a_sample_name_never_ends_in_a_joining_word(self):
        self.assertEqual(free_sample.short_name('Planner for a garden', 15), 'Planner')
        self.assertEqual(free_sample.short_name('for gardeners', 5), 'for')
        self.assertEqual(free_sample.short_name('Planner', 7), 'Planner')

    def test_a_sample_is_checked_only_with_its_paid_link(self):
        (self.root / 'listing.txt').write_text('Title: T')
        with zipfile.ZipFile(self.root / 'product.zip', 'w') as archive:
            archive.writestr('a.pdf', 'x')
        self.patches((buyer_check, 'title_choice', lambda *a: ('T', 'Buyers')), (buyer_check, 'problem_choice', lambda *a: 'x'), (buyer_check, 'short_title', lambda *a: True),
                     (buyer_check.listing_fields, 'parse_fields', lambda text: {'title': 'T', 'what_you_get': '- a.pdf', 'description': 'x'}))
        with mock.patch.object(free_sample, 'validate') as check:
            for sample, link in ((None, None), (self.root, None), (None, 'https://example.com/a')):
                self.assertFalse(buyer_check.evaluate(self.root, 'planner', sample=sample, paid_url=link)['checks']['sample'])
            check.assert_not_called()


class Pictures(Folder):
    def test_five_or_eleven_pins(self):
        self.patches((pin_ready, 'read_listing', lambda pack: {'title': 'T', 'description': 'D.', 'tags': []}), (pin_ready, 'pack_images', lambda pack: []),
                     (pin_ready, '_theme', lambda pack: {}))
        with self.assertRaisesRegex(ValueError, 'five or eleven'):
            pin_ready.make_pins(self.root, self.root / 'out', pin_count=6)
        self.assertEqual((pin_ready.TITLE_MAX, pin_ready.DESC_MAX), (100, 500))

    def test_a_heading_is_never_without_its_text(self):
        page = pin_factory.Sheet(600, 400)
        blank, top = page.image.tobytes(), page.y
        self.assertIs(page.pair('A heading', 'too long ' * 200), False)
        self.assertEqual(page.y, top)
        self.assertEqual(page.image.crop((0, top, 600, 400)).getcolors(), [(600 * (400 - top), (255, 255, 255))])
        self.assertIs(page.pair('A heading', 'short'), True)
        self.assertGreater(page.y, top)
        self.assertNotEqual(page.image.tobytes(), blank)

    def test_a_pin_picture_of_a_tablet_page_only_when_the_file_can_be_read(self):
        self.assertIs(product_qa_deep._tablet_only_pdf(str(self.root / 'none.pdf')), False)

    def test_no_pins_for_a_pack_without_a_folder_and_old_links_are_made_new(self):
        import carousel_maker
        pack = {'id': 1, 'folder': '1-a'}
        (self.root / 'elsewhere').mkdir()
        pins = self.root / 'marketing' / '1-a' / 'pinterest'
        row = self.root / 'marketing' / '1-a' / 'carousel'
        self.patches((pin_ready, 'make_campaign_pins', mock.Mock()), (carousel_maker, 'make_ready_carousel', mock.Mock()), (pin_ready, 'check_pins', lambda folder: []),
                     (selltest_site, 'tracked_link', lambda link, source: link + '?new'))
        make = lambda: selltest_posts._assets(self.root, [pack], {1: 'https://example.com/a'}, NOW)
        make()
        pin_ready.make_campaign_pins.assert_not_called()                          # no folder
        upload = self.root / 'upload' / '1-a'
        upload.parent.mkdir()
        upload.symlink_to(self.root / 'elsewhere')
        make()
        pin_ready.make_campaign_pins.assert_not_called()                          # only a link to a folder
        upload.unlink()
        upload.mkdir()
        pins.mkdir(parents=True)
        row.mkdir()
        (row / carousel_maker.READY_FILE).write_text('{}')
        for link, fault, pictures, rows in (('https://example.com/a?new', [], 0, 0), ('https://example.com/a', [], 1, 0), ('https://example.com/a?new', ['a fault'], 0, 1)):
            (pins / pin_ready.META_FILE).write_text(json.dumps({'pins': [{'link': link}]}))
            pin_ready.make_campaign_pins.reset_mock()
            carousel_maker.make_ready_carousel.reset_mock()
            with mock.patch.object(carousel_maker, 'check_ready_carousel', return_value=fault):
                make()
            self.assertEqual((pin_ready.make_campaign_pins.call_count, carousel_maker.make_ready_carousel.call_count), (pictures, rows))
        (row / carousel_maker.READY_FILE).unlink()
        with mock.patch.object(carousel_maker, 'check_ready_carousel', return_value=[]):
            make()
        self.assertEqual(carousel_maker.make_ready_carousel.call_count, 2)


class Words(Folder):
    def test_only_a_listed_name_is_shown(self):
        for state, title, shown in (('listed', 'Weekly Planner', 'Weekly Planner'), ('failed', 'Weekly Planner', ''), ('listed', '', '')):
            with mock.patch.object(auto, 'records', return_value={1: {'state': state, 'title': title}}):
                self.assertEqual(selltest_site.gumroad_title(1, self.db), shown)

    def test_where_a_sale_came_from(self):
        for place, name in (('https://www.reddit.com/r/a', 'community'), ('https://quora.com/a', 'community'), ('https://notreddit.com/', 'unknown'),
                            ('https://pin.it/a', 'pins'), ('direct', 'direct')):
            self.assertEqual(sale_sources.source_of({'referrer': place}), name, place)

    def test_other_packs_for_the_page_are_real_other_packs(self):
        one = {'pack_id': 1, 'title': 'Budget Planner for Homes', 'format': 'planner'}
        two = {'pack_id': 2, 'title': 'Budget Sheet for Homes', 'format': 'planner'}
        kit = {'pack_id': 3, 'title': 'Budget Bundle for Homes', 'format': 'planner', 'members': [1, 2]}
        self.assertEqual([m['pack_id'] for m in listed_site.related(one, [one, two, kit])], [2])
        self.assertEqual([m['pack_id'] for m in listed_site.related(kit, [one, two, kit])], [1, 2])

    def test_the_parts_of_a_robot_day_that_do_not_exist_yet_are_silent(self):
        part = types.ModuleType('y2_made_up_part')
        part.run = mock.Mock()
        part.__spec__ = mock.Mock()
        shown = io.StringIO()
        with mock.patch.object(cowork_channel, 'PARTS', (('no_such_part_yet', 'run'), ('y2_made_up_part', 'run'))), mock.patch.dict(sys.modules, y2_made_up_part=part), \
                contextlib.redirect_stdout(shown):
            self.assertEqual(cowork_channel.robot_day(self.db, NOW), [])
        part.run.assert_called_once_with(self.db, NOW)
        self.assertEqual(shown.getvalue(), '')

    def test_the_product_codes_of_a_channel_post_reach_the_draft(self):
        import guardrails
        path = self.root / 'posts.json'
        path.write_text(json.dumps([{'n': 1, 'text': 'With', 'codes': ['ab', 'cd']}, {'n': 2, 'text': 'Without'}]))
        with mock.patch.object(cowork_channel, 'PARTS', ()):
            cowork_channel.queue(self.db, NOW, path)
        with contextlib.closing(guardrails.connect(self.db)) as conn:
            texts = [row[0] for row in conn.execute("SELECT payload FROM approvals ORDER BY id")]
        self.assertIn('product:ab product:cd', texts[0])
        self.assertNotIn('product:', texts[1])

    def test_a_missing_post_step_is_shown_until_it_is_done(self):
        import free_sample
        import post_planner
        import tg_listed
        run = {'start_day': '2026-11-18', 'packs': [{'id': 1, 'folder': '1-a', 'title': 'A'}]}
        self.patches((selltest, 'active', lambda *a: run), (selltest, 'running', lambda *a: True), (selltest, 'day_number', lambda *a: 3), (selltest, 'stats', lambda *a, **k: []),
                     (tg_listed, 'all_listed', lambda *a: []), (free_sample, 'links', lambda *a: {}))
        for state, shown in (('todo', True), ('done', False)):
            row = {'pack_id': '1-a', 'channel': 'action', 'status': state, 'date': '2026-11-20', 'ready': True}
            normal = {'pack_id': '1-a', 'channel': 'pinterest', 'status': 'done', 'date': '2026-11-20', 'ready': True}
            with mock.patch.object(post_planner, 'load_plan', return_value=[row, normal]):
                self.assertEqual('missing Post steps' in str(selltest_today.checklist(self.db, self.root, NOW)), shown, state)

    def test_a_card_line_is_only_marked_with_what_it_asks_for(self):
        one, two = types.ModuleType('y2_made_up_one'), types.ModuleType('y2_made_up_two')
        seen = []
        one.mark_reported = lambda db: seen.append((db,))
        two.mark_reported = lambda db, now: seen.append((db, now))
        with mock.patch.dict(sys.modules, y2_made_up_one=one, y2_made_up_two=two):
            message_diet.parts_reported(['y2_made_up_one', 'y2_made_up_two', 'y2_no_such'], self.db, NOW)
        self.assertEqual(seen, [(self.db,), (self.db, NOW)])


class Providers(unittest.TestCase):
    def test_a_limit_for_the_day_is_known_by_its_words(self):
        for words, day in (('Limit reached on tokens per day', True), ('RPD exceeded', True), ('try again in a minute', False)):
            body = json.dumps({'error': {'message': words, 'code': 'rate_limit_exceeded'}}).encode()
            error = urllib.error.HTTPError('https://example.com', 429, 'x', {}, io.BytesIO(body))
            self.assertEqual(llm_router._error_detail(error) == 'daily_limit_exceeded', day, words)

    def test_seven_days_with_faults_are_a_long_failure(self):
        import sqlite3
        import time
        now = NOW.timestamp()
        for days, long in ((7, True), (6, False)):
            with contextlib.closing(sqlite3.connect(':memory:')) as conn, mock.patch.object(llm_provider_state, 'snapshots', return_value=[]):
                conn.execute('CREATE TABLE provider_log(provider TEXT, day TEXT, ok INTEGER, fail INTEGER)')
                for back in range(days):
                    conn.execute("INSERT INTO provider_log VALUES('Cloudflare',?,0,1)", (time.strftime('%Y-%m-%d', time.gmtime(now - back * 86400)),))
                self.assertIs(bool(llm_provider_state.cloudflare_long_failure(conn, now)), long)

    def test_each_sign_of_a_packed_text_counts_alone(self):
        letters = string.ascii_letters
        groups = {'': []}
        for text in itertools.product('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz >?~', repeat=3):
            block = base64.b64encode(''.join(text).encode()).decode()
            signs = {letter if letter in '+/' else '7' for letter in block if letter not in letters}
            if len(signs) < 2:
                groups.setdefault(''.join(signs), []).append(block)
        plain = ''.join(groups[''][::len(groups['']) // 16][:16])
        self.assertTrue(plain.lower() != plain != plain.upper())
        self.assertFalse(prompt_guard._is_base64_blob(plain))                     # only letters: may be a long word
        for sign in '+/7':
            self.assertTrue(prompt_guard._is_base64_blob(plain + groups[sign][0]), sign)
        self.assertFalse(prompt_guard._is_base64_blob('Ab1' * 16 + 'Ab'))         # right letters, wrong length


if __name__ == '__main__':
    unittest.main()
