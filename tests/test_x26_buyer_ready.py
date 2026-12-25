"""The twelve parity pack recipes must pass the unchanged six-part buyer gate."""
import datetime as dt
import tempfile
import unittest
import test_cache  # a pack another test already built is only copied
from pathlib import Path
import buyer_ready
import product_builder
from tools.ci_real_packs import PACKS
from tools.sell_proof import spec_for

NOW = dt.datetime(2026, 12, 20, 7, tzinfo=dt.timezone.utc)


class RealPacks(unittest.TestCase):
    def test_all_twelve_actual_upload_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            products = Path(tmp)/'products'
            for aid, kind in PACKS:
                with self.subTest(aid=aid, kind=kind):
                    folder = test_cache.build_product(spec_for(kind), aid, out_dir=str(products))
                    result = product_builder.truth_check_folder(aid, folder, db_path=str(Path(tmp)/'robot.db'), out_dir=str(products), notify_fn=lambda text: False)
                    self.assertEqual(result.get('verdict'), 'ready', result)
                    pack = products/'upload'/folder
                    score = buyer_ready.score(pack, now=NOW, kind=kind)
                    print('X26 buyer-ready', aid, kind, score, flush=True)
                    self.assertTrue(score['passed'], score)
                    self.assertTrue(buyer_ready.allowed(pack, now=NOW, kind=kind))


class ContentCounts(unittest.TestCase):
    def test_docx_requires_real_text_not_just_an_archive_part(self):
        import io
        import zipfile
        for content, expected in [('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>', 0),
                                  ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Experience</w:t></w:r></w:p></w:body></w:document>', 1), ('broken', 0)]:
            data = io.BytesIO()
            with zipfile.ZipFile(data, 'w') as archive:
                archive.writestr('word/document.xml', content)
            self.assertEqual(buyer_ready._count('resume.docx', data.getvalue()), expected)
