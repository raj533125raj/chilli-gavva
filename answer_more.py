"""Answers about printing, charts, text and error messages (job V2, path E)."""
from answer_pages import A

STOCK = (('Item', 't'), ('Place', 't'), ('Pieces', 'n'), ('Price', 'm'))
ROWS = [('Oak shelf', 'Row 1', 8, 40.0), ('Bracket', 'Row 1', 16, 3.5), ('Lamp', 'Row 2', 3, 28.0), ('Screws', 'Row 3', 50, 1.2), ('Paint', 'Row 3', 6, 12.0)]
MONTHS = [('Jan', 40), ('Feb', 55), ('Mar', 35), ('Apr', 70)]

A('print-on-one-page', 'printing', 'Print a Sheet on One Page and Still Read It', 'Choose landscape and “Fit all columns on one page”. Let the rows run on to a second page.', 'If the program must go below about 60%, the print gets too small to read.',
  '', STOCK, ROWS, ('Open File, Print, and look at the preview.', 'Turn the page to landscape and make the margins narrow.', 'Choose “Fit all columns on one page”, not “Fit sheet on one page”.'),
  ('If the print is tiny', 'A forgotten cell far to the right or far below counts as well. Set a print area around your table.'),
  'Excel: File, Print, the last box under Settings. LibreOffice: Format, Page style, Sheet, “Fit print range(s) to width/height”. Google Sheets: File, Print, Scale, “Fit to width”.', say='The sample file is set to one page in width.', sheet='inventory-list')
A('repeat-header-row', 'printing', 'Repeat the Header Row on Every Printed Page', 'Choose Page layout, Print titles, and click on row 1 in the field “Rows to repeat at top”.', 'You only see it in the preview and on paper, not in the sheet.',
  '', STOCK, ROWS, ('Open Page layout, Print titles.', 'Click into “Rows to repeat at top” and then on the number of row 1. The field shows the row.', 'Look at page 2 in the print preview.'),
  ('If the field is grey', 'You opened it from the print preview. Close the preview and go through Page layout.'), 'LibreOffice: Format, Print ranges, Edit, “Rows to repeat”. Google Sheets repeats frozen rows: freeze row 1 and keep the tick “Repeat frozen rows”.',
  tweak='titles', say='The sample file has this setting. Fill in more rows until there is a second page, and look at the preview.', sheet='class-list')
A('print-gridlines', 'printing', 'Print the Gridlines', 'Go to Page layout and put a tick at Gridlines, Print.', 'The grey lines on the screen are only a help and are not printed otherwise.',
  '', STOCK, ROWS, ('Open Page layout.', 'Find the box “Gridlines” and tick “Print”.', 'If you want lines only around the table, use borders instead.'),
  ('If some lines are missing', 'Cells with a fill colour cover the lines. Take the colour away, or give these cells borders.'), 'LibreOffice: Format, Page style, Sheet, tick “Grid”. Google Sheets: File, Print, Formatting, “Show gridlines”.', tweak='gridlines',
  say='The sample file prints its lines, also between empty cells inside the table.', sheet='stock-count-sheet')
A('print-area', 'printing', 'Set a Print Area', 'Select the cells you want on paper and choose Page layout, Print area, Set print area.', 'Notes and helper columns beside the table then stay off the page.',
  '', STOCK, ROWS, ('Select the table with its header.', 'Choose Page layout, Print area, Set print area.', 'Check the preview. If the table grows, set the area again.'),
  ('If new rows are not printed', 'The area is fixed. Set it again, or choose “Clear print area” and print the whole sheet.'), 'LibreOffice: Format, Print ranges, Define. Google Sheets has no fixed area: select the cells and choose “Selected cells” in the print window.',
  right=((('My notes', 't'),), [('ask for a new price',), ('not on paper',)]), say='In a real list the notes in column F would stay outside of the print area.', sheet='price-list')
