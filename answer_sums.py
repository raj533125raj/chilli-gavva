"""Answers about adding up and counting (job V2, path E)."""
from answer_pages import A

DAYS = [('2027-01-04', 120), ('2027-01-19', 80), ('2027-02-02', '45.5'), ('2027-02-27', 30), ('2027-03-01', 12)]
DAYS = [(d, float(v)) for d, v in DAYS]
SALES = [('North', 'Tea', 40), ('South', 'Tea', 25), ('North', 'Coffee', 60), ('North', 'Tea', 15), ('South', 'Coffee', 50)]
SHOP = (('Area', 't'), ('What', 't'), ('Amount', 'n'))

A('sum-by-month', 'sums', 'Sum by Month', 'Use SUMIFS with the first day of the month and the first day of the next month.', 'Write the first day of each month into its own cell, then one formula works for all of them.',
  'E2', (('Date', 'd'), ('Amount', 'n')), DAYS, ('List the first day of each month: 1 January, 1 February and so on.', 'Write the formula next to the first one and pull it down.', 'Give the month cells the format "mmm yyyy", and they read Jan 2027.'),
  ('If every month shows 0', 'The dates in column A are text. Real dates stand on the right side of the cell.'), 'Same formula in all three. A pivot table does it too, but a formula also changes when you add a row.',
  right=((('Month', 'd'), ('Sum', 'n', '=SUMIFS(B:B,A:A,">="&D{r},A:A,"<"&EDATE(D{r},1))')), [('2027-01-01', 200), ('2027-02-01', '75.5'), ('2027-03-01', 12)]), say='EDATE adds one month to the first day, so the formula never has to know how long a month is.', sheet='expense-report')
A('percentage', 'sums', 'Calculate a Percentage', 'Divide the part by the whole and give the cell the percent format: =A2/B2.', 'You do not need “times 100”. The percent format does that.',
  'C2 F4', (('Part', 'n'), ('Whole', 'n'), ('Percent', 'p', '=A{r}/B{r}')), [(45, 60, '75.0%'), (12, 80, '15.0%'), (7, 8, '87.5%')],
  ('Write the part and the whole into two cells.', 'Type the formula and press the % button.', 'To get a part of a number, multiply: 15% of 240 is =F2*F3.'),
  ('If you see 7500%', 'The formula has “*100” and the cell has the percent format too. Take one of them away.'), 'No difference. All three have a % button in the toolbar.',
  right=((('', 't'), ('Value', 'n')), [('Number', 240), ('Percent', (0.15, None, 'p')), ('Result', ('=F2*F3', 36, 'n'))]), sheet='commission-calculator')
A('sum-between-dates', 'sums', 'Sum Between Two Dates', 'Use SUMIFS with two rules: not before the first date, not after the last one.', 'Put the two dates into cells, so that you can change them without touching the formula.',
  'E4', (('Date', 'd'), ('Amount', 'n')), DAYS, ('Write the two dates into E2 and E3.', 'Copy the formula. The & joins the sign with the date from the cell.', 'Add another pair if you need a third rule, for example one shop only.'),
  ('If you see 0', 'Look at the quotes: ">="&E2 is right, ">=E2" looks for the letters E2.'), 'Works the same in all three.',
  right=((('', 't'), ('Value', 'n')), [('From', ('2027-01-10', None, 'd')), ('To', ('2027-02-10', None, 'd')), ('Sum', ('=SUMIFS(B:B,A:A,">="&E2,A:A,"<="&E3)', '125.5', 'n'))]), sheet='expense-report')
A('percentage-increase', 'sums', 'Calculate a Percentage Increase', 'Subtract the old number from the new one and divide by the old one: =(B2-A2)/A2.', 'Give the cell the percent format. A minus means that it went down.',
  'C2', (('Old', 'n'), ('New', 'n'), ('Change', 'p', '=(B{r}-A{r})/A{r}')), [(80, 100, '25.0%'), (250, 200, '-20.0%'), (40, 46, '15.0%')],
  ('Write the old number first, then the new one.', 'Do not forget the brackets around B2-A2.', 'To raise a number by 15%, use =A2*1.15.'),
  ('If you see #DIV/0!', 'The old number is 0. There is no percentage for a rise from nothing, so show a word: =IF(A2=0,"new",(B2-A2)/A2).'), 'No difference between the programs.',
  say='From 80 to 100 it is 25% up, but from 100 back to 80 it is only 20% down. The old number decides.', sheet='price-list')
