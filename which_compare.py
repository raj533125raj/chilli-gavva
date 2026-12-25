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

V('fixed-vs-variable-expenses', 'Fixed vs Variable Expenses', 'fixed vs variable expenses', 'budget', ('expense', 'budget', 'bill'), 'Fixed', 'Variable',
  'A fixed expense is the same every month, like rent. A variable one changes with what you do, like food.', 'You plan the first and you steer the second.',
  [('Examples', 'Rent, internet, insurance', 'Food, fuel, power, clothes'), ('You know it before', 'Yes', 'Only roughly'), ('How to lower it', 'Change or end a contract', 'Change a habit'), ('Shows after', 'One decision, each month', 'A few weeks of small steps')],
  ('Three months in one home', 'For the variable ones take the average of some months. One month alone can be far off.', ('', 'January', 'February', 'March', 'Plan with'), [('Rent', '1,100', '1,100', '1,100', '1,100.00'), ('Internet', '45', '45', '45', '45.00'), ('Food', '410', '460', '395', '421.67'), ('Power', '90', '120', '75', '95.00')]),
  ('The amount stands in a contract', 'It leaves your account by itself', 'You could write it down for next May'), ('You decide in the shop', 'It depends on weather or season', 'No two months are alike'),
  'Look at the fixed ones twice a year with the contracts on the table. Look at the variable ones every week.',
  ('Forgetting the yearly bills', 'Car insurance once a year is fixed too. Divide it by 12 and put it into each month, or it looks like bad luck.'),
  (('Is the phone bill fixed or variable?', 'With a flat plan it is fixed. If you pay for each unit it is variable.'), ('What are they in a business?', 'The same idea: rent stays when you sell nothing, material grows with each order. The point where both are covered is called break-even.'), ('Which should I lower first?', 'A fixed one brings more for one hour of work, because it helps every month after that.')),
  ('templates/subscription-tracker', 'templates/electricity-bill-sheet', 'templates/break-even-analysis'), [('421.67', (410 + 460 + 395) / 3), ('95.00', (90 + 120 + 75) / 3)])

V('markup-vs-margin', 'Markup vs Margin', 'markup vs margin', 'small-business', ('small business', 'inventory', 'order'), 'Markup', 'Margin',
  'Markup compares what you earn with the cost. Margin compares it with the sale.', 'A markup of 50% is a margin of only 33.3%.',
  [('Formula', '(sale - cost) / cost', '(sale - cost) / sale'), ('Used for', 'Setting what you ask', 'Seeing what stays'), ('Can be over 100%', 'Yes', 'No'), ('Which is larger', 'Always this one', 'Always smaller')],
  ('The same item, both ways', 'An item costs you 20. The table shows three amounts you could ask for it.', ('You ask', 'You earn', 'Markup', 'Margin'), [('25', '5', '25.0%', '20.0%'), ('30', '10', '50.0%', '33.3%'), ('40', '20', '100.0%', '50.0%')]),
  ('You know the cost and need a number for the label', 'You add the same part to all items', 'A supplier gives you a list'), ('You compare products', 'You want to know what is left for rent and pay', 'Somebody asks how your shop is doing'),
  'Decide on the margin you need, and work out the label from it: cost divided by 1 minus margin. For 20 and 33.3% that is 30.',
  ('Adding the margin to the cost', 'You want a margin of 40% and add 40% to the cost. Now you have a margin of 28.6% only. Divide by 0.6 instead of multiplying by 1.4.'),
  (('How do I turn a markup into a margin?', 'Divide the markup by 1 plus the markup. 0.5 divided by 1.5 is 0.333.'), ('And a margin into a markup?', 'Divide the margin by 1 minus the margin. 0.2 divided by 0.8 is 0.25.'), ('Is tax part of it?', 'Work without sales tax in both numbers. It does not belong to you.')),
  ('templates/price-list', 'spreadsheet-help/profit-margin', 'templates/break-even-analysis'), [('25.0%', 5 / 20), ('20.0%', 5 / 25), ('50.0%', 10 / 20), ('33.3%', 10 / 30), ('100.0%', 20 / 20), ('28.6%', .4 / 1.4)])

