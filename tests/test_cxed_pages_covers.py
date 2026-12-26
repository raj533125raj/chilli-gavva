import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import gumroad_autolist as auto
import listed_site
import tg_listed
import tests.test_cxdc_site as cxdc_site_tests
from tests.only_own import only_own_tests
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


@only_own_tests
class PublicImages(cxdc_site_tests.ListedPages):
    PACKS=((51,'sheets'),)
    def test_previews_and_cover_are_built_and_added_once_only_when_live(self):
        tg_listed.set_listed(51,'https://gumroad.com/l/real-pack',self.db)
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(51,1,'2026-11-27','listed','product-id','https://gumroad.com/l/real-pack','sheets','Buyer Pack')")
        listed_site.prepare(self.db,self.products)
        root=self.products/'listed-site'/'listed-51'
        images=sorted(root.glob('*.png'))
        self.assertGreaterEqual(len(images),4)
        client=Mock()
        self.assertEqual(listed_site.sync_covers(self.db,self.products,client,Mock(side_effect=OSError('not live'))),[])
        client.add_cover.assert_not_called()
        def live(request,timeout):
            self.assertTrue(request.full_url.startswith('https://'))
            self.assertIsNone(request.get_header('Authorization'))
            return io.BytesIO((root/request.full_url.rsplit('/',1)[-1]).read_bytes())
        urls=listed_site.sync_covers(self.db,self.products,client,live)
        self.assertEqual(len(urls),len(images))
        self.assertTrue(all('/listed-51/' in u for u in urls))
        self.assertEqual(client.add_cover.call_count,len(images))
        self.assertEqual(listed_site.sync_covers(self.db,self.products,client,live),[])
        self.assertEqual(client.add_cover.call_count,len(images))
        auto.put('owner_off',True,self.db)
        self.assertEqual(listed_site.sync_covers(self.db,self.products,client,live),[])
