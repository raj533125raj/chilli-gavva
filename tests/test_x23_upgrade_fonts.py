from pathlib import Path
import re
import tempfile
import unittest

import pack_upgrade
import pdf_design
import pdf_print_check
from tests.test_x23_pdf_polish import SPEC


class UpgradeFontTests(unittest.TestCase):
    def test_embedded_fonts_survive_existing_upgrade_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sample-A4.pdf'
            pdf_design.build_planner_pdf(path, SPEC, 'A4')
            doc = pack_upgrade.read_pdf(path.read_bytes())
            self.assertEqual(len(doc['kids']), 4)
            rewritten = pack_upgrade.write_pdf(doc)
            path.write_bytes(rewritten)
            self.assertEqual(pdf_print_check.check(path), [])
            self.assertEqual(rewritten.count(b'/FontFile2 '), 2)

    def test_page_filter_is_still_refused_even_if_also_claimed_as_a_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sample-A4.pdf'
            pdf_design.build_planner_pdf(path, SPEC, 'A4')
            doc = pack_upgrade.read_pdf(path.read_bytes())
            page_id = doc['kids'][0]
            stream_id = int(re.search(rb'/Contents (\d+) 0 R', doc['objs'][page_id])[1])
            doc['objs'][stream_id] = doc['objs'][stream_id].replace(b' >>\nstream', b' /Filter /FlateDecode >>\nstream', 1)
            for i, body in list(doc['objs'].items()):
                if b'/Type /FontDescriptor' in body:
                    doc['objs'][i] = re.sub(rb'/FontFile2 \d+ 0 R', f'/FontFile2 {stream_id} 0 R'.encode(), body)
                    break
            with self.assertRaisesRegex(pack_upgrade.NotOurPdf, 'compressed streams'):
                pack_upgrade.read_pdf(pack_upgrade.write_pdf(doc))
