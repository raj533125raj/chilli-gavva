"""The finish line of the robot: 24 fixed gates; a part that is silent or broken never makes the list look better."""
import sys
import types
import unittest
from unittest import mock

import cowork_channel
import message_diet
import system_gates
import tg_system


def part(name, answer):
    module = types.ModuleType(name)
    module.__spec__ = types.SimpleNamespace(name=name)
    module.gates = answer if callable(answer) else (lambda db_path=None, now=None: answer)
    return module


class FinishLine(unittest.TestCase):
    def test_the_list_is_whole(self):
        ids = [row[0] for row in system_gates.GATES]
        self.assertEqual((len(ids), len(set(ids))), (24, 24))
        for name, _title in system_gates.PARTS:
            self.assertEqual(sum(row[1] == name for row in system_gates.GATES), 4)
            self.assertIn((name, 'run'), cowork_channel.PARTS)
            self.assertIn(name, message_diet.EVENING_PARTS)

    def test_silent_broken_and_strange_parts_count_as_not_measured(self):
        def broken(db_path=None, now=None):
            raise OSError('x')
        modules = {'memory_watch': part('memory_watch', [{'id': 'M1', 'now': '3 MB', 'ok': True}, {'id': 'M2', 'ok': 'yes'}, {'id': 'M9', 'ok': True}]),
                   'code_watch': part('code_watch', broken), 'owner_watch': part('owner_watch', None),
                   'brain_watch': part('brain_watch', [{'id': 'M3', 'ok': True}]), 'safety_watch': part('safety_watch', []),
                   'money_watch': part('money_watch', [{'id': 'G2', 'now': '4', 'ok': False}])}
        with mock.patch.dict(sys.modules, modules):
            found = {row['id']: row['ok'] for row in system_gates.rows()}
            text = system_gates.text()
        self.assertEqual(sum(value is True for value in found.values()), 1)          # another part cannot answer for M3
        self.assertEqual((found['M1'], found['G2'], found['M2'], found['M3']), (True, False, None, None))
        self.assertIn('24 lo 1 ✅ (4%)', text)
        self.assertIn('Mundu: Shop, robot book madhya theda: 4 (kavalsindi 0)', text)

    def test_the_answers_are_short_and_end_with_one_next_step(self):
        for number in (None, 1, 2, 3, 4, 5, 6):
            lines = system_gates.text(part=number).split('\n')
            self.assertLessEqual(len(lines), 5)
            self.assertEqual([line.startswith('Next: ') for line in lines].count(True), 1)
            self.assertTrue(lines[-1].startswith('Next: /system'))
        self.assertIn('GitHub lo roju perige size', tg_system.handle('/system 1', {})['text'])
        for words in ('/system', '/system@chilligavvabot', 'finish line', 'system entha complete ayindi?'):
            self.assertIn('finish line: 24', tg_system.handle(words, {})['text'])
        for words in ('/system 7', '/systems', 'system status enti', 'hello'):
            self.assertIsNone(tg_system.handle(words, {}))


if __name__ == '__main__':
    unittest.main()
