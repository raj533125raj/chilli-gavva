"""More short answers (job V2, endless list). Every phrase was read in a search box, see docs/V2-PHRASES.md."""
from answer_pages import A
# ---- list 13
A('quarter-from-date', 'dates', 'Get the Quarter From a Date', 'Divide the month by 3 and round up: =ROUNDUP(MONTH(A2)/3,0).', 'January to March gives 1, October to December gives 4.',
  'B2 C2', (('Date', 'd'), ('Quarter', 'n', '=ROUNDUP(MONTH(A{r})/3,0)'), ('With the year', 't', '="Q"&ROUNDUP(MONTH(A{r})/3,0)&" "&YEAR(A{r})')),
  [('2027-01-19', 1, 'Q1 2027'), ('2027-04-01', 2, 'Q2 2027'), ('2027-09-30', 3, 'Q3 2027'), ('2027-12-05', 4, 'Q4 2027')],
  ('Write the formula next to the first date.', 'Pull it down, and use the new column in a filter or a pivot table.', 'Does your business year begin in April? Take =ROUNDUP(MONTH(EDATE(A2,-3))/3,0).'),
  ('If you see #VALUE!', 'The cell holds text that only looks like a date. A real date stands on the right side of the cell.'), 'Same formula in all three. There is no ready function called QUARTER in Excel.',
  say='Month 9 divided by 3 is 3. Month 10 gives 3.33, and rounding up makes it 4.', sheet='sales-tracker', phrase='excel calculate quarter from date')
A('first-day-of-month', 'dates', 'First Day of the Month From a Date', 'Take the date, subtract its day and add one: =A2-DAY(A2)+1.', 'For the next month use =EOMONTH(A2,0)+1.',
  'B2 C2', (('Date', 'd'), ('First day', 'd', '=A{r}-DAY(A{r})+1'), ('Next month', 'd', '=EOMONTH(A{r},0)+1')),
  [('2027-01-19', '2027-01-01', '2027-02-01'), ('2027-02-28', '2027-02-01', '2027-03-01'), ('2027-12-31', '2027-12-01', '2028-01-01')],
  ('Write the formula next to the date.', 'If you see a number such as 46388, choose a date format.', 'Use the first day to group: all dates of one month now have the same value.'),
  ('If a time is in the cell too', 'The result keeps the hours. Cut them off first: =INT(A2)-DAY(A2)+1.'), 'Works the same in all three programs.',
  say='19 January minus 19 days is the last day of December. One day more is 1 January.', sheet='rent-payment-tracker', phrase='excel first day of month from date')
A('add-months-to-date', 'dates', 'Add Months to a Date', 'Use =EDATE(A2,B2). It moves the date by that many months; a minus goes back.', 'Years work too: 2 years are 24 months.',
  'C2', (('Start', 'd'), ('Months', 'n'), ('New date', 'd', '=EDATE(A{r},B{r})')),
  [('2027-01-15', 3, '2027-04-15'), ('2027-01-31', 1, '2027-02-28'), ('2027-03-10', -6, '2026-09-10'), ('2027-02-01', 24, '2029-02-01')],
  ('Write the start date and the number of months.', 'Type the formula and give the cell a date format.', 'For the last day of the month use EOMONTH instead of EDATE.'),
  ('If you add 30 days instead', 'Months have 28 to 31 days, so =A2+30 slips a little each time. EDATE keeps the day.'), 'No difference between the programs.',
  say='31 January plus one month gives 28 February, because February has no day 31.', sheet='subscription-tracker', phrase='excel add months to date')
A('hours-to-decimal', 'dates', 'Convert Hours and Minutes to Decimal', 'Multiply the time by 24 and choose a number format: =A2*24.', '7:30 becomes 7.5, and you can multiply it with an hourly rate.',
  'B2 D2', (('Time', 'h'), ('Decimal', 'n', '=A{r}*24'), ('Rate', 'n'), ('Pay', 'n', '=A{r}*24*C{r}')),
  [('07:30', '7.5', 20, 150), ('08:15', '8.25', 20, 165), ('00:45', '0.75', 20, 15)],
  ('Type the formula next to the time.', 'Change the format of the cell to “Number”.', 'To go back, divide by 24 and choose the format [h]:mm.'),
  ('If you see 12:00 instead of 7.5', 'The cell still has a time format. Choose “Number” or “General”.'), 'Works the same in all three programs.',
  say='A whole day is 1 for the program, so an hour is 1/24. Times 24 gives hours.', sheet='weekly-timesheet', phrase='excel convert hours to decimal')
A('time-difference-minutes', 'dates', 'Time Difference in Minutes', 'Subtract and multiply by 1440: =(B2-A2)*1440.', 'A day has 1440 minutes. For seconds multiply by 86400.',
  'C2 D2', (('Start', 'h'), ('End', 'h'), ('Minutes', 'n', '=ROUND((B{r}-A{r})*1440,0)'), ('Over midnight too', 'n', '=ROUND(MOD(B{r}-A{r},1)*1440,0)')),
  [('08:10', '09:00', 50, 50), ('13:45', '16:00', 135, 135), ('23:30', '00:15', '-1,395', 45)],
  ('Write both times into their own cells.', 'Type the formula, and set the format to “Number”.', 'If the end can be on the next day, use the second formula with MOD.'),
  ('If the result is negative', 'The end is after midnight. MOD adds the missing day.'), 'Works the same in all three programs.',
  say='ROUND removes tiny errors such as 49.9999999, which come from counting in parts of a day.', sheet='weekly-timesheet', phrase='excel time difference in minutes')
# ---- list 14
A('second-largest', 'lookup', 'Find the Second Largest Value', 'Use =LARGE(B2:B6,2). The 2 stands for second place, 3 for third.', 'SMALL does the same from the other end.',
  'E2 E3 E4', (('Name', 't'), ('Points', 'n')), [('Asha', 88), ('Noel', 95), ('Mira', 91), ('Theo', 95), ('Rosa', 70)],
  ('Type the formula with your own range.', 'To see whose value it is, look it up with INDEX and MATCH.', 'If the best value is there twice, take the second formula.'),
  ('If first and second are equal', 'LARGE counts both 95s. The second formula looks for the largest value below the best one.'), 'LARGE works everywhere. MAXIFS needs Excel 2019 or newer, LibreOffice 5.2 or Google Sheets.',
  right=((('Question', 't'), ('Answer', 'n')), [('Second place', ('=LARGE(B2:B6,2)', 95, 'n')), ('Second different value', ('=MAXIFS(B2:B6,B2:B6,"<"&MAX(B2:B6))', 91, 'n')), ('Second smallest', ('=SMALL(B2:B6,2)', 88, 'n'))]),
  sheet='league-table', phrase='excel second largest value')
A('max-if', 'lookup', 'Largest Value With a Condition (MAXIFS)', 'Use =MAXIFS(C2:C7,A2:A7,"North"): first the numbers, then where to look, then what to look for.', 'MINIFS gives the smallest one.',
  'F2 F3', (('Area', 't'), ('What', 't'), ('Amount', 'n')), [('North', 'Tea', 40), ('South', 'Tea', 90), ('North', 'Coffee', 60), ('North', 'Tea', 15), ('South', 'Coffee', 50), ('South', 'Tea', 20)],
  ('Mark the numbers first, then the column with the condition.', 'Add more pairs if you need a second condition.', 'Put the word into a cell and use the cell, so that you can change it.'),
  ('If you see #NAME?', 'Your Excel is older than 2019. Use =SUMPRODUCT(MAX((A2:A7="North")*C2:C7)) there.'), 'Google Sheets and LibreOffice (5.2 or newer) know MAXIFS too.',
  right=((('Question', 't'), ('Answer', 'n')), [('Largest in North', ('=MAXIFS(C2:C7,A2:A7,"North")', 60, 'n')), ('Largest tea in South', ('=MAXIFS(C2:C7,A2:A7,"South",B2:B7,"Tea")', 90, 'n')), ('Old versions', ('=SUMPRODUCT(MAX((A2:A7="North")*C2:C7))', 60, 'n'))]),
  sheet='sales-tracker', phrase='excel max if')
A('min-greater-than-0', 'lookup', 'Smallest Value Greater Than 0', 'Use =MINIFS(B2:B6,B2:B6,">0"). It leaves out zeros and empty cells.', 'A normal MIN would answer 0.',
  'E2 E3', (('Shop', 't'), ('Offer', 'n')), [('Shop A', 24), ('Shop B', 0), ('Shop C', 19), ('Shop D', None), ('Shop E', 31)],
  ('Type the range twice: once for the numbers, once for the rule.', 'Write the rule in quotes: ">0".', 'For the name of the shop use INDEX with MATCH on the result.'),
  ('If you see #NAME?', 'MINIFS came with Excel 2019. The second formula works in every version.'), 'Same in LibreOffice (5.2 or newer) and Google Sheets.',
  right=((('Way', 't'), ('Answer', 'n')), [('MINIFS', ('=MINIFS(B2:B6,B2:B6,">0")', 19, 'n')), ('Every version', ('=SMALL(B2:B6,COUNTIF(B2:B6,"<=0")+1)', 19, 'n')), ('Normal MIN', ('=MIN(B2:B6)', 0, 'n'))]),
  say='The second way counts the zeros and takes the number that comes after them.', sheet='price-comparison', phrase='excel min if greater than 0')
A('average-if', 'sums', 'Average With a Condition (AVERAGEIF)', 'Use =AVERAGEIF(A2:A7,"North",C2:C7): where to look, what to look for, what to average.', 'With two conditions take AVERAGEIFS; there the numbers come first.',
  'F2 F3', (('Area', 't'), ('What', 't'), ('Amount', 'n')), [('North', 'Tea', 40), ('South', 'Tea', 90), ('North', 'Coffee', 60), ('North', 'Tea', 20), ('South', 'Coffee', 50), ('South', 'Tea', 10)],
  ('Mark the column with the words, then type the word in quotes.', 'Mark the numbers.', 'For a second condition change to AVERAGEIFS and put the numbers in front.'),
  ('If you see #DIV/0!', 'No row fits, so there is nothing to average. Look for a spelling mistake or a space at the end.'), 'No difference between the three programs.',
  right=((('Question', 't'), ('Answer', 'n')), [('North', ('=AVERAGEIF(A2:A7,"North",C2:C7)', 40, 'n')), ('North and tea', ('=AVERAGEIFS(C2:C7,A2:A7,"North",B2:B7,"Tea")', 30, 'n')), ('Over 30 only', ('=AVERAGEIF(C2:C7,">30")', 60, 'n'))]),
  sheet='sales-tracker', phrase='excel average if')
