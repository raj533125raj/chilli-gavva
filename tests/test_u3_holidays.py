"""U3-A-1: the printed holidays are the official ones. The dates below were copied from the lists named in docs/U3-HOLIDAYS.md."""
from datetime import date
import unittest

import holidays_2027 as hol


def days(country, year, kinds=("day", "off"), where=None):
    return {(h.day.month, h.day.day) for h in hol.holidays(country, year)
            if h.kind in kinds and (where is None or h.where in where)}


class Official(unittest.TestCase):
    def test_easter(self):
        self.assertEqual([hol.easter(y) for y in (2025, 2026, 2027)], [date(2025, 4, 20), date(2026, 4, 5), date(2027, 3, 28)])

    def test_united_states_opm(self):
        """OPM prints the free day; a weekend holiday also keeps its own day on our page."""
        self.assertEqual(days("us", 2025), {(1, 1), (1, 20), (2, 17), (5, 26), (6, 19), (7, 4), (9, 1), (10, 13), (11, 11), (11, 27), (12, 25)})
        self.assertEqual(days("us", 2026), {(1, 1), (1, 19), (2, 16), (5, 25), (6, 19), (7, 3), (7, 4), (9, 7), (10, 12), (11, 11), (11, 26), (12, 25)})
        opm = {(1, 1), (1, 18), (2, 15), (5, 31), (6, 18), (7, 5), (9, 6), (10, 11), (11, 11), (11, 25), (12, 24)}
        self.assertEqual(days("us", 2027) - opm, {(6, 19), (7, 4), (12, 25), (12, 31)})
        self.assertLessEqual(opm, days("us", 2027))

    def test_united_kingdom_gov_uk(self):
        england, scotland, ireland = ("", "not Scotland"), ("", "Scotland"), ("", "not Scotland", "Northern Ireland")
        free = lambda year, where: {d for d in days("uk", year, where=where) if date(year, *d).weekday() < 5}
        self.assertEqual(free(2025, england), {(1, 1), (4, 18), (4, 21), (5, 5), (5, 26), (8, 25), (12, 25), (12, 26)})
        self.assertEqual(free(2026, england), {(1, 1), (4, 3), (4, 6), (5, 4), (5, 25), (8, 31), (12, 25), (12, 28)})
        self.assertEqual(free(2027, england), {(1, 1), (3, 26), (3, 29), (5, 3), (5, 31), (8, 30), (12, 27), (12, 28)})
        self.assertEqual(free(2025, scotland), {(1, 1), (1, 2), (4, 18), (5, 5), (5, 26), (8, 4), (12, 1), (12, 25), (12, 26)})
        # 15 June 2026 was a single extra day in Scotland (World Cup): no rule, and not a day of 2027.
        self.assertEqual(free(2026, scotland), {(1, 1), (1, 2), (4, 3), (5, 4), (5, 25), (8, 3), (11, 30), (12, 25), (12, 28)})
        self.assertEqual(free(2027, scotland), {(1, 1), (1, 4), (3, 26), (5, 3), (5, 31), (8, 2), (11, 30), (12, 27), (12, 28)})
        self.assertEqual(free(2025, ireland), {(1, 1), (3, 17), (4, 18), (4, 21), (5, 5), (5, 26), (7, 14), (8, 25), (12, 25), (12, 26)})
        self.assertEqual(free(2026, ireland), {(1, 1), (3, 17), (4, 3), (4, 6), (5, 4), (5, 25), (7, 13), (8, 31), (12, 25), (12, 28)})
        self.assertEqual(free(2027, ireland), {(1, 1), (3, 17), (3, 26), (3, 29), (5, 3), (5, 31), (7, 12), (8, 30), (12, 27), (12, 28)})

    def test_canada(self):
        """2026: Canada Revenue Agency list without the days that are not general holidays. 2027: Bank of Canada list."""
        self.assertEqual(days("ca", 2026), {(1, 1), (4, 3), (5, 18), (7, 1), (9, 7), (9, 30), (10, 12), (11, 11), (12, 25), (12, 26)})
        self.assertEqual(days("ca", 2027), {(1, 1), (3, 26), (5, 24), (7, 1), (9, 6), (9, 30), (10, 11), (11, 11), (12, 25), (12, 26)})

    def test_australia_shared_days(self):
        self.assertEqual(days("au", 2025), {(1, 1), (1, 27), (4, 18), (4, 21), (4, 25), (12, 25), (12, 26)})
        self.assertEqual(days("au", 2026), {(1, 1), (1, 26), (4, 3), (4, 6), (4, 25), (12, 25), (12, 26)})
        self.assertEqual(days("au", 2027), {(1, 1), (1, 26), (3, 26), (3, 29), (4, 25), (4, 26), (12, 25), (12, 26), (12, 27), (12, 28)})

    def test_india_order_of_july_2026(self):
        rows = hol.holidays("in")
        self.assertEqual(len(rows), 17)
        order = {"Republic Day": "Tuesday", "Id-ul-Fitr": "Wednesday", "Holi": "Tuesday", "Good Friday": "Friday", "Ram Navami": "Thursday",
                 "Mahavir Jayanti": "Monday", "Id-ul-Zuha (Bakrid)": "Monday", "Buddha Purnima": "Thursday", "Muharram": "Wednesday",
                 "Independence Day": "Sunday", "Milad-un-Nabi": "Sunday", "Janmashtami": "Wednesday", "Gandhi Jayanti": "Saturday",
                 "Dussehra": "Saturday", "Diwali": "Friday", "Guru Nanak's Birthday": "Sunday", "Christmas Day": "Saturday"}
        self.assertEqual({h.name: h.day.strftime("%A") for h in rows}, order)
        with self.assertRaises(ValueError):
            hol.holidays("in", 2026)

    def test_every_country_has_a_source_and_a_note(self):
        for code in hol.COUNTRIES:
            self.assertTrue(hol.SOURCES[code][1].startswith("https://"))
            self.assertLess(len(hol.NOTES[code]), 95)
            self.assertEqual({h.day.year for h in hol.holidays(code)}, {2027})


if __name__ == "__main__":
    unittest.main()
