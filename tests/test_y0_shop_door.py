"""Found by the lead on 25 December on two pages that went live that morning (pack 250 and pack 8), and by sending all 198 recipes through
the real way into the shop: a page number hid behind a special hyphen, a name lost its first half, old thin packs were never measured, the
page repeated itself three times, and "phone numbers" became "phone a spreadsheet (.xlsx) file"."""
import html
import re
import shutil
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import claim_check
import draft_writer
import file_facts
import guardrails
import gumroad_autolist as auto
import keyword_bank
import listing_builder
import listing_description
import listing_truth
import live_rebuild
import mockups
import planner_2027_shop
import product_builder as pb
import product_pipeline as pipeline
import stage_gate
import tg_sell
import title_safety
import title_truth
import upload_pack

HYPHEN = '\u2011'
SHEET = {'files': ['a.xlsx'], 'buyer_files': ['a.xlsx'], 'formats': ['xlsx'], 'sheets': {'a.xlsx': ['Income Log', 'Bills']}, 'sheet_count': 2}
PDF = {'files': ['a-A4.pdf'], 'buyer_files': ['a-A4.pdf'], 'formats': ['pdf'], 'pages': {'a-A4.pdf': 4}, 'sheets': {}}


class Marks(unittest.TestCase):
    def test_special_hyphens_and_spaces_are_ordinary_ones(self):
        self.assertEqual(title_safety.plain_marks(f'30{HYPHEN}page\u00a0PDF\u200b'), '30-page PDF')
        self.assertEqual(title_safety.plain_marks({'name': [f'ATS{HYPHEN}Friendly'], 'n': 3}), {'name': ['ATS-Friendly'], 'n': 3})
        hindi = '\u0915\u094d\u200d\u0937'                       # the joiner belongs to the letter
        self.assertEqual(title_safety.plain_marks(hindi), hindi)

    def test_a_false_page_number_cannot_hide(self):
        kept, removed = claim_check.check(f'This 30{HYPHEN}page PDF is simple. It has room for notes.', PDF)
        self.assertEqual(kept, 'It has room for notes.')
        self.assertIn('30-page', removed[0][0])
        text = f'<p>This 30{HYPHEN}page PDF is simple.</p>'
        self.assertTrue([r for r in listing_truth.check('Routine Planner for Parents', text, PDF) if 'count not in files' in r])

    def test_an_answer_of_the_ai_is_read_in_ordinary_marks(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / 'README.md').write_text(f'# ATS{HYPHEN}Friendly Resume Toolkit\n')
            self.assertEqual(title_truth.product_name(temp), 'ATS-Friendly Resume Toolkit')

    def test_a_title_never_loses_the_first_half_of_a_word(self):
        facts = {'product_name': 'ATS-Friendly Resume Toolkit', 'buyer': 'Job Seekers', 'files': ['resume.docx'], 'buyer_files': ['resume.docx'],
                 'formats': ['docx']}
        self.assertEqual(listing_truth.half_words('Friendly Resume Template for Job Seekers', facts), ['title lost half of a word: ATS-Friendly'])
        for title in ('ATS-Friendly Resume Template', 'ATS Friendly Resume Template', 'Resume Template for Job Seekers'):
            self.assertEqual(listing_truth.half_words(title, facts), [], title)


