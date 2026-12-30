"""A change that does not fit is refused, also when the work folder lies inside somebody else's git repository."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import coder
import guardrails
import improver

BAD = ("diff --git a/mod.py b/mod.py\n--- a/mod.py\n+++ b/mod.py\n@@ -1 +1 @@\n"
       "-def f(): return 999\n+def f(): return 2\n")


class InsideAnotherRepository(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.home)], check=True, capture_output=True)
        self.source = self.home / 'work' / 'src'
        self.source.mkdir(parents=True)
        (self.source / 'mod.py').write_text('def f(): return 1\n')
        self.db = str(self.home / 'x.db')

    def test_a_new_idea_that_does_not_fit_is_not_proposed(self):
        with mock.patch.object(coder, 'validate_patch', return_value=(True, '')):
            answer = coder.propose('better f', ['mod.py'], lambda prompt: BAD, self.db, str(self.source))
        self.assertFalse(answer['ok'])
        self.assertIn('does not apply', answer['why'])

    def test_an_approved_change_that_does_not_fit_is_not_tested_as_if_it_did(self):
        proposals = self.home / 'proposals'
        proposals.mkdir()
        number = guardrails.request_approval('code_patch', 't', BAD, db_path=self.db)
        (proposals / f'proposal-{number}.diff').write_text(BAD)
        guardrails.decide(number, True, self.db)
        with mock.patch.object(improver.tempfile, 'mkdtemp', return_value=str(self.home / 'verify')):
            os.mkdir(self.home / 'verify')
            answer = improver.verify_proposal(number, self.db, str(self.source), str(proposals))
        self.assertFalse(answer['ok'])
        self.assertIn('does not apply', answer['why'])


if __name__ == '__main__':
    unittest.main()
