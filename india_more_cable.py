"""Cable and internet collection: homes by street, monthly amount, boxes, complaints. No company names."""
import datetime as dt

from india_books import AMBER, ORDER, PAID_BY, RED, _due, _expenses, monthly_rows
from india_kit import by_month, log, months, people, slip
from india_packs import SHOPS

BOOK = dict(
    key='cable', title='Cable And Internet Collection Book', shop='Sai Cable And Net', accent='#0369A1', first_month=4,
    who='For cable and internet people who go from house to house to collect every month.',
    lists={'Service Type': ['Cable', 'Internet', 'Cable and internet'], 'Paid By': PAID_BY, 'Problem': ['No picture', 'No internet', 'Slow internet', 'Wire cut', 'Box broken', 'Remote', 'Other'],
           'Expense Type': ['Paid to the company', 'Wire and boxes', 'Electricity', 'Helper', 'Petrol', 'Repair', 'Other']},
    pools={'streets': ['Temple Street', 'Station Road', 'Gandhi Nagar', 'Lake Road'], 'helpers': ['Ravi', 'Imran'],
           'fits': {'Paid to the company': 'Company bill', 'Wire and boxes': ['Wire roll', 'Two boxes'], 'Repair': 'Pole repair'}},
    tabs=[
        people('Homes', 'Every home once, with street and monthly amount. Balance fills in by itself.', f'''
Customer | text
Phone | phone
Street | text ~ @streets
House No | text ~ py:'%d-%d' % (1+k%4,12+k*7)
Service Type | list Service Type ~ Cable, Internet, Cable and internet
Box No | text ~ py:'BX'+str(7001+k*13)
Joined On | date ~ py:start+dt.timedelta(days=1+(k%5)*30)
Left On | date ~ none
Monthly Amount | money ~ py:{{'Cable':250,'Internet':500,'Cable and internet':700}}[row['Service Type']]
Old Balance | money ~ none
Due Till Today | =money {{Old Balance#}}+IF({{Joined On#}}=0,0,{_due('Joined On', 'Left On')}*{{Monthly Amount#}})
Paid | =money SUMIFS([Collection.Amount],[Collection.Customer],{{Customer}},[Collection.Date],">="&START)
Balance | =money {{Due Till Today#}}-{{Paid#}}
Complaints | =num COUNTIF([Complaints.Customer],{{Customer}})
''' + ORDER, sample=16, rows=300, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Collection', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Customer | ref Homes
For Month | month
Amount | money
Paid By | list Paid By
Collected By | text
Month Number | =num MNUM({For Month})''', sample_rows=lambda book, rng: [{**r, 'Collected By': book.pools['helpers'][r['Receipt No'] % 2]} for r in monthly_rows('Homes', 'Customer', 'Monthly Amount', 'Joined On')(book, rng)], rows=3000),
        months('Paid By Month', 'Who has paid which month. Red means: that month has begun and nothing was paid.', 'Homes',
               'SUMIFS([Collection.Amount],[Collection.Customer],{NAME},[Collection.Month Number],MONTH(MS))', red=True, since='Joined On', until='Left On', rows=300),
        people('Streets', 'Every street once. You see where money is still open before you start walking.', '''
Street | text ~ @streets
Homes There | =num COUNTIFS([Homes.Street],{Street},[Homes.Left On],"")
Still To Come | =money SUMIFS([Homes.Balance],[Homes.Street],{Street},[Homes.Balance],">0")
Day To Collect | text ~ py:['Monday','Tuesday','Wednesday','Saturday'][k]''', sample=4, rows=60, colours=[('Still To Come', 'N({Still To Come})>0', AMBER)]),
        log('Complaints', 'What does not work, who goes there, and when it was done.', '''
Date | date ~ py:today-dt.timedelta(days=int((21-k)**1.75))
Customer | ref Homes
Phone | =text LOOKT({Customer}|Homes|Phone)
Problem | list Problem ~ No picture, No internet, Slow internet, Wire cut, Remote
Given To | text ~ @helpers
Closed On | date ~ py:row['Date']+dt.timedelta(days=1+k%3) if k<18 else None
Days Open | =num IF({Closed On#}>0,{Closed On#},TODAY())-{Date#}
Open | =num IF({Closed On#}>0,0,1)
Sort | =num IF({Closed On#}>0,"",{Date#}+{ROW}/10000)
Notes | note''', sample=22, rows=1500, colours=[('Open', 'N({Open})>0', RED)]),
        log('Boxes', 'Boxes and routers: which one went to whom, and which came back.', '''
Date | date
Box No | text ~ py:'BX'+str(7001+k*13)
Customer | ref Homes ~ each
Deposit | money ~ 500-1000/500
Came Back On | date ~ none
Notes | note''', sample=16, rows=700),
        _expenses(sample=18),
        slip('Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Collection.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Customer', 'text', 'Customer'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By'), ('Collected By', 'text', 'Collected By')]),
        by_month('Your twelve months side by side.', ('Collected', 'money', 'MSUM([Collection.Amount]|[Collection.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Collected}-{Expenses}'),
                 ('Complaints', 'num', 'MCOUNT([Complaints.Date])'))],
    dashboard=dict(
        cards=[('Collected this month', 'money', 'MSUM([Collection.Amount]|[Collection.Date])'), ('Still to come', 'money', 'SUMIF([Homes.Balance],">0")', 'amber'), ('Homes that have to pay', 'num', 'COUNT([Homes.Sort])', 'red'),
               ('Homes', 'num', 'COUNTA([Homes.Customer])-COUNT([Homes.Left On])'), ('Open complaints', 'num', 'SUM([Complaints.Open])', 'red'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Who has to pay?', 'Homes', 'Sort', 'large', ['Customer', 'Street', 'House No', 'Phone', 'Balance']),
        months=['Collected', 'Expenses', 'Left', 'Complaints'], chart=['Collected', 'Expenses'], group=('What does not work most often', 'Complaints', 'Problem', None, 'Date')),
    example='Collection',
    steps=['Write every home once, with street, house number and monthly amount.', 'When somebody pays: one row on Collection. The month table and the receipt fill in by themselves.',
           'Before you walk, open the Streets tab: it shows where money is still open.'],
    help={'Left On': 'Only when the customer stops. The amount stops with that month.', 'Month Number': 'Fills in by itself. The month table needs it.', 'Deposit': 'Money you give back when the box comes back.'})

PACK = (SHOPS, 'Cable And Internet Operator', 'Monthly Payment Collection', 'cable and internet operators who collect from up to 250 homes every month',
        'The collection card stays in the house, the notebook with the helper, and in the office nobody can say which street has not paid.',
        ['Homes', 'Collection', 'Streets', 'Complaints', 'Boxes'], ['cable collection', 'internet bill list', 'cable operator', 'monthly collection', 'wifi customers'],
        ('cable', 'internet', 'collection', 'homes'))
