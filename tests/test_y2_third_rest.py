"""Y2 endless list: wrong changes of the third list that no test noticed and that matter (docs/Y2-MUTANTS.md). No clock, no network."""
import contextlib
import datetime as dt
import json
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import always_on
import autofix
import channel_queue
import chat_brain
import checker
import cubes
import google_verification
import gumroad_autolist as auto
import kdp_rules
import listing_audit
import live_rebuild
import newyear_offer
import notification_hours
import order_build
import order_resume
import partners
import pinterest_rss
import product_counts
import receipts
import repair_holds
import rest_window
import review_miner
import robot_health
import sales_ledger
import site_launch_check
import store_write
import supply
import telegram_inbox
import tg_menu
import tg_settings
import title_truth
import today_card
import utm
import workforce
from tests.test_y2_second_shop import Folder, NOW

SHA = 'a' * 40


class NewYearCode(Folder):
    NIGHT = dt.datetime(2026, 12, 27, 9, tzinfo=dt.timezone.utc)

    def setUp(self):
        super().setUp()
        self.codes, self.deleted, self.sent = [], [], []
        client = types.SimpleNamespace(
            list_offer_codes=lambda pid: list(self.codes), delete_offer_code=lambda pid, cid: self.deleted.append(cid),
            _request=lambda verb, path, fields, retry=True: (self.sent.append(fields), self.codes.append(dict(self.made, name=fields['name']))))
        self.client, self.made = client, {'id': 'new', 'percent_off': 10}                # the store forgot the dates
        self.patches((store_write.repairs, 'allowed', lambda db: True), (store_write, 'targets', lambda *a: [(1, 'p1', 'x')]))

    def test_a_code_the_owner_made_is_never_deleted(self):
        self.assertIs(newyear_offer.say_yes(10, self.db, self.NIGHT), True)
        self.codes.append({'id': 'his', 'name': 'NEWYEAR2027', 'percent_off': 50})
        self.assertEqual(newyear_offer.run(self.db, self.NIGHT, self.client), 'unclear')
        self.assertEqual((self.deleted, self.sent), ([], []))

    def test_our_own_code_without_an_end_is_taken_back(self):
        newyear_offer.say_yes(10, self.db, self.NIGHT)
        self.assertEqual(newyear_offer.run(self.db, self.NIGHT, self.client), 'unclear')
        self.assertEqual((self.deleted, len(self.sent)), (['new'], 1))

    def test_no_product_no_code(self):
        newyear_offer.say_yes(10, self.db, self.NIGHT)
        with mock.patch.object(store_write, 'targets', return_value=[]):
            self.assertEqual(newyear_offer.run(self.db, self.NIGHT, self.client), '')
        with mock.patch.object(store_write, 'client_for', return_value=None):
            self.assertEqual(newyear_offer.run(self.db, self.NIGHT), '')
        self.assertEqual(self.sent, [])


