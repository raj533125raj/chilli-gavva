"""V6-G-2: the facts of a ZIP are read once per content, and never from memory when the content changed."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zipfile

import file_facts


def pack(folder, **files):
    with zipfile.ZipFile(Path(folder) / 'product.zip', 'w') as archive:
        for name, text in files.items():
            archive.writestr(name.replace('_', '.'), text)
    return Path(folder)


class ReadOnce(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = temp.name
        file_facts._ZIPS.clear()

    def test_same_bytes_one_reading_and_every_caller_gets_its_own_answer(self):
        pack(self.folder, planner_md='one')
        with mock.patch.object(file_facts, '_zip_facts', wraps=file_facts._zip_facts) as read:
            first = file_facts.read(self.folder)
            first['buyer_files'].append('made up')
            self.assertEqual(file_facts.read(self.folder)['buyer_files'], ['planner.md'])
        self.assertEqual(read.call_count, 1)

    def test_a_changed_zip_is_read_again_even_with_the_old_time_stamp(self):
        import os
        path = pack(self.folder, planner_md='one') / 'product.zip'
        file_facts.read(self.folder)
        stamp = path.stat()
        pack(self.folder, tracker_md='one')
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertEqual(file_facts.read(self.folder)['buyer_files'], ['tracker.md'])

    def test_a_damaged_zip_is_an_error_every_time(self):
        path = pack(self.folder, planner_md='one' * 50) / 'product.zip'
        data = bytearray(path.read_bytes())
        data[45] ^= 255
        path.write_bytes(data)
        for _ in range(2):
            with self.assertRaises(ValueError):
                file_facts.read(self.folder)

    def test_private_data_is_searched_once_per_content_and_a_bad_zip_every_time(self):
        import listing_builder
        import secret_guard
        listing_builder._CLEAN.clear()
        path = pack(self.folder, planner_md='calm week') / 'product.zip'
        with mock.patch.object(secret_guard, 'scan_text', return_value=[]) as search:
            listing_builder.check_public_zip(path)
            listing_builder.check_public_zip(path)
            self.assertEqual(search.call_count, 1)
            pack(self.folder, planner_md='calm week two')
            listing_builder.check_public_zip(path)
            self.assertEqual(search.call_count, 2)
            with mock.patch.dict('os.environ', {secret_guard.SECRET_ENV[0]: 'a-new-made-up-secret'}):
                listing_builder.check_public_zip(path)                                # a new secret: search again
            self.assertEqual(search.call_count, 3)
        with mock.patch.object(secret_guard, 'scan_text', return_value=['found']):    # a stricter guard asks again
            for _ in range(2):
                with self.assertRaises(ValueError):
                    listing_builder.check_public_zip(path)

    def test_the_memory_stays_small(self):
        for number in range(file_facts._ZIPS_MAX + 5):
            pack(self.folder, planner_md=str(number))
            file_facts.read(self.folder)
        self.assertEqual(len(file_facts._ZIPS), file_facts._ZIPS_MAX)


if __name__ == '__main__':
    unittest.main()
