"""T2-B: a Word file made by docx_writer is a valid package with real lists, tabs, links and page fields."""
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import docx_writer as dw

W = '{%s}' % dw._W
# The order the Office Open XML schema gives (CT_PPr / CT_RPr); a wrong order is what makes Word ask to repair.
PPR = ['pStyle', 'keepNext', 'keepLines', 'pageBreakBefore', 'widowControl', 'numPr', 'pBdr', 'shd', 'tabs', 'spacing',
       'ind', 'jc', 'outlineLvl']
RPR = ['rStyle', 'rFonts', 'b', 'i', 'caps', 'color', 'spacing', 'sz', 'szCs', 'u', 'lang']


def sample(paper='Letter', look='classic'):
    doc = dw.Doc(paper, dw.LOOKS[look], 'Sample', header='EXAMPLE', footer='Sample & more')
    doc.para('Maya Example', 'Title')
    doc.para('[email](mailto:name@example.com) | [Your city]', 'Contact')
    doc.heading('Experience')
    doc.split('Office Assistant', '2022 - 2026', bold=True)
    doc.bullet('Filed **60 letters** a day < on time & in order')
    doc.number('First'); doc.number('Second')
    doc.para('Between')
    doc.number('First again')
    doc.check('Done')
    doc.page_break()
    doc.heading('Skills', 2)
    doc.table([['Skill', 'Level'], ['Filing', 'Good']], [2, 1])
    return doc


class Writer(unittest.TestCase):
    def test_every_part_is_valid_and_ordered(self):
        for paper in dw.PAPER:
            for look in dw.LOOKS:
                with self.subTest(paper=paper, look=look):
                    parts = sample(paper, look).parts()
                    for name, text in parts.items():
                        root = ET.fromstring(text.encode())
                        for tag, order in ((W + 'pPr', PPR), (W + 'rPr', RPR)):
                            for node in root.iter(tag):
                                places = [order.index(child.tag.replace(W, '')) for child in node]
                                self.assertEqual(places, sorted(places), (name, ET.tostring(node)))
                    size = re.search(r'<w:pgSz w:w="(\d+)" w:h="(\d+)"', parts['word/document.xml'])
                    self.assertEqual(tuple(map(int, size.groups())), dw.PAPER[paper])

    def test_every_link_style_and_list_exists(self):
        parts = sample().parts()
        body = parts['word/document.xml']
        relations = set(re.findall(r'Id="([^"]+)"', parts['word/_rels/document.xml.rels']))
        self.assertLessEqual(set(re.findall(r'r:id="([^"]+)"', body)), relations)
        styles = set(re.findall(r'w:styleId="([^"]+)"', parts['word/styles.xml']))
        self.assertLessEqual(set(re.findall(r'<w:[pr]Style w:val="([^"]+)"', body)), styles)
        numbers = set(re.findall(r'<w:num w:numId="(\d+)"', parts['word/numbering.xml']))
        self.assertLessEqual(set(re.findall(r'<w:numId w:val="(\d+)"', body + parts['word/styles.xml'])), numbers)
        self.assertEqual(re.findall(r'<w:numId w:val="(1\d)"', body), ['11', '11', '12'])     # a new list starts at 1
        types = parts['[Content_Types].xml']
        for name in parts:
            if name.endswith('.xml') and name != '[Content_Types].xml':
                self.assertIn(f'PartName="/{name}"', types)

    def test_real_word_features_not_typed_signs(self):
        parts = sample().parts()
        body = parts['word/document.xml']
        self.assertNotIn('\u2022', body)
        self.assertIn('<w:tab/>', body)
        self.assertIn('<w:pageBreakBefore/>', body)
        self.assertIn('NUMPAGES', parts['word/footer1.xml'])
        self.assertIn('&lt; on time &amp; in order', body)

    def test_same_input_same_file(self):
        with tempfile.TemporaryDirectory() as temp:
            one, two = Path(temp) / 'a.docx', Path(temp) / 'b.docx'
            sample().save(one); sample().save(two)
            self.assertEqual(one.read_bytes(), two.read_bytes())
            self.assertIsNone(zipfile.ZipFile(one).testzip())

    def test_a_workbook_after_a_sitemap_is_still_plain(self):
        # a sitemap written in the same run changed the short XML names; the tabs of the workbook were then not found
        import xml.etree.ElementTree as ET
        import deep_docs
        import deep_social
        with tempfile.TemporaryDirectory() as temp:
            for name, make in (('kit-job-tracker.xlsx', lambda: deep_docs._tracker(temp, 'kit', {})),
                               ('posts-content-calendar.xlsx', lambda: deep_social.build(temp, {'name': 'Posts', 'short_name': 'posts'}))):
                ET.register_namespace('', 'http://www.sitemaps.org/schemas/sitemap/0.9')
                make()
                book = zipfile.ZipFile(Path(temp) / name).read('xl/workbook.xml').decode()
                self.assertIn('<sheet ', book)
                self.assertNotIn('ns0:', book)


if __name__ == '__main__':
    unittest.main()
