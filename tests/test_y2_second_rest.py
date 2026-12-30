"""Y2 endless list: the wrong changes of the second list that were still open and matter (docs/Y2-MUTANTS.md)."""
import contextlib
import datetime as dt
import os
import types
import unittest
from pathlib import Path
from unittest import mock

import buyer_check
import cowork_gate
import doctor
import free_sample
import guardrails
import gumroad_autolist as auto
import gumroad_retitle
import injection_guard
import llm_provider_state
import llm_router
import notify
import owner_todo
import pin_queue
import post_planner
import product_council
import product_qa_deep
import promise_check
import prompt_guard
import recipe_runner
import run_failure
import sell_ready
import selltest
import selltest_posts
import selltest_site
import tg_sell
import title_safety
import upload_pack
import worker_daemon
from tests.test_y2_second_shop import Folder, NOW


class Shop(Folder):
    def test_a_title_the_files_back_is_kept_only_when_no_live_title_is_like_it(self):
        import file_facts
        import listing_truth
        self.patches((file_facts, 'read', lambda folder: {}), (listing_truth, 'wrong_words', lambda *a: []), (listing_truth, 'title_shape', lambda *a: []),
                     (listing_truth, 'topic_mismatch', lambda *a: False), (listing_truth, 'true_title', lambda *a: 'From the files'))
        title = 'Household Budget Tracker with Totals'
        self.assertEqual(gumroad_retitle.fact_title(title, self.root, []), title)
        self.assertEqual(gumroad_retitle.fact_title(title, self.root, [title]), 'From the files')
        self.assertEqual(gumroad_retitle.fact_title('', self.root, []), 'From the files')
        with mock.patch.object(listing_truth, 'wrong_words', return_value=['x']):
            self.assertEqual(gumroad_retitle.fact_title(title, self.root, []), 'From the files')

    def test_a_short_title_has_at_most_six_words(self):
        for title, right in (('Freelancers One Two Three Four Spreadsheet', True), ('Freelancers One Two Three Four Five Spreadsheet', False),
                             ('Freelancers One Two for Three Four Spreadsheet', True), ('One Spreadsheet', False), ('Freelancers One', False)):
            self.assertIs(buyer_check.short_title(title, 'sheets', 'Freelancers'), right, title)

    def test_the_inside_picture_never_comes_from_the_shop_folder_itself(self):
        with mock.patch.object(buyer_check.sell_ready, 'truth_source', return_value=self.root), self.assertRaisesRegex(ValueError, 'Real source files missing'):
            buyer_check.inside_image(self.root)

    def test_a_student_pack_is_named_for_students(self):
        import product_builder
        source = self.root / 'source'
        source.mkdir()
        for buyer, name, kind, students in (('Student in a dorm', 'Notes', 'notion', True), ('Anybody', 'Student Notes', 'notion', True),
                                            ('Anybody', 'Notes', 'notion', False), ('Student', 'Notes', 'sheets', False)):
            (source / 'listing.md').write_text(f'**Buyer:** {buyer}\n')
            with mock.patch.object(buyer_check.sell_ready, 'truth_source', return_value=source), \
                    mock.patch.object(product_builder, 'spec_from_folder', return_value={'name': name}):
                self.assertEqual(buyer_check._fixed_title_choice(self.root / 'pack', kind)[1] == 'Students', students, (buyer, name, kind))

    def test_the_topic_of_a_title_fits_into_a_tag(self):
        self.assertEqual(upload_pack._title_keyword('Accountability Log for Homes'), 'accountability log' if 'log' in upload_pack._PRODUCT_NOUNS else '')
        self.assertEqual(upload_pack._title_keyword('Housekeepings Planner'), 'planner')          # 21 letters together
        self.assertEqual(upload_pack._title_keyword('Housekeeping Planner'), 'housekeeping planner')   # exactly 20

    def test_a_title_line_is_read_only_while_there_is_no_title(self):
        body = '\n## Description\nWords.\n## Tags\none, two, three\n## What you get\n- a.pdf\n'
        for start, title in (('Title: Weekly Planner\nTitle: Second', 'Weekly Planner'), ('# Real Name\nTitle: Second', 'Real Name')):
            self.assertIn(title, upload_pack._listing(start + body))

    def test_the_cover_named_in_the_steps_is_the_real_one(self):
        images = [Path('one.png'), Path('two.png')]
        for roles, cover in (([tg_sell.ROLE_COVER, tg_sell.ROLE_GALLERY], 'one.png'), ([tg_sell.ROLE_GALLERY, tg_sell.ROLE_GALLERY], 'one.png'),
                             ([tg_sell.ROLE_THUMBNAIL, tg_sell.ROLE_GALLERY], 'cover image')):
            text = tg_sell.checklist_text(1, [Path('product.zip')], images, roles)
            lines = [line for line in text.splitlines() if 'over' in line and cover in line]
            self.assertTrue(lines, (roles, text))
        only_gallery = tg_sell.checklist_text(1, [Path('product.zip')], images, [tg_sell.ROLE_GALLERY] * 2)
        self.assertEqual(only_gallery.count('one.png'), 1, only_gallery)             # the cover is not named again as a preview

    def test_texts_without_a_condition_word_are_left_alone(self):
        for text in ('An  open   plan', 'an focus group', 'weekly plan , with a gap'):
            self.assertEqual(title_safety.neutral_condition(text), text)

    def test_titles_without_a_description_make_no_pin(self):
        import pin_ready
        self.patches((cowork_gate, 'clean', lambda text, facts: (text, [])), (cowork_gate, 'title_problems', lambda text: []), (pin_ready, 'text_problems', lambda *a: []))
        for raw, pins in (({'titles': ['A', 'B'], 'descriptions': ['d']}, [('A', 'd'), ('B', 'd')]), ({'titles': ['A']}, []), ({'descriptions': ['d']}, [])):
            with mock.patch.object(pin_queue, '_texts', return_value=raw):
                self.assertEqual(pin_queue.checked_pairs(1, {'a': 1}), pins)

    def test_the_site_map_refuses_a_folder_that_is_only_a_link(self):
        real = self.root / 'elsewhere'
        real.mkdir()
        (real / 'index.html').write_text('x')
        site = self.root / 'site'
        site.mkdir()
        (site / 'page').symlink_to(real)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            selltest_site.sitemap(site, self.db)