A('sum-visible-cells', 'sums', 'Sum Only the Visible Cells', 'Use =SUBTOTAL(109,B2:B6). It leaves out rows that a filter or your hand has hidden.', 'A normal SUM always counts every row.',
  'D2 D4', (('Area', 't'), ('Amount', 'n')), [('North', 40), ('South', 25), ('North', 20), ('South', 10), ('South', 5)],
  ('Put the formula outside the filtered rows, for example at the side or on top.', 'Set a filter on column A and choose North.', 'The first result now changes to 60, the normal sum stays at 100.'),
  ('If the sum still counts hidden rows', 'You may have used 9. SUBTOTAL(9,…) skips filtered rows only, 109 also skips rows that you have hidden by hand.'),
  'Excel, LibreOffice and Google Sheets all know 109. Hidden columns are counted in all of them.',
  right=((('Result', 'n'), ('How', 't')), [(('=SUBTOTAL(109,B2:B6)', 100, 'n'), 'visible rows'), (('=SUM(B2:B6)', 100, 'n'), 'all rows'), (('=SUMIFS(B:B,A:A,"North")', 60, 'n'), 'North, without a filter')]), say='Nothing is hidden here, so the first two results are the same.')
A('running-total', 'sums', 'Make a Running Total', 'Add the amount of this row to the total above: =SUM(C1,B2), then pull it down.', 'SUM skips the header word in C1, so the first row works without a special case.',
  'C2', (('Day', 'd'), ('Amount', 'n'), ('Total so far', 'n', '=SUM(C{p},B{r})')), [('2027-01-04', 10, 10), ('2027-01-05', 5, 15), ('2027-01-06', 20, 35), ('2027-01-07', -4, 31)],
  ('Type the formula into the first row under the header.', 'Pull it down as far as you have amounts.', 'When you insert a row, pull the formula through it again.'),
  ('If you see #VALUE!', 'You wrote =C1+B2. The plus sign cannot add the word in the header, SUM can.'), 'Same in all three programs.', say='Each row looks only at the cell above, so this stays quick in long lists.', sheet='petty-cash-log')
A('round-up', 'sums', 'Round Up to the Nearest 5', 'Use =CEILING(A2,5) to go up to the next 5.', 'For the nearest 5, up or down, use =MROUND(A2,5).',
  'B2 C2', (('Number', 'n'), ('Up to 5', 'n', '=CEILING(A{r},5)'), ('Nearest 5', 'n', '=MROUND(A{r},5)'), ('Up to 1', 'n', '=ROUNDUP(A{r},0)')), [(12, 15, 10, 12), (20, 20, 20, 20), (21.4, 25, 20, 22)],
  ('Choose what should happen to 12: up to 15, or to the nearest one, 10.', 'Put 10, 0.5 or 0.05 in place of the 5 for other steps.', 'Round at the end of a calculation, not in the middle.'),
  ('If you see #NUM!', 'One number is negative and the other is positive. MROUND wants both with the same sign.'), 'All three know these functions. ROUNDUP counts places after the point, so 0 means a whole number.', sheet='recipe-cost-calculator')
A('average-without-zeros', 'sums', 'Average Without the Zeros', 'Use =AVERAGEIF(B2:B6,"<>0").', 'Empty cells are left out anyway. Only a real 0 pulls the average down.',
  'D2', (('Day', 't'), ('Sold', 'n')), [('Mon', 8), ('Tue', 0), ('Wed', 6), ('Thu', 10), ('Fri', 0)],
  ('Decide first if a 0 means “nothing sold” or “closed”. Leave out only the closed days.', 'Write the area and "<>0" into AVERAGEIF.', 'Take ">0" instead if there are negative numbers that should not count.'),
  ('If you see #DIV/0!', 'All numbers are 0 or empty, so there is nothing to divide by. Put IFERROR around it: =IFERROR(AVERAGEIF(B2:B6,"<>0"),"").'), 'No difference between the three.',
  right=((('Average', 'n'), ('How', 't')), [(('=AVERAGEIF(B2:B6,"<>0")', 8, 'n'), 'without zeros'), (('=AVERAGE(B2:B6)', '4.8', 'n'), 'with zeros')]))
A('rank', 'sums', 'Rank Numbers When There Is a Tie', 'Use =RANK(B2,B:B). Two equal numbers get the same rank, and the next rank is left out.', 'To break the tie, count a second column too, for example the time.',
  'D2 E2', (('Name', 't'), ('Points', 'n'), ('Minutes', 'n'), ('Rank', 'n', '=RANK(B{r},B:B)'), ('Tie broken', 'n', '=COUNTIFS(B:B,">"&B{r})+COUNTIFS(B:B,B{r},C:C,"<"&C{r})+1')),
  [('Asha', 90, 41, 1, 1), ('Noel', 85, 38, 2, 3), ('Mira', 85, 35, 2, 2), ('Theo', 70, 30, 4, 4)],
  ('Write RANK next to the points.', 'If ties are not allowed, take the second formula and choose what decides.', 'Add 1 as the third part, RANK(B2,B:B,1), when the smallest number should win.'),
  ('If you see #N/A', 'The number is not in the list, for example because it is text. Turn it into a number first.'), 'RANK works in all three. Excel also has the newer name RANK.EQ, with the same result.', say='Noel and Mira have the same points. Mira was faster, so the second formula puts her first.', sheet='league-table')
