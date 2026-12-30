"""Packing the products compresses only when a product file really differs, and never misses a difference."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import db_crypt

KEY = {'DB_KEY': 'made-up-words-for-this-test-only-0123456789'}


class PackOnlyNew(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.products, self.saved = self.home / 'products', self.home / 'products.enc'
        for name, content in (('1-a/page.pdf', b'%PDF' + bytes(range(256)) * 9000), ('1-a/read.txt', b'hello'),
                              ('upload/1-a/empty.txt', b''), ('2-b/\u0c24.txt', b'telugu name')):
            path = self.products / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            path.chmod(0o644)
        self.pack()

    def pack(self):
        real = db_crypt._products_archive
        with mock.patch.object(db_crypt, '_products_archive', side_effect=real) as compress:
            db_crypt.pack_products(str(self.products), str(self.saved), KEY)
        return compress.call_count

    def the_saved_copy_is_right(self):
        with tempfile.TemporaryDirectory(dir=self.home) as out:
            db_crypt.unpack_products(str(self.saved), out, KEY)
            self.assertTrue(db_crypt.compare_product_trees(str(self.products), out))

    def test_nothing_new_leaves_the_saved_archive_alone(self):
        before = self.saved.read_bytes()
        os.utime(self.products / '1-a/read.txt', (1, 1))       # only the clock time of a file
        self.assertEqual(self.pack(), 0)
        self.assertEqual(self.saved.read_bytes(), before)

    def test_every_kind_of_difference_is_saved(self):
        def one_byte():
            path = self.products / '1-a/page.pdf'
            content = bytearray(path.read_bytes())
            content[-1] ^= 1
            path.write_bytes(content)
        changes = {'one byte, same length': one_byte,
                   'new file': lambda: (self.products / 'new.txt').write_text('x'),
                   'empty new file': lambda: (self.products / 'new-empty.txt').write_text(''),
                   'file gone': lambda: (self.products / '1-a/read.txt').unlink(),
                   'new name': lambda: (self.products / 'new.txt').rename(self.products / 'other.txt'),
                   'rights': lambda: (self.products / '1-a/page.pdf').chmod(0o755)}
        for words, change in changes.items():
            with self.subTest(words):
                before = self.saved.read_bytes()
                change()
                self.assertEqual(self.pack(), 1)
                self.assertNotEqual(self.saved.read_bytes(), before)
                self.the_saved_copy_is_right()
                self.assertEqual(self.pack(), 0)

    def test_a_damaged_or_missing_saved_archive_is_made_again(self):
        self.saved.write_bytes(self.saved.read_bytes()[:-4000])
        self.assertEqual(self.pack(), 1)
        self.the_saved_copy_is_right()
        self.saved.unlink()
        self.assertEqual(self.pack(), 1)
        self.the_saved_copy_is_right()

    def test_a_link_is_refused_as_always(self):
        (self.products / 'link.txt').symlink_to(self.products / '1-a/read.txt')
        before = self.saved.read_bytes()
        with self.assertRaises(db_crypt.CryptError):
            db_crypt.pack_products(str(self.products), str(self.saved), KEY)
        self.assertEqual(self.saved.read_bytes(), before)

    def test_no_plain_copy_is_left_behind(self):
        with tempfile.TemporaryDirectory(dir=self.home) as tmp, mock.patch.object(tempfile, 'tempdir', tmp):
            self.pack()
            (self.products / 'new.txt').write_text('x')
            self.pack()
            self.assertEqual(os.listdir(tmp), [])


if __name__ == '__main__':
    unittest.main()
