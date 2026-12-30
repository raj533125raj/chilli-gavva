"""Y2-D-2: guards of prices, sales, building and listing words that no test watched (found by tools/test_mutants.py).

No network, no real clock, no real shop."""
import datetime as dt
import json
import sqlite3
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import auto_approve
import claim_check
import golive
import guardrails
import gumroad_autolist as auto
import gumroad_sales
import listing_fields
import listing_lint
import listing_truth
import live_check
import price_advice
import price_writer
import product_pipeline
import product_repair
import qa_checklist
import refund_choice
import sell_ready
import truth_check
from tests.u6_store import NOW, Shop


class Prices(Shop):
    def inside(self, **values):
        return dict(dict(tabs=0, pages=0, files=1, rows=0, charts=0, docs=0), **values)

    def test_the_steps_of_a_price_start_exactly_there(self):
        for values, step in ((dict(tabs=6, rows=99), 'small'), (dict(tabs=5, rows=99), 'small'), (dict(tabs=5, rows=100), 'full'), (dict(tabs=4, rows=100), 'small'),
                             (dict(tabs=7), 'full'), (dict(tabs=10), 'full'), (dict(tabs=11), 'full'), (dict(tabs=11, rows=100), 'deep'),
                             (dict(tabs=11, charts=1), 'deep'), (dict(pages=15), 'small'), (dict(pages=16), 'full'), (dict(pages=39), 'full'),
                             (dict(pages=39, charts=1), 'full'), (dict(pages=40, charts=1), 'deep'), (dict(rows=500, charts=3), 'small')):
            self.assertEqual(price_advice.step_for(self.inside(**values)), step, values)

    def test_the_owner_may_give_a_free_price_and_nothing_below(self):
        self.assertEqual(price_advice.set_owner_price(1, 0, self.db, NOW), 0)
        self.assertEqual(price_advice.launch_price(1, self.db), (0, 'owner'))
        for wrong in (-1, 501):
            with self.assertRaises(ValueError):
                price_advice.set_owner_price(2, wrong, self.db, NOW)

    def test_a_pack_is_found_by_its_own_number(self):
        packs = {'packs': [{'id': 1, 'title': 'one'}, {'id': 2, 'title': 'two'}]}
        with mock.patch('product_counts.snapshot', return_value=packs):
            self.assertEqual(price_advice._pack(2, self.db)['title'], 'two')
            self.assertIsNone(price_advice._pack(3, self.db))

    def test_without_advice_the_owner_reads_that_and_no_number(self):
        with mock.patch.object(price_advice, 'save', return_value=None):
            self.assertIn('advice ledu', price_advice.format_owner(5, self.db))
            self.assertEqual(price_advice.launch_price(5, self.db), (None, 'missing'))

    def waiting_change(self, aid, old, new):
        price_writer.rows(self.db)
        with price_writer.connect(self.db) as conn:
            names = [row[1] for row in conn.execute('PRAGMA table_info(price_changes)')]
            known = dict(aid=aid, product_id=f'p{aid}', old=old, new=new, state='yes', day='2026-12-24')
            keys = [name for name in names if name in known]
            conn.execute(f"INSERT INTO price_changes({','.join(keys)}) VALUES({','.join('?' * len(keys))})", [known[key] for key in keys])

    def test_a_price_below_the_owners_lowest_is_never_written(self):
        self.add(1, 'Small Sheet')
        self.waiting_change(1, 500, 300)
        with mock.patch.object(price_advice, 'floor_cents', return_value=400):
            self.assertEqual(price_writer.run(self.db, NOW, self.store, self.products), [])
        self.assertEqual((self.store.writes, price_writer.rows(self.db)[1]['state']), ([], 'owner'))

    def test_a_bundle_never_costs_as_much_as_its_parts(self):
        import gumroad_bundles
        self.add(1, 'One')
        self.add(2, 'Two')
        self.add(9, 'Both', price=600)
        self.waiting_change(9, 600, 1000)
        with mock.patch.object(gumroad_bundles, 'rows', return_value=[{'aid': 9, 'members': [1, 2]}]), \
                mock.patch.object(price_writer.store_write, 'targets', return_value=[(1, 'p1', 'One'), (2, 'p2', 'Two')]):
            self.assertEqual(price_writer.run(self.db, NOW, self.store, self.products), [])
        self.assertEqual((self.store.writes, price_writer.rows(self.db)[9]['state']), ([], 'yes'))

    def test_without_a_shop_key_nothing_runs(self):
        self.add(1, 'Small Sheet')
        self.waiting_change(1, 500, 700)
        with mock.patch.object(price_writer.store_write, 'client_for', return_value=None):
            self.assertEqual(price_writer.run(self.db, NOW, None, self.products), [])
            self.assertEqual(price_writer.rows(self.db)[1]['state'], 'yes')
            with mock.patch.object(refund_choice, 'state', return_value={'want': '14'}):
                self.assertEqual(refund_choice.run(self.db, NOW), 'none')

    def test_the_private_price_file_is_changed_only_when_it_is_a_real_file(self):
        folder = self.add(1, 'Small Sheet')
        path = folder / 'listing-profile.private.json'
        with mock.patch('design_review.pack_folder', return_value=folder):
            price_writer._remember(1, 700, self.db, self.products)
            self.assertEqual(json.loads(path.read_text())['price_cents'], 700)
            other = self.root / 'other.json'
            path.replace(other)
            price_writer._remember(1, 900, self.db, self.products)          # no file: nothing is made
            self.assertFalse(path.exists())
            path.symlink_to(other)
            price_writer._remember(1, 900, self.db, self.products)          # a link: nothing is followed
        self.assertEqual(json.loads(other.read_text())['price_cents'], 700)

    def test_an_unknown_refund_rule_is_never_called_done(self):
        client = mock.Mock()
        client._request.return_value = {'refund_policy': {'in_effect': False}}
        client.get_product.return_value = {'id': 'p1'}
        with mock.patch.object(refund_choice, 'state', return_value={'want': '14'}), \
                mock.patch.object(refund_choice.store_write, 'targets', return_value=[(1, 'p1', 'One')]), \
                mock.patch.object(refund_choice.store_write, 'change', return_value='done') as change:
            self.assertNotEqual(refund_choice.run(self.db, NOW, client), 'done')
        change.assert_not_called()

    def test_only_the_first_sale_gets_the_first_sale_message(self):
        with mock.patch.object(gumroad_sales.auto, 'connect', side_effect=lambda _db: self.sales()):
            self.assertIs(gumroad_sales.claim_first_sale('later'), False)
            self.assertIs(gumroad_sales.claim_first_sale('early'), True)
            self.assertIs(gumroad_sales.claim_first_sale('early'), False)

    def sales(self):
        path = self.root / 'sales.db'
        new = not path.exists()
        conn = sqlite3.connect(path)
        if new:
            conn.executescript('''CREATE TABLE sale_sources(sale_id TEXT, real INTEGER);
                CREATE TABLE gumroad_sales(sale_id TEXT, ledger_id INTEGER, active INTEGER, ts TEXT, notified INTEGER);
                CREATE TABLE sales(id INTEGER PRIMARY KEY, count INTEGER);
                INSERT INTO sales VALUES(1,1),(2,1); INSERT INTO sale_sources VALUES('early',1),('later',1);
                INSERT INTO gumroad_sales VALUES('early',1,1,'2026-12-01',0),('later',2,1,'2026-12-02',0);''')
        return conn


