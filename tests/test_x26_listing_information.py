"""Current buyer facts enrich sparse live copy under the existing repair controls."""
import test_cache  # a pack another test already built is only copied
import copy
import datetime as dt
import tempfile
import unittest
from pathlib import Path
import file_facts
import listing_information
import listing_truth
import product_builder
from tools.ci_real_packs import PACKS
from tools.sell_proof import spec_for


class RealFacts(unittest.TestCase):
    def test_nested_zip_count_requires_exact_file_scope_and_actual_count(self):
        import claim_check
        facts = dict(buyer_files=['guide.pdf', 'workspace.zip'],
                     formats=['pdf', 'zip'],
                     nested={'workspace.zip': ['a.csv', 'b.md', 'c.txt']})
        for text in ('1 ZIP file', 'workspace.zip: ZIP archive with 3 files inside'):
            self.assertEqual(claim_check.claims(text, facts, {}), [])
        self.assertEqual(claim_check.claims('Contents: guide.pdf and workspace.zip: ZIP archive with 3 files inside FAQ', facts, {}), [])
        for text in ('2 ZIP files', '3 files', 'workspace.zip: ZIP archive with 4 files inside',
                     'workspace.zip: ZIP archive with 2 files inside',
                     'other.zip: ZIP archive with 3 files inside'):
            self.assertTrue(claim_check.claims(text, facts, {}), text)

    def test_missing_or_corrupt_download_never_produces_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(listing_information.plan({'name': 'Real file kit'}, folder), {})
            (folder/'product.zip').write_bytes(b'broken')
            self.assertEqual(listing_information.plan({'name': 'Real file kit'}, folder), {})

    def test_twelve_built_packs_have_exact_files_counts_formats_and_faq(self):
        with tempfile.TemporaryDirectory() as tmp:
            products = Path(tmp)/'products'
            for aid, kind in PACKS:
                with self.subTest(kind=kind, aid=aid):
                    folder = test_cache.build_product(spec_for(kind), aid, out_dir=str(products))
                    result = product_builder.truth_check_folder(aid, folder,
                        db_path=str(Path(tmp)/'proof.db'), out_dir=str(products), notify_fn=lambda text: False)
                    self.assertEqual(result['verdict'], 'ready', result)
                    pack = products/'upload'/folder
                    facts = file_facts.read(pack)
                    product = dict(id=str(aid), name=listing_truth.true_title(facts) or spec_for(kind)['title'],
                                   description=file_facts.opening(facts))
                    fields = listing_information.plan(product, pack)
                    self.assertEqual(set(fields), {'description'}, (product, fields))
                    text = listing_truth._plain(fields['description'])
                    self.assertGreaterEqual(text.count('Q:'), 3)
                    for name in facts['buyer_files']:
                        self.assertIn(file_facts.file_line(name, facts), text)
                    self.assertEqual(listing_truth.check(product['name'], fields['description'], facts), [])
                    self.assertEqual(listing_information.plan(dict(product, **fields), pack), {})


class GuardedRepair(unittest.TestCase):
    def test_existing_shared_caps_switch_undo_invariants_and_no_images(self):
        from tests.test_cte_live_repair import LiveTruthRepair, NOW
        import gumroad_autolist as auto
        import listing_repairs as repairs
        case = LiveTruthRepair()
        case.setUp()
        try:
            # Four distinct truthful listings test the shared three-per-day cap.
            case.remote = {pid: p for pid, p in case.remote.items()
                           if pid in ('p31', 'p32', 'p17', 'p16')}
            for pid, product in case.remote.items():
                facts = case.facts(pid)
                product.update(name=listing_truth.true_title(facts), description=file_facts.opening(facts))
            before = copy.deepcopy(case.remote)
            auto.put('owner_off', True, case.db)
            self.assertEqual(case.run_day(), [])
            case.client.list_products.assert_not_called()
            auto.put('owner_off', False, case.db)
            changed = [pid for day in range(5) for pid in case.run_day(day)]
            self.assertTrue(changed)
            for pid in changed:
                self.assertGreaterEqual(case.remote[pid]['description'].count('Q:'), 3)
                self.assertEqual(repairs.invariant(case.remote[pid]), repairs.invariant(before[pid]))
            for call in case.client.update_listing.call_args_list:
                self.assertLessEqual(set(call.kwargs), {'name', 'description', 'tags'})
            case.client.upload_image.assert_not_called()
            for day in range(5):
                with repairs.connect(case.db) as conn:
                    self.assertLessEqual(len(repairs.used_products(conn, auto.local_day(NOW+dt.timedelta(days=day)))), 3)
            self.assertEqual(case.run_day(6), [])
        finally:
            case.doCleanups()