A('sum-if-contains', 'sums', 'Sum if a Cell Contains Text', 'Put stars around the word: =SUMIF(A2:A6,"*tea*",B2:B6).', 'The star stands for any other letters, before or after the word.',
  'E2 E3', (('What', 't'), ('Amount', 'n')), [('Green tea', 12), ('Coffee', 30), ('Tea, black', 8), ('Teapot', 25), ('Cups', 14)],
  ('Type the word with a star on both sides.', 'To take the word from a cell, write "*"&D2&"*".', 'Look at the lines that were counted. A short word can hide in a longer one.'),
  ('If the sum is too high', '“Teapot” contains “tea” as well. Take a second rule away: minus SUMIF with "*teapot*".'), 'Google Sheets works the same. LibreOffice needs “Enable wildcards in formulas” (Options, Calc, Calculate); for Excel files it is on.',
  right=((('Question', 't'), ('Sum', 'n')), [('Contains tea', ('=SUMIF(A2:A6,"*tea*",B2:B6)', 45, 'n')), ('Without the pot', ('=SUMIF(A2:A6,"*tea*",B2:B6)-SUMIF(A2:A6,"*teapot*",B2:B6)', 20, 'n')), ('Begins with tea', ('=SUMIF(A2:A6,"tea*",B2:B6)', 33, 'n'))]),
  say='Capital and small letters make no difference here.', sheet='expense-report', phrase='excel sum if cell contains text')
# ---- list 15
A('remove-first-character', 'text', 'Remove the First Characters of a Cell', 'Use =MID(A2,2,100) to drop one character, =MID(A2,4,100) to drop three.', 'The first number says where the text you want to keep begins.',
  'B2 C2', (('Code', 't'), ('Without the first', 't', '=MID(A{r},2,100)'), ('Without the first 3', 't', '=MID(A{r},4,100)')),
  [('#1042', '1042', '42'), ('X-7718', '-7718', '718'), ('No. 55', 'o. 55', ' 55')],
  ('Count how many characters must go, and add 1.', 'Type the formula and pull it down.', 'To keep only the result, copy the column and paste it as values.'),
  ('If you cannot count with the result', 'MID always gives text. Put VALUE around it, or write =MID(A2,2,100)*1.'), 'Same in all three. The 100 only has to be larger than your longest text.',
  sheet='inventory-list', phrase='excel remove first character')
A('remove-last-character', 'text', 'Remove the Last Characters of a Cell', 'Use =LEFT(A2,LEN(A2)-1). For the last three characters write -3.', 'LEN counts the letters, LEFT keeps all but the last ones.',
  'B2 C2', (('Text', 't'), ('Without the last', 't', '=LEFT(A{r},LEN(A{r})-1)'), ('Without 3', 't', '=LEFT(A{r},LEN(A{r})-3)')),
  [('Oak shelf,', 'Oak shelf', 'Oak she'), ('1042 kg', '1042 k', '1042'), ('Lamp;', 'Lamp', 'La')],
  ('Decide how many characters must go.', 'Type the formula with this number at the end.', 'Only some cells end with a comma? Use =IF(RIGHT(A2,1)=",",LEFT(A2,LEN(A2)-1),A2).'),
  ('If you see #VALUE!', 'The cell is empty or shorter than the number you take away. Test it first: =IF(LEN(A2)<3,A2,LEFT(A2,LEN(A2)-3)).'), 'No difference between the programs.',
  sheet='client-list', phrase='excel remove last character')
A('remove-text-after', 'text', 'Remove Everything After a Character', 'Use =LEFT(A2,FIND("(",A2)-1). It keeps what stands before the bracket.', 'Put the sign you are looking for between the quotes.',
  'B2 C2', (('Text', 't'), ('Before the bracket', 't', '=TRIM(LEFT(A{r},FIND("(",A{r})-1))'), ('Never an error', 't', '=TRIM(LEFT(A{r},FIND("(",A{r}&"(")-1))')),
  [('Oak shelf (60 cm)', 'Oak shelf', 'Oak shelf'), ('Lamp (white)', 'Lamp', 'Lamp'), ('Paint', '#VALUE!', 'Paint')],
  ('Choose the sign after which everything must go.', 'Type the formula. TRIM takes away the space that is left at the end.', 'If the sign is missing in some cells, use the second formula.'),
  ('If you see #VALUE!', 'The sign does not stand in this cell. The second formula adds one at the end, so that FIND always finds it.'), 'Same in all three. New versions of Excel also have =TEXTBEFORE(A2,"(").',
  sheet='price-list', phrase='excel remove text after character')
A('last-word', 'text', 'Get the Last Word of a Cell', 'Use =TRIM(RIGHT(SUBSTITUTE(A2," ",REPT(" ",50)),50)).', 'It works for two words and for five, for names and for places.',
  'B2 C2', (('Text', 't'), ('Last word', 't', '=TRIM(RIGHT(SUBSTITUTE(A{r}," ",REPT(" ",50)),50))'), ('All but the last', 't', '=TRIM(LEFT(A{r},LEN(A{r})-LEN(TRIM(RIGHT(SUBSTITUTE(A{r}," ",REPT(" ",50)),50)))))')),
  [('Rosa Field', 'Field', 'Rosa'), ('Anna Maria Stone', 'Stone', 'Anna Maria'), ('Harbor Lane Coffee House', 'House', 'Harbor Lane Coffee')],
  ('Copy the formula. The 50 must be larger than your longest word.', 'Pull it down.', 'For the first word use =LEFT(A2,FIND(" ",A2&" ")-1).'),
  ('If the cell stays empty', 'There is a space at the end of the text. Put TRIM around A2 inside the formula.'), 'Works in all three. New Excel versions also know =TEXTAFTER(A2," ",-1).',
  say='Every space becomes 50 spaces. The last 50 characters then hold only the last word, and TRIM removes the rest.', sheet='guest-list', phrase='excel get last word in cell')
A('join-with-comma', 'text', 'Join Cells With a Comma', 'Use =TEXTJOIN(", ",TRUE,A2:C2). TRUE leaves out empty cells.', 'The first part is what stands between the words: a comma and a space.',
  'D2 F2', (('One', 't'), ('Two', 't'), ('Three', 't'), ('Together', 't', '=TEXTJOIN(", ",TRUE,A{r}:C{r})')),
  [('Tea', 'Milk', 'Bread', 'Tea, Milk, Bread'), ('Apples', None, 'Pears', 'Apples, Pears'), ('Rice', None, None, 'Rice')],
  ('Type the sign you want between the words, in quotes.', 'Write TRUE to skip empty cells.', 'Mark the cells. A whole column works too, as in F2.'),
  ('If you see #NAME?', 'Your Excel is older than 2019. There you join by hand: =A2&", "&B2&", "&C2.'), 'LibreOffice (5.2 or newer) and Google Sheets have TEXTJOIN as well.',
  right=((('First column', 't'),), [(('=TEXTJOIN(", ",TRUE,A2:A4)', 'Tea, Apples, Rice', 't'),)]), sheet='grocery-list', phrase='excel join cells with comma')
# ---- list 16
A('compare-two-columns', 'lists', 'Compare Two Columns Row by Row', 'Use =IF(A2=B2,"same","different") and pull it down.', 'A colour can mark the rows that differ, see the example.',
  'C2 E2', (('Ordered', 't'), ('Came', 't'), ('Result', 't', '=IF(A{r}=B{r},"same","different")')),
  [('Oak shelf', 'Oak shelf', 'same'), ('Lamp', 'Lamp white', 'different'), ('Paint', 'paint', 'same'), ('Screws', None, 'different')],
  ('Put both lists next to each other, in the same order.', 'Type the formula and pull it down.', 'Count the differences with the second formula.'),
  ('If two equal words are “different”', 'One of them has a space at the end. Compare TRIM(A2) with TRIM(B2).'), 'Same in all three. If capital letters matter, use =EXACT(A2,B2).',
  right=((('Differences', 'n'),), [(('=SUMPRODUCT(--(A2:A5<>B2:B5))', 2, 'n'),)]), say='“Paint” and “paint” are the same for the equal sign.', rules=(('A2:C5', '$A2<>$B2', 'stop'),), sheet='stock-count-sheet', phrase='excel compare two columns')
A('compare-two-lists', 'lists', 'Compare Two Lists and Find What Is Missing', 'Use =IF(COUNTIF(C:C,A2)=0,"missing","ok"). It looks for A2 anywhere in the second list.', 'The order of the lists does not matter.',
  'B2 D2', (('List 1', 't'), ('In list 2?', 't', '=IF(COUNTIF(C:C,A{r})=0,"missing","ok")'), ('List 2', 't'), ('In list 1?', 't', '=IF(COUNTIF(A:A,C{r})=0,"new","ok")')),
  [('Asha', 'ok', 'Mira', 'ok'), ('Noel', 'missing', 'Asha', 'ok'), ('Mira', 'ok', 'Rosa', 'new'), ('Theo', 'ok', 'Theo', 'ok')],
  ('Put the lists into columns A and C.', 'Type both formulas and pull them down.', 'Set a filter, and show only “missing” or “new”.'),
  ('If a name is missing although it is there', 'Look for a space at the end or another spelling. TRIM in a helper column cleans both lists.'), 'Works the same in all three programs.',
  say='Look from both sides: one formula finds what has gone, the other finds what is new.', sheet='class-list', phrase='excel compare two lists')
A('lookup-two-criteria', 'lookup', 'Look Up a Value With Two Conditions', 'If the answer is a number, use =SUMIFS(C:C,A:A,G2,B:B,G3).', 'For a word, such as a place or a name, use INDEX with both conditions, as in G5.',
  'G4 G5', (('Item', 't'), ('Size', 't'), ('Price', 'n'), ('Place', 't')), [('Shelf', '60 cm', 40, 'Row 1'), ('Shelf', '90 cm', 46, 'Row 2'), ('Lamp', '60 cm', 28, 'Row 4'), ('Lamp', '90 cm', 35, 'Row 4')],
  ('Write what you are looking for into two cells.', 'Take SUMIFS for a number that is in the list only once.', 'Take the second formula for a word, such as the place.'),
  ('If the number is twice as high', 'The same pair is in the list two times, and SUMIFS adds both. The second formula takes the last one.'), 'Both formulas work in all three. ROW(A1:A4) only counts 1 to 4 and must be as long as your list.',
  right=((('', 't'), ('Look for', 't')), [('Item', 'Shelf'), ('Size', '90 cm'), ('Price', ('=SUMIFS(C:C,A:A,G2,B:B,G3)', 46, 'n')), ('Place', ('=INDEX(D2:D5,SUMPRODUCT(MAX((A2:A5=G2)*(B2:B5=G3)*ROW(A1:A4))))', 'Row 2', 't'))]),
  sheet='price-list', phrase='excel lookup multiple criteria')
A('closest-value', 'lookup', 'Find the Closest Value in a List', 'First find the smallest distance: =SUMPRODUCT(MIN(ABS(A2:A6-D2))). Then look up the number that has it.', 'It can lie above or below the number you are looking for.',
  'D3 D4 D5', (('Length', 'n'), ('Part', 't')), [(40, 'K-40'), (55, 'K-55'), (62, 'K-62'), (80, 'K-80'), (120, 'K-120')],
  ('Write the number you are looking for into D2.', 'Work out the smallest distance in D3.', 'Copy the two other formulas: one gives the number, the other the word beside it.'),
  ('If two are equally close', 'The last one in the list wins. Sort the list so that the better one stands at the bottom.'), 'Works the same in all three. ROW(A1:A5) only counts 1 to 5 and must be as long as your list.',
  right=((('Look for 65', 'n'), ('What it is', 't')), [(65, 'the number'), (('=SUMPRODUCT(MIN(ABS(A2:A6-D2)))', 3, 'n'), 'the distance'), (('=INDEX(A2:A6,SUMPRODUCT(MAX((ABS(A2:A6-D2)=D3)*ROW(A1:A5))))', 62, 'n'), 'the closest'), (('=INDEX(B2:B6,SUMPRODUCT(MAX((ABS(A2:A6-D2)=D3)*ROW(A1:A5))))', 'K-62', 't'), 'its part')]),
  say='The distances to 65 are 25, 10, 3, 15 and 55. The smallest is 3, so the answer is 62.', sheet='bill-of-materials', phrase='excel lookup closest value')