class Approval(Shop):
    def test_a_setting_that_cannot_be_saved_is_said(self):
        with mock.patch.object(auto_approve, '_state_conn', side_effect=sqlite3.OperationalError):
            self.assertIs(auto_approve.save_settings({'enabled': False}, db_path=self.db), False)

    def test_an_item_the_owner_just_decided_is_left_alone(self):
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(1,'public_draft','One','{}','pending')")
        for current in (None, {'id': 1, 'status': 'rejected', 'kind': 'public_draft', 'title': 'One'}):
            with mock.patch.object(guardrails, 'get_approval', return_value=current):
                self.assertEqual(auto_approve._plan(self.db, NOW), [])

    def test_the_queue_counts_drafts_and_proposals_apart(self):
        plan = [{'id': 1, 'product': True, 'action': 'wait', 'why': 'off', 'hours': 1}, {'id': 2, 'product': True, 'action': 'wait', 'why': 'off', 'hours': 1},
                {'id': 3, 'product': False, 'action': 'wait', 'why': 'off', 'hours': 1}]
        with mock.patch.object(auto_approve, '_plan', return_value=plan):
            digest = auto_approve.queue_digest(self.db, NOW)
        self.assertEqual((digest['waiting'], digest['product_drafts'], digest['proposals']), (3, 2, 1))

    def test_a_rule_decided_today_counts_and_an_old_one_does_not(self):
        with guardrails.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS learned_rules(id INTEGER PRIMARY KEY, rule TEXT, status TEXT, created_ts TEXT, decided_ts TEXT)')
            conn.executemany('INSERT INTO learned_rules(status,created_ts,decided_ts) VALUES(?,?,?)', [
                ('approved', '2026-12-20T00:00:00Z', '2026-12-24T05:00:00Z'), ('rejected', '2026-12-20T00:00:00Z', '2026-12-24T05:00:00Z'),
                ('approved', '2026-12-01T00:00:00Z', '2026-12-02T05:00:00Z'), ('expired', '2026-12-20T00:00:00Z', '2026-12-24T05:00:00Z')])
        digest = auto_approve.queue_digest(self.db, NOW)
        self.assertEqual((digest['approved'], digest['rejected']), (1, 1))

    def test_no_morning_line_at_night_or_before_the_chosen_hour(self):
        import tg_settings
        india = dt.timezone(dt.timedelta(hours=5, minutes=30))
        for hour, quiet, answer in ((9, False, '2026-12-24'), (9, True, None), (8, False, None), (7, False, None), (22, False, None)):
            now = dt.datetime(2026, 12, 24, hour, tzinfo=india)
            with mock.patch.object(tg_settings, 'is_quiet_hour', return_value=quiet), mock.patch.object(tg_settings, 'get_morning_post_hour', return_value=9):
                self.assertEqual(auto_approve._morning_queue_day(self.db, now), answer, (hour, quiet))


