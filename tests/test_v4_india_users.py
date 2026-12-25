"""V4-J: what strict users type (a word in a money cell, one name twice, no date, a worker who comes in the middle of a month)."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

DAY = dt.date(2026, 12, 24)


@unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
class StrictUsers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import india_books
        import india_kit
        cls.kit, cls.india_books, cls.made, cls.temp = india_kit, india_books, {}, tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def book(self, key):
        """The finished file of one workbook, made at the first use."""
        if key not in self.made:
            self.made[key] = self.kit.Book(self.india_books.spec_of(key), DAY)
            self.kit.build(self.made[key], self.temp.name, key, guide=False, csv_copies=False)
        return self.made[key]

    def _typed(self, key, rows):
        import sheet_picture
        book, out = self.book(key), sheet_picture.Workbook(Path(self.temp.name) / f'{key}.xlsx', DAY)
        for tab, name, row, value in rows:
            out.type(tab, f'{self.kit._col(book.tab(tab).index(name))}{row}', value)
        out.refresh()
        return book, out

    def test_what_strict_users_type_wrong_is_counted(self):
        day = dt.date(2026, 12, 20)
        rows = [('Customers', 'Customer', 2, 'Ravi'), ('Customers', 'Customer', 3, 'Lakshmi'), ('Udhaar', 'Date', 2, day), ('Udhaar', 'Customer', 2, 'Ravi'), ('Udhaar', 'Udhaar Given', 2, 500)]
        for wrong, dates, cells in (([], 0, 0), ([('Udhaar', 'Udhaar Given', 2, '500/-')], 0, 1), ([('Customers', 'Customer', 4, 'ravi')], 0, 2), ([('Udhaar', 'Customer', 2, 'Raavi')], 0, 1),
                                    ([('Udhaar', 'Date', 2, '20.12.2026')], 1, 0), ([('Udhaar', 'Date', 2, None)], 1, 0), ([('Udhaar', 'Date', 2, dt.date(2025, 12, 20))], 1, 0)):
            _book, out = self._typed('kirana', rows + wrong)
            self.assertEqual((out.value('Dashboard', 'E10'), out.value('Dashboard', 'E11')), (dates, cells), wrong)

    def test_an_item_without_numbers_is_not_a_thing_to_buy(self):
        _book, out = self._typed('kirana', [('Stock', 'Item', 2, 'Salt'), ('Stock', 'Item', 3, 'Rice'), ('Stock', 'Buy Again At', 3, 5)])
        self.assertEqual(out.value('Dashboard', 'E6'), 1)

    def test_a_worker_who_came_or_left_in_the_month_gets_a_part(self):
        staff = [('Ravi', dt.date(2025, 1, 1), None), ('Sunita', dt.date(2026, 12, 20), None), ('Imran', dt.date(2025, 1, 1), dt.date(2026, 12, 10)), ('Mary', dt.date(2025, 1, 1), dt.date(2026, 11, 30))]
        rows = [('Staff', name, k, value) for k, one in enumerate(staff, 2) for name, value in zip(('Name', 'Joined On', 'Left On', 'Pay Type', 'Pay'), (*one, 'For a month', 12000))]
        book, out = self._typed('staff', rows)
        wage = self.kit._col(book.tab('Wages').index('Wage'))
        self.assertEqual([out.value('Wages', f'{wage}{r}') for r in range(2, 6)], [12000, 4800, 4000, 0])

    def test_money_from_before_the_book_is_kept(self):
        for key, tab, sign in (('tuition', 'Students', 1), ('hostel', 'Guests', 1), ('milk', 'Farmers', 1), ('society', 'Flats', 1)):
            first = self.book(key).tab(tab).columns[0].name
            book, out = self._typed(key, [(tab, first, 2, 'A 1'), (tab, 'Old Balance', 2, 700)])
            self.assertEqual(out.value(tab, f'{self.kit._col(book.tab(tab).index("Balance"))}2'), 700 * sign, key)

    def test_there_is_room_for_a_year(self):
        for key, tab, needed in (('kirana', 'Day Book', 366), ('tuition', 'Fees', 90 * 12), ('society', 'Receipts', 60 * 12), ('hostel', 'Rent Received', 58 * 12), ('school', 'Payments', 300 * 4), ('family', 'Spending', 4 * 366)):
            self.assertGreaterEqual(self.kit.Book(self.india_books.spec_of(key), DAY).tab(tab).rows, needed, key)


if __name__ == '__main__':
    unittest.main()
