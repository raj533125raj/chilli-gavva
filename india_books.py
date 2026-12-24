"""V4-C: what is inside the Indian workbooks. india_kit.py turns these descriptions into files.

Every text here is English; the Hindi and Telugu words stand in specs/india/words/. A column line is
"Name | kind argument ~ how an invented row looks" or "Name | =kind formula". See india_kit.py for the formula words.
Records only: no tax, legal, health or money advice, and every percent or rate is typed by the user.
"""
import datetime as dt

from india_kit import MONTHS, Book, by_month, log, months, people, samples, slip

PAID_BY = ['Cash', 'UPI', 'Bank', 'Card', 'Cheque']
ORDER = 'Sort | =num IF({Balance#}<=0,"",{Balance#}-{ROW}/10000000)'
MONTHS_DUE = ('MAX(0,(YEAR(MIN(TODAY(),{E}))-YEAR(MAX({S},START)))*12+MONTH(MIN(TODAY(),{E}))-MONTH(MAX({S},START))+1)')
RED, AMBER, GREEN = 0, 1, 2


def _due(start, end=None):
    """Months that have begun since the start date (not before this year), up to today or the day of leaving."""
    until = 'IF({%s#}=0,TODAY(),{%s#})' % (end, end) if end else 'TODAY()'
    return MONTHS_DUE.replace('MIN(TODAY(),{E})', f'MIN(TODAY(),{until})' if end else 'TODAY()').replace('{S}', '{%s#}' % start)


def monthly_rows(people_tab, name, amount, start=None, ways=('UPI', 'UPI', 'Cash')):
    """Invented payments that fit the people: each month everybody pays, a few pay late and some have not paid yet."""
    def rows(book, rng):
        out, first = [], dt.date(book.year, book.first_month, 1)
        crowd = samples(book, book.tab(people_tab))
        months_ = (book.today.year - first.year) * 12 + book.today.month - first.month + 1
        for m in range(max(1, months_)):
            year, month = first.year + (first.month - 1 + m) // 12, (first.month - 1 + m) % 12 + 1
            for k, person in enumerate(crowd):
                came = person.get(start) if start else first
                if (came.year, came.month) > (year, month) or m >= months_ - 1 - (k % 5 == 3) and k % 3 != 0 or m >= months_ - 2 and k % 7 == 4:
                    continue
                day = min(book.today, dt.date(year, month, 2 + (k * 3) % 9))
                out.append({'Date': day, name: person[name], 'For Month': MONTHS[month - 1], 'Amount': person[amount], 'Paid By': ways[(k + m) % len(ways)]})
        out.sort(key=lambda r: r['Date'])
        for number, row in enumerate(out, 1):
            row['Receipt No'] = number
        return out
    return rows


EXPENSES = log('Expenses', 'Money that goes out: one row for each cost.', '''
Date | date
Expense Type | list Expense Type
Details | text ~ @costs
Amount | money ~ 200-4000/50
Paid By | list Paid By ~ Cash, UPI
Notes | note''')


def _expenses(**more):
    from india_kit import Tab
    tab = Tab('Expenses', 'log', EXPENSES.about, rows=300, **more)
    tab.columns = EXPENSES.columns
    return tab


