"""Credential-free metadata, read-only probes and once-only expiry/Sunday notes."""
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import chores
import guardrails
import state_store


class NamesOnly(dict):
    def __getitem__(self, key):
        if not key.startswith('CHORES_'):
            raise AssertionError('Attempted credential value read')
        return super().__getitem__(key)


class ChoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / 'fixture.db')
        self.sunday = dt.datetime(2026, 12, 6, 7, tzinfo=dt.timezone.utc)
        self.env = NamesOnly({name: 'private' for group in chores.NAMES.values() for name in group})
        for service in chores.NAMES:
            self.env['CHORES_' + service.upper() + '_CONFIGURED'] = 'true'
        self.probes = {'gumroad': lambda: True, 'telegram': lambda: True, 'backup': lambda: True,
                       'github': lambda: {'GitHub-Authentication-Token-Expiration': '2026-12-20 07:00:00 UTC'}}

    def test_collect_uses_names_flags_and_probes_without_reading_credential_values(self):
        data = chores.collect(self.db, self.sunday, self.env, self.probes)
        self.assertEqual(data['gumroad'], 'OK')
        self.assertEqual(data['telegram'], 'OK')
        self.assertEqual(data['youtube'], 'configured')
        self.assertEqual(data['backup'], 'OK')
        self.assertNotIn('private', json.dumps(data))
        self.env['CHORES_YOUTUBE_CONFIGURED'] = 'false'
        self.assertFalse(chores.configured('youtube', self.env))

    def test_sunday_card_once_and_known_expiry_once_across_repeated_days(self):
        calls = []
        probes = dict(self.probes, gumroad=lambda: calls.append('probe') or True)
        for moment in (self.sunday, self.sunday, self.sunday + dt.timedelta(days=1)):
            chores.run(self.db, moment, self.env, probes)
        with chores.connect(self.db) as conn:
            events = conn.execute('SELECT category,text FROM message_events').fetchall()
        self.assertEqual(sum(r[0].startswith('Chores:') for r in events), 1)
        self.assertEqual(sum(r[0] == 'Token renew reminder' for r in events), 1)
        self.assertEqual(len(calls), 2)
        self.assertTrue(any('14 rojullo' in r[1] for r in events))

    def test_missing_expiry_is_unknown_not_a_fabricated_date(self):
        self.assertIsNone(chores.expiration({}))
        self.assertIsNone(chores.expiration({'GitHub-Authentication-Token-Expiration': 'unknown private content'}))
        probes = dict(self.probes, github=lambda: {})
        data = chores.run(self.db, self.sunday - dt.timedelta(days=1), self.env, probes)
        self.assertIsNone(data['github_expiry'])
        with chores.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM chores_notices').fetchone()[0], 0)

    def test_probe_errors_and_optional_permission_need_are_honest_and_scrubbed(self):
        import deploy_worker
        with deploy_worker.connect(self.db) as conn:
            deploy_worker.put(conn, 'status', 'permission_needed')
        def fail():
            raise OSError('private credential error')
        data = chores.collect(self.db, self.sunday, self.env, dict(self.probes, gumroad=fail))
        self.assertEqual(data['gumroad'], 'check failed')
        self.assertIn('Cloudflare edit permission ledu (optional)', chores.sunday_line(data))
        self.assertNotIn('private', json.dumps(data))

    def test_github_probe_exposes_only_expiry_header_from_authenticated_transport(self):
        response = io.BytesIO(b'private repository response')
        response.headers = {'GitHub-Authentication-Token-Expiration': '2026-12-20 07:00:00 UTC', 'private-header': 'private'}
        calls = []
        client = types.SimpleNamespace(base='https://api.github.com/repos/owner/repo',
                                       request=lambda *args: calls.append(args) or response)
        result = state_store.authentication_headers(client)
        self.assertEqual(calls, [('GET', client.base)])
        self.assertEqual(set(result), {'github-authentication-token-expiration'})
        self.assertNotIn('private', str(result))

    def test_optional_kilo_restore_reader_is_guarded_and_returns_only_boolean(self):
        module = types.SimpleNamespace(last_result=lambda **kwargs: {'ok': True, 'private': 'ignored'})
        with patch('importlib.import_module', return_value=module):
            self.assertTrue(chores.backup_result(self.db))
        with patch('importlib.import_module', side_effect=ImportError):
            self.assertIsNone(chores.backup_result(self.db))

    def test_failed_outbox_acceptance_is_retried_instead_of_forgetting_the_chore(self):
        with patch('message_diet.enqueue', return_value=False):
            chores.run(self.db, self.sunday, self.env, self.probes)
        with chores.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM chores_notices').fetchone()[0], 0)
        chores.run(self.db, self.sunday, self.env, self.probes)
        with chores.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM chores_notices').fetchone()[0], 2)

    def test_authentication_stays_in_its_step_and_later_collection_uses_only_saved_facts(self):
        facts = chores.record_configuration(self.db, self.env, self.sunday, gumroad_check=lambda: True)
        self.assertTrue(facts['gumroad'])
        with patch.object(chores, 'gumroad_live_probe', side_effect=AssertionError('credential scope widened')):
            data = chores.collect(self.db, self.sunday, {}, {'backup': lambda: None})
        self.assertEqual(data['gumroad'], 'OK')
        self.assertEqual(data['pinterest'], 'configured')
        self.assertEqual(data['youtube'], 'configured')
        self.assertIsNone(chores.gumroad_record(self.db, self.sunday + dt.timedelta(days=2)))
