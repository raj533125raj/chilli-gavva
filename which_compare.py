"""Twenty comparisons for the pages "Which one do I need?" (job V2, endless list). check = (text in the example, the same number counted again)."""
from which_pages import V

V('weekly-or-monthly-budget', 'Weekly vs Monthly Budget', 'weekly vs monthly budget', 'budget', ('budget', 'money', 'spending'), 'Weekly budget', 'Monthly budget',
  'A monthly budget fits bills, because most of them come once a month.', 'A weekly budget fits food, fuel and fun. Many people use both.',
  [('Best for', 'Food, fuel, going out', 'Rent, insurance, subscriptions'), ('You look at it', 'Once a week, five minutes', 'Once a month, half an hour'), ('A mistake shows', 'After a few days', 'Often in the last week'), ('Weak side', 'Large bills look scary', 'Four weeks are long to be careful')],
  ('The same money, both ways', 'Pay is 2,600 a month and the bills are 1,700. For everything else 900 are left.', ('', 'Counted', 'You may spend'), [('Per month', '2,600 - 1,700', '900.00'), ('Per week', '900 x 12 / 52', '207.69'), ('Not 900 / 4', '900 / 4', '225.00')]),
  ('You are paid every week', 'The money is gone before the month ends', 'You are just starting'), ('Your pay comes once a month', 'Most of your money goes to bills', 'You like one longer look'),
  'Put the bills into a monthly list. Divide what is left by the weeks, and look only at that number while you shop.',
  ('Dividing the month by four', 'A year has 52 weeks and not 48. If you divide by four you plan 17 too much each week in this example, and the fifth week has nothing.'),
  (('Which one is easier to keep?', 'The weekly one for most beginners. Seven days are short enough to remember what you bought.'), ('What if I am paid every two weeks?', 'Plan from payday to payday. Bills of the next 14 days come first, and the rest is for both weeks.'), ('Can one sheet do both?', 'Yes. Keep one list with dates. A sum by month and a sum by week can read the same lines.')),
  ('templates/checkbook-register', 'templates/cash-flow-forecast', 'spreadsheet-help/sum-by-month'), [('900.00', 2600 - 1700), ('207.69', 900 * 12 / 52), ('225.00', 900 / 4)])

V('zero-based-vs-traditional-budget', 'Zero Based Budget vs Traditional', 'zero based budget vs traditional', 'budget', ('budget', 'money', 'spending'), 'Zero based', 'Traditional',
  'In a zero based budget every coin gets a job until nothing is left to plan.', 'A traditional budget starts with last month and changes a little.',
  [('You start with', 'An empty page', 'The numbers of last month'), ('At the end stands', 'Zero left to plan', 'Some money without a name'), ('Time each month', 'About an hour', 'About a quarter of an hour'), ('Finds old costs', 'Yes, each one is asked again', 'Rarely')],
  ('One month, both ways', 'Pay is 2,600. In the traditional plan 250 have no job, and at the end of the month nobody knows where they went.', ('', 'Zero based', 'Traditional'), [('Bills', '1,700', '1,700'), ('Food', '430', '450'), ('Fun', '170', '200'), ('Savings', '300', '0'), ('Without a job', '0', '250')]),
  ('You do not know where the money goes', 'You want to save for something', 'Your costs change a lot'), ('Your months look alike', 'You already save by itself each month', 'You have ten minutes, not an hour'),
  'Do it zero based two times a year, in January and in the summer. In the months between, copy the plan and change what is new.',
  ('Thinking that zero means an empty account', 'Zero is what is left to plan, not what is left in the bank. Savings are a job too, and so is a small cushion.'),
  (('Do I have to spend everything?', 'No. You give everything a place. “Savings” and “car repair next year” are places.'), ('What if I forget something?', 'Take it from another line and write it down. The sum stays the same.'), ('Does it work when my pay changes?', 'Yes. Plan with the lowest month you had, and give extra money its job when it arrives.')),
  ('templates/checkbook-register', 'templates/subscription-tracker', 'spreadsheet-help/sum-by-category'), [('250', 2600 - 1700 - 450 - 200), ('0', 2600 - 1700 - 430 - 170 - 300)])

V('sinking-fund-vs-emergency-fund', 'Sinking Fund vs Emergency Fund', 'sinking fund vs emergency fund', 'budget', ('sinking', 'saving', 'budget'), 'Sinking fund', 'Emergency fund',
  'A sinking fund is for a cost you know is coming. An emergency fund is for one you do not know.', 'New tires are the first kind, a broken tooth is the second.',
  [('For', 'Insurance, gifts, car service', 'Job loss, sudden repair, illness'), ('You know the date', 'Yes, or nearly', 'No'), ('You know the amount', 'Yes, or nearly', 'No'), ('How it grows', 'A fixed part each month', 'Until it covers some months'), ('After you use it', 'It starts again for next year', 'You fill it up again')],
  ('What the two need each month', 'Two known costs become small parts. The emergency money is counted from the costs of a month instead.', ('', 'Counted', 'Result'), [('Insurance, due in 8 months', '480 / 8', '60.00'), ('Gifts, due in 10 months', '300 / 10', '30.00'), ('Three months of costs', '3 x 1,900', '5,700.00')]),
  ('The bill comes every year', 'You know roughly how much', 'It always surprises you anyway'), ('It may never happen', 'It would stop your normal life', 'You could not wait with it'),
  'Keep them apart, in two accounts or at least in two lines of a sheet. If the emergency money pays for gifts, it is not there for the tooth.',
  ('Calling a yearly bill an emergency', 'Insurance comes each year on the same day. Move it to the sinking fund, and the emergency money can stay untouched.'),
  (('Which one comes first?', 'Many people begin with a small cushion for surprises and then add the known costs. What is right for you depends on your own life.'), ('How many sinking funds do I need?', 'Three to six are enough for most homes: car, home, gifts, travel, insurance.'), ('Where does the money lie?', 'Somewhere you can reach it on the day of the bill, and apart from the money for shopping.')),
  ('tools/sinking-fund-calculator', 'templates/net-worth-sheet', 'templates/subscription-tracker'), [('60.00', 480 / 8), ('30.00', 300 / 10), ('5,700.00', 3 * 1900)])

