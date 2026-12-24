"""Answers about dates and times (job V2, path E)."""
from answer_pages import A

SPLIT = 'Excel and LibreOffice show the result as a date or as a plain number, depending on the format of the cell.'

A('age', 'dates', 'Calculate Age From a Date of Birth', 'Use DATEDIF with the birth date, the day you ask about and "Y" for full years.', 'For the age today, write TODAY() instead of the second cell.',
  'D2 E2', (('Name', 't'), ('Born', 'd'), ('On this day', 'd'), ('Age', 'n', '=DATEDIF(B{r},C{r},"Y")'), ('and months', 'n', '=DATEDIF(B{r},C{r},"YM")')),
  [('Asha', '1990-05-04', '2027-01-20', 36, 8), ('Noel', '2019-01-20', '2027-01-20', 8, 0), ('Mira', '1958-12-31', '2027-01-20', 68, 0), ('Theo', '2004-02-29', '2027-01-20', 22, 10)],
  ('Type the birth dates as real dates. They stand on the right side of the cell when the program has understood them.', 'Write the formula into the first row and press Enter.', 'Pull the small square at the corner of the cell down to the last name.'),
  ('If you see #NUM!', 'The birth date is later than the second date. Look for a wrong year, or for two dates that have changed places.'),
  'All three know DATEDIF. Excel does not suggest it while you type, so you have to write the whole name yourself.',
  say='"Y" counts full years, "YM" counts the months that are left after them.')
A('days-between-dates', 'dates', 'Count the Days Between Two Dates', 'Subtract the first date from the last one: =B2-A2.', 'If both days should count, as for a holiday, add 1.',
  'C2 D2', (('From', 'd'), ('To', 'd'), ('Days between', 'n', '=B{r}-A{r}'), ('Both days counted', 'n', '=B{r}-A{r}+1')),
  [('2027-01-04', '2027-01-20', 16, 17), ('2027-02-20', '2027-03-05', 13, 14), ('2027-12-24', '2028-01-02', 9, 10)],
  ('Write the two dates into two cells.', 'Subtract the earlier one from the later one.', 'If the result looks like a date, change the format of the cell to “Number” or “General”.'),
  ('If you see a date instead of a number', 'The cell has taken over the date format. Choose “General” as the format, and 16 January 1900 becomes 16.'),
  'The sum works the same everywhere. ' + SPLIT + ' Google Sheets usually shows the number at once.', say='A date is a number that grows by 1 every day, so a simple minus is enough, also across the end of a year.', sheet='travel-itinerary')
A('hours-worked', 'dates', 'Calculate Hours Worked With a Break', 'Subtract the start from the end, multiply by 24, and take off the break: =(B2-A2)*24-C2/60.', 'The break is in minutes here, that is why it is divided by 60.',
  'D2', (('Start', 'h'), ('End', 'h'), ('Break, minutes', 'n'), ('Hours', 'n', '=(B{r}-A{r})*24-C{r}/60')),
  [('08:30', '17:00', 30, 8), ('09:15', '13:45', 0, '4.5'), ('07:45', '16:30', 45, 8)],
  ('Type times with a colon, for example 8:30.', 'Write the formula, and give the cell the format “Number”, not “Time”.', 'Add up the column with SUM. As these are normal numbers, the total is right even above 24 hours.'),
  ('If you see 0.33 or 08:00 instead of 8', 'A time is a part of a day. Without “times 24” you see a third of a day, and with the format “Time” you see a clock.'),
  'No difference in the formula. In Google Sheets choose Format, Number, Number for the result.', right=((('', 't'), ('All days', 'n')), [('Hours in all', ('=SUM(D2:D4)', '20.5', 'n'))]),
  words=('job',), sheet='weekly-timesheet')
A('time-past-midnight', 'dates', 'Subtract Times That Pass Midnight', 'Use =MOD(B2-A2,1)*24 to get the hours of a night shift.', 'MOD adds a whole day when the end is smaller than the start, so 22:00 to 06:00 gives 8.',
  'C2 D2', (('Start', 'h'), ('End', 'h'), ('Hours', 'n', '=MOD(B{r}-A{r},1)*24'), ('As a time', 'h', '=MOD(B{r}-A{r},1)')),
  [('22:00', '06:00', 8, '08:00'), ('18:30', '02:15', '7.75', '07:45'), ('09:00', '17:00', 8, '08:00')],
  ('Type only the two times, without a date.', 'Write the formula. It also works for a normal day.', 'For a shift longer than 24 hours, type date and time together into each cell and use =(B2-A2)*24.'),
  ('If you see ########', 'The simple =B2-A2 gives a negative time, and Excel cannot show that. MOD solves it.'),
  'LibreOffice and Google Sheets show a negative time with a minus sign, Excel fills the cell with ####. With MOD all three show the same.', sheet='employee-schedule')
