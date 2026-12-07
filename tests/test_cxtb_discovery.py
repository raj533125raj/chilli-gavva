import copy
import datetime as dt
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
import zipfile

import gumroad_autolist as auto
import listing_discovery as discovery
from tests.test_cxta_audit import product

NOW=dt.datetime(2026,12,7,7,tzinfo=dt.timezone.utc)
CATEGORIES=[dict(id=41,path='business/spreadsheets'),dict(id=42,path='design/social-media/templates'),dict(id=43,path='career/resume')]


class Discovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'db')
        with zipfile.ZipFile(self.root/'product.zip','w') as z:
            z.writestr('README.md','# Social Media Toolkit for Creators\n')
            z.writestr('social-media-templates.docx','buyer content')
        self.pack=SimpleNamespace(pack=self.root,taxonomy_id='',tags=('social media','caption templates'))
        self.client=Mock();self.client.list_categories.return_value=copy.deepcopy(CATEGORIES)

    def test_real_subject_beats_misclassified_docx_and_uses_official_id(self):
        fields=discovery.fields(product(),self.pack,self.client)
        self.assertEqual(fields['taxonomy_id'],42)
        self.assertIn('social media',fields['tags'])
        self.assertNotIn('category',fields)

    def test_explicit_private_category_must_exist_and_both_fields_validate(self):
        self.pack.taxonomy_id='41'
        self.assertEqual(discovery.category_fields({},self.pack,CATEGORIES),{'taxonomy_id':41})
        p=product();p.update(taxonomy_id=41,category='business/spreadsheets')
        self.assertEqual(discovery.category_fields(p,self.pack,CATEGORIES),{})
        self.pack.taxonomy_id='9999'
        self.assertEqual(discovery.category_fields({},self.pack,CATEGORIES),{'taxonomy_id':42})
        self.assertEqual(discovery.category_fields({},self.pack,[]),{})

    def test_weekly_check_all_twelve_no_mutations_or_daily_repeat(self):
        rows=[dict(product(i),taxonomy_id=41,category='business/spreadsheets') for i in range(12)]
        rows[0]['tags']=[];rows[1]['category']='unknown'
        self.client.list_products.return_value=rows
        self.client.get_product.side_effect=lambda pid:rows[int(pid[1:])]
        result=discovery.weekly_check(self.db,NOW,self.client)
        self.assertEqual((result['total'],result['ready'],result['missing']),(12,10,['p0','p1']))
        self.assertEqual(discovery.weekly_check(self.db,NOW+dt.timedelta(days=1),self.client),result)
        self.assertEqual(self.client.list_products.call_count,1)
        discovery.weekly_check(self.db,NOW+dt.timedelta(days=7),self.client)
        self.assertEqual(self.client.list_products.call_count,2)
        self.assertEqual({call[0] for call in self.client.method_calls},{'list_categories','list_products','get_product'})

    def test_outage_is_not_a_success_and_owner_step_only_sunday(self):
        from gumroad_api import APIError
        self.client.list_categories.side_effect=APIError('unavailable')
        self.assertIsNone(discovery.weekly_check(self.db,NOW,self.client))
        self.assertEqual(auto.get('discover_check',{},self.db),{})
        self.assertEqual(discovery.sunday_line(self.db,NOW),'')
        line=discovery.sunday_line(self.db,NOW+dt.timedelta(days=6))
        self.assertEqual(line.count('Gumroad > Settings > Profile'),1)
        self.assertIn('Bio, Sections',line)

    def test_new_sample_uses_real_parent_subject_for_category(self):
        import shutil
        parent=self.root/'upload/7-parent';parent.mkdir(parents=True)
        shutil.copy2(self.root/'product.zip',parent/'product.zip')
        sample=SimpleNamespace(pack=self.root/'sample',taxonomy_id='',sample_parent=7)
        self.assertEqual(discovery.creation_fields(sample,self.client,self.root),{'taxonomy_id':42})