V('invoice-vs-receipt', 'Invoice vs Receipt', 'invoice vs receipt', 'small-business', ('invoice', 'client', 'small business'), 'Invoice', 'Receipt',
  'An invoice asks for money. A receipt says that the money has arrived.', 'The invoice comes before the payment, the receipt after it.',
  [('Written', 'Before the payment', 'After the payment'), ('Says', 'Please pay this until a date', 'Paid, thank you'), ('Must have', 'Number, due date, what was done', 'Date, amount, how it was paid'), ('Shows a debt', 'Yes', 'No, it closes one')],
  ('One job, two papers', 'A photographer works on 4 March. The client pays on 16 March.', ('Date', 'What happens', 'Paper', 'Still open'), [('4 March', 'Work is done', 'Invoice 2027-014', '480.00'), ('16 March', 'Client pays 300', 'Receipt 31', '180.00'), ('25 March', 'Client pays the rest', 'Receipt 32', '0.00')]),
  ('The client pays later', 'You sell to a company', 'You want a due date'), ('The money is already here', 'You sell at a market or in a shop', 'Somebody pays the rent in cash'),
  'Use both when a client pays later. Write the number of the invoice on the receipt, and each payment finds its place.',
  ('Sending the invoice again as a receipt', 'A paid invoice without the word “paid” looks like a new bill. Add “paid on” with the date, or write a short receipt.'),
  (('Is an invoice a proof of payment?', 'No. It only shows what somebody should pay. A receipt or the line in the bank account is the proof.'), ('Do I need both for a small sale?', 'In a shop the receipt is enough for most buyers. Rules for businesses differ from country to country.'), ('What is a bill?', 'The same paper seen from the other side. The seller writes an invoice, the buyer has a bill to pay.')),
  ('templates/invoice-template', 'templates/receipt-template', 'templates/payment-reminder-letter'), [('180.00', 480 - 300), ('0.00', 480 - 300 - 180)])

V('quote-vs-invoice', 'Quote vs Invoice', 'quote vs invoice', 'small-business', ('invoice', 'client', 'freelance'), 'Quote', 'Invoice',
  'A quote comes before the work and says what it will cost.', 'An invoice comes after the work, or after a part of it, and asks for the money.',
  [('Written', 'Before anybody says yes', 'After the work or a step of it'), ('The client answers with', 'Yes or no', 'A payment'), ('Has a date for', 'How long the offer is valid', 'Until when to pay'), ('Goes into your books', 'No', 'Yes')],
  ('From the offer to the payment', 'The client adds one small thing on the way. It gets its own line, so nobody is surprised.', ('Line', 'Quote', 'Invoice'), [('Design, 12 hours at 40', '480.00', '480.00'), ('Printing', '95.00', '95.00'), ('Extra: second language, 3 hours at 40', '', '120.00'), ('Total', '575.00', '695.00')]),
  ('The client asks: how much?', 'You compete with others', 'The work is not clear yet'), ('The work is done', 'A step of a long job is finished', 'You agreed on a payment in advance'),
  'Copy the lines of the quote into the invoice, in the same order. Add new work below, with the date on which the client said yes.',
  ('Starting on a quote without a clear yes', 'A friendly phone call is hard to prove later. Ask for one line by mail: “Yes, please start with offer 27.”'),
  (('May the invoice be higher than the quote?', 'Only for things the client has agreed to. Local law can set limits, so write down each change.'), ('Does a quote need a number?', 'It helps. “Offer 27” is easier to talk about than “the mail from Tuesday”.'), ('How long should a quote be valid?', 'Many people write 14 or 30 days. After that costs can change.')),
  ('templates/quotation-template', 'templates/invoice-template', 'templates/job-costing-sheet'), [('480.00', 12 * 40), ('575.00', 480 + 95), ('120.00', 3 * 40), ('695.00', 575 + 120)])