class FreeSample(Folder):
    def test_a_sample_is_only_made_from_a_real_folder(self):
        real = self.root / 'real'
        real.mkdir()
        (self.root / 'upload').mkdir()
        pack = {'id': 1, 'folder': '1-a'}
        self.patches((selltest, 'products_root', lambda folder: self.root), (selltest, 'active', lambda db: None),
                     (sell_ready, 'evaluate_pack', lambda *a: {'status': 'BROKEN'}))
        source, upload = self.root / '1-a', self.root / 'upload' / '1-a'
        for make, words in ((lambda: None, 'Real source'), (lambda: source.symlink_to(real), 'Real source'),
                            (lambda: (source.unlink(), source.mkdir(), upload.symlink_to(real)), 'Real source'), (upload.unlink, 'not READY')):
            make()
            with self.assertRaisesRegex(ValueError, words):
                free_sample.build(1, self.root, self.db, member_spec=pack)

    def test_no_picture_on_a_full_page(self):
        import sample_pdf
        (self.root / 'a.pdf').write_bytes(b'as before')
        for low, room in ((190, False), (197, False)):
            with mock.patch('pack_upgrade.read_pdf', return_value={}), mock.patch.object(sample_pdf, 'pdf_pages', return_value=[((600, 800), [f' Tf 40 {low} Td '])]):
                self.assertIs(free_sample.add_photo(self.root / 'a.pdf', self.root / 'none.png'), room)
        self.assertEqual((self.root / 'a.pdf').read_bytes(), b'as before')