class GoLive(unittest.TestCase):
    def test_the_answer_names_what_was_already_on(self):
        text = golive.result_text([(1, 'files', 'done', ''), (3, 'website', 'same', ''), (5, 'channel', 'wait', 'why')])
        self.assertIn('Already ON: website', text)
        self.assertNotIn('Already ON: files', text)

    def test_the_question_needs_a_selling_shop_and_two_open_parts(self):
        def ask(enabled, state, off):
            rows = [(n, 'k', 'w', 'off') for n in range(1, off + 1)]
            with mock.patch.object(golive.auto, 'enabled', return_value=enabled), mock.patch.object(golive.auto, 'records', return_value={1: {'state': state}}), \
                    mock.patch.object(golive, 'saved', return_value={}), mock.patch.object(golive, 'states', return_value=rows):
                return golive._ask('db')
        self.assertEqual([ask(True, 'listed', 2), ask(True, 'listed', 1), ask(False, 'listed', 2), ask(True, 'failed', 2)], [[1, 2], [], [], []])

    def test_a_channel_nobody_connected_is_not_switched_on(self):
        row = ('channel', 'w', lambda db: 'on', 'x', '/yes', '/no')
        with mock.patch.object(golive.auto, 'get', return_value=''), mock.patch.object(golive, '_reply', return_value='Bot ki permission ledu.') as reply:
            self.assertEqual(golive._switch(row, {'db_path': 'db'}, True)[0], False)
        reply.assert_called_once_with('x', '/channel check', {'db_path': 'db'})


