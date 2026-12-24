"""A printing and photocopy shop: daily counter, the meters of the machines, print orders with a delivery day, paper stock."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS


def _paid(book, rng):
    out = []
    for k, job in enumerate(samples(book, book.tab('Orders'))):
        rest = job['Quantity'] * job['Rate'] - (job['Advance'] or 0)
        if job['Status'] == 'Delivered' and rest > 0 and k not in (28, 36, 39):
            out.append({'Date': min(book.today, job['Delivery Date'] + dt.timedelta(days=k % 4)), 'Order No': job['Order No'], 'Amount': rest, 'Paid By': ['UPI', 'Cash', 'Bank'][k % 3]})
    return sorted(out, key=lambda r: r['Date'])


BOOK = dict(
    key='photocopy', title='Printing And Photocopy Shop Book', shop='Sri Ganesh Copy Point', accent='#0F766E', first_month=4,
    who='For photocopy and printing shops with a counter, machines and print orders.',
    lists={'Work Type': ['Visiting cards', 'Wedding cards', 'Pamphlets', 'Banner', 'Bill books', 'Spiral binding', 'Project report', 'Photo print', 'Other'],
           'Status': ['New', 'Design', 'Customer must say yes', 'Printing', 'Ready', 'Delivered', 'Cancelled'], 'Paid By': PAID_BY,
           'Expense Type': ['Rent', 'Electricity', 'Staff', 'Machine repair', 'Ink and toner', 'Internet', 'Tea and small costs', 'Other']},
    pools={'machines': ['Black machine 1', 'Black machine 2', 'Colour printer'], 'paper': [('A4 paper', 'packet'), ('A3 paper', 'packet'), ('Photo paper', 'packet'), ('Spiral rings', 'box'), ('Card sheets', 'packet'), ('Lamination film', 'box')],
           'suppliers': ['City Paper House', 'Sai Agencies'], 'fits': {'Ink and toner': ['Black toner', 'Colour ink'], 'Machine repair': ['Roller', 'Service visit']}},
    tabs=[
        log('Day Book', 'Close the counter in one row: cash and UPI. Print orders have their own tab.', '''
Date | date
Cash Sales | money ~ 500-1600/10
UPI Sales | money ~ 400-1500/10
Total Sales | =money {Cash Sales#}+{UPI Sales#}
Notes | note''', rows=400),
        people('Machines', 'Every machine once, with what one copy costs you.', '''
Machine | text ~ @machines
Cost For One Copy | rate ~ py:[0.4,0.45,3][k]
Copies This Month | =num SUMIFS([Meter.Copies],[Meter.Machine],{Machine},[Meter.Date],">="&SHOWN,[Meter.Date],"<"&EDATE(SHOWN,1))
Spoiled This Month | =num SUMIFS([Meter.Spoiled],[Meter.Machine],{Machine},[Meter.Date],">="&SHOWN,[Meter.Date],"<"&EDATE(SHOWN,1))
Cost This Month | =money {Copies This Month#}*{Cost For One Copy#}
Service Phone | phone''', sample=3, rows=30),
        log('Meter', 'Read the meter of a machine and type the old and the new number.', '''
Date | date ~ py:start+dt.timedelta(days=(days-3)*(k//3)//19)
Machine | ref Machines ~ each
Old Reading | num ~ py:[41000,18500,6200][k%3]+(k//3)*[2100,1300,260][k%3]
New Reading | num ~ py:row['Old Reading']+[2100,1300,260][k%3]
Copies | =num MAX(0,{New Reading#}-{Old Reading#})
Spoiled | num ~ 5-60''', sample=60, rows=1200, colours=[('New Reading', 'AND(ISNUMBER({New Reading}),N({New Reading})<N({Old Reading}))', RED)]),
        log('Orders', 'One row for each print order. The Dashboard follows the delivery date.', '''
Order No | num ~ no 501
Order Date | date ~ py:today-dt.timedelta(days=int((49-k)**1.42))
Customer | text ~ py:['Asha Tuition Centre','Lakshmi Ladies Tailor','Ravi Kumar','Sri Balaji Kirana','Anil Verma','Green Park Society'][k%6]
Phone | phone
Work Type | list Work Type ~ Visiting cards, Wedding cards, Pamphlets, Banner, Bill books, Spiral binding, Project report
Quantity | num ~ py:{'Visiting cards':200,'Wedding cards':150,'Pamphlets':500,'Banner':2,'Bill books':10,'Spiral binding':6,'Project report':4}[row['Work Type']]
Rate | rate ~ py:{'Visiting cards':2,'Wedding cards':14,'Pamphlets':1.5,'Banner':450,'Bill books':110,'Spiral binding':40,'Project report':180}[row['Work Type']]
Price | =money {Quantity#}*{Rate#}
Advance | money ~ py:round(row['Quantity']*row['Rate']*.4,-1)
Paid Later | =money SUMIFS([Payments.Amount],[Payments.Order No],{Order No})
Balance | =money IF(IS({Status}|Cancelled),0,{Price#}-{Advance#}-{Paid Later#})
Delivery Date | date ~ +2-8
Status | list Status ~ py:'Delivered' if row['Delivery Date']<today-dt.timedelta(days=1) else ['Printing','Customer must say yes','Design','Ready'][k%4]
Days Left | =num IF(OR({Delivery Date#}=0,IS({Status}|Delivered),IS({Status}|Cancelled)),"",{Delivery Date#}-TODAY())
Sort | =num IF({Days Left}="","",{Delivery Date#}+{ROW}/10000)
Notes | note ~ py:'File is on the shop computer' if k%8==3 else None''', sample=50, rows=1200, example=True,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=2)', AMBER)]),
        log('Payments', 'Money that comes after the advance.', '''
Date | date
Order No | ref Orders
Amount | money
Paid By | list Paid By
Notes | note''', sample_rows=_paid, rows=1200),
        people('Paper Stock', 'Count the paper, type the number and the day. The tab says what to buy.', '''
Item | text ~ py:pool['paper'][k][0]
Unit | list Unit ~ py:pool['paper'][k][1]
Counted | num ~ 3-14
Counted On | date ~ py:today-dt.timedelta(days=9+k%5)
Bought After | =num SUMIFS([Purchases.Quantity],[Purchases.Item],{Item},[Purchases.Date],">"&{Counted On#})
In Hand | =num {Counted#}+{Bought After#}
Buy Again At | num ~ 4-6
To Buy | =text IF(AND({Buy Again At}<>"",{In Hand#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=6, rows=150, colours=[('To Buy', '{To Buy}<>""', RED)]),
        log('Purchases', 'Paper and rings that come in, and what you still have to pay for them.', '''
Date | date
Supplier | text ~ @suppliers
Item | ref Paper Stock ~ each
Quantity | num ~ 2-9
Rate | rate ~ py:[230,460,320,280,350,410][k%6]
Amount | =money {Quantity#}*{Rate#}
Paid Now | money ~ py:row['Quantity']*row['Rate']*(.5 if k==22 else 1)
Balance | =money {Amount#}-{Paid Now#}
Notes | note''', sample=24, rows=500, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        _expenses(sample=22),
        slip('Order Slip', 'Choose an order number. Give the page to the customer or send a photo of it.', 'Orders.Order No', 'Order',
             [('Order Date', 'date', 'Order Date'), ('Customer', 'text', 'Customer'), ('Work Type', 'text', 'Work Type'), ('Quantity', 'num', 'Quantity'), ('Delivery Date', 'date', 'Delivery Date'), ('Price', 'rate', 'Price'),
              ('Advance', 'rate', 'Advance'), ('Paid Later', 'rate', 'Paid Later'), ('Balance', 'rate', 'Balance')], foot='Please bring this slip when you fetch your order.', pick=47),
        by_month('Your twelve months side by side.', ('Counter', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Orders', 'money', 'MSUM([Orders.Advance]|[Orders.Order Date])+MSUM([Payments.Amount]|[Payments.Date])'),
                 ('Purchases', 'money', 'MSUM([Purchases.Amount]|[Purchases.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Counter}+{Orders}-{Purchases}-{Expenses}'),
                 ('Copies', 'num', 'MSUM([Meter.Copies]|[Meter.Date])'))],
    dashboard=dict(
        cards=[('Counter sales this month', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Money from orders this month', 'money', 'MSUM([Orders.Advance]|[Orders.Order Date])+MSUM([Payments.Amount]|[Payments.Date])'),
               ('Open orders', 'num', 'COUNT([Orders.Sort])', 'amber'), ('Copies this month', 'num', 'MSUM([Meter.Copies]|[Meter.Date])'), ('Still to come', 'money', 'SUM([Orders.Balance])', 'amber'),
               ('Items to buy now', 'num', 'COUNTIF([Paper Stock.To Buy],W(BUY))', 'red')],
        top=('What has to be ready next?', 'Orders', 'Sort', 'small', ['Order No', 'Customer', 'Work Type', 'Quantity', 'Delivery Date', 'Status']),
        months=['Counter', 'Orders', 'Purchases', 'Expenses', 'Left'], chart=['Counter', 'Orders'], group=('What people order most', 'Orders', 'Work Type', 'Price', 'Order Date')),
    example='Orders',
    steps=['Write your machines once on the Machines tab, with the cost of one copy.', 'Every evening: one row on the Day Book. Once a week read the meters.',
           'Every print order is one row. Print only when the customer has said yes to the design.'],
    help={'Spoiled': 'Copies you had to throw away.', 'Cost For One Copy': 'Paper, toner and service for one copy, your own number.', 'Advance': 'The money you got with the order.'})
BOOK['lists']['Unit'] = ['packet', 'box', 'piece']

PACK = (SHOPS, 'Printing And Photocopy Shop', 'Order And Machine Meter', 'photocopy and printing shop owners with a counter, two or three machines and print orders',
        'The counter money, the meter of the machine and the wedding card orders are on three papers, and a card is printed before the customer has said yes.',
        ['Machines', 'Meter', 'Orders', 'Payments', 'Paper Stock'], ['photocopy shop', 'printing press', 'print order book', 'copy machine meter', 'paper stock'],
        ('photocopy', 'printing', 'copies', 'meter'))
