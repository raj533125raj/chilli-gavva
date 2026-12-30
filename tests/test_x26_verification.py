"""Verification paste validates whole tags and waits for live bytes, using no real server."""
import os
from unittest.mock import patch
import tests.test_x26_site_probe as x26_site_probe_tests
from tests.test_x26_site_probe import NOW
from tests.only_own import only_own_tests
import gumroad_autolist as auto
import google_verification as v
import verification_paste as paste
import site_health
import unittest
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


@only_own_tests
class Verification(x26_site_probe_tests.Probe):
    def test_strict_parser_rejects_other_tags_and_ambiguous_bare_values(self):
        for value in ('passwordexample', '<meta name="other" content="publiccode">',
                      '<meta name="google-site-verification" content="publiccode"><script>x</script>',
                      '<meta name="google-site-verification" name="other" content="publiccode">',
                      '<meta name="google-site-verification" content="publiccode" onload="x">'):
            self.assertIsNone(paste.extract(value), value)
        self.assertEqual(paste.extract('publiccode', 'google'), ('google', 'publiccode'))
        self.assertEqual(paste.extract('<meta content="'+'AB'*16+'" name="msvalidate.01"/>'), ('bing', 'AB'*16))

    def call(self, text):
        import telegram_inbox
        with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(int('1234' '5678')), 'CHILLI_TEST': '1'}), patch('listed_site.prepare'), patch('site_seo.request') as request:
            ok, reply = telegram_inbox.call_plugins(text, 'TEST', int('1234' '5678'), self.db, now=NOW)
        self.assertTrue(ok)
        return reply

    def test_paste_saves_builds_and_waits_for_live_tag_then_notifies_once(self):
        reply = self.call('<meta name="google-site-verification" content="public-code-example">')
        self.assertEqual(auto.get(v.KEY, '', self.db), 'public-code-example')
        self.assertNotIn('Ippudu', reply['text'])
        with patch('message_diet.enqueue') as send:
            site_health.probe(self.db, NOW, lambda u: (200, '<head>'+v.meta(self.db)+'</head>'))
            notices = [c.args[0] for c in send.call_args_list if 'Ippudu Google' in c.args[0]]
            self.assertEqual(len(notices), 1)
            self.assertIn(paste.LINKS['google'], notices[0])
            site_health.probe(self.db, NOW, lambda u: (200, '<head>'+v.meta(self.db)+'</head>'))
            self.assertEqual(len([c for c in send.call_args_list if 'Ippudu Google' in c.args[0]]), 1)

    def test_bing_whole_tag_and_bare_code_after_prompt(self):
        self.call('<meta name="msvalidate.01" content="'+'AB'*16+'">')
        self.assertEqual(auto.get(v.BING_KEY, '', self.db), 'AB'*16)
        auto.put('setup_verification_engine', 'google', self.db)
        self.call('another-public-code')
        self.assertEqual(auto.get(v.KEY, '', self.db), 'another-public-code')
        self.assertEqual(auto.get('setup_verification_engine', '', self.db), '')

    def test_explicit_command_also_rejects_wrong_meta_tag(self):
        import tg_site
        text = tg_site.verify(['google', '<meta name="description" content="publiccode">'], {'db_path': self.db})
        self.assertIn('verification meta tag', text)
        self.assertFalse(auto.get(v.KEY, '', self.db))
