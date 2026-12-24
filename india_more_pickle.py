"""Pickles and home food: batches with their cost, jars in hand, orders sent by courier. No health claims, no food safety advice."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, slip
from india_packs import SHOPS

BOOK = dict(
    key='pickle', title='Pickle And Home Food Seller Book', shop='Ammamma Pickles', accent='#A16207', first_month=4,
    who='For home sellers of pickles, podis, sweets and snacks who send jars by courier.',
    lists={'Food Type': ['Pickle', 'Powder', 'Sweet', 'Snack', 'Papad', 'Other'], 'Size': ['250 g', '500 g', '1 kg', 'Packet'], 'Paid By': PAID_BY, 'Unit': ['kg', 'litre', 'packet', 'piece', 'box'], 'Yes or No': ['Yes', 'No'],
           'Came From': ['Phone', 'Message group', 'Friend', 'Shop', 'Exhibition', 'Website', 'Other'], 'Expense Type': ['Jars and labels', 'Courier', 'Gas', 'Helper', 'Boxes', 'Stall rent', 'Other']},
    pools={'items': [('Mango pickle', 'Pickle', '500 g', 220), ('Lemon pickle', 'Pickle', '500 g', 200), ('Gongura pickle', 'Pickle', '500 g', 240), ('Curry leaf powder', 'Powder', '250 g', 120), ('Gun powder', 'Powder', '250 g', 130), ('Sunnundalu', 'Sweet', '500 g', 380), ('Murukku', 'Snack', '250 g', 110)],
           'shelf': [('Sesame oil', 'litre', 280), ('Chilli powder', 'kg', 260), ('Mustard powder', 'kg', 180), ('Salt', 'kg', 20), ('Empty jars', 'piece', 12), ('Labels', 'piece', 2)],
           'cities': ['Hyderabad', 'Bengaluru', 'Chennai', 'Pune', 'Vijayawada'], 'fits': {'Jars and labels': ['100 jars', 'Labels'], 'Courier': 'Courier of the week', 'Stall rent': 'Stall for two days'}},
    tabs=[
        people('Products', 'Every product once with its price. Made, sold and in hand fill in by themselves.', '''
Item | text ~ py:pool['items'][k][0]
Food Type | list Food Type ~ py:pool['items'][k][1]
Size | list Size ~ py:pool['items'][k][2]
Price | rate ~ py:pool['items'][k][3]
Old Stock | num ~ py:[4,14,8,6,5,9,12][k]
Made | =num SUMIFS([Batches.Jars],[Batches.Item],{Item})
Sold | =num SUMIFS([Orders.Jars],[Orders.Item],{Item})
In Hand | =num {Old Stock#}+{Made#}-{Sold#}
Make Again At | num ~ 6-10
To Make | =text IF(AND({Make Again At}<>"",{In Hand#}<={Make Again At#}),W(MAKE),"")
Cost For One | =rate IF({Made#}<=0,0,SUMIFS([Batches.Total Cost],[Batches.Item],{Item})/{Made#})
Left For One | =rate IF(OR({Price#}=0,{Cost For One#}=0),0,{Price#}-{Cost For One#})
Notes | note''', sample=7, rows=100, colours=[('To Make', '{To Make}<>""', RED)]),
        log('Batches', 'One row each time you cook: how many jars, what it cost, and your own last date.', '''
Made On | date
Item | ref Products ~ each
Jars | num ~ 12-20/2
Ingredients | money ~ py:row['Jars']*[95,80,100,45,50,190,45][k%7]
Gas And Helper | money ~ 100-300/50
Total Cost | =money {Ingredients#}+{Gas And Helper#}
Cost For One | =rate IF({Jars#}<=0,0,{Total Cost#}/{Jars#})
Use Before | date ~ py:row['Made On']+dt.timedelta(days=[240,240,200,150,150,25,30][k%7])
Finished | list Yes or No ~ py:'Yes' if k<15 else None
Days Left | =num IF(OR({Use Before#}=0,IS({Finished}|Yes)),"",{Use Before#}-TODAY())
Notes | note''', sample=21, rows=600, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=30)', AMBER)]),
        log('Orders', 'One row for each order. Two kinds for one customer: two rows with two numbers.', '''
Order No | num ~ no 1
Date | date ~ py:today-dt.timedelta(days=int((129-k)**1.14))
Customer | text ~ py:PEOPLE[(k*5)%len(PEOPLE)]
Phone | phone
City | text ~ @cities
Item | ref Products ~ py:pool['items'][(k*3)%7][0]
Jars | num ~ 1-4
Courier Charge | money ~ py:[60,80,0,90][k%4]
Total | =money {Jars#}*LOOK({Item}|Products|Price)+{Courier Charge#}
Paid | money ~ py:None if k in (121,125,128) else row['Jars']*pool['items'][(k*3)%7][3]+[60,80,0,90][k%4]
Balance | =money {Total#}-{Paid#}
Paid By | list Paid By ~ py:None if k in (121,125,128) else ['UPI','UPI','Cash'][k%3]
Came From | list Came From ~ Phone, Message group, Message group, Friend, Exhibition
Sent On | date ~ py:min(today,row['Date']+dt.timedelta(days=2)) if k<126 else None
Parcel No | text ~ py:'P'+str(60321+k*97) if k<126 else None
Reached | list Yes or No ~ py:'Yes' if k<123 else None
Sort | =num IF({Sent On#}>0,"",{Date#}+{ROW}/10000)''', sample=130, rows=2500, example=True, colours=[('Balance', 'N({Balance})>0', AMBER), ('Sent On', 'AND({Order No}<>"",{Sent On}="")', RED)]),
        people('Ingredients', 'Count a shelf, type the number and the day. The tab says what to buy.', '''
Item | text ~ py:pool['shelf'][k][0]
Unit | list Unit ~ py:pool['shelf'][k][1]
Counted | num ~ py:[6,3,2,9,45,20][k]
Counted On | date ~ py:today-dt.timedelta(days=2+k%3)
Buy Again At | num ~ py:[5,4,3,5,30,30][k]
Buying Rate | rate ~ py:pool['shelf'][k][2]
To Buy | =text IF(AND({Buy Again At}<>"",{Counted#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=6, rows=150, colours=[('To Buy', '{To Buy}<>""', RED)]),
        _expenses(sample=9),
        slip('Parcel Slip', 'Choose an order number. Print it and put it into the box, or send a photo.', 'Orders.Order No', 'Order',
             [('Date', 'date', 'Date'), ('Customer', 'text', 'Customer'), ('City', 'text', 'City'), ('Phone', 'text', 'Phone'), ('Item', 'text', 'Item'), ('Jars', 'num', 'Jars'), ('Total', 'rate', 'Total'), ('Paid', 'rate', 'Paid'), ('Balance', 'rate', 'Balance')], pick=127),
        by_month('Your twelve months side by side.', ('Sales', 'money', 'MSUM([Orders.Total]|[Orders.Date])'), ('Cooking Cost', 'money', 'MSUM([Batches.Total Cost]|[Batches.Made On])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Sales}-{Cooking Cost}-{Expenses}'), ('Orders', 'num', 'MCOUNT([Orders.Date])'))],
    dashboard=dict(
        cards=[('Orders to send', 'num', 'COUNT([Orders.Sort])', 'red'), ('Money still to come', 'money', 'SUM([Orders.Balance])', 'amber'), ('Products to make again', 'num', 'COUNTIF([Products.To Make],W(MAKE))', 'red'),
               ('Sales this month', 'money', 'MSUM([Orders.Total]|[Orders.Date])'), ('Batches that end in 30 days', 'num', 'COUNTIFS([Batches.Days Left],">0",[Batches.Days Left],"<=30")', 'amber'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Which order has to be sent first?', 'Orders', 'Sort', 'small', ['Order No', 'Date', 'Customer', 'City', 'Item', 'Jars']),
        months=['Sales', 'Cooking Cost', 'Expenses', 'Left', 'Orders'], chart=['Sales', 'Cooking Cost'], group=('What people order most', 'Orders', 'Item', 'Total', 'Date')),
    example='Orders',
    steps=['Write every product once with its size and price.', 'Each time you cook: one row on Batches. Then you know what one jar really costs you.', 'Every order is one row. When the parcel goes, write the day and the parcel number.'],
    help={'Use Before': 'Your own last date for this batch, as you write it on the jar.', 'Finished': 'Choose Yes when no jar of this batch is left.', 'Made': 'All jars from the Batches tab.', 'Old Stock': 'Jars you had before this book began.'})

PACK = (SHOPS, 'Pickle And Home Food Seller', 'Order And Batch Cost', 'home food sellers who make pickles, powders and sweets and send them by courier',
        'Orders come by message, the parcel numbers are lost, and nobody has ever counted what one jar of pickle really costs.',
        ['Products', 'Batches', 'Orders', 'Ingredients', 'Expenses'], ['pickle business', 'home food seller', 'homemade food', 'batch cost sheet', 'courier orders'],
        ('pickle', 'pickles', 'homemade', 'jars'))