A('minutes-to-hours', 'dates', 'Convert Minutes to Hours and Minutes', 'Divide by 1440 and show it as [h]:mm: =TEXT(A2/1440,"[h]:mm").', 'For hours with decimals, divide by 60.',
  'B2 C2 D2', (('Minutes', 'n'), ('h:mm', 't', '=TEXT(A{r}/1440,"[h]:mm")'), ('Hours', 'n', '=A{r}/60'), ('In words', 't', '=INT(A{r}/60)&" h "&MOD(A{r},60)&" min"')),
  [(90, '1:30', '1.5', '1 h 30 min'), (135, '2:15', '2.25', '2 h 15 min'), (1500, '25:00', 25, '25 h 0 min'), (45, '0:45', '0.75', '0 h 45 min')],
  ('Write the minutes as a plain number.', 'Take the first formula for a list that people read, the second one when you want to go on counting.', 'To add up many times, sum the minutes first and convert only the total.'),
  ('If 25 hours turn into 1:00', 'The square brackets are missing. [h] counts on after 24, h starts again at 0.'),
  'All three understand [h]. In a program with another language the letter can be different, for example [u] in Dutch.', say='A day has 1440 minutes. TEXT gives words, so you cannot add up that column.')
A('add-days-to-date', 'dates', 'Add Days or Months to a Date', 'Just add the number: =A2+30 is the day 30 days later.', 'For the same day next month use =EDATE(A2,1).',
  'B2 C2', (('Date', 'd'), ('30 days later', 'd', '=A{r}+30'), ('One month later', 'd', '=EDATE(A{r},1)')),
  [('2027-01-20', '2027-02-19', '2027-02-20'), ('2027-02-10', '2027-03-12', '2027-03-10'), ('2027-01-31', '2027-03-02', '2027-02-28')],
  ('Write the date into A2 and the formula next to it.', 'Take a minus to go back: =A2-30.', 'If the result is a number such as 46437, give the cell a date format.'),
  ('If you see #VALUE!', 'The date is text, for example 20.01.2027 in a program that expects 20/01/2027. Type it again in the form your program uses.'),
  'Same formulas everywhere. EDATE goes to the last day when the next month is shorter: 31 January becomes 28 February.', say='30 days and one month are not the same, as the last row shows.', sheet='rent-payment-tracker')
A('month-name', 'dates', 'Get the Name of the Month From a Date', 'Use =TEXT(A2,"mmmm") for January, or "mmm" for Jan.', 'The date in A2 stays as it is.',
  'B2 C2', (('Date', 'd'), ('Month', 't', '=TEXT(A{r},"mmmm")'), ('Short', 't', '=TEXT(A{r},"mmm")'), ('Number', 'n', '=MONTH(A{r})')),
  [('2027-01-20', 'January', 'Jan', 1), ('2027-08-03', 'August', 'Aug', 8), ('2027-12-24', 'December', 'Dec', 12)],
  ('Put the formula next to the date.', 'Add the year with "mmmm yyyy" if your list covers more than one.', 'Sort by the number of the month, never by its name, or April comes before January.'),
  ('If you see “mmmm” instead of a name', 'Your program uses other letters for the month because of its language. Try the letters from its own list of date formats.'),
  'The name comes in the language of the program or of the file. LibreOffice and Google Sheets use the same codes as Excel in English.', say='Two letters, "mm", give 01. Three give Jan, four give January.')
