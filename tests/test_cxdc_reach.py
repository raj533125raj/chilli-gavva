import io
import json
from unittest.mock import Mock
import listing_builder as builder
import gumroad_api
from tests.test_cxcd_listing import ReadyPacksFixture


class Reach(ReadyPacksFixture):
    def test_private_taxonomy_clean_tags_and_no_store_settings(self):
        pack=next((self.products/'upload').glob('51-*'))
        profile={'price_cents':int('2'+'00'),'taxonomy_id':'stationery',
                 'tags':['weekly budget','Weekly Budget','Google','family records','cash tracker','daily records','budget sheet'],
                 'store_description':'Private owner store notes'}
        path=pack/builder.PROFILE;path.write_text(json.dumps(profile));before=path.read_bytes()
        listing=builder.build(pack,self.db,self.products)
        self.assertEqual(len(listing.tags),5)
        self.assertEqual(listing.tags[0],'weekly budget');self.assertNotIn('Google',listing.tags)
        opener=Mock(return_value=io.BytesIO(b'{"success":true,"product":{"id":"draft"}}'))
        client=gumroad_api.Client('fake',opener=opener)
        client.create_product(**listing.create_args('https://files.example.com/pack'))
        request=opener.call_args.args[0];payload=json.loads(request.data)
        self.assertEqual(payload['taxonomy_id'],'stationery')
        self.assertEqual(payload['tags'],list(listing.tags));self.assertEqual(payload['published'],'false')
        self.assertEqual(request.full_url,gumroad_api.BASE+'/products')
        self.assertNotIn('store_description',payload);self.assertEqual(path.read_bytes(),before)
    def test_missing_taxonomy_is_omitted_and_bad_profile_refused(self):
        pack=next((self.products/'upload').glob('51-*'));path=pack/builder.PROFILE
        path.write_text(json.dumps({'price_cents':int('2'+'00')}))
        listing=builder.build(pack,self.db,self.products)
        opener=Mock(return_value=io.BytesIO(b'{"success":true,"product":{"id":"draft"}}'))
        gumroad_api.Client('fake',opener=opener).create_product(**listing.create_args('https://files.example.com/pack'))
        self.assertNotIn('taxonomy_id',json.loads(opener.call_args.args[0].data))
        path.write_text('[]')
        with self.assertRaises(ValueError):builder.build(pack,self.db,self.products)
