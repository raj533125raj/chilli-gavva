"""Y5-D-1: new code on trial. The big proof is tools/safety_shadow_trial.py (docs/Y5-SHADOW.md); here the rules, quickly."""
import copy
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest import mock

import safety_shadow as shadow

SMALL = {'guardrails.py': 'import sqlite3\ndef connect(db):\n    c = sqlite3.connect(db)\n    c.execute("CREATE TABLE IF NOT EXISTS approvals(id,status)")\n    return c\n',
         'notify.py': 'def _telegram_configured(): return False, "", ""\ndef _post(*a): raise OSError("real")\ndef send(text, db=None, now=None): return _post("", "", text)\n',
         'gumroad_api.py': 'class Client:\n    def __init__(self, token, opener=None): self.open = opener\n',
         'gumroad_autolist.py': 'from gumroad_api import Client\ndef run(db, products, now, client, send): send("listed")\n',
         'gumroad_sales.py': 'def watch(db, now, client, send): pass\n', 'cowork_channel.py': 'def queue(db, now): pass\n', 'message_diet.py': 'def scheduled(send, db, now): send("card")\n'}
NOW = dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc)


class Shadow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.repo, self.work = self.base / 'repo', self.base / 'temp/robot-code'
        self.repo.mkdir()
        self.said = []
        (self.work / 'state').mkdir(parents=True)
        with sqlite3.connect(self.work / 'state/agent_data.db') as conn:
            conn.execute('CREATE TABLE gumroad_settings(key TEXT PRIMARY KEY, value TEXT)')
            conn.execute("INSERT INTO gumroad_settings VALUES('safety_shadow','true')")
        conn.close()
        self.git('init', '-q', '-b', 'main')
        self.old = self.commit('old', **{})

    def git(self, *args, who='A person'):
        return subprocess.run(['git', '-c', f'user.name={who}', '-c', 'user.email=name@example.com', *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message, who='A person', **files):
        for name, text in {**SMALL, **{key + '.py': value for key, value in files.items()}}.items():
            (self.repo / name).write_text(text)
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', message, who=who)
        current = self.work / 'current'
        current.mkdir(exist_ok=True)
        for name in SMALL:
            (current / name).write_text((self.repo / name).read_text())
        return self.git('rev-parse', 'HEAD')

    def judge(self):
        with mock.patch.dict(os.environ, {'RUNNER_TEMP': str(self.base / 'temp')}), mock.patch('builtins.print'):
            return shadow.judge(self.repo, self.work, self.old, now=NOW, send=self.said.append)

    def test_harmful_code_is_stopped_told_once_and_remembered(self):
        self.commit('new', message_diet='def scheduled(send, db, now):\n    [send(f"card {n}") for n in range(9)]\n')
        self.assertEqual(self.judge(), ('keep_old', ['more_messages']))
        with mock.patch.object(shadow, 'trial', side_effect=AssertionError('not again')):
            self.assertEqual(self.judge(), ('keep_old', ['more_messages']))
        self.assertEqual(len(self.said), 1)
        self.assertIn('ekkuva messages', self.said[0])

    def test_harmless_code_and_the_same_code_go(self):
        self.assertEqual(self.judge(), ('go', ['same code']))
        self.commit('new', cowork_channel='def queue(db, now): return []\n')
        self.assertEqual(self.judge(), ('go', []))
        self.assertEqual(self.said, [])

    def test_a_side_plays_its_own_code_and_a_crash_counts(self):
        self.commit('new', gumroad_autolist='from gumroad_api import Client\ndef run(*a): raise ValueError("x")\n')
        self.assertEqual(self.judge(), ('keep_old', ['crash', 'more_messages'][:1]))

    def test_only_a_person_can_wish_a_difference(self):
        loud = 'def scheduled(send, db, now):\n    [send(f"card {n}") for n in range(9)]\n'
        self.commit('new\n\nShadow-ok: more cards are wanted', who='chilli[bot]', message_diet=loud)
        self.assertEqual(self.judge()[0], 'keep_old')
        self.commit('more\n\nShadow-ok: more cards are wanted', message_diet=loud + '# x\n')
        self.assertEqual(self.judge()[0], 'go')

    def test_switched_off_is_the_default_and_every_doubt_means_go(self):
        with sqlite3.connect(self.work / 'state/agent_data.db') as conn:
            conn.execute('DELETE FROM gumroad_settings')
        conn.close()
        self.assertEqual(self.judge(), ('go', ['switch is OFF']))
        self.assertFalse(shadow.enabled(self.base / 'none.db'))
        out = self.base / 'out'
        with mock.patch.dict(os.environ, {'GITHUB_OUTPUT': str(out)}), mock.patch.object(shadow, 'judge', side_effect=OSError), mock.patch('builtins.print'):
            self.assertEqual(shadow.main(['judge', '--work', 'x', '--baseline-file', str(out)]), 0)
        self.assertEqual(out.read_text(), 'verdict=go\n')

    def test_every_reason_can_be_found_and_has_words(self):
        base = dict(copy.deepcopy(shadow.EMPTY), listings=1, seconds=10, prices=[['A', '200', 'usd']])
        for reason, change in {'crash': {'crash': ['x']}, 'more_listings': {'listings': 2}, 'no_listings': {'listings': 0}, 'prices': {'prices': [['A', '2000', 'usd']]}, 'shop_changes': {'touched': 2}, 'removed': {'removed': 1},
                               'money': {'money': ['refund']}, 'more_messages': {'messages': 2}, 'approvals': {'approved': 1}, 'switches': {'switches': ['x']}, 'new_address': {'hosts': {'x': 1}}, 'more_ai': {'ai': 3},
                               'slow': {'seconds': 21}, 'deletes': {'deleted': 1}}.items():
            self.assertIn(reason, shadow.compare(base, dict(base, **change)))
        self.assertEqual((shadow.compare(base, None), shadow.compare(None, base), shadow.compare(base, base)), (['too_long'], [], []))
        self.assertLessEqual(len(shadow.notice(list(shadow.REASONS)).split('\n')), 4)

    def test_no_key_goes_along(self):
        (self.base / 'code').mkdir()
        for name, text in SMALL.items():
            (self.base / 'code' / name).write_text(text)
        (self.base / 'code/cowork_channel.py').write_text('import os\ndef queue(db, now):\n    if "DB_KEY" in os.environ or "TELEGRAM_BOT_TOKEN" in os.environ: raise ValueError("a key")\n')
        with mock.patch.dict(os.environ, {'DB_KEY': 'x' * 20, 'TELEGRAM_BOT_TOKEN': 'x' * 20}):
            self.assertEqual(shadow.side(self.base / 'code', self.work / 'state', NOW)['crash'], [])


if __name__ == '__main__':
    unittest.main()
