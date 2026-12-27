"""V5-F: /help in pages by topic, search, one spoken sentence for every command, always under Telegram's limit."""
import unittest

import owner_lines_check
import tg_menu
import today_menu as menu


class Help(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = tg_menu.collect_all_commands()

    def check(self, page):
        text = page['text']
        self.assertLessEqual(len(text), 4096)
        self.assertLessEqual(len(text.splitlines()), 15, text)
        self.assertEqual(sum(x.startswith('Next:') for x in text.splitlines()), 1, text)
        self.assertTrue(text.splitlines()[-1].startswith('Next:'), text)
        return text

    def test_every_command_has_one_spoken_sentence(self):
        have = {r['cmd'] for r in self.rows}
        self.assertEqual(sorted(have - set(menu.SAY)), [])
        self.assertEqual(sorted(set(menu.SAY) - have), [])
        bad = [(c, p) for c, (_t, say) in menu.SAY.items() for p in owner_lines_check.problems(say)]
        self.assertEqual(bad, [])
        self.assertLessEqual(max(len(say) for _t, say in menu.SAY.values()), 60)
        self.assertEqual(len({say for _t, say in menu.SAY.values()}), len(menu.SAY))
        self.assertTrue({t for t, _s in menu.SAY.values()} <= set(menu.TOPICS))

    def test_a_dozen_everyday_commands_first(self):
        text = self.check(menu.page('', self.rows))
        self.assertEqual([x.split(' — ')[0] for x in text.splitlines()[1:13]], list(menu.FIRST))

    def test_every_command_is_on_a_topic_page(self):
        seen = set()
        for topic in menu.TOPICS:
            number = 1
            while True:
                page = menu.page(f'{topic} {number}', self.rows)
                text = self.check(page)
                seen |= {x.split(' — ')[0] for x in text.splitlines() if x.startswith('/')}
                number += 1
                if f'/help {topic} {number}' not in text:
                    break
        self.assertEqual(seen, {r['cmd'] for r in self.rows})

    def test_search(self):
        text = self.check(menu.page('pinterest', self.rows))
        self.assertTrue(text.startswith('/pinterest'))
        self.assertIn('/pins', text)
        self.assertIn('/refund', self.check(menu.page('dabbu tirigi', self.rows)))
        self.assertTrue(self.check(menu.page('/sales', self.rows)).startswith('/sales'))
        self.assertIsNone(menu.page('zzzzqq', self.rows))

    def test_a_hundred_more_commands_with_long_texts_still_fit(self):
        rows = self.rows + [{'cmd': f'/new{i}', 'words': [f'word{i}'], 'category': 'Sell', 'help_te': 'chala podugu maata ' * 40} for i in range(100)]
        for words in ('', 'ammakam', 'ammakam 5', 'ammakam 99', 'new', 'new7', 'maata'):
            self.check(menu.page(words, rows))

    def test_through_the_plugin(self):
        for text in ('/help', '/help pinterest', '/help ammakam 2', 'help drafts', '/help zzzzqq'):
            self.assertIn('Next:', tg_menu.handle(text, {'chat_id': '1'})['text'])
        self.assertIn('/today — ', tg_menu.handle('/help', {'chat_id': '1'})['text'])


if __name__ == '__main__':
    unittest.main()
