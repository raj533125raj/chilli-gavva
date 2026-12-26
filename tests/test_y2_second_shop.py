"""Y2 endless list: small wrong changes in shop, Pin and check files that no test noticed (docs/Y2-MUTANTS.md, second list)."""
import contextlib
import datetime as dt
import json
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import buyer_check
import gumroad_autolist as auto
import gumroad_bundles
import gumroad_retitle
import gumroad_samples
import pin_factory
import pin_queue
import pin_ready
import post_planner
import title_safety

NOW = dt.datetime(2026, 11, 20, 9, 0, tzinfo=dt.timezone.utc)
STAMP = '2026-11-20'


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = str(self.root / 'robot.db')

    def patches(self, *rows):
        """patch.object(...) rows that hold until the end of the test."""
        for target, name, value in rows:
            holder = mock.patch.object(target, name, value)
            holder.start()
            self.addCleanup(holder.stop)


class Samples(Folder):
    def test_a_free_sample_has_exactly_its_number_of_pages(self):
        with zipfile.ZipFile(self.root / 'product.zip', 'w') as archive:
            archive.writestr('README.txt', 'https://example.com/paid')
        (self.root / 'sample.pdf').write_bytes(b'https://example.com/paid')
        self.patches((gumroad_samples.free_sample, 'validate', lambda folder: None),
                     (gumroad_samples.listing_builder, 'check_public_zip', lambda path: None))
        for kit, right in ((False, 3), (True, 6)):
            (self.root / 'sample.json').write_text(json.dumps({'kit': kit}))
            for pages in (right - 1, right, right + 1):
                with mock.patch.object(gumroad_samples.free_sample, 'pages', return_value=[0] * pages):
                    if pages == right:
                        gumroad_samples.check(self.root, 'https://example.com/paid')
                    else:
                        with self.assertRaisesRegex(ValueError, 'three pages'):
                            gumroad_samples.check(self.root, 'https://example.com/paid')

    def test_a_sample_without_its_paid_pack_is_refused(self):
        self.patches((auto, 'choices', lambda *a, **k: []), (gumroad_samples, 'build', mock.Mock(return_value='built')))
        with self.assertRaisesRegex(ValueError, 'Paid parent missing'):
            gumroad_samples.fresh(types.SimpleNamespace(sample_parent=5, aid=9), self.db, self.root)
        gumroad_samples.build.assert_not_called()

    def test_only_packs_listed_before_today_and_no_third_try(self):
        import january_kit_shop
        import sample_plan
        parent = types.SimpleNamespace(aid=5, price=1, kind='sheets', name='Sheet')
        listed = {'listed_ts': '2026-11-20T01:00:00Z', 'url': 'x'}
        tries = {}
        self.patches((auto, 'enabled', lambda db: True), (gumroad_samples.guardrails, 'automation_allowed', lambda db: True),
                     (gumroad_samples.tg_listed, 'listed_ids', lambda db: [5]), (gumroad_samples.tg_listed, 'get_listed', lambda aid, db: listed),
                     (auto, 'records', lambda db: tries), (january_kit_shop, 'parent_for', lambda *a: None), (sample_plan, 'next_parents', lambda *a: []),
                     (auto, 'choices', lambda db, folder, now, more: [parent] if 'sheets' not in more.get('exclude_kinds', ()) else []),
                     (gumroad_samples, 'build', lambda parent, aid, db, folder: aid))
        asked = lambda: gumroad_samples.choices(self.db, self.root, NOW, older_than_today=True)
        self.assertEqual(asked(), [])                                   # listed today: tomorrow
        listed['listed_ts'] = '2026-11-18T01:00:00Z'
        aid, = asked()
        for count, again in ((1, [aid]), (2, []), (3, [])):
            tries[aid] = {'state': 'failed', 'tries': count, 'day': '2026-11-19'}
            self.assertEqual(asked(), again, count)


class Bundles(Folder):
    def test_an_empty_bundle_has_no_folders(self):
        self.assertFalse(gumroad_bundles.zip_has_pack_folders([], []))
        self.assertTrue(gumroad_bundles.zip_has_pack_folders([('1-a/x', b'')], ['1-a']))

    def test_a_listed_bundle_keeps_its_members(self):
        import start_kits
        pack = lambda aid: types.SimpleNamespace(aid=aid, price=1)
        members, state = [pack(1), pack(2)], {}
        self.patches((auto, 'enabled', lambda db: True), (gumroad_bundles.guardrails, 'automation_allowed', lambda db: True),
                     (auto, 'choices', lambda *a: []), (auto, 'records', lambda db: state), (gumroad_bundles, 'cowork_groups', lambda *a: {}),
                     (gumroad_bundles, 'groups', lambda paid: {'budget': ('Budget Bundle', list(members))}), (start_kits, 'groups', lambda *a, **k: {}),
                     (gumroad_bundles, 'price_advice', lambda prices: (len(prices), 1)), (gumroad_bundles, 'title_for', lambda *a: 'Budget Bundle'),
                     (gumroad_bundles, 'build', lambda slug, label, members, aid, *a: aid))
        with mock.patch('tg_listed.listed_ids', return_value=[1, 2, 3]):
            aid, = gumroad_bundles.choices(self.db, self.root, NOW)
            members.append(pack(3))
            for word in ('listed', 'working', 'uncertain'):
                state[aid] = {'state': word, 'tries': 1, 'day': '2026-11-01'}
                self.assertEqual(gumroad_bundles.choices(self.db, self.root, NOW), [])
                self.assertEqual(gumroad_bundles.rows(self.db)[0]['members'], [1, 2], word)
            state[aid] = {'state': 'failed', 'tries': 1, 'day': '2026-11-01'}
            self.assertEqual(gumroad_bundles.choices(self.db, self.root, NOW), [aid])
            self.assertEqual(gumroad_bundles.rows(self.db)[0]['members'], [1, 2, 3])

    def test_a_kit_title_may_have_seventy_letters_and_not_one_more(self):
        for letters, whole in ((49, True), (50, False)):
            title = gumroad_bundles.title_for('Start 2027 Money Kit', [types.SimpleNamespace(name='x' * (letters - 1))])
            self.assertEqual('x' in title, whole, title)


