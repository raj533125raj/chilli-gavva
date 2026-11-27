import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import gumroad_autolist as auto
from gumroad_api import APIError


class Probe(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'robot.db');self.messages=[]
        self.client=Mock()
        self.client.create_product.return_value={'id':'draft','short_url':'https://gumroad.com/l/probe','published':False}
        self.client.get_product.return_value={'id':'draft','published':False}
        self.pack=Mock(aid=51);self.pack.zip_path=self.root/'pack.zip';self.pack.zip_path.write_bytes(b'pack')
        self.pack.create_args.return_value={'published':False}
        self.enterContext(patch.object(auto,'choices',return_value=[self.pack]))
    def run_probe(self):
        return auto.probe(self.db,self.root,dt.datetime(2026,11,27,tzinfo=dt.timezone.utc),self.client,self.messages.append)
    def test_probe_creates_reads_and_deletes_without_enabling(self):
        auto.put('enabled',True,self.db)
        self.assertTrue(self.run_probe())
        self.client.create_product.assert_called_once_with(published=False)
        self.client.get_product.assert_called_once_with('draft');self.client.delete.assert_called_once_with('draft')
        self.client.enable.assert_not_called();self.assertFalse(auto.get('enabled',db_path=self.db))
        result=auto.get('probe',db_path=self.db)
        self.assertTrue(result['ok']);self.assertEqual(result['product_keys'],['id','published','short_url'])
        self.assertIn('Next: /autolist on',self.messages[-1])
    def test_exact_safe_failure_reasons(self):
        for reason,status in [('token ledu: GitHub secret GUMROAD_ACCESS_TOKEN pettandi',None),('scope ledu (403)',403),('API live lo ledu (404)',404)]:
            self.client.check_token.side_effect=APIError(reason,status)
            self.assertFalse(self.run_probe());self.assertIn(reason,self.messages[-1])
            self.assertFalse(auto.get('probe',db_path=self.db)['ok'])
        self.client.upload_file.assert_not_called()
    def test_failed_readback_still_deletes(self):
        self.client.get_product.side_effect=APIError('readback fail')
        self.assertFalse(self.run_probe());self.client.delete.assert_called_once_with('draft')
    def test_published_readback_disabled_and_deleted(self):
        self.client.get_product.return_value={'id':'draft','published':True}
        self.assertFalse(self.run_probe());self.client.disable.assert_called_once_with('draft')
        self.client.delete.assert_called_once_with('draft')
    def test_cleanup_failure_is_durable_and_blocks_success(self):
        self.client.delete.side_effect=APIError('cleanup fail')
        self.assertFalse(self.run_probe())
        self.assertEqual(auto.get('probe_cleanup',db_path=self.db),'draft')
        self.assertFalse(auto.get('probe',db_path=self.db)['ok'])
    def test_missing_id_does_not_crash(self):
        self.client.create_product.return_value={'url':'https://gumroad.com/l/probe'}
        self.assertFalse(self.run_probe());self.assertIn('id ledu',self.messages[-1])
    def test_missing_token_real_client_never_opens_network(self):
        with patch.object(auto,'configured_token',return_value=''),patch.object(auto,'choices') as choices:
            self.assertFalse(auto.probe(self.db,self.root,send=self.messages.append))
        choices.assert_not_called();self.assertIn('token ledu',self.messages[-1])
    def test_token_source_is_env_or_private_mac_config(self):
        value='private-'+'config-test'
        with patch.object(auto,'ROOT',self.root),patch.dict(os.environ,{},clear=True):
            path=self.root/'config.json';path.write_text(json.dumps({'gumroad_access_token':value}))
            self.assertEqual(auto.configured_token(),value)
            with patch.dict(os.environ,GUMROAD_ACCESS_TOKEN='env-test'):
                self.assertEqual(auto.configured_token(),'env-test')
            for text in ('[]','broken'):
                path.write_text(text);self.assertEqual(auto.configured_token(),'')
