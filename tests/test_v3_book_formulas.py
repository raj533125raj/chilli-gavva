"""V3-J: every formula printed in our books is typed in, in the order of the book, and must show what the book says."""
import datetime as dt
import re
import unittest

import book_exercises
import book_formula as bf
import ebook_kit
import sheet_check as sc

APRIL = "What has happened since the end of March?"


def tables(book, chapter=None):
    """[(section title, rows)] in the order of the pages."""
    out, head = [], ""
    for c in book["chapters"]:
        head = c["title"]
        for block in c["blocks"]:
            if block[0] == "h":
                head = block[1]
            elif block[0] == "table":
                out.append((head, block[1]))
    return out


class Functions(unittest.TestCase):
    def test_columns_pulling_and_functions(self):
        self.assertEqual(bf.whole_columns('=COUNTIF(E:E,"A:B")'), '=COUNTIF(E1:E60,"A:B")')
        self.assertEqual(bf.shift('=SUMIFS(M!D:D,M!B:B,A2,C:C,"A2")*$F$1+G$2', 3), '=SUMIFS(M!D:D,M!B:B,A5,C:C,"A2")*$F$1+G$2')
        g = bf.Grid(dt.date(2027, 3, 29))
        g.fill("S", "A1", [["Code", "Price", "Day"], ["N1", "2.50", "1 Mar 2027"], ["N2", "4", "9 Mar 2027"]])
        for formula, want in (("=XLOOKUP(\"n2\",A:A,B:B,\"none\")", 4), ('=XLOOKUP("N3",A:A,B:B,"none")', "none"), ("=C3-C2", 8), ("=EOMONTH(C2,-1)+1-C2", 0),
                              ("=MOD(-1,7)", 6), ("=AVERAGE(B:B)", 3.25), ("=NETWORKDAYS(C2,C3)", 7), ('=MID("AB-12",FIND("-","AB-12")+1,9)', "12"), ("=COUNTA(C:C)-COUNT(C:C)", 1)):
            g.put("S", "F1", formula)
            self.assertEqual(g.get("S", "F1"), want, formula)
        g.put("S", "F1", "=VLOOKUP(1,A:B,2,0)")
        with self.assertRaises(sc.Unsupported):
            g.get("S", "F1")


