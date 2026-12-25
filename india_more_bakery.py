"""A bakery: cake orders with a day and an hour, daily baking, ingredients, sales. No health or food safety advice."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS


def _paid(book, rng):
    out = []
    for k, job in enumerate(samples(book, book.tab('Cake Orders'))):
        rest = job['Price'] - (job['Advance'] or 0)
        if job['Status'] == 'Delivered' and rest > 0 and k not in (33, 38):
            out.append({'Date': job['Needed On'], 'Order No': job['Order No'], 'Amount': rest, 'Paid By': ['Cash', 'UPI'][k % 2]})
    return sorted(out, key=lambda r: r['Date'])


BOOK = dict(
    key='bakery', title='Bakery And Cake Order Book', shop='Golden Oven Bakery', accent='#9A3412', first_month=4,
    who='For bakeries and home bakers with cake orders, daily baking and a counter.',
    lists={'Flavour': ['Vanilla', 'Chocolate', 'Butterscotch', 'Pineapple', 'Black forest', 'Red velvet', 'Fruit', 'Other'], 'Egg': ['Egg', 'Without egg'],
           'Status': ['New', 'Baking', 'Ready', 'Delivered', 'Cancelled'], 'Paid By': PAID_BY, 'Unit': ['kg', 'litre', 'packet', 'piece', 'box'],
           'Expense Type': ['Rent', 'Electricity', 'Gas', 'Staff', 'Boxes', 'Delivery', 'Machine repair', 'Other']},
    pools={'items': [('Maida', 'kg', 42), ('Sugar', 'kg', 46), ('Butter', 'kg', 520), ('Cocoa powder', 'packet', 180), ('Eggs', 'piece', 6), ('Fresh cream', 'litre', 240), ('Baking powder', 'packet', 45), ('Cake boxes', 'piece', 14)],
           'bakes': [('Bread', 40, 45), ('Bun', 60, 10), ('Egg puff', 50, 25), ('Veg puff', 60, 20), ('Tea cake', 20, 60)], 'words': ['Happy Birthday Diya', 'Happy Anniversary', 'Welcome baby', 'Congratulations Arjun', 'Happy Birthday Amma'],
           'suppliers': ['Sai Agencies', 'New Market Wholesale']},
    tabs=[
        log('Day Book', 'Close the counter in one row: cash and UPI. Cake orders have their own tab.', '''
Date | date
Cash Sales | money ~ 1800-4200/10
UPI Sales | money ~ 1500-4000/10
Total Sales | =money {Cash Sales#}+{UPI Sales#}
Notes | note''', rows=400),
        log('Cake Orders', 'One row for each cake, with the day and the hour. Read the words on the cake twice.', '''
Order No | num ~ no 101
Ordered On | date ~ py:today-dt.timedelta(days=int((54-k)**1.38))
Customer | text ~ py:PEOPLE[(k*5)%len(PEOPLE)]
Phone | phone
Flavour | list Flavour ~ Vanilla, Chocolate, Chocolate, Butterscotch, Pineapple, Black forest
Weight In Kg | num ~ py:[1,1,2,1.5,3][k%5]
Egg | list Egg ~ Egg, Without egg
Words On The Cake | text ~ @words
Needed On | date ~ +1-6
Needed At | text ~ py:['11:00','16:00','18:30','19:00'][k%4]
Price | money ~ py:int(row['Weight In Kg']*600)+(100 if row['Flavour']=='Black forest' else 0)
Advance | money ~ py:200 if k%4 else 500
Paid Later | =money SUMIFS([Payments.Amount],[Payments.Order No],{Order No})
Balance | =money IF(IS({Status}|Cancelled),0,{Price#}-{Advance#}-{Paid Later#})
Status | list Status ~ py:'Delivered' if row['Needed On']<today else ['New','Baking','Ready'][k%3] if row['Needed On']==today else 'New'
Days Left | =num IF(OR({Needed On#}=0,IS({Status}|Delivered),IS({Status}|Cancelled)),"",{Needed On#}-TODAY())
Sort | =num IF({Days Left}="","",{Needed On#}+{ROW}/10000)
Notes | note''', sample=55, rows=1200, example=True,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=1)', AMBER)]),
        log('Payments', 'Money that comes after the advance.', '''
Date | date
Order No | ref Cake Orders
Amount | money
Paid By | list Paid By
Notes | note''', sample_rows=_paid, rows=1200),
        people('Things We Bake', 'Every bread, bun and puff once, with its price.', '''
Item | text ~ py:pool['bakes'][k][0]
Price | rate ~ py:pool['bakes'][k][2]
Baked This Month | =num SUMIFS([Baking.Baked],[Baking.Item],{Item},[Baking.Date],">="&SHOWN,[Baking.Date],"<"&EDATE(SHOWN,1))
Left Over This Month | =num SUMIFS([Baking.Left Over],[Baking.Item],{Item},[Baking.Date],">="&SHOWN,[Baking.Date],"<"&EDATE(SHOWN,1))
Left Over Percent | =pct IF({Baked This Month#}<=0,0,{Left Over This Month#}/{Baked This Month#})''', sample=5, rows=80, colours=[('Left Over Percent', 'N({Left Over Percent})>0.15', RED)]),
        log('Baking', 'How many you baked and how many were left in the evening. Then you know how many to bake.', '''
Date | date ~ py:today-dt.timedelta(days=int((13-k//5)*3))
Item | ref Things We Bake ~ each
Baked | num ~ py:pool['bakes'][k%5][1]
Left Over | num ~ py:rng.randint(0,pool['bakes'][k%5][1]//7)+(6 if k%5==4 and k%2 else 0)
Sold | =num {Baked#}-{Left Over#}
Value Left Over | =money {Left Over#}*LOOK({Item}|Things We Bake|Price)''', sample=70, rows=4000),
        people('Ingredients', 'Count a shelf, type the number and the day. The tab says what to buy.', '''
Item | text ~ py:pool['items'][k][0]
Unit | list Unit ~ py:pool['items'][k][1]
Counted | num ~ py:[18,14,4,3,60,5,9,35][k]
Counted On | date ~ py:today-dt.timedelta(days=5+k%4)
Bought After | =num SUMIFS([Purchases.Quantity],[Purchases.Item],{Item},[Purchases.Date],">"&{Counted On#})
In Hand | =num {Counted#}+{Bought After#}
Buy Again At | num ~ py:[10,10,5,4,30,3,4,20][k]
Buying Rate | rate ~ py:pool['items'][k][2]
To Buy | =text IF(AND({Buy Again At}<>"",{In Hand#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=8, rows=150, colours=[('To Buy', '{To Buy}<>""', RED)]),
        log('Purchases', 'Goods that come in, and what you still have to pay for them.', '''
Date | date
Supplier | text ~ @suppliers
Item | ref Ingredients ~ each
Quantity | num ~ py:[25,20,4,5,90,6,8,50][k%8]
Rate | rate ~ py:pool['items'][k%8][2]
Amount | =money {Quantity#}*{Rate#}
Paid Now | money ~ py:row['Quantity']*row['Rate']*(.5 if k==30 else 1)
Balance | =money {Amount#}-{Paid Now#}
Notes | note''', sample=32, rows=800, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        _expenses(sample=24),
        slip('Cake Slip', 'Choose an order number. Print it for the kitchen, or send a photo to the customer.', 'Cake Orders.Order No', 'Order',
             [('Needed On', 'date', 'Needed On'), ('Needed At', 'text', 'Needed At'), ('Customer', 'text', 'Customer'), ('Flavour', 'text', 'Flavour'), ('Weight In Kg', 'num', 'Weight In Kg'), ('Egg', 'text', 'Egg'), ('Words On The Cake', 'text', 'Words On The Cake'),
              ('Price', 'rate', 'Price'), ('Balance', 'rate', 'Balance')], foot='Please check the words on the cake.', pick=53),
        by_month('Your twelve months side by side.', ('Counter', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Cakes', 'money', 'MSUM([Cake Orders.Advance]|[Cake Orders.Ordered On])+MSUM([Payments.Amount]|[Payments.Date])'),
                 ('Purchases', 'money', 'MSUM([Purchases.Amount]|[Purchases.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Counter}+{Cakes}-{Purchases}-{Expenses}'))],
    dashboard=dict(
        cards=[('Cakes for today', 'num', 'COUNTIF([Cake Orders.Days Left],0)', 'red'), ('Cakes in the next 3 days', 'num', 'COUNTIFS([Cake Orders.Days Left],">0",[Cake Orders.Days Left],"<=3")', 'amber'), ('Items to buy now', 'num', 'COUNTIF([Ingredients.To Buy],W(BUY))', 'red'),
               ('Counter sales this month', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Money from orders this month', 'money', 'MSUM([Cake Orders.Advance]|[Cake Orders.Ordered On])+MSUM([Payments.Amount]|[Payments.Date])'), ('Still to come', 'money', 'SUM([Cake Orders.Balance])', 'amber')],
        top=('Which cake comes next?', 'Cake Orders', 'Sort', 'small', ['Order No', 'Needed On', 'Needed At', 'Flavour', 'Weight In Kg', 'Status']),
        months=['Counter', 'Cakes', 'Purchases', 'Expenses', 'Left'], chart=['Counter', 'Cakes'], group=('Which cakes people order', 'Cake Orders', 'Flavour', None, 'Ordered On')),
    example='Cake Orders',
    steps=['Every cake order is one row with the day, the hour and the words on the cake.', 'Every evening: one row on the Day Book, and on Baking what was left over.', 'Every morning look at the Dashboard: the next cakes stand at the top.'],
    help={'Words On The Cake': 'Write exactly what the customer said, letter by letter.', 'Advance': 'The money you got with the order.', 'Left Over': 'What nobody bought until the evening.'})

PACK = (SHOPS, 'Bakery And Home Baker', 'Cake Order And Stock', 'bakery owners and home bakers who take cake orders by phone',
        'A cake order is on a paper on the wall, the name on the cake is written wrong, and in the evening twelve puffs are left again.',
        ['Cake Orders', 'Payments', 'Things We Bake', 'Baking', 'Ingredients'], ['cake order book', 'bakery stock', 'home baker', 'cake orders', 'bakery daily sales'],
        ('cake', 'bakery', 'baker', 'ingredients'))
