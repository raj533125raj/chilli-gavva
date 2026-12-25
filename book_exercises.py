"""book_exercises.py - proves the answers of a workbook of spreadsheet exercises (V3-J).

How such a book is written (ebook_texts/<key>.md):
  - A section whose title ends with "tab <Name>" holds the practice data: its first table is typed from A1, headings in row 1.
    It stays in the file for all later chapters; a later section with the same tab name replaces it.
  - An exercise is a section that starts with its number: "## 17. How many cups were sold in May?"
  - Answers stand in tables with the headings: No. | Cell | What you type | What you see
    Cell is "Sales H2" (tab, then address) or "Sales F2 to F9": the formula is typed in F2 and pulled down; what you see is F2.
    A row without a formula (a word or a number to type) is typed in as well. What you see may be a number, a date such as
    5 Mar 2027, words, or an error such as #N/A. Percent: 25%.

problems(book) lists every answer that is wrong, missing or not checkable; count(book) = (exercises, formulas proven).
"""
import datetime as dt
import re
import sys

import book_formula as bf
import ebook_kit
import sheet_check as sc

HEAD = ["No.", "Cell", "What you type", "What you see"]
TODAY = dt.date(2027, 6, 15)          # =TODAY() in the examples


def shown(value, seen):
    """Would a reader who sees `value` agree with the printed `seen`? The printed number decides how many decimals count."""
    seen = seen.strip()
    if isinstance(value, bool):
        return seen.upper() == str(value).upper()
    if isinstance(value, str) or value is None:
        return (value or "") == ("" if seen == "(empty)" else seen)
    plain = seen.replace(",", "")
    percent = plain.endswith("%")
    if re.fullmatch(r"-?\d+(\.\d+)?%?", plain):
        digits = len(plain.rstrip("%").partition(".")[2])
        return abs(value * (100 if percent else 1) - float(plain.rstrip("%"))) <= 0.5 * 10 ** -digits + 1e-9
    want = bf.typed(seen)
    return not isinstance(want, str) and want is not None and abs(value - want) < 1e-9


def run(book, today=TODAY):
    """[(number, cell, formula, seen, got, right)] of all answers, and the numbers of all exercises."""
    grid, out, asked = bf.Grid(today), [], []
    for chapter in book["chapters"]:
        head = ""
        for block in chapter["blocks"]:
            if block[0] == "h":
                head = block[1]
                number = re.match(r"(\d+)\. ", head)
                if number:
                    asked.append(int(number[1]))
                continue
            if block[0] != "table":
                continue
            rows = block[1]
            tab = re.search(r"\btab ([A-Z][a-z]+)$", head)
            if rows[0] == HEAD:
                for no, cell, typed, seen in rows[1:]:
                    where = re.fullmatch(r"([A-Z][a-z]+) ([A-Z]{1,2})(\d+)(?: to ([A-Z]{1,2})(\d+))?", cell)
                    if not where or (where[4] and where[4] != where[2]):
                        out.append((no, cell, typed, seen, "cell not understood", False))
                        continue
                    sheet, ref = where[1], where[2] + where[3]
                    try:
                        grid.put(sheet, ref, typed)
                        if where[5]:
                            grid.pull(sheet, ref, int(where[5]))
                        got = grid.get(sheet, ref)
                    except sc.Unsupported as problem:
                        out.append((no, cell, typed, seen, f"cannot be checked: {problem}", False))
                        continue
                    except sc.FormulaError as problem:
                        got = str(problem).split()[0]
                    out.append((no, cell, typed, seen, got, shown(got, seen)))
            elif tab:
                for key in [k for k in grid.cells if k[0] == tab[1]]:
                    del grid.cells[key]
                grid.fill(tab[1], "A1", rows)
                head = ""
    return out, asked


def problems(book, today=TODAY):
    answers, asked = run(book, today)
    bad = [f"{no} {cell}: {typed} shows {got!r}, the book says {seen!r}" for no, cell, typed, seen, got, right in answers if not right]
    if asked != list(range(1, len(asked) + 1)):
        bad.append("the exercises are not numbered 1, 2, 3 ...")
    answered = {int(no) for no, *_ in answers if no.isdigit()}
    bad += [f"exercise {n} has no answer" for n in asked if n not in answered]
    bad += [f"answer {n} has no exercise" for n in sorted(answered - set(asked))]
    return bad


def count(book):
    answers, asked = run(book)
    return len(asked), sum(typed.startswith("=") for _n, _c, typed, *_ in answers)


if __name__ == "__main__":
    from pathlib import Path
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    book = ebook_kit.parse(text)
    print("exercises, formulas:", count(book))
    for line in problems(book):
        print("  -", line)