class ShopBook(unittest.TestCase):
    """Tilda's file from the first to the last formula."""

    def setUp(self):
        self.book = ebook_kit.load("shop-spreadsheets")
        self.g, self.checked, self.wrong = bf.Grid(dt.date(2027, 4, 5)), 0, []
        self.stock = self.moves = self.orders = 0

    def same(self, got, seen):
        if isinstance(got, str):
            return got == seen
        want = bf.typed(seen)
        if want is None:
            want = 0
        month = re.fullmatch(r"([A-Z][a-z]{2} \d{4})", seen)
        if month:
            want = bf.typed("1 " + seen)
        return not isinstance(want, str) and abs(got - want) < 0.005

    def see(self, sheet, ref, seen):
        self.checked += 1
        try:
            got = self.g.get(sheet, ref)
        except sc.FormulaError as problem:
            got = str(problem)
        if not self.same(got, seen):
            self.wrong.append(f"{sheet} {ref}: the book says {seen}, the sheet says {got}")

    def pull(self):
        """What the steps tell the reader to pull down."""
        for sheet, ref, last in (("Stock", "K2", 9), ("Stock", "F2", 9), ("Stock", "G2", 9), ("Stock", "H2", 9), ("Stock", "J2", 9), ("Orders", "F2", self.orders), ("Orders", "G2", self.orders),
                                 ("Prices", "D2", 6), ("Prices", "E2", 6), ("Prices", "F4", 6), ("Prices", "G4", 6), ("Prices", "H4", 6), ("Costs", "H2", 6), ("Month", "A3", 11),
                                 ("Month", "B2", 11), ("Month", "C2", 11), ("Month", "D2", 11)):
            if (sheet, ref) in self.g.cells and (sheet, ref) not in self.done:
                self.g.pull(sheet, ref, last)

    def test_every_formula_shows_what_the_book_says(self):
        g, self.done = self.g, set()
        for title, rows in tables(self.book):
            head = rows[0]
            if title.startswith("Step 4:"):
                g.fill("Stock", "A1", rows)
            elif head == ["Date", "Code", "In or out", "Pieces", "Why"] and title not in ("Step 10: Give the Moves tab its two words",):
                g.fill("Moves", "A1", [head])
                g.fill("Moves", f"A{2 + self.moves}", rows[1:])
                self.moves += len(rows) - 1
                if title == APRIL:
                    for ref, value in (("H11", "Sent"), ("H13", "Sent"), ("J13", "2 Apr 2027")):
                        g.put("Orders", ref, value)
                    g.fill("Orders", "A16", [["115", "1 Apr 2027", "Bram", "N01", "8"], ["116", "3 Apr 2027", "Saturday door", "C01", "3"]])
                    g.fill("Orders", "H16", [["New", "9 Apr 2027", "1 Apr 2027"], ["Sent", "3 Apr 2027", "3 Apr 2027"]])
                    for n in (16, 17):
                        g.put("Orders", f"F{n}", f'=XLOOKUP(D{n}, Stock!A:A, Stock!D:D, "no such code")')
                        g.put("Orders", f"G{n}", f"=E{n}*F{n}")
                    g.fill("Costs", "A10", [["1 Apr 2027", "Wim", "Back room, April", "Workshop", "110.00"]])
            elif head == ["Code", "Start", "In", "Out", "Now", "Value"]:
                self.pull()
                for n, row in enumerate(rows[1:-1], 2):
                    for col, seen in zip("AEFGHK", row):
                        self.see("Stock", f"{col}{n}", seen)
                for col, seen in zip("EFGHK", rows[-1][1:]):
                    g.put("Try", "A1", f"=SUM(Stock!{col}:{col})")
                    self.see("Try", "A1", seen)
            elif head[-1] == "Line" and head[0] == "Code":
                g.fill("Stock", "I2", [[r[-1]] for r in rows[1:]])
                for row in rows[1:]:
                    self.checked += 1
                    self.assertEqual(int(row[1]) * int(row[2]) + int(row[3]), int(row[4]), row)
            elif title.startswith("Step 25"):
                g.fill("Orders", "A1", [head + ["Price", "Total", "Status", "Promised", "Paid on"]] + rows[1:])
                self.orders = len(rows)
            elif head == ["Order", "Status", "Promised", "Paid on"]:
                g.fill("Orders", "H2", [r[1:] for r in rows[1:]])
            elif title.startswith("Step 31") and head[1] == "Material":
                for ref, value in (("F2", "18.00"), ("G2", "1.10")):
                    g.put("Lists", ref, value)
                g.name("HourPay", "Lists", "F2")
                g.name("PieceShare", "Lists", "G2")
                g.fill("Prices", "A2", [r[:3] for r in rows[1:]])
            elif head == ["Code", "Cost", "At least", "Price", "Left"]:
                for formula_from, last in (("D2", 6), ("E2", 6)):
                    g.pull("Prices", formula_from, last)
                for col in "FGH":
                    for n in range(2, 7):
                        g.put("Prices", f"{col}{n}", bf.shift(g.cells["Prices", f"{col}4"]["raw"], n - 4))
                for n, row in enumerate(rows[1:], 2):
                    for col, seen in zip("AEFGH", row):
                        self.see("Prices", f"{col}{n}", seen)
                for n in range(2, self.orders + 1):                       # step 33: old prices become plain numbers, then the new price
                    g.put("Orders", f"F{n}", g.get("Orders", f"F{n}"))
                g.put("Stock", "D4", "24.00")
                self.see("Orders", "G7", "58.50")
            elif title.startswith("Step 34") and head[0] == "Date":
                g.fill("Costs", "A1", rows)
                g.fill("Costs", "G1", [["Kind", "So far"], ["Material"], ["Packing"], ["Postage"], ["Workshop"], ["Fees"]])
                g.put("Month", "A2", "1 Mar 2027")
            elif head == ["Cell", "What you type", "What you see"]:
                if title.startswith("Step 38"):
                    g.put("Orders", "M2", "=Board!B1")
                for cell, value, seen in rows[1:]:
                    sheet, ref = cell.rsplit(" ", 1) if re.search(r"[A-Z]\d+$", cell) else ("Try", "A1")
                    g.put(sheet, ref, value)
                    if value.startswith("=") and (ref in ("K2", "F2", "G2", "H2", "J2", "A3", "B2", "C2", "D2", "E2")) and sheet in ("Stock", "Orders", "Costs", "Month"):
                        last = {"Stock": 9, "Orders": self.orders, "Costs": 6, "Month": 11}[sheet]
                        if sheet != "Month" or ref != "F2":
                            g.pull(sheet, ref, last)
                    if ref == "B1" and sheet == "Board":
                        g.put("Orders", "M2", "=Board!B1")
                    self.see(sheet, ref, seen)
        self.assertEqual(self.wrong, [])
        self.assertGreater(self.checked, 120)


