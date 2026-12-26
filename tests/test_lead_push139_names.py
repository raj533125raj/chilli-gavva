"""Lead push139: what a buyer reads. The new files (T1 workbooks, T2 documents) and the shop texts (S1) meet here:
every product says its own good name, the seven hand-written packs get their hand-written pages, search words fit the
shop's limit, and one page the shop refuses no longer stops all the others."""
import contextlib
import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
os.environ.setdefault('CHILLI_TEST', '1')

import claim_check  # noqa: E402
import file_facts  # noqa: E402
import gumroad_api  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import guardrails  # noqa: E402
import listing_audit  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import listing_truth  # noqa: E402
import live_doc_packs  # noqa: E402
import live_rebuild  # noqa: E402
import p2_live25  # noqa: E402
import title_options  # noqa: E402

NOW = dt.datetime(2026, 12, 24, 7, tzinfo=dt.timezone.utc)


def book(stem, name, buyer='', tabs=('Start Here', 'Dashboard', 'Log'), extra=()):
    """The facts of one of T1's workbook packs: the workbook, its guide in two sizes and its CSV copies."""
    files = [f'{stem}-guide-A4.pdf', f'{stem}-guide-Letter.pdf', f'{stem}.xlsx', f'{stem}-csv-tabs.zip', 'START-HERE.txt', *extra]
    return dict(files=files, buyer_files=files, formats=['xlsx', 'txt', 'zip', 'pdf'], extra_formats=['pdf', 'zip'], product_name=name,
                buyer=buyer, sheets={f'{stem}.xlsx': list(tabs)}, sheet_count=len(tabs), pages={f'{stem}-guide-A4.pdf': 9},
                pdf_sizes=['A4', 'Letter'], paper={}, headings={}, nested={}, topic=stem.replace('-', ' '), folders=[])