A('page-numbers', 'printing', 'Add Page Numbers to the Footer', 'Choose Page layout, Page setup, Header/Footer, and take “Page 1 of ?” from the footer list.', 'The numbers appear in the preview and on paper only.',
  '', STOCK, ROWS, ('Open the small arrow in the corner of Page setup.', 'Go to Header/Footer and open the list under Footer.', 'Choose “Page 1 of ?” and look at the preview.'),
  ('If you see “Page &P” on paper', 'The code was typed with a mistake. In a custom footer it reads: Page &[Page] of &[Pages].'), 'LibreOffice: Format, Page style, Footer, Edit. Google Sheets: File, Print, Headers and footers, “Page numbers”.', say='The sample file has the numbers at the bottom right.', sheet='expense-report')

A('bar-chart', 'charts', 'Make a Bar Chart', 'Select the names and the numbers together, with the header, and choose Insert, Column chart.', 'Two columns are enough: words on the left, numbers on the right.',
  '', (('Month', 't'), ('Orders', 'n')), MONTHS, ('Select A1 to B5.', 'Choose Insert and the first column chart. For long names take the lying bars.', 'Click on the title and write what the reader should see, for example “April was the best month”.'),
  ('If the years become bars too', 'Years are numbers, so the program draws them. Leave the header above the years empty, or write them as text.'), 'Excel: Insert, Charts. LibreOffice: Insert, Chart, with a small assistant. Google Sheets: Insert, Chart, then choose the type at the side.',
  chart=dict(kind='bar', title='Orders per month', categories="'Answer'!$A$2:$A$5", series=[('Orders', "'Answer'!$B$2:$B$5")], data=MONTHS), sheet='sales-tracker')
COSTS = [('Rent', 50), ('Food', 25), ('Bus', 15), ('Phone', 10)]
A('pie-chart', 'charts', 'Make a Pie Chart With Percent', 'Select names and numbers, choose Insert, Pie, then add data labels and tick “Percentage”.', 'You do not have to calculate the percent. The chart does it.',
  '', (('What', 't'), ('Amount', 'n')), COSTS, ('Select the table without a total row.', 'Choose Insert, Pie chart.', 'Right click on the pie, Add data labels, then Format data labels: tick “Percentage”, take away “Value”.'),
  ('If one half of the pie is a single colour', 'The total row was selected too. It is as large as all others together.'), 'Google Sheets shows percent by itself. In LibreOffice right click, Insert data labels, then Format data labels, “Show value as percentage”.',
  chart=dict(kind='pie', title='Where the money goes', categories="'Answer'!$A$2:$A$5", series=[('Amount', "'Answer'!$B$2:$B$5")], data=COSTS), tweak='pie', say='A pie is good for up to five parts. With more parts a bar chart is easier to read.', sheet='party-budget')
A('average-line', 'charts', 'Add an Average Line to a Chart', 'Write the average next to every number, =AVERAGE(B:B), and add this column to the chart as a line.', 'As all its values are the same, the line is straight.',
  'C2', (('Month', 't'), ('Orders', 'n'), ('Average', 'n', '=AVERAGE(B:B)')), [(m, n, 50) for m, n in MONTHS], ('Pull the formula down next to all numbers.', 'Select all three columns and insert a column chart.', 'Right click on the bars of the average, “Change series chart type”, and choose Line.'),
  ('If the line goes up and down', 'The formula has moved while you pulled it down, for example to B3:B6. With B:B it stays the same.'), 'Excel and Google Sheets: Combo chart. LibreOffice: chart type “Column and line”.',
  chart=dict(kind='bar', title='Orders and their average', categories="'Answer'!$A$2:$A$5", series=[('Orders', "'Answer'!$B$2:$B$5"), ('Average', "'Answer'!$C$2:$C$5")], data=MONTHS, line=50), say='In the sample file the average is still drawn as bars, so that you can do the last step yourself.', sheet='sales-tracker')

A('combine-names', 'text', 'Combine First and Last Name', 'Join the cells with & and put a space between them: =A2&" "&B2.', 'With a middle name that is sometimes missing, put TRIM around it.',
  'D2 E2', (('First', 't'), ('Last', 't'), ('Middle', 't'), ('Name', 't', '=A{r}&" "&B{r}'), ('With middle', 't', '=TRIM(A{r}&" "&C{r}&" "&B{r})')), [('Asha', 'Vale', None, 'Asha Vale', 'Asha Vale'), ('Noel', 'Hart', 'J.', 'Noel Hart', 'Noel J. Hart')],
  ('Write the formula next to the first name and pull it down.', 'For “Vale, Asha” use =B2&", "&A2.', 'Before you delete the old columns, copy the new one and paste it as values.'),
  ('If the names stick together', 'The space in quotes is missing. Write " " with one space between the quotes.'), 'The & sign works in all three. TEXTJOIN(" ",TRUE,A2:C2) is a newer way for many cells.', sheet='guest-list')
