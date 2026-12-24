"""Answers about looking things up (job V2, path E)."""
from answer_pages import A

GOODS = (('Code', 't'), ('Item', 't'), ('Price', 'm'))
LIST = [('A-101', 'Oak shelf', 40.0), ('A-102', 'Bracket', 3.5), ('A-103', 'Lamp', 28.0)]

A('vlookup', 'lookup', 'VLOOKUP, Step by Step', 'Use =VLOOKUP(E2,A:C,3,FALSE): find E2 in the first column of A to C and bring the third column.', 'FALSE at the end means “only an exact match”. You nearly always want it.',
  'F2', GOODS, LIST, ('What do I look for? The code in E2.', 'Where? In A:C, and the code must stand in the first of these columns.', 'Which column do I want back? Count from the left: price is number 3. End with FALSE.'),
  ('If you see #N/A', 'The code is not in the first column. Look for a space at the end, or for a number that is stored as text.'), 'Same in all three. Without FALSE all of them take “nearly the same” and can bring a wrong price without a warning.',
  right=((('Code', 't'), ('Price', 'm', '=VLOOKUP(E{r},A:C,3,FALSE)')), [('A-102', '3.50'), ('A-103', '28.00')]), sheet='price-list')
A('vlookup-another-sheet', 'lookup', 'VLOOKUP From Another Sheet', 'Write the name of the other tab and a ! before the columns: =VLOOKUP(A2,Prices!A:B,2,FALSE).', 'A tab name with a space needs quotes: \'Price list\'!A:B.',
  'C2', (('Code', 't'), ('Quantity', 'n'), ('Price each', 'm', '=VLOOKUP(A{r},Prices!A:B,2,FALSE)'), ('Amount', 'm', '=B{r}*C{r}')), [('A-102', 4, '3.50', '14.00'), ('A-101', 1, '40.00', '40.00')],
  ('Type =VLOOKUP(A2, and then click on the other tab.', 'Select the two columns there. The program writes the name and the ! for you.', 'Go on typing: comma, number of the column, comma, FALSE, bracket.'),
  ('If you see #REF!', 'The other tab was deleted, or the column number is larger than the area. A:B has only two columns.'),
  'In LibreOffice the tab name may be shown with a dot, Prices.A:B, in its own files. For another file Google Sheets needs IMPORTRANGE.', tab2=('Prices', (('Code', 't'), ('Price', 'm')), [(r[0], r[2]) for r in LIST]), sheet='purchase-order')
A('vlookup-na', 'lookup', 'VLOOKUP Returns #N/A Although the Match Exists', 'The two cells only look the same. Most often one has a space at the end, so clean it: =VLOOKUP(TRIM(D2),A:B,2,FALSE).', 'The other usual reason: one is a number and the other is text.',
  'F2', (('Code', 't'), ('Price', 'm')), [('A-101', 40.0), ('A-102', 3.5), ('A-103', 28.0)], ('Compare the length of both cells with LEN. Here the code has 5 signs, but D2 has 6.', 'Clean the search word with TRIM, or clean the list itself.', 'For numbers stored as text, turn them into numbers with VALUE.'),
  ('If TRIM does not help', 'The space may be a special one from a web page. Replace it: =SUBSTITUTE(D2,CHAR(160),"").'), 'The same traps exist in all three programs, and TRIM works in each of them.',
  right=((('Search word', 't'), ('Plain', 'm', '=VLOOKUP(D{r},A:B,2,FALSE)'), ('With TRIM', 'm', '=VLOOKUP(TRIM(D{r}),A:B,2,FALSE)'), ('Length', 'n', '=LEN(D{r})')), [('A-102 ', '#N/A', '3.50', 6), ('A-103', '28.00', '28.00', 5)]),
  say='You cannot see the space after A-102 in D2, but LEN counts it.', sheet='inventory-list')
A('index-match', 'lookup', 'INDEX and MATCH Explained', 'MATCH finds the row, INDEX brings the value from that row: =INDEX(B:B,MATCH(E2,A:A,0)).', 'Read it from the inside: first the place, then the content.',
  'F2 G2', GOODS, LIST, ('Start with MATCH alone: =MATCH(E2,A:A,0) says in which row the code stands.', 'Put it into INDEX, together with the column you want back.', 'The 0 means “exact match”. Do not leave it out.'),
  ('If you see #N/A', 'MATCH has not found the word. Test it alone, and check for spaces.'), 'Same in all three. It keeps working when somebody inserts a column, while VLOOKUP with a fixed 3 does not.',
  right=((('Code', 't'), ('Item', 't', '=INDEX(B:B,MATCH(E{r},A:A,0))'), ('Row', 'n', '=MATCH(E{r},A:A,0)')), [('A-103', 'Lamp', 4), ('A-101', 'Oak shelf', 2)]), sheet='inventory-list')
A('lookup-left', 'lookup', 'Look Up a Value to the Left', 'VLOOKUP cannot look to the left. Use =INDEX(A:A,MATCH(E2,B:B,0)) instead.', 'It searches column B and brings column A, although A stands before B.',
  'F2', GOODS, LIST, ('Name the column you want back first: A:A.', 'Then the search word and the column in which it stands: E2 and B:B.', 'Close with 0 for an exact match.'),
  ('If the wrong row comes back', 'The two columns start in different rows, for example A1 and B2. Use whole columns, or the same rows in both.'), 'Works in all three. With XLOOKUP the direction does not matter either: =XLOOKUP(E2,B:B,A:A).',
  right=((('Item', 't'), ('Code', 't', '=INDEX(A:A,MATCH(E{r},B:B,0))')), [('Lamp', 'A-103'), ('Bracket', 'A-102')]), sheet='equipment-checkout-log')
