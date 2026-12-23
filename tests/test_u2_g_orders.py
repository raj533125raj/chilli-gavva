"""U2-G/H/J: /order from the first message to 'paid', reminders, private numbers and deletion. Plays through the real plugin route."""
import datetime as dt
import sqlite3
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import order_desk
import order_read
import order_words
import secret_guard
from tests.test_u2_d_resume import PEOPLE
from tests.u2_fake_chat import Chat
from tests.u2_messages import MESSAGES

SHOP = MESSAGES[0][0]


class Commands(unittest.TestCase):
    def test_only_the_owner_and_only_order(self):
        chat = Chat(self)
        self.assertEqual(chat.say('/order ' + SHOP, chat='5'), '')
        self.assertEqual(chat.say('order something'), '')
        self.assertFalse(Path(chat.db).exists() and order_desk.every(chat.db))
        self.assertIn('Next: /order', chat.say('/orders'))

    def test_found_by_the_inbox(self):
        import telegram_inbox
        self.assertIn('tg_orders', [p.__name__ for p in telegram_inbox.discover_plugins()])

    def test_every_owner_card_is_short_and_has_one_next(self):
        chat = Chat(self)
        for text in ['/order ' + m[0] for m in MESSAGES] + ['/orders', '/order', '/order 1', '/order 99', '/order 1 answer', '/order 1 price', '/order rate 20', '/order 1 price', '/orders numbers',
                     '/order link http://x', '/order link https://example.com/me', '/order ai', '/order 1 late', '/order 1 unhappy', '/order 1 nudge', '/order 1 stop', '/order 1 forget']:
            reply = chat.say(text)
            self.assertLessEqual(len(reply.splitlines()), 5, text[:60] + '\n' + reply)
            self.assertEqual(reply.count('Next:'), 1, reply)
            self.assertTrue(reply.splitlines()[-1].startswith('Next:'), reply)

    def test_client_messages_are_clean(self):
        chat = Chat(self)
        for message, *_ in MESSAGES:
            chat.say('/order ' + message)
            self.assertIn(len(chat.texts), (1, 2))
            for text in chat.texts:
                self.assertEqual(order_words.problems(text), [], text)
                self.assertNotRegex(text, r'Next:|/order|\bkosam\b|\bpampandi\b')