class Words(unittest.TestCase):
    def test_words_of_our_own_notes_never_reach_a_buyer(self):
        for line in ('The planner provides a specific, practical layout for targeted buyers with concrete components and zero prohibited claims.',
                     '(Includes modular section structure.)', 'Verified contents: Instructions sheet; Job Applications sheet.',
                     'It uses standard headings, ensuring it passes through applicant tracking systems without issue.',
                     'The layout passes ATS checks.', 'The package includes a cover letter, a follow-up email and a quick customization guide.'):
            self.assertEqual(claim_check.check(line, PDF)[0], '', line)
        for line in ('Applicant tracking systems read plain headings best.', 'Write who your buyers are.', 'The parts of the week stand side by side.'):
            self.assertEqual(claim_check.check(line, PDF)[0], line)

    def test_numbers_is_an_app_only_beside_other_apps(self):
        for text in ('Important phone numbers, school timetables and a sheet for the babysitter are easy to find.',
                     'Numbers count up on their own, late invoices stand at the top.', 'The parcel numbers are lost.'):
            self.assertTrue(upload_pack._clean_description(text).startswith(text), text)
        for text in ('Works in Excel, Numbers and LibreOffice.', 'Open in Excel or Numbers.', 'Open it in Apple Numbers.'):
            self.assertNotIn('Numbers', upload_pack._clean_description(text), text)
        self.assertTrue(upload_pack._clean_description('Delivered as XLSX (opens in Google Sheets and Excel); personal use only.')
                        .startswith('Delivered as XLSX (opens in Excel);'))

    def test_no_recipe_text_is_damaged_on_its_way_to_the_page(self):
        for spec in planner_2027_shop.specs(draft_writer):
            text = draft_writer.compose(spec, spec['angles'][0]).split('LISTING DESCRIPTION: ', 1)[1].split('\nSEARCH TAGS', 1)[0]
            self.assertNotIn('a spreadsheet (.xlsx) file', upload_pack._clean_description(text).replace('opens in a spreadsheet', ''), spec['job'])

    def test_names_of_files_and_tabs_stay_whole(self):
        text = 'It has tabs for Income Log and Bills. - freelancers-irregular-income-budget-guide-A4.pdf: PDF'
        self.assertEqual(title_safety.sanitize_claim_text(text), text)
        self.assertNotIn('extra income', title_safety.sanitize_claim_text('A way to extra income.').lower())
        comma = 'People who want a simple page to fill in, not another app'
        self.assertEqual(title_safety.sanitize_claim_text(comma), comma)

    def test_a_page_called_exams_i_apply_for_is_no_broken_sentence(self):
        import listing_lint
        self.assertEqual(listing_lint.garble_issues('Try Exams I apply for, then replace the example.'), [])
        self.assertTrue(listing_lint.garble_issues('Works in , and more.'))

    def test_cost_is_a_topic_and_a_price_is_not(self):
        for title in ('Pickle and Home Food Seller Order and Batch Cost Spreadsheet', 'Recipe Cost Calculator', 'Wedding Costs Planner'):
            self.assertFalse(keyword_bank.contains_brand_or_money(title), title)
        for title in ('Planner at Low Cost', 'Sale Planner', 'Planner for 5 dollars', 'Planner at a Good Price'):
            self.assertTrue(keyword_bank.contains_brand_or_money(title), title)


class Story(unittest.TestCase):
    TEXT = ('Uneven months make it hard to plan. This spreadsheet is made specifically for freelancers whose income changes every month, so everything '
            'stays together in one place instead of a blank free template. Inside you get: Income Log; Bills; an example tab. Every part is editable, '
            'so you can rename anything to match your own words. Files included: plain text; Markdown; spreadsheet (.xlsx). How to use: Make a copy of '
            'the files. Read the Instructions page first. Personal use only; do not resell or share the files. Files included: plain text; Markdown; '
            'spreadsheet (.xlsx). How to use: Make a copy of the files. Uneven months make it hard to plan.\n\nWhat you get:\n- a.xlsx\n\nLicense:\n'
            'Personal use only.')

    def test_every_sentence_once_and_nothing_the_sections_say_anyway(self):
        told = listing_description.story(self.TEXT, SHEET)
        self.assertEqual(told['who'], 'freelancers whose income changes every month')
        self.assertEqual(told['points'], ['Income Log', 'Bills', 'An example tab'])
        self.assertEqual(told['text'], 'Uneven months make it hard to plan. Every part is editable, so you can rename anything to match your own words.')
        self.assertEqual(told['steps'], [])

    def test_a_printed_page_is_not_called_editable_and_own_steps_are_kept(self):
        told = listing_description.story(self.TEXT + '\n\nHow to use: Print one month at a time.', PDF)
        self.assertNotIn('editable', told['text'])
        self.assertEqual(told['steps'], ['Print one month at a time.'])