A('split-names', 'text', 'Split Names Into Two Columns', 'First name: =LEFT(A2,FIND(" ",A2)-1). Last name: =MID(A2,FIND(" ",A2)+1,99).', 'For a one-time job, Data, Text to columns with a space is quicker.',
  'B2 C2', (('Name', 't'), ('First', 't', '=LEFT(A{r},FIND(" ",A{r})-1)'), ('Rest', 't', '=MID(A{r},FIND(" ",A{r})+1,99)')), [('Asha Vale', 'Asha', 'Vale'), ('Noel Hart', 'Noel', 'Hart'), ('Mira van Dam', 'Mira', 'van Dam')],
  ('Keep two empty columns to the right.', 'Write both formulas and pull them down.', 'Look through names with three parts. No formula can know if the middle part belongs to the first or to the last name.'),
  ('If you see #VALUE!', 'There is no space in the cell. Use =IFERROR(LEFT(A2,FIND(" ",A2)-1),A2) to keep the single name.'), 'Same formulas everywhere. Text to columns is under Data in all three; Google Sheets also has =SPLIT(A2," ").', sheet='client-list')
A('remove-spaces', 'text', 'Remove Extra Spaces', 'Use =TRIM(A2). It takes away spaces at both ends and leaves one between words.', 'Spaces from web pages need one more step: SUBSTITUTE with CHAR(160).',
  'B2', (('Text', 't'), ('Clean', 't', '=TRIM(A{r})'), ('Length before', 'n', '=LEN(A{r})'), ('After', 'n', '=LEN(B{r})')), [('  Noel  Hart ', 'Noel Hart', 13, 9), ('Asha Vale ', 'Asha Vale', 10, 9), ('Mira', 'Mira', 4, 4)],
  ('Write the formula next to the column.', 'Compare the lengths. If they differ, there were extra spaces.', 'Copy the clean column and paste it as values over the old one.'),
  ('If a space stays', 'It is a special one. Use =TRIM(SUBSTITUTE(A2,CHAR(160)," ")).'), 'Excel and Google Sheets agree. LibreOffice can write CHAR(160) in another way on some systems; UNICHAR(160) is the safe form there.', sheet='class-list')
A('uppercase', 'text', 'Change Text to Uppercase', 'Use =UPPER(A2) for ALL CAPITALS, =LOWER(A2) for small letters.', '=PROPER(A2) makes the first letter of each word large.',
  'B2 C2', (('Text', 't'), ('Upper', 't', '=UPPER(A{r})'), ('Proper', 't', '=PROPER(A{r})'), ('Lower', 't', '=LOWER(A{r})')), [('asha vale', 'ASHA VALE', 'Asha Vale', 'asha vale'), ('NOEL HART', 'NOEL HART', 'Noel Hart', 'noel hart'), ("mira's shop", "MIRA'S SHOP", "Mira'S Shop", "mira's shop")],
  ('Write the formula into a free column.', 'Copy the result.', 'Paste it as values over the old text and delete the helper column.'),
  ('If PROPER writes Mira\'S', 'It starts a new word after every sign that is not a letter. Correct such names by hand.'), 'The three functions are the same everywhere. LibreOffice also has Format, Text, UPPERCASE, which changes the cell itself.', sheet='client-list')
