"""A flower shop: garland orders with a day and an hour, homes that get flowers every day, the morning market."""
import datetime as dt

from india_books import AMBER, ORDER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS

def _paid(book, rng):
    """Daily homes pay on the third of each month for the days before; one of them is late."""
    out = []
    for k, home in enumerate(samples(book, book.tab('Daily Homes'))):
        day = home['Start On']
        while True:
            after = dt.date(day.year + day.month // 12, day.month % 12 + 1, 3)
            if after > book.today or (k == 6 and after.month > 10):
                break
            out.append({'Date': after, 'Customer': home['Customer'], 'Amount': (after - day).days * home['Rate For A Day'], 'Paid By': ['UPI', 'Cash'][k % 2]})
            day = after
    return sorted(out, key=lambda r: r['Date'])


BOOK = dict(
    key='flower', title='Flower Shop Order Book', shop='Malli Flower Shop', accent='#A21CAF', first_month=4,
    who='For flower sellers with garland orders, daily homes and a counter.',
    lists={'Occasion': ['Wedding', 'Temple', 'Birthday', 'House function', 'Office', 'Last rites', 'Other'], 'Status': ['New', 'Ready', 'Delivered', 'Cancelled'], 'Paid By': PAID_BY,
           'Unit': ['kg', 'bunch', 'piece', 'string'], 'Expense Type': ['Place rent', 'Thread and leaves', 'Helper', 'Delivery', 'Ice and water', 'Other']},
    pools={'items': [('Jasmine', 'kg', 420), ('Marigold', 'kg', 60), ('Rose', 'bunch', 110), ('Tuberose', 'kg', 140), ('Chrysanthemum', 'kg', 90), ('Green leaves', 'bunch', 15)],
           'markets': ['Flower market', 'Farmers market'], 'wanted': [('2 wedding garlands', 'Wedding', 2400), ('Door flowers, 2 doors', 'House function', 900), ('Temple garland, 6 feet', 'Temple', 650), ('Rose bunch', 'Birthday', 350), ('Stage flowers', 'Wedding', 5500)],
           'homes': ['Lakshmi Devi', 'Ganesh Temple', 'Sunita Sharma', 'Annapurna Tiffins', 'Mary Joseph', 'Padma Reddy', 'Ravi Kumar', 'Sai Agencies'],
           'fits': {'Place rent': 'Place for the month', 'Thread and leaves': 'Thread, 6 rolls', 'Ice and water': 'Ice'}},
    tabs=[
        log('Day Book', 'Every evening one row: cash and UPI of the counter.', '''
Date | date ~ py:today-dt.timedelta(days=int((69-k)*3.8))
Cash Sales | money ~ 900-2100/10
UPI Sales | money ~ 500-1600/10
Total Sales | =money {Cash Sales#}+{UPI Sales#}
Notes | note ~ py:'Festival day' if k in (39,53) else None''', sample=70, rows=400),
        log('Orders', 'One row for each order, with the day and the hour. The advance is written here.', '''
Order No | num ~ no 1
Ordered On | date ~ py:today-dt.timedelta(days=int((33-k)**1.57))
Customer | text ~ py:PEOPLE[(k*5)%len(PEOPLE)]
Phone | phone
Occasion | list Occasion ~ py:pool['wanted'][k%5][1]
What They Want | text ~ py:pool['wanted'][k%5][0]
Needed On | date ~ +1-5
Needed At | text ~ py:['06:00','09:00','16:30','18:00'][k%4]
Place | text ~ py:['Town Hall','House','Ganesh Temple','House'][k%4]
Price | money ~ py:pool['wanted'][k%5][2]
Advance | money ~ py:round(row['Price']*.4,-2)
Paid Later | money ~ py:row['Price']-row['Advance'] if row['Needed On']<today and k!=27 else None
Balance | =money IF(IS({Status}|Cancelled),0,{Price#}-{Advance#}-{Paid Later#})
Status | list Status ~ py:'Delivered' if row['Needed On']<today else 'Ready' if row['Needed On']==today else 'New'
Days Left | =num IF(OR({Needed On#}=0,IS({Status}|Delivered),IS({Status}|Cancelled)),"",{Needed On#}-TODAY())
Sort | =num IF({Days Left}="","",{Needed On#}+{ROW}/10000)
Notes | note''', sample=34, rows=1000, example=True, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=1)', AMBER), ('Balance', 'N({Balance})>0', AMBER)]),
        people('Daily Homes', 'Homes, temples and shops that get flowers every day. The bill counts the days by itself.', '''
Customer | text ~ py:pool['homes'][k]
Phone | phone
Street | text ~ py:['Temple Street','Temple Street','Lake Road','Station Road','Gandhi Nagar','Lake Road','Gandhi Nagar','Station Road'][k]
What They Get | text ~ py:['Jasmine, 2 strings','Marigold garland','Loose flowers','Marigold, 1 string'][k%4]
Rate For A Day | rate ~ py:[30,80,20,25,20,30,15,25][k]
Start On | date ~ py:start+dt.timedelta(days=(k*29)%130)
Left On | date ~ none
Days Not Given | =num SUMIFS([Days Off.Days],[Days Off.Customer],{Customer})
Days Given | =num IF(OR({Customer}="",{Start On#}=0),0,MAX(0,IF({Left On#}>0,MIN({Left On#},TODAY()),TODAY())-{Start On#}+1-{Days Not Given#}))
Due Till Today | =money {Days Given#}*{Rate For A Day#}
Paid | =money SUMIFS([Payments.Amount],[Payments.Customer],{Customer})
Balance | =money {Due Till Today#}-{Paid#}
''' + ORDER, sample=8, rows=150, colours=[('Balance', 'N({Balance})>30*N({Rate For A Day})', RED)]),
        log('Days Off', 'When a home wants no flowers: from which day to which day. You can write it before.', '''
Date | date ~ py:start+dt.timedelta(days=140+k*21) if k<6 else today+dt.timedelta(days=3)
Customer | ref Daily Homes ~ each
Until | date ~ py:row['Date']+dt.timedelta(days=[2,0,6,1][k%4])
Days | =num IF(OR({Date#}=0,{Until#}<{Date#}),0,MAX(0,MIN({Until#},TODAY())-{Date#}+1))
Notes | note ~ py:['Out of town','Festival at home'][k%2]''', sample=7, rows=600),
        log('Payments', 'What the daily homes pay, whenever they pay.', '''
Date | date
Customer | ref Daily Homes
Amount | money
Paid By | list Paid By
Notes | note''', sample_rows=_paid, rows=1200),
        people('Flowers', 'Every flower once. The average buying price comes from the Buying tab.', '''
Item | text ~ py:pool['items'][k][0]
Unit | list Unit ~ py:pool['items'][k][1]
Average Buying Rate | =rate IF(SUMIFS([Buying.Quantity],[Buying.Item],{Item})<=0,0,SUMIFS([Buying.Amount],[Buying.Item],{Item})/SUMIFS([Buying.Quantity],[Buying.Item],{Item}))
Bought This Month | =money SUMIFS([Buying.Amount],[Buying.Item],{Item},[Buying.Date],">="&SHOWN,[Buying.Date],"<"&EDATE(SHOWN,1))
Notes | note''', sample=6, rows=60),
        log('Buying', 'At the market: one row for each flower, with weight and price.', '''
Date | date ~ py:today-dt.timedelta(days=int((69-k//2)*3.8))
Market | text ~ @markets
Item | ref Flowers ~ each
Quantity | num ~ py:[1.5,8,5,3,4,10][k%6]
Rate | rate ~ py:pool['items'][k%6][2]+rng.randrange(-5,16,5)
Amount | =money {Quantity#}*{Rate#}
Paid By | list Paid By ~ Cash, UPI''', sample=140, rows=3000),
        _expenses(sample=9),
        slip('Order Slip', 'Choose an order number. Print it, or send a photo to the customer.', 'Orders.Order No', 'Order',
             [('Needed On', 'date', 'Needed On'), ('Needed At', 'text', 'Needed At'), ('Customer', 'text', 'Customer'), ('Phone', 'text', 'Phone'), ('What They Want', 'text', 'What They Want'), ('Place', 'text', 'Place'), ('Price', 'rate', 'Price'), ('Balance', 'rate', 'Balance')], pick=33),
        by_month('Your twelve months side by side.', ('Counter', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Orders', 'money', 'MSUM([Orders.Advance]|[Orders.Ordered On])+MSUM([Orders.Paid Later]|[Orders.Needed On])'),
                 ('Daily Homes', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Buying', 'money', 'MSUM([Buying.Amount]|[Buying.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Counter}+{Orders}+{Daily Homes}-{Buying}-{Expenses}'))],
    dashboard=dict(
        cards=[('Orders for today', 'num', 'COUNTIF([Orders.Days Left],0)', 'red'), ('Orders in the next 3 days', 'num', 'COUNTIFS([Orders.Days Left],">0",[Orders.Days Left],"<=3")', 'amber'), ('Orders: still to come', 'money', 'SUM([Orders.Balance])', 'amber'),
               ('Daily homes: still to come', 'money', 'SUMIF([Daily Homes.Balance],">0")', 'amber'), ('Counter sales this month', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Bought this month', 'money', 'MSUM([Buying.Amount]|[Buying.Date])')],
        top=('Which order is needed next?', 'Orders', 'Sort', 'small', ['Order No', 'Needed On', 'Needed At', 'What They Want', 'Place', 'Balance']),
        months=['Counter', 'Orders', 'Daily Homes', 'Buying', 'Left'], chart=['Counter', 'Buying'], group=('For what people order', 'Orders', 'Occasion', 'Price', 'Ordered On')),
    example='Orders',
    steps=['Every order is one row, with the day, the hour and the place.', 'Homes that get flowers every day stand once on Daily Homes. Write only the days off.', 'At the market one row for each flower, in the evening one row on the Day Book.'],
    help={'Rate For A Day': 'What this home pays for one day.', 'Days Given': 'All days from the start until today, without the days off.', 'Until': 'The last day without flowers.'})

PACK = (SHOPS, 'Flower Shop Owner', 'Order And Daily Delivery', 'flower sellers who make garlands and bring flowers to homes and temples every day',
        'A wedding garland is promised for six in the morning, the paper is lost, and nobody knows for how many days the temple has not paid.',
        ['Orders', 'Daily Homes', 'Days Off', 'Payments', 'Buying'], ['flower shop', 'garland orders', 'florist order book', 'flower delivery', 'flower seller'],
        ('flower', 'garland', 'garlands', 'homes'))
