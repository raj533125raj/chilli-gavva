"""Nothing lost, nothing twice, and only he: random days, dead runs, and 25 ways somebody else (or something odd) reaches the inbox."""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import phone_outbox
import telegram_inbox as inbox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
ME, OTHER, GROUP = int('4242' '4242'), int('9999' '1111'), -int('1001' '2222')


def cases(aid):
    """(what happens, the update). Nobody is answered and nothing changes in any of them."""
    said = lambda chat, who=None, **more: {'message': {'message_id': 1, 'date': 1, 'chat': {'id': chat}, 'from': {'id': who or chat}, **(more or {'text': f'/approve {aid}'})}}  # noqa: E731
    press = lambda chat, data, who=None: {'callback_query': {'id': 'q', 'data': data, 'from': {'id': who or chat}, 'message': {'message_id': 1, 'chat': {'id': chat}}}}  # noqa: E731
    return [
        ('another person sends /approve', said(OTHER)), ('another person asks for the sales', said(OTHER, text='sales entha')), ('another person says "avunu" while a yes is owed', said(OTHER, text='avunu')),
        ('another person sends /pause', said(OTHER, text='/pause')), ('another person sends /start with a payload', said(OTHER, text='/start ap_MQ')), ('another person sends a link', said(OTHER, text='https://example.com/x')),
        ('another person sends a photo', said(OTHER, photo=[{'file_id': 'x'}], caption='idi enti')), ('another person sends a voice note', said(OTHER, voice={'file_id': 'x', 'duration': 2})),
        ('another person sends a file', said(OTHER, document={'file_id': 'x', 'file_name': 'a.pdf'})), ('another person writes "vachesanu"', said(OTHER, text='vachesanu')),
        ('the owner himself writes in a group', said(GROUP, ME)), ('a stranger writes in a group', said(GROUP, OTHER)), ('a stranger edits a message', {'edited_message': {**said(OTHER)['message'], 'edit_date': 5}}),
        ('a post in a channel', {'channel_post': said(GROUP)['message']}), ('an Approve button pressed in another chat', press(OTHER, f'a:{aid}')), ('a forwarded button pressed in a group', press(GROUP, f'a:{aid}', ME)),
        ('a yes button pressed by a stranger', press(OTHER, 'yes:0000')), ('a page button pressed by a stranger', press(OTHER, 'p:more')), ('a family button pressed by a stranger', press(OTHER, 'go:/week')),
        ('a button without its message', {'callback_query': {'id': 'q', 'data': f'a:{aid}', 'from': {'id': OTHER}}}), ('a message without a chat', {'message': {'message_id': 1, 'text': f'/approve {aid}'}}),
        ('a chat number that only begins like his', said(int(str(ME) + '1'))), ('his number with a minus (a changed chat)', said(-ME)), ('an inline question of a stranger', {'inline_query': {'id': 'q', 'query': 'sales', 'from': {'id': OTHER}}}),
        ('somebody adds the bot to a group', {'my_chat_member': {'chat': {'id': GROUP, 'type': 'group'}, 'from': {'id': OTHER}, 'new_chat_member': {'status': 'member', 'user': {'id': 1}}}}),
    ]


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db, self.sent, self.away = str(Path(folder.name) / 'a.db'), [], False
        for patched in (mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=str(ME), CHILLI_PRODUCTS_DIR=folder.name), mock.patch.object(inbox, '_call', self.call),
                        mock.patch.object(inbox, 'acknowledge_update', lambda *a: True)):
            patched.start()
            self.addCleanup(patched.stop)
        self.aid = guardrails.request_approval('public_draft', 'Reading Log', '{}', db_path=self.db)

    def call(self, _token, method, params, **_k):
        if self.away:
            return None
        if method != 'answerCallbackQuery':
            self.sent.append(params.get('text', method))
        return {'ok': True, 'result': {}}

    def run_with(self, *updates):
        rows = [dict(update_id=int(inbox.get_state('update_offset', '1', self.db)) + n, **u) for n, u in enumerate(updates)]
        with mock.patch.object(inbox, 'fetch_updates', return_value=rows):
            return inbox.process_updates('1:x', str(ME), self.db)

    def mine(self, text):
        return {'message': {'message_id': 1, 'chat': {'id': ME}, 'text': text}}


class OnlyHe(Base):
    def state(self):
        with sqlite3.connect(self.db) as conn:
            names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            return {n: [r for r in conn.execute(f'SELECT * FROM "{n}"').fetchall() if r[0] != 'update_offset'] for n in names if conn.execute(f'SELECT 1 FROM "{n}" LIMIT 1').fetchone()}

    def test_twenty_five_cases_nothing_is_told_and_nothing_is_done(self):
        self.run_with(self.mine('robot ni aapu'))                         # a yes is owed: the most dangerous moment
        rows = cases(self.aid)
        self.assertEqual(len(rows), 25)
        for name, update in rows:
            with self.subTest(name):
                self.sent.clear()
                before = self.state()
                self.run_with(update)
                self.assertEqual(self.sent, [])
                after = self.state()
                self.assertEqual({k: v for k, v in after.items() if v != before.get(k)}, {})
        self.assertFalse(guardrails.is_paused(self.db))

    def test_the_table_in_the_docs_is_this_list(self):
        text = (ROOT / 'docs' / 'Y3-ONLY-HE.md').read_text()
        for name, _update in cases(1):
            self.assertIn(f'| {name} |', text)


class Unfinished(Base):
    def test_an_answer_telegram_did_not_take_comes_with_the_next_run_once(self):
        self.away = True
        self.run_with(self.mine('/list'))
        self.assertEqual(self.sent, [])
        self.away = False
        self.run_with()
        self.assertEqual(len(self.sent), 1)
        self.assertTrue(self.sent[0].startswith(phone_outbox.LATE))
        self.run_with()
        self.assertEqual(len(self.sent), 1)

    def test_a_run_that_died_answers_a_question_but_never_repeats_an_action(self):
        class Killed(BaseException):
            pass
        for words, wanted in (('drafts', 'drafts mee kosam'), (f'/approve {self.aid}', 'madhyalo robot aagindi')):
            import phone_edge
            with mock.patch.object(inbox, 'handle_command', side_effect=Killed), self.assertRaises(Killed):
                phone_edge_end = phone_edge.end
                with mock.patch.object(phone_edge, 'end', side_effect=lambda: phone_edge._NOW.set(None)):
                    self.run_with(self.mine(words))
            phone_edge.end = phone_edge_end
            self.sent.clear()
            self.run_with()
            self.assertIn(wanted, '\n'.join(self.sent), words)
            self.assertEqual(guardrails.get_approval(self.aid, self.db)['status'], 'pending')
            self.sent.clear()
            self.run_with()
            self.assertEqual(self.sent, [])

    def test_random_days_and_the_checker_sees_when_the_net_is_missing(self):
        import phone_days
        _days, counts, problems = phone_days.life((70, 25))
        self.assertEqual(problems, [])
        self.assertGreater(counts['numbered questions'], 15)
        with mock.patch.object(phone_outbox, 'keep', lambda *a, **k: None), mock.patch.object(phone_outbox, 'broken', lambda *a: None):
            lost = [p for seed in (70, 71) for p in phone_days.life((seed, 25))[2]]
        self.assertEqual(len(lost), 2)          # in these two lives something gets lost without the net


if __name__ == '__main__':
    unittest.main()