V('estimate-vs-quote', 'Estimate vs Quote', 'estimate vs quote', 'small-business', ('client', 'freelance', 'small business'), 'Estimate', 'Quote',
  'An estimate is a careful guess and may change. A quote is a fixed offer.', 'Give an estimate while things are open, and a quote when the work is clear.',
  [('Says', 'About 8 to 10 hours', 'This work for this amount'), ('May change', 'Yes, tell the client early', 'Only when the work changes'), ('Who carries the risk', 'More the client', 'More you'), ('Good for', 'Repairs, old houses, new ideas', 'Work you have done before')],
  ('The same garden wall', 'One hour costs 45. The work takes nine and a half hours in the end.', ('', 'Counted', 'Client pays'), [('Estimate, low', '8 x 45', '360.00'), ('Estimate, high', '10 x 45', '450.00'), ('Paid after an estimate', '9.5 x 45', '427.50'), ('Paid after a quote', 'fixed', '420.00')]),
  ('Nobody can see behind the wall yet', 'The client only wants a first idea', 'Material costs move fast'), ('You know the work well', 'The client compares offers', 'A company needs a fixed number'),
  'Begin with an estimate for the first talk. When you have seen everything, send a quote that replaces it, and say so in the first line.',
  ('Writing one number and calling it an estimate', 'Clients remember one number as a promise. Write a range, and what could move it: “8 to 10 hours, more if the ground is wet”.'),
  (('Is an estimate binding?', 'Often not, but in some countries you must warn the client when it gets much higher. Look up the local rule.'), ('How wide may the range be?', 'If the high number is more than a third above the low one, ask more questions first.'), ('What do I do when the work takes longer?', 'Tell the client before you go on, not on the invoice.')),
  ('templates/job-costing-sheet', 'templates/quotation-template', 'templates/work-order'), [('360.00', 8 * 45), ('450.00', 450), ('427.50', 9.5 * 45)])

V('purchase-order-vs-invoice', 'Purchase Order vs Invoice', 'purchase order vs invoice', 'small-business', ('order', 'inventory', 'vendor'), 'Purchase order', 'Invoice',
  'The buyer writes the purchase order and says: please send this. The seller writes the invoice and says: please pay this.', '',
  [('Written by', 'The buyer', 'The seller'), ('Comes', 'Before the goods', 'With or after the goods'), ('Says', 'What, how many, when', 'How much, until when'), ('Protects', 'Against wrong deliveries', 'Against forgotten payments')],
  ('Three papers next to each other', 'Ordered are 40 boxes at 3.50. Only 36 arrive, but the invoice asks for all of them.', ('Paper', 'Boxes', 'Amount'), [('Purchase order', '40', '140.00'), ('Delivery note', '36', '126.00'), ('Invoice', '40', '140.00'), ('Asked too much', '4', '14.00')]),
  ('You buy for a company', 'More than one person orders', 'The delivery comes in parts'), ('You have sold something', 'You want to be paid', 'The buyer needs a paper for the books'),
  'Compare three papers before you pay: order, delivery note, invoice. People call it a three-way match, and it takes one minute.',
  ('Paying an invoice without looking at the delivery', 'In the example it would cost 14.00 for boxes that never came. Write the order number on every paper, and the check is quick.'),
  (('Does a small shop need purchase orders?', 'Not by law in most places. From the third supplier on they save a lot of searching.'), ('Whose number goes on the invoice?', 'Both: the seller’s invoice number and the buyer’s order number.'), ('What if the amounts are different?', 'Do not pay yet. Call the seller and ask for a corrected invoice or a credit note.')),
  ('templates/purchase-order', 'templates/invoice-template', 'templates/receiving-log'), [('140.00', 40 * 3.5), ('126.00', 36 * 3.5), ('14.00', 4 * 3.5)])

