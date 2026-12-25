"""Answers about lists and tables (job V2, path E)."""
from answer_pages import A

TASKS = (('Task', 't'), ('Status', 't'))
A('drop-down-list', 'lists', 'Add a Drop-Down List', 'Select the cells, choose Data, Data validation, List, and type the words with commas: open,in work,done.', 'Every selected cell then shows a small arrow.',
  '', TASKS, [('Call the bank', 'done'), ('Send the offer', 'in work'), ('Book the hall', 'open'), ('Order paper', '')],
  ('Select the cells that should get the menu, without the header.', 'Open Data, Data validation and choose “List”.', 'Type the words with commas, or point to cells that hold them. Press OK.'),
  ('If a new word is refused', 'The list only allows its own words. Add the word to the list, or change the error message to a warning.'),
  'Excel: Data, Data validation. LibreOffice: Data, Validity, “List”, one word per line. Google Sheets: Insert, Dropdown.', menus=(('B2:B5', ('open', 'in work', 'done')),), sheet='to-do-list',
  right=((('Count', 'n'), ('Status', 't')), [(('=COUNTIF(B:B,"open")', 1, 'n'), 'open'), (('=COUNTIF(B:B,"done")', 1, 'n'), 'done')]), say='In the file, click on a cell of column B to see the arrow. As everybody uses the same words, counting them works.')
A('dependent-drop-down', 'lists', 'Make a Second Drop-Down That Depends on the First', 'Give each word list a name, and use =INDIRECT(A2) as the source of the second menu.', 'The name of the list must be exactly the word chosen in the first menu.',
  '', (('Group', 't'), ('Item', 't'), ('Words in the list', 'n', '=COUNTA(INDIRECT(A{r}))')), [('Fruit', 'Pear', 3), ('Drinks', 'Tea', 2), ('Fruit', 'Apple', 3)],
  ('Write the lists side by side. Select the words of the first one and type its name, Fruit, into the box left of the formula bar. Do the same for Drinks.', 'Give column A a normal drop-down with the words Fruit,Drinks.', 'Give column B a drop-down of the type “List” and write =INDIRECT(A2) as the source.'),
  ('If the second menu is empty', 'The names do not match. A name has no spaces, so “Hot drinks” must be called Hot_drinks in both places.'),
  'Excel and LibreOffice work as described. Google Sheets does not take a formula in a dropdown: let a helper column bring the words and point the dropdown to it.',
  right=((('Fruit', 't'), ('Drinks', 't')), [('Apple', 'Tea'), ('Pear', 'Water'), ('Plum', None)]), names={'Fruit': '$E$2:$E$4', 'Drinks': '$F$2:$F$3'}, menus=(('A2:A4', ('Fruit', 'Drinks')), ('B2:B4', 'INDIRECT(A2)')),
  say='INDIRECT turns the word in A2 into the list of that name. Column C shows how many words it finds.', sheet='inventory-list')
A('remove-duplicates', 'lists', 'Remove Duplicates but Keep One', 'Select the list and choose Data, Remove duplicates. The first of each stays, the others are deleted.', 'To look before you delete, flag them with a formula.',
  'B2', (('Name', 't'), ('What to do', 't', '=IF(MATCH(A{r},A:A,0)=ROW(A{r}),"keep","delete")')), [('Asha', 'keep'), ('Noel', 'keep'), ('Asha', 'delete'), ('Mira', 'keep'), ('Noel', 'delete')],
  ('Make a copy of the tab first.', 'Write the formula next to the list and read through the rows with “delete”.', 'Then use Remove duplicates, or filter for “delete” and remove these rows.'),
  ('If two equal names are not found', 'One has a space at the end or another spelling. Clean the column with TRIM first.'),
  'Excel: Data, Remove duplicates. Google Sheets: Data, Data cleanup, Remove duplicates. LibreOffice: Data, More filters, Standard filter with “No duplications”; new versions have a command for it as well.',
  say='MATCH always finds the first one. If this row is the first one, it stays.', sheet='client-list')
