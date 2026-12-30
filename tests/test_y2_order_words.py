"""Y2: many usual ways to order a spreadsheet or a planner that were read wrongly (needs docs/Y2-HANDOFF-orders.patch)."""
import datetime as dt
import unittest

import order_read

TODAY = dt.date(2027, 1, 8)


class OrderWords(unittest.TestCase):
    def spec(self, text):
        return order_read.read(text, TODAY)['spec']

    def tabs(self, text):
        return [(t['name'], [c['name'] for c in t['columns']]) for t in self.spec(text)['tabs']]

    def test_two_tabs_in_one_sentence(self):
        right = [('Orders', ['Date', 'Customer', 'Amount']), ('Stock', ['Item', 'Quantity'])]
        self.assertEqual(self.tabs('A spreadsheet for my small shop: tab Orders with date, customer, amount and tab Stock with item, quantity'), right)
        self.assertEqual(self.tabs('I run a shop. Sheet Orders with date, customer and amount, and a sheet Stock with item, quantity.'), right)

    def test_the_words_before_the_list_of_tabs_are_no_name(self):
        for text in ('Excel file having these tabs: Rent, Repairs', 'Excel with 2 tabs: Rent, Repairs', 'Workbook with two sheets: Rent and Repairs'):
            self.assertEqual([name for name, _columns in self.tabs(text)], ['Rent', 'Repairs'], text)

    def test_the_words_before_the_sections_are_no_title(self):
        page, = self.spec('A printable weekly planner with sections: goals, meals, notes')['pages']
        self.assertEqual((page['title'], [s['heading'] for s in page['sections']]), ('Weekly page', ['Goals', 'Meals', 'Notes']))

    def test_columns_begin_behind_with(self):
        self.assertEqual(self.tabs('A spreadsheet for my lessons with student, date, fee'), [('Lessons', ['Student', 'Date', 'Fee'])])
        self.assertEqual(self.tabs('A guest list for a wedding with name, table, meal and RSVP'), [('Guests', ['Name', 'Table', 'Meal', 'RSVP'])])

    def pages(self, text):
        return [(p['title'], p['span'], [s['heading'] or s['columns'] or s['type'] for s in p['sections']]) for p in self.spec(text)['pages']]

    def test_named_pages_are_pages(self):
        self.assertEqual([p[0] for p in self.pages('A planner with these pages: Goals, Notes, Contacts')], ['Goals', 'Notes', 'Contacts'])
        self.assertEqual([p[:2] for p in self.pages('I want a printable planner with 3 pages: weekly plan, meal plan, shopping list')], [('Weekly plan', 'week'), ('Meal plan', ''), ('Shopping list', '')])
        self.assertEqual([p[0] for p in self.pages('A wedding planner with budget page, guest list page and timeline page')], ['Budget', 'Guest list', 'Timeline'])
        self.assertEqual(self.pages('A daily planner with goals, water and a notes page'), [('Daily page', 'day', ['Goals', 'Water']), ('Notes', '', ['Notes'])])

    def test_how_many_pages_is_no_column(self):
        self.assertEqual(self.pages('Visitor log book pdf: name, company, time in, time out. 50 pages, no dates, A4'), [('Daily page', 'day', [['Name', 'Company', 'Time in', 'Time out']])])
        self.assertEqual(self.pages('Printable reading log, columns date, book, pages. One page per week, A4')[0][2][0], ['Date', 'Book', 'Pages'])
        order = order_read.read('Blood pressure log, 60 pages, with date, time, upper, lower, pulse', TODAY)
        self.assertEqual((order['service'], order['spec']['count'], order['spec']['pages'][0]['sections'][0]['columns']), ('planner', 60, ['Date', 'Time', 'Upper', 'Lower', 'Pulse']))

    def test_three_named_pages_are_not_printed_three_times(self):
        order = order_read.read('I want a printable planner with 3 pages: weekly plan, meal plan, shopping list', TODAY)
        self.assertEqual(order['spec']['count'], 30)
        self.assertTrue(any('How many pages' in q for q in order['questions']))

    def test_a_title_and_an_overview_are_no_boxes(self):
        text = 'A printable day planner from 1 June 2027, 40 days, with hours, top three and notes, called "My Calm Year", also a month overview'
        self.assertEqual([p[2] for p in self.pages(text)], [['Hours', 'Top three', 'Notes'], ['month']])

    def test_expenses_alone_are_a_budget(self):
        self.assertIn('Expenses', [name for name, _columns in self.tabs('A spreadsheet for my expenses')])

    def test_columns_in_brackets(self):
        self.assertEqual(self.tabs('I sell cakes. I want to write down orders (customer, cake, size, pickup date, price, deposit) and see how much I earned each month.'),
                         [('Orders', ['Customer', 'Cake', 'Size', 'Pickup date', 'Price', 'Deposit'])])
        self.assertEqual(self.tabs('A tracker for clients (name, phone, email) and invoices (date, client, amount)'), [('Clients', ['Name', 'Phone', 'Email']), ('Invoices', ['Date', 'Client', 'Amount'])])
        self.assertEqual(self.tabs('Excel with columns: client, amount, status (open, late, paid)')[0][1][:3], ['Client', 'Amount', 'Status'])
        self.assertNotIn('Rent', [name for name, _columns in self.tabs('A spreadsheet for my expenses (rent, food, fuel) with totals')])

    def test_a_tab_with_its_own_name_still_works(self):
        self.assertEqual(self.tabs('Orders tab: date, customer, amount'), [('Orders', ['Date', 'Customer', 'Amount'])])


if __name__ == '__main__':
    unittest.main()
