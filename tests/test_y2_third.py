"""Y2 endless list: small wrong changes that no test noticed, last ones of the second list and the third list (docs/Y2-MUTANTS.md)."""
import base64
import sqlite3
import unittest
from unittest import mock

import llm_provider_state
import notify
import prompt_guard
import selltest_site
import upload_pack
from tests.test_y2_second_shop import Folder, NOW


class LastOfTheSecondList(Folder):
    def test_nothing_to_send_is_an_empty_text(self):
        self.assertEqual(notify._scrub_outgoing(None), '')

    def test_a_wrong_shop_link_is_refused_with_its_reason(self):
        with self.assertRaises(ValueError):
            selltest_site.tracked_link('http://example.com/l/x', 'somewhere')

    def test_three_good_tags_get_no_fourth_from_the_title(self):
        self.assertEqual(upload_pack._clean_tags(['alpha', 'beta', 'gamma'], 'Water Garden Notes')[:3], ['alpha', 'beta', 'gamma'])
        self.assertEqual(len(upload_pack._clean_tags(['alpha', 'beta', 'gamma'], 'Water Garden Notes')), 3)
        self.assertGreaterEqual(len(upload_pack._clean_tags(['alpha', 'beta'], 'Water Garden Notes')), 3)

    def test_only_a_text_that_hides_bytes_counts_as_hidden(self):
        hidden = base64.b64encode(bytes(range(128, 164))).decode()
        self.assertTrue(prompt_guard._is_base64_blob(hidden))
        self.assertFalse(prompt_guard._is_base64_blob('a' * 47))
        plain = base64.b64encode(b'aaaaaa' * 6).decode()                      # readable, only letters, both cases
        self.assertEqual(prompt_guard._is_base64_blob(plain), any(c.isdigit() for c in plain))

    def test_a_damaged_note_book_gives_no_extra_question_to_a_dead_provider(self):
        def broken(path):
            raise sqlite3.DatabaseError('damaged')
        self.patches((llm_provider_state, 'cloudflare_long_failure', lambda *a: True), (llm_provider_state, '_connection', broken))
        for recovery in (True, False):
            self.assertIs(llm_provider_state.weekly_probe_allowed('Cloudflare', self.db, now=NOW.timestamp(), recovery=recovery), False)


if __name__ == '__main__':
    unittest.main()
