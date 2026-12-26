"""Y2-D-2: guards of the shop that no test watched (found by tools/test_mutants.py: the guard was taken out and nothing turned red).

Each test names what would go wrong for a buyer or the owner without the guard. No network, no real clock."""
import datetime as dt
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import file_upgrade
import guardrails
import gumroad_api
import gumroad_autolist as auto
import gumroad_handoff
import listing_repairs
import product_builder
import product_pipeline
import sell_ready

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)      # a Wednesday
DAY = '2026-12-16'


class Shop(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.db = str(self.home / 'robot.db')
        guardrails.connect(self.db).close()


class Limits(Shop):
    def test_the_week_of_ai_calls_ends_on_sunday(self):
        with guardrails.connect(self.db) as conn:
            for day, calls in (('2026-12-13', 700), ('2026-12-14', 5), ('2026-12-16', 6)):        # Sunday, Monday, Wednesday
                conn.execute('INSERT INTO usage_log(day,llm_calls) VALUES(?,?)', (day, calls))
        with mock.patch('guardrails.today', return_value=DAY):
            self.assertEqual(guardrails.weekly_calls(self.db), 11)

    def test_a_locked_database_does_not_look_like_the_pause_button(self):
        with mock.patch('guardrails.connect', side_effect=sqlite3.OperationalError('database is locked')):
            self.assertIs(guardrails.is_paused(self.db), False)

    def test_the_shop_check_names_the_pause_as_its_reason(self):
        guardrails.set_paused(True, self.db)
        with mock.patch.object(auto, 'enabled', return_value=True):
            self.assertIn('/resume', listing_repairs.skip_reason(self.db, NOW))

    def test_a_closed_title_item_is_told_once(self):
        auto.put(listing_repairs.STORE_TODO_KEY, [{'aid': 7, 'what': 'title'}, {'aid': 7, 'what': 'files'}], self.db)
        self.assertIs(listing_repairs.close_title_item(7, self.db), True)
        self.assertIs(listing_repairs.close_title_item(7, self.db), False)
        self.assertEqual(auto.get(listing_repairs.STORE_TODO_KEY, [], self.db), [{'aid': 7, 'what': 'files'}])


class Api(Shop):
    def client(self):
        return gumroad_api.Client('fixture')

    def test_a_product_answer_about_another_product_is_refused(self):
        client = self.client()
        with mock.patch.object(client, '_request', return_value={'product': {'id': 'other'}}):
            with self.assertRaises(gumroad_api.APIError):
                client.get_product('mine')

    def test_an_empty_file_is_never_uploaded(self):
        client, empty = self.client(), self.home / 'product.zip'
        empty.touch()
        with mock.patch.object(client, '_request') as request, self.assertRaises(gumroad_api.APIError):
            client.upload_file(empty)
        request.assert_not_called()

    def test_only_an_unclear_answer_counts_as_maybe_sent(self):
        """sent = True: look again later, never upload twice. sent = False: the shop said no, nothing changed."""
        path = self.home / 'product.zip'
        path.write_bytes(b'PK')
        for status, sent in ((None, True), (500, True), (503, True), (429, True), (404, False), (422, False)):
            client = self.client()
            with self.subTest(status), mock.patch.object(client, 'upload_file', return_value='https://example.com/f'), \
                    mock.patch.object(client, '_request', side_effect=gumroad_api.APIError('x', status)):
                with self.assertRaises(gumroad_api.APIError) as caught:
                    client.replace_files('mine', path, 'product.zip')
                self.assertIs(caught.exception.sent, sent)


class Listing(Shop):
    def test_a_refused_shop_link_is_not_a_listing(self):
        row = {'aid': 5, 'title': 'Planner'}
        with mock.patch('gumroad_samples.rows', return_value=[]), mock.patch('gumroad_bundles.rows', return_value=[]), \
                mock.patch('tg_listed.set_listed', return_value={'ok': False}), mock.patch('selltest.start_listed') as start:
            self.assertIs(auto._record_live(row, 'https://example.com/l/x', self.db, None, NOW), False)
        start.assert_not_called()

    def test_a_bundle_link_is_kept_with_the_bundles(self):
        row = {'aid': 5, 'title': 'Three planners'}
        with mock.patch('gumroad_samples.rows', return_value=[]), mock.patch('gumroad_bundles.rows', return_value=[{'aid': 5}]), \
                mock.patch('gumroad_bundles.save_link', return_value={'ok': True}) as save, mock.patch('tg_listed.set_listed') as single:
            self.assertIs(auto._record_live(row, 'https://example.com/l/x', self.db, None, NOW), True)
        save.assert_called_once()
        single.assert_not_called()

    def test_an_attempt_without_a_product_number_never_reaches_the_shop(self):
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts(aid,tries,day,state) VALUES(5,1,?,'failed')", (DAY,))
        client = mock.Mock()
        for aid in (5, 6):
            self.assertIn('ID ledu', auto.change_listing(aid, db_path=self.db, now=NOW, client=client))
        self.assertEqual(client.mock_calls, [])

    def test_an_old_probe_without_a_time_does_not_start_selling(self):
        auto.put('probe', {'ok': False, 'reason': 'x'}, self.db)
        with mock.patch.object(auto, 'configured_token', return_value='fixture'), mock.patch.object(auto, '_ensure_profiles', return_value=[]), \
                mock.patch.object(auto, 'probe') as probe, mock.patch.object(guardrails, 'automation_allowed', return_value=True):
            self.assertIs(auto.maybe_start(self.db, None, NOW, mock.Mock(), lambda _t: True), False)
        probe.assert_not_called()
        self.assertFalse(auto.enabled(self.db))

    def test_a_pack_that_is_not_sellable_gets_no_upload_kit(self):
        pack = self.home / '5-planner'
        pack.mkdir()
        with mock.patch('listing_lint.quality_report', return_value={'ok': True}), \
                mock.patch.object(sell_ready, 'evaluate_pack', return_value={'status': 'BLOCKED', 'top_fixes': ['cover missing']}):
            with self.assertRaisesRegex(ValueError, 'Pack gate: cover missing'):
                gumroad_handoff.build(pack)


class NewFiles(Shop):
    def reserve(self, number):
        folder = self.home / str(number)
        folder.mkdir(exist_ok=True)
        (folder / file_upgrade.FILE_NAME).write_bytes(b'new file')
        pack = (number, f'p{number}', 'https://example.com/l/x', folder, f'hash{number}')
        return file_upgrade._reserve(pack, {'files': [{'id': 'f', 'size': 3}]}, 'old', DAY, NOW, self.db)

    def test_no_more_products_a_day_than_the_limit(self):
        answers = [self.reserve(n) for n in range(1, file_upgrade.MAX_PER_DAY + 2)]
        self.assertEqual(answers, [True] * file_upgrade.MAX_PER_DAY + [False])
        self.assertIs(self.reserve(1), True)                    # a product that is counted already takes no new place

    def test_a_lost_answer_is_settled_when_the_waiting_time_is_over(self):
        client = mock.Mock()
        client.get_product.return_value = {'files': [{'id': 'f', 'size': 3, 'name': 'x'}]}
        self.reserve(1)
        for hours, state in ((file_upgrade.WAIT_HOURS - 0.1, 'working'), (file_upgrade.WAIT_HOURS, 'retry')):
            self.assertEqual(file_upgrade.settle(client, self.db, self.home, NOW + dt.timedelta(hours=hours)), [])
            self.assertEqual([r['state'] for r in file_upgrade.receipts(self.db)], [state])

    def test_a_bundle_waits_for_a_member_that_still_uploads(self):
        bundle = {'aid': 9, 'members': [1, 2], 'buyer': 'families'}
        def ready(listed, done, busy):
            with mock.patch.object(auto, 'records', return_value={n: {'state': 'listed'} for n in listed}), \
                    mock.patch.object(file_upgrade, 'waiting', return_value=[(n,) for n in busy]), \
                    mock.patch.object(file_upgrade, 'receipts', return_value=[{'aid': n, 'state': 'done'} for n in done]), \
                    mock.patch('gumroad_bundles.rows', return_value=[bundle]), mock.patch('live_rebuild.due', return_value=False), \
                    mock.patch.object(file_upgrade, '_upload_folder', return_value=None) as looked:
                file_upgrade.refresh_bundles(self.db, self.home)
            return looked.called
        self.assertTrue(ready([9], [1], []))
        self.assertFalse(ready([], [1], []), 'the bundle is not in the shop')
        self.assertFalse(ready([9], [], []), 'no member is new')
        self.assertFalse(ready([9], [1], [2]), 'a member is still on its way')
        self.assertFalse(ready([9], [1], [9]), 'the bundle itself is on its way')

    def test_a_bundle_without_its_record_is_a_problem(self):
        with mock.patch('gumroad_bundles.rows', return_value=[]):
            self.assertEqual(file_upgrade.bundle_problems(9, self.home, self.db), ['bundle record is missing'])


class Building(Shop):
    def test_one_try_a_day_and_never_two_builders_at_once(self):
        with mock.patch.object(product_pipeline.time, 'time', return_value=1000.0):
            self.assertTrue(product_pipeline._reserve(5, '2026-12-16', self.db))
            self.assertIs(product_pipeline._reserve(5, '2026-12-16', self.db), False)
            self.assertIs(product_pipeline._reserve(5, '2026-12-17', self.db), False)     # the first builder still has it
        with mock.patch.object(product_pipeline.time, 'time', return_value=10.0 ** 7):
            self.assertTrue(product_pipeline._reserve(5, '2026-12-18', self.db))

    def test_a_pack_nobody_approved_is_not_shown(self):
        aid = guardrails.request_approval('public_draft', 'Draft', 'text', db_path=self.db)
        self.assertIn('No approved upload pack', product_pipeline.pack_text(aid, self.db))
        self.assertIn('No approved upload pack', product_pipeline.pack_text(999, self.db))
        guardrails.decide(aid, True, self.db, reason='owner')
        self.assertIn('not ready yet', product_pipeline.pack_text(aid, self.db))
        with mock.patch.object(product_builder, 'is_held', return_value=True):
            self.assertIn('No approved upload pack', product_pipeline.pack_text(aid, self.db))

    def test_a_full_disk_stops_the_kits_instead_of_blaming_each_pack(self):
        rows = [{'approval_id': 5, 'status': 'built', 'folder': '5-planner'}]
        full = OSError(28, 'No space left on device')
        with mock.patch.object(product_builder, 'builds', return_value=rows), mock.patch('selltest_doctor.kit_ok', return_value=False), \
                mock.patch.object(guardrails, 'get_approval', return_value={'status': 'approved'}):
            with mock.patch.object(product_pipeline, 'prepare_upload', side_effect=full), self.assertRaises(OSError):
                product_pipeline.complete_missing_kits(self.db, self.home)
            with mock.patch.object(product_pipeline, 'prepare_upload', side_effect=ValueError('x')):
                self.assertEqual(product_pipeline.complete_missing_kits(self.db, self.home)['blocked'], 1)


if __name__ == '__main__':
    unittest.main()