class OwnNames(unittest.TestCase):
    def test_the_help_files_of_a_pack_are_no_products(self):
        names = ['a.xlsx', 'a-guide-A4.pdf', 'a-csv-tabs.zip', 'b-resume.docx', 'b-guide-Letter.pdf', 'b-layouts.zip',
                 'c-workspace-import.zip', 'c-import-guide-A4.pdf', 'd-A4.pdf', 'd-cover-A4.pdf', 'e-guide-A4.pdf', 'b-cover-letter.docx']
        self.assertEqual([n for n in names if not file_facts.companion(n, names)],
                         ['a.xlsx', 'b-resume.docx', 'c-workspace-import.zip', 'd-A4.pdf', 'e-guide-A4.pdf', 'b-cover-letter.docx'])
        for name in ('focus-planner-A4.pdf', 'focus-planner-ink-saving-Letter.pdf'):
            self.assertEqual(file_facts._base_stem(name), 'focus-planner')

    def test_a_file_name_that_was_cut_short_never_becomes_the_name(self):
        for stem, name, buyer, title in (
                ('subscription-cost-monitor-for-busy', 'Subscription Cost Monitor for Busy Parents', 'Busy Parents',
                 'Subscription Cost Monitor Spreadsheet for Busy Parents'),
                ('online-sellers-craft-fair-stock', 'Online Sellers Craft Fair Stock Checklist Tracker Spreadsheet', 'Online Sellers',
                 'Craft Fair Stock Checklist Tracker Spreadsheet for Online Sellers'),
                ('bakers-cake-order-and-pickup-schedule', 'Bakers Cake Order And Pickup Schedule Spreadsheet', 'Bakers',
                 'Cake Order and Pickup Schedule Spreadsheet for Bakers'),
                ('event-planner-budget-tracker-for-event', 'Event Planner Budget Tracker for Event Planners', 'Event Planners',
                 'Event Planner Budget Tracker Spreadsheet'),
                ('biz_sheets', 'Small Business Order and Profit Workbook', '', 'Small Business Order and Profit Workbook'),
                ('debt_payoff', 'Debt Snowball and Avalanche Payoff Tracker', '', 'Debt Snowball and Avalanche Payoff Tracker Spreadsheet')):
            facts = book(stem, name, buyer, ('Start Here', 'Dashboard', 'Orders', 'Debts'))
            self.assertEqual(listing_truth.true_title(facts), title)
            text = file_facts.description(facts)
            self.assertNotIn('for busy spreadsheet', text)
            self.assertNotIn('biz sheets', text)
            self.assertEqual(listing_truth.title_shape(title), [])

    def test_a_sentence_says_who_it_is_for_once(self):
        lines = file_facts.intro(book('freelancers-payment-set-aside-tracker', 'Freelancers Payment Set-Aside Tracker Spreadsheet', 'Freelancers'))
        self.assertTrue(lines[0].startswith('A payment set-aside tracker spreadsheet with 3 tabs'), lines[0])
        self.assertEqual(lines[1], 'For freelancers who want a ready payment set-aside tracker.')
        self.assertEqual(file_facts._ready('alphabet flashcards'), 'ready alphabet flashcards')

    def test_the_name_of_an_app_is_never_in_a_workspace_title(self):
        """The word "Notion" in a pack's own name reached the second title: the shop gate then parked the finished pack."""
        for own, title in (('Students Semester And Assignment Notion Template', 'Semester and Assignment Workspace Template for Students'),
                           ('Freelancers Client Tracker Notion Template', 'Client Tracker Workspace Template for Freelancers')):
            buyer, stem = own.split()[0], '-'.join(own.lower().split()[:-1])
            files = [f'{stem}-workspace-import.zip', f'{stem}-import-guide-A4.pdf', f'{stem}-import-guide-Letter.pdf', 'START-HERE.txt']
            facts = dict(book(stem, own, buyer), files=files, buyer_files=files, formats=['zip', 'pdf', 'txt'], extra_formats=['pdf'],
                         sheets={}, sheet_count=0, measured={'workspace_pages': 6})
            with self.subTest(own):
                self.assertEqual(listing_truth.true_title(facts), title)
                self.assertFalse([t for t in listing_truth.candidates(facts) if 'notion' in t.lower()])

    def test_every_recipe_has_a_name_for_every_group(self):
        """Nine of ninety recipe names had no title at all ("Irregular Income Budget", "52-Week Savings Challenge", "Bookkeeping",
        "Makers ..."): such a pack was built and then never listed. Who it is for stands at the end, once."""
        import draft_writer
        import proven_specs_p1
        specs = {(s['kind'], s['job']): s for s in list(draft_writer.PROVEN) + proven_specs_p1._all_specs(draft_writer)}
        self.assertGreater(len(specs), 40)
        for spec in specs.values():
            for angle in spec['angles']:
                name = draft_writer.compose(spec, angle).splitlines()[0].split(': ', 1)[1]
                stem = '-'.join(w for w in name.lower().replace(',', '').split() if w not in ('spreadsheet', 'template', 'planner'))
                tabs = [m.group(1) for m in (re.match(r'Tab \d+ (.+?) \(', part) for part in spec['inside']) if m]
                facts = book(stem, name, file_facts.buyer_words(name), tabs=['Start Here', 'Dashboard', *tabs])
                if spec['kind'] in ('planner', 'dated_planner'):
                    files = [f'{stem}-A4.pdf', f'{stem}-Letter.pdf', 'START-HERE.txt']
                    facts.update(files=files, buyer_files=files, formats=['pdf', 'txt'], extra_formats=[], sheets={}, sheet_count=0, pages={files[0]: 30})
                elif spec['kind'] == 'notion':
                    files = [f'{stem}-workspace-import.zip', f'{stem}-import-guide-A4.pdf', 'START-HERE.txt']
                    facts.update(files=files, buyer_files=files, formats=['zip', 'pdf'], extra_formats=['pdf'], sheets={}, sheet_count=0, measured={'workspace_pages': 6})
                elif spec['kind'] == 'offline_app':     # V1: the page itself and its install guide, as in a real finished pack
                    files = [f'{stem}-install-guide-A4.pdf', f'{stem}-install-guide-Letter.pdf', f'{stem}.html', 'START-HERE.txt']
                    facts.update(files=files, buyer_files=files, formats=['html', 'txt', 'pdf'], extra_formats=['pdf'], sheets={}, sheet_count=0,
                                 pages={files[0]: 8, files[1]: 8})
                elif spec['kind'] == 'resume':
                    continue
                with self.subTest(name):
                    title = listing_truth.true_title(facts)
                    self.assertTrue(title, listing_truth.candidates(facts))
                    self.assertEqual(listing_truth.front_group(title)[0], '')
                    self.assertLessEqual(title.lower().count(angle[0].lower()), 1)

    def test_the_free_sample_of_a_long_name_fits_the_shop(self):
        import free_sample
        for paid in ('Payment Set-Aside Tracker Spreadsheet for Independent Contractors', 'Resume, Cover Letter and Job Tracker Templates for Job Seekers', 'Habit Log'):
            title = free_sample.sample_title(paid)
            self.assertLessEqual(len(title), listing_truth.TITLE_MAX)
            self.assertRegex(title, r'^Free sample: \S.*[a-z] - Preview PDF$')
            self.assertNotRegex(title, r'(?i)\b(?:for|and|with) - Preview PDF$')

    def test_who_it_is_for_is_read_from_the_front_of_a_name(self):
        for name, group, title in (
                ('Used Car Buyers Vehicle Binder Planner', 'Used Car Buyers', 'Vehicle Binder Planner for Used Car Buyers'),
                ('Wedding Planners Wedding Budget Planner Spreadsheet', 'Wedding Planners', 'Wedding Budget Planner Spreadsheet'),
                ('Raised Bed Gardeners Raised Bed Garden Planner', 'Raised Bed Gardeners', 'Raised Bed Garden Planner for Gardeners'),
                ('Gig Workers Irregular Pay Budget Spreadsheet', 'Gig Workers', 'Irregular Pay Budget Spreadsheet for Gig Workers'),
                ('Pet Care Log for Pet Owners', 'Pet Owners', 'Pet Care Log for Pet Owners'),
                ('52-Week Savings Challenge Spreadsheet', '', '52-Week Savings Challenge Spreadsheet')):
            with self.subTest(name):
                self.assertEqual(file_facts.buyer_words(name), group)
                self.assertEqual(listing_truth.natural_title(name), title)
        self.assertEqual([file_facts._a(w) for w in ('used', 'unit', 'uninsured', 'hourly', 'income', '8-week', '52-week', 'user', 'one-page', 'habit')],
                         ['a', 'a', 'an', 'an', 'an', 'an', 'a', 'a', 'a', 'a'])

    def test_a_name_the_files_do_not_back_is_not_used(self):
        facts = book('debt-snowball-tracker', 'Debt Payoff Tracker for Adults', 'Adults')      # the old live file of pack 12
        self.assertEqual(file_facts.thing_name(facts), 'debt snowball tracker')
        kit = dict(book('x', 'Social Media Optimizer Toolkit'), buyer_files=['s-job-tracker.xlsx', 's-cover-letter.docx', 's-resume.docx'])
        self.assertEqual(file_facts.thing_name(kit), 'resume, cover letter and job tracker')   # the old files of pack 57

    def test_a_workspace_and_a_resume_kit_say_their_counted_numbers(self):
        space = dict(book('client-crm', 'Client CRM'), formats=['zip', 'txt', 'pdf'], sheets={}, buyer_files=[
            'client-crm-import-guide-A4.pdf', 'client-crm-workspace-import.zip'], measured={'workspace_pages': 8, 'tables': 4})
        self.assertTrue(file_facts.opening(space).startswith('A client CRM workspace template with 8 pages and 4 linked tables'))
        self.assertEqual(claim_check.claims(file_facts.opening(space), space, {}), [])
        kit = {'measured': {'resume_layouts': 5, 'resume_examples': 4, 'letters': 6, 'help_pages': 23}, 'depth': {'rows': 300}}
        self.assertEqual(file_facts.depth_words(kit), '4 resume layouts, each with a filled example, 6 complete cover letters and a 23-page help guide')
        for sentence, wrong in (('Four resume layouts as Word files.', False), ('Seven resume layouts.', True)):
            self.assertEqual(bool(claim_check.claims(sentence, dict(kit, formats=['docx'], buyer_files=[]), {})), wrong, sentence)