A('find-position', 'text', 'Find the Position of a Character', 'Use =FIND("-",A2). It counts from the left and answers with the number of the place.', 'SEARCH does the same, but takes capital and small letters as equal.',
  'B2 C2', (('Code', 't'), ('First', 'n', '=FIND("-",A{r})'), ('Second', 'n', '=FIND("-",A{r},FIND("-",A{r})+1)'), ('Between them', 't', '=MID(A{r},B{r}+1,C{r}-B{r}-1)')),
  [('HL-204-W', 3, 7, '204'), ('OAK-60-B', 4, 7, '60'), ('A-7718-X', 2, 7, '7718')],
  ('Type the sign in quotes, then the cell.', 'For the second place begin one step after the first.', 'Use both numbers in MID to cut out what stands between.'),
  ('If you see #VALUE!', 'The sign is not in this cell. =IFERROR(FIND("-",A2),0) shows 0 instead.'), 'No difference between the programs.',
  sheet='inventory-list', phrase='excel find position of character in string')
# ---- list 17
A('compound-interest', 'sums', 'Compound Interest Formula', 'Use =A2*(1+B2/12)^(12*C2): start, yearly rate, years. This counts interest every month.', 'For once a year take =A2*(1+B2)^C2.',
  'D2 E2', (('Start', 'n'), ('Rate a year', 'p'), ('Years', 'n'), ('Monthly', 'm', '=A{r}*(1+B{r}/12)^(12*C{r})'), ('Once a year', 'm', '=A{r}*(1+B{r})^C{r}')),
  [(1000, 0.04, 1, '1,040.74', '1,040.00'), (1000, 0.04, 10, '1,490.83', '1,480.24'), (2500, 0.06, 5, '3,372.13', '3,345.56')],
  ('Write the start, the rate as a percent and the years.', 'Copy the formula that fits your bank: monthly or yearly.', 'The interest alone is the result minus the start.'),
  ('If the result is huge', 'The rate is written as 4 and not as 4%. Type the percent sign.'), 'The sign ^ works in all three. =FV(B2/12,12*C2,0,-A2) gives the same.',
  say='The numbers are examples. They are no offer and no advice.', sheet='net-worth-sheet', phrase='excel compound interest formula')
A('loan-payment', 'sums', 'Monthly Loan Payment Formula (PMT)', 'Use =PMT(B2/12,C2*12,-A2): rate per month, number of months, loan with a minus.', 'The minus makes the result positive.',
  'D2 E2', (('Loan', 'n'), ('Rate a year', 'p'), ('Years', 'n'), ('Each month', 'm', '=PMT(B{r}/12,C{r}*12,-A{r})'), ('Interest in all', 'm', '=PMT(B{r}/12,C{r}*12,-A{r})*C{r}*12-A{r}')),
  [(10000, 0.06, 3, '304.22', '951.90'), (10000, 0.06, 5, '193.33', '1,599.68'), (200000, 0.045, 25, '1,111.66', '133,499.49')],
  ('Write the loan, the yearly rate and the years.', 'Divide the rate by 12 and multiply the years by 12.', 'Compare two running times: a longer one costs less a month and more in all.'),
  ('If the number is far too high', 'The rate was not divided by 12, or the years were not turned into months.'), 'PMT works the same in all three programs.',
  say='The numbers are examples. Fees and special conditions of a bank are not in the formula.', sheet='loan-amortization-schedule', phrase='excel loan payment formula')
A('discount', 'sums', 'Discount Formula', 'New price: =A2*(1-B2). Percent of a discount: =(A2-C2)/A2.', 'Type the discount as a percent, for example 15%.',
  'C2 D2', (('Old price', 'm'), ('Discount', 'p'), ('New price', 'm', '=A{r}*(1-B{r})'), ('You save', 'm', '=A{r}*B{r}')),
  [(80.0, 0.15, '68.00', '12.00'), (45.0, 0.2, '36.00', '9.00'), (120.0, 0.05, '114.00', '6.00')],
  ('Write the old price and the percent.', 'Type the formula and pull it down.', 'To find the old price from the new one, divide: =C2/(1-B2).'),
  ('If the price is negative', 'The discount is 15 and not 15%. Type the percent sign.'), 'Works the same in all three programs.',
  say='15% less means that 85% are left. That is what 1-B2 says.', sheet='price-list', phrase='excel discount formula')
A('sales-tax', 'sums', 'Add or Take Out Sales Tax', 'Add it with =A2*(1+B2). Take it out of a full price with =C2/(1+B2).', 'Never subtract the percent from the full price; that gives too little.',
  'C2 D2', (('Without tax', 'm'), ('Tax', 'p'), ('With tax', 'm', '=ROUND(A{r}*(1+B{r}),2)'), ('Back again', 'm', '=ROUND(C{r}/(1+B{r}),2)'), ('Tax amount', 'm', '=C{r}-A{r}')),
  [(100.0, 0.08, '108.00', '100.00', '8.00'), (49.9, 0.08, '53.89', '49.90', '3.99'), (20.0, 0.2, '24.00', '20.00', '4.00')],
  ('Write the price and your tax rate.', 'Use the first formula to add the tax, the second to take it out.', 'Round to two places, as on a bill.'),
  ('If the way back is wrong', '108 minus 8% is 99.36, not 100. Divide by 1.08 instead.'), 'No difference between the programs.',
  say='The rates are examples. Which rate counts for you depends on your place and product.', sheet='invoice-template', phrase='excel sales tax formula')
A('profit-margin', 'sums', 'Profit Margin Formula', 'Subtract the cost from the price and divide by the price: =(B2-A2)/B2.', 'Give the cell the percent format.',
  'C2 D2', (('Cost', 'm'), ('Price', 'm'), ('Margin', 'p', '=(B{r}-A{r})/B{r}'), ('Price for 40%', 'm', '=A{r}/(1-0.4)')),
  [(12.0, 20.0, '40.0%', '20.00'), (30.0, 40.0, '25.0%', '50.00'), (9.0, 8.0, '-12.5%', '15.00')],
  ('Write all costs of one piece, also the packing.', 'Type the formula and press the % button.', 'To find a price for a margin you want, divide the cost by 1 minus the margin.'),
  ('If you see more than 100%', 'You have divided by the cost. That is the markup, not the margin.'), 'Works the same in all three programs.',
  say='Cost 12 and price 20: 8 are left, and 8 of 20 are 40%.', sheet='break-even-analysis', phrase='excel profit margin formula')
# ---- list 18
A('markup', 'sums', 'Markup Formula', 'Price from cost: =A2*(1+B2). Markup from a price: =(C2-A2)/A2.', 'Markup is counted from the cost, margin from the price.',
  'C2 D2 E2', (('Cost', 'm'), ('Markup', 'p'), ('Price', 'm', '=A{r}*(1+B{r})'), ('Markup back', 'p', '=(C{r}-A{r})/A{r}'), ('Margin', 'p', '=(C{r}-A{r})/C{r}')),
  [(10.0, 0.5, '15.00', '50.0%', '33.3%'), (12.0, 1.0, '24.00', '100.0%', '50.0%'), (40.0, 0.25, '50.00', '25.0%', '20.0%')],
  ('Write the cost and the markup.', 'Type the formula for the price.', 'Look at the margin beside it. It is always the smaller number.'),
  ('If your profit is lower than you planned', 'You may have added 30% markup and expected 30% margin. For 30% margin divide the cost by 0.7.'), 'No difference between the programs.',
  sheet='price-list', phrase='excel markup formula')
A('cumulative-percentage', 'sums', 'Cumulative Percentage', 'Add up from the top and divide by the whole: =SUM(B2:B2)/SUM(B:B), with the first B2 fixed.', 'The last row must show 100%.',
  'C2 D3', (('What', 't'), ('Amount', 'n'), ('Share', 'p', '=B{r}/SUM(B:B)'), ('Up to here', 'p')),
  [('Rent', 500, '50.0%', ('=C2', '50.0%', 'p')), ('Food', 300, '30.0%', ('=D2+C3', '80.0%', 'p')), ('Bus', 150, '15.0%', ('=D3+C4', '95.0%', 'p')), ('Other', 50, '5.0%', ('=D4+C5', '100.0%', 'p'))],
  ('Sort the list, the largest amount first.', 'Work out the share of each row.', 'Take the share of the first row, then always add the next one to the cell above.'),
  ('If the last row is not 100%', 'The total stands in column B as well and is counted. Put it into another column.'), 'Works the same in all three programs.',
  say='Two of four rows make 80% here. This is why people sort such lists.', sheet='expense-report', phrase='excel cumulative percentage')
A('difference-two-numbers', 'sums', 'Difference Between Two Numbers', 'Use =ABS(A2-B2). It is never negative, whichever number is larger.', 'Without ABS the sign shows the direction: =B2-A2.',
  'C2 D2 E2', (('One', 'n'), ('Two', 'n'), ('Difference', 'n', '=ABS(A{r}-B{r})'), ('With sign', 'n', '=B{r}-A{r}'), ('In percent', 'p', '=(B{r}-A{r})/A{r}')),
  [(80, 100, 20, 20, '25.0%'), (100, 80, 20, -20, '-20.0%'), (45, 45, 0, 0, '0.0%')],
  ('Write both numbers side by side.', 'Take ABS when only the size matters.', 'For percent divide by the number you start from.'),
  ('If you see #VALUE!', 'One of the cells is text, for example “80 kg”. Write the unit into the heading instead.'), 'Works the same in all three programs.',
  sheet='electricity-bill-sheet', phrase='excel difference between two numbers')
A('absolute-value', 'sums', 'Absolute Value (ABS)', 'Use =ABS(A2). It takes the minus away and leaves positive numbers as they are.', 'To add up without the minus signs use =SUMPRODUCT(ABS(A2:A5)).',
  'B2 E2', (('Number', 'n'), ('ABS', 'n', '=ABS(A{r})')), [(-12, 12), (7, 7), (-3.5, 3.5), (0, 0)],
  ('Type the formula next to the number.', 'Pull it down.', 'To keep only the results, copy them and paste them as values.'),
  ('If you want the opposite', 'To make a number always negative, use =-ABS(A2).'), 'ABS works in all three programs.',
  right=((('Sum', 't'), ('Result', 'n')), [('Without signs', ('=SUMPRODUCT(ABS(A2:A5))', '22.5', 'n')), ('Normal', ('=SUM(A2:A5)', '-8.5', 'n'))]), sheet='bank-reconciliation', phrase='excel absolute value')