V('profit-vs-cash-flow', 'Profit vs Cash Flow', 'profit vs cash flow', 'small-business', ('small business', 'revenue', 'invoice'), 'Profit', 'Cash flow',
  'Profit is what you earned on paper. Cash flow is what really came in and went out.', 'A business can have a profit and still not be able to pay the rent.',
  [('Counts a sale', 'When the work is done', 'When the money arrives'), ('Answers', 'Is the work worth it?', 'Can I pay on Friday?'), ('Look at it', 'Every month', 'Every week'), ('A loan', 'Is not a profit', 'Is money that comes in')],
  ('One order in spring', 'You buy material in March, send the invoice in March, and the client pays in May.', ('Month', 'Profit', 'Money in and out', 'In the account, start 2,000'), [('March', '1,200', '-1,800', '200'), ('April', '0', '0', '200'), ('May', '0', '3,000', '3,200')]),
  ('You decide if a product stays', 'You compare two years', 'You talk to your tax advisor'), ('Clients pay late', 'You buy material first', 'You want to hire somebody'),
  'Read both side by side. A good profit with an empty account means: ask for a part in advance, or send invoices sooner.',
  ('Spending money because the month had a profit', 'In the example March shows 1,200 profit, and the account has only 200 left. Look at the account and at the due dates first.'),
  (('Can cash flow be good while I make a loss?', 'Yes, for some time, for example with a loan or when clients pay in advance. It does not last.'), ('How far should I look ahead?', 'Three months is a good start: all bills with their dates, all invoices with the day you really expect the money.'), ('Where do taxes belong?', 'Put them into the cash plan on the day they are due. That is the date people forget.')),
  ('templates/cash-flow-forecast', 'templates/profit-and-loss', 'templates/payment-reminder-letter'), [('1,200', 3000 - 1800), ('200', 2000 - 1800), ('3,200', 200 + 3000)])

V('budget-vs-forecast', 'Budget vs Forecast', 'budget vs forecast', 'small-business', ('budget', 'small business', 'revenue'), 'Budget', 'Forecast',
  'A budget is what you want to happen. A forecast is what will probably happen, seen from today.', 'The budget stays, the forecast moves.',
  [('Made', 'Once, before the year', 'Again every month'), ('Built from', 'Goals and decisions', 'Real numbers so far'), ('Changes', 'Rarely', 'Always'), ('Question', 'What do we allow?', 'Where will we land?')],
  ('After three months', 'The plan for the year is 12,000. From January to March 900, 850 and 950 came in.', ('', 'Counted', 'Result'), [('Budget for the year', '12 x 1,000', '12,000'), ('Real so far', '900 + 850 + 950', '2,700'), ('Forecast for the year', '2,700 / 3 x 12', '10,800'), ('Missing at the end', '12,000 - 10,800', '1,200')]),
  ('You share out money', 'Several people spend', 'You need a goal to compare with'), ('The year has begun', 'Something large has changed', 'You must decide now and not in December'),
  'Keep both in one sheet: a column for the plan, a column for real numbers, and a column for the forecast that grows out of them.',
  ('Changing the budget when the numbers are bad', 'Then nobody sees the gap. Leave the plan as it is, write the forecast next to it and talk about the difference.'),
  (('Is a simple average good enough?', 'For even months yes. If you sell most in December, compare with the same months of last year.'), ('How often should I make a forecast?', 'Once a month, on the day when the real numbers are complete.'), ('What does “actual” mean?', 'The real number. Plans often have three columns: budget, actual, forecast.')),
  ('templates/profit-and-loss', 'templates/sales-tracker', 'spreadsheet-help/percentage-increase'), [('12,000', 12 * 1000), ('2,700', 900 + 850 + 950), ('10,800', 2700 / 3 * 12), ('1,200', 12000 - 10800)])

V('index-match-vs-vlookup', 'INDEX MATCH vs VLOOKUP', 'index match vs vlookup', 'budget', ('spreadsheet', 'budget', 'expense'), 'INDEX and MATCH', 'VLOOKUP',
  'VLOOKUP is shorter to write. INDEX with MATCH also looks to the left and does not break when you add a column.', '',
  [('Looks to the left', 'Yes', 'No'), ('You add a column', 'Still right', 'Can show the wrong column'), ('Length', 'Two functions', 'One function'), ('Works in old files', 'Yes', 'Yes'), ('Finds the first match', 'Yes', 'Yes')],
  ('One list, both formulas', 'The list has the item in A2:A4, the shelf in B2:B4 and the count in C2:C4.', ('A: Item', 'B: Shelf', 'C: Count'), [('Lamp', 'Left', '14'), ('Chair', 'Door', '6'), ('Table', 'Wall', '3')]),
  ('What you look for stands on the right', 'The table will still grow', 'Others will add columns'), ('The search word is in the first column', 'The table is small and stays as it is', 'You want one short formula'),
  'Both give 6 for the chair: =INDEX(C2:C4,MATCH("Chair",A2:A4,0)) and =VLOOKUP("Chair",A2:C4,3,FALSE).',
  ('Leaving out the 0 or FALSE at the end', 'Then both look for something near instead of the same word, and you get a number that looks right and is not.'),
  (('Which one is faster?', 'In normal lists you will not notice a difference. It only matters with many thousand formulas.'), ('What about XLOOKUP?', 'It does the work of both, but only newer programs have it. If others open your file, INDEX and MATCH is the safe choice.'), ('Can I search with two conditions?', 'Yes, we have a short answer for that with a sample file.')),
  ('spreadsheet-help/index-match', 'spreadsheet-help/vlookup', 'spreadsheet-help/xlookup-or-vlookup', 'spreadsheet-help/lookup-two-criteria'), [('6', {'Lamp': 14, 'Chair': 6, 'Table': 3}['Chair'])])

