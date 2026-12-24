"""Job V2, path G: the list of free files on GitHub has only links that work."""
import re
import unittest

import selltest_site
import template_pages
import template_readme as tr


class Readme(unittest.TestCase):
    def test_every_file_is_there_and_no_page_before_its_day(self):
        text = tr.text()
        items = template_pages.everything()
        for link in re.findall(r'(?:\(|")(\.\./[^)"?]+)', text):
            self.assertTrue((tr.TARGET.parent / link).resolve().is_file(), link)
        for i in items:
            self.assertEqual(text.count('**' + i['title'] + '**'), 1)
        self.assertNotIn('/templates/invoice-template/)', text)
        self.assertIn('/templates/invoice-template/)', tr.text({'templates/invoice-template': '2027-01-01'}))
        self.assertIn('personal use', text)
        selltest_site.public_check(text)
        self.assertNotRegex(text.lower(), r'\brobot\b|agent|telegram|gumroad|\.py\b|v2')

    def test_the_file_is_fresh(self):
        self.assertTrue(tr.TARGET.is_file())
        names = re.findall(r'\*\*(.+?)\*\*', tr.TARGET.read_text())
        self.assertEqual(sorted(names), sorted(i['title'] for i in template_pages.everything()), 'run python3 template_readme.py')


if __name__ == '__main__':
    unittest.main()