A('working-days', 'dates', 'Count Working Days Between Two Dates', 'Use =NETWORKDAYS(A2,B2): it counts Monday to Friday, with the first and the last day.', 'Add a list of holidays as the third part and they are left out too.',
  'C2 G5', (('From', 'd'), ('To', 'd'), ('Working days', 'n', '=NETWORKDAYS(A{r},B{r})')), [('2027-01-04', '2027-01-20', 13), ('2027-01-25', '2027-02-05', 10), ('2027-03-01', '2027-03-31', 23), (None, None, ('', None, 't'))],
  ('Write both dates as real dates.', 'Put your holidays into their own cells, one below the other.', 'Name these cells as the third part, as in G5.'),
  ('If the number is one too large', 'NETWORKDAYS counts both ends. Monday to Tuesday is 2, not 1. Subtract 1 if you want the days in between.'),
  'All three know it. For another weekend, for example Friday and Saturday, use NETWORKDAYS.INTL.',
  right=((('Name', 't'), ('', 'n'), ('Value', 'n')), [('Holiday', '', ('2027-01-06', None, 'd')), ('Holiday', '', ('2027-02-01', None, 'd')), ('', '', ''), ('First row without holidays', '', ('=NETWORKDAYS(A2,B2,G2:G3)', 12, 'n'))]), sheet='leave-tracker')
A('last-day-of-month', 'dates', 'Find the Last Day of a Month', 'Use =EOMONTH(A2,0). It gives the last day of the month in which the date lies.', 'With 1 instead of 0 you get the end of the next month.',
  'B2 C2', (('Date', 'd'), ('Last day', 'd', '=EOMONTH(A{r},0)'), ('Days in the month', 'n', '=DAY(EOMONTH(A{r},0))'), ('First day', 'd', '=EOMONTH(A{r},-1)+1')),
  [('2027-01-20', '2027-01-31', 31, '2027-01-01'), ('2027-02-10', '2027-02-28', 28, '2027-02-01'), ('2028-02-10', '2028-02-29', 29, '2028-02-01')],
  ('Write any day of the month into A2.', 'Type the formula and give the cell a date format.', 'For the first day, take the end of the month before and add 1.'),
  ('If you see 46418', 'This is the right day, shown as a number. Change the format of the cell to “Date”.'),
  'No difference. Leap years are built in, as the February of 2028 shows.', sheet='rent-payment-tracker')
A('day-of-week', 'dates', 'Get the Day of the Week From a Date', 'Use =TEXT(A2,"dddd") for Wednesday, or "ddd" for Wed.', 'If you need a number, =WEEKDAY(A2,2) gives 1 for Monday and 7 for Sunday.',
  'B2 C2', (('Date', 'd'), ('Day', 't', '=TEXT(A{r},"dddd")'), ('Number', 'n', '=WEEKDAY(A{r},2)'), ('Weekend?', 't', '=IF(WEEKDAY(A{r},2)>5,"weekend","")')),
  [('2027-01-20', 'Wednesday', 3, ''), ('2027-07-04', 'Sunday', 7, 'weekend'), ('2027-12-24', 'Friday', 5, '')],
  ('Write the date and put the formula next to it.', 'Use the number for tests, for example to find weekends.', 'If only the look matters, leave out the formula and give the date the format "dddd".'),
  ('If Sunday counts as 1', 'The second part is missing. WEEKDAY(A2) starts with Sunday, WEEKDAY(A2,2) starts with Monday.'),
  'Same in all three. The name appears in the language of the program.', sheet='employee-schedule')
A('week-number', 'dates', 'Get the Week Number of a Date', 'Use =ISOWEEKNUM(A2) for the week number that calendars in Europe show.', 'In the United States =WEEKNUM(A2) is more common: week 1 starts on 1 January.',
  'B2 C2', (('Date', 'd'), ('ISO week', 'n', '=ISOWEEKNUM(A{r})'), ('US week', 'n', '=WEEKNUM(A{r})')), [('2027-01-01', 53, 1), ('2027-01-04', 1, 2), ('2027-01-20', 3, 4), ('2027-12-31', 52, 53)],
  ('Decide which count your team uses, and compare one date with a printed calendar.', 'Write the formula next to the date.', 'Put the year beside it in long lists, because every year has a week 1.'),
  ('If the first days of January say 53', 'That is right for ISO weeks. 1 January 2027 is a Friday and still belongs to the last week of 2026.'),
  'All three have both functions. Very old versions of Excel, before 2013, only know WEEKNUM(A2,21) for the ISO week.', say='The ISO week starts on Monday, and week 1 is the week with the first Thursday of the year.')