class SevenPacks(unittest.TestCase):
    """Texts and files together: a real build of the pack whose page promised the most (57), and the rules for all seven."""

    def test_old_files_never_get_the_new_words(self):
        for aid, folder, _name, _buyer, files, *_rest in p2_live25.ROWS:
            if aid in live_doc_packs.NUMBERS:
                self.assertEqual(live_doc_packs.written(folder, {'buyer_files': list(files)}), {}, aid)

    def test_every_pack_has_its_own_page(self):
        seen = set()
        for number in live_doc_packs.NUMBERS:
            data = live_doc_packs.spec(number)
            proof = data['short_name'] + live_doc_packs.PROOF.get(number, '-layouts.zip')
            words = live_doc_packs.written(f'{number}-any-name', {'buyer_files': [proof]})
            self.assertLessEqual(len(words['title']), title_options.MAX_CHARS)
            self.assertEqual(listing_truth.title_shape(words['title']), [])
            self.assertGreaterEqual(len(words['points']), 3)
            self.assertNotIn('Personal use only', words['note'])
            self.assertEqual(len(words['tags']), 10)
            self.assertTrue(all(2 <= len(t) <= file_facts.TAG_LONGEST for t in words['tags']))
            seen |= {words['title'], words['opening']}
        self.assertEqual(len(seen), 14)                          # no title and no first sentence twice

    def test_a_live_pack_goes_the_whole_way(self):
        from tools import live_rebuild_proof as proof
        import file_upgrade
        import product_builder as pb
        import product_pipeline as pipeline
        from tools import sell_proof
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            db, products, shop = str(root / 'robot.db'), root / 'products', proof.Shop()
            products.mkdir()
            guardrails.connect(db).close()
            row = next(r for r in p2_live25.ROWS if r[0] == 57)
            aid, folder, name, buyer, _files, title, text, _shown = row
            with guardrails.connect(db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,?,'approved')",
                             (aid, name, f'PRODUCT NAME: {name}\nBUYER: {buyer}\nDESCRIPTION: {name}.\n'))
            with mock.patch.object(pb, '_deeper', return_value=None), contextlib.redirect_stdout(io.StringIO()):     # today's thin files
                pb.build_product(dict(sell_proof.spec_for('resume')), aid, str(products), folder_name=folder)
                pb._record(db, aid, 'built', folder)
                pack = pipeline.prepare_upload(folder, str(products))
            shop.products['p57'] = dict(id='p57', name=title, description=text, price=100, currency='usd', published=True, tags=[],
                                        short_url='https://example.gumroad.com/l/pack-57',
                                        files=[dict(id='f0', name='product.zip', size=(pack / 'product.zip').stat().st_size)])
            with auto.connect(db) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES(57,1,'2026-12-10','listed','p57','https://example.gumroad.com/l/pack-57','paid',?)", (name,))
            import tg_listed
            tg_listed.set_listed(57, 'https://example.gumroad.com/l/pack-57', db)
            auto.put(file_upgrade.SWITCH, True, db)
            env = {'CHILLI_PRODUCTS_DIR': str(products), 'CHILLI_TEST': '1'}
            with mock.patch.object(pipeline, '_allowed', return_value=True), mock.patch.object(repairs, 'allowed', return_value=True), \
                    mock.patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()):
                built = live_rebuild.run_daily(db, products, NOW)
                self.assertEqual([(b['id'], b['state'], b['reason']) for b in built], [(57, 'ready', '')])
                self.assertTrue(live_rebuild.documents_waiting(57, db))
                self.assertEqual(file_facts.read(pack).get('written'), None)                 # the shop still has the old files
                self.assertEqual(file_upgrade.run(db, products, NOW, shop), [57])
                self.assertEqual(live_rebuild.run_daily(db, products, NOW + dt.timedelta(days=1)), [])      # once, not every day
            facts = file_facts.read(pack)                                                     # now the robot has them too
            self.assertEqual(listing_truth.true_title(facts, [title]), 'Social Media Content Planner with 30-Day Calendar')
            self.assertEqual(title_options.best(57, facts), 'Social Media Content Planner with 30-Day Calendar')
            page = file_facts.description(facts)
            self.assertEqual(listing_truth.check(listing_truth.true_title(facts), page, facts), [])
            self.assertEqual(claim_check.check(page, facts)[1], [])                          # every count is true
            for part in ('WHAT IS INSIDE\n- A 24-page planner', 'GOOD TO KNOW\n', 'WHAT YOU GET\n- '):
                self.assertIn(part, page)
            self.assertNotIn('resume', page.lower())
            self.assertFalse((products / 'new-files' / '57').exists() or (products / 'next' / '57').exists())


