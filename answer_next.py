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