class WholeOrder(unittest.TestCase):
    def test_from_first_message_to_paid(self):
        chat = Chat(self)
        self.assertIn('/order 1 answer', chat.say('/order ' + SHOP))
        self.assertIn('/order 1 build', chat.say('/order 1 answer 1. euro\n2. no'))
        chat.say('/order 1 price 40 euro')
        self.assertIn('Price: €40', chat.texts[0])
        reply = chat.say('/order 1 build')
        self.assertIn('/order 1 sent', reply)
        self.assertEqual([len(chat.photos), len(chat.texts), any(f.suffix == '.xlsx' for f in chat.files)], [1, 1, True])
        # one point that is NOT: no files leave
        chat.say('/order 1 sent')
        self.assertIn('artham kaledu', chat.say('/order 1 change add a column phone and make it sing'))
        reply = chat.say('/order 1 build')
        self.assertEqual((chat.files, chat.texts, order_desk.get(1, chat.db)['state']), ([], [], 'building'))
        self.assertIn('sing', reply)
        number = reply.split('skip ')[1].split(',')[0]
        self.assertIn('inka ready kaadu', chat.say('/order 1 sent'))
        chat.say(f'/order 1 skip {number}')
        self.assertIn('/order 1 sent', chat.say('/order 1 build'))
        self.assertIn('new files', chat.texts[0])
        chat.say('/order 1 sent')
        self.assertIn('vachindi', chat.say('/order 1 paid'))
        self.assertIn('honest review', chat.texts[0])
        numbers = order_desk.numbers(chat.db)['sheet']
        self.assertEqual((numbers['orders'], numbers['paid'], numbers['changes'], numbers['got']), (1, 1, 1, {'€': 40.0}))

    def test_two_wishes_become_two_orders(self):
        chat = Chat(self)
        chat.say('/order ' + MESSAGES[32][0])
        self.assertEqual([r['kind'] for r in order_desk.every(chat.db)], ['sheet', 'planner'])
        self.assertEqual(len(chat.texts), 2)

    def test_his_file_is_used_but_never_saved(self):
        chat = Chat(self)
        path = chat.home / 'old.csv'
        path.write_text('Date,Customer,Amount\n2027-01-05,Zebediah Quill,12.50\n2027-01-06,Asha Vale,8.00\n')
        chat.say('/order Excel for my invoices, amounts in euro, totals per month', file=path)
        self.assertNotIn('Zebediah', str(order_desk.every(chat.db)))
        chat.say('/order 1 answer your choice')
        chat.say('/order 1 build')
        book = next(f for f in chat.files if f.suffix == '.xlsx')
        self.assertIn('Zebediah', ''.join(zipfile.ZipFile(book).read(n).decode('utf-8', 'ignore') for n in zipfile.ZipFile(book).namelist()))
        self.assertNotIn(b'Zebediah', Path(chat.db).read_bytes())
        chat.say('/order 1 sent')
        self.assertEqual(order_desk.get(1, chat.db)['file'], '')
        self.assertIn('Malli pampandi', chat.say('/order 1 build'))

    def test_mail_addresses_stay_out_of_the_database(self):
        chat = Chat(self)
        address = 'ines.park' + '@' + 'mailbox.co'                       # built in parts: the guard reads this file too
        chat.say('/order ' + PEOPLE[0].replace('name@example.com', address))
        self.assertIn('build <client e-mail>', chat.say('/order 1 build'))
        self.assertEqual(chat.files, [])
        chat.say(f'/order 1 build {address}')
        word = next(f for f in chat.files if f.suffix == '.docx')
        self.assertIn(address, zipfile.ZipFile(word).read('word/document.xml').decode())
        self.assertEqual(secret_guard.scan_file(chat.db, []), [])         # one address in there would stop the robot's daily save

    def test_another_clients_name_stops_the_files(self):
        chat = Chat(self)
        chat.say('/order ' + PEOPLE[0])
        chat.say('/order Excel for Ines, columns date, item, price. Title "Garden Shop"')
        chat.say('/order 2 answer your choice')
        chat.say('/order 2 change rename item to Ines Park')
        with mock.patch.object(order_desk, 'source', lambda rec: 'nothing'):
            self.assertIn('NOT', chat.say('/order 2 build'))
        self.assertEqual(chat.files, [])

    def test_free_helper_is_off_and_adds_only_his_words(self):
        import llm_router
        chat = Chat(self)
        text = 'Excel for my orders: date, customer, price. The colour of the wool matters to me.'
        with mock.patch.object(llm_router, 'chat', side_effect=AssertionError('asked')):
            chat.say('/order ' + text)
        chat.say('/order ai on')
        with mock.patch.object(llm_router, 'chat', return_value='Wool\nSecret plan'):
            chat.say('/order ' + text)
        names = [c['name'] for c in order_desk.read(order_desk.get(2, chat.db))['spec']['tabs'][0]['columns']]
        self.assertIn('Wool', names)
        self.assertNotIn('Secret plan', names)
        with mock.patch.object(llm_router, 'chat', side_effect=AssertionError('asked')):
            chat.say('/order ' + text + ' No AI please.')


