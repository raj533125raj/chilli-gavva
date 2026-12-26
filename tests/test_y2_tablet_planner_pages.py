"""Y2-B: every landscape page of the tablet planner is drawn and looked at (the portrait files: test_p1_planner_quality).

The files are looked at two at a time: Poppler and Pillow do the work outside of Python's lock."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest

import test_cache
from tools import sell_proof
from tools import visual_qa as qa


@unittest.skipUnless(qa.available(), 'Pillow and Poppler required')
class TabletPlannerPages(unittest.TestCase):
    def test_every_landscape_page_and_preview_has_zero_flags(self):
        kind = 'digital_planner'
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            pack = temp / 'products' / test_cache.build_product(sell_proof.spec_for(kind), 1, out_dir=str(temp / 'products'))
            pdfs = sorted(pack.rglob('*.pdf'))
            landscape = [pdf for pdf in pdfs if 'portrait' not in pdf.name]
            self.assertEqual((len(pdfs), len(landscape)), (6, 4), [pdf.name for pdf in pdfs])
            with ThreadPoolExecutor(2) as pool:
                reports = list(pool.map(lambda pdf: qa.check_pdf(pdf, temp / 'seen' / pdf.stem, kind), landscape))
            self.assertGreater(sum(len(r['pages']) for r in reports), 1700)
            self.assertEqual([flag for r in reports for flag in r['flags']], [])
            for pdf in pdfs:                 # now the pack without its PDFs: previews and cover by the same rules
                pdf.unlink()
            rest = qa.check_pack(pack, temp / 'pictures', kind)
            self.assertGreaterEqual(rest['previews'], 3)
            self.assertEqual(rest['flags'], [])


if __name__ == '__main__':
    unittest.main()