class Titles(unittest.TestCase):
    def test_two_live_products_with_one_name_need_a_new_name(self):
        name = {'name': 'Household Budget Tracker with Monthly Totals'}
        with mock.patch.object(gumroad_retitle, 'shape_reasons', return_value=[]):
            self.assertFalse(gumroad_retitle.needs_retitle(name, [name]))
            self.assertTrue(gumroad_retitle.needs_retitle(name, [name, dict(name)]))

    def test_a_repaired_title_needs_eight_letters(self):
        for word, kept in (('Planner', ''), ('Planners', 'Planners')):
            with mock.patch.object(title_safety, 'title_issues', side_effect=[['a word'], []]), \
                    mock.patch.object(title_safety, 'rewrite_title', return_value=word):
                self.assertEqual(title_safety.sanitize_title('Bad ' + word)[0], kept)


class Pins(Folder):
    def test_the_board_with_the_most_matching_words_wins_and_the_first_of_two_equal_ones(self):
        import pin_boards
        themes = [{'name': 'First', 'slug': 'x', 'core_keywords': ['home plan cash']}, {'name': 'Second', 'slug': 'x', 'core_keywords': ['garden plan']},
                  {'name': 'Third', 'slug': 'x', 'core_keywords': ['cash garden plan home']}]
        with mock.patch.object(pin_boards, 'DEFAULT_BOARD_THEMES', themes):
            self.assertEqual(pin_ready.pick_board({'title': 'Plan'}), 'First')
            self.assertEqual(pin_ready.pick_board({'title': 'Plan for a garden'}), 'Second')
            self.assertEqual(pin_ready.pick_board({'title': 'Garden plan, cash at home'}), 'Second')     # its words side by side count most
            self.assertEqual(pin_ready.pick_board({'title': 'Garden cash'}), 'Third')

    def test_pins_of_today_are_counted_by_day_and_never_come_from_a_shorter_list(self):
        models = [{'pack_id': n} for n in range(1, pin_queue.DAILY_MAX + 3)]
        self.patches((pin_queue, 'facts_for', lambda *a: {}), (pin_queue, 'checked_pairs', lambda *a: [('one', 'd'), ('two', 'd')]))
        auto.put(pin_queue.STATE_KEY, {'1': [{'i': 2, 'day': '2026-11-01'}, {'i': 0, 'day': '2026-11-02'}]}, self.db)    # text 2 is gone from the file
        today = lambda out: sum(1 for rows in out.values() for row in rows if row[1] == STAMP)
        for _ in range(3):                                              # every run of the same day
            out = pin_queue.release(models, self.db, NOW)
            self.assertEqual(today(out), pin_queue.DAILY_MAX)
        self.assertIn((('one', 'd'), '2026-11-02', 0), out[1])

    def test_the_pin_factory_gives_pins_once_a_day(self):
        rows = pin_factory.pins()
        first = pin_factory.release(rows, self.db, NOW)
        self.assertTrue(first)
        self.assertEqual(pin_factory.release(rows, self.db, NOW), first)


class Plan(unittest.TestCase):
    def test_only_a_ready_post_of_today_with_its_files_stays(self):
        item = {'post_id': 'a', 'channel': 'pinterest', 'pack_id': 'p', 'ready': True}
        for row, stays in ((dict(item, date=STAMP, status='todo'), True), (dict(item, date=STAMP, status='todo', ready=False), False)):
            plan = post_planner.build_ready_plan('', items=[item], old_plan=[dict(row, marker='old')], now=NOW, days=3)
            self.assertEqual(any(p.get('marker') == 'old' and p['date'] == STAMP for p in plan), stays)


class Buyer(Folder):
    def test_a_link_instead_of_a_pack_is_refused(self):
        (self.root / 'real').mkdir()
        (self.root / 'link').symlink_to(self.root / 'real')
        with self.assertRaisesRegex(ValueError, 'symlink'):
            buyer_check.prepare(self.root / 'link', 'sheets', 1)

    def test_a_short_title_is_made_longer_and_one_of_forty_letters_stays(self):
        import listing_truth
        for letters, longer in ((39, True), (40, False)):
            with mock.patch.object(buyer_check, 'title_choice', return_value=('t' * letters, 'b')), mock.patch.object(buyer_check, '_facts', return_value={'a': 1}), \
                    mock.patch.object(listing_truth, 'fit_title', return_value='longer'):
                self.assertEqual(buyer_check.staged_title(self.root, 'sheets')[0] == 'longer', longer)


if __name__ == '__main__':
    unittest.main()
