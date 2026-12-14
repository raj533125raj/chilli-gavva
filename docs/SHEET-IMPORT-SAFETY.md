# Spreadsheet import safety

The checker recalculates with a bounded formula parser. It also flags import risks; it does not claim to have opened a file in Google Sheets or Numbers.

The portable baseline is scalar formulas and ordinary 2D bar, line, pie, area and scatter charts. VBA, external workbook links, data connections, array/spill formulas, modern array functions, range arithmetic in SUMPRODUCT, and other chart types need a real app import check. Unknown functions are flagged for review, rather than declared broken.

Google says Excel macros must be recreated with Apps Script: [Google macro guidance](https://support.google.com/docs/answer/9331168?hl=en). Apple's feature and function matrix documents import differences: [Numbers compatibility](https://www.apple.com/numbers/compatibility/). Check these sources again before promising app support.

The normal factory run audits every discovered ready/live pack once per owner day. Each pack extraction uses one temporary directory and is removed before the next. Reports stay in the private sheet_audits table. A failed live pack queues an existing evening-only Agent board event; the exact sheet line is available through /more. Ready-only failures and clean live packs queue nothing. No separate daily message is sent.

For a sheet-specific label in the short evening card, Claude can append sheet_check.evening_line if that renderer is extended later. The current renderer is Claude-owned; this change uses its existing event interface.
