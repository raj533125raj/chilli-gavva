"""Y2 endless list: small wrong changes that no test noticed, last ones of the second list and the third list (docs/Y2-MUTANTS.md)."""
import base64
import sqlite3
import unittest

import llm_provider_state
import prompt_guard
import selltest_site
from tests.test_y2_second_shop import Folder, NOW


class LastOfTheSecondList(Folder):
    def test_a_wrong_shop_link_is_refused_with_its_reason(self):
        with self.assertRaises(ValueError):
            selltest_site.tracked_link('http://example.com/l/x', 'somewhere')

    def test_only_a_text_that_hides_bytes_counts_as_hidden(self):
        hidden = base64.b64encode(bytes(range(128, 164))).decode()
        self.assertTrue(prompt_guard._is_base64_blob(hidden))
        self.assertTrue(prompt_guard._is_base64_blob('abcdEFGH' * 6))          # only letters, but the bytes behind them are no text
        self.assertFalse(prompt_guard._is_base64_blob('a' * 47))
        self.assertFalse(prompt_guard._is_base64_blob(base64.b64encode(b'Man' * 12).decode()))      # readable words, letters only: a long word

    def test_a_damaged_note_book_gives_no_extra_question_to_a_dead_provider(self):
        def broken(path):
            raise sqlite3.DatabaseError('damaged')
        self.patches((llm_provider_state, 'cloudflare_long_failure', lambda *a: True), (llm_provider_state, '_connection', broken))
        for recovery in (True, False):
            self.assertIs(llm_provider_state.weekly_probe_allowed('Cloudflare', self.db, now=NOW.timestamp(), recovery=recovery), False)


if __name__ == '__main__':
    unittest.main()