class Building(Shop):
    def test_a_held_or_unapproved_pack_is_not_shown(self):
        with mock.patch.object(product_pipeline.product_builder, 'is_held', return_value=True), \
                mock.patch.object(guardrails, 'get_approval', return_value={'status': 'approved'}):
            self.assertIn('No approved', product_pipeline.pack_text(1, self.db))
        with mock.patch.object(guardrails, 'get_approval', return_value=None):
            self.assertIn('No approved', product_pipeline.pack_text(1, self.db))

    def test_a_folder_that_is_gone_is_not_repaired(self):
        answer = product_repair.repair_product(1, '1-gone', self.db, str(self.root), NOW)
        self.assertEqual((answer['action'], answer['problems']), ('missing', ['Folder not found']))

    def test_a_pack_without_a_folder_name_is_found_by_its_number(self):
        (self.root / '4-found').mkdir()
        (self.root / '5-named').mkdir()
        rows = [(4, None, 'needs fix'), (5, '5-named', 'needs fix'), (6, None, 'needs fix')]
        conn = mock.Mock()
        conn.execute.return_value.fetchall.return_value = rows
        with mock.patch.object(product_repair, 'connect', return_value=conn):
            found = product_repair.get_products_needing_repair(self.db, str(self.root))
        self.assertEqual(found, [{'approval_id': 4, 'folder': '4-found'}, {'approval_id': 5, 'folder': '5-named'}])

    def test_the_repair_line_is_silent_only_when_nothing_happened(self):
        self.assertEqual(product_repair.daily_report_line({'repaired': 0, 'held': 0}), '')
        self.assertEqual(product_repair.daily_report_line({'repaired': 1}), 'Repair: 1 packs READY ayyayi.')
        self.assertEqual(product_repair.daily_report_line({'held': 1}), 'Repair: 1 hold.')

    def test_a_missing_picture_is_told_once_and_a_broken_one_too(self):
        from PIL import Image
        first, second = product_repair.REQUIRED_IMAGES[:2]
        for name in product_repair.REQUIRED_IMAGES[1:]:
            Image.new('RGB', (100, 100)).save(self.root / name)
        self.assertEqual(product_repair._missing_or_invalid_images(str(self.root)), [first])
        (self.root / second).write_bytes(b'x')
        found = product_repair._missing_or_invalid_images(str(self.root))
        self.assertEqual((sorted(found), len(found)), (sorted([first, second]), 2))


