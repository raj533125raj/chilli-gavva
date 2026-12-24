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
