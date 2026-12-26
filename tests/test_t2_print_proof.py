"""T2-G: every page type prints well: text 8 pt, margin 10 mm, writing lines 6 mm, fonts inside, readable in grey."""
import test_cache  # a pack another test already built is only copied
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pdf_design
import pdf_print_check
import pdf_proof
import pdf_themes
import product_builder
from tools import sell_proof

KINDS = ('resume', 'planner', 'notion', 'dated_planner', 'habit_tracker', 'study_planner', 'recipe_book', 'teacher_planner', 'baby_tracker',
         'small_business_log', 'adhd_planner', 'event_planner', 'fitness_planner', 'kids_chore_reward', 'flashcards', 'wall_art', 'email_signature')


def texts(path):
    return [' '.join(item[4] for item in page[2]) for page in pdf_proof.pages(path)]


class EveryType:
    def test_every_type_prints_well(self):
        for number, kind in enumerate(self.KINDS, 1):
            with self.subTest(kind), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp) / test_cache.build_product(sell_proof.spec_for(kind), number, out_dir=temp)
                files = sorted(folder.glob('*.pdf'))
                self.assertTrue(files)
                for path in files:
                    self.assertEqual(pdf_proof.problems(path), [], path.name)
                    self.assertEqual(pdf_print_check.check(path), [], path.name)          # fonts inside, bookmarks, page numbers
                if kind == 'wall_art':                    # a picture for the wall has no writing lines on it
                    self.assertFalse(any('Notes' in page for page in texts(files[0])))
                if kind == 'kids_chore_reward':
                    evening = [page for page in texts(files[0]) if 'Evening Routine Cards' in page]
                    self.assertTrue(evening)
                    self.assertFalse(any('Wake up' in page for page in evening))


class Types(EveryType, unittest.TestCase):
    KINDS = KINDS[::2]          # the others: tests/test_y2_print_proof_2.py

    def test_the_tablet_planner(self):
        import builder_digital_planner
        self.assertTrue(builder_digital_planner)
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / test_cache.build_product(sell_proof.spec_for('digital_planner'), 1, out_dir=temp)
            for name in ('digital_planner.pdf', 'digital_planner_dark.pdf'):
                self.assertEqual(pdf_proof.problems(folder / name), [])


class Tool(unittest.TestCase):
    """The tool must see a bad page; a tool that never complains proves nothing."""

    def page(self, draw):
        pdf = pdf_design.Pdf('A4', footer='x', style='A')
        pdf.auto_notes = False
        pdf.new_page()
        draw(pdf)
        path = Path(tempfile.mkdtemp()) / 'x-A4.pdf'
        pdf.save(str(path), title='x')
        return ' '.join(pdf_proof.problems(path))

    def test_it_finds_each_flaw(self):
        self.assertIn('text of 6.0 pt', self.page(lambda p: p.text(60, 400, 'tiny', 6)))
        self.assertIn('margin', self.page(lambda p: p.text(12, 400, 'edge', 10)))
        self.assertIn('writing lines 12.0 pt', self.page(lambda p: [p.line(60, 400 - 12 * i, 400, 400 - 12 * i) for i in range(5)]))
        # raw drawing: the page writer itself already darkens pale text
        raw = '{} rg\nBT /F1 10 Tf 60.0 400.0 Td (raw) Tj ET\n0 g'
        self.assertIn('in grey', self.page(lambda p: p.pages[-1].extend(raw.format('0.9 0.9 0.9').splitlines())))
        self.assertIn('in grey', self.page(lambda p: [p.fill(50, 380, 200, 40, '#222222'), p.pages[-1].extend(raw.format('0.2 0.2 0.2').splitlines())]))
        self.assertEqual(self.page(lambda p: p.text(60, 400, 'fine', 10, color='#222222')), '')

    def test_pale_day_numbers_of_every_theme_can_be_read(self):
        pdf_themes.register_themes_in_pdf_design()
        for name, style in pdf_design.STYLES.items():
            rgb = tuple(int(style['faded'][i:i + 2], 16) / 255 for i in (1, 3, 5))
            self.assertGreaterEqual(pdf_proof._contrast(1, pdf_proof._grey(rgb)), 3, name)

    def test_a_wrapped_line_leaves_no_single_word_behind(self):
        for width in range(180, 420, 7):
            lines = pdf_design.wrap_counted('Filled example: Next step: Prepare my first weekly review; Notes: Set aside ten minutes after breakfast', 10.5, width)
            for line, after in zip(lines, lines[1:]):
                self.assertTrue(len(f'{line} {after.split()[0]}') > width / 5.25 or pdf_design.text_width(f'{line} {after.split()[0]}', 10.5) > width)


if __name__ == '__main__':
    unittest.main()
