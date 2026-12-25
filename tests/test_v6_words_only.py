"""V6-G: the Truth Checker reads the words of the listing pictures without colouring a pixel."""
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest import mock

import mockups
import test_cache
import truth_check

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class WordsOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sell_proof
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.packs = [Path(cls.temp.name) / test_cache.build_product(sell_proof.spec_for(kind), 5, cls.temp.name)
                     for kind in ('planner', 'sheets', 'resume')]

    def setUp(self):
        truth_check._TEXTS_CACHE.clear()

    def test_the_same_words_without_starting_the_pdf_tool(self):
        for pack in self.packs:
            mockups.DRAWN = drawn = []
            try:
                mockups.make_images(str(pack))
            finally:
                mockups.DRAWN = None
            with mock.patch.object(mockups.subprocess, 'run', side_effect=AssertionError('drew a page')):
                self.assertEqual(truth_check.image_texts(str(pack)), drawn, pack.name)
            self.assertGreater(len(drawn), 10)

    def test_real_pictures_stay_real_afterwards_and_in_other_threads(self):
        pack = str(self.packs[0])
        before = {name: image.tobytes() for name, image in mockups.make_images(pack).items()}
        mockups._page_cache.clear()
        other = {}
        with mockups.words_only():
            mockups.make_images(pack)
            worker = threading.Thread(target=lambda: other.update(mockups.make_images(pack)))
            worker.start()
            worker.join()
        self.assertEqual({name: image.tobytes() for name, image in other.items()}, before)
        self.assertEqual({name: image.tobytes() for name, image in mockups.make_images(pack).items()}, before)
        with self.assertRaises(ValueError):
            with mockups.words_only():
                raise ValueError
        self.assertFalse(mockups._no_pixels())

    def test_link_facts_are_read_once_for_the_same_bytes(self):
        data = next(self.packs[0].glob('*A4.pdf')).read_bytes()
        truth_check._LINKS_CACHE.clear()
        first = truth_check.pdf_link_facts(data)
        first['pages'] = -1
        with mock.patch.object(truth_check, '_read_link_facts', side_effect=AssertionError('read again')):
            second = truth_check.pdf_link_facts(data)
        self.assertGreater(second['pages'], 0)
        self.assertEqual(second, truth_check._read_link_facts(data.decode('latin-1')))


class FastText(unittest.TestCase):
    def test_every_character_is_written_and_measured_as_before(self):
        import pdf_design
        import pdf_fonts
        import unicodedata

        def slow(text):
            out = []
            for ch in text:
                ch = pdf_design._PDF_SUBS.get(ch, ch)
                try:
                    ch.encode('cp1252')
                    out.append(ch)
                except UnicodeEncodeError:
                    out.append(unicodedata.normalize('NFKD', ch).encode('ascii', 'ignore').decode())
            return ''.join(out)
        letters = [chr(number) for number in range(0x3000) if not 0xd800 <= number <= 0xdfff]
        for start in range(0, len(letters), 40):
            text = ''.join(letters[start:start + 40])
            self.assertEqual(pdf_design._winansi(text), slow(text))
            for bold in (False, True):
                table = pdf_fonts.face(bold)['widths']
                data = slow(text).encode('cp1252')
                self.assertEqual(pdf_design.text_width(text, 11.5, bold, 0.3),
                                 sum(table[b - 32] if b >= 32 else 556 for b in data) * 11.5 / 1000.0 + 0.3 * len(data))


if __name__ == '__main__':
    unittest.main()
