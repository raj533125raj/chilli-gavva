import unittest
from urllib.parse import parse_qsl, urlsplit
import utm


class UTMTests(unittest.TestCase):
    def test_every_source_and_idempotence(self):
        for source in utm.SOURCES:
            tagged = utm.product_url('https://example.gumroad.com/l/sample?code=sample&empty=#notes', source)
            self.assertEqual(tagged, utm.product_url(tagged, source))
            parsed = urlsplit(tagged)
            fields = dict(parse_qsl(parsed.query, keep_blank_values=True))
            self.assertEqual(fields['code'], 'sample')
            self.assertEqual(fields['empty'], '')
            self.assertEqual(fields['utm_source'], source)
            self.assertEqual(parsed.fragment, 'notes')
            self.assertEqual(parsed.path, '/l/sample')

    def test_replace_duplicates_preserves_affiliate_and_coupon(self):
        url = 'https://gumroad.com/l/sample?utm_source=old&UTM_Source=other&utm_medium=old&affiliate=sample&coupon=sample'
        pairs = parse_qsl(urlsplit(utm.product_url(url, 'channel', 'winter')).query)
        self.assertEqual(sum(k == 'utm_source' for k, _ in pairs), 1)
        self.assertIn(('affiliate', 'sample'), pairs)
        self.assertIn(('coupon', 'sample'), pairs)
        self.assertIn(('utm_campaign', 'winter'), pairs)

    def test_reject_wrong_host_credentials_path_source_and_personal_campaign(self):
        for url in ('http://example.gumroad.com/l/sample', 'https://gumroad.com.evil.example/l/sample',
                    'https://evil.example/l/sample', 'https://name@example.com/l/sample',
                    'https://example.gumroad.com/login', 'https://example.gumroad.com:444/l/sample',
                    'https://example.gumroad.com/l/sample\n'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                utm.product_url(url, 'site')
        with self.assertRaises(ValueError): utm.product_url('https://gumroad.com/l/sample', 'unknown')
        with self.assertRaises(ValueError): utm.product_url('https://gumroad.com/l/sample', 'site', 'name@example.com')


if __name__ == '__main__':
    unittest.main()
