"""The real Telegram loader accepts only public verification codes from the owner."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import google_verification as google
import listed_site
import site_builder
import telegram_inbox as inbox
import tg_google
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.free_planners())     # the website is built here, its free PDFs are not the question


class SearchConsole(unittest.TestCase):
    def test_owner_command_real_loader_writes_home_head_and_meta_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);db=str(root/'robot.db');products=root/'products'
            chat=str(int('1234' '5678'))
            ctx={'db_path':db,'products_dir':str(products),'chat_id':chat}
            with patch.dict(os.environ, TELEGRAM_CHAT_ID=chat), patch.object(inbox,'build_plugin_ctx',return_value=ctx):
                handled, reply=inbox.call_plugins('/google SearchConsolePublicFixture_Only','unused',chat,db_path=db)
            self.assertTrue(handled);self.assertIn('Pages',reply['text'])
            site=products/'listed-site'
            page=(site/'index.html').read_text()
            self.assertIn('SearchConsolePublicFixture_Only',page.split('</head>')[0])
            self.assertTrue((site/'google-site-verification.html').is_file())
            with patch.dict(os.environ,GITHUB_ACTOR='github-actions[bot]'):
                site_builder.build(db,site,products)
            self.assertTrue((site/'google-site-verification.html').is_file())
            self.assertIn('google-site-verification',(site/'index.html').read_text())

    def test_non_owner_and_markup_cannot_change_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db');ctx={'db_path':db,'chat_id':'stranger'}
            with patch.dict(os.environ,TELEGRAM_CHAT_ID=str(int('1234' '5678'))):
                self.assertIsNone(tg_google.handle('/google anything_public',ctx))
            for value in ('<script>bad</script>', 'bad/value', 'gsk_'+'x'*24, 'short'):
                with self.assertRaises(ValueError):google.set_code(value,db)
            self.assertEqual(google.meta(db),'')

    def test_guide_explains_real_verification_and_sitemap(self):
        with tempfile.TemporaryDirectory() as temp:
            text=google.guide(str(Path(temp)/'robot.db'))
        for word in ('URL prefix','HTML tag','Verify','sitemap.xml'):
            self.assertIn(word,text)
        doc=(Path(__file__).resolve().parents[1]/'docs/GOOGLE-SEARCH-TENGLISH.md').read_text()
        self.assertIn('/google CODE',doc);self.assertIn('support.google.com',doc)
