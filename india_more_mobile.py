"""A mobile repair shop: jobs with a promised day, parts, money. No brand names, and never a PIN or password of a customer."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS

CLOSED = 'OR(IS({Status}|Ready),IS({Status}|Given back),IS({Status}|Not repaired),{Promised On#}=0)'


def _paid(book, rng):
    """Whoever has the phone back has paid the rest; two still owe a part."""
    out = []
    for k, job in enumerate(samples(book, book.tab('Repairs'))):
        rest = job['Price'] - (job['Advance'] or 0)
        if job['Status'] == 'Given back' and rest > 0:
            out.append({'Date': min(book.today, job['Promised On'] + dt.timedelta(days=k % 3)), 'Job No': job['Job No'], 'Amount': rest - (200 if k in (120, 141) else 0), 'Paid By': ['Cash', 'UPI'][k % 2]})
    return sorted(out, key=lambda r: r['Date'])


def _used(book, rng):
    fits = {'Screen broken': 'Screen 6 inch', 'Battery': 'Battery 4000', 'Charging': 'Charging port', 'Speaker or mic': 'Speaker', 'Water inside': 'Glue and tape'}
    return [{'Date': job['Date'], 'Job No': job['Job No'], 'Part': fits[job['Problem']], 'Quantity': 1} for job in samples(book, book.tab('Repairs')) if job['Status'] == 'Given back' and job['Problem'] in fits]


BOOK = dict(
    key='mobile', title='Mobile Repair Job Book', shop='Star Mobile Care', accent='#4338CA', first_month=4,
    who='For mobile repair shops that promise a day and stick a paper on every phone.',
    lists={'Problem': ['Screen broken', 'Battery', 'Charging', 'Speaker or mic', 'Water inside', 'Camera', 'Software', 'Other'], 'Status': ['New', 'Waiting for a part', 'Work going on', 'Ready', 'Given back', 'Not repaired'],
           'Paid By': PAID_BY, 'Expense Type': ['Rent', 'Electricity', 'Staff', 'Tools', 'Internet', 'Tea and small costs', 'Other']},
    pools={'models': ['Phone, 6 inch, black', 'Phone, 5 inch, blue', 'Keypad phone', 'Tablet, 10 inch', 'Phone, 6 inch, white'], 'parts': ['Screen 6 inch', 'Screen 5 inch', 'Battery 4000', 'Charging port', 'Speaker', 'Back camera', 'Screen glass', 'Glue and tape'],
           'suppliers': ['City Mobile Parts', 'Sai Agencies']},
    tabs=[
        log('Repairs', 'One row for each phone that comes in. The Dashboard follows the promised day.', f'''
Job No | num ~ no 301
Date | date ~ py:today-dt.timedelta(days=int((149-k)**1.115))
Customer | text ~ py:PEOPLE[(k*5)%len(PEOPLE)]
Phone | phone
Model | text ~ @models
Problem | list Problem ~ Screen broken, Screen broken, Battery, Charging, Speaker or mic, Software, Water inside
Promised On | date ~ +1-6
Price | money ~ py:{{'Screen broken':1800,'Battery':900,'Charging':450,'Speaker or mic':500,'Software':300,'Water inside':700}}[row['Problem']]+rng.randrange(0,300,50)
Advance | money ~ py:200 if row['Price']>800 else None
Paid Later | =money SUMIFS([Payments.Amount],[Payments.Job No],{{Job No}})
Balance | =money {{Price#}}-{{Advance#}}-{{Paid Later#}}
Status | list Status ~ py:{{137:'Ready',142:'Ready',144:'Waiting for a part'}}.get(k,'Given back') if row['Promised On']<today-dt.timedelta(days=1) or k==144 else ['Work going on','Waiting for a part','Ready','New'][k%4]
Days Left | =num IF({CLOSED},"",{{Promised On#}}-TODAY())
Waiting Here | =num IF(IS({{Status}}|Ready),1,0)
Parts Cost | =money SUMIFS([Parts Used.Cost],[Parts Used.Job No],{{Job No}})
Sort | =num IF({CLOSED},"",{{Promised On#}}+{{ROW}}/10000)
Notes | note ~ py:'Small crack on the back' if k%9==5 else None''', sample=150, rows=1500, example=True,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=1)', AMBER), ('Waiting Here', 'N({Waiting Here})>0', AMBER)]),
        log('Payments', 'Money that comes after the advance.', '''
Date | date
Job No | ref Repairs
Amount | money
Paid By | list Paid By
Notes | note''', sample_rows=_paid, rows=1500),
        people('Parts', 'Every part once. Count it, type the number and the day. The tab says what to buy.', '''
Part | text ~ @parts
Counted | num ~ 4-14
Counted On | date ~ py:today-dt.timedelta(days=40+k%5)
Bought After | =num SUMIFS([Purchases.Quantity],[Purchases.Part],{Part},[Purchases.Date],">"&{Counted On#})
Used After | =num SUMIFS([Parts Used.Quantity],[Parts Used.Part],{Part},[Parts Used.Date],">"&{Counted On#})
In Hand | =num {Counted#}+{Bought After#}-{Used After#}
Buy Again At | num ~ 3-5
Buying Rate | rate ~ py:[950,780,420,120,90,350,60,40][k]
To Buy | =text IF(AND({Buy Again At}<>"",{In Hand#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=8, rows=300, colours=[('To Buy', '{To Buy}<>""', RED)]),
        log('Parts Used', 'Which part went into which phone.', '''
Date | date
Job No | ref Repairs
Part | ref Parts
Quantity | num
Cost | =money {Quantity#}*LOOK({Part}|Parts|Buying Rate)''', sample_rows=_used, rows=1500),
        log('Purchases', 'Parts that come in, and what you still have to pay for them.', '''
Date | date
Supplier | text ~ @suppliers
Part | ref Parts ~ each
Quantity | num ~ 3-8
Rate | rate ~ py:[950,780,420,120,90,350,60,40][k%8]
Amount | =money {Quantity#}*{Rate#}
Paid Now | money ~ py:row['Quantity']*row['Rate']*(.5 if k==15 else 1)
Balance | =money {Amount#}-{Paid Now#}
Notes | note''', sample=17, rows=500, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        _expenses(sample=15),
        slip('Job Slip', 'Choose a job number. Print the page or send a photo of it to the customer.', 'Repairs.Job No', 'Job',
             [('Date', 'date', 'Date'), ('Customer', 'text', 'Customer'), ('Model', 'text', 'Model'), ('Problem', 'text', 'Problem'), ('Promised On', 'date', 'Promised On'), ('Price', 'rate', 'Price'), ('Advance', 'rate', 'Advance'),
              ('Paid Later', 'rate', 'Paid Later'), ('Balance', 'rate', 'Balance')], foot='Please bring this slip when you fetch your phone.', pick=146),
        by_month('Your twelve months side by side.', ('Repairs', 'num', 'MCOUNT([Repairs.Date])'), ('Received', 'money', 'MSUM([Repairs.Advance]|[Repairs.Date])+MSUM([Payments.Amount]|[Payments.Date])'),
                 ('Purchases', 'money', 'MSUM([Purchases.Amount]|[Purchases.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Received}-{Purchases}-{Expenses}'))],
    dashboard=dict(
        cards=[('Phones to repair', 'num', 'COUNT([Repairs.Sort])'), ('Promised day is over', 'num', 'COUNTIF([Repairs.Days Left],"<0")', 'red'), ('Ready, not fetched yet', 'num', 'SUM([Repairs.Waiting Here])', 'amber'),
               ('Received this month', 'money', 'MSUM([Repairs.Advance]|[Repairs.Date])+MSUM([Payments.Amount]|[Payments.Date])'), ('Still to come', 'money', 'SUM([Repairs.Balance])', 'amber'), ('Parts to buy now', 'num', 'COUNTIF([Parts.To Buy],W(BUY))', 'red')],
        top=('What has to be ready next?', 'Repairs', 'Sort', 'small', ['Job No', 'Customer', 'Model', 'Problem', 'Promised On', 'Status']),
        months=['Received', 'Purchases', 'Expenses', 'Left'], chart=['Received', 'Purchases'], group=('What breaks most', 'Repairs', 'Problem', None, 'Date')),
    example='Repairs',
    steps=['Every phone that comes in is one row with a job number. Stick the number on the phone.', 'Choose the status when something changes: waiting for a part, ready, given back.',
           'Every morning look at the Dashboard: the next promised day stands at the top.'],
    help={'Notes': 'Scratches, and what came with the phone. Never write a PIN or password here.', 'Advance': 'The money you got with the order.', 'Model': 'Size and colour, so you find the phone again.'})

PACK = (SHOPS, 'Mobile Repair Shop', 'Job And Parts', 'mobile repair shop owners who promise a day and write jobs on paper slips',
        'Ten phones lie in the drawer, two are waiting for a part, and nobody remembers which one was promised for today.',
        ['Repairs', 'Payments', 'Parts', 'Parts Used', 'Purchases'], ['mobile repair', 'repair job sheet', 'phone repair shop', 'spare parts stock', 'repair tracker'],
        ('mobile', 'phone', 'repairs', 'spare'))
