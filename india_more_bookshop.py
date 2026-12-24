"""A book shop: titles in hand, counter sales, school set orders, returns to the publisher."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, slip
from india_packs import SHOPS

BOOK = dict(
    key='bookshop', title='Book Shop Stock And Order Book', shop='Saraswati Book House', accent='#1E40AF', first_month=4,
    who='For book and stationery shops with a counter, school orders and publishers to pay.',
    lists={'Book Type': ['School book', 'Guide', 'Story book', 'Exam book', 'Notebook', 'Stationery', 'Other'], 'Paid By': PAID_BY,
           'Status': ['New', 'Ordered', 'Ready', 'Given', 'Cancelled'], 'Yes or No': ['Yes', 'No'], 'Expense Type': ['Rent', 'Electricity', 'Staff', 'Transport', 'Bags', 'Other']},
    pools={'items': [('Class 6 Maths', 'School book', 110, 130), ('Class 7 Science', 'School book', 118, 140), ('Class 10 Guide', 'Guide', 240, 300), ('Telugu Stories', 'Story book', 70, 100), ('Spoken English', 'Guide', 130, 180), ('Bank Exam Practice', 'Exam book', 260, 340), ('Long Notebook', 'Notebook', 38, 50), ('Drawing Book', 'Notebook', 28, 40), ('Geometry Box', 'Stationery', 85, 120), ('Blue Pen', 'Stationery', 7, 10)],
           'suppliers': ['City Book Depot', 'Sri Venkata Publishers', 'Paper House'], 'buyers': ['Little Star School', 'Ravi Kumar', 'Bright Tuition Centre', 'Mary Joseph', 'Sunita Sharma']},
    tabs=[
        people('Books', 'Every title once. In hand and what to buy fill in by themselves.', '''
Item | text ~ py:pool['items'][k][0]
Book Type | list Book Type ~ py:pool['items'][k][1]
Shelf | text ~ py:'ABC'[k%3]+str(k%4+1)
Selling Rate | rate ~ py:pool['items'][k][3]
Old Stock | num ~ py:[14,12,9,11,8,21,60,40,12,90][k]
Bought | =num SUMIFS([Purchases.Quantity],[Purchases.Item],{Item})
Sold | =num SUMIFS([Sales.Quantity],[Sales.Item],{Item})
Sent Back | =num SUMIFS([Returns.Quantity],[Returns.Item],{Item})
In Hand | =num {Old Stock#}+{Bought#}-{Sold#}-{Sent Back#}
Buy Again At | num ~ py:[10,10,5,5,5,4,40,30,8,60][k]
To Buy | =text IF(AND({Buy Again At}<>"",{In Hand#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=10, rows=800, colours=[('In Hand', 'N({In Hand})<0', RED), ('To Buy', '{To Buy}<>""', RED)]),
        log('Sales', 'One row for each title you sell. The rate comes from the Books tab; type another one only for a special price.', '''
Date | date
Item | ref Books ~ each
Quantity | num ~ py:rng.choice([4,6,8,10]) if k%10 in (6,7,9) else rng.randint(1,2)
Special Rate | rate ~ py:pool['items'][k%10][3]-10 if k%23==5 else None
Amount | =money {Quantity#}*IF({Special Rate}="",LOOK({Item}|Books|Selling Rate),{Special Rate#})
Paid By | list Paid By ~ Cash, UPI, UPI''', sample=160, rows=4000, example=True),
        log('Purchases', 'Books that come in, and what you still have to pay for them.', '''
Date | date
Supplier | text ~ @suppliers
Item | ref Books ~ each
Quantity | num ~ py:[10,10,6,6,8,5,50,30,10,50][k%10]
Rate | rate ~ py:pool['items'][k%10][2]
Amount | =money {Quantity#}*{Rate#}
Paid Now | money ~ py:row['Quantity']*row['Rate']*(.5 if k==25 else 1)
Balance | =money {Amount#}-{Paid Now#}
Notes | note''', sample=28, rows=1500, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Orders', 'Books you do not have yet, or a whole set for a school. The advance is written here.', '''
Order No | num ~ no 1
Date | date ~ py:today-dt.timedelta(days=int((21-k)**1.8))
Customer | text ~ @buyers
Phone | phone
Books Wanted | text ~ py:['20 x Class 6 Maths','Old story book','10 x Class 10 Guide','Dictionary','Notebook set'][k%5]
Needed On | date ~ +5-12
Price | money ~ py:[2600,220,3000,450,900][k%5]
Advance | money ~ py:[1000,100,1500,200,400][k%5]
Paid Later | money ~ py:row['Price']-row['Advance'] if k<17 else None
Balance | =money IF(IS({Status}|Cancelled),0,{Price#}-{Advance#}-{Paid Later#})
Status | list Status ~ py:'Given' if k<18 else ['Ordered','Ready','Ordered','New'][k%4]
Sort | =num IF(OR({Needed On#}=0,IS({Status}|Given),IS({Status}|Cancelled)),"",{Needed On#}+{ROW}/10000)
Notes | note''', sample=22, rows=800, colours=[('Needed On', 'AND(ISNUMBER({Sort}),N({Needed On})<=TODAY())', RED), ('Balance', 'N({Balance})>0', AMBER)]),
        log('Returns', 'Books you send back to the publisher, and the money you get for them.', '''
Date | date
Supplier | text ~ @suppliers
Item | ref Books ~ py:['Class 6 Maths','Bank Exam Practice','Class 7 Science','Telugu Stories'][k%4]
Quantity | num ~ 1-3
Money Back | money ~ py:row['Quantity']*{'Class 6 Maths':110,'Bank Exam Practice':260,'Class 7 Science':118,'Telugu Stories':70}[row['Item']]
Got The Money | list Yes or No ~ py:'Yes' if k<4 else 'No'
Notes | note''', sample=6, rows=400, colours=[('Got The Money', 'IS({Got The Money}|No)', AMBER)]),
        _expenses(sample=9),
        slip('Order Slip', 'Choose an order number. Print it, or send a photo when the books are there.', 'Orders.Order No', 'Order',
             [('Date', 'date', 'Date'), ('Customer', 'text', 'Customer'), ('Phone', 'text', 'Phone'), ('Books Wanted', 'text', 'Books Wanted'), ('Needed On', 'date', 'Needed On'), ('Price', 'rate', 'Price'), ('Advance', 'rate', 'Advance'), ('Balance', 'rate', 'Balance')], pick=20),
        by_month('Your twelve months side by side.', ('Counter', 'money', 'MSUM([Sales.Amount]|[Sales.Date])'), ('Orders', 'money', 'MSUM([Orders.Price]|[Orders.Date])'), ('Purchases', 'money', 'MSUM([Purchases.Amount]|[Purchases.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Books Sold', 'num', 'MSUM([Sales.Quantity]|[Sales.Date])'))],
    dashboard=dict(
        cards=[('Counter sales this month', 'money', 'MSUM([Sales.Amount]|[Sales.Date])'), ('Titles to buy now', 'num', 'COUNTIF([Books.To Buy],W(BUY))', 'red'), ('Open orders', 'num', 'COUNT([Orders.Sort])', 'amber'),
               ('Customers still pay', 'money', 'SUM([Orders.Balance])', 'amber'), ('You still pay suppliers', 'money', 'SUM([Purchases.Balance])', 'red'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Which order is needed next?', 'Orders', 'Sort', 'small', ['Order No', 'Needed On', 'Customer', 'Books Wanted', 'Balance', 'Status']),
        months=['Counter', 'Orders', 'Purchases', 'Expenses', 'Books Sold'], chart=['Counter', 'Purchases'], group=('What sells most', 'Sales', 'Item', 'Amount', 'Date')),
    example='Sales',
    steps=['Write every title once, with the shelf and the selling price.', 'Every sale and every purchase is one row. The stock counts itself.', 'A school wants a set: one row on Orders, with the day and the advance.'],
    help={'Old Stock': 'Copies you had before this book began.', 'Special Rate': 'Only when you sell for another price than usual.', 'Shelf': 'Where the book stands, for example A2.'})

PACK = (SHOPS, 'Book Shop Owner', 'Stock And School Order', 'book and stationery shop owners who also sell sets to schools',
        'In June everybody wants the same guide, it is not there, and forty copies of another one stand on the shelf until next year.',
        ['Books', 'Sales', 'Purchases', 'Orders', 'Returns'], ['book shop', 'stationery shop', 'book stock list', 'school book orders', 'bookstore inventory'],
        ('book shop', 'stationery', 'titles', 'publisher'))
