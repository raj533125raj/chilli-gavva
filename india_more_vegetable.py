"""A vegetable vendor: the morning market, the day's sales, what was thrown away, udhaar."""
import datetime as dt

from india_books import ORDER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people
from india_packs import SHOPS

BOOK = dict(
    key='vegetable', title='Vegetable Vendor Day Book', shop='Fresh Corner Vegetables', accent='#4D7C0F', first_month=4,
    who='For vegetable and fruit sellers who buy at the market every morning.',
    lists={'Unit': ['kg', 'bunch', 'piece', 'dozen', 'box'], 'Paid By': PAID_BY, 'Reason': ['Rotten', 'Dried out', 'Broken on the way', 'Not sold', 'Other'],
           'Expense Type': ['Auto from the market', 'Place rent', 'Bags', 'Helper', 'Ice and water', 'Tea and small costs', 'Other']},
    pools={'items': [('Tomato', 'kg', 24, 32), ('Onion', 'kg', 28, 36), ('Potato', 'kg', 22, 30), ('Brinjal', 'kg', 30, 42), ('Lady finger', 'kg', 34, 48), ('Spinach', 'bunch', 8, 12), ('Coriander', 'bunch', 6, 10), ('Banana', 'dozen', 38, 50), ('Lemon', 'piece', 3, 5), ('Carrot', 'kg', 40, 54)],
           'markets': ['Big market', 'Farmers market'], 'fits': {'Auto from the market': 'Auto', 'Place rent': 'Place for the week', 'Bags': 'Paper bags', 'Ice and water': 'Ice'}},
    tabs=[
        log('Day Book', 'Every evening one row: cash and UPI of the whole day.', '''
Date | date ~ py:today-dt.timedelta(days=int((69-k)*3.8))
Cash Sales | money ~ 2200-3900/10
UPI Sales | money ~ 1300-2900/10
Total Sales | =money {Cash Sales#}+{UPI Sales#}
Bought That Day | =money SUMIFS([Buying.Amount],[Buying.Date],{Date})
Left | =money {Total Sales#}-{Bought That Day#}
Notes | note ~ py:'Rain, few people' if k%16==7 else None''', sample=70, rows=400, colours=[('Left', 'N({Left})<0', RED)]),
        people('Vegetables', 'Every vegetable once with your selling price. The buying price comes from the Buying tab.', '''
Item | text ~ py:pool['items'][k][0]
Unit | list Unit ~ py:pool['items'][k][1]
Average Buying Rate | =rate IF(SUMIFS([Buying.Quantity],[Buying.Item],{Item})<=0,0,SUMIFS([Buying.Amount],[Buying.Item],{Item})/SUMIFS([Buying.Quantity],[Buying.Item],{Item}))
Selling Rate | rate ~ py:pool['items'][k][3]
Left For One | =rate IF({Selling Rate}="",0,{Selling Rate#}-{Average Buying Rate#})
Thrown Away | =money SUMIFS([Thrown Away.Cost],[Thrown Away.Item],{Item})
Notes | note''', sample=10, rows=100, colours=[('Left For One', 'AND({Selling Rate}<>"",N({Left For One})<=0)', RED)]),
        log('Buying', 'At the market: one row for each vegetable, with weight and price.', '''
Date | date ~ py:today-dt.timedelta(days=int((69-k//3)*3.8))
Market | text ~ @markets
Item | ref Vegetables ~ each
Quantity | num ~ py:{'kg':rng.randrange(20,45,5),'bunch':rng.randrange(40,90,10),'dozen':rng.randrange(8,20,2),'piece':100}[pool['items'][k%10][1]]
Rate | rate ~ py:pool['items'][k%10][2]+rng.randrange(-2,4)
Amount | =money {Quantity#}*{Rate#}
Paid By | list Paid By ~ Cash, UPI''', sample=210, rows=4000, example=True),
        log('Thrown Away', 'What you could not sell. Then you see what to buy less of.', '''
Date | date
Item | ref Vegetables ~ py:['Tomato','Spinach','Coriander','Tomato','Banana'][k%5]
Quantity | num ~ 2-6
Reason | list Reason ~ Rotten, Dried out, Not sold
Cost | =money ROUND({Quantity#}*LOOK({Item}|Vegetables|Average Buying Rate),0)''', sample=30, rows=1000),
        people('Customers', 'People and small hotels that buy on udhaar. Their balance fills in by itself.', '''
Customer | text ~ py:['Annapurna Tiffins','Sri Sai Mess','Lakshmi Devi','Ravi Kumar','Mary Joseph'][k]
Phone | phone
Old Balance | money ~ 0-600/100
Udhaar Given | =money SUMIFS([Udhaar.Udhaar Given],[Udhaar.Customer],{Customer})
Paid Back | =money SUMIFS([Udhaar.Paid Back],[Udhaar.Customer],{Customer})
Balance | =money {Old Balance#}+{Udhaar Given#}-{Paid Back#}
''' + ORDER, sample=5, rows=100, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Udhaar', 'One row each time somebody takes goods on udhaar or pays back.', '''
Date | date
Customer | ref Customers ~ each
Udhaar Given | money ~ py:rng.randrange(150,700,10) if k%15<10 else None
Paid Back | money ~ py:None if k%15<10 else rng.randrange(500,1000,50)
Paid By | list Paid By ~ py:None if k%15<10 else ['Cash','UPI'][k%2]
Notes | note''', sample=45, rows=2000),
        _expenses(sample=20),
        by_month('Your twelve months side by side.', ('Sales', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Buying', 'money', 'MSUM([Buying.Amount]|[Buying.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Sales}-{Buying}-{Expenses}'), ('Thrown Away', 'money', 'MSUM([Thrown Away.Cost]|[Thrown Away.Date])'))],
    dashboard=dict(
        cards=[('Sales today', 'money', 'SUMIFS([Day Book.Total Sales],[Day Book.Date],TODAY())'), ('Bought today', 'money', 'SUMIFS([Buying.Amount],[Buying.Date],TODAY())'), ('Udhaar still to come', 'money', 'SUM([Customers.Balance])', 'amber'),
               ('Sales this month', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Bought this month', 'money', 'MSUM([Buying.Amount]|[Buying.Date])'), ('Thrown away this month', 'money', 'MSUM([Thrown Away.Cost]|[Thrown Away.Date])', 'red')],
        top=('Who has to pay udhaar?', 'Customers', 'Sort', 'large', ['Customer', 'Phone', 'Udhaar Given', 'Paid Back', 'Balance']),
        months=['Sales', 'Buying', 'Expenses', 'Left', 'Thrown Away'], chart=['Sales', 'Buying'], group=('What is thrown away most', 'Thrown Away', 'Item', 'Cost', 'Date')),
    example='Buying',
    steps=['Write your vegetables once, with the unit and your selling price.', 'In the morning at the market: one row on Buying for each vegetable.', 'In the evening: one row on the Day Book, and what you threw away.'],
    help={'Average Buying Rate': 'All you paid for it this year, divided by the weight.', 'Left For One': 'Selling price minus buying price, for one kg, bunch or piece.', 'Selling Rate': 'What you ask today for one kg, bunch or piece.'})

PACK = (SHOPS, 'Vegetable And Fruit Seller', 'Daily Buying And Expense', 'vegetable and fruit sellers who buy at the market every morning',
        'The bag is empty in the evening and the pocket is full, but nobody knows what was left after the market, the auto and the rotten tomatoes.',
        ['Day Book', 'Vegetables', 'Buying', 'Thrown Away', 'Customers'], ['vegetable shop', 'fruit seller', 'mandi rate list', 'daily sales book', 'vegetable vendor'],
        ('vegetable', 'fruit', 'market', 'mandi'))
