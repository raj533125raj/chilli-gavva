import json
import io
import os
import zipfile
import unittest
from unittest.mock import patch
import listing_builder as builder
from tests.test_cxcd_listing import ReadyPacksFixture


class ZipPrivacy(unittest.TestCase):
    def test_secret_inside_bundled_workbook_is_rejected(self):
        value='private-'+'workbook-credential'
        workbook=io.BytesIO()
        with zipfile.ZipFile(workbook,'w') as archive:archive.writestr('xl/worksheets/sheet1.xml','<text>'+value+'</text>')
        bundle=io.BytesIO()
        with zipfile.ZipFile(bundle,'w') as archive:archive.writestr('workbook.xlsx',workbook.getvalue())
        bundle.seek(0)
        with patch.dict(os.environ,GUMROAD_ACCESS_TOKEN=value):
            with self.assertRaisesRegex(ValueError,'private data'):builder.check_public_zip(bundle)


class Builder(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        self.pack = next((self.products/'upload').glob('51-*'))
        self.profile = self.pack/builder.PROFILE
        self.profile.write_text(json.dumps({'price_cents':int('2'+'00'),'currency':'usd'}))

    def test_real_pack_and_existing_buyer_copy(self):
        result = builder.build(self.pack,self.db,self.products)
        self.assertTrue(result.zip_path.is_file());self.assertTrue(result.cover_path.is_file())
        self.assertEqual(result.aid,51);self.assertLessEqual(len(result.tags),5)
        self.assertTrue(result.description.startswith('<p>A budget sheet spreadsheet with 6 tabs, including Income Log. It has 300 ready rows in every log, a dashboard with 2 charts and a filled example.'))  # CTD-2: opening from the files
        self.assertEqual(result.description.count('A budget sheet spreadsheet with 6 tabs'),1)
        self.assertIn('Open the .xlsx file',result.description)
        self.assertIn('<p>',result.description)
        self.assertNotIn('Draft:',result.name)
        self.assertFalse(result.create_args('https://files.example.com/pack')['published'])
        self.assertEqual(result.price,int('2'+'00'))

    def test_missing_invalid_private_price_never_defaults(self):
        for profile in ({},{'price_cents':True},{'price_cents':-1},{'price_cents':'private'}):
            self.profile.write_text(json.dumps(profile))
            with self.assertRaises(ValueError):builder.build(self.pack,self.db,self.products)
        self.profile.unlink()
        with self.assertRaises(ValueError):builder.build(self.pack,self.db,self.products)

    def test_gates_are_not_relaxed(self):
        with patch.object(builder.sell_ready,'evaluate_pack',return_value={'status':'ALMOST'}):
            with self.assertRaisesRegex(ValueError,'SELLABLE'):builder.build(self.pack,self.db,self.products)
        import truth_check
        with patch.object(truth_check,'check',return_value={'verdict':'needs fix'}):
            with self.assertRaisesRegex(ValueError,'truth'):builder.build(self.pack,self.db,self.products)

    def test_buyer_failure_and_trademark_are_blocked(self):
        import buyer_check
        with patch.object(buyer_check,'short_title',return_value=False):
            with self.assertRaises(ValueError):builder.build(self.pack,self.db,self.products)
        with patch.object(buyer_check,'title_choice',return_value=('Families Excel Budget Spreadsheet Records','Families')):
            with self.assertRaises(ValueError):builder.build(self.pack,self.db,self.products)

    def test_profile_and_zip_symlinks_refused(self):
        original=self.profile.read_text();self.profile.unlink()
        target=self.products/'private.json';target.write_text(original);self.profile.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'files'):builder.build(self.pack,self.db,self.products)
        self.profile.unlink();self.profile.write_text(original)
        with zipfile.ZipFile(self.pack/'product.zip','a') as archive:archive.write(self.profile,builder.PROFILE)
        with self.assertRaisesRegex(ValueError,'buyer ZIP'):builder.build(self.pack,self.db,self.products)
    def test_secret_in_public_copy_is_blocked_before_upload(self):
        value='private-'+'listing-credential'
        listing=self.pack/'listing.txt'
        listing.write_text(listing.read_text().replace('Description:\n','Description:\n'+value+' '))
        with patch.dict(os.environ,GUMROAD_ACCESS_TOKEN=value):
            with self.assertRaisesRegex(ValueError,'private data'):builder.build(self.pack,self.db,self.products)
