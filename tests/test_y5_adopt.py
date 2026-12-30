"""Y5-J-1: a run listed a product and could not save. The robot must know it again, and never claim what is not its own."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import gumroad_autolist as auto
import safety_adopt
import tg_listed
from tests.test_r1_a_listing_flow import NAMES, NOW, Shelf as _Shelf

HOOKED = 'safety_adopt' in Path(auto.__file__).read_text()     # the hook is in docs/Y5-HANDOFF-y6.patch until chat Y6 takes it


def shop(aid=1, **other):
    return dict({'id': f'p{aid}', 'name': NAMES[aid - 1], 'custom_permalink': f'pack-{aid}', 'published': True,
                 'short_url': f'https://gumroad.com/l/pack-{aid}'}, **other)


class Find(unittest.TestCase):
    PACK = SimpleNamespace(aid=1, name=NAMES[0], sample_parent=None)

    def test_only_its_own(self):
        find = lambda *rows, pack=self.PACK, known=None: safety_adopt.find(pack, list(rows), known or {})
        self.assertEqual(find(shop())['id'], 'p1')
        self.assertEqual(find(shop(custom_permalink=None))['id'], 'p1')           # the number is in the address too
        for other in ({'custom_permalink': 'my-own-shop'}, {'custom_permalink': 'pack-2'}, {'published': False}, {'deleted': True},
                      {'id': None}, {'id': ''}, {'name': NAMES[0] + ' '}, {'custom_permalink': 'pack-1-old'}):
            self.assertIsNone(find(shop(**other)), other)
        self.assertIsNone(find(shop(), shop(id='second')))                          # two with one title: a person must look
        self.assertIsNone(find(shop(), known={9: {'product_id': 'p1'}}))            # another pack has it
        self.assertIsNone(find(shop(), known={1: {'product_id': None}}))            # the robot has its own story about this pack

    def test_a_free_sample_may_have_a_new_number(self):
        sample = SimpleNamespace(aid=8, name=NAMES[0], sample_parent=3)
        self.assertEqual(safety_adopt.find(sample, [shop()], {})['id'], 'p1')
        self.assertIsNone(safety_adopt.find(sample, [shop(custom_permalink='free-thing')], {}))


@unittest.skipUnless(HOOKED, 'needs docs/Y5-HANDOFF-y6.patch')
class Again(_Shelf):
    def refuse(self):
        # These three reasons, in this order, came for a forgotten product in the rehearsed year.
        reasons = ['near-copy of another listing', 'same title as another listing', 'same first sentence as another listing']
        self.enterContext(patch.object(auto, 'truth_hold', lambda pack, *more: reasons if pack.aid == 1 else []))

    def test_forgotten_product_comes_back_without_touching_the_shop(self):
        self.refuse()
        self.client.list_products.return_value = [shop()]
        self.assertEqual(self.go(), [2])                    # it takes one of today's two places
        self.assertEqual(auto.records(self.db)[1]['product_id'], 'p1')
        self.assertTrue(tg_listed.is_listed(1, self.db))
        self.assertNotIn('pack-1', [call.kwargs['permalink'] for call in self.client.create_product.call_args_list])
        touched = [str(call) for name in ('enable', 'disable', 'delete', 'update_product') for call in getattr(self.client, name).call_args_list]
        self.assertFalse([call for call in touched if "'p1'" in call])
        self.go()
        self.assertEqual(sum('marchipoyindi' in text for text in self.messages), 1)

    def test_a_product_of_somebody_else_stays_held(self):
        self.refuse()
        self.client.list_products.return_value = [shop(custom_permalink='my-own-shop', short_url='https://gumroad.com/l/my-own-shop')]
        self.assertEqual(self.go(), [2, 3])
        self.assertNotIn(1, auto.records(self.db))


    def test_a_forgotten_draft_is_used_and_no_second_one_is_made(self):
        left = shop(id='left', published=False, price=self.packs[1].price)
        self.client.list_products.return_value = [left]
        self.client.replace_files.side_effect = lambda pid, path, name: dict(left, files=[{'name': name}])
        self.assertIn(1, self.go())
        self.assertEqual(auto.records(self.db)[1]['product_id'], 'left')
        self.assertNotIn('pack-1', [call.kwargs['permalink'] for call in self.client.create_product.call_args_list])
        self.assertEqual([call.args[0] for call in self.client.replace_files.call_args_list], ['left'])
        self.assertIn('left', [call.args[0] for call in self.client.enable.call_args_list])
        self.client.delete.assert_not_called()

    def test_a_draft_that_is_not_surely_ours_is_left_alone(self):
        for other in ({'custom_permalink': 'mine', 'short_url': ''}, {'price': 1}, {'published': True}, {'published': None}, {'name': 'x'}, {'deleted': True}, {'id': None}):
            self.client.list_products.return_value = [shop(**dict({'id': 'left', 'published': False, 'price': self.packs[1].price}, **other))]
            pack = SimpleNamespace(aid=1, name=NAMES[0], sample_parent=None, create_args=lambda _url: {'price': self.packs[1].price, 'description': 'x'}, zip_path='x')
            self.assertIsNone(safety_adopt.draft(self.client, pack, self.db), other)
        self.client.replace_files.assert_not_called()


del _Shelf                                                   # its own tests run in their own file


if __name__ == '__main__':
    unittest.main()