class Words(unittest.TestCase):
    def test_fields_of_a_listing(self):
        text = '# My Sheet\n\n## Description\nGood words.\n\n# Another heading\nNot a title\n'
        fields = listing_fields.parse_fields(text)
        self.assertEqual((fields['title'], fields['description']), ('My Sheet', 'Good words.'))
        self.assertEqual(listing_fields._section('Title: x\n', 'Colour'), '')
        self.assertEqual(listing_fields._section('Colour: green', 'Colour'), 'green')
        self.assertEqual(listing_fields._section_raw_for_what_you_get('nothing here'), '')
        self.assertEqual(listing_fields._section_raw_for_what_you_get('What you get: two files'), 'two files')

    def test_a_short_text_is_cut_only_after_150_letters_and_never_in_a_word(self):
        self.assertEqual(listing_fields._cut_150('a' * 150), 'a' * 150)
        self.assertEqual(listing_fields._cut_150('a' * 151), 'a' * 150)
        self.assertEqual(listing_fields._cut_150('word ' * 40), ('word ' * 30).strip())
        self.assertEqual(listing_fields._cut_150('ab ' * 49 + 'abcd'), ('ab ' * 49).strip())

    def test_two_listings_with_one_name_or_one_first_sentence(self):
        rows = [dict(id=1, name='Budget Sheet', description='One. Two.'), dict(id=2, name='budget sheet ', description='Three. Four.'),
                dict(id=3, name='Meal Planner Pages', description='Three. Five.')]
        self.assertEqual(listing_truth.uniqueness_problems(rows), [('1', '2', 'same title'), ('2', '3', 'same first sentence')])

    def test_a_reason_from_an_old_review(self):
        self.assertEqual(qa_checklist.top_reasons_from_review('score 50/100 | top: One; Two | note'), ['One', 'Two'])
        for nothing in (None, '', 'score 90/100'):
            self.assertEqual(qa_checklist.top_reasons_from_review(nothing), [])

    def test_tags_in_every_form(self):
        for body, count in (('a, b, c', 3), ('a; b', 2), ('#a #b #c', 3), ('- a\n- b', 2), ('one', 1), ('', 0)):
            self.assertEqual(qa_checklist._tags('', {'search tags': body}), count, body)

    def test_the_draft_score_at_its_borders(self):
        def points(text, name):
            return next((got, why) for item, got, _most, why in qa_checklist.score(text)['items'] if item == name)
        self.assertEqual(points('## Buyer\n' + ' '.join(['word'] * 7), 'who it is for')[0], 5)
        self.assertEqual(points('## Buyer\n' + ' '.join(['word'] * 8), 'who it is for')[0], 10)
        self.assertEqual(points('## Listing title\nThing', 'listing title')[1], 'Title: under 80 chars, say what + who')
        self.assertEqual(points('nothing', 'listing description')[1], 'Listing description missing')
        self.assertIn('sentences', points('## Listing description\nShort.', 'listing description')[1])

    def test_counting_claims_against_the_files(self):
        facts = {'buyer_files': ['a.xlsx', 'b.csv', 'c.pdf', 'README.md'], 'sheet_count': 0, 'sheets': {'a.xlsx': ['One', 'Two']}, 'pages': {}}
        self.assertTrue(claim_check._count_ok(2, 'spreadsheets', facts))
        self.assertFalse(claim_check._count_ok(3, 'spreadsheets', facts))
        self.assertTrue(claim_check._count_ok(2, 'tabs', facts))
        self.assertFalse(claim_check._count_ok(3, 'tabs', facts))
        kept, removed = claim_check.check('Works for you. It has 9 tabs. Print it.', facts)
        self.assertEqual((kept, [row[0] for row in removed]), ('Works for you. Print it.', ['It has 9 tabs.']))

    def test_claims_are_proven_by_the_files_only(self):
        facts = dict(kind='sheets', formulas=0, sheets=[], titles=[], charts=0, validations=0, md=[], csv=[], pages=0, links={})
        with mock.patch.object(truth_check, '_names', return_value=[]):
            for claim in ('linked databases', 'buttons', 'dashboard', 'hyperlinks'):
                self.assertIs(truth_check._proven(claim, facts)[0], False, claim)
            self.assertIs(truth_check._proven('linked databases', dict(facts, formulas=3))[0], True)
            linked = dict(facts, kind='pdf', pages=2, links=dict(pages=2, links=40, min_links=99, landscape=True))
            self.assertNotIn('tablet', truth_check._proven('hyperlinks', linked)[1])
            self.assertIn('tablet', truth_check._proven('digital tablet version', linked)[1])

    def test_the_big_words_of_a_dated_page_start_at_size_18(self):
        def page(size):
            return dict(drawn=8, items=[('F2', size, 0, 0, '16 December 2026'), ('F1', 9, 0, 0, 'Wednesday')])
        self.assertEqual(truth_check._dated_evidence({'page_items': [page(18)]}), (['2026-12-16'], []))
        self.assertEqual(truth_check._dated_evidence({'page_items': [page(17)]}), ([], []))

    def test_live_pictures_and_pages_that_do_not_answer(self):
        self.assertEqual(live_check.look_feed(mock.Mock(get=lambda url: (0, '', b'')), 'https://x/feed.xml'), [])


if __name__ == '__main__':
    unittest.main()
