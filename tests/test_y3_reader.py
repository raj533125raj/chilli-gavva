"""How he really writes: the reader, the yes button, the ten-minute memory, several questions at once."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import phone_ask
import phone_reader
import telegram_inbox as inbox

CHAT = str(int('4242' '4242'))
ROOT = Path(__file__).resolve().parents[1]


def sentences(name='phone_sentences.txt'):
    for line in (ROOT / 'tools' / name).read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            command, text = (part.strip() for part in line.split('|', 1))
            yield command, text


class Reader(unittest.TestCase):
    def test_four_hundred_sentences(self):
        wrong, acts = [], []
        for command, text in sentences():
            found = phone_reader.read(text)
            if command == '-':
                good = not found or found[0] == 'ask'
            elif command.endswith('!'):
                good = bool(found) and found[1].split()[0] == command[:-1].split()[0]
            else:
                good = found == ('ask', command)
                if found and found[0] == 'do':
                    acts.append(text)
            if not good:
                wrong.append((command, text, found))
        self.assertLessEqual(len(wrong), 20, wrong)              # 95 of 100
        self.assertEqual(acts, [])                               # a question never becomes an action

    def test_the_other_sets_and_no_question_becomes_an_action_there(self):
        for name, least in (('phone_sentences_2.txt', .92), ('phone_sentences_3.txt', .80)):          # 3 is the exam the reader was not made for
            rows, right = list(sentences(name)), 0
            for command, text in rows:
                found = phone_reader.read(text)
                if command == '-' or not command.endswith('!'):
                    self.assertNotEqual((found or ('ask',))[0], 'do', text)
                right += found is None if command == '-' else bool(found) and found[1].split()[0] == command.rstrip('!').split()[0]
            self.assertGreaterEqual(right / len(rows), least, name)

    def test_sound_and_spoken_numbers(self):
        for one, two in (('chstnda', 'chestunda'), ('dabulu', 'dabbulu'), ('robt', 'robot')):
            self.assertEqual(phone_reader.meaning(one), phone_reader.meaning(two))
        self.assertEqual(phone_reader.numbers('rendu vandala nalugu files'.split()), [204])
        self.assertEqual(phone_reader.numbers('vanda products'.split()), [100])

    def test_texts_of_the_older_readers_stay_theirs(self):
        for text in ('/sales', 'pack 3 files pampu', 'buyer: where is my file', 'https://example.com sales', 'quiet 22-8', 'theme dark', '@mychannel', '<meta name="x">', ''):
            self.assertIsNone(phone_reader.read(text), text)


class Talk(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db, self.sent, self.count = str(Path(folder.name) / 'a.db'), [], 0
        for patched in (mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT, CHILLI_PRODUCTS_DIR=folder.name),
                        mock.patch.object(inbox, 'send_text', lambda token, chat, text, buttons=None, keyboard=None: self.sent.append((str(text), buttons)) or True),
                        mock.patch.object(inbox, '_call', lambda *a, **k: {'ok': True})):
            patched.start()
            self.addCleanup(patched.stop)
        self.ids = [guardrails.request_approval('public_draft', f'Reading Log {n}', '{}', db_path=self.db) for n in (1, 2, 3)]

    def update(self, **what):
        self.sent.clear()
        self.count += 1
        inbox.process_updates('1:x', CHAT, self.db, _worker_update=dict(update_id=self.count, **what))
        return '\n'.join(text for text, _b in self.sent)

    def say(self, text):
        return self.update(message={'message_id': 1, 'chat': {'id': int(CHAT)}, 'text': text})

    def press(self, data):
        return self.update(callback_query={'id': 'q', 'data': data, 'from': {'id': int(CHAT)}, 'message': {'message_id': 1, 'chat': {'id': int(CHAT)}}})

    def status(self, n):
        return guardrails.get_approval(self.ids[n], self.db)['status']

    def test_nothing_changes_before_the_yes_and_the_yes_counts_once(self):
        said = self.say(f'{self.ids[0]}0 ok')                                        # a draft that does not exist: still only a question
        self.assertIn('OK cheppala?', said)
        with mock.patch.object(phone_reader, 'read', return_value=('do', f'/approve {self.ids[0]}')):
            self.say('draft ok chey please')
        yes = self.sent[0][1][0][0][1]
        self.assertEqual(self.status(0), 'pending')
        self.press(yes)
        self.assertEqual(self.status(0), 'approved')
        self.assertIn('time ayipoyindi', self.press(yes))

    def test_pause_by_words(self):
        self.say('robot ni aapu')
        self.assertFalse(guardrails.is_paused(self.db))
        self.assertIn('emi marchaledu', self.say('vaddu'))
        self.say('avunu')                                                            # nothing is owed any more
        self.assertFalse(guardrails.is_paused(self.db))
        self.say('robot ni aapu')
        self.say('sales entha')
        self.say('avunu')                                                            # another question came in between
        self.assertFalse(guardrails.is_paused(self.db))
        self.say('robot ni aapu')
        self.say('avunu')
        self.assertTrue(guardrails.is_paused(self.db))

    def test_an_old_yes_and_a_strange_command_do_nothing(self):
        self.say('robot ni aapu')
        yes = self.sent[0][1][0][0][1]
        import time
        later = time.time() + 601
        with mock.patch.object(phone_ask.time, 'time', lambda: later):
            self.press(yes)
        self.assertFalse(guardrails.is_paused(self.db))
        for command in ('/kill', '/approve', '/approve 5 6', '/forget', '/pause now'):
            self.assertIsNone(phone_ask.confirm(command, self.db), command)

    def test_second_one_and_that_one(self):
        self.say('/list')
        self.assertIn(f'#{self.ids[1]}', self.say('second di'))
        self.assertIn(f'#{self.ids[1]}', self.say('adi motham cheppu'))
        self.say('/list')
        self.assertIn('3 matrame', self.say('aidodi chupinchu'))
        import time
        later = time.time() + 601
        with mock.patch.object(phone_ask.time, 'time', lambda: later):
            self.assertIsNone(phone_ask.refer('second di', self.db))

    def test_every_question_gets_its_own_line(self):
        said = self.say('sales entha? drafts enni unnayi? robot ela undi')
        lines = said.split('\n')
        self.assertEqual([line[:2] for line in lines[:3]], ['1.', '2.', '3.'])
        self.assertIn('3 draft', lines[1])
        self.assertEqual(lines[-1], 'Next: /sales')
        self.assertEqual(phone_ask.several('sales entha? robot ni aapu'), [])        # an action is never answered in a list
        self.assertEqual(phone_ask.several('sales entha'), [])

    def test_a_button_is_never_read_as_a_sentence(self):
        for label in ('🛑 Stop', '✅ Ee prices pettu', '🚫 Eppudu adagoddu', '✋ Prices ilage unchu', '▶️ Start'):
            self.assertTrue(phone_ask.is_button(label, self.db), label)
        self.assertFalse(phone_ask.is_button('Malli try 5', self.db))
        phone_ask.offer({'keyboard': [[{'text': 'Malli try 5'}], ['Stop']]}, self.db)
        phone_ask.offer([['Fix chusanu 1']], self.db)
        for label in ('Malli try 5', 'Stop', 'Fix chusanu 1'):
            self.assertTrue(phone_ask.is_button(label, self.db), label)
        for text in ('robot ni aapu', '/status', '#5 enti', 'sales'):
            self.assertFalse(phone_ask.is_button(text, self.db), text)
        self.say('/decide')
        self.assertNotIn('motham aapala', self.say('🛑 Stop'))

    def test_a_broken_reader_leaves_the_older_ones(self):
        with mock.patch.object(phone_reader, 'read', side_effect=ValueError('x')):
            self.assertTrue(self.say('robot ela undi'))


if __name__ == '__main__':
    unittest.main()