def fake_pack(folder, kind, sample=0, members=()):
    return types.SimpleNamespace(aid=int(folder.name.split('-')[0]), pack=folder, zip_path=folder / 'product.zip', kind=kind, name='Routine Planner',
                                 description='', sample_parent=sample, bundle_members=members)


@unittest.skipUnless(mockups.available(), 'Pillow required')
class Door(unittest.TestCase):
    DRAFT = ('PRODUCT NAME: New Parent Daily Routine Planner\nBUYER: New parents.\nFORMAT: planner\nWHAT\'S INSIDE:\n- Page 1 Today (Sections: Top 3, '
             'Feeding, Sleep, Notes)\n- Page 2 Daily Plan (Sections: Morning, Afternoon, Evening)\nLISTING TITLE: New Parent Daily Routine Planner\n'
             'LISTING DESCRIPTION: New parents need simple daily plans. This planner is made specifically for new parents, instead of a blank page. '
             'Personal use only.\nSEARCH TAGS: routine planner, new parents, daily planner\n')

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'products'
        self.root.mkdir()
        self.db = str(Path(temp.name) / 'robot.db')
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(250,'public_draft','Draft: [ADHD Planners Agent] New Parent "
                         "Daily Routine Planner',?,'approved')", (self.DRAFT,))
        pipeline.connect(self.db).close()
        allowed = mock.patch.object(pipeline, '_allowed', return_value=True)
        allowed.start()
        self.addCleanup(allowed.stop)

    def thin(self):
        """A finished pack as the first builder made it: two pages in two sizes."""
        import pdf_design
        spec, why = pb.fallback_spec('ADHD Planners Agent', self.DRAFT)
        self.assertIsNotNone(spec, why)
        name = pb.build_product(spec, 250, str(self.root))
        folder = self.root / name
        pages = [{'title': 'Today', 'subtitle': 'One day', 'sections': [{'heading': 'Top 3', 'type': 'lines', 'count': 3}]},
                 {'title': 'Daily Plan', 'subtitle': 'One day', 'sections': [{'heading': 'Notes', 'type': 'notes', 'count': 5}]}]
        for path in folder.glob('*.pdf'):
            size = 'Letter' if path.stem.endswith('Letter') else 'A4'
            if 'ink-saving' in path.name:
                path.unlink()
            else:
                pdf_design.build_planner_pdf(str(path), dict(spec, pages=pages, daily_page=False), size)
        import doc_depth
        many, few = re.search(r'page count: (\d+)', (folder / 'listing.md').read_text())[1], doc_depth.measure(folder)['pages']
        for path in folder.glob('*.md'):
            text = '\n'.join(line for line in path.read_text().splitlines() if 'ink-saving' not in line)
            path.write_text(re.sub(rf'\b{many}\b', str(few), text))
        pack = pipeline.prepare_upload(name, str(self.root))
        pb._record(self.db, 250, 'built', name)
        with pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries(approval_id,status,folder) VALUES(250,'ready',?)", (name,))
        return folder, pack

    def test_a_thin_pack_waits_at_the_door_and_is_made_again_at_todays_depth(self):
        folder, pack = self.thin()
        (pack / listing_builder.PROFILE).write_text('{"price_cents": 1234, "currency": "usd"}')
        ok, why = stage_gate.deep_pack(pack, 'planner')
        self.assertFalse(ok)
        self.assertIn('different useful pages', why[0])
        with mock.patch('listing_truth.gate', return_value=[]):
            self.assertEqual(auto.truth_hold(fake_pack(pack, 'planner'), [], self.db), why)
            self.assertEqual(auto.truth_hold(fake_pack(pack, 'planner', sample=7), [], self.db), [])
        self.assertEqual(live_rebuild.refresh_shelf(self.db, self.root), [])          # the sample cleared the note: nothing is held
        with mock.patch('listing_truth.gate', return_value=[]):
            auto.truth_hold(fake_pack(pack, 'planner'), [], self.db)
        self.assertEqual([r['state'] for r in live_rebuild.refresh_shelf(self.db, self.root)], ['renewed'])
        self.assertEqual([p.name for p in (self.root / 'upload').iterdir()], [folder.name])          # same number, same folder, once
        self.assertEqual(stage_gate.deep_pack(pack, 'planner'), (True, []))
        self.assertIn('1234', (pack / listing_builder.PROFILE).read_text())                       # the owner's price stays
        with pipeline.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT status FROM product_deliveries WHERE approval_id=250').fetchone()[0], 'prepared')
        self.assertIsNone(auto.get('truth_hold_250', None, self.db))
        self.assertEqual(live_rebuild.refresh_shelf(self.db, self.root), [])
        self.assertEqual(live_rebuild.evening_line(self.db), '')                                  # nobody has to upload anything

    def test_a_thin_live_planner_nobody_bought_gets_new_files_beside_the_old_ones(self):
        import file_upgrade
        folder, pack = self.thin()
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(250,1,'2026-12-25','listed','p250','https://example.gumroad.com/l/pack-250','planner','x')")
        before = (pack / 'product.zip').read_bytes()
        self.assertEqual([(r['id'], r['state'], r['reason']) for r in live_rebuild.run_daily(self.db, self.root)], [(250, 'ready', '')])
        waiting = live_rebuild.staged(250, self.root)
        self.assertEqual((pack / 'product.zip').read_bytes(), before)                             # buyers' file: only the upload step changes it
        self.assertEqual(stage_gate.deep_pack(waiting, 'planner'), (True, []))
        self.assertTrue(live_rebuild.documents_waiting(250, self.db))
        self.assertEqual(file_upgrade.problems(waiting, None), [])
        self.assertEqual(live_rebuild.run_daily(self.db, self.root), [])                          # once
        with mock.patch.object(live_rebuild, '_has_buyers', return_value=True):                    # a buyer came meanwhile: compared page by page
            self.assertFalse(live_rebuild.documents_waiting(250, self.db))

    def test_the_shop_page_of_a_planner_reads_like_a_page(self):
        folder, pack = self.thin()
        (pack / listing_builder.PROFILE).write_text('{"price_cents": 500, "currency": "usd"}')
        made = listing_builder.build(pack, self.db, self.root)
        text = html.unescape(re.sub('<[^>]+>', '\n', made.description))
        self.assertNotIn('editable', text)
        self.assertNotIn('blank free template', text)
        self.assertEqual(len(re.findall(r'(?i)what you get\b', text)), 2)              # the heading and the FAQ line about it
        sentences = [s for s in re.split(r'(?<=[.!?])\s+', text.split('WHAT YOU GET')[0]) if len(s) > 25]
        self.assertEqual(len(sentences), len(set(sentences)))

    def test_every_kind_the_door_measures_is_deep_when_todays_builder_makes_it(self):
        for number, kind in enumerate(sorted(stage_gate.DEEP_DOCUMENTS), 600):
            name = kind.replace('_', ' ').title()
            text = (f'NAME: {name} for Busy Parents\nBUYER: busy parents\nFORMAT: {kind}\nDESCRIPTION: A simple {name.lower()} for busy parents who want '
                    f'one calm place for the week.\nTAGS: {name.lower()}, parents, printable')
            spec, why = pb.fallback_spec(pb.niche_for_draft(f'Draft: {name} for Busy Parents', text), text)
            pack = pipeline.prepare_upload(pb.build_product(spec, number, str(self.root)), str(self.root))
            self.assertEqual(stage_gate.deep_pack(pack, kind), (True, []), kind)