A('sumif-two-conditions', 'sums', 'Sum With Two Conditions', 'Use SUMIFS: first the column to add up, then pairs of a column and a rule.', 'A row counts only when all rules are true.',
  'E2', SHOP, SALES, ('Start with the column of amounts.', 'Add the first pair: the area column and "North".', 'Add the second pair: the other column and "Tea". You can go on with more pairs.'),
  ('If you see #VALUE!', 'The columns do not have the same length. Use whole columns, or the same first and last row everywhere.'), 'Same in all three. SUMIF, without the S, takes only one rule and has the amounts at the end.',
  right=((('Sum', 'n'), ('Rule', 't')), [(('=SUMIFS(C:C,A:A,"North",B:B,"Tea")', 55, 'n'), 'North and tea'), (('=SUMIFS(C:C,A:A,"North",C:C,">=40")', 100, 'n'), 'North, 40 or more')]), sheet='sales-tracker')
A('weighted-average', 'sums', 'Calculate a Weighted Average', 'Multiply each number by its weight, add up, and divide by all weights.', 'SUMPRODUCT does the first two steps: =SUMPRODUCT(B2:B4,C2:C4)/SUM(C2:C4).',
  'F2', (('Part', 't'), ('Grade', 'n'), ('Weight', 'n')), [('Homework', 90, 20), ('Test', 80, 30), ('Exam', 70, 50)],
  ('Write the numbers and their weights side by side.', 'Take the same rows in both areas.', 'The weights may be percent, points or hours. They do not have to add up to 100.'),
  ('If you see #VALUE!', 'The two areas have a different length, for example B2:B4 and C2:C5.'), 'Same formula everywhere. Google Sheets has AVERAGE.WEIGHTED as a shorter way.',
  right=((('', 't'), ('Result', 'n')), [('Weighted', ('=SUMPRODUCT(B2:B4,C2:C4)/SUM(C2:C4)', 77, 'n')), ('Simple average', ('=AVERAGE(B2:B4)', 80, 'n'))]), sheet='weighted-grade-calculator')
A('percentage-of-total', 'sums', 'Show Each Number as Percent of the Total', 'Divide each number by the sum of its column: =B2/SUM(B:B).', 'Pull it down and choose the percent format.',
  'C2', (('What', 't'), ('Amount', 'n'), ('Share', 'p', '=B{r}/SUM(B:B)')), [('Rent', 120, '60.0%'), ('Food', 60, '30.0%'), ('Phone', 20, '10.0%')],
  ('Type the formula next to the first amount.', 'Pull it down. SUM(B:B) stays the whole column in every row.', 'Do not write a total below the amounts, or it will be counted as well.'),
  ('If all shares are half as large as they should be', 'A total row stands in the same column. Move it to another column, or sum only the rows with amounts.'), 'No difference between the programs.', sheet='party-budget')
A('sum-by-category', 'sums', 'Sum by Category', 'Use =SUMIF(A:A,D2,B:B): look for the word in column A, add up column B.', 'List every category once and pull the formula down.',
  'E2', (('Category', 't'), ('Amount', 'n')), [('Food', 32), ('Travel', 15), ('Food', 18), ('Home', 40), ('Travel', 25)],
  ('Write each category once into column D.', 'Type the formula next to the first one.', 'Check at the end: the sums together must be as large as the whole column.'),
  ('If a category shows too little', 'Some rows are written differently, for example “Food ” with a space at the end. A drop-down list keeps the words the same.'), 'Same in all three. Large and small letters make no difference.',
  right=((('Category', 't'), ('Sum', 'n', '=SUMIF(A:A,D{r},B:B)')), [('Food', 50), ('Travel', 40), ('Home', 40)]), sheet='expense-report')
A('top-5-values', 'sums', 'Find the Top 5 Values and Their Names', 'Use =LARGE(B:B,1) for the largest number, 2 for the second, and so on.', 'INDEX and MATCH then bring the name that belongs to it.',
  'E2 F2', (('Name', 't'), ('Sales', 'n')), [('Asha', 40), ('Noel', 75), ('Mira', 62), ('Theo', 18), ('Lena', 90), ('Omar', 55), ('Rosa', 31)],
  ('Write the numbers 1 to 5 below each other.', 'Put the LARGE formula next to them, then the name formula.', 'Use SMALL instead of LARGE for the five smallest.'),
  ('If the same name appears twice', 'Two people have the same number, and MATCH always takes the first. Make the numbers different with a tiny extra, or sort the table instead.'),
  'Works in all three. New versions of Excel and Google Sheets can also sort by formula with SORT, LibreOffice since version 24.8.',
  right=((('Place', 'n'), ('Sales', 'n', '=LARGE(B:B,D{r})'), ('Name', 't', '=INDEX(A:A,MATCH(E{r},B:B,0))')), [(1, 90, 'Lena'), (2, 75, 'Noel'), (3, 62, 'Mira'), (4, 55, 'Omar'), (5, 40, 'Asha')]), sheet='sales-tracker')
