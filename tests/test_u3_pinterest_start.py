"""U3-D: /pinterest start: four short steps, a pasted claim tag, then one feed for each board."""
import os
from unittest.mock import patch

import google_verification as gv
import gumroad_autolist as auto
import owner_todo
import pin_factory
import pin_words
import pinterest_rss
import site_launch_check
import site_health
import tg_pinterest
import verification_paste as paste
import tests.test_x26_site_probe as x26_site_probe_tests
from tests.test_x26_site_probe import NOW
from tests.only_own import only_own_tests
import unittest
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.free_planners())     # the website is built here, its free PDFs are not the question


CODE = '0123456789abcdef' * 2
TAG = f'<meta name="p:domain_verify" content="{CODE}"/>'
OWNER = int('1234' '5678')


@only_own_tests
class Start(x26_site_probe_tests.Probe):
    def call(self, text):
        import telegram_inbox
        with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(OWNER), 'CHILLI_TEST': '1'}), patch('listed_site.prepare'), \
                patch('site_seo.auto_on', return_value=True), patch('site_seo.request') as self.request:
            ok, reply = telegram_inbox.call_plugins(text, 'TEST', OWNER, self.db, now=NOW)
        self.assertTrue(ok)
        lines = reply['text'].splitlines()
        self.assertLessEqual(len(lines), 5, reply['text'])
        self.assertEqual([n for n, l in enumerate(lines) if l.startswith('Next:')], [len(lines) - 1], reply['text'])
        return reply

    def live(self):
        with patch('message_diet.enqueue') as send:
            site_health.probe(self.db, NOW, lambda u: (200, '<head>' + gv.metas(self.db) + '</head>'))
        return [c.args[0] for c in send.call_args_list if 'Pinterest' in c.args[0]]

    def test_the_whole_way(self):
        self.assertIn('1/4', self.call('/pinterest start')['text'])
        self.assertIn('2/4', self.call('Pinterest done business')['text'])
        self.call(TAG)
        self.assertTrue(self.request.called)                       # the publish is asked for at once
        self.assertIn(TAG.replace('/>', '>'), gv.metas(self.db))
        self.assertIn('live kaaledu', self.call('/pinterest start')['text'])
        self.assertIn('live kaaledu', self.call('Pinterest done claim')['text'])      # an early button skips nothing
        told = self.live()
        self.assertEqual(len(told), 1)
        self.assertIn('Verify nokkandi', told[0])
        self.assertEqual(self.live(), [])
        self.assertIn('Verify', self.call('/pinterest start')['text'])
        self.assertIn('inka open avvatledu', self.call('Pinterest done claim')['text'])
        rows = [dict(board=b, name=n, url=f'https://x.example/boards/{b}.xml', items=2) for b, (n, _a) in pin_words.BOARDS.items()]
        auto.put(pin_factory.PAGES_KEY, dict(feeds=rows), self.db)
        auto.put(pinterest_rss.LIVE_KEY, [r['url'] for r in rows], self.db)
        reply = self.call('/pinterest start')
        for n, row in enumerate(rows, 1):
            self.assertIn(f'board {n}/6', reply['text'])
            self.assertIn('Copy: ' + row['url'], reply['text'])
            self.assertIn(row['name'], reply['text'])
            reply = self.call(reply['keyboard']['inline_keyboard'][0][-1]['callback_data'])
        self.assertIn('4/4 ✅', reply['text'])
        self.assertIn(('pinsrss', 'connect'), owner_todo._done(self.db))
        self.assertTrue(all(done for _k, done in tg_pinterest.progress(self.db)))

    def test_wrong_tags_get_a_plain_answer_and_save_nothing(self):
        for text in ('<meta name="p:domain_verify" content="">', '<meta name="p:domain_verify"', 'pinterest-0123abcd.html',
                     TAG + '<script>x</script>'):
            self.assertIn('full Pinterest tag kaadu', self.call(text)['text'])
        self.assertEqual(gv.pinterest_meta(self.db), '')

    def test_the_same_tag_again_and_a_new_tag(self):
        self.call(TAG)
        self.assertIn('already save', self.call(TAG)['text'])
        self.live()
        self.assertIn('already site lo LIVE', self.call(TAG)['text'])
        self.call('Pinterest done claim')
        self.call(TAG.replace('0123', '9999'))
        self.assertIn('9999', gv.pinterest_meta(self.db))
        self.assertFalse(dict(tg_pinterest.progress(self.db))['claim'])

    def test_other_tags_are_untouched_and_strangers_get_nothing(self):
        self.assertEqual(paste.extract('<meta name="google-site-verification" content="publiccode">'), ('google', 'publiccode'))
        self.assertEqual(paste.extract(TAG), ('pinterest', CODE))
        with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(OWNER)}):
            self.assertIsNone(tg_pinterest.handle('/pinterest start', {'chat_id': 5, 'db_path': self.db}))

    def test_live_tags_reads_the_pinterest_tag(self):
        gv.set_pinterest(CODE, self.db)
        self.assertEqual(site_launch_check.live_tags('https://x', lambda u: (200, '<head>' + gv.metas(self.db) + '</head>'), self.db),
                         {'pinterest': 'live'})


if __name__ == '__main__':
    import unittest
    unittest.main()