A('last-value', 'lookup', 'Get the Last Value in a Column', 'For numbers use =LOOKUP(9.99E+307,B:B). It brings the last number, however long the list gets.', 'It jumps over empty cells.',
  'D2', (('Day', 't'), ('Balance', 'n')), [('Mon', 120), ('Tue', 95), ('Wed', None), ('Thu', 143)], ('Put the formula outside of column B.', 'Copy it as it is. The strange number is simply larger than anything you will ever type.', 'For the last word in a list without gaps, use INDEX with COUNTA.'),
  ('If you see #N/A', 'There is no number in the column. Perhaps the numbers are stored as text.'), 'All three understand it. In a new Excel you can also write =TAKE(B2:B5,-1), which does not jump over gaps.',
  right=((('Result', 'n'), ('What it is', 't')), [(('=LOOKUP(9.99E+307,B:B)', 143, 'n'), 'last number'), (('=INDEX(A:A,COUNTA(A:A))', 'Thu', 't'), 'last word')]), sheet='petty-cash-log')
A('xlookup-or-vlookup', 'lookup', 'XLOOKUP or VLOOKUP: Which One to Use', 'Take XLOOKUP if everybody has a new version. It is shorter, looks both ways and has its own text for “not found”.', 'Take VLOOKUP or INDEX with MATCH if the file must open everywhere.',
  'F2 G2', GOODS, LIST, ('XLOOKUP names two columns: where to search and what to bring.', 'The fourth part is the text when nothing is found.', 'VLOOKUP names one block and a number for the column, and needs IFERROR for the text.'),
  ('If you see #NAME?', 'The program is too old and does not know XLOOKUP. Use the second formula.'), 'XLOOKUP is in Excel 2021 and Microsoft 365, in Google Sheets, and in LibreOffice since version 24.8.',
  right=((('Code', 't'), ('XLOOKUP', 't', '=XLOOKUP(E{r},A:A,B:B,"not found")'), ('VLOOKUP', 't', '=IFERROR(VLOOKUP(E{r},A:C,2,FALSE),"not found")')), [('A-103', 'Lamp', 'Lamp'), ('A-999', 'not found', 'not found')]), sheet='price-list')
A('if-between', 'lookup', 'IF a Number Is Between Two Numbers', 'Use AND inside IF: =IF(AND(A2>=10,A2<=20),"yes","no").', 'Excel does not understand 10<=A2<=20.',
  'B2 C2', (('Number', 'n'), ('10 to 20?', 't', '=IF(AND(A{r}>=10,A{r}<=20),"yes","no")'), ('Outside?', 't', '=IF(OR(A{r}<10,A{r}>20),"outside","")')), [(9, 'no', 'outside'), (10, 'yes', ''), (15, 'yes', ''), (20.5, 'no', 'outside')],
  ('Write the lower and the upper limit as two tests.', 'Join them with AND when both must be true, with OR when one is enough.', 'Test the limits themselves, here 10 and 20. That is where mistakes hide.'),
  ('If everything says “yes”', 'You wrote 10<=A2<=20. The program first makes TRUE or FALSE out of the left part and then compares that with 20.'), 'Same in all three. Google Sheets also has ISBETWEEN(A2,10,20).', sheet='stock-count-sheet')
A('nested-if-grades', 'lookup', 'Turn Points Into Grades', 'Start with the highest limit: =IF(B2>=90,"A",IF(B2>=80,"B",IF(B2>=70,"C","D"))).', 'With more than four steps a small table and VLOOKUP are easier to read.',
  'C2 D2', (('Name', 't'), ('Points', 'n'), ('With IF', 't', '=IF(B{r}>=90,"A",IF(B{r}>=80,"B",IF(B{r}>=70,"C","D")))'), ('With a table', 't', '=VLOOKUP(B{r},F:G,2,TRUE)')),
  [('Asha', 92, 'A', 'A'), ('Noel', 80, 'B', 'B'), ('Mira', 71, 'C', 'C'), ('Theo', 55, 'D', 'D')], ('Begin with the best grade and go down. The first true test wins.', 'Close as many brackets as you have opened IFs.', 'For the table, sort the limits from small to large and end VLOOKUP with TRUE.'),
  ('If everybody gets a C', 'The tests start with the lowest limit. 92 is also larger than 70, so the first test is already true.'), 'Works everywhere. All three also know IFS, which needs no nested brackets.',
  right=((('From', 'n'), ('Grade', 't')), [(0, 'D'), (70, 'C'), (80, 'B'), (90, 'A')]), sheet='gradebook')
A('blank-instead-of-0', 'lookup', 'Show Blank Instead of 0', 'Ask first if the cell is empty: =IF(A2="","",A2).', 'A formula that points to an empty cell shows 0 otherwise.',
  'C2', (('Cell', 'n'), ('Plain =A2', 'n', '=A{r}'), ('With IF', 'n', '=IF(A{r}="","",A{r})')), [(5, 5, 5), (None, 0, ''), (7, 7, 7)],
  ('Put your own formula in place of the last A2.', 'Use the same test for a sum: =IF(A2="","",A2*B2).', 'If you only do not want to see zeros, leave the formula and use the number format 0;-0;;@'),
  ('If later sums show #VALUE!', 'The empty text "" is not a number, and + cannot use it. Add up with SUM, which skips it.'), 'Same in all three. Excel can also hide all zeros of a tab in its advanced options.', sheet='cash-flow-forecast')