class Shop(Folder):
    def test_the_real_store_only_with_a_token_a_good_probe_and_no_test(self):
        made = mock.Mock(return_value='client')
        self.patches((auto, 'Client', made))
        for test, token, good, right in ((None, 'x', True, 'client'), ('db', 'x', True, None), (None, '', True, None), (None, 'x', False, None)):
            made.reset_mock()
            with mock.patch.object(auto.guardrails, '_TEST_DATABASE', test), mock.patch.object(auto, 'configured_token', return_value=token), \
                    mock.patch.object(auto, 'get', return_value={'ok': good}):
                self.assertEqual(store_write.client_for(self.db), right, (test, bool(token), good))
                self.assertEqual(made.called, right is not None)

    def test_a_change_counts_only_when_nothing_else_moved(self):
        self.patches((store_write.repairs, 'allowed', lambda db: True))
        for number, (after, right) in enumerate((({'words': 'new', 'price': 5}, 'done'), ({'words': 'new', 'price': 6}, 'unclear'), ({'words': 'old', 'price': 5}, 'unclear'))):
            db = str(self.root / f'{number}.db')
            client = types.SimpleNamespace(_request=lambda *a: None, get_product=lambda pid: dict(after, id='p'))
            got = store_write.change(client, {'id': 'p', 'words': 'old', 'price': 5}, {'words': 'new'}, lambda p: p['words'] == 'new', None, db, NOW)
            self.assertEqual(got, right, after)
            self.assertEqual(store_write.waiting(db), right == 'unclear')

    def test_receipt_words_hold_no_link_no_money_and_no_long_text(self):
        self.assertEqual(receipts._checked('Thank you for your order!', 25), 'Thank you for your order!')
        for text in ('Thank you for your order!!', 'See https://x.test', 'Mail me @home', '<b>Hi</b>', 'Now $5'):
            with self.assertRaises(ValueError, msg=text):
                receipts._checked(text, 25)

    def test_an_unclear_receipt_is_live_only_when_the_store_shows_our_words(self):
        self.patches((store_write.repairs, 'allowed', lambda db: True), (store_write, 'waiting', lambda db: False), (receipts, 'is_on', lambda db: True),
                     (store_write, 'targets', lambda *a: [(1, 'p1', 'x'), (2, 'p2', 'y')]))
        with receipts.connect(self.db) as conn:
            for aid in (1, 2):
                conn.execute("INSERT INTO receipt_words VALUES(?,'d','','','ours','go','sent',0)", (aid,))
        shown = {'p1': 'ours', 'p2': 'somebody else'}
        client = types.SimpleNamespace(get_product=lambda pid: {receipts.TEXT: shown[pid], receipts.BUTTON: 'go'})
        with mock.patch('second_pack.receipt_line', return_value=''):
            receipts.run(self.db, NOW, client, self.root)
        self.assertEqual({aid: row['state'] for aid, row in receipts.rows(self.db).items()}, {1: 'live', 2: 'sent'})

    def test_a_pack_that_is_not_here_has_no_file_names(self):
        for folder in (None, self.root):
            with mock.patch('design_review.pack_folder', return_value=folder):
                self.assertEqual(receipts.names_of(1, self.root), [])

    def test_a_partner_link_is_never_one_of_a_product_that_is_not_listed(self):
        with mock.patch('tg_listed.get_listed', return_value=None), mock.patch('gumroad_bundles.rows', return_value=[]), \
                mock.patch.object(auto, 'records', return_value={7: {'state': 'failed', 'url': 'https://a.gumroad.com/l/x'}, 8: {'state': 'listed', 'url': 'https://a.gumroad.com/l/y'}}):
            self.assertEqual(partners.pack_link('pack-7', 1, self.db), '')
            self.assertIn('/l/y', partners.pack_link('pack-8', 1, self.db))

    def test_a_product_link_has_only_known_tags_and_no_blank(self):
        good = 'https://a.gumroad.com/l/x'
        utm.product_url(good, 'site')
        for url, medium in ((good, 'nonsense'), (good + ' ', None), (good + '\x01', None)):
            with self.assertRaises(ValueError):
                utm.product_url(url, 'site', medium=medium)

    def test_an_empty_buyer_file_is_not_ready(self):
        import gumroad_handoff
        import struct
        kit = self.root / 'pack' / gumroad_handoff.FOLDER
        kit.mkdir(parents=True)
        for name in gumroad_handoff.FILES:
            (kit / name).write_bytes(b'x')
        for name, size in gumroad_handoff.SIZES.items():
            (kit / name).write_bytes(b'\x89PNG\r\n\x1a\n' + b'\0' * 8 + struct.pack('>II', *size))
        self.patches((product_counts, 'snapshot', lambda *a, **k: {'packs': [(1, 'x', self.root / 'pack', None)]}))
        looks = []
        for names in ((), ('a.pdf',)):
            with zipfile.ZipFile(kit / 'product.zip', 'w') as archive:
                for name in names:
                    archive.writestr(name, 'x')
            looks.append('Upload kit fix kavali: /ready' in json.dumps(product_counts.sell_test_progress(self.db, self.root), ensure_ascii=False, default=str))
        self.assertEqual(looks, [True, False])


class Keys(Folder):
    def test_a_secret_is_never_taken_for_a_website_tag(self):
        for set_code, good in ((google_verification.set_bing, 'A' * 32), (google_verification.set_pinterest, 'b' * 32)):
            self.assertEqual(set_code(good, self.db), good)
            with self.assertRaises(ValueError):
                set_code('short', self.db)
            with mock.patch.object(google_verification.secret_guard, 'scan_text', return_value=[('key', 1)]), self.assertRaises(ValueError):
                set_code(good, self.db)

    def test_a_fix_request_needs_a_real_number_and_a_real_mark(self):
        api = mock.Mock()
        for number, sha in ((0, SHA), ('1; x', SHA), (5, 'main'), (5, SHA[:-1])):
            with self.assertRaisesRegex(autofix.ApiError, 'could not be verified'):
                autofix.validate_check_request(number, sha, {}, api)
        api.call.assert_not_called()

    def test_without_a_key_github_is_not_asked(self):
        with mock.patch.object(autofix, 'GitHub', side_effect=AssertionError('asked')):
            self.assertEqual(autofix.poll(None, None, None, self.db, {}), 0)

    def test_the_repair_drill_says_yes_only_when_the_test_is_green(self):
        for code, right in ((0, True), (1, False)):
            done = types.SimpleNamespace(returncode=code)
            with mock.patch.object(autofix.subprocess, 'Popen', side_effect=OSError), mock.patch.object(autofix.subprocess, 'run', return_value=done), \
                    mock.patch.object(autofix.time, 'sleep'), contextlib.redirect_stdout(None):
                self.assertIs(bool(autofix.real_drill_fix_loop(self.root, {'GEMINI_AUTOFIX_KEY': 'x'})), right)

    def test_the_door_bell_is_told_the_truth(self):
        with mock.patch.object(always_on, 'call', side_effect=lambda path, payload, **k: payload):
            self.assertEqual([always_on.run_finished(3, s).get('success') for s in (True, False, None)], [True, False, None])
        with mock.patch('cycle_safety.read', side_effect=OSError):
            self.assertIs(always_on.save_incident_open(self.root / 'x'), False)


