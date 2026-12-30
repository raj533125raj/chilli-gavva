import test_cache  # a pack another test already built is only copied
import os
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

import brain_board
import brain_buyers as buyers
import brain_trace
from tools import sell_proof


class BuyersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.packs = {kind: Path(cls.tmp.name) / test_cache.build_product(sell_proof.spec_for(kind), n, cls.tmp.name) for n, kind in enumerate(('sheets', 'planner', 'job_application'), 1)}

    def spoiled(self, kind, spoil):
        folder = Path(self.tmp.name) / ('spoiled-' + self.id().rsplit('.', 1)[-1] + str(len(os.listdir(self.tmp.name))))
        shutil.copytree(self.packs[kind], folder)
        spoil(folder)
        return folder

    def test_each_asks_ten_questions_and_names_what_was_seen(self):
        for folder in self.packs.values():
            for buyer, answers in buyers.ask(folder).items():
                self.assertEqual(len(answers), 10, buyer)
                self.assertGreaterEqual(sum(ok for ok, _, _ in answers.values()), 9, answers)
                self.assertTrue(all(seen for _, seen, _ in answers.values()), answers)

    def test_faults_are_found_and_reach_the_writer(self):
        def broken(folder):
            next(folder.glob('*.xlsx')).write_bytes(b'not a workbook')
            for name in ('LICENSE.txt', 'README.md'):
                (folder / name).unlink()
        folder = self.spoiled('sheets', broken)
        db = os.path.join(self.tmp.name, 'a.db')
        found = [reason for answers in buyers.ask(folder, 5, db).values() for ok, _, reason in answers.values() if not ok]
        self.assertTrue(any('does not open' in r for r in found) and any('what I may do' in r for r in found), found)
        talk = brain_board.talk(5, db)
        self.assertTrue(any('money back because' in str(row) for row in talk), talk)
        self.assertEqual(brain_trace._ask("SELECT ok FROM brain_trace WHERE role='buyer_parent'", (), db), [(0,)])

    def test_a_wrong_cell_is_seen_by_the_bookkeeper_only_in_the_file(self):
        def spoil(folder):
            path = next(folder.glob('*.xlsx'))
            with zipfile.ZipFile(path) as z:
                parts = {n: z.read(n) for n in z.namelist()}
            name = next(n for n in parts if n.startswith('xl/worksheets/') and b'<f>' in parts[n])
            head, rest = parts[name].split(b'<f>', 1)
            parts[name] = head + b'<f>1/0</f>' + rest.split(b'</f>', 1)[1]
            with zipfile.ZipFile(path, 'w') as z:
                for n, body in parts.items():
                    z.writestr(n, body)
        ok, seen, reason = buyers.ask(self.spoiled('sheets', spoil))['buyer_books']['Is there no error in any cell?']
        self.assertFalse(ok, seen)
        self.assertIn('error in', reason)

    def test_nothing_finished_nothing_said(self):
        self.assertIsNone(buyers.daily(os.path.join(self.tmp.name, 'b.db')))


if __name__ == '__main__':
    unittest.main()
