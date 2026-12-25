"""A medical shop: shelves, batches with their last day, goods sent back. Records only, nothing about health or dosage."""
from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people
from india_packs import SHOPS

DAYS = '=num IF(OR({Use Before#}=0,IS({Sold Out}|Yes)),"",{Use Before#}-TODAY())'

BOOK = dict(
    key='medical', title='Medical Shop Stock Book', shop='Sri Sai Medical Hall', accent='#0E7490', first_month=4,
    who='For small medical shops that keep batches and last dates in a notebook.',
    lists={'Item Type': ['Tablets', 'Syrup', 'Cream', 'Drops', 'Cotton and bandage', 'Baby care', 'Soap and shampoo', 'Machines', 'Other'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'],
           'Expense Type': ['Rent', 'Electricity', 'Staff', 'Transport', 'Shop repair', 'Tea and small costs', 'Other']},
    pools={'items': [('Cotton roll', 'Cotton and bandage'), ('Bandage 5 cm', 'Cotton and bandage'), ('Thermometer', 'Machines'), ('Cough syrup 100 ml', 'Syrup'), ('Pain balm', 'Cream'), ('Baby powder', 'Baby care'),
                     ('Hand wash', 'Soap and shampoo'), ('Plaster strips', 'Cotton and bandage'), ('Vitamin tablets', 'Tablets'), ('Eye drops', 'Drops'), ('Baby diapers small', 'Baby care'), ('Cold tablets', 'Tablets'),
                     ('Skin cream', 'Cream'), ('Hot water bag', 'Machines')],
           'suppliers': ['Lakshmi Pharma Agencies', 'New Market Wholesale', 'Sai Agencies']},
    tabs=[
        log('Day Book', 'Close the day in one row: cash, UPI and card sales.', '''
Date | date
Cash Sales | money ~ 2500-6500/10
UPI Sales | money ~ 2800-7200/10
Card Sales | money ~ some30:200-900/10
Total Sales | =money {Cash Sales#}+{UPI Sales#}+{Card Sales#}
Notes | note''', rows=400),
        people('Stock', 'Every item once, with its rack. Count a rack, type the number and the day.', '''
Item | text ~ py:pool['items'][k][0]
Item Type | list Item Type ~ py:pool['items'][k][1]
Rack | text ~ py:'ABC'[k%3]+str(1+k//3)
Counted | num ~ 6-48
Counted On | date ~ py:today-dt.timedelta(days=9+k%5)
Bought After | =num SUMIFS([Purchases.Quantity],[Purchases.Item],{Item},[Purchases.Date],">"&{Counted On#})
Sent Back | =num SUMIFS([Returns.Quantity],[Returns.Item],{Item},[Returns.Date],">"&{Counted On#})
In Hand | =num {Counted#}+{Bought After#}-{Sent Back#}
Buy Again At | num ~ 5-15/5
To Buy | =text IF(AND({Buy Again At}<>"",{In Hand#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=14, rows=600, colours=[('To Buy', '{To Buy}<>""', RED)]),
        people('Suppliers', 'From whom you buy. What you still have to pay fills in by itself.', '''
Supplier | text ~ @suppliers
Phone | phone
Old Balance | money ~ py:[1500,0,0][k]
Bought | =money SUMIFS([Purchases.Amount],[Purchases.Supplier],{Supplier})
Paid | =money SUMIFS([Payments.Amount],[Payments.Supplier],{Supplier})
Taken Off | =money SUMIFS([Returns.Taken Off],[Returns.Supplier],{Supplier})
Balance | =money {Old Balance#}+{Bought#}-{Paid#}-{Taken Off#}
Notes | note''', sample=3, rows=60, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Purchases', 'One row for each batch that comes in. The Dashboard shows which batch ends next.', f'''
Date | date
Supplier | ref Suppliers
Item | ref Stock ~ each
Batch No | text ~ py:'B'+str(4101+k*37)
Use Before | date ~ py:today+dt.timedelta(days=[-4,12,38,71,130][k//8]) if k%8==0 and k<40 else row['Date']+dt.timedelta(days=[390,420,560,700,440][k%5]+k%23)
Quantity | num ~ 5-40/5
Rate | rate ~ 20-140/2
Amount | =money {{Quantity#}}*{{Rate#}}
Sold Out | list Yes or No ~ py:'Yes' if k<34 and k%8 else None
Days Left | {DAYS}
Sort | =num IF({{Days Left}}="","",{{Use Before#}}+{{ROW}}/10000)
Notes | note''', sample=60, rows=1500, example=True,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=90)', AMBER)]),
        log('Returns', 'Goods you send back, and whether the supplier has taken the money off your bill.', '''
Date | date
Supplier | ref Suppliers ~ each
Item | ref Stock ~ each
Batch No | text ~ py:'B'+str(3204+k*41)
Quantity | num ~ 2-9
Money Expected | money ~ 100-600/10
Taken Off | money ~ py:row['Money Expected'] if k<5 else None
Still To Come | =money {Money Expected#}-{Taken Off#}
Notes | note''', sample=8, rows=300, colours=[('Still To Come', 'N({Still To Come})>0', AMBER)]),
        log('Payments', 'What you paid to your suppliers.', '''
Date | date
Supplier | ref Suppliers ~ each
Amount | money ~ 4000-9000/500
Paid By | list Paid By ~ UPI, Bank, Cheque
Notes | note''', sample=17, rows=500),
        log('Asked For', 'What customers asked for and you did not have. Call them when it is there.', '''
Date | date
What They Want | text ~ py:['Walking stick','Knee cap','Baby soap','Steam machine'][k%4]
Customer | text
Phone | phone
Told Them | list Yes or No ~ py:'Yes' if k<9 else None
Open | =num IF(IS({Told Them}|Yes),0,1)''', sample=12, rows=300),
        _expenses(sample=26),
        by_month('Your twelve months side by side.', ('Sales', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Purchases', 'money', 'MSUM([Purchases.Amount]|[Purchases.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Sales}-{Purchases}-{Expenses}'), ('Paid', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'))],
    dashboard=dict(
        cards=[('Sales this month', 'money', 'MSUM([Day Book.Total Sales]|[Day Book.Date])'), ('Batches that end in 90 days', 'num', 'COUNTIFS([Purchases.Days Left],">0",[Purchases.Days Left],"<=90")', 'amber'),
               ('Last day is over: take off the shelf', 'num', 'COUNTIF([Purchases.Days Left],"<=0")', 'red'), ('Items to buy now', 'num', 'COUNTIF([Stock.To Buy],W(BUY))', 'red'),
               ('Still to pay to suppliers', 'money', 'SUM([Suppliers.Balance])', 'amber'), ('Money to come for returns', 'money', 'SUM([Returns.Still To Come])', 'amber')],
        top=('Which batch ends next?', 'Purchases', 'Sort', 'small', ['Item', 'Batch No', 'Use Before', 'Days Left', 'Supplier', 'Quantity']),
        months=['Sales', 'Purchases', 'Expenses', 'Left'], chart=['Sales', 'Purchases'], group=('From whom you buy most', 'Purchases', 'Supplier', 'Amount', 'Date')),
    example='Purchases',
    steps=['Write every item once on the Stock tab, with its rack.', 'When goods come in, write one row for each batch, with the last date on the box.',
           'Every morning look at the Dashboard: the batches that end next stand at the top.'],
    help={'Use Before': 'The last date on the box. When only month and year are printed, type the last day of that month.', 'Sold Out': 'Choose Yes when nothing of this batch is left.',
          'Taken Off': 'What the supplier has already taken off your bill.', 'Rack': 'Where it stands, like B2.'})

PACK = (SHOPS, 'Medical Shop', 'Stock And Expiry Date', 'small medical shop owners who note batches and last dates by hand',
        'A box whose last date is over is found only when a customer holds it in the hand, and by then the supplier does not take it back.',
        ['Stock', 'Suppliers', 'Purchases', 'Returns', 'Asked For'], ['medical shop', 'expiry date list', 'batch register', 'pharmacy stock', 'medicine stock'],
        ('medical', 'expiry', 'batches', 'pharmacy'))