class Robot(Folder):
    def test_a_cube_has_no_unknown_state(self):
        with self.assertRaises(ValueError):
            cubes.set_cube_status('x', 'maybe', self.db)

    def test_one_question_for_each_ai_provider(self):
        asked = []
        rows = [('A', 'big', 'u', {}, None), ('A', 'small', 'u', {}, None), ('B', 'one', 'u', {}, None)]
        with mock.patch('llm_router._targets', return_value=rows):
            got = rest_window.ai_reachable(lambda url, headers, body, *more: (asked.append(body['model']) or body['model'] != 'small', 'busy', None))
        self.assertEqual((asked, got), (['big', 'one'], {'A': 'OK', 'B': 'OK'}))

    def test_the_shelf_is_short_only_below_its_reserve(self):
        import ready_buffer
        self.patches((supply, 'daily_limit', lambda db: 3))
        for count, right in ((ready_buffer.TARGET + 2, True), (ready_buffer.TARGET + 3, False)):
            with mock.patch.object(supply, 'shelf', return_value=count):
                self.assertIs(supply.short(self.db), right)
        with mock.patch.object(supply, 'shelf', side_effect=OSError):
            self.assertIs(supply.short(self.db), False)
        self.assertIs(supply.due({'not_before': 'some day'}, NOW), True)

    def test_a_pack_waits_for_the_store_only_with_its_file(self):
        base = self.root / live_rebuild.NEW_FILES / '5' / 'upload'
        (base / '5-pack').mkdir(parents=True)
        self.assertIsNone(live_rebuild.staged(5, self.root))
        (base / '5-pack' / 'product.zip').write_bytes(b'x')
        self.assertEqual(live_rebuild.staged(5, self.root), base / '5-pack')
        (base / '5-other').symlink_to(base / '5-pack')
        self.assertEqual(live_rebuild.staged(5, self.root), base / '5-pack')

    def test_a_pack_that_is_not_deep_or_loses_a_tab_is_not_parked(self):
        import depth_gate
        import product_pipeline
        import sell_ready
        import store_kits
        import truth_check
        candidate = self.root / 'made' / '5-pack'
        self.patches((truth_check, 'check', lambda *a, **k: {'verdict': 'ready'}), (product_pipeline, 'prepare_upload', lambda *a: self.root),
                     (sell_ready, 'evaluate_pack', lambda pack: {'status': sell_ready.STATUS_SELLABLE}),
                     (store_kits, 'parse_listing_file', lambda path: {}), (store_kits, 'gumroad_product_type', lambda *a: 'sheets'))
        for deep, lost, right in ((False, [], 'blocked'), (True, ['Budget tab'], 'listing_handoff'), (True, [], 'ready')):
            candidate.mkdir(parents=True, exist_ok=True)
            with mock.patch.object(depth_gate, 'check', return_value=(deep, [] if deep else ['three tabs'])), \
                    mock.patch.object(live_rebuild, 'deeper_pack', return_value=(candidate, lost)):
                self.assertEqual(live_rebuild._stage({}, 5, '5-pack', None, None, self.root)[0], right)
            self.assertEqual((self.root / live_rebuild.NEW_FILES / '5').exists(), right == 'ready')

    def test_the_second_build_is_taken_only_when_nothing_is_lost(self):
        import product_builder
        self.patches((live_rebuild, 'contract', lambda path: Path(path).parent.name), (live_rebuild, 'old_tabs', lambda path: [{'name': 'Bills'}]),
                     (live_rebuild, 'broken_promises', lambda before, after: ['Bills'] if after == '0' else []),
                     (product_builder, 'build_product', lambda spec, aid, out, folder_name: folder_name))
        made, lost = live_rebuild.deeper_pack({'kind': 'sheets'}, 5, '5-pack', self.root / 'old', self.root)
        self.assertEqual((made, lost), (self.root / '1' / '5-pack', []))

    def test_buyer_notes(self):
        rows = review_miner._api_reviews({'id': 1, 'reviews': ['text', {'id': 'a'}, {'id': 'b', 'rating': 0}, {'id': 'c', 'message': 'ok'}]})
        self.assertEqual([r[0] for r in rows], ['api:1:b', 'api:1:c'])
        self.assertIs(review_miner.add_item('api', 1, '', None, db_path=self.db), False)
        for aid, stars in ((1, 2), (2, 3)):
            review_miner.add_item('api', aid, '', stars, key=str(aid), db_path=self.db, now=NOW)
        self.assertEqual(len(review_miner.mine(self.db, NOW)), 1)
        with review_miner.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT aid,theme FROM product_update_tasks').fetchall(), [(1, 'value')])

    def test_the_reason_of_a_hold_is_kept(self):
        self.assertEqual(repair_holds._reason('held: words are wrong; more', None), 'words are wrong')
        self.assertEqual(repair_holds._reason(None, None), 'truth check pass kaaledu')

    def test_a_channel_post_that_fails_the_truth_or_is_too_long_stays_here(self):
        import channel_plan
        import channel_welcome
        import public_channel
        claim = mock.Mock(return_value='full')
        self.patches((public_channel, 'username', lambda db: '@x'), (public_channel, 'claim', claim), (auto, 'enabled', lambda db: True),
                     (auto.guardrails, 'automation_allowed', lambda db=None: True),
                     (channel_welcome, 'run', lambda *a, **k: None), (channel_plan, 'active', lambda db: False),
                     (notification_hours, 'quiet', lambda now: False))
        run = channel_queue.run
        body = 'Write one small list.'
        for text, truth, asked in ((body, True, True), (body, False, False), (body + ': http' + 'x' * (channel_queue.MAX_CHARS + 120), True, False),
                                   (body + ': http' + 'x' * (channel_queue.MAX_CHARS + 120 - len(body) - 6), True, True)):
            claim.reset_mock()
            with mock.patch.object(channel_queue, 'plan', return_value=[({'key': 'k'}, text)]), mock.patch.object(channel_queue, 'truth_ok', return_value=truth):
                self.assertEqual(run(self.db, NOW), [])
            self.assertEqual(claim.called, asked, (len(text), truth))