A('square-root', 'sums', 'Square Root and Other Roots', 'Use =SQRT(A2) or =A2^0.5. For the third root write =A2^(1/3).', 'The sign ^ means “to the power of”.',
  'B2 C2 D2', (('Number', 'n'), ('Root', 'n', '=SQRT(A{r})'), ('With ^', 'n', '=A{r}^0.5'), ('Squared', 'n', '=A{r}^2')),
  [(9, 3, 3, 81), (2, '1.4142', '1.4142', 4), (144, 12, 12, '20,736')],
  ('Type the formula next to the number.', 'Use brackets around 1/3, or the program divides afterwards.', 'For the long side of a triangle use =SQRT(A2^2+B2^2).'),
  ('If you see #NUM!', 'The number is negative. A negative number has no normal square root.'), 'The formula is the same in all three programs.',
  sheet='square-footage-calculator', phrase='excel square root')
# ---- list 19
A('text-to-date', 'dates', 'Convert Text to a Date', 'For text such as 20270119 use =DATE(LEFT(A2,4),MID(A2,5,2),RIGHT(A2,2)).', 'DATE takes year, month and day, so there is no doubt about the order.',
  'B2', (('Text', 't'), ('Date', 'd', '=DATE(LEFT(A{r},4),MID(A{r},5,2),RIGHT(A{r},2))'), ('Weekday number', 'n', '=WEEKDAY(B{r},2)')),
  [('20270119', '2027-01-19', 2), ('20270228', '2027-02-28', 7), ('20271231', '2027-12-31', 5)],
  ('Look where year, month and day stand in your text.', 'For 19/01/2027 the formula is =DATE(RIGHT(A2,4),MID(A2,4,2),LEFT(A2,2)).', 'Give the cell a date format.'),
  ('If days and months are swapped', 'The program has read 03/04 in the order of its country setting. DATE with LEFT, MID and RIGHT decides it for good.'), 'Works in all three. Excel can also do it without a formula: Data, Text to columns, step 3, Date.',
  say='A real date can be counted with. Column C shows the weekday, Monday is 1.', sheet='bank-reconciliation', phrase='excel convert text to date')
A('days-in-month', 'dates', 'Number of Days in a Month', 'Use =DAY(EOMONTH(A2,0)). It takes the last day of the month and reads its number.', 'February in a leap year is right by itself.',
  'B2 C2', (('Date', 'd'), ('Days', 'n', '=DAY(EOMONTH(A{r},0))'), ('Days left', 'n', '=EOMONTH(A{r},0)-A{r}')),
  [('2027-01-19', 31, 12), ('2027-02-10', 28, 18), ('2028-02-10', 29, 19), ('2027-04-30', 30, 0)],
  ('Type any date of the month.', 'Copy the formula. If you see a date, choose the format “Number”.', 'For a cost per day divide the monthly amount by this number.'),
  ('If you see #VALUE!', 'The cell holds the word “January”. Type a date, for example 1 January 2027.'), 'No difference between the programs.',
  sheet='rent-payment-tracker', phrase='excel number of days in month')
A('weeks-between-dates', 'dates', 'Weeks Between Two Dates', 'Subtract and divide by 7: =(B2-A2)/7. For full weeks use =INT((B2-A2)/7).', 'The rest in days is =MOD(B2-A2,7).',
  'C2 D2 E2', (('From', 'd'), ('To', 'd'), ('Weeks', 'n', '=(B{r}-A{r})/7'), ('Full weeks', 'n', '=INT((B{r}-A{r})/7)'), ('Days more', 'n', '=MOD(B{r}-A{r},7)')),
  [('2027-01-04', '2027-02-15', 6, 6, 0), ('2027-01-19', '2027-04-23', '13.4286', 13, 3), ('2027-03-01', '2027-03-05', '0.5714', 0, 4)],
  ('Write the earlier date first.', 'Choose the formula: with decimals or full weeks only.', 'Set the format of the result to “Number”.'),
  ('If the result is a date', 'The cell took over the date format. Change it to “Number”.'), 'Same in all three. LibreOffice also has a function =WEEKS(A2,B2,0).',
  sheet='project-tracker', phrase='excel how many weeks between two dates')
A('days-until', 'dates', 'Count the Days Until a Date', 'Subtract today: =A2-TODAY(). The number gets smaller every day by itself.', 'A minus means that the day has passed.',
  'B2 C2', (('Date', 'd'), ('Days', 'n', '=A{r}-TODAY()'), ('In words', 't', '=IF(B{r}<0,"over",IF(B{r}=0,"today",B{r}&" days"))')),
  [('2027-01-25', 5, '5 days'), ('2027-01-20', 0, 'today'), ('2027-03-31', 70, '70 days'), ('2027-01-10', -10, 'over')],
  ('Write the date.', 'Type the formula, with empty brackets after TODAY.', 'Set the format to “Number” if you see a date.'),
  ('If you want working days only', 'Use =NETWORKDAYS(TODAY(),A2). It counts Monday to Friday, both days included.'), 'Works the same in all three programs.',
  sheet='study-planner', phrase='excel days until date')
A('sequence-of-dates', 'dates', 'Make a List of Dates', 'Write the first date and below it =A2+1. Pull it down as far as you need.', 'Take +7 for weeks and EDATE for months.',
  'A3 B3 C3 D3', (('Every day', 'd'), ('Every week', 'd'), ('Every month', 'd'), ('Working days', 'd')),
  [('2027-01-29', '2027-01-29', '2027-01-29', '2027-01-29'), (('=A2+1', '2027-01-30', 'd'), ('=B2+7', '2027-02-05', 'd'), ('=EDATE(C2,1)', '2027-02-28', 'd'), ('=WORKDAY(D2,1)', '2027-02-01', 'd')),
   (('=A3+1', '2027-01-31', 'd'), ('=B3+7', '2027-02-12', 'd'), ('=EDATE(C3,1)', '2027-03-28', 'd'), ('=WORKDAY(D3,1)', '2027-02-02', 'd'))],
  ('Type the first date.', 'Write the formula into the cell below it.', 'Pull it down. Change the first date, and the whole list moves.'),
  ('If the months slip from 31 to 28', 'EDATE counts from the cell above, and February has cut it. Count from the first date instead: =EDATE(C2,2) for the third line.'), 'Same in all three. New Excel versions and Google Sheets can also fill the list with SEQUENCE.',
  sheet='content-calendar', phrase='excel sequence of dates')
# ---- list 20
A('round-to-nearest-5', 'sums', 'Round to the Nearest 5 (or 50, or 0.05)', 'Use =MROUND(A2,5). Change the 5 to 50 or to 0.05, as you need it.', 'Up only is =CEILING(A2,5), down only is =FLOOR(A2,5).',
  'B2 C2 D2', (('Number', 'n'), ('Nearest 5', 'n', '=MROUND(A{r},5)'), ('Up', 'n', '=CEILING(A{r},5)'), ('Down', 'n', '=FLOOR(A{r},5)')),
  [(12, 10, 15, 10), (13, 15, 15, 10), (47, 45, 50, 45), (100, 100, 100, 100)],
  ('Type the formula next to the number.', 'Choose the step in the second part.', 'Use CEILING for prices or packs that must not be too small.'),
  ('If you see #NUM!', 'The number is negative and the step is positive. Give both the same sign: =MROUND(A2,-5).'), 'No difference for positive numbers.',
  say='12 lies closer to 10 than to 15, 13 lies closer to 15.', sheet='price-list', phrase='excel round to nearest 5')
A('round-up-to-10', 'sums', 'Round Up to the Next 10 or 100', 'Use =ROUNDUP(A2,-1) for tens and =ROUNDUP(A2,-2) for hundreds.', 'The minus counts the places before the point.',
  'B2 C2', (('Number', 'n'), ('To 10', 'n', '=ROUNDUP(A{r},-1)'), ('To 100', 'n', '=ROUNDUP(A{r},-2)'), ('Normal to 10', 'n', '=ROUND(A{r},-1)')),
  [(41, 50, 100, 40), (120, 120, 200, 120), (236, 240, 300, 240), (5, 10, 100, 10)],
  ('Type the formula next to the number.', 'Take -1 for tens, -2 for hundreds, -3 for thousands.', 'For normal rounding take ROUND in place of ROUNDUP.'),
  ('If 41 becomes 41.0', 'The minus is missing. A 1 without minus means one place after the point.'), 'Works the same in all three programs.',
  say='ROUNDUP always goes up, also from 41 to 50. ROUND would give 40.', sheet='purchase-order', phrase='excel round up to nearest 10')
A('round-time-15-minutes', 'dates', 'Round a Time to 15 Minutes', 'Use =ROUND(A2*96,0)/96. A day has 96 quarters of an hour.', 'ROUNDUP always goes to the next quarter, ROUNDDOWN to the last one.',
  'B2 C2 D2', (('Time', 'h'), ('Nearest', 'h', '=ROUND(A{r}*96,0)/96'), ('Up', 'h', '=ROUNDUP(ROUND(A{r}*96,6),0)/96'), ('Down', 'h', '=ROUNDDOWN(ROUND(A{r}*96,6),0)/96')),
  [('08:07', '08:00', '08:15', '08:00'), ('08:08', '08:15', '08:15', '08:00'), ('16:50', '16:45', '17:00', '16:45'), ('12:30', '12:30', '12:30', '12:30')],
  ('Copy the formula and give the cell a time format.', 'For half hours take 48, for full hours 24, for 5 minutes 288.', 'Agree with your team which way you round before you use it for pay.'),
  ('If a number such as 0.34 appears', 'The cell has no time format. Choose hh:mm.'), 'Works in all three. MROUND with "0:15" does it too, but it can miss at exact halves.',
  say='The inner ROUND removes tiny errors, so that 12:30 stays 12:30.', sheet='weekly-timesheet', phrase='excel round time to nearest 15 minutes')
A('add-hours-to-time', 'dates', 'Add Hours or Minutes to a Time', 'Divide hours by 24: =A2+B2/24. Divide minutes by 1440: =A2+C2/1440.', 'If the result can pass midnight, put MOD around it.',
  'D2', (('Start', 'h'), ('Hours', 'n'), ('Minutes', 'n'), ('End', 'h', '=MOD(A{r}+B{r}/24+C{r}/1440,1)')),
  [('09:00', 7.5, 30, '17:00'), ('22:15', 8, 0, '06:15'), ('14:40', 0, 50, '15:30')],
  ('Write the start, the hours and the minutes.', 'Copy the formula and choose a time format.', 'To take time away, write a minus in place of the plus.'),
  ('If the time jumps by whole days', 'You added 2 and not 2/24. For the program 2 means two days.'), 'No difference between the programs.',
  sheet='employee-schedule', phrase='excel add hours to time')
A('seconds-to-minutes', 'dates', 'Convert Seconds to Minutes and Seconds', 'Divide by 86400 and choose the format [m]:ss.', 'Without a special format this text formula works: =INT(A2/60)&":"&TEXT(MOD(A2,60),"00").',
  'B2 C2', (('Seconds', 'n'), ('As text', 't', '=INT(A{r}/60)&":"&TEXT(MOD(A{r},60),"00")'), ('Minutes', 'n', '=A{r}/60'), ('As a time', 'h', '=A{r}/86400')),
  [(75, '1:15', '1.25', '00:01'), (600, '10:00', 10, '00:10'), (3725, '62:05', '62.0833', '01:02')],
  ('Decide: a text to read, or a time to count with.', 'For a time divide by 86400, because a day has so many seconds.', 'Right click, Format cells, Custom, and type [m]:ss or h:mm:ss.'),
  ('If 62 minutes show as 2', 'The format is m:ss. The square brackets in [m]:ss let the minutes go over 60.'), 'Same in all three. The menu for own formats has another name in each.',
  sheet='golf-scorecard', phrase='excel convert seconds to minutes and seconds')