A('count-cells-with-text', 'sums', 'Count Cells That Contain a Word', 'Use =COUNTIF(A:A,"*tea*"). The stars stand for any letters before and after.', 'Without the stars only cells with exactly this word are counted.',
  'C2', (('Order', 't'),), [('Green tea',), ('Coffee',), ('Tea pot',), ('Black Tea',), ('Steak',)],
  ('Write the word between two stars and in quotes.', 'If the word stands in a cell, join it: "*"&D2&"*".', 'Look through what was counted once, as short words hide inside longer ones.'),
  ('If the number is too high', 'The word is also a part of another one. Here “Steak” counts, because it has “tea” in it.'),
  'Excel and Google Sheets know the stars at once. LibreOffice does too in Excel files; in its own files switch on “Enable wildcards in formulas” in the options.',
  right=((('Count', 'n'), ('What it counts', 't')), [(('=COUNTIF(A:A,"*tea*")', 4, 'n'), 'cells with tea in them'), (('=COUNTIF(A:A,"tea*")', 1, 'n'), 'cells that begin with tea'), (('=COUNTIF(A:A,"Coffee")', 1, 'n'), 'exactly Coffee')]))
A('count-blank-cells', 'sums', 'Count Cells That Are Not Empty', 'Use =COUNTA(B2:B7) for cells with something in them.', 'For the empty ones there is =COUNTBLANK(B2:B7).',
  'D2 D3', (('Guest', 't'), ('Answer', 't')), [('Asha', 'yes'), ('Noel', ''), ('Mira', 'no'), ('Theo', 'yes'), ('Lena', ''), ('Omar', 'yes')],
  ('Name exact rows. A whole column would count a million empty cells.', 'COUNT, without the A, counts numbers only.', 'For one kind of answer use COUNTIF with "yes".'),
  ('If an empty cell is counted', 'It holds a space or a formula that shows nothing. Select the cell and press Delete.'), 'Same names in all three. A formula that gives "" counts as filled for COUNTA and as empty for COUNTBLANK.',
  right=((('Count', 'n'), ('What it counts', 't')), [(('=COUNTA(B2:B7)', 4, 'n'), 'answers so far'), (('=COUNTBLANK(B2:B7)', 2, 'n'), 'still open'), (('=COUNTIF(B2:B7,"yes")', 3, 'n'), 'say yes')]), sheet='guest-list')
A('countif-two-conditions', 'sums', 'Count With Two Conditions', 'Use COUNTIFS with pairs of a column and a rule: both must be true.', 'For “one or the other” add up two COUNTIF formulas.',
  'E2 E3', SHOP, SALES, ('Write the first column and its rule, then the second pair.', 'Put rules with a sign into quotes: ">=50".', 'For “or”, add two formulas and make sure that no row is counted twice.'),
  ('If you see 0', 'A space or another spelling is in the way, or the numbers are stored as text.'), 'No difference between the three.',
  right=((('Count', 'n'), ('Rule', 't')), [(('=COUNTIFS(A:A,"North",C:C,">=40")', 2, 'n'), 'North and 40 or more'), (('=COUNTIF(C:C,"<20")+COUNTIF(C:C,">=50")', 3, 'n'), 'under 20 or from 50')]), sheet='attendance-sheet')
A('count-unique', 'sums', 'Count Unique Values', 'Use =SUMPRODUCT(1/COUNTIF(A2:A7,A2:A7)) to count every name once.', 'It works in every version, also in old ones.',
  'C2', (('Name', 't'),), [('Asha',), ('Noel',), ('Asha',), ('Mira',), ('Noel',), ('Asha',)],
  ('Write the same area three times, without empty cells in it.', 'A name that comes three times counts as three thirds, together 1.', 'In a new version you can write =COUNTA(UNIQUE(A2:A7)) instead.'),
  ('If you see #DIV/0!', 'There is an empty cell in the area. End the area at the last filled row.'), 'UNIQUE is in Google Sheets, in Excel since 2021 and in LibreOffice since 24.8. The formula above runs in all of them.',
  right=((('Count', 'n'), ('What it counts', 't')), [(('=SUMPRODUCT(1/COUNTIF(A2:A7,A2:A7))', 3, 'n'), 'different names'), (('=COUNTA(A2:A7)', 6, 'n'), 'all rows')]), sheet='visitor-log')
