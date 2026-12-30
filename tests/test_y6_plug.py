"""Y6-F-1: the shop is a plug: one list of things, one class per shop, and the same robot runs a month in a shop with other habits."""
import ast
from pathlib import Path
import unittest
from unittest import mock

import gumroad_api
import publisher
import shop_plug
from tools import sell_second_shop

ROOT = Path(__file__).resolve().parents[1]
OTHER_NETS = {'gumroad_api.py', 'pinterest_api.py', 'shop_plug.py'}          # the shop's own file, Pinterest's own file, the plug
OTHER_NETS |= {'safety_shadow.py', 'safety_keys.py', 'safety_shapes.py'}      # Y5: a made-up shop for new code; "is this key alive?" and "does the answer look as always?", both only GET


class Plug(unittest.TestCase):
    def test_both_shops_can_do_everything_on_the_list(self):
        self.assertEqual(shop_plug.missing(gumroad_api.Client), [])
        self.assertEqual(shop_plug.missing(sell_second_shop.OtherClient), [])
        with self.assertRaises(ValueError):
            shop_plug.do(sell_second_shop.OtherClient(), 'send_money')

    def test_no_file_speaks_to_the_shop_past_the_plug(self):
        found = []
        for path in ROOT.glob('*.py'):
            if path.name in OTHER_NETS:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == '_request':
                    found.append(f'{path.name}:{node.lineno}')
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and 'api.gumroad.com' in node.value:
                    found.append(f'{path.name}:{node.lineno}')
        self.assertEqual([f for f in found if not f.startswith('publisher.py:')], [])     # its old shop door is closed: see the next test

    def test_the_old_publishing_queue_cannot_reach_the_shop(self):
        with mock.patch.object(publisher, '_http_request', side_effect=AssertionError('sent')) as net:
            said = publisher.GumroadAdapter({'GUMROAD_TOKEN': 'x'}).publish({'item_id': 1, 'payload_path': 'x'})
        self.assertEqual((said, net.called), (('skipped', 'this door is closed', 0), False))

    def test_the_same_robot_in_a_shop_with_other_habits(self):
        (one, _asked), (two, asked) = sell_second_shop.played('first', 16), sell_second_shop.played('second', 16)
        self.assertEqual(sell_second_shop.compare(one, two) + one['problems'] + two['problems'], [])
        self.assertEqual(asked - set(shop_plug.NAMES), set())
        self.assertEqual((two['sales'], two['refund'], two['prices'].get(4)), (5, True, 'live'))


if __name__ == '__main__':
    unittest.main()
