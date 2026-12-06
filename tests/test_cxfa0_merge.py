"""Joined archives remain today's private state across code fallback."""
from pathlib import Path
import unittest
from tools import last_green, ci_parity
ROOT = Path(__file__).resolve().parents[1]

class MergeTests(unittest.TestCase):
    def test_parts_and_pointer_are_private(self):
        for name in ('products.tar.gz.enc.parts/part-000', 'products.version'):
            self.assertTrue(last_green.protected(name))
            self.assertTrue(ci_parity.private_state(name))

    def test_every_pack_splits_and_unpack_joins_after_tests(self):
        text = (ROOT / '.github/workflows/agent.yml').read_text()
        self.assertLess(text.index('- name: Run tests first'), text.index('- name: Unpack private products'))
        for line in text.splitlines():
            if 'db_crypt.py pack-products' in line:
                self.assertNotIn('product_parts.py split', line)
        self.assertIn('last_green.py" select',text)
        self.assertIn('--outcome',text)
        self.assertIn('products.tar.gz.enc.parts',last_green.STATE)
        self.assertNotIn('git checkout -- web/data/status.json',text)
        self.assertIn('write_bytes(target, source.read_bytes())',Path(last_green.__file__).read_text())
        self.assertIn('state_store.py verify-local && python3 scripts/db_crypt.py unpack-products', text)
        save = text.split('- name: Save state')[1].split('- name: Update')[0]
        self.assertIn('state_store.py prepare-save', save)
        self.assertIn('products.tar.gz.enc.parts', save)
        self.assertNotIn('git add products.tar.gz.enc\n', save)
