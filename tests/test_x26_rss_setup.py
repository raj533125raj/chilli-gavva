"""RSS setup only exposes nonempty feeds after actual live-site evidence."""
import tests.test_x26_setup as x26_setup_tests
from tests.only_own import only_own_tests
import gumroad_autolist as auto
import owner_setup


@only_own_tests
class RssSetup(x26_setup_tests.Setup):
    def seed(self):
        auto.put('connected_public_channel', '@example', self.db)
        auto.put('setup_bio_done', True, self.db)
        auto.put('pin_rss_feeds', {'feeds': [
            {'url': 'https://example.com/pins/'+str(n)+'.xml', 'items': int(n != 0)} for n in range(5)]}, self.db)

    def test_feeds_hidden_until_live_and_empty_feeds_never_exposed(self):
        self.seed()
        self.assertNotIn('/pins/', self.call('/setup')['text'])
        auto.put('site_health', {'state': 'live'}, self.db)
        self.assertNotIn('/pins/', self.call('/setup')['text'])      # S1-G-1: site live, feeds not read yet
        import pinterest_rss
        pinterest_rss.live_check(self.db, lambda url: (200, '<rss><item></item></rss>'))
        reply = self.call('/setup')
        self.assertIn('/pins/1.xml', reply['text'])
        self.assertIn('/pins/2.xml', reply['text'])
        self.assertNotIn('/pins/0.xml', reply['text'])
        self.assertNotIn('/pins/3.xml', reply['text'])
        self.assertLessEqual(len(reply['text'].splitlines()), 5)
        self.assertIn('claimed website', reply['text'])
        reply = self.call('Setup rss 1')
        self.assertIn('/pins/3.xml', reply['text'])
        self.assertIn('/pins/4.xml', reply['text'])
        self.assertLessEqual(len(reply['text'].splitlines()), 5)
        self.assertNotIn('Next feeds', str(reply['keyboard']))

    def test_zero_items_stays_waiting_without_done_button(self):
        self.seed()
        auto.put('site_health', {'state': 'live'}, self.db)
        auto.put('pin_rss_feeds', {'feeds': [{'url': 'https://example.com/pins/empty.xml', 'items': 0}]}, self.db)
        reply = self.call('/setup')
        self.assertNotIn('keyboard', reply)
        self.assertNotIn('/pins/empty.xml', reply['text'])