class Posts(Folder):
    def test_posts_already_made_are_kept_once_and_a_row_of_pictures_brings_its_link(self):
        import selltest_learning
        import tg_listed
        run = {'start_day': '2026-11-20', 'packs': [{'id': 1, 'folder': '1-a', 'title': 'Weekly Planner', 'start_day': '2026-11-20'},
                                                   {'id': 2, 'folder': '2-b', 'title': 'Late Planner', 'start_day': '2026-12-20'}]}
        link = 'https://example.com/l/a'
        items = [{'pack_id': f, 'channel': c, 'caption': 'old', 'asset': 'x', 'ready': True, 'status': 'todo'} for f in ('1-a', '2-b') for c in ('pinterest', 'carousel')]
        self.patches((tg_listed, 'all_listed', lambda *a: [{'id': 1, 'url': link}, {'id': 2, 'url': link}]), (free_sample, 'links', lambda *a: {}),
                     (selltest_posts, '_assets', lambda *a: None), (post_planner, 'ready_items', lambda *a: items), (selltest_site, 'tracked_link', lambda url, source: url + '?' + source),
                     (selltest_learning, 'stop_pins', lambda plan, rules, now: plan), (selltest_learning, 'rules', lambda *a: {}), (auto, 'enabled', lambda *a: False))
        first = selltest_posts.build(self.root, run, [], self.db, NOW)
        days = {row['date'] for row in first}
        self.assertEqual((len(days), '2026-12-10' in days), (28, False))              # two times 14 days, and nothing between them
        for row in first:
            self.assertEqual('\nLink: ' + link in str(row.get('caption')), row['channel'] == 'carousel')
        done = dict(first[0], status='done')
        older = {'post_id': 'older', 'status': 'done'}
        dropped = {'post_id': 'dropped', 'status': 'todo'}
        again = selltest_posts.build(self.root, run, [older, dropped, done], self.db, NOW)
        ids = [row['post_id'] for row in again]
        self.assertEqual((ids.count(done['post_id']), ids.count('older'), ids.count('dropped')), (1, 1, 0))

    def test_only_open_posts_from_today_on_are_counted(self):
        day = post_planner.owner_today(NOW)
        rows = [{'status': 'todo', 'channel': 'pinterest', 'date': (day + dt.timedelta(days=back)).isoformat(), 'ready': True} for back in (-1, 0, 1)]
        rows += [dict(rows[1], status='done'), dict(rows[1], channel='action', ready=False)]
        self.patches((selltest, 'sync_ready', lambda *a: {}), (selltest, 'running', lambda *a: True), (selltest_posts, 'build', lambda *a: rows))
        found = post_planner.refresh_ready_plan(products_dir=self.root, db_path=self.db, now=NOW, plan_path=self.root / 'plan.json')
        self.assertEqual((found['posts'], found['ready']), (2, 4))


class Promises(Folder):
    def test_a_build_is_late_after_two_finished_rounds(self):
        import product_pipeline
        product_pipeline.connect(self.db).close()
        hour = dt.timedelta(hours=1)
        approved = NOW - hour
        self.patches((product_pipeline, 'buildable', lambda *a: True))
        for rounds, late in (([approved, NOW], False), ([approved + hour / 4, NOW], True), ([approved + hour / 4, NOW + hour], False)):
            with contextlib.closing(guardrails.connect(self.db)) as conn, conn:
                conn.execute('CREATE TABLE IF NOT EXISTS product_builds(approval_id INTEGER, status TEXT, folder TEXT)')
                conn.execute('CREATE TABLE IF NOT EXISTS promise_cycles(stamp TEXT)')
                conn.execute('DELETE FROM promise_cycles')
                conn.execute('DELETE FROM approvals')
                conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status,decided_ts) VALUES(1,?,'public_draft','t','{}','approved',?)", (approved.isoformat(),) * 2)
                conn.executemany('INSERT INTO promise_cycles(stamp) VALUES(?)', [(stamp.isoformat(),) for stamp in rounds])
            self.assertEqual('Promise build' in str(promise_check.check(self.db, self.root, NOW)), late, rounds)

    def test_a_pack_with_a_sale_is_measured_even_when_its_views_are_unknown(self):
        guardrails.connect(self.db).close()
        day = post_planner.owner_today(NOW).isoformat()
        self.patches((selltest, 'active', lambda *a: {'packs': [{'id': 1}, {'id': 2}]}), (selltest, 'running', lambda *a: True), (selltest, 'day_number', lambda *a: 3))
        for sales, waiting in ((0, 2), (1, 1)):
            rows = [{'id': 1, 'day': day, 'views_unknown': True, 'sales': sales}]
            with mock.patch.object(selltest, 'stats', return_value=rows):
                self.assertIn(f'{waiting} Packs numbers raaledu', str(promise_check.check(self.db, self.root, NOW)))


