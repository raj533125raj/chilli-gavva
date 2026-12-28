import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import cubes
import robot_cubes
import telegram_inbox as inbox
import tg_cubes
from marketing import team, runners

CHAT = str(int('1234' '5678'))


class RobotCubes(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.db = str(Path(tmp) / 'robot.db')
        self.sent = []
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.ctx = dict(chat_id=CHAT, db_path=self.db, send_text=lambda text, keyboard=None: self.sent.append(text))
        self.enterContext(patch.object(inbox, 'build_plugin_ctx', return_value=self.ctx))

    def call(self, text):
        handled, result = inbox.call_plugins(text, 'unused', CHAT, db_path=self.db)
        self.assertTrue(handled)
        return result

    def test_actual_roster_all_core_agents_runners_and_bounded_pages(self):
        import workforce
        rows = robot_cubes.roster(self.db)
        members = {a for row in rows for a in row['members']}
        self.assertTrue({a['name'] for a in workforce.AGENTS}.issubset(members))
        self.assertTrue(set(runners.RUNNERS).issubset({r['id'] for r in rows}))
        self.assertNotIn('Marketing Manager', members)
        self.assertNotIn('Instagram Captain', members)
        self.call('/cubes switches')     # Y4: /cubes itself shows the 84 workers (tests/test_y4_roster.py)
        self.assertEqual(self.sent, robot_cubes.pages(self.db))
        self.assertTrue(all(len(s.splitlines()) <= 5 for s in self.sent))
        self.assertNotIn('delete', '\n'.join(self.sent).lower())

    def test_core_real_execution_gate_audit_and_undo(self):
        self.call('/cube research off')
        self.assertFalse(cubes.is_kind_enabled('research', self.db))
        self.assertFalse(cubes.is_agent_enabled('Research Worker', self.db))
        self.call('/cube research undo')
        self.assertTrue(cubes.is_kind_enabled('research', self.db))
        with team.connect(self.db) as conn:
            rows = conn.execute('SELECT before_state,after_state,actor,undo_of FROM robot_cube_audit ORDER BY id').fetchall()
        self.assertEqual(rows[0][:3], ('on', 'off', CHAT))
        self.assertEqual(rows[1][:2], ('off', 'on'))
        self.assertIsNotNone(rows[1][3])
        self.assertIn('undo ready ledu', self.call('/cube research undo')['text'])

    def test_normal_update_routes_cubes_to_paged_plugin(self):
        update = {'update_id': 1, 'message': {'message_id': 1, 'chat': {'id': int(CHAT)}, 'text': '/cube switches'}}
        with patch.object(inbox, 'fetch_updates', return_value=[update]), patch.object(inbox, '_call', return_value={'ok': True}):
            self.assertEqual(inbox.process_updates('unused', CHAT, self.db), 1)
        self.assertEqual(self.sent, robot_cubes.pages(self.db))

    def test_marketing_and_instagram_use_existing_switches(self):
        for name in ('captain', *runners.RUNNERS):
            old = team.is_on(name, self.db)
            action = 'off' if old else 'on'
            self.call(f'/cube {name} {action}')
            self.assertEqual(team.is_on(name, self.db), not old)
            self.call(f'/cube {name} undo')
            self.assertEqual(team.is_on(name, self.db), old)
        self.call('/cube instagram-team off')
        self.assertEqual(cubes.get_cube_state('instagram-team', self.db), 'off')
        self.call('/cube instagram-team undo')
        self.assertEqual(cubes.get_cube_state('instagram-team', self.db), 'on')
        import instagram_api
        self.assertFalse(instagram_api.enabled(self.db))

    def test_owner_slash_validation_no_delete_and_external_change_prevents_undo(self):
        self.assertIsNone(tg_cubes.handle('/cube research off', dict(self.ctx, chat_id='stranger')))
        self.call('cube research off')
        self.assertTrue(cubes.is_kind_enabled('research', self.db))
        self.call('/cube research delete')
        self.call('/cube fictional on')
        self.call('/cube research off')
        cubes.turn_on('research', self.db)
        self.assertIn('undo ready ledu', self.call('/cube research undo')['text'])
        self.assertTrue(cubes.is_kind_enabled('research', self.db))
        with patch.object(cubes, 'archive_cube', side_effect=AssertionError('delete')):
            self.assertIsNone(inbox.handle_callback('unused', CHAT, 'cb:cube:delyes:research', self.db))
        with patch.object(inbox, 'send_text', return_value=True):
            self.assertIn('OFF', inbox.handle_callback('unused', CHAT, 'cb:cube:off:research', self.db))
        self.assertFalse(cubes.is_kind_enabled('research', self.db))
