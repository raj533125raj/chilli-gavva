import tempfile
from pathlib import Path
import unittest
import zipfile
try:
    from PIL import Image
except ImportError:
    Image=None

from gumroad_api import Client
from tools.sell_rehearsal import OfflineAPI


@unittest.skipUnless(Image,'Pillow required')
class RehearsalTransport(unittest.TestCase):
    def test_official_metadata_and_real_images_are_supported_without_changing_protected_fields(self):
        api=OfflineAPI();client=Client('fixture-gumroad',opener=api.open)
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            with zipfile.ZipFile(folder/'product.zip','w') as z:z.writestr('buyer.txt','buyer content')
            url=client.upload_file(folder/'product.zip')
            product=client.create_product(name='Families Subscription Tracker',description='<p>Buyer files</p>',price=0,file_url=url)
            pid=product['id'];client.enable(pid)
            product=client.get_product(pid)
            protected={k:product.get(k) for k in ('url','price','published','files')}
            self.assertEqual(len(client.list_categories()),4)
            client.update_listing(pid,taxonomy_id=41,tags=['subscription tracker'])
            cover=folder/'cover.png';Image.new('RGB',(1280,720),'white').save(cover)
            client.upload_image(pid,cover)
            thumb=folder/'thumbnail.jpg';Image.new('RGB',(600,600),'white').save(thumb)
            client.upload_image(pid,thumb,thumbnail=True)
            actual=client.get_product(pid)
            self.assertEqual({k:actual.get(k) for k in protected},protected)
            self.assertEqual(actual['category'],'business/spreadsheets')
            self.assertEqual(len(actual['covers']),1)
            self.assertTrue(actual['thumbnail_url'])
            self.assertEqual(len(api.uploads),1)