# ---- list 21
A('if-cell-contains', 'lookup', 'If a Cell Contains a Word', 'Use =IF(ISNUMBER(SEARCH("tea",A2)),"yes","no").', 'SEARCH does not care about capital letters. FIND does.',
  'B2 C2', (('Text', 't'), ('Tea?', 't', '=IF(ISNUMBER(SEARCH("tea",A{r})),"yes","no")'), ('Group', 't', '=IF(ISNUMBER(SEARCH("tea",A{r})),"Tea",IF(ISNUMBER(SEARCH("coffee",A{r})),"Coffee","Other"))')),
  [('Green tea, 100 g', 'yes', 'Tea'), ('Coffee beans', 'no', 'Coffee'), ('TEA cups', 'yes', 'Tea'), ('Sugar', 'no', 'Other')],
  ('Write the word in quotes.', 'Put your own answers in place of “yes” and “no”.', 'For more words put one IF into the other, as in column C.'),
  ('If a wrong line says “yes”', '“steam” contains “tea” as well. Look for " tea" with a space, or check the list by eye.'), 'Works the same in all three programs.',
  say='SEARCH gives the place of the word or an error. ISNUMBER turns this into true or false.', sheet='expense-report', phrase='excel if cell contains specific text')
A('if-and-or', 'lookup', 'IF With AND and OR Together', 'Put AND or OR into the first part: =IF(AND(B2>=50,OR(C2="yes",D2="yes")),"in","out").', 'AND wants everything to be true, OR is happy with one.',
  'E2', (('Name', 't'), ('Points', 'n'), ('Paper', 't'), ('Talk', 't'), ('Result', 't', '=IF(AND(B{r}>=50,OR(C{r}="yes",D{r}="yes")),"in","out")')),
  [('Asha', 72, 'yes', 'no', 'in'), ('Noel', 48, 'yes', 'yes', 'out'), ('Mira', 60, 'no', 'no', 'out'), ('Theo', 50, 'no', 'yes', 'in')],
  ('Say the rule aloud: at least 50 points, and a paper or a talk.', '“And” becomes AND( , ), “or” becomes OR( , ).', 'Put them into the first part of IF, then the two answers.'),
  ('If the wrong rows are “in”', 'Look at the brackets. OR must stand inside of AND, or the 50 points are no longer needed.'), 'No difference between the programs.',
  sheet='gradebook', phrase='excel if and or')
A('if-blank', 'lookup', 'If a Cell Is Blank, Show Nothing', 'Use =IF(A2="","",A2*B2). The two quotes mean “empty”.', 'You can put a word or a 0 there instead.',
  'C2', (('Pieces', 'n'), ('Price', 'n'), ('Amount', 'n', '=IF(A{r}="","",A{r}*B{r})'), ('With a word', 't', '=IF(A{r}="","still open","ok")')),
  [(4, 12, 48, 'ok'), (None, 12, '', 'still open'), (2, 30, 60, 'ok')],
  ('Test the cell that is sometimes empty.', 'Write what should be shown then: "" or a word.', 'Write the normal formula as the last part.'),
  ('If a sum below shows #VALUE!', 'It adds with +. An “empty” text cannot be added like that. SUM leaves it out.'), 'Same in all three. ISBLANK(A2) is only true if the cell has no formula in it.',
  sheet='invoice-template', phrase='excel if blank then blank')
A('if-date-between', 'dates', 'If a Date Is Between Two Dates', 'Use =IF(AND(A2>=D2,A2<=D3),"yes","no") with the two dates in cells.', 'Pull it down only after you have fixed D2 and D3 with F4.',
  'B2', (('Date', 'd'), ('In between?', 't')), [('2027-01-19', ('=IF(AND(A2>=D2,A2<=D3),"yes","no")', 'no', 't')), ('2027-02-10', ('=IF(AND(A3>=D2,A3<=D3),"yes","no")', 'yes', 't')), ('2027-02-28', ('=IF(AND(A4>=D2,A4<=D3),"yes","no")', 'yes', 't')), ('2027-03-01', ('=IF(AND(A5>=D2,A5<=D3),"yes","no")', 'no', 't'))],
  ('Write the first and the last date into two cells.', 'Type the formula. Click on D2 and D3 inside it and press F4, so that they stay when you pull it down.', 'To count the dates use =COUNTIFS(A:A,">="&D2,A:A,"<="&D3).'),
  ('If every row says “no”', 'The dates in column A are text. Real dates stand on the right side of the cell.'), 'Works the same in all three. On a Mac use Cmd and T if F4 does nothing.',
  right=((('From and to', 'd'),), [('2027-02-01',), ('2027-02-28',)]), sheet='leave-tracker', phrase='excel if date is between 2 dates')
A('count-if-not-blank', 'sums', 'Count Cells That Are Not Blank', 'Use =COUNTA(A2:A7). It counts words, numbers and dates.', 'If formulas show an empty text, use =SUMPRODUCT(--(LEN(A2:A7)>0)).',
  'E2 E3 E4', (('Name', 't'), ('Paid', 'n')), [('Asha', 20), ('Noel', None), (None, None), ('Mira', 20), ('Theo', 15), (None, None)],
  ('Mark the cells that you want to count.', 'Take COUNTA for all, COUNT for numbers only.', 'With a condition use COUNTIFS and the rule "<>".'),
  ('If the number is too high', 'Some cells hold a space or a formula with "". They look empty but are not. The formula with LEN leaves out the second kind.'), 'No difference between the programs.',
  right=((('Question', 't'), ('Count', 'n')), [('Names', ('=COUNTA(A2:A7)', 4, 'n')), ('Longer than nothing', ('=SUMPRODUCT(--(LEN(A2:A7)>0))', 4, 'n')), ('Names that paid', ('=COUNTIFS(A2:A7,"<>",B2:B7,"<>")', 3, 'n'))]),
  sheet='attendance-sheet', phrase='excel count if not blank')
# ---- list 22
A('count-characters', 'text', 'Count Characters in a Cell', 'Use =LEN(A2). It counts letters, numbers, signs and spaces.', 'For one letter only: =LEN(A2)-LEN(SUBSTITUTE(A2,"a","")).',
  'B2 C2 D2', (('Text', 't'), ('All', 'n', '=LEN(A{r})'), ('Without spaces', 'n', '=LEN(SUBSTITUTE(A{r}," ",""))'), ('Only “a”', 'n', '=LEN(A{r})-LEN(SUBSTITUTE(A{r},"a",""))')),
  [('Oak shelf', 9, 8, 1), ('Banana', 6, 6, 3), ('Harbor Lane 4', 13, 11, 2)],
  ('Type the formula next to the text.', 'For a whole list add everything up: =SUMPRODUCT(LEN(A2:A4)).', 'For a limit show a word: =IF(LEN(A2)>40,"too long","ok").'),
  ('If the number is higher than expected', 'There are spaces at the end. =LEN(TRIM(A2)) counts without them.'), 'Works the same in all three programs.',
  say='SUBSTITUTE takes out all “a”. What is missing afterwards is the number of them.', sheet='content-calendar', phrase='excel count characters in cell')
A('count-words', 'text', 'Count Words in a Cell', 'Count the spaces and add 1: =LEN(TRIM(A2))-LEN(SUBSTITUTE(TRIM(A2)," ",""))+1.', 'For empty cells put IF(A2="",0, … ) around it.',
  'B2', (('Text', 't'), ('Words', 'n', '=IF(TRIM(A{r})="",0,LEN(TRIM(A{r}))-LEN(SUBSTITUTE(TRIM(A{r})," ",""))+1)')),
  [('Oak shelf with two brackets', 5), ('Lamp', 1), ('  Open  on Sunday ', 3), (None, 0)],
  ('Copy the formula and pull it down.', 'TRIM takes away spaces at both ends and double ones inside.', 'Add up the column for the whole list.'),
  ('If a line break stands in the cell', 'It is not a space and is not counted. Change it first: SUBSTITUTE(A2,CHAR(10)," ").'), 'Works in all three. Google Sheets has a shorter way: =COUNTA(SPLIT(A2," ")).',
  sheet='book-list', phrase='excel count words in cell')
A('count-checkboxes', 'lists', 'Count Ticked Checkboxes', 'Use =COUNTIF(B2:B6,TRUE). A ticked box is TRUE, an empty one FALSE.', 'The share that is done: =COUNTIF(B2:B6,TRUE)/COUNTA(A2:A6).',
  'E2 E3', (('Task', 't'), ('Done', 't')), [('Order material', True), ('Call the vendor', True), ('Build the frame', False), ('Photos', False), ('Send the bill', True)],
  ('Insert the boxes: in Google Sheets with Insert, Checkbox; in Microsoft 365 with Insert, Checkbox too.', 'Type the formula with the cells of the boxes.', 'Give the second result the percent format.'),
  ('If the answer is 0', 'Older boxes from the Developer menu float above the cells. Right click, Format control, and link each one to a cell first.'), 'LibreOffice has no box inside a cell. There use a menu with “yes” and “no”, and count =COUNTIF(B2:B6,"yes").',
  right=((('Question', 't'), ('Answer', 'n')), [('Ticked', ('=COUNTIF(B2:B6,TRUE)', 3, 'n')), ('Share', ('=COUNTIF(B2:B6,TRUE)/COUNTA(A2:A6)', '60.0%', 'p')), ('Open', ('=COUNTIF(B2:B6,FALSE)', 2, 'n'))]),
  say='The sample file holds TRUE and FALSE. That is what a box writes into its cell.', sheet='to-do-list', phrase='how to count checkboxes in excel')
A('sum-every-other-row', 'sums', 'Sum Every Other Row', 'Use =SUMPRODUCT((MOD(ROW(B2:B7),2)=0)*B2:B7) for even rows, and =1 for odd ones.', 'For every third row write 3 instead of 2.',
  'E2 E3', (('What', 't'), ('Amount', 'n')), [('Plan', 100), ('Real', 90), ('Plan', 80), ('Real', 95), ('Plan', 60), ('Real', 50)],
  ('Look at the row number of the first cell you want.', 'Even number: take =0. Odd number: take =1.', 'If the rows have a name, SUMIF is easier and safer.'),
  ('If the sum changes after you insert a row', 'All rows below move by one, so even becomes odd. SUMIF with a word in column A does not have this problem.'), 'Works the same in all three programs.',
  right=((('Rows', 't'), ('Sum', 'n')), [('Even (2, 4, 6)', ('=SUMPRODUCT((MOD(ROW(B2:B7),2)=0)*B2:B7)', 240, 'n')), ('Odd (3, 5, 7)', ('=SUMPRODUCT((MOD(ROW(B2:B7),2)=1)*B2:B7)', 235, 'n')), ('Safer', ('=SUMIF(A2:A7,"Plan",B2:B7)', 240, 'n'))]),
  sheet='job-costing-sheet', phrase='excel sum every other row')