class Council(Folder):
    def test_two_real_uses_make_a_better_answer_than_one(self):
        self.assertIn('basic template', product_council.buyer_fallback('A dashboard')['answer'])
        self.assertIn('beyond basic', product_council.buyer_fallback('A dashboard with formulas')['answer'])

    def test_a_check_without_a_draft_number_writes_nothing_down(self):
        with mock.patch.object(product_council, 'log_debate') as note:
            product_council.rules_council(None, 'Text', db_path=self.db)
            note.assert_not_called()
            product_council.rules_council(5, 'Text', db_path=self.db)
            note.assert_called_once()

    def test_when_calls_are_scarce_the_buyer_is_not_an_ai(self):
        import rest_window
        ok = {'verdict': 'OK', 'weaknesses': []}
        self.patches((guardrails, 'is_killed', lambda *a: False), (rest_window, 'in_rest_window', lambda *a: False), (product_council.cubes, 'is_kind_enabled', lambda *a, **k: True),
                     (guardrails, 'can_call_llm', lambda *a: True), (product_council, 'run_critic', lambda *a, **k: (dict(ok), 0)),
                     (product_council, 'log_debate', lambda *a, **k: None))
        for mode, asked in (('critical_only', False), ('light', True)):
            with mock.patch.object(product_council, '_budget_mode', return_value=mode), \
                    mock.patch.object(product_council, 'run_buyer', return_value=({'conviction': 9, 'answer': 'a'}, 0)) as buyer:
                with contextlib.suppress(Exception):                   # only the question to the buyer counts here
                    product_council.run_council(None, 'Text', db_path=self.db)
            self.assertIs(buyer.call_args.kwargs['allow_ai'], asked, mode)


class Providers(Folder):
    def test_a_log_that_cannot_be_opened_is_no_long_failure(self):
        with mock.patch.object(llm_provider_state, 'snapshots', return_value=[]):
            self.assertIs(llm_provider_state.cloudflare_long_failure(str(self.root / 'none.db'), NOW.timestamp()), False)

    def test_the_reason_of_a_silent_model(self):
        self.patches((guardrails, 'can_call_llm', lambda *a: True), (llm_router, '_targets', lambda: [('Groq', 'm', 'https://example.com', {}, None)]))
        state = {'reason': '', 'capped': False, 'breaker': 'closed'}
        for text, change, reason in ((None, {'capped': True}, 'Model daily cap reached'), (None, {'breaker': 'open'}, 'Circuit cooling down: Provider request failed'),
                                     (None, {}, 'Provider skipped by budget or circuit'), ('ok', {'capped': True}, '')):
            with mock.patch.object(llm_router, '_request_json', return_value=(text, None)), \
                    mock.patch.object(llm_router.provider_state, 'health', return_value=dict(state, **change)):
                found = llm_router.health(db_path=self.db)
            self.assertEqual(found[0]['reason'], reason, (text, change))


