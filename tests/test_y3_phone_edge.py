"""One short card per answer: nothing lost, copy texts whole, a Next line that leads somewhere, words that bring their command."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import phone_edge
import phone_later
import phone_next
import phone_words
from owner_private import OwnerPrivateText


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db, self.sent = str(self.root / 'a.db'), []
        env = mock.patch.dict(os.environ, CHILLI_PRODUCTS_DIR=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(phone_edge._NOW.set, None)

    def answer(self, words, *texts, part=''):
        phone_edge.begin(words, lambda text, buttons, keyboard: self.sent.append((text, buttons, keyboard)) or True, self.db)
        phone_edge.by(part)
        for text in texts:
            phone_edge.current().text(*text) if isinstance(text, tuple) else phone_edge.current().text(text)
        phone_edge.end()
        return self.sent


class Card(Base):
    def test_a_short_answer_is_untouched(self):
        self.assertEqual(self.answer('/x', 'Baagundi.\nNext: /status'), [('Baagundi.\nNext: /status', None, None)])

    def test_a_long_answer_is_one_card_and_nothing_is_lost(self):
        rows = [f'line {n}' for n in range(11)]
        self.answer('/x', '\n'.join(rows[:6]) + '\nNext: /a', '\n'.join(rows[6:]) + '\nNext: /status')
        self.assertEqual(len(self.sent), 1)
        text, buttons, _keyboard = self.sent[0]
        self.assertEqual(text, 'line 0\nline 1\nline 2\nline 3\nNext: /status')
        self.assertEqual(buttons, [[('➕ Inka chupinchu (2)', 'p:more')]])
        second, more = phone_edge.more(self.db)
        self.assertEqual((second.split('\n')[0], second.split('\n')[-1], more[0][0][1]), ('line 4', 'Next: /status', 'p:more'))
        third, more = phone_edge.more(self.db)
        self.assertEqual((third.split('\n')[:3], more), (rows[8:], None))
        self.assertIsNone(phone_edge.more(self.db))

    def test_marks_walls_and_unknown_lines(self):
        self.answer('/x', '*Status*\nAI: unknown\nShop lo 5\n' + 'word ' * 200 + '\nNext: /status')
        first = self.sent[0][0]
        self.assertTrue(first.startswith('Status\nShop lo 5\n'))
        self.assertLess(len(first), 640)
        self.assertIn('AI: unknown', phone_edge.waiting(self.db))

    def test_a_list_in_one_line_gets_short_rows(self):
        self.answer('/x', 'Books: ' + ', '.join(f'{n} A Book With A Name' for n in range(9)) + '\nNext: /status')
        said = self.sent[0][0] + '\n' + phone_edge.waiting(self.db)
        self.assertTrue(all(len(line) <= phone_edge.WIDE for line in said.split('\n')), said)
        for n in range(9):
            self.assertIn(f'{n} A Book With A Name', said)
        path = 'GitHub → Settings → Secrets → Actions · a · b · c · New secret, name box, value box, save, and then come back here please'
        facts = 'Products built: 0 · Upload packs ready: 40 · Store lo pettalsina best packs (inka 16 unnayi) ikkada unnayi:'
        self.assertEqual(phone_edge.items(facts)[0], 'Products built: 0 · Upload packs ready: 40')      # two facts keep their numbers beside them
        one = '2. Sales: ' + ', '.join(['product name'] * 9)
        self.assertEqual(phone_edge.items(one), [one])                          # one numbered answer stays one line
        self.assertEqual(phone_edge.items(path), [path])                        # a way to click stays one line

    def test_texts_to_copy_stay_whole_and_come_three_at_a_time(self):
        long = 'Title\n\n' + 'A line to paste.\n' * 9
        self.answer('/listnext', *[f'{n} {long}' for n in range(6)], part='tg_listnext')
        self.assertEqual([s[0] for s in self.sent[:3]], [f'{n} {long}' for n in range(3)])
        self.assertEqual(len(self.sent), 4)
        self.assertEqual(phone_edge.more(self.db)[0], f'3 {long}')
        self.sent.clear()
        self.answer('/sell 12', long, part='tg_sell')
        self.assertEqual(self.sent[0][0], long)

    def test_buttons_keyboards_private_amounts_and_the_count(self):
        self.answer('/list', ('Draft\nNext: /status', [[('OK', 'a:1')]]), 'Two\nNext: /status')
        self.assertEqual([s[1] for s in self.sent], [[[('OK', 'a:1')]], None])
        self.sent.clear()
        many = '\n'.join(str(n) for n in range(8))
        self.answer('/x', (OwnerPrivateText(many + '\nNext: /status (answered 2 messages)'.replace(' (answered', '\n(answered')), None, [['A']]))
        text, _buttons, keyboard = self.sent[0]
        self.assertIsInstance(text, OwnerPrivateText)
        self.assertIsInstance(phone_edge.more(self.db)[0], OwnerPrivateText)
        self.assertEqual(keyboard, [['A'], ['➕ Inka chupinchu']])
        self.assertIn('(answered 2 messages)', text)

    def test_old_or_broken_rest_is_no_answer(self):
        import telegram_inbox
        for value in ('', 'x', '[]', '{"lines": ["a"], "at": 5}', '{"lines": [], "at": 99999999999}'):
            telegram_inbox.set_state(phone_edge.KEY, value, self.db)
            self.assertIsNone(phone_edge.more(self.db))


class Next(Base):
    def fix(self, words, line):
        answer = phone_edge.Answer(words, None, self.db)
        return phone_next.repair('Text\n' + line, answer).split('\n')[-1]

    def test_gaps_circles_and_steps_that_take_something_away(self):
        self.assertEqual(self.fix('/covers', 'Next: /covers <Pack number> pampandi'), 'Next: /today')        # no pack yet
        for name in ('7-a', '12-b', 'bundles'):
            (self.root / 'upload' / name).mkdir(parents=True)
        self.assertEqual(self.fix('/covers', 'Next: /covers lo chudochu.'), 'Next: /covers 12')
        self.assertEqual(self.fix('/kit', 'Next: /kit <Pack number> gumroad pampandi'), 'Next: /kit 12')
        self.assertEqual(self.fix('/autolist', 'Next: /autolist off'), 'Next: /listed')
        self.assertEqual(self.fix('/unlist', 'Next: /unlist N'), 'Next: /listed')                            # never offers to take a product away
        self.assertEqual(self.fix('/google', 'Next: /google CODE'), 'Next: Google ichina code ni /google tarvata paste cheyandi.')

    def test_a_switch_names_its_way_back(self):
        answer = lambda words, text: phone_next.repair(text, phone_edge.Answer(words, None, self.db))  # noqa: E731
        self.assertEqual(answer('/samples on', 'Plan ON\nNext: /samples off'), 'Plan ON\nNext: /samples off')
        self.assertIn('Venakki marchali ante: /site auto off', answer('/site auto on', 'Site ON\nNext: /today'))
        self.assertIn('Venakki marchali ante: /memes on', answer('/memes off', 'Memes OFF\nNext: /today'))
        self.assertNotIn('Venakki', answer('/channel on', 'Channel connect avvaledu.\nNext: /setup'))
        self.assertNotIn('Venakki', answer('/status', 'ok\nNext: /today'))

    def test_a_good_line_stays(self):
        for line in ('Next: /status — chudochu.', 'Next: repu /shoppage pampandi.', 'Next: ee step chesaka /setup', 'Next: /covers 7', 'Next: button nokkandi.'):
            self.assertEqual(self.fix('/setup' if 'setup' in line else '/x', line), line)


class Words(unittest.TestCase):
    def test_a_word_from_the_help_brings_its_command(self):
        for word, command in (('list', '/list'), ('ee roju', '/today'), ('Niyamalu', '/rules'), ('health', '/health'), ('setup', '/setup'),
                              ('post tomorrow', '/post tomorrow'), ('auto approve status', '/autoapprove status'), ('drafts?', '/list')):
            self.assertEqual(phone_words.route(word), command, word)

    def test_a_word_that_changes_something_only_names_the_command(self):
        for word, command in (('pause', '/pause'), ('aapu', '/pause'), ('start', '/resume'), ('undo', '/undo'), ('sales undo', '/sales undo')):
            found = phone_words.route(word)
            self.assertTrue(found['text'].endswith('Next: ' + command), word)

    def test_everything_else_is_left_to_the_readers(self):
        for text in ('/list', 'approve 5', 'launch checklist', 'hello andi', '', 'pack 3 files pampu'):
            self.assertIsNone(phone_words.route(text), text)


class Later(Base):
    def test_one_step_per_run_and_a_broken_step_does_not_come_back(self):
        done = []

        def broken(db, products, now):
            done.append('bad')
            raise OSError('x')
        with mock.patch.dict(phone_later.STEPS, {'bad': broken, 'good': lambda db, products, now: done.append('good')}):
            phone_later.ask(['bad', 'good', 'bad', 'nobody'], self.db)
            with self.assertRaises(OSError):
                phone_later.run(self.db)
            self.assertEqual(phone_later.run(self.db), 'good')
            self.assertEqual(phone_later.run(self.db), '')
        self.assertEqual(done, ['bad', 'good'])


class Ready(Base):
    def test_the_memory_forgets_when_a_file_changes_and_waits_when_time_is_up(self):
        import phone_ready
        import sell_ready
        pack = self.root / 'upload' / '3-a'
        pack.mkdir(parents=True)
        (pack / 'listing.txt').write_text('Title: A')
        calls = []

        def look(path, marketing=None):
            calls.append(path.name)
            return {'pack_name': path.name, 'title': 'A', 'status': 'SELLABLE', 'score': 80, 'top_fixes': [], 'checks': {'big': 1}}
        with mock.patch.object(sell_ready, 'evaluate_pack', look):
            for _ in range(2):
                found, late = phone_ready.evaluations([pack], None, self.db)
            self.assertEqual((calls, late, found[0]['score']), (['3-a'], 0, 80))
            (pack / 'listing.txt').write_text('Title: Another')
            self.assertEqual(phone_ready.evaluations([pack], None, self.db, budget=-1), ([None], 1))
            phone_ready.evaluations([pack], None, self.db)
        self.assertEqual(calls, ['3-a', '3-a'])


if __name__ == '__main__':
    unittest.main()
