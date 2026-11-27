import json
from unittest.mock import patch
import listing_builder as builder
from tests.test_cxcd_listing import ReadyPacksFixture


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
        self.assertIn('Scattered records',result.description)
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