A('sum-multiple-sheets', 'sums', 'Sum the Same Cell on Several Sheets', 'Use =SUM(Jan:Mar!B5). It adds B5 of every tab from Jan to Mar.', 'The tabs must stand next to each other, and all tables must look the same.',
  'B2', (('What', 't'), ('Sum', 'n')), [('Both months', ("=Jan!B4+Feb!B4", 330, 'n'))],
  ('Click into the cell for the result and type =SUM(', 'Click on the first tab, hold Shift and click on the last one, then click on the cell.', 'Close the bracket and press Enter.'),
  ('If a month is missing in the sum', 'Its tab stands outside of the first and the last one. Move it in between.'), 'Google Sheets does not know Jan:Mar. Write =Jan!B4+Feb!B4 there, as in this example; it works everywhere.',
  tab2=[('Jan', (('What', 't'), ('Amount', 'n')), [('Tea', 90), ('Coffee', 60), ('Sum', ('=SUM(B2:B3)', 150, 'n'))]), ('Feb', (('What', 't'), ('Amount', 'n')), [('Tea', 110), ('Coffee', 70), ('Sum', ('=SUM(B2:B3)', 180, 'n'))])], sheet='cash-flow-forecast', phrase='excel sum multiple sheets')
# ---- list 23
A('split-by-comma', 'text', 'Split Text at a Comma', 'Mark the cells and choose Data, Text to columns, Delimited, Comma.', 'With formulas: =TRIM(LEFT(A2,FIND(",",A2)-1)) gives the first part.',
  'B2 C2', (('Text', 't'), ('First', 't', '=TRIM(LEFT(A{r},FIND(",",A{r})-1))'), ('The rest', 't', '=TRIM(MID(A{r},FIND(",",A{r})+1,100))')),
  [('Field, Rosa', 'Field', 'Rosa'), ('Oak, 60 cm, white', 'Oak', '60 cm, white'), ('Hart,Noel', 'Hart', 'Noel')],
  ('Make sure that the columns to the right are empty. They are overwritten.', 'Use the menu for a list that you split once.', 'Use the formulas when new lines are added later.'),
  ('If you see #VALUE!', 'There is no comma in this cell. Write FIND(",",A2&",") to avoid the error.'), 'Google Sheets has =SPLIT(A2,","), new Excel versions have =TEXTSPLIT(A2,","). LibreOffice: Data, Text to columns.',
  sheet='client-list', phrase='excel split text by comma')
A('extract-number', 'text', 'Extract a Number From Text', 'If the number stands in front, use =VALUE(LEFT(A2,FIND(" ",A2)-1)).', 'If it stands at the end, take the part after the last space.',
  'B2 E2', (('Text', 't'), ('Number', 'n', '=VALUE(LEFT(A{r},FIND(" ",A{r})-1))')), [('60 cm', 60), ('12.5 kg', '12.5'), ('8 pieces', 8)],
  ('Look where the number stands: in front or at the end.', 'Copy the formula that fits.', 'VALUE makes a real number out of it, so that you can add up.'),
  ('If you see #VALUE!', 'There is no space, as in “60cm”. Take the unit away instead: =VALUE(SUBSTITUTE(A2,"cm","")).'), 'Same in all three. Google Sheets can also use =REGEXEXTRACT(A2,"[0-9.]+") for a number anywhere.',
  right=((('At the end', 't'), ('Number', 'n', '=VALUE(TRIM(RIGHT(SUBSTITUTE(D{r}," ",REPT(" ",50)),50)))')), [('Room 14', 14), ('Order no. 1182', '1,182'), ('Row B 7', 7)]), sheet='inventory-list', phrase='excel extract number from text')
A('text-between', 'text', 'Extract Text Between Two Characters', 'Use =MID(A2,FIND("(",A2)+1,FIND(")",A2)-FIND("(",A2)-1).', 'Change the two brackets into your own signs.',
  'B2', (('Text', 't'), ('Inside', 't', '=MID(A{r},FIND("(",A{r})+1,FIND(")",A{r})-FIND("(",A{r})-1)')),
  [('Oak shelf (60 cm)', '60 cm'), ('Lamp (white) new', 'white'), ('Noel Hart (Workshop)', 'Workshop')],
  ('Write the first sign and the last sign in quotes.', 'MID begins one place after the first sign.', 'The length is the distance between both signs, minus one.'),
  ('If you see #VALUE!', 'One of the signs is missing in this cell. IFERROR( … ,"") leaves it empty.'), 'Works in all three. If both signs are the same, begin the second FIND after the first: FIND("-",A2,FIND("-",A2)+1).',
  sheet='price-list', phrase='excel extract text between two characters')
A('capitalize-first-letter', 'text', 'Capitalize Only the First Letter', 'Use =UPPER(LEFT(A2,1))&LOWER(MID(A2,2,200)).', 'For every word in a cell use =PROPER(A2).',
  'B2 C2', (('Text', 't'), ('First letter', 't', '=UPPER(LEFT(A{r},1))&LOWER(MID(A{r},2,200))'), ('Every word', 't', '=PROPER(A{r})')),
  [('oak shelf, small', 'Oak shelf, small', 'Oak Shelf, Small'), ('GREEN TEA', 'Green tea', 'Green Tea'), ('rosa field', 'Rosa field', 'Rosa Field')],
  ('Type the formula next to the text.', 'Copy the new column and paste it as values over the old one.', 'Read through names. They have their own rules.'),
  ('If names come out wrong', 'PROPER writes “Mcdonald” and “O\'Neil” or “Van Dyk” by its own rule. Correct such names by hand.'), 'Same in all three. LibreOffice also has it in the menu Format, Text.',
  sheet='guest-list', phrase='excel capitalize first letter')
A('first-letters', 'text', 'Get the Initials of a Name', 'Use =LEFT(A2,1)&MID(A2,FIND(" ",A2)+1,1) for first and last name.', 'It takes the first letter and the letter after the first space.',
  'B2 C2', (('Name', 't'), ('Initials', 't', '=LEFT(A{r},1)&MID(A{r},FIND(" ",A{r})+1,1)'), ('With points', 't', '=LEFT(A{r},1)&". "&MID(A{r},FIND(" ",A{r})+1,1)&"."')),
  [('Rosa Field', 'RF', 'R. F.'), ('Noel Hart', 'NH', 'N. H.'), ('Mira Stone', 'MS', 'M. S.')],
  ('Type the formula next to the name.', 'Pull it down.', 'Look for twins: two people can have the same letters.'),
  ('If you see #VALUE!', 'There is only one word in the cell. =IFERROR( … ,LEFT(A2,1)) gives one letter then.'), 'No difference between the programs.',
  say='With three names this formula takes the first two. For the last name use the answer “last word of a cell”.', sheet='class-list', phrase='excel first letter of each word')
# ---- list 24
A('add-text-to-number', 'text', 'Add Text to a Number', 'Best way: give the cell the format 0 "kg". It shows 12 kg, and you can still count with it.', 'With a formula it is =A2&" kg", but the result is text.',
  'B2 C2', (('Number', 'n'), ('As text', 't', '=A{r}&" kg"'), ('Rounded', 't', '=TEXT(A{r},"0.00")&" kg"')), [(12, '12 kg', '12.00 kg'), (7.5, '7.5 kg', '7.50 kg'), (3, '3 kg', '3.00 kg')],
  ('Right click, Format cells, Custom.', 'Type 0 "kg" and press OK.', 'Use the formula only for a sentence, for example ="Sum: "&TEXT(A2,"0.00").'),
  ('If a sum shows 0', 'The cells hold text such as “12 kg”. Keep plain numbers in one column and add the unit with the format.'), 'Custom formats are the same in all three. In Google Sheets they are under Format, Number, Custom number format.',
  sheet='recipe-cost-calculator', phrase='excel add text to number')
A('random-number', 'sums', 'Random Number Between Two Numbers', 'Use =RANDBETWEEN(1,100). You get a new number every time something changes.', 'To keep a number, copy the cell and paste it as a value.',
  '', (('Task', 't'), ('Formula', 't')), [('Whole number, 1 to 100', "RANDBETWEEN(1,100)"), ('A dice', "RANDBETWEEN(1,6)"), ('Between 0 and 1', "RAND()"), ('Steps of 5, 5 to 50', "5*RANDBETWEEN(1,10)")],
  ('Type an equal sign and one of the formulas.', 'Pull it down for more numbers.', 'Copy, then paste special, Values, before you show them to others.'),
  ('If a number comes twice', 'That is normal for chance. For numbers without doubles write 1 to 50 in one column, =RAND() beside it, and sort by the second column.'), 'RANDBETWEEN and RAND work in all three programs.',
  say='The formulas stand here as text, because their results change all the time.', sheet='raffle-ticket-tracker', phrase='excel random number between range')
A('random-name', 'lookup', 'Pick a Random Name From a List', 'Use =INDEX(A2:A6,RANDBETWEEN(1,COUNTA(A2:A6))).', 'Press F9 for the next name.',
  'D4', (('Name', 't'),), [('Asha',), ('Noel',), ('Mira',), ('Theo',), ('Rosa',)],
  ('Write the names below each other, without a gap.', 'Copy the formula and change the range.', 'For several winners put =RAND() next to each name, sort by it, and take the first ones.'),
  ('If the name changes again and again', 'Every change draws again. Copy the cell and paste it as a value to keep the winner.'), 'Same in all three. In Google Sheets press Ctrl and R to draw again.',
  right=((('What', 't'), ('Result', 't')), [('Names in the list', ('=COUNTA(A2:A6)', 5, 'n')), ('Number drawn', (3, None, 'n')), ('This name', ('=INDEX(A2:A6,D3)', 'Mira', 't'))]),
  say='Here the drawn number 3 is typed by hand, so that you can see how it works. Put =RANDBETWEEN(1,D2) there to let chance decide.', sheet='raffle-ticket-tracker', phrase='excel random name from list')
A('unique-list', 'lists', 'Make a List Without Doubles', 'In Microsoft 365 and Google Sheets use =UNIQUE(A2:A7).', 'In older versions mark the first time a name comes up: =IF(COUNTIF(A2:A2,A2)=1,"new",""), with the first A2 fixed.',
  'B2', (('Name', 't'), ('First time?', 't')),
  [('Asha', ('=IF(COUNTIF(A2:A2,A2)=1,"new","")', 'new', 't')), ('Noel', ('=IF(COUNTIF(A2:A3,A3)=1,"new","")', 'new', 't')), ('Asha', ('=IF(COUNTIF(A2:A4,A4)=1,"new","")', '', 't')), ('Mira', ('=IF(COUNTIF(A2:A5,A5)=1,"new","")', 'new', 't')), ('Noel', ('=IF(COUNTIF(A2:A6,A6)=1,"new","")', '', 't')), ('Asha', ('=IF(COUNTIF(A2:A7,A7)=1,"new","")', '', 't'))],
  ('Try =UNIQUE(A2:A7) first.', 'If you see #NAME?, use column B, and filter for “new”.', 'Copy the visible names to another place.'),
  ('If a name comes twice', 'One of them has a space at the end. Clean the column with TRIM first.'), 'LibreOffice has UNIQUE from version 24.8. The way in column B works in every version.',
  say='The range grows by one row each time. So the first Asha is “new”, the second is not.', sheet='client-list', phrase='excel unique list')