class Website(Folder):
    MAP = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://a.test/x</loc></url></urlset>'

    def problems(self, robots=(200, 'Sitemap: https://a.test/sitemap.xml'), sitemap=None):
        answers = {'https://a.test/robots.txt': robots, 'https://a.test/sitemap.xml': sitemap or (200, self.MAP)}
        with mock.patch('site_sharing.sitemap_problems', return_value=[]):
            return site_launch_check.seo_files_live('https://a.test', answers.get)

    def test_robots_and_sitemap(self):
        self.assertEqual(self.problems(), [])
        self.assertIn('no Sitemap line', self.problems(robots=(200, ''))[0])
        self.assertIn('not 200', self.problems(robots=(404, ''))[0])
        self.assertIn('no <urlset>', self.problems(sitemap=(200, self.MAP.replace('urlset', 'list')))[0])

    def test_the_owner_reads_what_is_broken(self):
        for row, right in (({'ok': True, 'day': 'd'}, '✅'), ({'ok': False, 'products_broken': ['https://a.test/l'], 'pages_bad': []}, '1 store links broken')):
            with mock.patch.object(site_launch_check, 'saved', return_value=row):
                self.assertIn(right, site_launch_check.status_line(self.db))
                self.assertEqual(any('Store link broken: https://a.test/l' in line for line in site_launch_check.card_lines(self.db)), not row['ok'])

    def test_no_feed_is_a_problem_only_when_there_is_a_page(self):
        for live, pages, right in ((['x'], [], False), ([], [], False), ([], [{'page': 'x'}], True), (['x'], [{'page': 'x'}], False)):
            with mock.patch.object(pinterest_rss, 'live_feeds', return_value=live), mock.patch.object(pinterest_rss, 'owner_feeds', return_value=[]), \
                    mock.patch.object(auto, 'get', side_effect=lambda key, default, db: pages if isinstance(default, list) else default):
                self.assertIs(bool(pinterest_rss.live_problem(self.db)), right, (live, pages))


class Books(unittest.TestCase):
    def test_a_book_needs_at_least_one_font_and_all_of_them_inside(self):
        with mock.patch.object(Path, 'read_bytes', side_effect=[b'', b'/Type /Font /FontFile2', b'/Type /Font /Type /Font /FontFile2',
                                                               b'/Type /Font /FontFile2 /Subtype /Type1']):
            self.assertEqual([kdp_rules._fonts_inside('x') for _ in range(4)], [False, True, False, False])


