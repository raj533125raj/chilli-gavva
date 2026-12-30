"""The short card loses no fact: what does not fit waits behind the button, word for word."""
import tempfile
import unittest
from pathlib import Path

import phone_edge


class NothingLost(unittest.TestCase):
    def test_every_word_is_on_the_card_or_behind_the_button(self):
        texts = ['Head line\n' + '\n'.join(f'row{n} value{n}' for n in range(30)) + '\nNext: /status',
                 'Books: ' + ', '.join(f'title{n} name{n}' for n in range(25)) + '\nNext: /status',
                 'One very long sentence. ' + ' '.join(f'word{n}' for n in range(300)) + '\nNext: /status']
        for text in texts:
            with tempfile.TemporaryDirectory() as folder:
                db, sent = str(Path(folder) / 'a.db'), []
                phone_edge.begin('/x', lambda said, buttons, keyboard, sent=sent: sent.append(said) or True, db)
                phone_edge.current().text(text)
                phone_edge.end()
                seen = '\n'.join(sent) + '\n' + phone_edge.waiting(db)
            self.assertLessEqual(len(sent[0].split('\n')), phone_edge.LINES + 1)
            self.assertEqual({w.strip(',.:') for w in text.split('\nNext:')[0].split()} - {w.strip(',.:') for w in seen.split()}, set())


if __name__ == '__main__':
    unittest.main()