V('gross-pay-vs-net-pay', 'Gross Pay vs Net Pay', 'gross pay vs net pay', 'budget', ('budget', 'money', 'job'), 'Gross pay', 'Net pay',
  'Gross pay is what you earn before anything is taken off. Net pay is what arrives in your account.', 'Plan your month with net pay.',
  [('Stands on the slip', 'At the top', 'At the bottom'), ('Used for', 'Contracts, job ads, raises', 'Your budget'), ('Between the two', 'Tax, insurance, pension', 'Tax, insurance, pension'), ('Changes with', 'Hours and pay rate', 'All of that, and the law')],
  ('One week of work', 'The parts that are taken off are an example. Yours stand on your own pay slip.', ('', 'Counted', 'Result'), [('Gross pay', '40 hours x 18', '720.00'), ('Tax, here 20%', '720 x 20%', '144.00'), ('Insurance', '', '36.00'), ('Net pay', '720 - 144 - 36', '540.00'), ('Net part of gross', '540 / 720', '75.0%')]),
  ('You compare two job offers', 'You talk about a raise', 'A form asks for your income before tax'), ('You plan rent and food', 'You want to know what an hour brings home', 'You save a part of your pay'),
  'Write both into your budget once a year. The gap between them shows what a raise will really bring.',
  ('Planning the month with the number from the contract', 'The contract names gross pay. In this example a quarter of it never reaches the account, and the plan breaks in the first week.'),
  (('How do I get from net to gross?', 'You cannot divide by one number, because tax often grows in steps. Use the official calculator of your country.'), ('Is overtime gross or net?', 'It is added to the gross pay first, and then the parts are taken off again.'), ('Which one do landlords ask for?', 'That differs. Read the form, and ask when it does not say it.')),
  ('templates/overtime-calculator', 'templates/weekly-timesheet', 'spreadsheet-help/percentage-of-total'), [('720.00', 40 * 18), ('144.00', 720 * .2), ('540.00', 720 - 144 - 36), ('75.0%', 540 / 720)])

V('biweekly-vs-semimonthly-pay', 'Biweekly vs Semimonthly Pay', 'biweekly vs semimonthly pay', 'budget', ('budget', 'money', 'bill'), 'Biweekly', 'Semimonthly',
  'Biweekly means every two weeks: 26 pays a year. Semimonthly means twice a month: 24 pays a year.', 'The year is the same, but each pay is not.',
  [('Payday', 'The same weekday', 'The same dates, often the 15th and the last'), ('Pays a year', '26, some years 27', '24'), ('Size of one pay', 'Smaller', 'Larger'), ('Months with three pays', 'Two, in most years', 'None'), ('Overtime by the week', 'Easy to see', 'A week can be cut in two')],
  ('39,000 a year, both ways', 'All numbers are before tax.', ('', 'Biweekly', 'Semimonthly'), [('Pays a year', '26', '24'), ('One pay', '1,500.00', '1,625.00'), ('A normal month', '3,000.00', '3,250.00'), ('A month with three pays', '4,500.00', 'never')]),
  ('You like the same weekday', 'You work by the hour', 'Two extra pays a year help you to save'), ('Your bills come on fixed dates', 'You want each month to be the same', 'You have a fixed salary'),
  'With biweekly pay plan each month with two pays only. The third one, twice a year, is free for a larger goal.',
  ('Mixing up biweekly and bimonthly', 'Bimonthly can mean twice a month or every two months. In a contract ask for the dates, and nobody has to guess.'),
  (('Do I earn more with one of them?', 'No. The year is the same. Only the size and the number of pays are different.'), ('When do three pays fall into one month?', 'When the first payday comes in the first days of a month. We have a guide with the months of 2027.'), ('How do I plan rent with biweekly pay?', 'Put half of the rent aside from each pay. After two pays it is complete.')),
  ('blog/which-months-have-three-paychecks-in-2027', 'templates/two-week-schedule', 'templates/cash-flow-forecast'), [('1,500.00', 39000 / 26), ('1,625.00', 39000 / 24), ('3,000.00', 39000 / 26 * 2), ('3,250.00', 39000 / 12), ('4,500.00', 39000 / 26 * 3)])
