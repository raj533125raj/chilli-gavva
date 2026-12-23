"""T2-F: the workspace pack: 8 pages, 4 tables that belong together, 12 example rows, honest words."""
import copy
import csv
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import deep_notion
import doc_depth
import notion_systems
import pdf_print_check
import product_builder
import product_qa_deep
import truth_check
from tools import sell_proof


def spec(name, short, databases=(), pages=()):
    out = copy.deepcopy(sell_proof.spec_for('notion'))
    out.update(name=name, short_name=short, databases=list(databases), pages=list(pages))
    out['listing'].update(title=f'{name} Workspace', description='Pages and tables for one workspace. Import the files. Personal use only.')
    return out


SPECS = [sell_proof.spec_for('notion'),
         spec('Semester Planner', 'semester', [{'name': 'Reading List', 'columns': ['Title', 'Status', 'Pages'], 'rows': [['Book A', 'Open', '120'], ['Book B', 'Done', '80']]}],
              [{'title': 'Term Overview', 'markdown': 'How to use this template...'}]),
         spec('Content Plan for Creators', 'content'), spec('Home Base', 'homebase')]


class Workspace(unittest.TestCase):
    def test_the_example_rows_fit_together(self):
        self.assertEqual(notion_systems.problems(), [])
        self.assertIsNone(product_builder._risky_text(str(notion_systems.SYSTEMS)))

    def test_every_link_points_to_a_row_and_the_draft_stays(self):
        for item in SPECS:
            with self.subTest(item['name']):
                tables = deep_notion.tables_for(item)
                names = {t['name']: {row[0] for row in t['rows']} for t in tables}
                self.assertGreaterEqual(len(tables), 4)
                for table in tables:
                    self.assertGreaterEqual(len(names[table['name']]), 12)
                    self.assertTrue(all(len(row) == len(table['columns']) for row in table['rows']))
                    for index, (_name, _kind, _options, linked) in enumerate(table['columns']):
                        if linked:
                            self.assertLessEqual({row[index] for row in table['rows']}, names[linked])
                    self.assertTrue(any(c[3] for c in table['columns']) or any(c[3] == table['name'] for t in tables for c in t['columns']))
                for draft in item['databases']:
                    table = next(t for t in tables if t['name'] == draft['name'])
                    self.assertEqual([c[0] for c in table['columns']][:len(draft['columns'])], draft['columns'])
                    self.assertEqual([row[0] for row in table['rows']][:len(draft['rows'])], [row[0] for row in draft['rows']])
                titles = [title for title, _md in deep_notion.pages_for(item, tables)]
                self.assertGreaterEqual(len(titles), 8)
                for page in item['pages']:
                    self.assertIn(page['title'], titles)

    def test_the_real_pack_is_ready_and_honest(self):
        for number, item in enumerate(SPECS, 1):
            with self.subTest(item['name']), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp) / product_builder.build_product(copy.deepcopy(item), number, out_dir=temp)
                self.assertEqual(truth_check.check(str(folder))['problems'], [])
                self.assertEqual(product_qa_deep.check_folder(folder)['problems'], [])
                self.assertEqual(doc_depth.problems(folder, 'notion'), [])
                for path in folder.glob('*.pdf'):
                    self.assertEqual(pdf_print_check.check(path), [])
                with zipfile.ZipFile(next(folder.glob('*-workspace-import.zip'))) as pack:
                    files = {n: pack.read(n).decode('utf-8') for n in pack.namelist()}
                for name, text in files.items():
                    if name.endswith('.md'):
                        self.assertGreaterEqual(len(text), 700, name)
                        self.assertNotIn('**', text)
                        self.assertNotIn('...', text)
                    else:
                        rows = list(csv.reader(io.StringIO(text)))
                        self.assertGreaterEqual(len(rows), 13)
                        page = files[f'table-{name[:-4]}.md']
                        for column in rows[0]:
                            self.assertIn(f'| {column} |', page)
                        self.assertIn('## Views to create', page)
                self.assertIn('imported from files', (folder / 'HOW_TO_IMPORT.md').read_text())

    def test_same_draft_same_files(self):
        made = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as temp:
                deep_notion.build_notion(temp, SPECS[1])
                made.append({p.name: p.read_bytes() for p in Path(temp).glob('*.pdf')})
        self.assertEqual(made[0], made[1])


if __name__ == '__main__':
    unittest.main()
