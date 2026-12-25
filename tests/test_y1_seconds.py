"""Path J: the save step does the same checks in less time: one pass over the products, one look at a clean text."""
import os
from pathlib import Path
import random
import re
import tempfile
import unittest

import backup_check
import secret_guard as guard
from scripts import db_crypt
from tools import memory_growth

ENV = {'DB_KEY': 'only for this test'}


def line_by_line(text, env_secrets):
    """scan_text as it was before Y1-J, word for word."""
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        for kind, rx in guard.PATTERNS:
            matches = list(rx.finditer(line))
            if kind == 'password or secret setting':
                matches = [m for m in matches if not re.fullmatch(r'\{env:[A-Z][A-Z0-9_]*\}', m.group(1))]
            if matches:
                found.append((kind, no))
        for m in guard.EMAIL.finditer(line):
            if not guard.SAFE_EMAIL.search(m.group(0)):
                found.append(('personal email', no))
                break
        for kind, value in env_secrets:
            if re.search(r'(?<![0-9A-Za-z])' + re.escape(value) + r'(?![0-9A-Za-z])', line):
                found.append((kind, no))
    return found


class SameAnswers(unittest.TestCase):
    def test_the_guard_finds_what_it_found_before(self):
        dice, letters = random.Random(5), 'aB3_-'
        def word(size):
            return ''.join(dice.choice(letters) for _ in range(size))
        known = [('exact value of X', 'made-up-value-1')]
        makers = [lambda: 'gsk' + '_' + word(24).replace('_', 'a').replace('-', 'b'), lambda: 'AIza' + word(33), lambda: 'api_key = "' + word(14) + '"',
                  lambda: 'token: "{env:MY_NAME}"', lambda: 'chat_id=-' + '1234567', lambda: 'one' + '@' + 'two.org', lambda: 'x' + '@' + 'example.com',
                  lambda: '-----BEGIN ' + 'PRIVATE KEY-----', lambda: 'made-up-value-1', lambda: 'made-up-value-12', lambda: 'password', lambda: '"', lambda: '=',
                  lambda: 'plain words', lambda: 'é', lambda: '12345678' + ':AA' + word(33)]
        ends = ['\n', '\r\n', ' ', '', '\x0b', '\x0c', '\x1c', '\x85', '\u2028', ',']
        hits = 0
        for _ in range(3000):
            text = ''.join(dice.choice(makers)() + dice.choice(ends) for _ in range(dice.randint(1, 5)))
            before = line_by_line(text, known)
            self.assertEqual(guard.scan_text(text, known), before, repr(text))
            hits += bool(before)
        self.assertTrue(500 < hits < 2900, hits)


class OnePass(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.live = self.root / 'exported_content/products'
        (self.live / 'a pack').mkdir(parents=True)
        (self.live / 'a pack/one.txt').write_text('one')
        (self.live / 'two.bin').write_bytes(os.urandom(200000))
        memory_growth.database(self.root / 'agent_data.db', 0.1)
        db_crypt.encrypt(str(self.root / 'agent_data.db'), str(self.root / 'agent_data.db.enc'), environ=ENV)
        self.locked = self.root / 'products.tar.gz.enc'
        db_crypt.pack_products(str(self.live), str(self.locked), environ=ENV)

    def bad(self, **more):
        with self.assertRaises(backup_check.BackupError):
            backup_check.verify(self.root, ENV, **more)

    def test_good_and_every_difference(self):
        self.assertTrue(backup_check.verify(self.root, ENV))
        (self.live / 'two.bin').write_bytes(b'other')
        self.bad()
        self.assertTrue(backup_check.verify(self.root, ENV, compare_products=False))
        db_crypt.pack_products(str(self.live), str(self.locked), environ=ENV)
        (self.live / 'three.txt').write_text('new')
        self.bad()
        (self.live / 'three.txt').unlink()
        (self.live / 'a pack/one.txt').unlink()
        self.bad()

    def test_damage_anywhere(self):
        good = self.locked.read_bytes()
        for at in (5, 40, len(good) // 2, len(good) - 40, len(good) - 1):
            changed = bytearray(good)
            changed[at] ^= 1
            self.locked.write_bytes(changed)
            self.bad(compare_products=False)
        for size in (len(good) - 16, len(good) // 2 // 16 * 16, 32):
            self.locked.write_bytes(good[:size])
            self.bad(compare_products=False)
        self.locked.write_bytes(good)
        with self.assertRaises(db_crypt.CryptError):
            db_crypt.compare_products(str(self.locked), environ={'DB_KEY': 'wrong'})

    def test_unsafe_names(self):
        import io
        import tarfile
        for name, kind in (('../out.txt', tarfile.REGTYPE), ('/etc/x', tarfile.REGTYPE), ('link', tarfile.SYMTYPE)):
            plain = self.root / 'bad.tar.gz'
            with tarfile.open(plain, 'w:gz') as out:
                entry = tarfile.TarInfo(name)
                entry.type, entry.size, entry.linkname = kind, 1 if kind == tarfile.REGTYPE else 0, 'two.bin'
                out.addfile(entry, io.BytesIO(b'x'))
            db_crypt._openssl('encrypt', str(plain), str(self.locked), ENV['DB_KEY'])
            with self.assertRaises(db_crypt.CryptError):
                db_crypt.compare_products(str(self.locked), environ=ENV)


if __name__ == '__main__':
    unittest.main()