V('mean-vs-median', 'Mean vs Median', 'mean vs median', 'students', ('student', 'study', 'school'), 'Mean', 'Median',
  'The mean is the sum divided by how many there are. The median is the value in the middle of the sorted list.', 'One very large number pulls the mean, not the median.',
  [('How to find it', 'Add all, divide by the count', 'Sort, take the middle one'), ('One extreme value', 'Moves it a lot', 'Hardly moves it'), ('Good for', 'Test points, temperatures', 'Pay, rent, house costs'), ('In a sheet', '=AVERAGE(A2:A6)', '=MEDIAN(A2:A6)')],
  ('The pay of five people', 'Four earn about the same, and one is the owner.', ('', 'Counted', 'Result'), [('All five, sorted', '1,900  2,000  2,100  2,200  9,000', ''), ('Mean', '17,200 / 5', '3,440'), ('Median', 'the third of five', '2,100'), ('Mean without the owner', '8,200 / 4', '2,050')]),
  ('The values are close together', 'You need the sum later', 'Every value should count the same'), ('Some values are extreme', 'You ask what is normal', 'You read about pay or rent'),
  'Work out both. If they are close, the list is even. If the mean is much higher, a few large values pull it up.',
  ('Taking the middle of a list that is not sorted', 'Sort first. With an even count take the two in the middle and their mean: for 2, 4, 6, 9 the median is 5.'),
  (('Is average the same as mean?', 'In daily talk yes. In statistics average can also mean the median or the mode, so say which one you took.'), ('What is the mode?', 'The value that comes most often. For shoe sizes in a shop it is more useful than the two others.'), ('Which one should a report show?', 'For pay and rent the median, for grades often the mean. Write the word next to the number.')),
  ('templates/gradebook', 'spreadsheet-help/average-without-zeros', 'spreadsheet-help/weighted-average'), [('3,440', 17200 / 5), ('2,100', sorted([1900, 2000, 9000, 2200, 2100])[2]), ('2,050', 8200 / 4)])

V('bar-chart-vs-histogram', 'Bar Chart vs Histogram', 'bar chart vs histogram', 'students', ('student', 'study', 'school'), 'Bar chart', 'Histogram',
  'A bar chart compares things with names, like cities. A histogram shows how often numbers fall into ranges, like ages from 20 to 29.', '',
  [('Below the bars', 'Names', 'Ranges of numbers'), ('Space between bars', 'Yes', 'No'), ('Order of the bars', 'You choose', 'Fixed, from small to large'), ('Question', 'Which one is largest?', 'Where do most values lie?')],
  ('Ten test results', 'The points are 42, 55, 58, 61, 64, 67, 68, 73, 79 and 91. For a histogram you count them in ranges.', ('Range', 'Results', 'How many'), [('40 to 49', '42', '1'), ('50 to 59', '55, 58', '2'), ('60 to 69', '61, 64, 67, 68', '4'), ('70 to 79', '73, 79', '2'), ('80 to 89', '', '0'), ('90 to 99', '91', '1')]),
  ('Each bar has a name', 'You compare shops, months or people', 'You want the largest bar first'), ('You have many single numbers', 'You want to see the shape', 'You look for values far away from the others'),
  'For a class: a bar chart shows the mean of each class. A histogram shows if one class has a large gap in the middle.',
  ('Sorting the bars of a histogram', 'The ranges have their own order. If you sort by size the shape is gone, and with it the reason for the chart.'),
  (('How many ranges are right?', 'Five to ten for a normal list. With too many every bar is 1, with too few all is one block.'), ('Is an empty range left out?', 'No. The gap at 80 to 89 is a result too.'), ('What about a column chart?', 'It is a bar chart that stands up. The difference to a histogram stays the same.')),
  ('spreadsheet-help/histogram', 'spreadsheet-help/bar-chart', 'templates/gradebook'), [(str(sum(lo <= p <= lo + 9 for p in (42, 55, 58, 61, 64, 67, 68, 73, 79, 91))), n) for lo, n in ((40, 1), (50, 2), (60, 4), (80, 0))])

