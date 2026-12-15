# Live rebuild handoff

The existing product pipeline now runs live_rebuild.run_daily after new packs and repairs. It attempts at most two restored live packs per UTC day, once per builder revision. It never contacts Gumroad. The old source and live listing copy remain unchanged; only a fully gated replacement ZIP enters the existing /files N folder. Packs without restored source files wait.

If inspected filenames, PDF page counts/titles/headings, workbook tabs/formulas/charts/validations or CSV columns change, the robot keeps the old ZIP and writes products/rebuild-handoffs/N.json privately. Claude's listing maintenance must review those changes before file replacement. Do not infer live promises from encrypted files on the Mac.

message_diet.py is reserved. Proposed integration inside its existing evening shop card:

    __import__('live_rebuild').evening_line(db_path)

This returns one spoken Tenglish line with /files N. It sends no separate notification. The existing file command already serves the replacement ZIP; no tg_* change is needed.