class FromTheDrill(unittest.TestCase):
    """Mistakes that only a whole conversation showed."""

    def test_only_these_tabs_makes_a_big_order_small(self):
        chat = Chat(self)
        chat.say('/order Excel system for my company with these tabs: customers, orders, invoices, stock, suppliers, purchases, employees, holidays, vehicles, projects, budget, expenses.')
        self.assertIn('Is step 1 right for you?', chat.texts[0])
        self.assertNotIn('Suppliers"', chat.texts[0])
        chat.say('/order 1 answer Yes, start small. Only these tabs: customers, orders, stock. Dollars.')
        order = order_desk.read(order_desk.get(1, chat.db))
        self.assertEqual([t['name'] for t in order['spec']['tabs']], ['Customers', 'Orders', 'Stock'])
        self.assertNotIn('Invoices', chat.texts[0])

    def test_no_ai_is_respected(self):
        for answer, state in (('No, that is not okay for me.', 'stopped'), ('hmm what do you mean', 'asked'), ("Yes, I don't mind", 'open'), ('No problem, go ahead', 'open')):
            chat = Chat(self)
            chat.say('/order Excel for my orders: date, customer, price in euro. No AI please.')
            self.assertIn('AI vaddu', chat.say('/order 1 build'))
            chat.say('/order 1 answer ' + answer)
            self.assertEqual(order_desk.get(1, chat.db)['state'], state, answer)
            self.assertEqual('Shall I start' in chat.texts[0], state == 'open')

    def test_his_file_is_read_with_the_first_message(self):
        chat = Chat(self)
        path = chat.home / 'old.csv'
        path.write_text('Date,Client,Work,Amount\n2027-01-05,Asha Vale,Garden,120\n')
        chat.say('/order Please turn this list into an Excel. Euro.', file=path)
        self.assertIn('Date, Client, Work, Amount', chat.texts[0])
        self.assertNotIn('old list', chat.texts[0])

    def test_a_greeting_is_no_wish_and_a_name_before_the_colon_is_the_tab(self):
        chat = Chat(self)
        chat.say('/order hi can you help me')
        chat.say('/order 1 answer Excel please. Expenses: date, shop, category, amount.')
        order = order_desk.read(order_desk.get(1, chat.db))
        self.assertEqual([r for r in order['reqs'] if r['kind'] == 'other'], [])
        self.assertEqual([t['name'] for t in order['spec']['tabs']], ['Expenses'])

    def test_resume_on_one_line_keeps_every_job_school_and_the_letter(self):
        from tests.u2_drill import RESUME
        person = order_read.read(RESUME)['spec']['person']
        have = {name: rows for _k, name, rows in person['sections']}
        self.assertEqual([job[0] for job in have['Experience']], ['Receptionist', 'Barista'])
        self.assertEqual(have['Education'][0][:2], ('Easton School', '2017'))
        self.assertEqual(have['Languages'], ['English', 'Welsh'])
        self.assertEqual(person['targets'], [{'role': 'office assistant', 'firm': 'Northgate School'}])

    def test_boxes_of_a_printable_are_in_the_first_answer(self):
        self.assertIn('Date, Book, Pages', order_words.first_answer(order_read.read('Printable reading log, columns date, book, pages. One page per week, A4')))