A('highlight-duplicates', 'lists', 'Highlight Duplicates', 'Use a colour rule with the formula =COUNTIF(A:A,A2)>1.', 'Every value that stands in the column more than once gets the colour.',
  'B2', (('Number', 't'), ('Twice?', 't', '=IF(COUNTIF(A:A,A{r})>1,"twice","")')), [('K-07', 'twice'), ('K-11', ''), ('K-07', 'twice'), ('K-19', '')],
  ('Select the cells from A2 downwards.', 'Open Conditional formatting and choose the type with a formula.', 'Type =COUNTIF(A:A,A2)>1, pick a colour and press OK.'),
  ('If the wrong rows are coloured', 'The formula must name the first selected cell. If you selected from A2, write A2, not A1.'),
  'Excel also has a ready rule: Highlight cells, Duplicate values. In LibreOffice choose “Formula is”, in Google Sheets “Custom formula is”.', rules=(('A2:A5', 'COUNTIF($A$2:$A$5,A2)>1', 'soon'),), say='Column B uses the same test, so that you can filter for it.', sheet='key-log')
A('sort-by-date', 'lists', 'Sort by Date', 'Select the whole table and choose Data, Sort, the date column, oldest first.', 'If the order is wrong, some dates are text. Test them with =ISNUMBER(A2).',
  'C2', (('Date', 'd'), ('What', 't'), ('Real date?', 't', '=ISNUMBER(A{r})')), [('2027-01-04', 'call', 'TRUE'), ('2027-01-19', 'visit', 'TRUE'), (('14 March', None, 't'), 'call', 'FALSE'), ('2027-02-02', 'visit', 'TRUE')],
  ('Write the test next to the dates. FALSE means text.', 'Type these dates again, with day, month and year.', 'Select all columns and sort by the date column.'),
  ('If all first days of the month stand together', 'The dates are text and are sorted like words: 01.02. comes before 02.01.'), 'Excel and Google Sheets: Data, Sort. LibreOffice: Data, Sort, with a tick “Range contains column labels”.', sheet='call-log')
A('sort-whole-rows', 'lists', 'Sort Without Mixing Up the Rows', 'Click on one cell of the table, select nothing, and choose Data, Sort. Then whole rows move together.', 'A number column brings the old order back at any time.',
  '', (('No.', 'n'), ('Name', 't'), ('Points', 'n')), [(1, 'Asha', 70), (2, 'Noel', 95), (3, 'Mira', 82)],
  ('Number the rows once, before you sort.', 'Click into the table and open Sort. Check that the frame goes around all columns.', 'Sort by Points. Later sort by No. to get the old order back.'),
  ('If Excel asks about the other columns', 'You selected only one column. Choose “Expand the selection”, or the names will no longer fit the points.'),
  'Google Sheets sorts only what is selected, so select all columns there. LibreOffice asks if the selection should grow.', right=((('Best', 'n'), ('Name', 't')), [(('=MAX(C2:C4)', 95, 'n'), ('=INDEX(B:B,MATCH(E2,C:C,0))', 'Noel', 't'))]),
  say='A good test: note one pair before you sort, here Noel with 95. After sorting it must still be the same pair.', sheet='league-table')
A('filter-blanks', 'lists', 'Filter Out Blank Rows', 'Switch on the filter, open the arrow of the column and clear the tick “(Blanks)”.', 'To find only the empty ones, leave nothing but this tick.',
  'C2', (('Guest', 't'), ('Answer', 't'), ('Filled?', 't', '=IF(TRIM(B{r})="","empty","filled")')), [('Asha', 'yes', 'filled'), ('Noel', '', 'empty'), ('Mira', ' ', 'empty'), ('Theo', 'no', 'filled')],
  ('Click into the header row and choose Data, Filter.', 'Open the small arrow in the column with the gaps.', 'Go to the end of the list and clear the tick “(Blanks)”.'),
  ('If an empty row is still there', 'The cell holds a space, like Mira here. The helper column finds that too, so filter by it.'), 'Excel and Google Sheets: Data, Filter. LibreOffice: Data, AutoFilter, there the entry is called “(empty)”.', tweak='filter', sheet='guest-list')
A('number-rows', 'lists', 'Number Rows Automatically', 'Use =IF(B2="","",ROW(B2)-1). The number appears as soon as something stands in column B.', 'ROW gives the row of the cell, and the minus takes off the header.',
  'A2', (('No.', 'n', '=IF(B{r}="","",ROW(B{r})-1)'), ('Name', 't')), [(1, 'Asha'), (2, 'Noel'), (3, 'Mira'), ('', None)],
  ('Type the formula into the first cell under the header.', 'Pull it down further than you need. Empty rows stay empty.', 'If the table starts lower, take off more: with the header in row 4, use -4.'),
  ('If a number is missing after you delete a row', 'Fixed numbers were typed in. With the formula they close up again by themselves.'), 'Same in all three. For numbers that never change, for example invoices, type them by hand.', sheet='class-list')
