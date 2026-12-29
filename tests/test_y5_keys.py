"""Y5-E: end dates, warnings once each, a key that stops working, gate S3 and /keys. Stand-in services only."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

import safety_keys as keys
import safety_watch
import tg_keys

NOW = dt.datetime(2026, 12, 30, 6, tzinfo=dt.timezone.utc)
ALL = {name: 'made-up' for names, *_rest in keys.KEYS.values() for name in names} | {'ALWAYS_ON_URL': 'https://clock.invalid'}
GOOD = {'cloudflare': (200, {'result': {'status': 'active', 'expires_on': '2027-12-01T00:00:00Z'}}), 'openrouter': (200, {'data': {'expires_at': None}})}
BAD = {'cloudflare': (401, {}), 'openrouter': (401, {}), 'gemini': (400, {'error': {'details': 'API_KEY_INVALID'}}), 'youtube': (400, {'error': 'invalid_grant'}),
       'instagram': (400, {'error': {'code': 190}}), 'telegram': (401, {})}
HOSTS = {'cloudflare': 'cloudflare', 'openrouter': 'openrouter', 'gemini': 'generativelanguage', 'youtube': 'oauth2.googleapis', 'instagram': 'instagram',
         'telegram': 'telegram', 'groq': 'groq', 'gumroad': 'gumroad', 'pinterest': 'pinterest'}


class Keys(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db, self.asked = str(Path(folder.name) / 'x.db'), []

    def check(self, dead=(), day=0, silent=(), env=ALL, clock='2027-10-15'):
        def ask(url, headers, data=None):
            name = next(name for name, part in HOSTS.items() if part in url)
            self.asked.append(name)
            return (0, {}) if name in silent else BAD.get(name, (401, {})) if name in dead else GOOD.get(name, (200, {}))
        def bell():
            return None if 'clock' in silent else {'github_key_ok': 'clock' not in dead, 'github_key_ends': clock}
        return keys.check(self.db, NOW + dt.timedelta(days=day), env, ask, bell)

    def tell(self, *names, day=40, year=2027):
        for name in names:
            keys.set_end(name, (NOW.date() + dt.timedelta(days=day)).isoformat(), 'owner', self.db)

    def test_every_key_of_the_workflows_is_in_the_book(self):
        found = set()
        for path in Path(keys.__file__).parent.glob('.github/workflows/*.yml'):
            found |= set(re.findall(r'secrets\.([A-Z0-9_]+)', path.read_text()))
        book = {name for names, *_rest in keys.KEYS.values() for name in names}
        no_key = {'GITHUB_TOKEN', 'TELEGRAM_CHAT_ID', 'ALWAYS_ON_URL', 'CF_KV_NAMESPACE_ID', 'INSTAGRAM_ACCOUNT_ID'}   # made anew by GitHub each run, or an address
        spare = {'CONTROL_SIGNING_KEY', 'GEMINI_AUTOFIX_KEY', 'NVIDIA_API_KEY'}                                           # only in other workflows
        self.assertEqual(found - book - no_key - spare, set())

    def test_services_name_their_dates_and_the_owner_is_asked_once_for_the_rest(self):
        self.assertEqual(set(self.check().values()), {'ok'})
        rows = keys.rows(self.db)
        self.assertEqual((rows['clock']['ends'], rows['cloudflare']['ends'], rows['openrouter']['ends'], rows['telegram']['ends']), ('2027-10-15', '2027-12-01', 'never', 'never'))
        self.assertEqual(safety_watch.gates(self.db, NOW)[0], {'id': 'S3', 'now': '7 date teliyadu', 'ok': False})
        self.assertIn('7 keys end date', keys.evening_line(self.db, NOW))
        keys.mark_reported(self.db, NOW)
        self.assertEqual(keys.evening_line(self.db, NOW), '')
        for name in ('groq', 'gemini', 'gemini2', 'gumroad', 'youtube'):
            keys.reply(name + ' never', self.db, NOW)
        for name in ('pinterest', 'instagram'):
            keys.reply(name + ' 20-02-2027', self.db, NOW)
        self.assertEqual(safety_watch.gates(self.db, NOW)[0], {'id': 'S3', 'now': '13 lo 13 OK', 'ok': True})
        self.assertEqual(safety_watch.gates(self.db, NOW + dt.timedelta(days=5)), [])

    def test_warnings_at_21_7_and_1_days_each_once(self):
        self.check()
        for name in keys.KEYS:
            keys.set_end(name, keys.NEVER, 'owner', self.db)
        self.tell('pinterest', day=30)
        heard = []
        for day in range(33):
            for _run in range(3):
                line = keys.evening_line(self.db, NOW + dt.timedelta(days=day))
                heard += [(day, line)] if line else []
                keys.mark_reported(self.db, NOW + dt.timedelta(days=day))
        self.assertEqual([day for day, _line in heard], [9, 23, 29])
        self.assertIn('21 rojullo', heard[0][1])
        self.tell('pinterest', day=60)                      # a new key starts anew
        self.assertIn('7 rojullo', keys.evening_line(self.db, NOW + dt.timedelta(days=53)))

    def test_each_key_that_stops_today_is_told_once_and_goes_on_by_itself(self):
        for name in [*HOSTS, 'clock']:
            with self.subTest(name):
                self.setUp()
                self.check()
                said = []
                for run in range(6):
                    found = self.check(dead=(name,), day=1 + run // 3)
                    self.assertEqual({state for key, state in found.items() if not key.startswith(name)}, {'ok'})
                    line = keys.evening_line(self.db, NOW + dt.timedelta(days=1 + run // 3))
                    if 'pani cheyatledu' in line:
                        said.append(line)
                    keys.mark_reported(self.db, NOW + dt.timedelta(days=1 + run // 3))
                told = 0 if name == 'telegram' else 2 if name == 'gemini' else 1      # both Gemini keys are asked at the same address
                self.assertEqual(len(said), told)
                self.assertFalse(safety_watch.gates(self.db, NOW + dt.timedelta(days=2))[0]['ok'])
                self.check(day=3)
                self.assertEqual(keys.rows(self.db)[name]['refused'], 0)
                self.assertIn('malli pani chestondi', keys.evening_line(self.db, NOW + dt.timedelta(days=3)))
                keys.mark_reported(self.db, NOW + dt.timedelta(days=3))
                self.assertNotIn('pani cheyatledu', keys.evening_line(self.db, NOW + dt.timedelta(days=3)))

    def test_one_refusal_or_a_silent_service_is_no_dead_key(self):
        self.check()
        self.check(dead=('gumroad',), day=1)
        self.check(silent=tuple(HOSTS) + ('clock',), day=2)
        self.check(day=3)
        self.assertNotIn('pani cheyatledu', keys.evening_line(self.db, NOW + dt.timedelta(days=3)))

    def test_asked_once_a_day_and_only_keys_that_are_there(self):
        self.check()
        count = len(self.asked)
        self.check()
        self.assertEqual(len(self.asked), count)
        self.assertEqual(self.check(env={}), {})
        self.assertEqual(keys.live(self.db), {})

    def test_the_shop_key_is_asked_only_where_it_is_given(self):
        with mock.patch.dict(os.environ, {'GUMROAD_ACCESS_TOKEN': ''}):
            self.assertEqual(safety_watch.run(self.db, NOW), {})
        found = [keys.shop(self.db, NOW, env=ALL, ask=lambda *_all: (200, {})) for _run in range(5)]
        self.assertEqual(found, [{name: 'ok'} for name in keys.SHOP] + [{}])

    def test_words_are_short_and_end_with_one_next(self):
        self.check()
        said = [keys.dead_text(name) for name in keys.KEYS] + [keys.reply(words, self.db, NOW) for words in ('', 'groq', 'groq x', 'groq never', 'groq 15-10-2027', 'groq 45-10-2027')]
        for text in said:
            self.assertLessEqual(len(text.splitlines()), 5, text)
            self.assertEqual(text.count('Next:'), 1)
            self.assertTrue(text.splitlines()[-1].startswith('Next:'))
            self.assertNotIn('made-up', text)
        self.assertEqual(keys.rows(self.db)['groq']['ends'], '2027-10-15')

    def test_only_the_owner_may_ask(self):
        with mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': '42'}):
            self.assertIsNone(tg_keys.handle('/keys', {'chat_id': 43, 'db_path': self.db}))
            self.assertIsNone(tg_keys.handle('/keyword', {'chat_id': 42, 'db_path': self.db}))
            self.assertIn('Next:', tg_keys.handle('/keys', {'chat_id': 42, 'db_path': self.db, 'now': NOW})['text'])


    def test_the_owner_really_reads_it_on_the_evening_card(self):
        """Through the robot's own message filter: the first version was sent, but the phone only showed "Post updates 1"."""
        import message_diet
        evening = dt.datetime(2027, 1, 5, 14, 15, tzinfo=dt.timezone.utc)
        self.check()
        self.check(dead=('pinterest',), day=1)
        self.check(dead=('pinterest',), day=1)
        phone = []
        for day in range(3):
            message_diet.scheduled(lambda text: phone.append(text) or True, self.db, evening + dt.timedelta(days=day))
        self.assertEqual(sum('Pinterest key pani cheyatledu' in text for text in phone), 1, phone)

    def test_a_dead_key_is_first_even_on_a_full_card(self):
        import message_diet
        if 'safety_watch\').urgent' not in Path(message_diet.__file__).read_text():
            self.skipTest('needs docs/Y5-HANDOFF-y3.patch')
        evening = dt.datetime(2026, 12, 31, 14, 15, tzinfo=dt.timezone.utc)
        self.check()
        self.check(dead=('pinterest',), day=1)
        self.check(dead=('pinterest',), day=1)
        card = message_diet.card('evening', self.db, evening)
        self.assertTrue(card.splitlines()[1].startswith('Pinterest key pani cheyatledu'), card)
        self.assertEqual(card.count('Pinterest key'), 1)
        self.assertLessEqual(len(card.splitlines()), 5)

    def test_every_dead_key_gives_one_unbroken_line(self):
        for name in keys.KEYS:
            keys._write(name, self.db, state='refused', refused=2, told='["dead"]')
            line = safety_watch.evening_line(self.db, NOW)
            self.assertEqual((';' in line, '\n' in line), (False, False), line)
            self.assertEqual(name == 'telegram' or f'/keys {name}' in line, True, line)
            keys._write(name, self.db, state='absent', told='[]')


if __name__ == '__main__':
    unittest.main()