class Desk(unittest.TestCase):
    def test_reminders_once_and_only_to_the_owner(self):
        import notify
        chat, sent = Chat(self), []
        chat.say('/order ' + SHOP)
        with mock.patch.object(notify, 'send', lambda text, **_k: sent.append(text) or True):
            self.assertEqual(order_desk.run(chat.db, chat.now + dt.timedelta(days=1)), [])
            self.assertEqual(len(order_desk.run(chat.db, chat.now + dt.timedelta(days=2, hours=1))), 1)
            self.assertEqual(order_desk.run(chat.db, chat.now + dt.timedelta(days=3)), [])
            chat.say('/order 1 answer euro, no')
            chat.say('/order 1 build')
            self.assertEqual(len(order_desk.run(chat.db, chat.now + dt.timedelta(days=1))), 1)
            self.assertIn('ready', sent[-1])
            chat.say('/order 1 sent')
            chat.say('/order 1 paid')
            rec = order_desk.get(1, chat.db)
            rec['thanked'] = False                                          # the thank-you did not leave
            order_desk.save(rec, chat.db, chat.now)
            self.assertIn('thanks', order_desk.run(chat.db, chat.now + dt.timedelta(days=1))[0])
        self.assertTrue(all(s.count('Next:') == 1 and len(s.splitlines()) <= 4 for s in sent))

    def test_nothing_is_marked_when_the_message_did_not_leave(self):
        import notify
        chat = Chat(self)
        chat.say('/order ' + SHOP)
        with mock.patch.object(notify, 'send', lambda *a, **k: False):
            self.assertEqual(order_desk.run(chat.db, chat.now + dt.timedelta(days=3)), [])
        self.assertEqual(len(order_desk.due(chat.db, chat.now + dt.timedelta(days=3))), 1)

    def test_evening_line_once(self):
        chat = Chat(self)
        self.assertEqual(order_desk.evening_line(chat.db), '')
        self.assertFalse(Path(chat.db).exists())                            # looking makes no database
        chat.say('/order ' + SHOP)
        self.assertIn('1 answer', order_desk.evening_line(chat.db))
        order_desk.mark_reported(chat.db)
        self.assertEqual(order_desk.evening_line(chat.db), '')

    def test_sixty_days_after_paid_or_at_once_nothing_of_the_client_is_left(self):
        chat = Chat(self)
        chat.say('/order ' + SHOP + ' My name is Quentin Marlowe.')
        chat.say('/order ' + SHOP + ' My name is Quentin Marlowe.')
        for state in ('answer euro, no', 'price 30 euro', 'build', 'sent', 'paid'):
            chat.say('/order 1 ' + state)
        self.assertEqual(order_desk.clean(chat.db, chat.now + dt.timedelta(days=59)), [])
        self.assertEqual(order_desk.clean(chat.db, chat.now + dt.timedelta(days=60)), [1])
        self.assertIsNone(order_desk.get(1, chat.db))
        chat.say('/order 2 forget')
        self.assertEqual(order_desk.every(chat.db), [])
        self.assertNotIn(b'Quentin', Path(chat.db).read_bytes())
        self.assertEqual(order_desk.numbers(chat.db)['sheet']['got'], {'€': 30.0})        # plain counts stay
        with sqlite3.connect(chat.db) as conn:
            columns = {r[1] for r in conn.execute('PRAGMA table_info(custom_order_counts)')}
        self.assertEqual(columns, {'id', 'service', 'state', 'seconds', 'changes', 'agreed', 'got', 'sign'})

    def test_price_helper_needs_the_owners_own_rate(self):
        order = order_read.read(SHOP)
        self.assertIsNone(order_desk.price_helper(order, 0))
        low, high = order_desk.price_helper(order, 10)
        rush = order_desk.price_helper(order_read.read(SHOP + ' I need it today!'), 10)
        self.assertTrue(0 < low < high < rush[1])

    def test_link(self):
        chat = Chat(self)
        for bad in ('http://example.com', 'https://localhost', 'https://example.com/"onclick', 'javascript:x', 'https://user:p@example.com'):
            chat.say('/order link ' + bad)
            self.assertFalse(auto.get('order_link', '', chat.db), bad)
        chat.say('/order link https://example.com/me')
        self.assertEqual(auto.get('order_link', '', chat.db), 'https://example.com/me')


class Words(unittest.TestCase):
    def test_every_text_for_every_kind_of_order(self):
        for message in [m[0] for m in MESSAGES] + PEOPLE:
            order = order_read.read(message, dt.date(2026, 12, 24))
            for name, write in order_words.ALL.items():
                if name in ('offer', 'changed') and not order['service'] or name in ('offer', 'start small') and order['refused']:
                    continue
                text = write(order)
                self.assertEqual(order_words.problems(text), [], name + '\n' + text)

    def test_honest_about_ai_and_language(self):
        self.assertIn('made with AI help', order_words.first_answer(order_read.read(SHOP + ' No AI please')))
        self.assertTrue(order_words.first_answer(order_read.read(MESSAGES[8][0])).startswith('Hola'))
        self.assertIn('honest review', order_words.thanks(order_read.read(SHOP)))

    def test_pressure_is_found(self):
        self.assertTrue(order_words.problems('I guarantee you will earn more. Hurry!'))


if __name__ == '__main__':
    unittest.main()
