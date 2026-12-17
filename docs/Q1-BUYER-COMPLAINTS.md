# Q1-C — buyer complaints turned into pack checks

Read on 17 Dec 2026 from public pages only (no login, nothing posted): Trustpilot reviews of digital planner
shops, and Etsy shop FAQ / listing text for Google Sheets budget templates. Sources are in
`buyer_complaints.SOURCES`. Few reviews were readable without a login, so this is a short list of patterns,
not counted numbers.

| Complaint seen | Check (buyer_complaints.py) | Our packs today |
|---|---|---|
| Hard to set up, no clear instructions | `how_to`: README has "How to use" with 3+ steps and the Start here guide | pass (every built pack) |
| Printed the wrong size (scaling, A4 vs US Letter) | `sizes`: each paper PDF in A4 AND US Letter | pass |
| same | `print_note`: README says Actual Size / 100% (new "## Printing" section) | pass (added now) |
| same | `print_test`: `print-test-page.pdf` (10 cm line, 4 inch line, 2 cm square) | built only when on (see below) |
| Needed another (paid) app to use it | `no_extra_app`: no "requires GoodNotes"-style wording | pass |
| Spreadsheet worked in one program only | `sheets_file`: a real .xlsx (opens in Excel and Google Sheets) | pass |
| Wrong year on pages or pictures | already `year_fresh` (P1-E) | not repeated |

- `product_builder.buyer_checks(folder)` runs the checks on a built pack; `buyer_complaints.line()` gives one
  line for the lead, for example `complaints 5/5`. The buyer-ready score (Q1-E) uses them.
- The print test page is a NEW buyer file, so it is a visible change: `PRINT_TEST_DEFAULT = False` until the
  owner approves it in /pics. A spec with `print_test: True` gets it now. Preview of the page:
  `python -c "import pdf_print_test; pdf_print_test.make('print-test.pdf')"`.
- No buyer text promises a result. No medical, tax, legal or financial advice.
