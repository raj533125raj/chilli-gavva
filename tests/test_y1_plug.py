"""Path H: a few moments of tools/memory_plug.py on every test run (all 40 and the 30 troubles: run the tool)."""
import tempfile
import unittest
from unittest import mock

import state_store as store
from tools import memory_plug as plug


class Plug(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = temp.name

    def test_killed_and_full_disk(self):
        for kind, moments in (('dead', 1), ('full', 1)):
            rows = plug.pulled('release', moments, self.folder, kind)
            self.assertEqual([why for _at, why in rows], [''] * moments, rows)
            self.assertGreater(int(rows[0][0].split(' of ')[1]), 40)            # the plug can be pulled at many places

    def test_a_dead_program_did_not_finish(self):
        place = plug.Place(self.folder).make('git', 2)
        machine = place.machine()
        plug.accident(lambda: place.save(machine, 9, 'git'), 3)
        self.assertEqual(place.number(), 2)
        machine = place.machine()
        self.assertGreater(plug.accident(lambda: place.save(machine, 9, 'git'), 0), 3)
        self.assertEqual(place.number(), 9)

    def test_the_tool_notices_a_bad_save(self):
        """Sabotage: the pointer names a database that was never uploaded, and a pair of two different saves."""
        def lazy(path, client, products=''):
            digest = store.sha256(path)
            return {'sha256': digest, 'size': path.stat().st_size, 'asset': 'state-' + digest[:16] + '.db.enc'}
        place = plug.Place(self.folder).make('release')
        with mock.patch.object(store, 'publish_database', lazy):
            place.save(place.machine(), 9, 'release')
        self.assertIn('opens save 8, expected (9,)', plug.after(place, 'release', (9,)))

    def test_one_trouble_of_each_kind(self):
        for name, _should, wrong in plug.troubles(self.folder, 1, 24):
            self.assertEqual(wrong, '', name)


if __name__ == '__main__':
    unittest.main()