class Words(Folder):
    def test_the_same_buyer_three_times(self):
        draft = {'title': 'Planner for tired nurses'}
        self.assertEqual(checker.check_audience_phrase_repetition(['tired nurses'], [draft] * 3), (True, 'tired nurses'))
        self.assertEqual(checker.check_audience_phrase_repetition(['tired nurses'], [draft] * 2), (False, None))
        self.assertEqual(checker.check_audience_phrase_repetition(['tired nurses'], None), (False, None))

    def test_no_buyer_no_title(self):
        with mock.patch.object(title_truth, 'core_nouns', return_value=['Debt Tracker']), mock.patch.object(title_truth, 'buyer_for', return_value=''):
            self.assertEqual(title_truth.candidates({}, 'Spreadsheet'), [])

    def test_sales_notes(self):
        self.assertEqual((sales_ledger.get_trend_arrow(1, 0), sales_ledger.get_trend_arrow(0, 0)), ('🔺 +100%', '➖ 0%'))
        self.assertEqual(sales_ledger.normalize_pack_id('pack-5'), '5')
        self.assertEqual(sales_ledger._parse_iso_ts('2026-11-20T09:00:00'), NOW)
        for text in ('/status sales', '/help sales', '/start sales'):
            self.assertIsNone(sales_ledger.parse_sales_input(text), text)

    def test_settings(self):
        changed = tg_settings.apply_setting_change({'run_slots': {'morning': False}}, {'type': 'run_slot', 'target': 'evening', 'value': True})
        self.assertEqual(changed['run_slots'], {'morning': False, 'evening': True})
        self.assertEqual(tg_settings.apply_setting_change({}, {'type': 'run_slot', 'target': 'evening', 'value': True})['run_slots'], {'evening': True})
        self.assertIs(tg_settings._set_pending_change({'a': 1}, {'state_set': lambda *a: None}), True)

    def test_the_button_test_needs_a_press_after_the_question(self):
        for pressed, right in (('', 'RAALEDU'), ('2026-11-20T08:00:00', 'RAALEDU'), ('2026-11-20T10:00:00', 'VACHINDI')):
            saved = {telegram_inbox.BUTTONTEST_PENDING: '2026-11-20T09:00:00', telegram_inbox.BUTTONTEST_PRESSED: pressed}
            with mock.patch.object(telegram_inbox, 'get_state', side_effect=lambda key, *a: saved[key]), mock.patch.object(telegram_inbox, 'set_state'), \
                    mock.patch.object(telegram_inbox, 'send_text', return_value=True):
                self.assertIn(right, telegram_inbox.buttontest_report('t', 'c', {}, {}, self.db, NOW), pressed)

    def test_a_link_the_daily_card_asked_for_is_not_a_question(self):
        with mock.patch('tg_today.waits_for_link', return_value=True):
            self.assertIs(telegram_inbox._link_belongs_to_command('https://a.test/x', self.db), True)

    def test_the_menu_shows_the_daily_commands_only_in_the_long_form(self):
        self.assertIn('*Roju*', tg_menu.format_grouped_menu())
        self.assertNotIn('*Roju*', tg_menu.format_grouped_menu(compact=True))

    def test_the_picture_of_a_step(self):
        self.assertEqual(today_card.pictures({'steps': [{'picture': 'x.png', 'taps': ''}]}, 0, {}, self.root), ['x.png'])


class CustomOrders(unittest.TestCase):
    def test_day_and_month_of_a_clients_file(self):
        for values, right in ((['12/25/2026'], True), (['25/12/2026'], False), (['03/04/2026'], None), ([], False), (['12/25/2026', '25/12/2026'], False)):
            self.assertIs(order_build._month_first(values), right, values)

    def test_numbers_of_a_clients_file(self):
        for text, right in (('1.234,50', 1234.5), ('12,5', 12.5), ('$1,234', 1234.0), ('Room 5', None), ('', None), ('-', None), ('abc', None)):
            self.assertEqual(order_build._number(text), right, text)

    def test_the_clients_columns_replace_ours_and_his_named_ones_stay_once(self):
        column = lambda name, ours: {'name': name, 'en': name, 'type': '', 'options': [], 'ours': ours}
        order = {'spec': {'tabs': [{'name': 'List', 'en': 'List', 'columns': [column('Guess', True), column('Phone', False), column('City', False)]}]}, 'questions': [],
                 'reqs': [{'kind': 'tab', 'tab': 'List'}, {'kind': 'column', 'tab': 'List', 'column': 'Guess'}, {'kind': 'column', 'tab': 'Other', 'column': 'Keep'}, {'kind': 'other', 'text': 'x'}]}
        out = order_build.use_table(order, {'columns': [{'name': 'Name', 'type': ''}, {'name': 'Phone', 'type': ''}], 'rows': [['a', 'b']] * 251})
        self.assertEqual([c['name'] for c in out['spec']['tabs'][0]['columns']], ['Name', 'Phone', 'City'])
        self.assertEqual([r.get('column') for r in out['reqs'] if r['kind'] == 'column'], ['Name', 'Phone', 'City', 'Keep'])
        self.assertEqual(out['spec']['rows'], 301)

    def test_a_file_without_column_names(self):
        with mock.patch.object(order_build, '_csv_rows', return_value=[['1', '2'], ['3', '4']]), mock.patch.object(Path, 'stat', return_value=types.SimpleNamespace(st_size=1)), \
                mock.patch.object(Path, 'read_bytes', return_value=b''):
            self.assertIn('No line with column names', order_build.read_table('x.csv')['problem'])

    def test_questions_for_a_resume(self):
        person = lambda jobs: {'name': 'A B', 'fields': {'email': 'x'}, 'sections': [('jobs', 'Experience', jobs)], 'targets': ['x']}
        self.assertTrue(any('Where did you work' in q for q in order_resume.ask(person([]))))
        self.assertFalse(any('Where did you work' in q for q in order_resume.ask(person([['Cook', 'Inn', '2020', ['x']]]))))
        self.assertEqual(order_resume._sentence('and'), 'And.')
        self.assertEqual(order_resume._sentence(''), '')