class OtherBooks(unittest.TestCase):
    """The single formulas in the other books, run on the tables printed beside them."""

    def rows(self, key, *head):
        found = [rows for _t, rows in tables(ebook_kit.load(key)) if rows[0][:len(head)] == list(head)]
        self.assertTrue(found, (key, head))
        return [[c.replace(",", "") if re.fullmatch(r"[\d,]+", c) else c for c in row] for row in found[0]]

    def printed(self, key, formula):
        self.assertIn(formula, " ".join(t for c in ebook_kit.load(key)["chapters"] for _k, t in ebook_kit.strings(c)))
        return formula

    def test_invoices(self):
        key, year = "freelance-records", " 2027"
        g = bf.Grid(dt.date(2027, 2, 26))
        rows = self.rows(key, "No.", "Client", "Sent", "Due", "Amount", "Paid")
        g.fill("I", "A1", [rows[0]] + [r[:2] + [c + year if re.fullmatch(r"\d+ [A-Z][a-z]+", c) else c for c in r[2:]] for r in rows[1:]])
        g.put("I", "H1", self.printed(key, '=SUMIFS(E:E,F:F,"")'))
        self.assertEqual(g.get("I", "H1"), 5040)
        g.put("I", "G2", self.printed(key, '=IF(AND(F2="",D2<>"",TODAY()>D2),TODAY()-D2,0)'))
        g.pull("I", "G2", 10)
        self.assertEqual([g.get("I", f"G{n}") for n in range(2, 11)], [0, 0, 0, 7, 0, 0, 0, 0, 0])
        g.put("I", "H2", self.printed(key, '=SUMIFS(E:E,F:F,">="&DATE(2027,2,1),F:F,"<"&DATE(2027,3,1))'))
        self.assertEqual(g.get("I", "H2"), 720 + 1350 + 900)

    def test_event_money_and_hours(self):
        key = "freelance-records"
        g = bf.Grid()
        rows = self.rows(key, "Date", "What", "From client", "Paid out", "Left")
        g.fill("E", "A1", [r[:4] for r in rows[:-1]])
        g.put("E", "E2", self.printed(key, "=C2-D2 into E2").split()[0])
        g.put("E", "E3", self.printed(key, "=E2+C3-D3 into E3").split()[0])
        g.pull("E", "E3", len(rows) - 1)
        self.assertEqual([g.get("E", f"E{n}") for n in range(2, len(rows))], [float(r[4]) for r in rows[1:-1]])
        g.fill("H", "A2", [["8 Feb 2027", "TIL", "x", "2"], ["14 Feb 2027", "TIL", "x", "1.5"], ["15 Feb 2027", "TIL", "x", "4"], ["9 Feb 2027", "HOL", "x", "3"]])
        g.fill("H", "G1", [["8 Feb 2027"], ["TIL"], [self.printed(key, '=SUMIFS(D:D,B:B,G2,A:A,">="&G1,A:A,"<"&G1+7)')]])
        self.assertEqual(g.get("H", "G3"), 3.5)

    def test_jobs(self):
        key = "calm-job-search"
        g = bf.Grid()
        for sent, friday in (("22 Jan 2027", "5 Feb 2027"), ("28 Jan 2027", "12 Feb 2027"), ("4 Feb 2027", "19 Feb 2027")):
            g.put("J", "A2", sent)
            g.put("J", "B2", self.printed(key, "=A2+14+MOD(6-WEEKDAY(A2+14),7)"))
            self.assertEqual(g.get("J", "B2"), bf.typed(friday))
        g.fill("P", "B2", [["2380", "2560"], ["64", "148"], ["38", "40"]])
        g.put("P", "B5", 200 / 60)
        g.put("P", "C5", 550 / 60)
        row = self.rows(key, "", "Bright Lane", "Quill Print")[-1]
        for col, move, seen in (("B", 0, row[1]), ("C", 1, row[2])):
            g.put("P", f"{col}6", bf.shift(self.printed(key, "=(B2-B3)/((B4+B5)*52/12)"), 0, move))
            self.assertAlmostEqual(g.get("P", f"{col}6"), float(seen), 2)

    def test_bills_home_money_wedding_and_study(self):
        g = bf.Grid()
        bills = self.rows("bills-renewals", "Name", "Amount", "Times a year", "In a year")
        g.fill("B", "A2", [[r[0], r[1], r[2]] for r in bills[1:-1]])
        g.put("B", "D2", self.printed("bills-renewals", "=B2*C2"))
        g.pull("B", "D2", len(bills) - 1)
        g.put("B", "H1", self.printed("bills-renewals", "=SUM(D2:D60)"))
        self.assertEqual(g.get("B", "H1"), float(bills[-1][3]))
        self.assertEqual(g.get("B", "D2"), float(bills[1][3]))
        g.fill("B", "E2", [["31 Jan 2027"]])
        g.put("B", "C2", "4")
        g.put("B", "I2", self.printed("bills-renewals", "=EDATE(E2,12/C2)"))
        self.assertEqual(g.get("B", "I2"), bf.typed("30 Apr 2027"))
        year = self.rows("family-home", "Bill", "Month", "Amount")
        g.fill("F", "A1", year[:-1])
        g.put("F", "E1", self.printed("family-home", "=SUM(C2:C8)/12"))
        self.assertEqual(g.get("F", "E1"), 165)
        pot = next(rows for _t, rows in tables(ebook_kit.load("small-budgets")) if len(rows) == 13 and rows[1][0] == "March" and rows[1][1] == "320")
        g.fill("P", "A1", [[c.replace(",", "") for c in r[:3]] for r in pot])
        g.put("P", "E2", self.printed("small-budgets", "=B2-C2"))
        g.put("P", "E3", self.printed("small-budgets", "=E2+B3-C3"))
        g.pull("P", "E3", 13)
        self.assertEqual([g.get("P", f"E{n}") for n in range(2, 14)], [float(r[4].replace(",", "")) for r in pot[1:]])
        g.put("S", "A1", "1200")
        g.put("S", "A2", self.printed("small-budgets", "=A1*2450/3950"))
        self.assertAlmostEqual(g.get("S", "A2") / 1200, 0.62, 2)
        g.put("W", "B1", "5")
        self.assertEqual(sum(g.put("W", "C1", self.printed("wedding-list", f)) or g.get("W", "C1") for f in ("=B1*42", "=B1*14", "=B1*4")), 300)


