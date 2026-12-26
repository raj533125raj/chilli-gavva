"""Owner switch and all existing sell-day assertions with buyer-ready enabled."""
import os
from unittest.mock import patch
import tests.test_x26_setup as x26_setup_tests
from tests.only_own import only_own_tests
import gumroad_autolist as auto
import unittest
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


@only_own_tests
class Switch(x26_setup_tests.Setup):
    def test_switch_defaults_off_does_not_enable_autolist_and_changes_via_inbox(self):
        self.assertIs(auto.get('buyer_ready_on', False, self.db), False)
        self.assertIn('OFF', self.call('/buyerready')['text'])
        self.assertIn('OFF', self.call('buyerready')['text'])
        self.call('buyerready on')
        self.assertIs(auto.get('buyer_ready_on', False, self.db), False)
        self.assertIn('ON', self.call('/buyerready on')['text'])
        self.assertFalse(auto.enabled(self.db))
        self.call('/buyerready off')
        self.assertIs(auto.get('buyer_ready_on', True, self.db), False)

    def test_failed_score_filters_only_when_switch_on(self):
        from pathlib import Path
        from types import SimpleNamespace
        fake = SimpleNamespace(aid=51)
        with patch('selltest.candidates', return_value=[{'folder': '51-planner'}]), patch('listing_builder.build', return_value=fake), patch('buyer_ready.allowed', return_value=False):
            self.assertEqual(auto.choices(self.db, '/private/tmp'), [fake])
            self.call('/buyerready on')
            self.assertEqual(auto.choices(self.db, '/private/tmp'), [])


def play_day(shape, timeout, played=None):
    """One selling day with the buyer-ready switch ON; the same day again after a test timeout takes `played`."""
    import buyer_ready
    from tools.sell_rehearsal import rehearse

    def checked(folder, now=None, kind='', sample=False):
        score = buyer_ready.score(folder, now=now, kind=kind, sample=sample)
        if not score['passed']:
            print('X26 gate failure', kind, score, flush=True)
        return score['passed']
    with patch('buyer_ready.allowed', side_effect=checked):
        return rehearse(live_shape=shape, test_timeout=timeout, buyerready=True, played=played)


class SellingDays(unittest.TestCase):
    """The day with the robot's real number of packs: tests/test_y2_buyer_switch_live.py."""

    def test_normal_day_keeps_paid_and_free_listings(self):
        result = play_day(False, False)
        self.assertEqual(result['paid_listings'], 2)
        self.assertEqual(result['free_listings'], 2)


class PreviewPolicy(__import__('unittest').TestCase):
    def test_preview_packaging_cannot_hide_actual_layout_or_invalid_sample(self):
        import buyer_ready
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            packaging = {'checks': {'deep_qa': {'hard_fail': True, 'issues': [
                'Deep QA: Page number is missing or has the wrong position/total']}}}
            self.assertFalse(buyer_ready._visual(folder, packaging))
            # A flag on a full pack cannot become an accepted preview by naming it one.
            self.assertFalse(buyer_ready._visual(folder, packaging, sample=True))
            with patch('free_sample.validate', return_value=folder):
                self.assertTrue(buyer_ready._visual(folder, packaging, sample=True))
                for issue in ['Deep QA: Text outside 5mm safe margin', 'Deep QA: Page has no text and no images', 'Deep QA: unreadable PDF']:
                    broken = {'checks': {'deep_qa': {'hard_fail': True, 'issues': [issue]}}}
                    self.assertFalse(buyer_ready._visual(folder, broken, sample=True))
