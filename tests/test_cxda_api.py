import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError
import gumroad_api as api


def response(data=None, etag=None):
    result = io.BytesIO(json.dumps(data).encode())
    result.headers = {'ETag': etag} if etag else {}
    return result


class API(unittest.TestCase):
    def setUp(self):
        self.open = Mock()
        self.sleep = Mock()
        self.token = 'private-' + 'test-value'
        self.client = api.Client(self.token, opener=self.open, sleep=self.sleep)

    def test_user_and_no_token(self):
        self.open.return_value = response({'success': True, 'user': {'id': 'owner'}})
        self.assertEqual(self.client.check_token()['id'], 'owner')
        self.assertEqual(self.open.call_args.args[0].get_header('Authorization'), 'Bearer ' + self.token)
        self.assertEqual(self.open.call_args.kwargs['timeout'], 30)
        with self.assertRaisesRegex(api.APIError, 'token ledu'):
            api.Client('').check_token()

    def test_status_errors_are_safe(self):
        for code, message in ((401,'token sari ledu'),(403,'scope ledu'),(404,'API live lo ledu'),(400,'request fail')):
            self.open.side_effect = HTTPError('https://api.gumroad.com/' + self.token, code, self.token, {}, io.BytesIO(self.token.encode()))
            with self.assertRaises(api.APIError) as caught:
                self.client.check_token()
            self.assertIn(message, str(caught.exception))
            self.assertNotIn(self.token, str(caught.exception))
            self.assertEqual(caught.exception.status, code)

    def test_retries_have_backoff_and_limit(self):
        for code in (429,500,503):
            self.open.reset_mock(); self.sleep.reset_mock()
            self.open.side_effect = [HTTPError(api.BASE,code,'',{},None) for _ in range(3)] + [response({'success':True,'user':{}})]
            self.client.check_token()
            self.assertEqual(self.open.call_count,4)
            self.assertEqual([c.args[0] for c in self.sleep.call_args_list],[1,2,4])
        self.open.side_effect = HTTPError(api.BASE,429,'',{},None)
        with self.assertRaises(api.APIError):self.client.check_token()

    def test_timeout_network_and_invalid_response(self):
        for issue in (TimeoutError(self.token), URLError(self.token), response({'success':False,'message':self.token}), response([]), response({'success':True})):
            self.open.side_effect = issue if isinstance(issue,Exception) else None
            self.open.return_value = issue
            with self.assertRaises(api.APIError) as caught:self.client.check_token()
            self.assertNotIn(self.token,str(caught.exception))

    def test_multipart_keeps_etags_and_never_sends_auth_to_storage(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(api,'PART_SIZE',3):
            path=Path(temp)/'product.zip';path.write_bytes(b'abcdef')
            self.open.side_effect=[response({'success':True,'upload_id':'up','key':'key','parts':[
                {'part_number':2,'presigned_url':'https://storage.example.com/two'},
                {'part_number':1,'presigned_url':'https://storage.example.com/one'}]}),
                response(etag='"first"'),response(etag='"second"'),response({'success':True,'file_url':'https://files.example.com/pack'})]
            self.assertEqual(self.client.upload_file(path),'https://files.example.com/pack')
            requests=[call.args[0] for call in self.open.call_args_list]
            self.assertEqual([r.data for r in requests[1:3]],[b'abc',b'def'])
            for req in requests[1:3]:self.assertIsNone(req.get_header('Authorization'))
            self.assertEqual(json.loads(requests[-1].data)['parts'],[{'part_number':1,'etag':'"first"'},{'part_number':2,'etag':'"second"'}])

    def test_abort_on_bad_upload_or_completion(self):
        for parts, finish in (([],None),([{'part_number':1,'presigned_url':'http://bad.test'}],None),
                              ([{'part_number':1,'presigned_url':'https://storage.example.com/part'}],{'success':True})):
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'pack.zip';path.write_bytes(b'abc')
                replies=[response({'success':True,'upload_id':'up','key':'key','parts':parts})]
                if finish:replies += [response(etag='"tag"'),response(finish)]
                replies += [response({'success':True})]
                self.open.reset_mock();self.open.side_effect=replies
                with self.assertRaises(api.APIError):self.client.upload_file(path)
                self.assertTrue(self.open.call_args.args[0].full_url.endswith('/files/abort'))

    def test_create_is_always_draft(self):
        self.open.return_value=response({'success':True,'product':{'id':'p'}})
        data=dict(name='Planner',description='<p>Real files</p>',price=int('1'+'00'),file_url='https://files.example.com/pack')
        self.assertEqual(self.client.create_product(**data),{'id':'p'})
        sent=json.loads(self.open.call_args.args[0].data)
        self.assertEqual(sent['published'],'false');self.assertNotIn('file',sent)
        with self.assertRaises(api.APIError):self.client.create_product(**data,published=True)
        self.open.return_value=response({'success':True,'product':{'url':'https://gumroad.com/l/pack'}})
        with self.assertRaisesRegex(api.APIError,'Product id ledu'):self.client.create_product(**data)

    def test_methods_and_missing_fields(self):
        for method, action in (('PUT',self.client.enable),('PUT',self.client.disable),('DELETE',self.client.delete)):
            self.open.return_value=response({'success':True});action('p/one')
            req=self.open.call_args.args[0];self.assertEqual(req.method,method);self.assertIn('p%2Fone',req.full_url)
        self.open.return_value=response({'success':True});self.client.add_cover('p','https://images.example.com/cover.png')
        with self.assertRaises(api.APIError):self.client.add_cover('p','http://bad.test')
        self.open.return_value=response({'success':True,'product':{'id':'p'}})
        self.assertEqual(self.client.get_product('p')['id'],'p')
        self.open.return_value=response({'success':True,'sales':[],'next_page_key':'next'})
        self.assertEqual(self.client.list_sales('2026-11-27','page')['next_page_key'],'next')
        self.assertIn('page_key=page',self.open.call_args.args[0].full_url)
        self.open.return_value=response({'success':True})
        with self.assertRaises(api.APIError):self.client.list_sales()

    def test_redirects_refused(self):
        self.assertIsNone(api.NoRedirect().redirect_request(None,None,302,'',{},'https://evil.example.com'))