EXERCISES = """title: T
subtitle: S
author: A
---
# One
## The tab Sales
| Day | Cups | Price |
|---|---|---|
| 3 May 2027 | 4 | 2.50 |
| 4 May 2027 | 10 | 3 |
## 1. How much came in on each day?
Multiply.
## 2. How much in all?
Add up.
## Answers
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 1 | Sales D2 to D3 | =B2*C2 | 10.00 |
| 2 | Sales F1 | =SUM(D:D) | 40 |
| 2 | Sales F2 | =XLOOKUP("x",A:A,B:B) | #N/A |
| 2 | Sales F3 | =B2/SUM(B:B) | 28.6% |
| 2 | Sales F4 | =MAX(A:A) | 4 May 2027 |
"""


class Exercises(unittest.TestCase):
    def test_right_answers_pass_and_wrong_ones_are_named(self):
        self.assertEqual(book_exercises.problems(ebook_kit.parse(EXERCISES)), [])
        self.assertEqual(book_exercises.count(ebook_kit.parse(EXERCISES)), (2, 5))
        for old, new, word in (("| 40 |", "| 41 |", "the book says '41'"), ("28.6%", "28.5%", "28.5"), ("| 1 | Sales D2", "| 3 | Sales D2", "exercise 1 has no answer"), ("=MAX(A:A)", "=VLOOKUP(1,A:B,2)", "cannot be checked")):
            self.assertIn(word, " ".join(book_exercises.problems(ebook_kit.parse(EXERCISES.replace(old, new)))))

    def test_every_workbook_on_the_shelf(self):
        for key in ebook_kit.keys():
            book = ebook_kit.load(key)
            if any(b[0] == "table" and b[1][0] == book_exercises.HEAD for c in book["chapters"] for b in c["blocks"]):
                self.assertEqual(book_exercises.problems(book), [], key)


if __name__ == "__main__":
    unittest.main()
