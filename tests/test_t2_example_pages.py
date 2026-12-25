"""T2-H: the preview pages: a filled example first, three different pages, never an empty one."""
import test_cache  # a pack another test already built is only copied
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import example_pages
import pdf_design
import pdf_proof
import product_builder
from tools import sell_proof


class Pages(unittest.TestCase):
    def test_packs_with_an_example_show_it_first(self):
        for number, kind in enumerate(('resume', 'planner', 'notion', 'habit_tracker', 'study_planner', 'recipe_book'), 1):
            with self.subTest(kind), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp) / test_cache.build_product(sell_proof.spec_for(kind), number, out_dir=temp)
                best = example_pages.example_pages(folder)
                self.assertEqual(len(best), 3)
                self.assertEqual([row['example'] for row in best], [True, False, False])
                self.assertEqual(len({row['page'] for row in best}), 3)
                pages = pdf_proof.pages(folder / best[0]['file'])
                shown = ' '.join(t[4] for t in pages[best[0]['page'] - 1][2])
                self.assertIn('EXAMPLE', shown)
                self.assertGreater(len(shown.split()), 60)
                self.assertNotIn('Contents', [row['title'] for row in best])
                self.assertNotIn('ink-saving', best[0]['file'])

    def test_other_packs_show_their_fullest_pages(self):
        for number, kind in enumerate(('dated_planner', 'wall_art', 'event_planner'), 1):
            with self.subTest(kind), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp) / test_cache.build_product(sell_proof.spec_for(kind), number, out_dir=temp)
                best = example_pages.example_pages(folder)
                self.assertEqual(len(best), 3)
                self.assertGreater(best[0]['filled'], .2)

    def test_an_empty_page_is_never_first_and_no_pdf_means_none(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(example_pages.example_pages(temp), [])
            pdf = pdf_design.Pdf('A4', footer='x', style='A')
            pdf.auto_notes = False
            for name in ('Cover', 'Empty page', 'Useful page', 'Lines', 'Contents'):
                pdf.new_page()
                pdf.text(60, 760, name, 20, True)
                if name == 'Useful page':
                    for i in range(20):
                        pdf.text(60, 700 - 30 * i, f'Question {i}: what is the next step?', 10)
                        pdf.line(60, 690 - 30 * i, 500, 690 - 30 * i)
            pdf.save(str(Path(temp) / 'x-A4.pdf'), title='x')
            best = example_pages.example_pages(temp)
            self.assertEqual((best[0]['title'], best[0]['page']), ('Useful page', 3))
            self.assertNotIn('Contents', [row['title'] for row in best])


if __name__ == '__main__':
    unittest.main()
