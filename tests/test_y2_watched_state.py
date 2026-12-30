"""Y2-D-2: guards of memory, backup and messages that no test watched (found by tools/test_mutants.py).

Each test names what would be lost, sent or trusted without the guard. No network, no real clock, no real key."""
import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import backup_check
import control_inbox
import cycle_safety
import guardrails
import public_channel
import public_export
import public_store
import publisher
import sanitize_state
import save_check
import secret_guard
import state_guard
import state_store
import webhook_inbox
from scripts import db_crypt

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
KEY = {'DB_KEY': 'fixture-key'}
MAIL = 'someone' + '@' + 'private-mail.org'      # in pieces: the guard reads this file too


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.db = str(self.home / 'robot.db')


class Backup(Folder):
    def saved(self):
        """A small robot folder whose locked copies belong to its open files."""
        products = self.home / 'exported_content/products'
        products.mkdir(parents=True)
        (products / 'a.txt').write_text('one')
        with sqlite3.connect(self.home / 'agent_data.db') as conn:
            conn.execute('CREATE TABLE t(x)')
            conn.execute('INSERT INTO t VALUES(1)')
        conn.close()
        db_crypt.encrypt(str(self.home / 'agent_data.db'), str(self.home / 'agent_data.db.enc'), environ=KEY)
        db_crypt.pack_products(str(products), str(self.home / 'products.tar.gz.enc'), environ=KEY)

    def test_a_backup_of_an_older_database_is_refused(self):
        self.saved()
        self.assertTrue(backup_check.verify(self.home, KEY))
        with sqlite3.connect(self.home / 'agent_data.db') as conn:
            conn.execute('INSERT INTO t VALUES(2)')
        conn.close()
        with self.assertRaisesRegex(backup_check.BackupError, 'database'):
            backup_check.verify(self.home, KEY)

    def test_the_products_are_compared_unless_the_saved_copy_is_asked_for(self):
        self.saved()
        (self.home / 'exported_content/products/b.txt').write_text('new, not in the backup')
        sent = []
        with mock.patch('sys.stderr'), mock.patch('sys.stdout'):
            self.assertEqual(backup_check.main([], self.home, KEY, sent.append), 1)
            self.assertIn('products', sent[0])
            self.assertFalse(backup_check.main(['--saved-products'], self.home, KEY, sent.append))
        self.assertEqual(len(sent), 1)

    def test_the_folder_that_was_asked_for_is_checked(self):
        with self.assertRaisesRegex(backup_check.BackupError, 'missing'):
            backup_check.verify(self.home, KEY)

    def test_a_wrong_key_never_leaves_half_a_file(self):
        self.saved()
        target = self.home / 'open.db'
        with self.assertRaises(db_crypt.CryptError):
            db_crypt.decrypt(str(self.home / 'agent_data.db.enc'), str(target), environ={'DB_KEY': 'other'})
        self.assertFalse(target.exists())
        with mock.patch.object(db_crypt.subprocess, 'run', return_value=types.SimpleNamespace(returncode=1)):
            with self.assertRaisesRegex(db_crypt.CryptError, 'encrypt failed'):
                db_crypt.encrypt(str(self.home / 'agent_data.db'), str(target), environ=KEY)

    def test_a_copied_script_without_the_robot_asks_nothing(self):
        with mock.patch.object(db_crypt, '__file__', str(self.home / 'scripts/db_crypt.py')), \
                mock.patch.dict(sys.modules, {'product_pipeline': None}):
            path = list(sys.path)
            db_crypt._delivery_receipt(True)
            self.assertEqual(sys.path, path)


class CycleRecord(Folder):
    def test_where_the_record_lies(self):
        with mock.patch.object(guardrails, '_TEST_DATABASE', None):
            with mock.patch.dict(os.environ, {'RUNNER_TEMP': str(self.home)}):
                self.assertEqual(cycle_safety.path_for('x.db'), self.home / 'robot-cycle-safety.json')
            with mock.patch.dict(os.environ, {'RUNNER_TEMP': ''}):
                self.assertEqual(cycle_safety.path_for('x.db'), Path('x.db.cycle-safety.json'))
                self.assertEqual(cycle_safety.path_for(), cycle_safety.ROOT / 'agent_data.db.cycle-safety.json')

    def test_a_message_is_only_sent_when_telegram_is_set_up(self):
        for ready in (True, False):
            with self.subTest(ready), mock.patch('notify._telegram_configured', return_value=(ready, 'token', '1')), \
                    mock.patch('message_diet.dispatch', return_value=True) as sent:
                self.assertIs(cycle_safety.send_notice('x'), ready)
                self.assertEqual(sent.called, ready)