class SecondLook(Folder):
    """Those that were still open after the first round."""

    def test_what_the_owner_says_to_the_office(self):
        for text, right in (('accept 5', 'approve'), ('5 ok', 'approve'), ('5 bad', 'reject'), ('ok', 'capabilities'), ('good morning', 'capabilities')):
            self.assertEqual(chat_brain.rule_based_classify(text)[0], right, text)
        with mock.patch.object(chat_brain.guardrails, 'pending', return_value=[]):
            self.assertIn('No drafts', chat_brain.fetch_drafts_waiting(self.db))

    def test_an_ai_answer_that_starts_with_the_bracket_is_read(self):
        with mock.patch.object(chat_brain.llm_router, 'chat', return_value='{"intent": "trend_count"}'):
            self.assertEqual(chat_brain.classify_intent('hello', self.db), ('trend_count', {}))

    def test_sunday_shows_the_numbers_of_the_partners(self):
        self.patches((partners, 'load', lambda: [1]), (partners, 'due_reminders', lambda *a: [1]), (partners, 'log', lambda db: {}))
        sunday = dt.datetime(2026, 11, 22, 9, tzinfo=dt.timezone.utc)
        for now, line, right in ((sunday, 'the numbers', 'the numbers'), (sunday, '', 'reminder ready'), (NOW, 'the numbers', 'reminder ready')):
            with mock.patch.object(partners, 'weekly_line', return_value=line):
                self.assertIn(right, partners.evening_line(self.db, now))

    def test_a_partner_page_that_does_not_answer_is_down(self):
        with mock.patch('urllib.request.urlopen', side_effect=OSError):
            self.assertIs(partners._is_up('https://a.test'), False)

    def test_only_a_checked_pin_with_its_picture_goes_into_the_feed(self):
        import pin_designs
        rows = []
        for aid, ok, picture in ((1, True, True), (2, False, True), (3, True, False)):
            folder = self.root / str(aid) / 'premium' / pin_designs.FOLDER
            folder.mkdir(parents=True)
            (folder / 'pins.json').write_text(json.dumps({'check': {'ok': ok}}))
            if picture:
                (folder / pin_designs.FILES[0]).write_bytes(b'x')
            rows.append((aid, 'u', self.root / str(aid)))
        with mock.patch.object(pin_designs, '_approved', return_value=rows):
            self.assertEqual(list(pinterest_rss._approved_pins(self.db)), [1])

    def test_diary_of_runs_with_a_damaged_line(self):
        path = self.root / 'runs.json'
        good = {'id': 1, 'stamp': NOW.timestamp() - 60, 'ok': True, 'fallback': False}
        path.write_text(json.dumps({'run_history': ['damaged', good]}))
        self.assertEqual(robot_health.run_history(NOW, path), [good])

    def test_hosted_runs_do_not_wait_for_an_ai_on_this_computer(self):
        import engine
        call = workforce.default_llm(self.db)
        for hosted, right in (('true', None), ('', 'local')):
            with mock.patch('llm_router.chat', return_value=None), mock.patch.object(engine.AutonomousResearchEngine, 'generate_with_ollama', return_value='local'), \
                    mock.patch.dict('os.environ', {'GITHUB_ACTIONS': hosted}):
                self.assertEqual(call('x'), right)

    def test_the_checker_really_gets_the_draft(self):
        with mock.patch.object(workforce, '_ask', return_value=None) as ask:
            workforce.check_draft({}, 'the words of the draft', 'a topic')
        self.assertIn('the words of the draft', ask.call_args[0][1])

    def test_two_pictures_go_as_one_album(self):
        row = {'key': 'k', 'words': 'w', 'steps': [{'run': '', 'copy': '', 'picture': '', 'taps': ''}]}
        self.patches((today_card, 'step_text', lambda *a: 'text'), (today_card, '_keyboard', lambda *a: []), (today_card, 'memory', lambda *a: {}),
                     (today_card, 'save', lambda *a, **k: None), (today_card, 'remember', lambda *a, **k: None))
        for count in (1, 2):
            sent = []
            ctx = {'send_text': lambda *a, **k: None, 'send_media_group': lambda p, **k: sent.append('album'), 'send_photo': lambda p, **k: sent.append('photo')}
            with mock.patch.object(today_card, 'pictures', return_value=['x'] * count):
                today_card.show(row, ctx, n=0)
            self.assertEqual(sent, ['photo'] if count == 1 else ['album'])

    def test_the_list_ends_with_dots_only_after_six(self):
        import today_tasks
        for count in (6, 7):
            rows = [{'key': str(i), 'words': f'task{i}'} for i in range(count)]
            with mock.patch.object(today_tasks, 'collect', return_value=rows), mock.patch.object(today_card, 'open_tasks', return_value=rows), mock.patch.object(today_card, 'never', return_value=[]):
                self.assertEqual('…' in today_card.list_text(self.db, NOW, self.root)[0], count == 7)

    def test_nothing_planned_and_more_wanted_gives_one_more_task(self):
        extra = {'key': 'e', 'words': 'w'}
        self.patches((today_card, 'current', lambda *a: (None, 0)), (today_card, 'save', lambda *a, **k: None), (today_card, 'open_tasks', lambda *a: [extra]),
                     (today_card, 'choose', lambda *a, **k: [extra]), (today_card, 'show', lambda row, ctx, **k: row['key']), (today_card, 'go_on', lambda ctx: 'rest'))
        for planned, more, right in (([], False, 'rest'), ([], True, 'e'), ([{'key': 'p'}], True, 'p')):
            with mock.patch.object(today_card, 'plan', return_value=planned):
                self.assertEqual(today_card.start({'now': NOW}, more), right)

    def test_the_next_post_is_never_one_that_waits_for_the_owner(self):
        import post_planner
        rows = [{'date': '2026-11-20', 'channel': 'action'}, {'date': '2026-11-20', 'channel': 'pinterest'}]
        with mock.patch.object(post_planner, 'load_plan', return_value=rows), mock.patch.object(post_planner, 'owner_today', return_value=NOW.date()):
            self.assertIn('/posted 2 ', tg_menu.owner_flow_next('/post', {'now': NOW}))

    def test_a_menu_word_is_offered_once(self):
        commands = [{'cmd': '/today', 'desc': 'x'}] * 2
        self.assertEqual(len(tg_menu.find_suggestions('/tody', commands=commands)), 1)

    def test_tags_that_are_no_words_are_left_out(self):
        self.assertEqual(listing_audit.clean_tags('budget'), [])
        self.assertEqual(listing_audit.clean_tags(['budget', 5, None, 'planner']), ['budget', 'planner'])

    def test_a_github_list_goes_on_after_a_full_page(self):
        pages = [[{'n': i} for i in range(100)], [{'n': 1}]]
        hub = types.SimpleNamespace(call=lambda verb, path: pages.pop(0))
        self.assertEqual(len(autofix.GitHub.items(hub, '/x')), 101)

    def test_a_cube_with_a_strange_plan_is_refused(self):
        folder = Path(cubes.__file__).parent / 'cube_packs/instagram-team/cube.json'
        data = json.loads(folder.read_text())
        self.assertTrue(cubes.validate_cube_pack(data, folder.parent.name))
        with self.assertRaisesRegex(ValueError, 'schedule'):
            cubes.validate_cube_pack(dict(data, schedule_hints=5), folder.parent.name)


