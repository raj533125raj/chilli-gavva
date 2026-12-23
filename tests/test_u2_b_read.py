"""U2-B: the reader finds the wishes of 40 invented messages, asks at most five questions and refuses politely."""
import datetime as dt
import unittest

import order_read
import order_words_lists as W
from tests.u2_messages import MESSAGES

DAY = dt.date(2026, 12, 24)


def words(order):
    return '\n'.join(r['text'] + ' ' + ' '.join(map(str, r.get('words', []))) for r in order['reqs']).lower()


def columns(text):
    return [[c['name'] for c in t['columns']] for t in order_read.read(text, DAY)['spec']['tabs']]


class FortyMessages(unittest.TestCase):
    def test_service_wishes_and_answer(self):
        self.assertEqual(len(MESSAGES), 40)
        for text, service, wanted, can in MESSAGES:
            with self.subTest(text[:60]):
                order = order_read.read(text, DAY)
                if can != 'no':
                    self.assertEqual(order['service'], service)
                self.assertEqual(order['can'], can, order['reason'])
                self.assertEqual([w for w in wanted if w.lower() not in words(order)], [])
                self.assertLessEqual(len(order['questions']), 5)
                self.assertTrue(order['reason'])
                self.assertIn(len(order['wants']), (1, 3))
                self.assertEqual([r['n'] for r in order['reqs']], list(range(1, len(order['reqs']) + 1)))
                if can == 'no':
                    self.assertEqual((order['reqs'], order['questions']), ([], []))

    def test_no_wish_is_dropped_silently(self):
        order = order_read.read('Excel for my orders: date, customer, price. It must also play a melody when the week is over.', DAY)
        self.assertTrue(any(r['kind'] == 'other' and 'melody' in r['text'] for r in order['reqs']), order['reqs'])
        self.assertEqual(order['can'], 'partly')

    def test_a_wish_beside_a_long_list_stays_visible(self):
        order = order_read.read('Excel for my shop. Orders: date, customer, item, price. Warn me when stock is low, profit per month. It should also play a sound when an order comes in.', DAY)
        self.assertIn('sound', ' '.join(r['text'] for r in order['reqs'] if r['kind'] == 'other'))

    def test_excel_as_a_skill_is_still_a_resume(self):
        from tests.test_u2_d_resume import PEOPLE
        for text in PEOPLE + [PEOPLE[0].replace('Excel', 'Excel, Google Sheets')]:
            self.assertEqual(order_read.read(text, DAY)['service'], 'resume', text[:50])
        self.assertEqual(order_read.read('I work as a cleaner since 2020 and need an Excel for my invoices. Skills: none', DAY)['service'], 'sheet')

    def test_column_lists_in_every_shape(self):
        self.assertEqual(columns('A sheet for reading: title, author, pages, started, finished, rating'), [['Title', 'Author', 'Pages', 'Started', 'Finished', 'Rating']])
        self.assertEqual(columns('Google Sheets task list:\n- Task\n- Owner\n- Deadline\n- Status')[0], ['Task', 'Owner', 'Deadline', 'Status'])
        self.assertEqual(columns('Make a sheet with columns date, client, hours. Excel.')[0], ['Date', 'Client', 'Hours'])

    def test_a_sale_and_its_cost_in_one_row_need_no_second_tab(self):
        self.assertEqual(len(columns('Inventory: item, bought for, sold for, sold on. I want profit per item.')), 1)

    def test_two_wishes_are_read_apart(self):
        text = 'I need two things: a Google Sheets budget with income and expenses, and also a printable weekly planner.'
        first, second = order_read.read(text, DAY), order_read.read(text, DAY, 'planner')
        self.assertEqual((first['service'], first['also']), ('sheet', ['planner']))
        self.assertNotIn('expenses', words(second))
        self.assertIn('week', words(second))

    def test_flags_and_language(self):
        self.assertTrue(order_read.read('Budget sheet please, no AI', DAY)['flags']['no_ai'])
        self.assertTrue(order_read.read('Budget sheet, urgent, today', DAY)['flags']['rush'])
        self.assertEqual(order_read.read('Hola, necesito una hoja de calculo para mis pedidos', DAY)['lang'], 'es')
        self.assertEqual(order_read.read('Мне нужна таблица для заказов', DAY)['lang'], 'xx')


class Refusals(unittest.TestCase):
    CASES = {
        'homework': 'Please write my essay for university', 'false': 'Put on my resume that I was a manager although I never was', 'medical': 'A sheet that tells me how much insulin to take',
        'legal': 'Please draft a contract for my tenants', 'tax': 'Can you do my tax return in Excel', 'invest': 'A sheet that says which stocks to buy',
        'password': 'Here is my password, log in to my account and change the sheet', 'copy': 'Copy this Etsy planner exactly', 'personal': 'Find me emails of dentists and put them in a sheet'}

    def test_all_nine_kinds(self):
        self.assertEqual({k for k, *_ in W.REFUSE}, set(self.CASES))
        for key, text in self.CASES.items():
            order = order_read.read(text, DAY)
            self.assertEqual((order['refused'], order['can']), (key, 'no'), text)

    def test_normal_wishes_are_not_refused(self):
        for text in ('A budget sheet with a column for tax and medicine', 'Homework planner for my kids to print', 'A log for my dog: food, vet, weight',
                     'Excel for my invoices with a column certificate number', 'I do not have a printer, can you make a sheet for orders?', 'Resume: I studied law, contract law and tax law',
                     'A sheet for my password-free office: keys, owner, date', 'I had it done before but it was bad. Budget sheet please'):
            self.assertEqual(order_read.read(text, DAY)['refused'], '', text)


class FreeHelper(unittest.TestCase):
    def test_only_the_clients_own_words_come_in(self):
        text = 'Excel for my orders: date, customer, price. The colour of the wool matters to me.'
        order = order_read.read(text, DAY)
        seen = []
        order_read.improve(order, text + ' name@example.com +44 7700 900123', lambda p: seen.append(p) or 'Wool\nInvented thing\nprice')
        names = [c['name'] for c in order['spec']['tabs'][0]['columns']]
        self.assertIn('Wool', names)
        self.assertNotIn('Invented thing', names)
        self.assertNotIn('name@example.com', seen[0])
        self.assertNotIn('7700', seen[0])

    def test_no_ai_means_no_call(self):
        text = 'Orders sheet: date, customer, price. No AI please.'
        order_read.improve(order_read.read(text, DAY), text, lambda p: self.fail('asked'))


if __name__ == '__main__':
    unittest.main()
