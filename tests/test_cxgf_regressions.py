"""Final integration regressions found by full post-save parity."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import tg_menu
import secret_guard


class FinalRegressions(unittest.TestCase):
    def test_greeting_stays_one_card_when_plugins_grow(self):
        commands=list(tg_menu.BUILTIN_COMMANDS)+[
            dict(cmd='/extra'+str(n),category='Sell',help_te='Additional setup command details') for n in range(150)]
        with tempfile.TemporaryDirectory() as temp,patch.object(tg_menu,'collect_all_commands',return_value=commands):
            reply=tg_menu.handle('hi',{'db_path':str(Path(temp)/'robot.db')})
        pages=tg_menu.owner_reply_pages(reply['text'])
        self.assertEqual(len(pages),1)
        self.assertIn('Namaste',pages[0]);self.assertIn('/list',pages[0]);self.assertIn('/menu',pages[0])

    def test_direct_file_scan_never_decodes_encrypted_parts_or_pointer(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ('products.tar.gz.enc.parts/part-000','products.version.state-tmp'):
                path=Path(temp)/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text('gsk_'+'z'*24)
                self.assertEqual(secret_guard.scan_file(str(path)),[])
