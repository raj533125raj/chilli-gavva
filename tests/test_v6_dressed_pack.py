"""V6-B-2: a pack with its marketing files is made once per test run, copied truly, and a half one is never kept."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import test_cache
from tools import sell_proof

SPEC = {'name': 'Small plan', 'kind': 'planner'}


class Dressed(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        setting = mock.patch.dict(os.environ, {test_cache.PLACE: str(self.root / 'kept')})
        setting.start()
        self.addCleanup(setting.stop)
        self.made, self.failed = [], []
        maker = mock.patch.object(sell_proof, 'dress', side_effect=self.dress)
        maker.start()
        self.addCleanup(maker.stop)

    def dress(self, spec, number, base):
        self.made.append(number)
        folder = Path(base) / 'products' / f'{number}-small'
        folder.mkdir(parents=True)
        (folder / 'plan.txt').write_text(spec['name'])
        return {'folder': folder.name, 'verdict': 'ready', 'failed': list(self.failed)}

    def ask(self, name, spec=SPEC, number=3):
        facts = test_cache.dressed(spec, number, self.root / name)
        return facts, (self.root / name / 'products' / facts['folder'] / 'plan.txt').read_text()

    def test_the_second_asker_gets_a_copy_of_its_own(self):
        first = self.ask('one')
        (self.root / 'one' / 'products' / '3-small' / 'plan.txt').write_text('broken by a test')
        self.assertEqual(self.ask('two'), first)
        self.assertEqual(self.made, [3])

    def test_another_recipe_number_or_program_is_made_again(self):
        self.ask('one')
        self.ask('two', number=4)
        self.ask('three', spec=dict(SPEC, name='Other plan'))
        real = test_cache.code_mark
        with mock.patch.object(test_cache, 'code_mark', side_effect=lambda root=test_cache.ROOT:
                               real(root) + ('x' if Path(root).name == 'marketing' else '')):
            self.ask('four')
        self.assertEqual(self.made, [3, 4, 3, 3])

    def test_a_pack_with_a_failed_or_slow_step_is_never_kept(self):
        self.failed = ['parts/pins']
        self.ask('one')
        self.failed = []
        before = len(self.made)
        self.ask('two')
        self.assertEqual(len(self.made), before + 1)
        self.ask('three')
        self.assertEqual(len(self.made), before + 1)

    def test_what_counts_as_failed(self):
        good = {'status': 'ready', 'parts': {'pins': {'status': 'ok'}}, 'social': {'pinterest': {
            'status': 'failed', 'problems': ['Pin 1: put the address; [STORE LINK]']}}}
        self.assertEqual(sell_proof.failures(good), [])
        slow = {'status': 'partial', 'parts': {'pins': {'status': 'failed', 'error': 'timed out after 60s'}}}
        self.assertEqual(sell_proof.failures(slow), ['all', 'parts/pins'])
        mixed = {'social': {'pinterest': {'status': 'failed', 'problems': ['Pin 1: [STORE LINK]', 'Pin 2: too small']}}}
        self.assertEqual(sell_proof.failures(mixed), ['social/pinterest'])


if __name__ == '__main__':
    unittest.main()
