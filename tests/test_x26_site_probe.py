"""One-request site checks with fake HTTP responses and durable notification state."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import guardrails
import gumroad_autolist as auto
import site_health

NOW = dt.datetime(2026, 12, 20, 7, tzinfo=dt.timezone.utc)


class Probe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name)/'robot.db')
        guardrails.connect(self.db).close()

    def test_first_live_once_even_after_restart_and_outage_one_request(self):
        calls = []
        def fetch(url):
            calls.append(url)
            return 200, '<html><a href="/other/">Link</a></html>'
        with patch('message_diet.enqueue') as send:
            for day in range(5):
                self.assertEqual(site_health.probe(self.db, NOW+dt.timedelta(days=day), fetch)['state'], 'live')
            self.assertEqual(send.call_count, 1)
            self.assertIn('Next: /setup', send.call_args.args[0])
            site_health.probe(self.db, NOW, lambda u: (404, 'Site not found'))
            site_health.probe(self.db, NOW, fetch)
            self.assertEqual(send.call_count, 1)
        self.assertEqual(len(calls), 6)

    def test_three_day_404_once_and_timeout_never_claimed_off(self):
        auto.put('site_auto', True, self.db)
        with patch('message_diet.enqueue') as send:
            for day in range(6):
                site_health.probe(self.db, NOW+dt.timedelta(days=day), lambda u: (404, 'Site not found'))
                self.assertEqual(send.call_count, int(day >= 3))
            self.assertIn('publish-content', send.call_args.args[0])
        def down(url):
            raise OSError('timeout')
        self.assertEqual(site_health.probe(self.db, NOW, down)['state'], 'error')

    def test_disabled_switch_does_not_start_pages_on_clock(self):
        with patch('message_diet.enqueue') as send:
            for day in range(6):
                row = site_health.probe(self.db, NOW+dt.timedelta(days=day), lambda u: (404, 'Site not found'))
            self.assertNotIn('probe_off_since', row)
            send.assert_not_called()

    def test_production_entrypoint_uses_probe(self):
        import inspect
        self.assertIn("__import__('site_health').probe(args.db)", inspect.getsource(auto.main))