A('text-before-character', 'text', 'Get the Text Before a Character', 'Use =LEFT(A2,FIND("-",A2)-1) for everything before the first “-”.', 'For the part after it use MID.',
  'B2 C2', (('Code', 't'), ('Before', 't', '=IFERROR(LEFT(A{r},FIND("-",A{r})-1),A{r})'), ('After', 't', '=IFERROR(MID(A{r},FIND("-",A{r})+1,99),"")')), [('TEA-250', 'TEA', '250'), ('COFFEE-1000-B', 'COFFEE', '1000-B'), ('SUGAR', 'SUGAR', '')],
  ('Put your own sign between the quotes, for example "@" or ",".', 'Leave IFERROR around it, so that a cell without the sign stays as it is.', 'Pull the formula down.'),
  ('If you see #VALUE!', 'The sign is not in the cell and IFERROR is missing.'), 'Works in all three. New versions of Excel also have TEXTBEFORE(A2,"-").', sheet='inventory-list')
A('text-to-number', 'text', 'Convert Text to Numbers', 'Use =VALUE(A2). Numbers stored as text stand on the left side of the cell and are not added up.', 'For a whole column, Data, Text to columns, Finish does the same without a formula.',
  'B2', (('Text', 't'), ('Number', 'n', '=VALUE(A{r})'), ('Text before?', 't', '=ISTEXT(A{r})')), [('12.50', '12.5', 'TRUE'), ('1,200', '1,200', 'TRUE'), (' 7', 7, 'TRUE')],
  ('Write the formula next to the column.', 'Check the sum: SUM of the old column is 0, SUM of the new one is right.', 'Copy the numbers and paste them as values.'),
  ('If you see #VALUE!', 'There is something else in the cell, for example a unit such as “12 kg”. Take it out with SUBSTITUTE first.'), 'Point and comma follow the country setting of the program. 12.50 is a number in an English file, in a German one it may become a date.',
  right=((('Sum', 'n'), ('Of what', 't')), [(('=SUM(A2:A4)', 0, 'n'), 'the text'), (('=SUM(B2:B4)', '1,219.5', 'n'), 'the numbers')]), sheet='expense-report')
A('leading-zeros', 'text', 'Keep Leading Zeros', 'Give the column the format “Text” before you type, or bring the zeros back with =TEXT(A2,"00000").', 'A number has no zeros in front, so the program drops them.',
  'B2', (('Number', 'n'), ('Five places', 't', '=TEXT(A{r},"00000")')), [(42, '00042'), (7, '00007'), (12345, '12345')],
  ('Write as many zeros into the quotes as the code has places.', 'For a CSV file do not open it with a double click. Use Data, From text, and choose “Text” for this column.', 'Save the codes as text, as you never calculate with them.'),
  ('If the zeros are gone again after saving', 'A CSV file keeps no formats. The zeros are in the file, but the program drops them each time it opens the file.'),
  'LibreOffice asks when it opens a CSV: set the column to “Text” there. Google Sheets: File, Import, and clear the tick “Convert text to numbers”.', sheet='key-log')
A('line-break', 'text', 'Add a Line Break in a Formula', 'Join the parts with CHAR(10): =A2&CHAR(10)&B2.', 'Then switch on “Wrap text” for the cell, or you will not see it.',
  'D2', (('Name', 't'), ('Street', 't'), ('Town', 't'), ('Address', 't', '=A{r}&CHAR(10)&B{r}&CHAR(10)&C{r}')), [('Asha Vale', '12 Garden Street', 'Northfield', 'Asha Vale\n12 Garden Street\nNorthfield')],
  ('Put &CHAR(10)& where a new line should begin.', 'Select the cell and choose “Wrap text”.', 'When you type by hand, press Alt and Enter for a new line.'),
  ('If everything stays in one line', '“Wrap text” is off, or the row is too low. Double click on the line below the row number.'), 'On a Mac use Control, Option and Enter in Excel. In LibreOffice it is Ctrl and Enter, in Google Sheets Alt or Ctrl and Enter.', sheet='client-list')

A('value-error', 'errors', '#VALUE! Error', '#VALUE! means that a formula wanted a number and found text. Look for a word or a space in the cells it uses.', 'With plus and minus one word is enough; SUM skips it.',
  'D2', (('First', 'n'), ('Second', 'n'), ('With +', 'n', '=A{r}+B{r}'), ('With SUM', 'n', '=SUM(A{r},B{r})')), [(5, 3, 8, 8), (5, ('two', None, 't'), '#VALUE!', 5)],
  ('Click on the cell with the error and see which cells the formula uses.', 'Test each one with =ISTEXT(B3).', 'Replace the word with a number, or use SUM.'),
  ('A second usual reason', 'A cell that looks empty holds a space. Select it and press Delete.'), 'Excel and Google Sheets show #VALUE!. LibreOffice shows the same sign, and it can turn text such as "3" into a number, depending on its settings.', sheet='expense-report')