class Cleaning(Folder):
    def test_our_own_digests_stay_and_other_text_in_that_column_is_cleaned(self):
        column = sorted(sanitize_state.DIGEST_COLUMNS)[0]
        with sqlite3.connect(self.db) as conn:
            conn.execute(f'CREATE TABLE t("{column}" TEXT, note TEXT)')
            conn.executemany('INSERT INTO t VALUES(?,?)', [('ab' * 20, 'x'), ('write to ' + MAIL, 'x')])
        conn.close()
        self.assertEqual(sanitize_state.sanitize_database(self.db), 1)
        with sqlite3.connect(self.db) as conn:
            rows = [row[0] for row in conn.execute(f'SELECT "{column}" FROM t')]
        conn.close()
        self.assertEqual(rows[0], 'ab' * 20)
        self.assertNotIn('private-mail', rows[1])

    def test_a_missing_status_changes_nothing_and_a_broken_one_without_a_saved_copy_is_an_error(self):
        path = self.home / 'status.json'
        self.assertIs(sanitize_state.sanitize_status(path), False)
        path.write_text('{broken')
        nothing = types.SimpleNamespace(returncode=128, stdout=b'{"looks": "fine"}')
        with mock.patch.object(sanitize_state.subprocess, 'run', return_value=nothing), self.assertRaises(ValueError):
            sanitize_state.sanitize_status(path)
        self.assertEqual(path.read_text(), '{broken')

    def test_what_counts_as_a_new_database(self):
        self.assertIs(save_check.db_changed(str(self.home)), False)               # no database, nothing to save
        (self.home / save_check.DB).write_bytes(b'')
        with mock.patch.object(save_check, '_head_db_bytes', return_value=None):  # never saved before: save it
            self.assertIs(save_check.db_changed(str(self.home)), True)

    def test_what_counts_as_a_new_status(self):
        with mock.patch.object(save_check, '_head_bytes', return_value=None):
            self.assertIs(save_check.status_changed(str(self.home)), False)
            path = self.home / save_check.STATUS
            path.parent.mkdir(parents=True)
            path.write_text('{}')
            self.assertIs(save_check.status_changed(str(self.home)), True)

    def test_a_message_that_cannot_be_sent_counts_as_not_sent(self):
        with mock.patch('sys.stdout'):
            self.assertIs(state_guard._send('x', mock.Mock(side_effect=OSError)), False)

    def test_the_clock_may_go_back_a_little(self):
        sent = []
        with mock.patch('sys.stdout'):
            state_guard.check_clock(self.db, 10 ** 9, sent.append)
            self.assertIsNone(state_guard.check_clock(self.db, 10 ** 9 - state_guard.BACK_SECONDS, sent.append))
            self.assertEqual(state_guard.check_clock(self.db, 10 ** 9 - 2 * state_guard.BACK_SECONDS - 1, sent.append), 'back')
        self.assertEqual(len(sent), 1)

    def test_products_storage_needs_a_real_name_and_a_token(self):
        for repo, token in (('owner/robot', ''), ('owner/robot', None), ('', 'x'), (None, 'x'), ('owner/robot/../other', 'x'), ('owner', 'x')):
            with self.subTest(repo=repo), self.assertRaises(state_store.StoreError):
                state_store.GitHub(repo, token)
        self.assertEqual(state_store.GitHub('owner/robot', 'x').repo, 'owner/robot')

    def test_a_short_value_is_no_secret_and_six_letters_are_one(self):
        name = secret_guard.SECRET_ENV[0]
        for value, found in (('12345', 0), ('123456', 1)):
            with mock.patch.dict(os.environ, {n: '' for n in secret_guard.SECRET_ENV} | {name: value}):
                self.assertEqual(len(secret_guard._env_secrets()), found)

    def test_a_permission_counts_for_its_file_and_its_kind_only(self):
        rules = [('docs/*', 'email'), ('*.svg', '*')]
        for rel, kind, answer in (('docs/a.md', 'email', True), ('docs/a.md', 'token', False), ('other.md', 'email', False),
                                  ('x.svg', 'token', True), ('x.svg', 'exact value of A', False)):
            self.assertIs(secret_guard._allowed(rel, kind, rules), answer, (rel, kind))

    def test_the_list_of_permissions_is_not_searched(self):
        (self.home / '.secret_guard_allow').write_text(MAIL + '\n')
        (self.home / 'a.txt').write_text(MAIL + '\n')
        found = secret_guard.scan(root=str(self.home), allow=[])
        self.assertEqual({row[0].removeprefix('./') for row in found}, {'a.txt'})