class YearPlanners(unittest.TestCase):
    """Only one of 57 year planners could ever be live: their names differ in one word and the shop door took each one for a copy."""

    def test_every_planner_has_a_name_that_no_other_one_blocks(self):
        shop = planner_2027_shop
        titles = {edition: shop.shop_title(edition) for edition in shop.ALL}
        for edition, title in titles.items():
            self.assertLessEqual(len(title), listing_truth.TITLE_MAX, title)
            self.assertEqual(title_safety.title_issues(title) + listing_truth.title_shape(title), [], title)
            pages = ' '.join(f'{group} {name}' for group, name in shop.own_pages(edition)).lower()
            said = [w for w in re.findall(r'[a-z]+', title.split(' with ', 1)[1].lower()) if w not in ('and', 'pages', 'sheet')]
            self.assertEqual([w for w in said if w.rstrip('s') not in pages], [], title)          # it names pages this planner really has
        names = list(titles.values())
        close = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]
                 if max(listing_truth.title_overlap(a, b), listing_truth.strict_overlap(a, b)) >= 0.8]
        self.assertEqual(close, [])

    def test_the_name_is_only_for_the_real_planner(self):
        shop = planner_2027_shop
        facts = {'product_name': shop.title('teacher'), 'pages': {'a-A4.pdf': shop.page_count('teacher')}, 'buyer_files': ['a-A4.pdf'],
                 'files': ['a-A4.pdf'], 'formats': ['pdf'], 'sheets': {}}
        self.assertEqual(shop.written(facts), {'title': '2027 Teacher Daily Planner with Class Lists and Seating Plans'})
        self.assertEqual(shop.written(dict(facts, pages={'a-A4.pdf': 16})), {})
        self.assertEqual(shop.written(dict(facts, product_name='Teachers 2027 Monthly Lesson Planner')), {})
        self.assertEqual(listing_truth.true_title(dict(facts, written=shop.written(facts))), shop.shop_title('teacher'))