A('ref-error', 'errors', '#REF! Error', '#REF! means that the formula points to a cell that no longer exists, mostly because a row or column was deleted.', 'Undo at once with Ctrl+Z, or write the right cell in place of #REF!.',
  'D2', (('Item', 't'), ('Price', 'n')), [('Shelf', 40), ('Lamp', 28), ('Paint', 12)], ('Press Ctrl+Z if it has just happened.', 'Otherwise click on the cell and look for #REF! inside the formula.', 'Write the right cell there. Use whole areas, SUM(B2:B4), they survive when a row is deleted.'),
  ('In VLOOKUP it means something else', 'The column number is larger than the area. A:B has two columns, so 3 is not possible.'), 'Same sign in all three. LibreOffice can also show Err:524 for a wrong reference in older files.',
  right=((('Result', 'n'), ('Formula', 't')), [(('=SUM(B2:B4)', 80, 'n'), 'SUM of an area'), (('=VLOOKUP("Lamp",A:B,3,FALSE)', '#REF!', 'n'), 'column 3 of 2'), (('=VLOOKUP("Lamp",A:B,2,FALSE)', 28, 'n'), 'column 2 of 2')]), sheet='price-list')
A('name-error', 'errors', '#NAME? Error', '#NAME? means that the program does not know a word in your formula: a typing mistake, or text without quotes.', 'Correct the name of the function, or put the text between quotes.',
  'D2 D3', (('Typed', 't'), ('It showed', 't'), ('Why', 't'), ('Corrected', 'n')), [('SUMM(F2:F4)', '#NAME?', 'SUMM is not a function', ('=SUM(F2:F4)', 80, 'n')), ('IF(F2>30,high,low)', '#NAME?', 'text without quotes', ('=IF(F2>30,"high","low")', 'high', 't'))],
  ('Read the formula letter by letter. A known function gets capital letters by itself, a wrong one stays small.', 'Put every word that is not a function or a cell between quotes.', 'Check if the function is new, for example XLOOKUP in an old program.'),
  ('When you got the file from somebody else', 'Their program may have functions that yours lacks. You then often see _xlfn. in front of the name.'), 'Excel and LibreOffice show #NAME?. Google Sheets does too and tells you the unknown word when you point at the cell.',
  right=((('Price', 'n'),), [(40,), (28,), (12,)]), sheet='price-list')
A('num-error', 'errors', '#NUM! Error', '#NUM! means that the sum is not possible with these numbers, for example the root of a negative number.', 'In DATEDIF it means that the first date is later than the second.',
  'C2', (('Number', 'n'), ('Root', 'n', '=SQRT(A{r})'), ('With a test', 't', '=IF(A{r}<0,"not possible",SQRT(A{r}))')), [(16, 4, 4), (-4, '#NUM!', 'not possible'), (0, 0, 0)],
  ('Look at the numbers that the formula uses, not at the formula.', 'Is one negative, 0 or much too large? Correct it.', 'If such a number can come up again, catch it with IF.'),
  ('With LARGE or SMALL', 'You asked for the tenth value of a list with nine numbers. That gives #NUM! too.'), 'Excel and Google Sheets show #NUM!. LibreOffice shows Err:502 or #NUM!, depending on the function.', sheet='loan-amortization-schedule')