class Robot(Folder):
    def test_three_letters_are_no_file_name(self):
        for name in ('abc.py', 'abcd.py', 'setup.py'):
            (self.root / name).write_text('')
        with mock.patch.object(run_failure, 'ROOT', self.root):
            self.assertIsNone(run_failure.likely_file_for_test('test_zabcz.A.test_b'))
            self.assertEqual(run_failure.likely_file_for_test('test_zabcdz.A.test_b'), 'abcd.py')

    def test_the_sell_test_row_names_only_the_links_that_are_missing(self):
        guardrails.connect(self.db).close()
        day = NOW.astimezone(doctor.IST).date().isoformat()
        for pack, words in (({'listed_url': 'x', 'sample_url': 'x'}, None), ({'sample_url': 'x'}, 'missing listed link'), ({'listed_url': 'x'}, 'missing sample link')):
            with mock.patch.object(selltest, 'active', return_value={'packs': [dict(pack, id=1)]}), mock.patch.object(selltest, 'day_number', return_value=3), \
                    mock.patch.object(selltest, 'stats', return_value=[{'id': 1, 'day': day}]):
                rows = [row['reason'] for row in doctor.detect_all_stuck_items(self.db, NOW.timestamp()) if row['category_type'] == 'selltest']
            self.assertEqual(rows, [] if words is None else [f'Selltest #1: {words}'])

    def test_a_failed_backup_check_keeps_its_own_words_only_when_they_are_about_the_backup(self):
        import backup_check
        guardrails.connect(self.db).close()
        self.patches((doctor, '_backup_checkable', lambda root: True))
        for words, shown in (('Backup is old', 'Backup is old'), ('the backup is old', 'the backup is old'), ('no such file', 'Backup check fail ayindi')):
            with mock.patch.object(backup_check, 'verify', side_effect=ValueError(words)):
                rows = [row['reason'] for row in doctor.detect_all_stuck_items(self.db, NOW.timestamp()) if row['category_type'] == 'backup']
            self.assertEqual(rows, [shown])

    def test_only_a_task_with_a_number_is_noted_as_a_task(self):
        guardrails.connect(self.db).close()
        base = {'kind': 'retry', 'reason': 'r', 'raw': {}}
        for kind, ident, number in (('scheduled_mission', 7, 7), ('office_request', 7, None)):
            with contextlib.closing(guardrails.connect(self.db)) as conn, conn:
                conn.execute('CREATE TABLE IF NOT EXISTS office_requests(id TEXT, receipt TEXT)')
            with mock.patch.object(doctor, 'detect_all_stuck_items', return_value=[dict(base, category_type=kind, item_key=f'{kind}:7', ident=ident)]), \
                    mock.patch.object(doctor, 'record_case') as note:
                doctor.heal_stuck_items(self.db, NOW.timestamp())
            self.assertEqual(note.call_args.kwargs['facts']['task_id'], number, kind)

    def test_a_recipe_is_found_by_its_full_and_by_its_short_name(self):
        path = self.root / 'one.yaml'
        path.write_text('name: One\ntasks:\n')
        with mock.patch.object(recipe_runner, 'BASE_DIR', str(self.root)):
            for name in ('one.yaml', str(path)):
                self.assertNotIn('not found', str(recipe_runner.run_recipe(name, db_path=self.db, dry_run=True)), name)
            self.assertIn('not found', str(recipe_runner.run_recipe('two.yaml', db_path=self.db, dry_run=True)))
        with mock.patch.object(os.path, 'join', side_effect=AssertionError('a full name is used as it is')), mock.patch.object(recipe_runner, '_load_yaml', side_effect=OSError):
            with contextlib.suppress(OSError):
                recipe_runner.run_recipe(str(path), db_path=self.db, dry_run=True)

    def test_a_stopped_clean_up_is_never_told_as_done(self):
        import workforce
        self.patches((guardrails, 'is_killed', lambda *a: False), (guardrails, 'automation_allowed', lambda *a: True), (workforce, 'ensure_daily_plan', lambda *a: None),
                     (workforce, 'run_once', lambda **k: {'ran': 0, 'failed': 0}), (workforce, 'default_llm', lambda *a: None),
                     (worker_daemon.improver, 'promote_if_better', lambda *a: None), (worker_daemon.improver, 'evolve', lambda *a, **k: None),
                     (worker_daemon.coder, 'verify_approved', lambda *a: []))
        for cleaned, words in (({'rows': 1}, 'maintenance done'), ({'stopped': 'x'}, 'maintenance STOPPED')):
            with mock.patch.object(worker_daemon.maintenance, 'run_if_due', return_value=cleaned), mock.patch.object(workforce, 'heartbeat') as beat:
                with contextlib.suppress(Exception):                   # what follows (messages) is not the point here
                    worker_daemon.one_pass(self.db, write_snapshot=False)
            self.assertIn(words, beat.call_args_list[0].args[0])

    def test_the_line_of_a_draft_says_what_will_happen(self):
        import auto_approve
        self.patches((guardrails, 'pending', lambda *a: [{'id': 1, 'title': 'T'}]), (auto_approve, 'effective_settings', lambda *a: {'enabled': True}))
        for entry, words in (({'why': 'ready'}, 'auto-approve'), ({'action': 'approve'}, 'auto-approve'), ({'action': 'reject'}, 'auto-reject'), ({'why': 'off'}, '24h rule')):
            with mock.patch.object(auto_approve, '_plan', return_value=[dict(entry, id=1)]):
                self.assertIn(words, str(owner_todo._drafts(self.db, NOW)), entry)
        self.assertEqual((owner_todo.ALL_MAX, owner_todo.STALE_DAYS, post_planner.READY_DAYS), (25, 14, 30))

    def test_an_empty_message_stays_empty(self):
        for nothing in ('', None):
            self.assertEqual(notify._scrub_outgoing(nothing), '')