V('weighted-vs-unweighted-gpa', 'Weighted vs Unweighted GPA', 'weighted vs unweighted gpa', 'students', ('student', 'college', 'school'), 'Weighted', 'Unweighted',
  'An unweighted GPA counts every class the same, up to 4.0. A weighted GPA gives extra points for harder classes, often up to 5.0.', '',
  [('Highest value', 'Often 5.0', '4.0'), ('Harder classes', 'Count more', 'Count the same'), ('Shows', 'Grades and courage', 'Grades only'), ('Easy to compare', 'Only inside one school', 'Between schools')],
  ('Four classes, both ways', 'This school adds one point for honors and AP classes. Yours can have another rule.', ('Class', 'Grade', 'Weighted', 'Unweighted'), [('AP Biology', 'A', '5.0', '4.0'), ('Art', 'A', '4.0', '4.0'), ('Honors English', 'B', '4.0', '3.0'), ('History', 'B', '3.0', '3.0'), ('GPA', '', '4.00', '3.50')]),
  ('You take harder classes', 'Your school ranks with it', 'The form asks for it'), ('You compare with another school', 'All your classes are regular', 'The form says “on a 4.0 scale”'),
  'Know both numbers. Write the scale next to it each time: 4.00 of 5.0, or 3.50 of 4.0. Without the scale nobody can read it.',
  ('Sending a weighted number without its scale', 'A 4.0 can be perfect or just good. If a form does not say which one it wants, ask, or give both.'),
  (('Which one do colleges look at?', 'Many look at both and at the classes themselves, and some work out their own number. The page of the college says more.'), ('How many extra points are normal?', 'Often 0.5 for honors and 1.0 for AP. Every school sets its own rule.'), ('Do longer classes count more?', 'With credits yes: multiply each grade by its credits and divide by all credits.')),
  ('templates/gpa-calculator', 'templates/weighted-grade-calculator', 'spreadsheet-help/weighted-average'), [('4.00', (5 + 4 + 4 + 3) / 4), ('3.50', (4 + 4 + 3 + 3) / 4)])

V('resume-vs-cv', 'Resume vs CV', 'resume vs cv', 'job-search', ('resume', 'job', 'cover letter'), 'Resume', 'CV',
  'In the United States a resume is one or two pages for one job, and a CV is the full list for research and teaching.', 'In Europe CV often just means resume.',
  [('Length', 'One page, two at most', 'As long as needed'), ('Has', 'What fits this job', 'Everything: papers, talks, courses'), ('You change it', 'For each application', 'When something new comes'), ('Used for', 'Most jobs in the US and Canada', 'Universities, research, medicine')],
  ('The same person, both papers', 'What Omar puts into each one after eight years of work.', ('Part', 'Resume', 'CV'), [('Jobs', 'The last 3', 'All 5'), ('Courses', 'The 2 that fit', 'All 11'), ('Papers and talks', 'None', '6'), ('Pages', '1', '4')]),
  ('A company looks for somebody', 'The ad says resume', 'You have little time to convince'), ('You apply at a university', 'You ask for a research grant', 'The ad in Europe says CV: then send the short kind'),
  'Keep one long list of everything you have done. It is your CV, and each resume is a page that you pick out of it.',
  ('Sending four pages because the ad says CV', 'Look at the country and the kind of work. A shop in Dublin that asks for a CV wants one or two pages.'),
  (('Do I add a photo?', 'In the US and the UK usually not. In some other countries it is still normal. Look at local examples.'), ('What goes first?', 'What the job needs most. For many that is the last job, for students the studies.'), ('Can I use the same file for all jobs?', 'You can, but change at least the first lines and the skills to the words of the ad.')),
  ('blog/how-to-write-a-resume-for-a-job-application', 'which/resume-format', 'blog/does-your-resume-match-the-job-ad'), [])