class ThirdLook(Folder):
    """The order desk and the last ones that matter."""
    TODAY = dt.date(2027, 1, 8)

    def read(self, text):
        import order_read
        return order_read.read(text, self.TODAY)

    def test_the_words_of_an_order(self):
        tabs = lambda text: [(t['name'], [c['name'] for c in t['columns']]) for t in self.read(text)['spec']['tabs']]
        self.assertEqual(tabs('A spreadsheet for my wedding: guest, address, thank you sent'), [('Guests', ['Guest', 'Address', 'Thank you sent'])])
        self.assertEqual(tabs('Client jobs done: name, phone, city, amount'), [('Clients', ['Name', 'Phone', 'City', 'Amount'])])
        for menu, more in (('open/paid', []), ('draft/sent', ['Payment status'])):
            self.assertEqual(tabs(f'Invoice tracker with columns: client, amount, status ({menu}). Show me what is not paid yet and open')[0][1], ['Client', 'Amount', 'Status'] + more)

    def test_the_pages_of_an_order(self):
        pages = lambda text: self.read(text)['spec']['pages']
        self.assertEqual([p['span'] for p in pages('A printable planner. Daily page: priorities, water, mood. Weekly page: goals, meals')], ['day', 'week'])
        self.assertEqual([s['type'] for s in pages('A printable log book with columns: date, plant, height')[0]['sections']], ['table'])

    def test_how_big_an_order_is(self):
        import order_read
        for count, parts, right in ((22, 2, 'small'), (23, 2, 'medium'), (22, 3, 'medium'), (45, 4, 'medium'), (46, 4, 'large')):
            order = {'reqs': [0] * count}
            order_read.measure(order, parts)
            self.assertEqual((order['size'], order['days']), (right, order_read.DAYS[right]))
        self.assertEqual(order_read._pages({}), 0)

    def test_one_letter_has_no_number_and_two_have(self):
        import order_files
        self.patches((order_resume, 'lines', lambda person: []), (order_resume, 'LAYOUTS', ()), (order_files, 'fits_pdf', lambda line: True), (order_files, 'neutral', lambda path: None),
                     (order_resume, 'letter_docx', lambda *a: None), (order_resume, 'letter_pdf', lambda *a: None))
        for targets, letters, right in ((1, 1, ['a-b-letter.docx', 'a-b-letter.pdf']), (2, 1, ['a-b-letter.docx', 'a-b-letter.pdf']),
                                        (2, 2, ['a-b-letter-1.docx', 'a-b-letter-1.pdf', 'a-b-letter-2.docx', 'a-b-letter-2.pdf'])):
            files, _facts = order_resume.build(self.root, {'name': 'A B', 'targets': ['x'] * targets}, letters=letters)
            self.assertEqual(files, right)

    def test_a_place_without_a_name_is_no_job(self):
        self.assertIsNone(order_resume._job('I helped (2020 - 2021)'))
        self.assertEqual(order_resume._job('I helped at the animal shelter (2020 - 2021)')[0], 'Animal shelter')

    def test_a_note_of_a_sale_is_kept(self):
        for note, right in (('  from the fair ', 'from the fair'), (None, '')):
            with sales_ledger.get_db_connection(self.db) as conn:
                conn.execute('DELETE FROM sales')
            sales_ledger.record_sale('5', note=note, db_path=self.db)
            with sales_ledger.get_db_connection(self.db) as conn:
                self.assertEqual(conn.execute('SELECT note FROM sales').fetchall()[0][0], right)

    def test_the_last_step_to_a_word(self):
        self.assertEqual([tg_menu.levenshtein_distance(a, b) for a, b in (('a', 'ab'), ('', 'abc'), ('abc', ''), ('Today', 'today'))], [1, 3, 3, 0])

    def test_old_columns_of_a_live_pack(self):
        import sheet_check
        (self.root / 'pack.xlsx').write_bytes(b'x')
        cell = lambda value: {'value': value}
        cells = {('Bills', 'A1'): cell('My bills'), ('Bills', 'A12'): cell('Name'), ('Bills', 'B12'): cell('Amount'),
                 ('Late', 'A13'): cell('Name'), ('Late', 'B13'): cell('Amount'), ('Dashboard', 'A1'): cell('x'), ('Dashboard', 'B1'): cell('y')}
        with mock.patch.object(sheet_check, 'Book', return_value=types.SimpleNamespace(sheets=['Dashboard', 'Bills', 'Late'], cells=cells)):
            tabs = live_rebuild.old_tabs(self.root)
        self.assertEqual([(t['name'], [c['name'] for c in t['columns']]) for t in tabs], [('Bills', ['Name', 'Amount'])])

    def test_the_evening_card_begins_at_half_past_seven(self):
        import daily_report
        import message_diet
        for clock, right in (((19, 29), 'morning'), ((19, 30), 'evening')):
            with mock.patch.object(message_diet.notification_hours, 'local_now', return_value=dt.datetime(2026, 11, 20, *clock)), \
                    mock.patch.object(message_diet, 'card', side_effect=lambda kind, *a: kind):
                self.assertEqual(daily_report.report_text(self.db, NOW), right)

    def test_a_cube_with_two_agents_has_a_left_hand(self):
        folder = Path(cubes.__file__).parent / 'cube_packs/instagram-team/cube.json'
        made = cubes.validate_cube_pack(json.loads(folder.read_text()), folder.parent.name)
        self.assertGreater(len(made['agents']), 1)
        self.assertEqual(made['left_hand'], made['agents'][1])

    def test_a_listing_without_a_number_keeps_an_empty_one(self):
        self.assertEqual([listing_audit.audit_product({'id': i})['product_id'] for i in ('p1', None)], ['p1', ''])

    def test_when_the_owner_puts_a_task_off(self):
        self.assertEqual(today_card.REST.get(1), 1)
        row = {'key': 'k', 'words': 'w', 'steps': [{}]}
        said = []
        self.patches((today_card, 'current', lambda *a: (row, 0)), (today_card, 'remember', lambda *a, **k: None), (today_card, 'go_on', lambda ctx, text='': said.append(text)))
        for later in (0, 1):
            with mock.patch.object(today_card, 'memory', return_value={'later': later}):
                today_card.press({'now': NOW, 'db_path': self.db}, 'later')
        self.assertIn('repu', said[0])
        self.assertNotIn('repu', said[1])

    def test_ten_shop_numbers_are_shown_the_rest_is_counted(self):
        import tg_listed
        for count, more in ((10, False), (11, True)):
            with mock.patch.object(tg_listed, 'listed_ids', return_value=list(range(1, count + 1))):
                self.assertEqual(' +1)' in tg_listed.status_line(self.db), more)


if __name__ == '__main__':
    unittest.main()
