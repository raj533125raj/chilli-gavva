import html
import json
from pathlib import Path
import re
import tempfile
import unittest
import test_cache  # a pack another test already built is only copied
from unittest.mock import patch
import listing_builder
import listing_description
import mockups
import product_builder
from tools import sell_proof


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


@unittest.skipUnless(mockups.available(),'Pillow required')
class TwelveListingPages(unittest.TestCase):
    def test_twelve_real_buyer_packs_have_exact_contents_three_steps_and_faq(self):
        import guardrails
        import zipfile
        kinds=('resume','sheets','planner','notion','biz_sheets','digital_planner')*2
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);products=root/'products';db=str(root/'test.db')
            with patch.object(product_builder,'PRODUCTS_DIR',str(products)):
                for aid,kind in enumerate(kinds,61001):
                    with self.subTest(kind=kind,aid=aid):
                        spec=sell_proof.spec_for(kind)
                        with guardrails.connect(db) as conn:
                            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,?,'approved')",(aid,spec.get('title',kind),json.dumps(spec)));conn.commit()
                        folder=test_cache.build_product(spec,aid,out_dir=str(products))
                        product_builder._record(db,aid,'built',folder)
                        result=product_builder.truth_check_folder(aid,folder,db_path=db,out_dir=str(products),notify_fn=lambda t:True)
                        self.assertEqual(result['verdict'],'ready')
                        pack=products/'upload'/folder
                        (pack/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
                        listing=listing_builder.build(pack,db,products)
                        description=html.unescape(re.sub('<[^>]+>','',listing.description).replace('<br>','\n'))
                        for section in ('WHAT YOU GET','WHO IT IS FOR','HOW IT WORKS','FORMAT + COMPATIBILITY','LICENSE','DELIVERY','FAQ'):
                            self.assertIn(section,description)
                        self.assertEqual(description.count('Q:'),3)
                        self.assertIn('1. Download',description);self.assertIn('2. ',description);self.assertIn('3. Save',description)
                        with zipfile.ZipFile(pack/'product.zip') as archive:
                            for name in archive.namelist():
                                if not name.endswith('/'):self.assertIn(name,description)
                        self.assertIn('Instant download',description);self.assertFalse(listing_description.UNSUPPORTED.search(description))

    def test_invented_claims_and_missing_license_evidence_refused(self):
        import zipfile
        with tempfile.TemporaryDirectory() as temp:
            pack=Path(temp)
            with zipfile.ZipFile(pack/'product.zip','w') as archive:
                archive.writestr('README.txt','Real instructions');archive.writestr('LICENSE.txt','Personal use only')
            copy={'who_for':['Freelancers organizing invoices']}
            for text in ('Proven results.', 'Five-star testimonials.', 'Act now.', 'Treat anxiety with this planner.'):
                with self.assertRaises(ValueError):listing_description.make(pack,copy,text)
            with zipfile.ZipFile(pack/'product.zip','w') as archive:archive.writestr('README.txt','Real instructions')
            with self.assertRaisesRegex(ValueError,'license evidence'):listing_description.make(pack,copy,'Real files.')


@unittest.skipUnless(mockups.available(),'Pillow required')
class SampleImageTransport(unittest.TestCase):
    def test_sample_artwork_uses_verified_cover_and_three_preview_path(self):
        from tests.test_cxhc_samples import FreeSamples
        import gumroad_samples
        import gumroad_autolist as auto
        import listed_site
        from unittest.mock import Mock
        import io
        case=FreeSamples();case.setUp()
        try:
            sample=gumroad_samples.choices(case.db,case.products)[0]
            gumroad_samples.save_link(sample,'https://gumroad.com/l/free',case.db)
            with auto.connect(case.db) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-29','listed','free','https://gumroad.com/l/free','sheets','Free sample')",(sample.aid,))
            listed_site.prepare(case.db,case.products)
            root=case.products/'listed-site'/('sample-'+str(sample.aid))
            self.assertEqual(len(list(root.glob('*.png'))),4)
            client=Mock()
            def live(req,timeout):return io.BytesIO((root/req.full_url.rsplit('/',1)[-1]).read_bytes())
            urls=listed_site.sync_covers(case.db,case.products,client,live)
            self.assertEqual(len(urls),4)
            self.assertTrue(all('/sample-' in url for url in urls))
            self.assertEqual(listed_site.sync_covers(case.db,case.products,client,live),[])
        finally:case.doCleanups()
