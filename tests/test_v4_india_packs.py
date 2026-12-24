"""V4-C-3 and V4-C-4: every Indian workbook has its guides, a clean shop draft and the right files. No clock, no network."""
import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

import draft_writer
import india_packs

DAY = dt.date(2026, 12, 24)
NOW = dt.datetime(2026, 12, 24, 9, 0, tzinfo=dt.timezone.utc)
AGENT = {india_packs.SHOPS: 'Freelancer Trackers Agent', india_packs.HOMES: 'Budget Sheets Agent'}


class IndiaPacks(unittest.TestCase):
    def drafts(self):
        for spec in draft_writer.PROVEN:
            if spec.get('india'):
                yield spec['india'], spec, draft_writer.compose(spec, spec['angles'][0])

    def test_every_workbook_is_offered_once_and_its_words_fit_the_shop(self):
        import india_books
        keys = [key for key, _spec, _text in self.drafts()]
        self.assertEqual(sorted(keys), sorted(s['key'] for s in india_books.all_books()))
        for key, spec, _text in self.drafts():
            self.assertEqual(len(spec['tags']), 5, key)
            self.assertLessEqual(max(map(len, spec['tags'])), 19, key)
        names = [spec['job'] for spec in draft_writer.PROVEN]
        self.assertEqual(len(names), len(set(names)))

    def test_the_writer_finds_every_draft_and_it_passes_the_checks(self):
        import product_builder
        with tempfile.TemporaryDirectory() as temp, mock.patch.dict(os.environ, {'DB_KEY': 'fixture-key'}):
            db = os.path.join(temp, 'robot.db')
            for home, agent in AGENT.items():
                keys = [k for k, row in india_packs.all_packs().items() if row[0] == home]
                for key, idea in zip(keys, india_packs.topics(home)):
                    with self.subTest(key):
                        text, why = draft_writer.write_rules_draft(f'[{agent}] {idea}', db_path=db, products_dir=temp, now=NOW)
                        self.assertTrue(text, why)
                        spec, why = product_builder.fallback_spec(agent, text)
                        self.assertEqual(india_packs.key_of(spec or {}), key, why)

    def test_ideas_come_one_at_a_time(self):
        import niche_topics
        with tempfile.TemporaryDirectory() as temp, mock.patch.dict(os.environ, {'DB_KEY': 'fixture-key'}):
            db = os.path.join(temp, 'robot.db')
            first = india_packs.offer_next(db, NOW)
            self.assertEqual(len(first), 2)
            self.assertEqual(india_packs.offer_next(db, NOW), [])
            conn = niche_topics.connect(db)
            conn.execute("UPDATE niche_topics SET status = 'used'")
            conn.commit()
            conn.close()
            second = india_packs.offer_next(db, NOW)
            self.assertEqual(len(second), 2)
            self.assertFalse(set(first) & set(second))

    def test_an_ordinary_draft_is_left_alone(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertIsNone(india_packs.build(temp, {'short_name': 'x', 'sheets': [{'name': 'Customers'}, {'name': 'Orders'}]}))
            self.assertEqual(os.listdir(temp), [])

    @unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
    def test_guides_are_stored_and_show_the_present_text(self):
        import india_books
        import india_guide
        import india_kit
        known = json.loads((india_guide.STORE / 'guides.json').read_text())
        for spec in india_books.all_books():
            book = india_kit.Book(spec, DAY)
            india_kit.workbook(book)                      # fills the list of words
            self.assertEqual(known.get(book.key), india_guide.print_of(book), f'{book.key}: draw the guide again (python india_guide.py {book.key})')
            for languages, _paper, ending in india_guide.EDITIONS:
                data = (india_guide.STORE / f'{book.key}-{ending}.pdf').read_bytes()
                self.assertLess(len(data), 1_300_000)
                self.assertGreaterEqual(data.count(b'/Type /Page\n'), 6 * len(languages), (book.key, ending))

    @unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
    def test_the_files_of_a_pack(self):
        import depth_gate
        with tempfile.TemporaryDirectory() as temp:
            tabs = [{'name': n} for n in india_packs.PACKS['tailor'][5]]
            files, steps = india_packs.build(temp, {'short_name': 'tailor-shop', 'sheets': tabs}, DAY)
            self.assertEqual(sorted(files), sorted(os.listdir(temp)))
            self.assertEqual(sum(f.endswith('.pdf') for f in files), 2)
            import file_facts
            self.assertEqual(len(file_facts.workbook_guides(files)), 2)              # the pack is a workbook with a guide, not a printable
            self.assertIn('Hindi or Telugu', steps[1])
            (Path(temp) / 'build-format.json').write_text('{"format": "sheets"}')
            self.assertEqual(depth_gate.check(Path(temp)), (True, []))


if __name__ == '__main__':
    unittest.main()