class Strangers(Folder):
    def test_a_found_text_is_cut_after_120_letters(self):
        import re
        with mock.patch.object(injection_guard, '_PATTERNS', [('long', re.compile('x+'), 'high')]):
            for letters, shown in ((120, 'x' * 120), (121, 'x' * 117 + '...')):
                self.assertEqual(injection_guard.scan_text('x' * letters)[0].match, shown)

    def test_a_packed_text_needs_forty_eight_letters(self):
        import base64
        block = base64.b64encode(bytes(range(200, 236))).decode()
        self.assertEqual(len(block), 48)
        self.assertTrue(prompt_guard._is_base64_blob(block))
        self.assertFalse(prompt_guard._is_base64_blob(block[:44]))


class DeepCheck(Folder):
    def test_only_a_sheet_that_promises_a_sum_and_has_none_is_a_fault(self):
        class Page:
            freeze_panes, column_dimensions, max_row, max_column = 'A2', {}, 2, 1

            def __init__(self, values):
                self.values = values

            def iter_rows(self, values_only=False):
                return [[types.SimpleNamespace(value=value)] for value in self.values]

        for words, formula, fault in (('Total', None, True), ('auto fill', None, True), ('Total', '=1+1', False), ('Notes', None, False)):
            book = mock.MagicMock(sheetnames=['Page'])
            book.__getitem__.return_value = Page([words, formula])
            reader = types.SimpleNamespace(load_workbook=lambda *a, **k: book)
            kinds = [row['kind'] for row in product_qa_deep._check_xlsx_openpyxl('a.xlsx', 'a.xlsx', reader)[0]]
            self.assertEqual('missing_formula' in kinds, fault, (words, formula))

    def test_a_letter_page_counts_as_letter(self):
        (self.root / 'planner.pdf').write_bytes(b'x')
        for size, missing in (((612, 792), 'A4'), ((595.28, 841.89), 'US Letter'), ((612, 797), 'A4, US Letter'), ((617, 792), 'A4, US Letter')):
            with mock.patch.object(product_qa_deep, '_check_pdf', return_value=([], {'sizes': [size]})):
                rows = [row['detail'] for row in product_qa_deep.check_folder(str(self.root))['problems'] if row['kind'] == 'missing_pdf_size']
            self.assertEqual([row.split('missing: ')[1] for row in rows], [missing], size)
        with mock.patch.object(product_qa_deep, '_check_pdf', return_value=([], {'sizes': [(612, 792), (595.28, 841.89)]})):
            self.assertEqual(product_qa_deep.check_folder(str(self.root))['problems'], [])


if __name__ == '__main__':
    unittest.main()