class SearchWords(unittest.TestCase):
    def test_words_people_type_and_never_too_long(self):
        tags = file_facts.honest_tags(book('college-textbook-expense-tracker', 'College Textbook Expense Tracker for Students', 'Students'))
        self.assertEqual(tags[:3], ['expense spreadsheet', 'expense tracker', 'college textbook'])
        self.assertIn('students', tags)
        self.assertTrue(all(2 <= len(t) <= 19 for t in tags))
        self.assertIn('work from home', file_facts._tag_phrases('work from home day planner', 'printable pdf'))
        self.assertEqual(listing_audit.clean_tags(['x' * 21, 'budget planner', 'ab', 'b' * 20]), ['budget planner', 'ab', 'b' * 20])

    def test_a_too_long_tag_never_reaches_the_shop(self):
        client = gumroad_api.Client('test-' + 'token', opener=mock.Mock(side_effect=AssertionError('no call')))
        with self.assertRaises(gumroad_api.APIError):
            client.update_listing('p1', name='A', tags=['subscription cost monitor'])


class OneRefusedPage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = os.path.join(temp.name, 'robot.db')
        guardrails.connect(self.db).close()
        patcher = mock.patch.object(repairs, 'allowed', return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.product = dict(id='p1', name='Old', description='Old.', tags=['old'], price=1, currency='usd', published=True, files=[])

    def states(self):
        with repairs.connect(self.db) as conn:
            return [r[0] for r in conn.execute('SELECT state FROM listing_repairs ORDER BY rowid')]

    def write(self, client, fields):
        return repairs._guarded_write(client, self.product, fields, [], None, self.db, NOW)

    def test_a_clear_no_frees_the_place_and_is_not_repeated(self):
        client = mock.Mock()
        client.update_listing.side_effect = gumroad_api.APIError('no', 422)
        self.assertIs(self.write(client, {'name': 'New'}), False)
        self.assertEqual(self.states(), ['refused'])
        with repairs.connect(self.db) as conn:
            self.assertEqual(repairs.used_products(conn, auto.local_day(NOW)), set())       # nothing changed: no place used
        self.assertIs(self.write(client, {'name': 'New'}), False)
        self.assertEqual(client.update_listing.call_count, 1)
        self.assertFalse(repairs.reconcile([self.product], self.db, NOW))                    # the other pages go on

    def test_a_lost_answer_still_stops_and_waits(self):
        client = mock.Mock()
        client.update_listing.side_effect = gumroad_api.APIError('API timeout leda network ledu')
        with self.assertRaises(gumroad_api.APIError):
            self.write(client, {'name': 'New'})
        self.assertEqual(self.states(), ['reserved'])
        self.assertTrue(repairs.reconcile([self.product], self.db, NOW))

    def test_success_false_is_a_clear_no(self):
        def opener(_request, timeout=0):
            return contextlib.closing(io.BytesIO(json.dumps({'success': False, 'message': 'private words'}).encode()))
        with self.assertRaises(gumroad_api.APIError) as caught:
            gumroad_api.Client('test-' + 'token', opener=opener).update_listing('p1', name='A')
        self.assertTrue(caught.exception.refused)
        self.assertNotIn('private words', str(caught.exception))

    def test_the_shops_own_order_of_tags_is_no_failure(self):
        client = mock.Mock()
        client.get_product.return_value = dict(self.product, tags=['old', 'budget planner'])
        self.assertTrue(self.write(client, {'tags': ['Budget Planner', 'old']}))
        self.assertEqual(self.states(), ['done'])


if __name__ == '__main__':
    unittest.main()