A('spill-error', 'errors', '#SPILL! Error', '#SPILL! means that a formula wants to fill several cells and one of them is not empty.', 'Empty the cells below and to the right of the formula, and the results appear.',
  'C2', (('Name', 't'), ('Points', 'n'), ('Double', 'n', '=B{r}*2')), [('Asha', 70, 140), ('Noel', 95, 190), ('Mira', 82, 164)],
  ('Click on the cell with the error. A dotted frame shows where the results want to go.', 'Delete what stands in this frame. Sometimes it is only a space.', 'If you wanted one result per row, write B2 instead of B2:B4 and pull the formula down, as in this table.'),
  ('If the frame is empty', 'There may be merged cells in it, or the formula stands inside a formatted table. Spilling works in neither.'), 'Only Excel 2021 and Microsoft 365 show #SPILL!. Google Sheets shows #REF! in the same case, LibreOffice shows its own message or fills only one cell.', sheet='gradebook')
A('divide-by-zero', 'errors', 'Hide the #DIV/0! Error', 'Test the lower number first: =IF(B2=0,"",A2/B2).', 'The error only says that you divide by 0 or by an empty cell.',
  'D2', (('Total', 'n'), ('People', 'n'), ('Plain', 'n', '=A{r}/B{r}'), ('With a test', 'n', '=IF(B{r}=0,"",A{r}/B{r})')), [(120, 4, 30, 30), (80, None, '#DIV/0!', ''), (45, 3, 15, 15)],
  ('Put your division into the last part of IF.', 'Write "" for an empty cell, or a word such as "open".', 'Pull the formula down.'),
  ('Why not IFERROR?', 'IFERROR hides every error, also a real mistake such as a missing price. The test for 0 hides only this one.'), 'Same in all three programs.', sheet='price-comparison')
A('circular-reference', 'errors', 'Find a Circular Reference', 'Choose Formulas, the arrow next to Error checking, Circular references. Excel names the cell.', 'It means that a formula counts itself, mostly a SUM that includes its own cell.',
  'D2', (('Item', 't'), ('Price', 'n')), [('Shelf', 40), ('Lamp', 28), ('Paint', 12)], ('Go to the cell that Excel names. The status bar at the bottom shows it too.', 'Look for the cell\'s own name inside its formula. A sum in B5 must end at B4.', 'If you cannot find it, follow the arrows with “Trace precedents”.'),
  ('If the message comes back', 'There is a second circle, maybe on another tab. The menu names one after the other.'), 'LibreOffice shows Err:522 in the cell. Google Sheets shows #REF! and says “Circular dependency detected”.',
  right=((('Sum', 'n'), ('Why it is safe', 't')), [(('=SUM(B2:B4)', 80, 'n'), 'stands outside of column B')]), sheet='petty-cash-log')
A('not-calculating', 'errors', 'Excel Formula Does Not Calculate', 'Choose Formulas, Calculation options, Automatic. If it was “Manual”, the numbers only change when you press F9.', 'If you see the formula itself in the cell, the cell has the format “Text”.',
  'C2', (('Pieces', 'n'), ('Price', 'n'), ('Amount', 'n', '=A{r}*B{r}')), [(8, 40, 320), (16, 3.5, 56)], ('Press F9. If the numbers change now, switch the calculation to Automatic.', 'If the formula itself is shown, set the format to “General”, click into the cell and press Enter.', 'If all formulas on the tab are shown, press Ctrl and the key left of the 1 to switch the view back.'),
  ('If only one sum is wrong', 'Some of its numbers are text. They stand on the left side of the cell and are left out.'), 'LibreOffice: Data, Calculate, AutoCalculate. Google Sheets always calculates by itself.', sheet='invoice-template')
A('hash-signs', 'errors', '##### in a Cell', 'The column is too narrow for the number. Double click on the line between two column letters.', 'If the signs stay, the cell holds a negative date or time.',
  'D2', (('Start', 'h'), ('End', 'h'), ('Shows', 't'), ('Hours', 'n', '=MOD(B{r}-A{r},1)*24')), [('09:00', '17:00', '08:00', 8), ('22:00', '06:00', '########', 8)],
  ('Make the column wider with a double click on its right edge.', 'If that does not help, look at the format. Is it a date or a time?', 'For a time over midnight use MOD, as in column D.'),
  ('On paper only', 'The printer uses slightly wider letters. Make the column a little wider than the screen needs.'), 'LibreOffice shows ### for the same reasons. Google Sheets cuts nothing and shows a negative time with a minus.', say='Column C shows what Excel writes for a simple =B2-A2.', sheet='weekly-timesheet')