A('sort-by-last-name', 'lists', 'Sort by Last Name', 'Put the last name into a helper column and sort by it.', 'For “First Last” in one cell the helper is =TRIM(RIGHT(SUBSTITUTE(A2," ",REPT(" ",50)),50)).',
  'B2', (('Name', 't'), ('Last name', 't', '=TRIM(RIGHT(SUBSTITUTE(A{r}," ",REPT(" ",50)),50))')), [('Rosa Field', 'Field'), ('Anna Maria Hart', 'Hart'), ('Omar Lind', 'Lind'), ('Mira Stone', 'Stone')],
  ('Write the helper formula next to the names and pull it down.', 'Mark the whole table, not only the names.', 'Choose Data, Sort, and take the helper column.'),
  ('If phone numbers land at the wrong name', 'Only one column was sorted. Undo with Ctrl and Z, mark all columns, and sort again.'), 'Works the same in all three programs.',
  say='The example is already sorted by column B.', sheet='class-list', phrase='excel sort by last name')
# ---- list 25
A('sort-by-month', 'lists', 'Sort Dates by Month, Not by Year', 'Put the month into a helper column with =MONTH(A2) and sort by it.', 'To keep the days in order too, use =MONTH(A2)*100+DAY(A2).',
  'C2', (('Birthday', 'd'), ('Name', 't'), ('Helper', 'n', '=MONTH(A{r})*100+DAY(A{r})')), [('1990-01-12', 'Asha', 112), ('1948-01-28', 'Rosa', 128), ('2015-06-03', 'Theo', 603), ('1988-11-30', 'Noel', '1,130')],
  ('Write the helper formula and pull it down.', 'Mark the whole table.', 'Sort by the helper column, smallest first.'),
  ('If April comes before January', 'The months are words, and words are sorted by letters. Use real dates and the helper column.'), 'The formula is the same in all three programs.',
  say='12 January becomes 112 and 28 January 128. The year no longer matters.', sheet='birthday-list', phrase='excel sort by month')
A('first-monday-of-month', 'dates', 'First Monday of a Month', 'Use =A2+MOD(8-WEEKDAY(A2,2),7), where A2 is the first day of the month.', 'For another weekday change the 8: 9 is Tuesday, 12 is Friday.',
  'B2 C2', (('First day', 'd'), ('First Monday', 'd', '=A{r}+MOD(8-WEEKDAY(A{r},2),7)'), ('Second Tuesday', 'd', '=A{r}+MOD(9-WEEKDAY(A{r},2),7)+7')),
  [('2027-01-01', '2027-01-04', '2027-01-12'), ('2027-02-01', '2027-02-01', '2027-02-09'), ('2027-03-01', '2027-03-01', '2027-03-09'), ('2027-05-01', '2027-05-03', '2027-05-11')],
  ('Write the first day of the month.', 'Copy the formula and choose a date format.', 'Add 7 for the second one, 14 for the third.'),
  ('If the result is one week late', 'You have added 8 without MOD. MOD gives 0 when the first day is already a Monday.'), 'No difference between the programs.',
  sheet='content-calendar', phrase='excel first monday of month')
A('age-in-months', 'dates', 'Age in Years and Months', 'Use DATEDIF: =DATEDIF(A2,B2,"Y") for years and =DATEDIF(A2,B2,"YM") for the months after that.', 'All months together: =DATEDIF(A2,B2,"M").',
  'C2 D2 E2', (('Born', 'd'), ('On', 'd'), ('Years', 'n', '=DATEDIF(A{r},B{r},"Y")'), ('Months more', 'n', '=DATEDIF(A{r},B{r},"YM")'), ('All months', 'n', '=DATEDIF(A{r},B{r},"M")')),
  [('2024-05-10', '2027-01-20', 2, 8, 32), ('2026-11-20', '2027-01-20', 0, 2, 2), ('1990-02-01', '2027-01-20', 36, 11, 443)],
  ('Write the birthday and the day you look at. For today use =TODAY().', 'Copy the formulas.', 'For a sentence: =C2&" years, "&D2&" months".'),
  ('If you see #NUM!', 'The second date lies before the first one.'), 'Excel does not show DATEDIF in its list of functions, but it works. LibreOffice and Google Sheets know it too.',
  sheet='birthday-list', phrase='excel calculate age in months')
A('return-multiple-values', 'lookup', 'Look Up All Matching Rows', 'In Microsoft 365 and Google Sheets use =FILTER(B2:B7,A2:A7="North").', 'In every version you can join them in one cell or set a filter.',
  'E2 E3', (('Area', 't'), ('Shop', 't')), [('North', 'Harbor Lane'), ('South', 'Mill Road'), ('North', 'Lake Club'), ('South', 'Red House'), ('North', 'Blue Gate'), ('West', 'Old Oaks')],
  ('Try FILTER first. Leave room below, because it fills several cells.', 'If you see #NAME?, use INDEX with SMALL, as in E2 and E3.', 'For a quick look the normal filter button is enough.'),
  ('If you see #SPILL!', 'There is something in the cells below. Empty them.'), 'LibreOffice has FILTER from version 24.8. The way with INDEX works everywhere.',
  right=((('North', 't'), ('Shop', 't')), [('First', ('=INDEX(B:B,SUMPRODUCT(SMALL((A2:A7<>"North")*1000+ROW(A2:A7),1)))', 'Harbor Lane', 't')), ('Second', ('=INDEX(B:B,SUMPRODUCT(SMALL((A2:A7<>"North")*1000+ROW(A2:A7),2)))', 'Lake Club', 't')), ('Third', ('=INDEX(B:B,SUMPRODUCT(SMALL((A2:A7<>"North")*1000+ROW(A2:A7),3)))', 'Blue Gate', 't'))]),
  say='Rows that do not fit get 1000 added, so that they come last. The 1, 2 or 3 at the end takes the first, second or third row.', sheet='client-list', phrase='excel lookup return multiple values')
A('median-if', 'sums', 'Median With a Condition', 'There is no MEDIANIF. Put =IF(A2="North",B2,"") into a helper column and take the MEDIAN of it.', 'MEDIAN leaves out the empty texts.',
  'C2 F2', (('Area', 't'), ('Hours', 'n'), ('Helper', 't')),
  [('North', 4, ('=IF(A2="North",B2,"")', 4, 'n')), ('South', 9, ('=IF(A3="North",B3,"")', '', 'n')), ('North', 5, ('=IF(A4="North",B4,"")', 5, 'n')), ('North', 40, ('=IF(A5="North",B5,"")', 40, 'n')), ('South', 7, ('=IF(A6="North",B6,"")', '', 'n'))],
  ('Write the formula into a new column and pull it down.', 'Take the median of this column.', 'Hide the helper column if it is in your way.'),
  ('If the median lies between two numbers', 'With an even count the program takes the middle of the two central values. That is right.'), 'Works in all three. Microsoft 365 and Google Sheets can do it in one cell: =MEDIAN(FILTER(B2:B6,A2:A6="North")).',
  right=((('North', 't'), ('Hours', 'n')), [('Median', ('=MEDIAN(C2:C6)', 5, 'n')), ('Average', ('=AVERAGE(C2:C6)', '16.3333', 'n'))]), say='The median is the middle number. One value of 40 pulls the average up to 16, the median stays at 5.', sheet='gradebook', phrase='excel median if')
# ---- list 26
A('scientific-notation', 'errors', 'Stop 1.23E+11 in a Cell', 'Give the cell the format “Number” without decimals, or make the column wider.', 'For long codes choose the format “Text” before you type.',
  'C2', (('Meaning', 't'), ('Number', 'n'), ('As plain text', 't', '=TEXT(B{r},"0")')), [('Shown as 1.23E+11', 123456789012, '123456789012'), ('Shown as 4.5E+12', 4500000000000, '4500000000000')],
  ('Mark the cells and choose “Number” with 0 decimals.', 'For numbers on cards, parcels and goods choose “Text” first, then type them.', 'When you open a CSV file, import the column as text.'),
  ('If the last digits turn into zeros', 'Excel keeps only 15 digits of a number. Longer codes must be typed as text; lost digits do not come back.'), 'LibreOffice and Google Sheets keep about 15 digits too.',
  say='E+11 means: move the point 11 places to the right.', sheet='inventory-list', phrase='excel scientific notation turn off')
A('stop-rounding', 'errors', 'Stop Excel From Rounding Numbers', 'The number is still complete, only the view is short. Click “Increase decimal” or make the column wider.', 'Click on the cell: the line at the top shows the full number.',
  'B2 C2', (('Typed', 'n'), ('Really rounded', 'n', '=ROUND(A{r},2)'), ('Cut off', 'n', '=TRUNC(A{r},2)')), [(2.3456, '2.35', '2.34'), (7.999, 8, '7.99'), (0.125, '0.13', '0.12')],
  ('Make the column wider.', 'Choose the format “Number” and set the decimals.', 'If a sum looks wrong by a cent, round every line with ROUND before you add up.'),
  ('If a long code changes its last digits', 'Numbers keep 15 digits. Give the cell the format “Text” before you type the code.'), 'Works the same in all three programs.',
  sheet='invoice-template', phrase='excel stop rounding')
A('show-formulas', 'errors', 'Show All Formulas on a Sheet', 'Press Ctrl and the key left of the 1, or choose Formulas, Show formulas.', 'Press it again to go back to the results.',
  'C2', (('Pieces', 'n'), ('Price', 'n'), ('Amount', 'n', '=A{r}*B{r}'), ('What stands in C', 't')), [(8, 40, 320, 'A2*B2'), (16, 3.5, 56, 'A3*B3')],
  ('Press the keys, or use the menu.', 'Print this view if you want to keep the formulas on paper.', 'For one cell only use =FORMULATEXT(C2).'),
  ('If a single cell keeps showing its formula', 'It has the format “Text” or an apostrophe in front. Choose “General”, click into the cell and press Enter.'), 'LibreOffice: View, Show formula. Google Sheets: View, Show, Formulas.',
  sheet='break-even-analysis', phrase='excel show formulas')
A('null-error', 'errors', '#NULL! Error', 'There is a space where a comma or a colon must be. Write =SUM(A2:A4), not =SUM(A2 A4).', 'A space between two ranges asks for the cells they share, and there are none.',
  'C2 C3', (('One', 'n'), ('Two', 'n'), ('Right', 'n')), [(10, 5, ('=SUM(A2:A4)', 60, 'n')), (20, 6, ('=SUM(A2:A4,B2:B4)', 78, 'n')), (30, 7, None)],
  ('Click on the cell and look for a space inside the brackets.', 'For “from … to” write a colon.', 'For two separate areas write a comma.'),
  ('If there is no space', 'Look at the names of the areas. A sign may be missing between two of them, such as + or a comma.'), 'LibreOffice shows Err:508 or #NULL!, Google Sheets shows #ERROR! for the same slip.',
  sheet='expense-report', phrase='excel null error')
