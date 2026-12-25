"""One truthful manual profile step, no API write, with a real Done callback."""
import tests.test_x26_setup as x26_setup_tests
from tests.only_own import only_own_tests
from unittest.mock import patch
import owner_setup
import gumroad_autolist as auto


@only_own_tests
class Bio(x26_setup_tests.Setup):
    def test_bio_copy_passes_public_truth_checks_and_one_row(self):
        import cowork_gate
        import selltest_site
        import sell_ready
        for sentence in cowork_gate.sentences(owner_setup.BIO):
            self.assertEqual(cowork_gate.sentence_problems(sentence), [])
        selltest_site.public_check(owner_setup.BIO)
        self.assertFalse(sell_ready.check_money_text(owner_setup.BIO))
        auto.put('site_health', {'state': 'live'}, self.db)
        auto.put('connected_public_channel', '@example', self.db)
        with patch('gumroad_api.Client._request') as api:
            reply = self.call('/setup')
            self.assertEqual(reply['text'].count(owner_setup.BIO), 1)
            self.assertIn('https://gumroad.com/settings/profile', reply['text'])
            self.assertLessEqual(len(reply['text'].splitlines()), 5)
            self.call('Setup done bio')
            api.assert_not_called()
        self.assertFalse(any(r['key'] == 'bio' for r in owner_setup.pending(self.db)))