class Names(unittest.TestCase):
    def test_the_core_of_a_name_asks_for_nothing_impossible(self):
        for name, core in (('Freelancers Irregular Income Budget Spreadsheet', 'Budget'), ('Makers Inventory And Order Tracker Spreadsheet', 'Order Tracker')):
            with tempfile.TemporaryDirectory() as temp:
                (Path(temp) / 'README.md').write_text(f'# {name}\n')
                self.assertEqual(title_truth.core_nouns(temp), [core])

    def test_search_words_of_a_recipe_reach_the_shop(self):
        facts = dict(SHEET, product_name='Kirana Shop Stock And Udhaar Spreadsheet', buyer='Shop Owners')
        tags = file_facts.honest_tags(facts)
        self.assertEqual(tags[:3], ['kirana shop', 'udhaar khata', 'stock register'])
        self.assertTrue(file_facts.tag_backed('udhaar khata', facts))
        self.assertFalse(file_facts.tag_backed('udhaar khata', dict(facts, product_name='Family Budget Spreadsheet')))

    def test_our_own_planner_numbers_are_no_invented_claims(self):
        sentence = next(s for s in re.split(r'(?<=[.!?])\s+', planner_2027_shop.description('student')) if 'extra pages' in s)
        pages = planner_2027_shop.page_count('student')
        facts = {'product_name': planner_2027_shop.title('student'), 'files': ['p-A4.pdf'], 'buyer_files': ['p-A4.pdf'], 'formats': ['pdf'],
                 'pages': {'p-A4.pdf': pages}, 'sheets': {}}
        self.assertEqual(claim_check.check(sentence, facts)[0], sentence)
        self.assertEqual(claim_check.check(sentence, dict(facts, pages={'p-A4.pdf': 12}))[0], '')
        self.assertEqual(claim_check.check(sentence.replace('extra pages', 'more pages'), facts)[0], '')


class Sell(unittest.TestCase):
    def test_a_pack_that_is_live_gives_one_short_answer(self):
        import tg_listed
        with tempfile.TemporaryDirectory() as temp:
            db = str(Path(temp) / 'robot.db')
            with guardrails.connect(db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(12,'public_draft','Meal Planner','{}','approved')")
            self.assertTrue(tg_listed.set_listed(12, 'https://example.gumroad.com/l/pack-12', db)['ok'])
            sent = []
            pack = Path(temp) / 'upload' / '12-meal'
            pack.mkdir(parents=True)
            with mock.patch.object(tg_sell, 'find_pack', return_value=pack):
                answer = tg_sell.handle_sell(12, {'db_path': db, 'send_text': sent.append, 'send_document': sent.append})
            self.assertEqual(sent, [])
            self.assertIn('https://example.gumroad.com/l/pack-12', answer['text'])
            self.assertIn('live', answer['text'])


if __name__ == '__main__':
    unittest.main()