KIRANA = dict(
    key='kirana', title='Kirana Shop Book', shop='Sri Balaji Kirana', accent='#B45309', first_month=4,
    who='For small grocery shops that write udhaar, sales and stock in notebooks.',
    lists={'Item Type': ['Rice and atta', 'Dal', 'Oil and ghee', 'Masala', 'Biscuits and snacks', 'Milk', 'Cold drinks', 'Soap and shampoo', 'Household', 'Other'],
           'Unit': ['kg', 'packet', 'litre', 'piece', 'dozen', 'bag'], 'Paid By': PAID_BY,
           'Expense Type': ['Rent', 'Electricity', 'Staff', 'Transport', 'Shop repair', 'Tea and small costs', 'Other']},
    pools={'items': ['Sona Masoori rice', 'Toor dal', 'Sunflower oil', 'Wheat atta', 'Sugar', 'Tea powder', 'Salt', 'Bath soap', 'Washing powder', 'Glucose biscuits', 'Red chilli powder', 'Moong dal'],
           'suppliers': ['Lakshmi Traders', 'New Market Wholesale', 'Sai Agencies'], 'costs': ['Shop rent', 'Current bill', 'Auto for goods', 'Helper', 'Tea']},
    tabs=[
        log('Day Book', 'Close the day in one row: cash, UPI and card sales.', '''
Date | date
Cash Sales | money ~ 2500-6500/10
UPI Sales | money ~ 1800-5200/10
Card Sales | money ~ some30:200-900/10
Total Sales | =money {Cash Sales#}+{UPI Sales#}+{Card Sales#}
Notes | note''', example=True),
        people('Customers', 'People who buy on udhaar. Their balance fills in by itself.', '''
Customer | text
Phone | phone
Old Balance | money ~ 0-600/100
Udhaar Given | =money SUMIFS([Udhaar.Udhaar Given],[Udhaar.Customer],{Customer})
Paid Back | =money SUMIFS([Udhaar.Paid Back],[Udhaar.Customer],{Customer})
Balance | =money {Old Balance#}+{Udhaar Given#}-{Paid Back#}
Limit | money ~ 2000-3000/500
Over The Limit | =text IF(AND({Limit#}>0,{Balance#}>{Limit#}),W(Stop udhaar),"")
''' + ORDER, colours=[('Balance', 'AND(N({Limit})>0,N({Balance})>N({Limit}))', RED)]),
        log('Udhaar', 'One row each time somebody takes goods on udhaar or pays back.', '''
Date | date
Customer | ref Customers
Udhaar Given | money ~ py:rng.randrange(80,900,10) if k%3 else None
Paid Back | money ~ py:None if k%3 else rng.randrange(150,900,50)
Paid By | list Paid By ~ py:None if k%3 else ['Cash','UPI'][k%2]
Notes | note'''),
        people('Stock', 'Count a shelf, type the number and the day. The tab says what to buy.', '''
Item | text ~ @items
Item Type | list Item Type ~ py:{'Sona Masoori rice':'Rice and atta','Toor dal':'Dal','Sunflower oil':'Oil and ghee','Wheat atta':'Rice and atta','Sugar':'Other','Tea powder':'Other','Salt':'Masala','Bath soap':'Soap and shampoo','Washing powder':'Household','Glucose biscuits':'Biscuits and snacks','Red chilli powder':'Masala','Moong dal':'Dal'}[row['Item']]
Unit | list Unit ~ py:{'Sunflower oil':'litre','Bath soap':'piece','Glucose biscuits':'packet','Tea powder':'packet','Salt':'packet'}.get(row['Item'],'kg')
Counted | num ~ 4-60
Counted On | date ~ py:today-dt.timedelta(days=9+k%5)
Bought After | =num SUMIFS([Purchases.Quantity],[Purchases.Item],{Item},[Purchases.Date],">"&{Counted On#})
In Hand | =num {Counted#}+{Bought After#}
Buy Again At | num ~ 10-20/5
Buying Rate | rate ~ 30-160/2
Stock Value | =money {In Hand#}*{Buying Rate#}
To Buy | =text IF({In Hand#}<={Buy Again At#},W(BUY),"")''', rows=300, colours=[('To Buy', '{To Buy}<>""', RED)]),
        log('Purchases', 'Goods that come in, and what you still have to pay for them.', '''
Date | date
Supplier | text ~ @suppliers
Item | ref Stock
Quantity | num ~ 5-40/5
Rate | rate ~ 30-150/2
Amount | =money {Quantity#}*{Rate#}
Paid Now | money ~ py:round(row['Quantity']*row['Rate']*rng.choice((1,1,1,.5)))
Balance | =money {Amount#}-{Paid Now#}
Notes | note''', colours=[('Balance', 'N({Balance})>0', AMBER)]),
        _expenses(sample=30),
        by_month('Your twelve months side by side.', ('Sales', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'),
                 ('Purchases', 'money', 'MSUM([Purchases.Amount]|[Purchases.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Sales}-{Purchases}-{Expenses}'), ('Udhaar Given', 'money', 'MSUM([Udhaar.Udhaar Given]|[Udhaar.Date])'),
                 ('Paid Back', 'money', 'MSUM([Udhaar.Paid Back]|[Udhaar.Date])'))],
    dashboard=dict(
        cards=[('Sales this month', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Udhaar still to come', 'money', 'SUM([Customers.Balance])', 'amber'),
               ('Items to buy now', 'num', 'COUNTIF([Stock.To Buy],W(BUY))', 'red'),
               ('Udhaar given this month', 'money', 'MSUM([Udhaar.Udhaar Given]|[Udhaar.Date])'), ('Paid back this month', 'money', 'MSUM([Udhaar.Paid Back]|[Udhaar.Date])'),
               ('Still to pay to suppliers', 'money', 'SUM([Purchases.Balance])', 'amber')],
        top=('Who has to pay udhaar?', 'Customers', 'Sort', 'large', ['Customer', 'Phone', 'Balance', 'Limit', 'Over The Limit']),
        months=['Sales', 'Purchases', 'Expenses', 'Left'], chart=['Sales', 'Purchases'],
        group=('Where the expenses go', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    steps=['Write every udhaar customer once on the Customers tab, with the old balance.', 'Every evening: one row on the Day Book, and one row on Udhaar for each customer.',
           'Once a week count a few shelves on the Stock tab. Red means: buy.'])

BILLS = dict(
    key='billbook', title='Shop Bill Book', shop='Asha Electricals', accent='#1D4ED8', first_month=4,
    who='For small shops and repair people who write bills and wait for payments.',
    settings=[('Tax percent, type your own or 0', 'pct', 0), ('Days to pay a bill', 'num', 15)], settings_shown={'Tax percent, type your own or 0': 5},
    lists={'Paid By': PAID_BY, 'Unit': ['piece', 'metre', 'box', 'kg', 'hour', 'set'],
           'Expense Type': ['Goods for the shop', 'Rent', 'Electricity', 'Staff', 'Transport', 'Tools', 'Other']},
    pools={'items': ['LED bulb 9 W', 'Switch board', 'Copper wire', 'Ceiling fan fitting', 'Extension cord', 'Service visit', 'Tube light', 'MCB'], 'costs': ['New stock', 'Shop rent', 'Current bill', 'Petrol', 'Drill bits'],
           'towns': ['Kukatpally', 'Main Road', 'Station Road', 'Gandhi Nagar']},
    tabs=[
        people('Customers', 'Your customers. Bills, payments and balance fill in by themselves.', '''
Customer | text
Phone | phone
Address | text ~ @towns
Billed | =money SUMIFS([Bills.Bill Total],[Bills.Customer],{Customer})
Paid | =money SUMIFS([Bills.Paid],[Bills.Customer],{Customer})
Balance | =money {Billed#}-{Paid#}
''' + ORDER, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        people('Items', 'What you sell or do, with your usual price.', '''
Item | text ~ @items
Unit | list Unit ~ piece
Price | rate ~ 60-900/10''', sample=8),
        log('Bills', 'One row for each bill. The total comes from the Bill Lines tab.', '''
Bill No | text ~ no B-101
Date | date
Customer | ref Customers
Discount | money ~ py:50 if k%5==0 else None
Items Total | =money SUMIFS([Bill Lines.Amount],[Bill Lines.Bill No],{Bill No})
Tax | =money ROUND(({Items Total#}-{Discount#})*SET(Tax percent, type your own or 0)/100,2)
Bill Total | =money {Items Total#}-{Discount#}+{Tax#}
Paid | =money SUMIFS([Payments.Amount],[Payments.Bill No],{Bill No})
Balance | =money ROUND({Bill Total#}-{Paid#},2)
Pay Before | =date {Date#}+SET(Days to pay a bill)
Reminder | =text IF({Balance#}<=0,W(Paid in full),IF({Pay Before#}<TODAY(),W(LATE),W(Open)))''', sample=24,
            colours=[('Reminder', 'AND(N({Balance})>0,N({Pay Before})<TODAY())', RED), ('Reminder', 'AND({Bill No}<>"",N({Balance})<=0)', GREEN)]),
        log('Bill Lines', 'The things on each bill, one row for each thing.', '''
Bill No | ref Bills ~ py:'B-%d'%(101+k//2)
Item | ref Items
Quantity | num ~ 1-6
Other Price | rate ~ none
Price | =rate IF({Other Price}="",LOOK({Item}|Items|Price),{Other Price#})
Amount | =money {Quantity#}*{Price#}
Line Key | =text {Bill No}&"-"&COUNTIF($A$2:$A{ROW},{Bill No})''', sample=48, undated=True),
        log('Payments', 'Every payment, with the bill it belongs to.', '''
Date | date
Bill No | ref Bills ~ py:'B-%d'%(101+k)
Amount | money ~ py:round((sum(l['Quantity']*next(i['Price'] for i in rows('Items') if i['Item']==l['Item']) for l in rows('Bill Lines') if l['Bill No']==row['Bill No'])-(50 if k%5==0 else 0))*1.05*(.5 if k==11 else 1),2)
Paid By | list Paid By ~ Cash, UPI, UPI
Notes | note''', sample=18),
        _expenses(sample=24),
        slip('Print Bill', 'Choose a bill number. The page is ready to print or to send as a photo.', 'Bills.Bill No', 'Bill',
             [('Date', 'date', 'Date'), ('Customer', 'text', 'Customer'), ('Items Total', 'rate', 'Items Total'), ('Discount', 'rate', 'Discount'), ('Tax', 'rate', 'Tax'),
              ('Bill Total', 'rate', 'Bill Total'), ('Paid', 'rate', 'Paid'), ('Balance', 'rate', 'Balance')], items=('Bill Lines', 'Line Key', ['Item', 'Quantity', 'Price', 'Amount'])),
        by_month('Your twelve months side by side.', ('Billed', 'money', 'MSUM([Bills.Bill Total]|[Bills.Date])'), ('Received', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Received}-{Expenses}'), ('Tax', 'money', 'MSUM([Bills.Tax]|[Bills.Date])'))],
    dashboard=dict(
        cards=[('Billed this month', 'money', 'MSUM([Bills.Bill Total]|[Bills.Date])'), ('Received this month', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'),
               ('Still to come', 'money', 'SUM([Customers.Balance])', 'amber'), ('Late bills', 'num', 'COUNTIF([Bills.Reminder],W(LATE))', 'red'),
               ('Bills this month', 'num', 'MCOUNT([Bills.Date])'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Who has to pay?', 'Customers', 'Sort', 'large', ['Customer', 'Phone', 'Billed', 'Paid', 'Balance']),
        months=['Billed', 'Received', 'Expenses', 'Left'], chart=['Billed', 'Received'], group=('Where the expenses go', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    steps=['Type your tax percent on the Settings tab, or leave it at 0. Ask your accountant which one is right for you.', 'Write customers and items once. Then add a row on Bills and its things on Bill Lines.',
           'Choose the bill number on Print Bill and print it or send a photo.'],
    help={'Other Price': 'Leave empty for the usual price of the item.', 'Line Key': 'Fills in by itself. The printed bill finds its lines with it.'})

TUITION = dict(
    key='tuition', title='Tuition Fees And Attendance Book', shop='Vidya Tuition Centre', accent='#7C3AED', first_month=6,
    who='For tuition teachers and coaching centres with up to 150 students.',
    lists={'Class': ['Class 5', 'Class 6', 'Class 7', 'Class 8', 'Class 9', 'Class 10', 'Inter 1', 'Inter 2', 'Degree', 'Other'],
           'Subject': ['Maths', 'Science', 'English', 'Hindi', 'Telugu', 'Social', 'Physics', 'Chemistry', 'Other'], 'Paid By': PAID_BY,
           'Reason': ['Not well', 'Family work', 'No message', 'Function', 'Exam at school', 'Other'], 'Yes or No': ['Yes', 'No'],
           'Expense Type': ['Rent', 'Electricity', 'Books and copies', 'Staff', 'Advertising', 'Other']},
    pools={'costs': ['Room rent', 'Current bill', 'Test papers', 'Board pens'], 'homework': ['Page 12, sums 1 to 8', 'Learn the words', 'Draw the picture', 'Read again'], 'topics': ['Fractions', 'Light', 'Tenses', 'Triangles', 'Acids and bases', 'Letter writing'],
           'parents': ['Mr Rao', 'Mrs Devi', 'Mr Khan', 'Mrs Joseph', 'Mr Singh', 'Mrs Naidu']},
    tabs=[
        people('Students', 'Every student once. What is due and what is paid fill in by themselves.', f'''
Student | text
Parent | text ~ @parents
Phone | phone
Class | list Class ~ Class 8, Class 9, Class 10
Joined On | date ~ py:start+dt.timedelta(days=3+(k%4)*31)
Left On | date ~ none
Monthly Fee | money ~ 600-1200/100
Due Till Today | =money IF({{Joined On#}}=0,0,{_due('Joined On', 'Left On')}*{{Monthly Fee#}})
Paid | =money SUMIFS([Fees.Amount],[Fees.Student],{{Student}},[Fees.Date],">="&START)
Balance | =money {{Due Till Today#}}-{{Paid#}}
Days Absent | =num COUNTIF([Absent.Student],{{Student}})
''' + ORDER, sample=14, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Fees', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Student | ref Students
For Month | month
Amount | money
Paid By | list Paid By
Month Number | =num MNUM({For Month})''', sample_rows=monthly_rows('Students', 'Student', 'Monthly Fee', 'Joined On')),
        months('Fees By Month', 'Who has paid which month. Red means: that month has begun and nothing was paid.', 'Students',
               'SUMIFS([Fees.Amount],[Fees.Student],{NAME},[Fees.Month Number],MONTH(MS))', red=True, since='Joined On', until='Left On'),
        log('Absent', 'Write only the students who did not come. That is quicker than ticking everybody.', '''
Date | date
Student | ref Students
Reason | list Reason
Parent Told | list Yes or No ~ Yes, Yes, No
Notes | note''', sample=22),
        log('Tests', 'Marks of every test, so parents can see the way.', '''
Date | date
Student | ref Students
Subject | list Subject ~ Maths, Science, English
Marks | num ~ 24-49
Out Of | num ~ 50-50
Percent | =pct IF({Out Of#}<=0,0,{Marks#}/{Out Of#})
Notes | note''', sample=30),
        log('Lessons', 'What you taught, and the homework.', '''
Date | date
Class | list Class ~ Class 8, Class 9, Class 10
Subject | list Subject ~ Maths, Science, English
Lesson | text ~ @topics
Homework | text ~ @homework''', sample=26),
        _expenses(sample=16),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Fees.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Student', 'text', 'Student'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Fees}-{Expenses}'), ('Absent', 'num', 'MCOUNT([Absent.Date])'), ('Lessons', 'num', 'MCOUNT([Lessons.Date])'))],
    dashboard=dict(
        cards=[('Fees this month', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Fees still to come', 'money', 'SUMIF([Students.Balance],">0")', 'amber'), ('Students', 'num', 'COUNTA([Students.Student])-COUNT([Students.Left On])'),
               ('Students who owe fees', 'num', 'COUNT([Students.Sort])', 'red'), ('Absent this month', 'num', 'MCOUNT([Absent.Date])'), ('Left this month', 'money', 'MSUM([Fees.Amount]|[Fees.Date])-MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Whose fees are still to come?', 'Students', 'Sort', 'large', ['Student', 'Phone', 'Class', 'Paid', 'Balance']),
        months=['Fees', 'Expenses', 'Left', 'Absent'], chart=['Fees', 'Expenses'], group=('Why students are absent', 'Absent', 'Reason', None, 'Date')),
    holidays=True,
    steps=['Write every student once, with the joining date and the monthly fee.', 'When a fee comes: one row on the Fees tab. The month table and the receipt fill in by themselves.',
           'After class write only who was absent.'], help={'Left On': 'Only when the student stops. Fees stop with that month.', 'Month Number': 'Fills in by itself. The month table needs it.'})

SCHOOL = dict(
    key='school', title='Small School Fee Register', shop='Little Stars School', accent='#0E7490', first_month=6,
    who='For small private schools and play schools with up to 300 children.',
    lists={'Fee Type': ['School fee', 'Bus fee', 'Books', 'Exam fee', 'Uniform', 'Other'], 'Paid By': PAID_BY, 'Status': ['Open', 'Called', 'Promised', 'Closed'],
           'Expense Type': ['Teachers', 'Rent', 'Electricity', 'Bus', 'Books and copies', 'Repair', 'Functions', 'Other']},
    pools={'classes': ['Nursery', 'LKG', 'UKG', 'Class 1', 'Class 2', 'Class 3', 'Class 4', 'Class 5'], 'costs': ['Teacher pay', 'Bus diesel', 'Chalk and copies', 'Water tank'],
           'fathers': ['Mr Rao', 'Mr Khan', 'Mr Joseph', 'Mr Singh', 'Mr Naidu', 'Mr Das'], 'talks': ['Will pay on Monday', 'Asked for two weeks', 'No answer', 'Pays half now']},
    tabs=[
        people('Classes', 'The yearly fee of every class. The totals fill in by themselves.', '''
Class | text ~ @classes
Yearly Fee | money ~ 9000-16000/1000
Children | =num COUNTIF([Children.Class],{Class})
Fee Total | =money SUMIFS([Children.Fee To Pay],[Children.Class],{Class})
Paid | =money SUMIFS([Children.Paid],[Children.Class],{Class})
Balance | =money {Fee Total#}-{Paid#}
Paid Percent | =pct IF({Fee Total#}<=0,0,{Paid#}/{Fee Total#})''', rows=20, sample=8),
        people('Terms', 'When each part of the fee has to be paid. Together the parts make 100 percent.', '''
Term | text ~ py:['Term 1','Term 2','Term 3'][k]
Pay Before | date ~ py:[dt.date(book.year,6,30),dt.date(book.year,10,15),dt.date(book.year+1,1,20)][k]
Part Percent | pct ~ py:[40,30,30][k]''', rows=15, sample=3),
        people('Children', 'Every child once. The fee comes from the class.', '''
Child | text
Class | ref Classes ~ py:pool['classes'][k%8]
Father Or Mother | text ~ @fathers
Phone | phone
Old Balance | money ~ py:1000 if k%9==4 else None
Bus Fee | money ~ py:3000 if k%3==0 else None
Discount | money ~ py:500 if k%7==2 else None
Fee To Pay | =money LOOK({Class}|Classes|Yearly Fee)+{Old Balance#}+{Bus Fee#}-{Discount#}
Paid | =money SUMIFS([Payments.Amount],[Payments.Child],{Child})
Balance | =money {Fee To Pay#}-{Paid#}
Due By Today | =money ROUND({Fee To Pay#}*MIN(100,SUMIFS([Terms.Part Percent],[Terms.Pay Before],"<="&TODAY()))/100,0)
Late | =money MAX(0,{Due By Today#}-{Paid#})
Sort | =num IF({Late#}<=0,"",{Late#}-{ROW}/10000000)''', rows=300, sample=18, colours=[('Late', 'N({Late})>0', RED), ('Balance', 'AND({Child}<>"",N({Balance})<=0)', GREEN)]),
        log('Payments', 'One row for each payment. The receipt uses the same number.', '''
Receipt No | num ~ no 1
Date | date
Child | ref Children ~ py:PEOPLE[k%18]
Fee Type | list Fee Type ~ School fee, School fee, Bus fee, Books
Amount | money ~ 2000-5000/500
Paid By | list Paid By ~ Cash, UPI, Bank
Notes | note''', sample=36),
        log('Calls', 'Whom you called about the fee, and what they said.', '''
Date | date
Child | ref Children
What They Said | text ~ @talks
Call Again On | date ~ +5-15
Status | list Status''', sample=14, colours=[('Call Again On', 'AND(N({Call Again On})>0,N({Call Again On})<=TODAY())', AMBER)]),
        _expenses(sample=26),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Payments.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Child', 'text', 'Child'), ('Fee Type', 'text', 'Fee Type'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Fees}-{Expenses}'), ('Receipts', 'num', 'MCOUNT([Payments.Date])'))],
    dashboard=dict(
        cards=[('Fees this month', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Late today', 'money', 'SUM([Children.Late])', 'red'), ('Children who are late', 'num', 'COUNT([Children.Sort])', 'red'),
               ('Fee of the whole year', 'money', 'SUM([Children.Fee To Pay])'), ('Paid', 'money', 'SUM([Children.Paid])'), ('Children', 'num', 'COUNTA([Children.Child])')],
        top=('Whose fee is late?', 'Children', 'Sort', 'large', ['Child', 'Class', 'Phone', 'Late', 'Balance']),
        months=['Fees', 'Expenses', 'Left', 'Receipts'], chart=['Fees', 'Expenses'], group=('Where the expenses go', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    holidays=True, example='Payments',
    steps=['Write the yearly fee of each class and the terms with their dates.', 'Write every child once. The fee comes from the class; add bus fee or discount.', 'Every payment is one row. The list of late fees changes by itself.'])

SOCIETY = dict(
    key='society', title='Housing Society Book', shop='Green Park Residents', accent='#15803D', first_month=4,
    who='For secretaries and treasurers of small apartment houses with up to 150 flats.',
    settings=[('Money in hand at the start of the year', 'money', None)], settings_shown={'Money in hand at the start of the year': 42000},
    lists={'Living There': ['Owner', 'Tenant', 'Empty'], 'Paid By': PAID_BY, 'Status': ['New', 'Work going on', 'Done'], 'Yes or No': ['Yes', 'No'],
           'Expense Type': ['Security', 'Cleaning', 'Lift', 'Water', 'Electricity', 'Repair', 'Garden', 'Festival', 'Other']},
    pools={'works': ['Watchman pay', 'Lift service', 'Water tanker', 'Common current bill', 'Stairs cleaning', 'Pump repair'], 'to': ['Watchman', 'Lift company', 'Tanker', 'Electricity office', 'Cleaner', 'Plumber'],
           'problems': ['Water leak in the parking', 'Lift stops at floor 2', 'Light on the stairs', 'Noise at night', 'Gate lock broken'], 'decide': ['Paint the front wall', 'New water pump', 'Festival in the hall', 'Second watchman']},
    tabs=[
        people('Flats', 'Every flat once. What is due and what is paid fill in by themselves.', '''
Flat | text ~ py:'%d%02d'%(1+k//4,1+k%4)
Owner | text ~ py:PEOPLE[k%20]
Phone | phone
Living There | list Living There ~ Owner, Owner, Tenant
Monthly Amount | money ~ 1500-1500
Old Balance | money ~ py:1500 if k%6==2 else None
Due Till Today | =money {Old Balance#}+MAX(0,MIN(12,(YEAR(TODAY())-YEAR(START))*12+MONTH(TODAY())-MONTH(START)+1))*{Monthly Amount#}
Paid | =money SUMIFS([Receipts.Amount],[Receipts.Flat],{Flat},[Receipts.Date],">="&START)
Balance | =money {Due Till Today#}-{Paid#}
''' + ORDER, sample=16, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Receipts', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Flat | ref Flats
For Month | month
Amount | money
Paid By | list Paid By
Owner | =text LOOKT({Flat}|Flats|Owner)
Month Number | =num MNUM({For Month})''', sample_rows=monthly_rows('Flats', 'Flat', 'Monthly Amount', None, ('UPI', 'UPI', 'Cash', 'Bank'))),
        months('Paid By Month', 'Which flat has paid which month. Red means: that month has begun and nothing was paid.', 'Flats',
               'SUMIFS([Receipts.Amount],[Receipts.Flat],{NAME},[Receipts.Month Number],MONTH(MS))', red=True),
        log('Expenses', 'Money that goes out: one row for each cost.', '''
Date | date
Expense Type | list Expense Type ~ py:['Security','Lift','Water','Electricity','Cleaning','Repair'][k%6]
Details | text ~ @works!
Paid To | text ~ @to!
Amount | money ~ 800-6000/100
Paid By | list Paid By ~ UPI, Bank
Bill Kept | list Yes or No ~ Yes, Yes, Yes, No''', sample=36),
        log('Complaints', 'What people told you, who does the work and how long it takes.', '''
Date | date
Flat | ref Flats
Problem | text ~ @problems
Given To | text ~ @to
Status | list Status ~ Done, Done, Work going on, New
Closed On | date ~ py:row['Date']+dt.timedelta(days=4) if row['Status']=='Done' else None
Days Open | =num IF({Closed On#}>0,{Closed On#},TODAY())-{Date#}''', sample=12, colours=[('Days Open', 'AND(N({Closed On})=0,N({Days Open})>7)', RED)]),
        log('Meeting Notes', 'What the meeting decided, who does it and by when.', '''
Date | date
Decision | text ~ @decide
Who Does It | text ~ py:PEOPLE[k%7]
By When | date ~ +20-60
Status | list Status ~ Done, Work going on
Notes | note''', sample=8),
        slip('Print Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Receipts.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Flat', 'text', 'Flat'), ('Owner', 'text', 'Owner'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Collected', 'money', 'MSUM([Receipts.Amount]|[Receipts.Date])'), ('Spent', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Collected}-{Spent}'), ('Complaints', 'num', 'MCOUNT([Complaints.Date])'))],
    dashboard=dict(
        cards=[('Collected this month', 'money', 'MSUM([Receipts.Amount]|[Receipts.Date])'), ('Spent this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
               ('Money in hand now', 'money', 'SET(Money in hand at the start of the year)+SUM([Receipts.Amount])-SUM([Expenses.Amount])'),
               ('Still to come', 'money', 'SUMIF([Flats.Balance],">0")', 'amber'), ('Flats that have to pay', 'num', 'COUNT([Flats.Sort])', 'red'),
               ('Open complaints', 'num', 'COUNTA([Complaints.Problem])-COUNT([Complaints.Closed On])', 'amber')],
        top=('Which flats have to pay?', 'Flats', 'Sort', 'large', ['Flat', 'Owner', 'Phone', 'Paid', 'Balance']),
        months=['Collected', 'Spent', 'Left', 'Complaints'], chart=['Collected', 'Spent'], group=('Where the money goes', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    example='Receipts',
    steps=['Write every flat once, with the monthly amount.', 'Every payment is one row on Receipts, every cost one row on Expenses.', 'Before a meeting print the Dashboard and the By Month tab.'],
    help={'Month Number': 'Fills in by itself. The month table needs it.'})

HOSTEL = dict(
    key='hostel', title='Hostel And Room Rent Book', shop='Sai Krupa Hostel', accent='#9D174D', first_month=4,
    who='For owners of hostels, PG houses and rented rooms with up to 150 people.',
    settings=[('Rate for one electricity unit', 'rate', None)], settings_shown={'Rate for one electricity unit': 8},
    lists={'Paid By': PAID_BY, 'Status': ['New', 'Work going on', 'Done'], 'Expense Type': ['Food', 'Cook and cleaner', 'Electricity', 'Water', 'Building rent', 'Repair', 'Internet', 'Other']},
    pools={'costs': ['Vegetables', 'Rice bag', 'Cook pay', 'Current bill', 'Plumber'], 'problems': ['Fan does not work', 'Tap leaks', 'New bulb', 'Door lock']},
    tabs=[
        people('Rooms', 'Every room once. Full and empty beds fill in by themselves.', '''
Room | text ~ py:'Room %d'%(101+k)
Beds | num ~ 2-4
Rent For One Bed | money ~ 4000-5500/500
Living There Now | =num COUNTIFS([Guests.Room],{Room},[Guests.Living Now],1)
Empty Beds | =num MAX(0,{Beds#}-{Living There Now#})''', sample=8, colours=[('Empty Beds', 'N({Empty Beds})>0', GREEN)]),
        people('Guests', 'Every person once. Rent, electricity and balance fill in by themselves.', f'''
Guest | text
Phone | phone
Room | ref Rooms ~ py:'Room %d'%(101+k%8)
Came On | date ~ py:start+dt.timedelta(days=2+(k%5)*31)
Left On | date ~ py:today-dt.timedelta(days=20) if k==5 else None
Monthly Rent | money ~ 4000-5500/500
Deposit | money ~ 5000-5000
Electricity | =money SUMIFS([Electricity.For Each Person],[Electricity.Room],{{Room}},[Electricity.Date],">="&{{Came On#}},[Electricity.Date],"<="&IF({{Left On#}}=0,TODAY(),{{Left On#}}))
Due Till Today | =money IF({{Came On#}}=0,0,{_due('Came On', 'Left On')}*{{Monthly Rent#}})+{{Electricity#}}
Paid | =money SUMIFS([Rent Received.Amount],[Rent Received.Guest],{{Guest}},[Rent Received.Date],">="&START)
Balance | =money {{Due Till Today#}}-{{Paid#}}
Living Now | =num IF(AND({{Left On#}}>0,{{Left On#}}<TODAY()),0,1)
''' + ORDER, sample=15, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Rent Received', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Guest | ref Guests
For Month | month
Amount | money
Paid By | list Paid By
Month Number | =num MNUM({For Month})''', sample_rows=monthly_rows('Guests', 'Guest', 'Monthly Rent', 'Came On')),
        months('Rent By Month', 'Who has paid which month. Red means: that month has begun and nothing was paid.', 'Guests',
               'SUMIFS([Rent Received.Amount],[Rent Received.Guest],{NAME},[Rent Received.Month Number],MONTH(MS))', red=True, since='Came On', until='Left On'),
        log('Electricity', 'Type the meter of a room. The amount for each person fills in by itself.', '''
Date | date
Room | ref Rooms ~ py:'Room %d'%(101+k%8)
Old Reading | num ~ py:1000+(k//8)*70+k%8*5
New Reading | num ~ py:row['Old Reading']+45+rng.randrange(30)
Units | =num MAX(0,{New Reading#}-{Old Reading#})
Amount | =money {Units#}*SET(Rate for one electricity unit)
People | num ~ 1-3
For Each Person | =money IF({People#}<=0,0,ROUND({Amount#}/{People#},0))''', sample=40),
        log('Repairs', 'What is broken, who does the work and what it costs.', '''
Date | date
Room | ref Rooms
Problem | text ~ @problems
Status | list Status ~ Done, Done, New
Cost | money ~ 100-900/50
Notes | note''', sample=10),
        _expenses(sample=40),
        slip('Rent Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Rent Received.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Guest', 'text', 'Guest'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Rent', 'money', 'MSUM([Rent Received.Amount]|[Rent Received.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])+MSUM([Repairs.Cost]|[Repairs.Date])'), ('Left', 'money', '{Rent}-{Expenses}'), ('Electricity Units', 'num', 'MSUM([Electricity.Units]|[Electricity.Date])'))],
    dashboard=dict(
        cards=[('Rent this month', 'money', 'MSUM([Rent Received.Amount]|[Rent Received.Date])'), ('Still to come', 'money', 'SUMIF([Guests.Balance],">0")', 'amber'), ('Empty beds', 'num', 'SUM([Rooms.Empty Beds])'),
               ('People living here', 'num', 'SUM([Guests.Living Now])'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])+MSUM([Repairs.Cost]|[Repairs.Date])'), ('Deposits with you', 'money', 'SUMIFS([Guests.Deposit],[Guests.Living Now],1)')],
        top=('Who has to pay rent?', 'Guests', 'Sort', 'large', ['Guest', 'Phone', 'Room', 'Paid', 'Balance']),
        months=['Rent', 'Expenses', 'Left', 'Electricity Units'], chart=['Rent', 'Expenses'], group=('Where the expenses go', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    steps=['Write every room once, then every person with room, coming date and rent.', 'Type the electricity rate on the Settings tab. Then the meter readings share the cost by themselves.', 'Every rent payment is one row. The receipt and the month table fill in by themselves.'],
    help={'Left On': 'Only when the person leaves. Rent stops with that month.', 'Month Number': 'Fills in by itself. The month table needs it.', 'People': 'How many people share this meter.'})

TAILOR = dict(
    key='tailor', title='Tailor Order And Measurement Book', shop='Lakshmi Ladies Tailor', accent='#BE185D', first_month=4,
    who='For tailors and boutiques who promise a delivery day and must not forget it.',
    lists={'Garment': ['Blouse', 'Lehenga', 'Salwar set', 'Kurta', 'Shirt', 'Pant', 'Frock', 'Uniform', 'Saree fall', 'Alteration'], 'Status': ['New', 'Cutting', 'Stitching', 'Trial', 'Ready', 'Delivered'], 'Paid By': PAID_BY,
           'Expense Type': ['Thread and lining', 'Helper', 'Rent', 'Electricity', 'Machine repair', 'Other']},
    pools={'costs': ['Lining cloth', 'Thread box', 'Helper pay', 'Machine oil'], 'work': ['Boat neck', 'Hand work border', 'Simple', 'Padded', 'Deep back', 'Piping']},
    tabs=[
        people('Customers', 'Your customers. Orders and balance fill in by themselves.', '''
Customer | text ~ py:[p for p in PEOPLE if p.split()[0] in ('Lakshmi','Sunita','Mary','Padma','Farida','Kavita','Deepa','Sita','Nandini','Bhavani','Meena')][k%11]
Phone | phone
Orders | =num COUNTIF([Orders.Customer],{Customer})
Balance | =money SUMIFS([Orders.Balance],[Orders.Customer],{Customer})
Notes | note ~ py:['Likes loose fitting','','Calls before coming'][k%3] or None''', sample=11, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Measurements', 'One row for each measuring. Old rows stay, so you see what has changed.', '''
Date | date
Customer | ref Customers ~ each
Garment | list Garment ~ Blouse, Salwar set, Kurta
Chest | num ~ 32-42
Waist | num ~ 26-38
Hip | num ~ 34-44
Shoulder | num ~ 13-16
Sleeve | num ~ 6-18
Length | num ~ 14-42
Front Neck | num ~ 6-9
Back Neck | num ~ 6-11
Notes | note''', sample=22),
        log('Orders', 'One row for each order. The list on the Dashboard follows the delivery date.', '''
Order No | num ~ no 201
Order Date | date ~ py:today-dt.timedelta(days=int((53-k)**1.32))
Customer | ref Customers
Garment | list Garment ~ Blouse, Blouse, Salwar set, Lehenga, Kurta
Work | text ~ @work
Delivery Date | date ~ +7-16
Price | money ~ 350-2400/50
Advance | money ~ py:round(row['Price']*.4,-1)
Paid Later | =money SUMIFS([Payments.Amount],[Payments.Order No],{Order No})
Balance | =money {Price#}-{Advance#}-{Paid Later#}
Status | list Status ~ py:'Delivered' if row['Delivery Date']<today-dt.timedelta(days=2) else ['Stitching','Cutting','Ready','Trial','New'][k%5]
Days Left | =num IF(OR({Delivery Date#}=0,IS({Status}|Delivered)),"",{Delivery Date#}-TODAY())
Sort | =num IF(OR({Delivery Date#}=0,IS({Status}|Delivered)),"",{Delivery Date#}+{ROW}/10000)''', sample=54,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=1)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=4)', AMBER)]),
        log('Payments', 'Money that comes after the advance.', '''
Date | date
Order No | ref Orders ~ py:201+k
Amount | money ~ py:(lambda r: r['Price']-r['Advance'])(rows('Orders')[k])
Paid By | list Paid By ~ Cash, UPI
Notes | note''', sample=44),
        _expenses(sample=24),
        slip('Order Slip', 'Choose an order number. Give the page to the customer or send a photo of it.', 'Orders.Order No', 'Order',
             [('Order Date', 'date', 'Order Date'), ('Customer', 'text', 'Customer'), ('Garment', 'text', 'Garment'), ('Work', 'text', 'Work'), ('Delivery Date', 'date', 'Delivery Date'),
              ('Price', 'rate', 'Price'), ('Advance', 'rate', 'Advance'), ('Paid Later', 'rate', 'Paid Later'), ('Balance', 'rate', 'Balance')], foot='Please bring this slip when you collect your clothes.', pick=48),
        by_month('Your twelve months side by side.', ('Orders', 'num', 'MCOUNT([Orders.Order Date])'), ('Received', 'money', 'MSUM([Orders.Advance]|[Orders.Order Date])+MSUM([Payments.Amount]|[Payments.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Received}-{Expenses}'))],
    dashboard=dict(
        cards=[('Open orders', 'num', 'COUNT([Orders.Sort])'), ('Late orders', 'num', 'COUNTIF([Orders.Days Left],"<0")', 'red'), ('To deliver in 3 days', 'num', 'COUNTIFS([Orders.Days Left],">=0",[Orders.Days Left],"<=3")', 'amber'),
               ('Received this month', 'money', 'MSUM([Orders.Advance]|[Orders.Order Date])+MSUM([Payments.Amount]|[Payments.Date])'), ('Still to come', 'money', 'SUM([Orders.Balance])', 'amber'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('What has to be ready next?', 'Orders', 'Sort', 'small', ['Order No', 'Customer', 'Garment', 'Delivery Date', 'Status', 'Balance']),
        months=['Received', 'Expenses', 'Left', 'Orders'], chart=['Received', 'Expenses'], group=('What people order most', 'Orders', 'Garment', None, 'Order Date')),
    example='Orders',
    steps=['Write the customer once and add the measurements in inches or centimetres, always the same.', 'Every order is one row with its delivery date and the advance.', 'Every morning look at the Dashboard: the next deliveries stand at the top.'],
    help={'Advance': 'The money you got with the order.', 'Notes': 'Anything you want to remember.'})

TIFFIN = dict(
    key='tiffin', title='Tiffin And Catering Order Book', shop='Amma Tiffins', accent='#C2410C', first_month=4,
    who='For home cooks and small kitchens with monthly tiffin customers and party orders.',
    settings=[('Closed every Sunday: 1 = yes, 0 = no', 'num', 1)],
    lists={'Meal': ['Lunch', 'Dinner', 'Lunch and dinner', 'Breakfast'], 'Change': ['Skip', 'Extra'], 'Paid By': PAID_BY, 'Status': ['Asked', 'Confirmed', 'Delivered', 'Cancelled'],
           'Expense Type': ['Vegetables', 'Rice and dal', 'Oil and masala', 'Gas', 'Boxes', 'Delivery', 'Helper', 'Other']},
    pools={'areas': ['Ameerpet', 'Station Road', 'Bank Colony', 'Tech Park'], 'costs': ['Vegetables', 'Rice bag', 'Gas cylinder', 'Boxes', 'Delivery boy'], 'menu': ['Veg meals', 'Biryani and raita', 'Pulihora and curd rice', 'Snacks and tea'],
           'why': ['Festival', 'Family function', 'No gas']},
    tabs=[
        people('Customers', 'Monthly customers. Meals, amount and balance fill in by themselves.', '''
Customer | text
Phone | phone
Area | text ~ @areas
Meal | list Meal ~ Lunch, Lunch, Dinner, Lunch and dinner
Meals In A Day | num ~ py:2 if row['Meal']=='Lunch and dinner' else 1
Rate For One Meal | rate ~ 70-90/10
Start Date | date ~ py:today-dt.timedelta(days=26+k%4*7)
Last Date | date ~ none
Old Balance | money ~ none
Days | =num IF(OR({Start Date#}=0,MIN(TODAY(),IF({Last Date#}=0,TODAY(),{Last Date#}))<{Start Date#}),0,MIN(TODAY(),IF({Last Date#}=0,TODAY(),{Last Date#}))-{Start Date#}+1-COUNTIFS([Closed Days.Date],">="&{Start Date#},[Closed Days.Date],"<="&MIN(TODAY(),IF({Last Date#}=0,TODAY(),{Last Date#})))-IF(SET(Closed every Sunday: 1 = yes, 0 = no)=1,INT((MIN(TODAY(),IF({Last Date#}=0,TODAY(),{Last Date#}))-1)/7)-INT(({Start Date#}-2)/7),0))
Meals | =num MAX(0,{Days#}*{Meals In A Day#}+SUMIFS([Skip And Extra.Number],[Skip And Extra.Customer],{Customer}))
Amount | =money {Meals#}*{Rate For One Meal#}
Paid | =money SUMIFS([Payments.Amount],[Payments.Customer],{Customer})
Balance | =money {Old Balance#}+{Amount#}-{Paid#}
''' + ORDER, sample=14, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Skip And Extra', 'Write only the changes: a customer skips a meal or wants one more.', '''
Date | date ~ py:today-dt.timedelta(days=24-k)
Customer | ref Customers
Change | list Change ~ Skip, Skip, Extra
Meals | num ~ 1-2
Number | =num IF(IS({Change}|Skip),-{Meals#},{Meals#})
Notes | note''', sample=20),
        log('Closed Days', 'Days when the kitchen is closed for everybody. Do not write the Sundays when Settings says 1.', '''
Date | date ~ py:today-dt.timedelta(days=[20,9][k])
Reason | text ~ @why!
Notes | note''', sample=2),
        log('Payments', 'One row for each payment of a monthly customer.', '''
Date | date ~ py:today-dt.timedelta(days=20-k)
Customer | ref Customers ~ py:PEOPLE[k]
Amount | money ~ 1000-1800/100
Paid By | list Paid By ~ UPI, UPI, Cash
Notes | note''', sample=11),
        log('Party Orders', 'Orders for functions, with plates, advance and delivery day.', '''
Order No | num ~ no 11
Event Date | date ~ py:today+dt.timedelta(days=(k-14)*4+k%3)
Name | text
Phone | phone
Menu | text ~ @menu
Plates | num ~ 30-150/10
Rate For One Plate | rate ~ 90-180/10
Total | =money {Plates#}*{Rate For One Plate#}
Advance | money ~ 1000-4000/500
Paid Later | money ~ py:row['Plates']*row['Rate For One Plate']-row['Advance'] if row['Event Date']<today else None
Balance | =money IF(IS({Status}|Cancelled),0,{Total#}-{Advance#}-{Paid Later#})
Status | list Status ~ py:'Delivered' if row['Event Date']<today else 'Confirmed'
Days Left | =num IF(OR({Event Date#}=0,IS({Status}|Delivered),IS({Status}|Cancelled)),"",{Event Date#}-TODAY())''', sample=20,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=2)', RED)]),
        _expenses(sample=50),
        slip('Order Slip', 'Choose an order number. Send the page to the customer as a photo.', 'Party Orders.Order No', 'Order',
             [('Event Date', 'date', 'Event Date'), ('Name', 'text', 'Name'), ('Menu', 'text', 'Menu'), ('Plates', 'num', 'Plates'), ('Rate For One Plate', 'rate', 'Rate For One Plate'), ('Total', 'rate', 'Total'),
              ('Advance', 'rate', 'Advance'), ('Balance', 'rate', 'Balance')], pick=16),
        by_month('Your twelve months side by side.', ('Tiffin', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Party Orders', 'money', 'MSUM([Party Orders.Advance]|[Party Orders.Event Date])+MSUM([Party Orders.Paid Later]|[Party Orders.Event Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Tiffin}+{Party Orders}-{Expenses}'))],
    dashboard=dict(
        cards=[('Meals today without changes', 'num', 'SUMIFS([Customers.Meals In A Day],[Customers.Start Date],"<="&TODAY())-SUMIFS([Customers.Meals In A Day],[Customers.Last Date],"<"&TODAY())'), ('Tiffin money still to come', 'money', 'SUMIF([Customers.Balance],">0")', 'amber'),
               ('Party orders in 7 days', 'num', 'COUNTIFS([Party Orders.Days Left],">=0",[Party Orders.Days Left],"<=7")', 'amber'), ('Received this month', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'),
               ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Party money still to come', 'money', 'SUM([Party Orders.Balance])', 'amber')],
        top=('Who has to pay?', 'Customers', 'Sort', 'large', ['Customer', 'Phone', 'Meals', 'Paid', 'Balance']),
        months=['Tiffin', 'Party Orders', 'Expenses', 'Left'], chart=['Tiffin', 'Expenses'], group=('Where the expenses go', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    example='Party Orders',
    steps=['Write every monthly customer once: start date, meals in a day, rate.', 'Write only changes: a skipped meal, an extra meal, a closed day.', 'Party orders have their own tab with plates, advance and days left.'],
    help={'Number': 'Fills in by itself: a skip counts down, an extra counts up.', 'Days': 'Days since the start, without closed days.'})

FIRST_EIGHT = [KIRANA, BILLS, TUITION, SCHOOL, SOCIETY, HOSTEL, TAILOR, TIFFIN]


def all_books():
    import india_books_two
    return FIRST_EIGHT + india_books_two.SECOND_EIGHT + getattr(india_books_two, 'MORE', [])


def spec_of(key):
    return next(b for b in all_books() if b['key'] == key)


def book(key, today=None, free=False):
    return Book(spec_of(key), today, free)
