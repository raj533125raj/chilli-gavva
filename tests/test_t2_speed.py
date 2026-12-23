"""T2-K: our document packs are quick, small, and the same input gives the same files."""
import hashlib
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import live_doc_packs
import product_builder
from docx_writer import steady_zip
from tools import sell_proof

KINDS = ('resume', 'planner', 'notion', 'habit_tracker', 'study_planner', 'recipe_book')
LATER = time.time() + 90000                                  # tomorrow: a clock time inside a file would show


def build(kind, temp):
    folder = Path(temp) / product_builder.build_product(sell_proof.spec_for(kind), 7, out_dir=temp)
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}, sum(p.stat().st_size for p in folder.iterdir())


class Speed(unittest.TestCase):
    def test_same_input_same_files_quick_and_small(self):
        for kind in KINDS:
            with self.subTest(kind), tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
                began = time.process_time()                  # work of this program only; other programs do not count
                first, size = build(kind, one)
                self.assertLess(time.process_time() - began, 30)
                self.assertLess(size, 12_000_000)
                real = time.localtime
                with mock.patch('time.time', return_value=LATER), mock.patch('time.localtime', side_effect=lambda s=None: real(LATER if s is None else s)):
                    second, _size = build(kind, two)
                self.assertEqual({n for n in first if first[n] != second.get(n)}, set())

    def test_live_packs_give_the_same_zip(self):
        for number in (22, 30, 57):
            with self.subTest(number), tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
                first = live_doc_packs.build(number, one)
                self.assertEqual(first['state'], 'ready', first)
                real = time.localtime
                with mock.patch('time.time', return_value=LATER), mock.patch('time.localtime', side_effect=lambda s=None: real(LATER if s is None else s)):
                    second = live_doc_packs.build(number, two)
                self.assertEqual(first['sha256'], second['sha256'])
                self.assertLess((Path(one) / 'next' / str(number) / 'product.zip').stat().st_size, 6_000_000)

    def test_steady_zip_keeps_every_byte_of_the_parts(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'a.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('one.txt', 'x' * 900)
                archive.writestr('two/three.bin', bytes(range(256)))
            steady_zip(path)
            with zipfile.ZipFile(path) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), ['one.txt', 'two/three.bin'])
                self.assertEqual(archive.read('two/three.bin'), bytes(range(256)))
            self.assertEqual([p.name for p in Path(temp).iterdir()], ['a.zip'])


if __name__ == '__main__':
    unittest.main()
