import unittest
from unittest.mock import patch
import gumroad_autolist as auto
import gumroad_retitle as retitle
from gumroad_api import APIError
import tests.test_cxdb_run as cxdb_run_tests
from tests.test_cxdb_run import NOW
from tests.only_own import only_own_tests


@only_own_tests
class DuplicateGate(cxdb_run_tests.Run):
    def test_owner_live_shapes_block_before_upload_until_retitled(self):
        for aid,name in ((12,'Families Budget Spreadsheet Organizing Daily Records'),
                         (15,'Families Budget Spreadsheet Organizing Daily Records'),
                         (16,'Families Budget Spreadsheet Organizing Daily Records'),
                         (30,'Applicants Resume Bundle Organizing Job Applications'),
                         (56,'Applicants Resume Bundle Organizing Job Applications')):
            self.client.list_products.return_value=[dict(id=str(aid),name=name,published=True)]
            with self.assertRaises(APIError):
                retitle.require_unique(name,self.client,self.db)
        self.client.list_products.return_value=[dict(id='live',name=self.packs[0].name,published=True)]
        self.assertEqual(self.run_auto(only_id=1),[])
        self.client.upload_file.assert_not_called()
        self.assertTrue(auto.get('retitle_needed_1',db_path=self.db))
        self.assertEqual(auto.listed_today(self.db,NOW),0)
        self.packs[0]=__import__('dataclasses').replace(self.packs[0],name='Families Weekly Bill Payment Workbook')
        self.assertEqual(self.run_auto(only_id=1),[1])
        self.assertFalse(auto.get('retitle_needed_1',db_path=self.db))

    def test_catalog_unavailable_cannot_publish(self):
        self.client.list_products.side_effect=APIError('Catalog unavailable')
        self.assertEqual(self.run_auto(only_id=1),[])
        self.client.upload_file.assert_not_called();self.client.enable.assert_not_called()

    def test_new_live_collision_during_upload_blocks_enable(self):
        original=self.client.upload_file.side_effect
        def upload(path):
            self.client.list_products.return_value=[dict(id='another',published=True,name=self.packs[0].name)]
            return 'https://files.example.com/zip'
        self.client.upload_file.side_effect=upload
        self.assertEqual(self.run_auto(only_id=1),[])
        self.client.enable.assert_not_called()
        self.client.disable.assert_called_once()


class Overlap(unittest.TestCase):
    def test_eighty_percent_includes_boundary_case_and_normalizes_filler(self):
        self.assertEqual(retitle.title_overlap('Families Monthly Budget Tracking Spreadsheet','Families Monthly Budget Tracking Workbook'),0.8)
        self.assertEqual(retitle.title_overlap('Families Budget Spreadsheet Organizing Daily Records','Families Budget Spreadsheet'),1)
        self.assertLess(retitle.title_overlap('Families Budget Spreadsheet','Applicants Resume Bundle'),0.8)