A('row-colours', 'lists', 'Colour Every Second Row', 'Use a colour rule with the formula =MOD(ROW(),2)=0. It colours the even rows.', 'New rows get the right colour by themselves, also after sorting.',
  'C2', (('Item', 't'), ('Pieces', 'n'), ('Rest', 'n', '=MOD(ROW(A{r}),2)')), [('Shelf', 8, 0), ('Bracket', 16, 1), ('Lamp', 3, 0), ('Screws', 50, 1)],
  ('Select the table without its header.', 'Open Conditional formatting and choose the type with a formula.', 'Type =MOD(ROW(),2)=0 and pick a light colour.'),
  ('If the colours jump after filtering', 'Hidden rows are counted too. In Excel use “Format as table”, it colours only what you see.'), 'Excel: Home, Format as table is the quick way. Google Sheets: Format, Alternating colors. In LibreOffice use the rule.',
  rules=(('A2:C5', 'MOD(ROW(),2)=0', 'quiet'),), say='Column C shows the rest after dividing the row by 2. Rest 0 gets the colour.', sheet='price-list')
A('lock-cells', 'lists', 'Lock Cells So That Nobody Changes the Formulas', 'First unlock the cells for typing, then protect the sheet. All other cells are then locked.', 'The order matters, because every cell is selected as “locked” from the beginning.',
  '', (('Item', 't'), ('Pieces', 'n'), ('Price', 'n'), ('Amount', 'n', '=B{r}*C{r}')), [('Shelf', 8, 40, 320), ('Bracket', 16, 3.5, 56)],
  ('Select the cells that others may fill in. Open Format cells, Protection, and clear the tick “Locked”.', 'Choose Review, Protect sheet.', 'Leave the password empty, or write it down in a safe place.'),
  ('If you cannot type anywhere', 'You protected the sheet before you unlocked the cells. Remove the protection, do step 1, and protect again.'),
  'LibreOffice: Format, Cells, Cell protection, then Tools, Protect sheet. Google Sheets: Data, Protect sheets and ranges; there you choose people, not a password.', tweak='protect', say='In the file, columns A to C are open and the amounts are locked, without a password. It keeps out mistakes, it is not a safe.', sheet='invoice-template')
A('freeze-rows', 'lists', 'Freeze the Top Row', 'Choose View, Freeze panes, Freeze top row. The header stays while you scroll.', 'For more rows, click on the first cell that should move and choose Freeze panes.',
  '', (('Date', 'd'), ('What', 't'), ('Amount', 'n')), [(f'2027-01-{d:02d}', w, n) for d, w, n in ((4, 'Rent', 850), (5, 'Food', 32), (8, 'Phone', 20), (11, 'Food', 41), (15, 'Bus', 12), (19, 'Food', 28))],
  ('Scroll to the very top first.', 'Click on B2 if both row 1 and column A should stay, or on A2 for row 1 only.', 'Choose View, Freeze panes.'),
  ('If rows are missing at the top', 'You had scrolled down when you froze the sheet. Unfreeze, go to row 1, and freeze again.'), 'Google Sheets: View, Freeze, 1 row. LibreOffice: View, Freeze cells, Freeze first row.', tweak='freeze',
  say='The sample file is frozen already. Make its window small and scroll.', sheet='expense-report')
A('rows-to-columns', 'lists', 'Turn Rows Into Columns', 'Copy the table, click on an empty cell, and choose Paste special, Transpose.', 'If the copy should follow the original, use INDEX with the row number.',
  'D2 E2', (('Name', 't'), ('Points', 'n')), [('Asha', 70), ('Noel', 95), ('Mira', 82)],
  ('Select the table and copy it. Cutting does not work here.', 'Click on a free cell with enough space to the right.', 'Right click, Paste special, tick “Transpose”, OK.'),
  ('If you see #REF! in the copy', 'The formulas have moved with the cells. Paste the values only, together with “Transpose”.'), 'All three have it in the menu Paste special. =TRANSPOSE(A2:B4) does it as one formula; in older versions of Excel close it with Ctrl+Shift+Enter.',
  right=((('First', 't'), ('Second', 't'), ('Third', 't')), [(('=INDEX(A:A,2)', 'Asha', 't'), ('=INDEX(A:A,3)', 'Noel', 't'), ('=INDEX(A:A,4)', 'Mira', 't')), (('=INDEX(B:B,2)', 70, 'n'), ('=INDEX(B:B,3)', 95, 'n'), ('=INDEX(B:B,4)', 82, 'n'))]), sheet='gradebook')