V('weekly-or-daily-planner', 'Weekly vs Daily Planner', 'weekly planner vs daily planner', 'planners-2027', ('weekly planner', 'daily planner', 'planner'), 'Weekly planner', 'Daily planner',
  'A weekly planner shows seven days at once and fits most people. A daily planner has room for every hour and fits full days.', '',
  [('You see', 'The whole week', 'One day, hour by hour'), ('Room for one day', 'Five to eight lines', 'A full page'), ('Time to fill it in', 'Ten minutes on Sunday', 'Five minutes every evening'), ('Pages a year', '53', '365')],
  ('One Tuesday, both ways', 'The same day has three lines in one planner and a page in the other.', ('Weekly planner', 'Daily planner'), [('Dentist 9:00', '9:00 dentist, leave at 8:35'), ('Report', '10:30 to 12:00 report, part 2'), ('Call Mira', '15:15 call Mira about the room')]),
  ('You have fewer than six fixed times a day', 'You want to see free evenings', 'You stop using planners in February'), ('Your day is cut into many pieces', 'You plan by the hour', 'You also want notes on the page'),
  'Use the week for the plan and a daily page only for full days. Loose pages are good for this, a bound book is not.',
  ('Buying the daily one to become more orderly', 'Empty pages feel bad. Begin with a week on one page, and change when it is too small three weeks in a row.'),
  (('What about a monthly planner?', 'It is for birthdays, trips and dates. It works well together with one of the two others.'), ('Which one is better for students?', 'A week, because classes repeat each week. In the time of exams a page a day helps.'), ('Paper or phone?', 'The phone is good at reminding. Paper is good at showing a week at a glance. Many people use both.')),
  ('templates/hourly-schedule', 'templates/class-schedule', 'which/planner'), [])

V('gantt-chart-vs-kanban', 'Gantt Chart vs Kanban Board', 'gantt chart vs kanban', 'small-business', ('client', 'planner', 'small business'), 'Gantt chart', 'Kanban board',
  'A Gantt chart shows when each task happens. A Kanban board shows where each task stands.', 'Take the first for a fixed end date, the second for work that never stops.',
  [('Shows', 'Bars on a calendar', 'Cards in columns'), ('Good for', 'A move, a building, a launch', 'Repairs, orders, a team list'), ('Late tasks', 'You see what moves with them', 'You see a card that stays'), ('Care it needs', 'New dates after each change', 'Move a card, done')],
  ('The same four tasks', 'On the board you see at once that only one person can work now. On the chart you see that Friday is in danger.', ('Task', 'Gantt chart', 'Kanban board'), [('Plan', 'Monday to Tuesday', 'Done'), ('Order', 'Wednesday', 'Doing'), ('Build', 'Thursday to Friday', 'Waiting for the order'), ('Test', 'Friday', 'To do')]),
  ('The end date is fixed', 'Tasks wait for each other', 'Somebody asks: when is it finished?'), ('New work comes in every day', 'The order changes often', 'Too many things are half done'),
  'Large steps on a small Gantt chart, daily work on the board. Each card carries the name of its step.',
  ('Drawing 80 bars', 'Nobody keeps them up to date. Ten to twenty steps are enough for the chart, and the small things go to the board or a list.'),
  (('Can I do both in a spreadsheet?', 'A Gantt chart yes, with colored cells. For a board a list with a status column and a filter does the same job.'), ('How many cards may be in “doing”?', 'A good rule is one or two for each person. That limit is the heart of the method.'), ('What is a milestone?', 'A day on which something important is ready. On the chart it is a point and not a bar.')),
  ('templates/gantt-chart', 'templates/project-tracker', 'templates/sprint-planning', 'which/project-template'), [])
