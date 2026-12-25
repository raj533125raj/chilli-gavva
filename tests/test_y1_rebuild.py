"""Path G: the robot back from one copy, an empty repository and the key."""
from pathlib import Path
import sqlite3
import subprocess
from unittest import mock

import memory_chat
import memory_code
import state_store as store
from scripts import db_crypt
from tests.test_y1_copies import Base, DAY, KEY
from tools import memory_copy, memory_rebuild
from tools.memory_world import FakeGitHub


class Back(Base):
    def setUp(self):
        super().setUp()
        self.plain, products = self.side / 'plain.db', self.side / 'made'
        with sqlite3.connect(self.plain) as conn:
            conn.execute('CREATE TABLE sales (n)')
            conn.execute('INSERT INTO sales VALUES (7)')
        products.mkdir()
        (products / 'book.txt').write_text('a pack')
        self.save(mode='git')
        # The same pair again, now really encrypted, in the repository and in its release.
        env = {'DB_KEY': KEY, 'DB_SQUEEZE': '1'}
        db_crypt.encrypt(str(self.plain), str(self.database), environ=env)
        db_crypt.pack_products(str(products), str(self.archive), environ=env)
        store.prepare_save(self.root, self.client)
        self.git('add', '-Af')
        self.git('commit', '-qm', 'real pair')
        self.empty = self.side / 'new.git'
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(self.empty)], check=True)

    def back(self, copy, client=None, key=KEY):
        return memory_rebuild.rebuild(copy, self.side / 'back', key, str(self.empty), client, say=lambda words: None)

    def proof(self, client=None):
        """A fresh machine clones the new repository and opens what the robot knew."""
        clone = self.side / 'clone'
        subprocess.run(['git', 'clone', '-q', str(self.empty), str(clone)], check=True)
        self.assertEqual((clone / 'robot.py').read_text(), 'print(1)\n')
        store.restore_archive(clone, client)
        db_crypt.decrypt(str(clone / store.DATABASE), str(self.side / 'open.db'), environ={'DB_KEY': KEY})
        with sqlite3.connect(self.side / 'open.db') as conn:
            self.assertEqual(conn.execute('SELECT n FROM sales').fetchall(), [(7,)])
        db_crypt.unpack_products(str(clone / store.ARCHIVE), str(self.side / 'unpacked'), environ={'DB_KEY': KEY})
        self.assertEqual([p.read_text() for p in (self.side / 'unpacked').rglob('book.txt')], ['a pack'])

    def test_from_the_mac_copy_with_a_new_release(self):
        copy, _new = memory_copy.take(self.public, self.side / 'backup', now=DAY)
        fresh = store.GitHub('owner/new', 'sample-token', FakeGitHub(self.side / 'hub2'))
        times = self.back(copy, fresh)
        self.assertEqual(list(times)[-1], 'sent')
        self.proof(fresh)

    def test_from_the_mac_copy_without_any_release(self):
        copy, _new = memory_copy.take(self.public, self.side / 'backup', now=DAY)
        self.back(copy)
        self.proof()

    def test_from_the_pieces_in_the_chat(self):
        chat = self.side / 'chat'
        chat.mkdir()

        def telegram(path, name, caption):
            (chat / name).write_bytes(Path(path).read_bytes())
            return True
        memory_chat.switch(True, self.db)
        with mock.patch.object(memory_chat, 'PIECE', 100):
            memory_chat.send_due(telegram, self.root, self.db, DAY, self.client, sleep=lambda s: None)
        lost = next(p for p in chat.iterdir() if '.part-002' in p.name)
        kept = lost.read_bytes()
        lost.unlink()
        with self.assertRaisesRegex(memory_rebuild.Stop, 'missing'):
            self.back(chat)
        lost.write_bytes(kept)
        self.back(chat)
        self.proof()

    def test_what_is_refused(self):
        copy, _new = memory_copy.take(self.public, self.side / 'backup', now=DAY)
        with self.assertRaisesRegex(memory_rebuild.Stop, 'does not open'):
            self.back(copy, key='a wrong key')
        with self.assertRaisesRegex(memory_rebuild.Stop, 'worthless'):
            self.back(copy, key='')
        self.git('push', '-q', str(self.empty), 'HEAD:main')
        with self.assertRaisesRegex(memory_rebuild.Stop, 'not empty'):
            self.back(copy)

    def test_a_name_that_leaves_the_folder_is_refused(self):
        import io
        import tarfile
        bad = self.side / 'bad.tar.gz'
        with tarfile.open(bad, 'w:gz') as out:
            entry = tarfile.TarInfo('../outside.txt')
            entry.size = 1
            out.addfile(entry, io.BytesIO(b'x'))
        with self.assertRaises(ValueError):
            memory_code.unpack(bad, self.side / 'back')
        self.assertFalse((self.side / 'outside.txt').exists())