class Inbox(Folder):
    def rows(self, count):
        return [{'update': {'update_id': n}} for n in range(count)]

    def test_the_door_bell_needs_an_address_and_a_password(self):
        for url, secret, answer in (('https://bell', 'x', 'https://bell/telegram-webhook'), ('https://bell', '', ''), ('', 'x', '')):
            with mock.patch('always_on.settings', return_value=(url, secret)):
                self.assertEqual(webhook_inbox.expected_url(), answer)

    def test_a_queue_that_is_too_long_or_broken_is_refused(self):
        call = lambda rows: lambda _path, _body=None: {'ok': True, 'updates': rows}
        self.assertEqual(len(webhook_inbox.fetch(self.db, call=call(self.rows(100)))), 100)
        for rows in (self.rows(101), [{'update': {'update_id': '1'}}], [{'update': 5}], ['x']):
            with self.assertRaises(RuntimeError):
                webhook_inbox.fetch(self.db, call=call(rows))

    def test_a_lost_thank_you_never_answers_twice(self):
        webhook_inbox.save_receipts([0], self.db)
        for thanks in (None, {'ok': False}, {'ok': True}):
            asked = []
            def call(path, body=None):
                asked.append((path, body))
                return {'ok': True, 'updates': self.rows(2)} if path == '/telegram-updates' else thanks
            self.assertEqual([r['update']['update_id'] for r in webhook_inbox.fetch(self.db, call=call)], [1])
            self.assertEqual(asked[-1], ('/telegram-ack', {'ids': [0]}))

    def test_an_instant_answer_is_known_by_its_command(self):
        command = '/status'
        row = lambda text, key='message': {'update': {key: {'text': text}}, 'instant_answered': True}
        self.assertTrue(webhook_inbox.was_answered(row(command.upper() + '@My_Bot')))
        self.assertTrue(webhook_inbox.was_answered(row(command, 'edited_message')))
        self.assertFalse(webhook_inbox.was_answered(row('something else')))
        self.assertFalse(webhook_inbox.was_answered({'update': {'message': {}}, 'instant_answered': True}))

    def test_the_office_box_refuses_bad_answers_and_large_records(self):
        env = {}
        name = control_inbox.PREFIX + '2026-12-16T09:00:00Z:one'
        def read(page, value='{}'):
            answers = iter([json.dumps(page), value])
            with mock.patch.object(control_inbox, '_config', return_value=('a', 'n', 't', 's')), \
                    mock.patch.object(control_inbox, '_http', side_effect=lambda *a, **k: next(answers)):
                seen = []
                return control_inbox.fetch(env=env, log=lambda *a: seen.append(a)), seen
        self.assertTrue(read({'success': False, 'result': [{'name': name}]})[1])        # a refused question is written down
        self.assertTrue(read({'success': True, 'result': 'x'})[1])
        def text(size):
            return json.dumps('x' * (size - 2))
        page = {'success': True, 'result': [{'name': name}]}
        self.assertEqual(read(page, text(16384))[0], [(name, 'x' * 16382)])
        self.assertEqual(read(page, text(16385))[0], [(name, None)])


class Public(Folder):
    def test_no_channel_no_queue(self):
        with mock.patch.object(public_channel, 'username', return_value=''), mock.patch('selltest.products_root') as root:
            self.assertIs(public_channel.enqueue(mock.Mock(), 'https://example.com', 'p', self.db), False)
        root.assert_not_called()

    def test_empty_and_odd_values_become_empty_text(self):
        self.assertEqual([public_export.scrub_text(v) for v in (None, '', 5, ['x'], ' a ')], ['', '', '', '', 'a'])

    def test_no_database_means_no_reasons_and_makes_no_file(self):
        self.assertEqual(public_export.get_public_reject_reasons(self.db), [])
        self.assertFalse(os.path.exists(self.db))

    def test_a_shop_page_without_data_and_a_day_without_an_answer_say_nothing(self):
        for page in (None, '', '<html></html>', '<div data-page="{broken">'):
            self.assertEqual(public_store.section_totals(page), [])
        hidden = [{'id': 1, 'reason': 'unpublished'}]
        self.assertEqual(public_store.coverage({'hidden': hidden}), [])
        self.assertEqual(public_store.coverage({'hidden': hidden, 'api': 5}), ['1'])

    def test_times_are_written_in_utc(self):
        india = dt.timezone(dt.timedelta(hours=5, minutes=30))
        self.assertEqual(publisher.utc_now(dt.datetime(2026, 12, 16, 14, 30, tzinfo=india)), '2026-12-16T09:00:00Z')
        self.assertEqual(publisher.utc_now(dt.datetime(2026, 12, 16, 9, 0)), '2026-12-16T09:00:00Z')

    def test_unknown_places_and_numbers_are_never_published(self):
        self.assertIs(publisher.enabled('somewhere', self.db), False)
        for number in (0, -1, '5', None):
            with self.assertRaises(ValueError):
                publisher.queue_job('telegram', number, 'x', self.db)

    def test_only_a_passing_trouble_is_tried_again(self):
        adapter = publisher.GumroadAdapter({'GUMROAD_TOKEN': 'fixture'})
        for status, tries in ((499, 1), (404, 1), (500, 2), (503, 2), (200, 1)):
            asked = []
            answer = adapter.publish({'item_id': 1, 'payload_path': 'x'}, http_request=lambda *a: asked.append(1) or {'status': status})
            self.assertEqual((len(asked), answer[2]), (tries, tries), status)


if __name__ == '__main__':
    unittest.main()