A('external-links', 'errors', 'Find and Remove Links to Other Files', 'Choose Data, Edit links (or Queries and connections, Workbook links). There you see each file and can break the link.', 'Breaking a link keeps the last value and removes the formula.',
  '', (('What you see', 't'), ('What it means', 't')), [('A formula with [Prices.xlsx]', 'takes a value from another file'), ('Question when you open it', 'the other file may have changed'), ('#REF! in the cell', 'the file or the tab is gone')],
  ('Save a copy of the file first.', 'Search for the sign [ with Ctrl and F, and look in formulas.', 'Copy the values over them, or choose “Break link”.'),
  ('If the question comes back', 'A link can also hide in a name (Formulas, Name manager), in a chart or in a drop-down list.'), 'LibreOffice: Edit, Links to external files. Google Sheets uses IMPORTRANGE; delete the formula there.',
  sheet='price-list', phrase='excel external links')
# ---- list 27
A('line-chart', 'charts', 'Line Chart With Two Lines', 'Mark the table with its headings and choose Insert, Line chart. Every column becomes a line.', 'The first column gives the names below.',
  '', (('Month', 't'), ('This year', 'n'), ('Last year', 'n')), [('Jan', 40, 32), ('Feb', 55, 41), ('Mar', 35, 44), ('Apr', 70, 52)],
  ('Mark the cells with the headings.', 'Choose Insert, Line, and take the kind with dots.', 'Write a title that says what the lines show.'),
  ('If the months became a line too', 'They are numbers, such as 1, 2, 3. Choose “Select data” and take this line out.'), 'LibreOffice: Insert, Chart, Line. Google Sheets: Insert, Chart, then “Line chart” on the right.',
  chart=dict(kind='line', title='Orders this year and last year', categories="'Answer'!$A$2:$A$5", series=[('This year', "'Answer'!$B$2:$B$5"), ('Last year', "'Answer'!$C$2:$C$5")], data=[('Jan', 40, 32), ('Feb', 55, 41), ('Mar', 35, 44), ('Apr', 70, 52)]), tweak='line',
  say='Lines are right for time. For things without an order, such as shops, take bars.', sheet='sales-tracker', phrase='excel line chart with multiple lines')
A('stacked-bar-chart', 'charts', 'Stacked Bar Chart', 'Mark the table and choose Insert, Column chart, Stacked. Each column shows its parts and the whole.', 'Put the most important part at the bottom.',
  'D2', (('Month', 't'), ('Shop', 'n'), ('Online', 'n'), ('Together', 'n', '=B{r}+C{r}')), [('Jan', 40, 20, 60), ('Feb', 35, 30, 65), ('Mar', 45, 25, 70), ('Apr', 50, 40, 90)],
  ('Mark the months and the parts, but not the total.', 'Choose the second small picture in the menu, “Stacked”.', 'Use two to four parts. With more, nobody can read it.'),
  ('If the columns are twice as high', 'The total was marked too and stands on top of its own parts. Take it out.'), 'LibreOffice: Insert, Chart, Column, “Stacked”. Google Sheets: chart type “Stacked column chart”.',
  chart=dict(kind='stacked', title='Orders in the shop and online', categories="'Answer'!$A$2:$A$5", series=[('Shop', "'Answer'!$B$2:$B$5"), ('Online', "'Answer'!$C$2:$C$5")], data=[('Jan', 40, 20), ('Feb', 35, 30), ('Mar', 45, 25), ('Apr', 50, 40)]), tweak='stacked', sheet='sales-tracker', phrase='excel stacked bar chart')
A('histogram', 'charts', 'Histogram: How Often Each Size Comes Up', 'Count the values in steps with COUNTIFS, then draw a column chart from the counts.', 'Excel 2016 or newer also has Insert, Statistic chart, Histogram.',
  'E2', (('Points', 'n'),), [(52,), (61,), (64,), (68,), (71,), (73,), (75,), (78,), (84,), (91,)],
  ('Choose steps that are easy to say, for example ten points.', 'Count each step with the formula.', 'Mark the steps and the counts, and insert a column chart. Set the gap between columns to almost 0.'),
  ('If one value is counted twice', 'Two steps share a border. Use “from” with >= and “to” with < only.'), 'Google Sheets has “Histogram chart”. In LibreOffice use the counted table, as here.',
  right=((('From', 'n'), ('Step', 't'), ('Count', 'n', '=COUNTIFS(A2:A11,">="&C{r},A2:A11,"<"&C{r}+10)')), [(50, '50-59', 1), (60, '60-69', 3), (70, '70-79', 4), (80, '80-89', 1), (90, '90-99', 1)]),
  chart=dict(kind='column', title='How many people reached how many points', categories="'Answer'!$D$2:$D$6", series=[('People', "'Answer'!$E$2:$E$6")], data=[('50-59', 1), ('60-69', 3), ('70-79', 4), ('80-89', 1), ('90-99', 1)]), tweak='histogram', sheet='gradebook', phrase='excel histogram')
A('center-on-page', 'printing', 'Center a Table on the Printed Page', 'Choose Page layout, Margins, Custom margins, and tick “Horizontally”.', '“Vertically” puts it into the middle from top to bottom as well.',
  '', (('Item', 't'), ('Place', 't'), ('Pieces', 'n')), [('Oak shelf', 'Row 1', 8), ('Bracket', 'Row 1', 16), ('Lamp', 'Row 2', 3)],
  ('Open Page layout, Margins, Custom margins.', 'Tick “Horizontally” under “Center on page”.', 'Look at the preview before you print.'),
  ('If the table still stands to the left', 'There is something in a cell far to the right, or a print area with empty columns. Set the print area again.'), 'LibreOffice: Format, Page style, Page, Table alignment. Google Sheets: File, Print, Formatting, Alignment.',
  tweak='center', say='The sample file has this setting. Open the print preview to see it.', sheet='price-list', phrase='excel center print area on page')
A('header-and-footer', 'printing', 'Header and Footer on Every Page', 'Choose Insert, Header & Footer. Type your text, or use the buttons for page, date and file name.', 'You see it in the page view and on paper, not in the normal view.',
  '', (('Code', 't'), ('What it prints', 't')), [('&P', 'the page number'), ('&N', 'the number of pages'), ('&D', 'the date of printing'), ('&F', 'the name of the file'), ('&A', 'the name of the tab')],
  ('Choose Insert, Header & Footer, and click into the left, middle or right box.', 'Type, for example, Page &P of &N.', 'Go back with View, Normal.'),
  ('If a & does not print', 'It starts a code. Type && for one real sign, as in “Hart && Field”.'), 'LibreOffice: Insert, Headers and footers. Google Sheets: File, Print, Headers & footers.',
  sheet='client-list', phrase='excel print header and footer on every page')
# ---- list 28
A('wrap-text', 'lists', 'Wrap Text in a Cell', 'Click “Wrap text” on the Home tab, or press Alt, H, W one after the other.', 'If the row stays too low, double click on the line below its row number.',
  '', (('Task', 't'), ('Note', 't')), [('Order material', 'Ask for two offers and\ncompare the delivery days'), ('Photos', 'Morning light, white wall\nand one picture by hand')],
  ('Mark the cells and click “Wrap text”.', 'Set the width of the column first, then the height of the row.', 'For a break at a place you choose press Alt and Enter.'),
  ('If the row does not grow', 'Its height was set by hand, or the cell is merged. Use “AutoFit row height”; merged cells never grow by themselves.'), 'Google Sheets: Format, Wrapping, Wrap. LibreOffice: Format, Align text, Wrap text.',
  sheet='action-item-tracker', phrase='excel wrap text')
A('merge-cells', 'lists', 'Merge Cells Without Losing Text', 'The merge button keeps only the first cell. Join the text first: =A2&" "&B2.', 'For a heading over a table better use “Center across selection”.',
  'C2', (('First', 't'), ('Last', 't'), ('Together', 't', '=A{r}&" "&B{r}')), [('Rosa', 'Field', 'Rosa Field'), ('Noel', 'Hart', 'Noel Hart'), ('Mira', 'Stone', 'Mira Stone')],
  ('Write the joined text into a new column.', 'Copy it and paste it as values.', 'Now you can delete the two old columns.'),
  ('If sorting no longer works', 'Merged cells are in the way. Mark the table and choose “Unmerge cells”.'), '“Center across selection” stands in Excel under Format cells, Alignment. Google Sheets and LibreOffice only have merging.',
  sheet='guest-list', phrase='excel merge cells without losing data')
A('copy-formula-down', 'lists', 'Copy a Formula Down the Whole Column', 'Double click on the small square at the lower right corner of the cell.', 'It fills down to the last row of the column beside it.',
  'C2', (('Pieces', 'n'), ('Price', 'n'), ('Amount', 'n', '=A{r}*B{r}')), [(8, 40, 320), (16, 3.5, 56), (3, 28, 84), (50, 1.2, 60)],
  ('Type the formula into the first row.', 'Click on the cell and double click on the square.', 'For a part only, mark the cells and press Ctrl and D.'),
  ('If it stops too early', 'There is an empty cell in the column beside it. Mark the range by hand and press Ctrl and D.'), 'The double click works in all three. Google Sheets may also offer to fill the column for you.',
  say='A2 becomes A3, then A4. If a cell must stay the same, press F4 on it, and it gets dollar signs.', sheet='invoice-template', phrase='excel copy formula down column')
A('date-format', 'dates', 'Change the Date Format', 'Right click, Format cells, Custom, and type for example dd/mm/yyyy or d mmm yyyy.', 'The date itself stays the same, only the look changes.',
  'B2 C2 D2', (('Date', 'd'), ('dd/mm/yyyy', 't', '=TEXT(A{r},"dd/mm/yyyy")'), ('d mmm yyyy', 't', '=TEXT(A{r},"d mmm yyyy")'), ('yyyy-mm', 't', '=TEXT(A{r},"yyyy-mm")')),
  [('2027-01-19', '19/01/2027', '19 Jan 2027', '2027-01'), ('2027-12-05', '05/12/2027', '5 Dec 2027', '2027-12')],
  ('Mark the cells and open Format cells.', 'Choose “Custom” and type the pattern.', 'In a sentence use TEXT: ="Until "&TEXT(A2,"d mmm yyyy").'),
  ('If the look does not change', 'The cell holds text, not a date. Convert it first with Data, Text to columns, Date.'), 'The letters are the same in English versions. In other languages the program may want other letters, such as T for day in German.',
  sheet='content-calendar', phrase='excel date format')
A('progress-bar', 'lists', 'Progress Bar in a Cell', 'Mark the percent cells and choose Conditional formatting, Data bars.', 'With a formula: =REPT("█",ROUND(B2*10,0)) draws up to ten blocks.',
  'C2', (('Task', 't'), ('Done', 'p'), ('Bar', 't', '=REPT("█",ROUND(B{r}*10,0))&REPT("░",10-ROUND(B{r}*10,0))')), [('Plan', 1.0, '██████████'), ('Build', 0.6, '██████░░░░'), ('Test', 0.25, '███░░░░░░░'), ('Photos', 0, '░░░░░░░░░░')],
  ('Write the percent into one column.', 'Copy the formula into the next one.', 'Give the bar a colour with the normal font colour.'),
  ('If data bars are all full', 'The longest bar is 100% only if you say so. Open the rule and set the smallest value to 0 and the largest to 1.'), 'Data bars exist in Excel and LibreOffice, not in Google Sheets. The formula works in all three.',
  sheet='project-tracker', phrase='excel progress bar in cell')