A('months-between-dates', 'dates', 'Count the Months Between Two Dates', 'Use =DATEDIF(A2,B2,"M") for full months.', 'If every calendar month that was touched should count, use years times 12 plus months.',
  'C2 D2', (('From', 'd'), ('To', 'd'), ('Full months', 'n', '=DATEDIF(A{r},B{r},"M")'), ('By the calendar', 'n', '=(YEAR(B{r})-YEAR(A{r}))*12+MONTH(B{r})-MONTH(A{r})')),
  [('2027-01-15', '2027-06-15', 5, 5), ('2027-01-31', '2027-03-01', 1, 2), ('2026-11-20', '2027-01-19', 1, 2)],
  ('Ask first what counts as a month: 30 days that have passed, or a new page in the calendar.', 'Take the first formula for contracts and ages, the second one for plans by month.', 'Test it with one case that you know.'),
  ('If the result is one too small', 'The last month is not full yet. From 20 November to 19 January only one full month has passed.'),
  'Same result in all three programs for full months.', sheet='loan-amortization-schedule')
A('birthdays-this-month', 'dates', 'Sort Birthdays by Month and Day', 'Add a helper column with =MONTH(B2)*100+DAY(B2) and sort by it.', 'Sorting by the birth date itself would put the oldest person first.',
  'C2', (('Name', 't'), ('Born', 'd'), ('Sort by this', 'n', '=MONTH(B{r})*100+DAY(B{r})')), [('Lena', '2015-01-09', 109), ('Noel', '2019-01-20', 120), ('Asha', '1990-05-04', 504), ('Mira', '1958-12-31', '1,231')],
  ('Write the formula into the column next to the birth dates.', 'Select the whole table, with the names.', 'Choose Sort and take the helper column, smallest first.'),
  ('If the names no longer fit the dates', 'Only one column was sorted. Undo it, select all columns, and sort again.'),
  'Sorting is under Data in Excel, LibreOffice and Google Sheets. The formula is the same.', right=((('Month', 'n'), ('Birthdays', 'n')), [(1, ('=SUMPRODUCT(--(MONTH(B2:B5)=E2))', 2, 'n'))]),
  say='4 May becomes 504 and 31 December becomes 1231, so the year no longer matters. On the right you see how many birthdays a month has.')
A('count-dates-in-a-month', 'dates', 'Count the Dates in One Month', 'Use COUNTIFS with the first day of the month and the first day of the next one.', 'COUNTIF alone cannot look at the month inside a date.',
  'D2 D3', (('Date', 'd'), ('What', 't')), [('2027-01-04', 'call'), ('2027-01-19', 'visit'), ('2027-02-02', 'call'), ('2027-01-31', 'call'), ('2026-01-30', 'visit')],
  ('Write the first day of the month into both DATE parts.', 'Use "<" with the next month. So the 31st at 15:00 is counted too.', 'For January of any year take the second formula.'),
  ('If the result is 0', 'The dates are probably text. A real date moves to the right side of the cell and changes when you change the format.'),
  'Works the same everywhere. The quotes around ">=" and the & sign are needed in all three.',
  right=((('Count', 'n'), ('What it counts', 't')), [(('=COUNTIFS(A:A,">="&DATE(2027,1,1),A:A,"<"&DATE(2027,2,1))', 3, 'n'), 'January 2027'), (('=SUMPRODUCT(--(MONTH(A2:A6)=1))', 4, 'n'), 'January, any year')]), sheet='call-log')
A('overdue-dates', 'dates', 'Highlight Overdue Dates', 'Use a colour rule with the formula =AND(B2<TODAY(),C2="").', 'It flags every row whose date has passed while the “Done” cell is still empty.',
  'D2', (('Task', 't'), ('Due', 'd'), ('Done', 't'), ('Late?', 't', '=IF(AND(B{r}<TODAY(),C{r}=""),"late","")')),
  [('Call the bank', '2027-01-12', '', 'late'), ('Send the offer', '2027-01-15', 'yes', ''), ('Book the hall', '2027-02-01', '', '')],
  ('Select the rows from A2 to the end of the table.', 'Choose Conditional formatting and then “Use a formula”.', 'Type =AND(B2<TODAY(),C2="") and choose a colour. Put a dollar sign before the letters B and C if the whole row should turn red.'),
  ('If empty rows turn red', 'An empty date counts as 0, and 0 is long ago. Add one more test inside AND: B2<>"".'),
  'Excel: Home, Conditional formatting. LibreOffice: Format, Conditional. Google Sheets: Format, Conditional formatting, “Custom formula is”.',
  say='The formula in column D is the same test, written so that you can read it.', rules=(('A2:C4', 'AND($B2<TODAY(),$C2="",$B2<>"")', 'stop'),), sheet='action-item-tracker')
