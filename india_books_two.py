"""V4-C-2: the second eight Indian workbooks (see india_books.py for how a line is written)."""
import datetime as dt

from india_kit import by_month, log, months, people, slip
from india_books import AMBER, GREEN, ORDER, PAID_BY, RED, _expenses

PARLOUR = dict(
    key='parlour', title='Beauty Parlour Appointment Book', shop='Roopa Beauty Parlour', accent='#A21CAF', first_month=4,
    who='For beauty parlours and small salons that note appointments on paper.',
    lists={'Status': ['Booked', 'Done', 'Did not come', 'Cancelled'], 'Paid By': PAID_BY, 'Expense Type': ['Products', 'Rent', 'Electricity', 'Staff', 'Tea and small costs', 'Other']},
    pools={'services': ['Haircut', 'Facial', 'Eyebrows', 'Hair colour', 'Bridal make-up', 'Mehendi', 'Manicure', 'Hair spa'], 'staff': ['Roopa', 'Sana', 'Jyothi'],
           'products': ['Face cream', 'Hair colour black', 'Shampoo 1 litre', 'Wax tin', 'Mehendi cones', 'Tissue box']},
    tabs=[
        people('Services', 'What you offer, with price and minutes.', '''
Service | text ~ @services
Price | rate ~ py:[250,700,50,900,6000,400,350,800][k]
Minutes | num ~ py:[30,60,10,90,180,45,40,60][k]
Done This Year | =num COUNTIFS([Appointments.Service],{Service},[Appointments.Counts],1,[Appointments.Date],">="&START)''', sample=8, rows=60),
        people('Staff', 'Who works here, and the share you agreed on. Type 0 when there is no share.', '''
Staff Name | text ~ @staff
Phone | phone
Share Percent | pct ~ py:[0,20,20][k]
Work This Month | =money SUMIFS([Appointments.Income],[Appointments.Staff Name],{Staff Name},[Appointments.Date],">="&SHOWN,[Appointments.Date],"<"&EDATE(SHOWN,1))
Share | =money ROUND({Work This Month#}*{Share Percent#}/100,0)''', sample=3, rows=20),
        people('Customers', 'Your customers. Visits and money fill in by themselves.', '''
Customer | text ~ py:[p for p in PEOPLE if p.split()[0] in ('Lakshmi','Sunita','Mary','Padma','Farida','Kavita','Deepa','Sita','Nandini','Bhavani','Meena')][k%11]
Phone | phone
Birthday | date ~ py:dt.date(1985+k,1+(k*5)%12,3+k*2)
Visits | =num COUNTIFS([Appointments.Customer],{Customer},[Appointments.Counts],1)
Money Spent | =money SUMIFS([Appointments.Income],[Appointments.Customer],{Customer})
Notes | note ~ py:['Dry skin, no strong soap','Likes Sana','Always late by 10 minutes'][k%3]''', sample=11),
        log('Appointments', 'One row for each visit. The next ones stand on the Dashboard.', '''
Date | date ~ py:start+dt.timedelta(days=(days-1)*k//150) if k<150 else today+dt.timedelta(days=(k-150)//2)
Time | text ~ py:['10:00','11:30','13:00','15:30','17:00','18:30'][k%6]
Customer | ref Customers
Service | ref Services
Staff Name | ref Staff
Other Price | rate ~ none
Price | =money IF({Other Price}="",LOOK({Service}|Services|Price),{Other Price#})
Status | list Status ~ py:'Booked' if row['Date']>=today else ['Done','Done','Done','Done','Did not come'][k%5]
Paid By | list Paid By ~ py:None if row['Date']>=today else ['Cash','UPI'][k%2]
Counts | =num IF(IS({Status}|Done),1,0)
Income | =money {Price#}*{Counts#}
Days Left | =num IF(IS({Status}|Booked),{Date#}-TODAY(),"")
Sort | =num IF(AND(IS({Status}|Booked),{Date#}>=TODAY()),{Date#}+{ROW}/10000,"")''', sample=158,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=1)', AMBER)]),
        people('Products', 'Creams and colours on the shelf. The tab says what to buy.', '''
Product | text ~ @products
Counted | num ~ 1-9
Buy Again At | num ~ 2-4
To Buy | =text IF(AND({Buy Again At}<>"",{Counted#}<={Buy Again At#}),W(BUY),"")
Notes | note''', sample=6, colours=[('To Buy', '{To Buy}<>""', RED)]),
        _expenses(sample=22),
        by_month('Your twelve months side by side.', ('Income', 'money', 'MSUM([Appointments.Income]|[Appointments.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Income}-{Expenses}'), ('Visits', 'num', 'MSUM([Appointments.Counts]|[Appointments.Date])'))],
    dashboard=dict(
        cards=[('Appointments today', 'num', 'COUNTIFS([Appointments.Date],TODAY(),[Appointments.Days Left],0)', 'amber'), ('Income this month', 'money', 'MSUM([Appointments.Income]|[Appointments.Date])'), ('Visits this month', 'num', 'MSUM([Appointments.Counts]|[Appointments.Date])'),
               ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Products to buy', 'num', 'COUNTIF([Products.To Buy],W(BUY))', 'red'), ('Share for the staff this month', 'money', 'SUM([Staff.Share])')],
        top=('Who comes next?', 'Appointments', 'Sort', 'small', ['Date', 'Time', 'Customer', 'Service', 'Staff Name', 'Price']),
        months=['Income', 'Expenses', 'Left', 'Visits'], chart=['Income', 'Expenses'], group=('Which service brings the money', 'Appointments', 'Service', 'Income', 'Date')),
    example='Appointments',
    steps=['Write your services with prices, then staff and customers.', 'Every appointment is one row. After the visit change the status to Done.', 'Once a week count the products and buy what is red.'],
    help={'Other Price': 'Leave empty for the usual price.', 'Counts': 'Fills in by itself: 1 when the visit is done.'})

TAXI = dict(
    key='taxi', title='Taxi And Auto Trip Book', shop='Sri Sai Travels', accent='#A16207', first_month=4,
    who='For drivers and owners of taxis, autos and small goods vehicles.',
    settings=[('Service after so many km', 'num', 5000)],
    lists={'Paid By': PAID_BY, 'Trip Type': ['Local', 'Outstation', 'Airport', 'School', 'Goods', 'App ride'], 'Paper': ['Insurance', 'Pollution check', 'Fitness', 'Permit', 'Road tax', 'Driving licence'],
           'Expense Type': ['Toll and parking', 'Driver pay', 'Washing', 'Repair', 'Tyres', 'Loan part', 'Other']},
    pools={'cars': ['Auto 1', 'Car 1', 'Car 2'], 'drivers': ['Ravi Kumar', 'Imran Shaik', 'Gopal Das'], 'from': ['Station', 'Airport', 'Bus stand', 'Hospital', 'Tech Park'], 'to': ['City centre', 'Temple', 'Airport', 'College', 'Lake Road'],
           'work': ['Oil change', 'Brake pads', 'Air filter', 'General service']},
    tabs=[
        people('Vehicles', 'Every vehicle once. Km, income and costs fill in by themselves.', '''
Vehicle | text ~ @cars
Number Plate | text ~ py:['TS 00 AA 0001','TS 00 AA 0002','TS 00 AA 0003'][k]
Km At The Start | num ~ py:[41000,68000,22000][k]
Km Now | =num MAX({Km At The Start#},{Km At The Start#}+SUMIFS([Trips.Km],[Trips.Vehicle],{Vehicle}))
Income | =money SUMIFS([Trips.Total],[Trips.Vehicle],{Vehicle})
Fuel | =money SUMIFS([Fuel.Amount],[Fuel.Vehicle],{Vehicle})
Service | =money SUMIFS([Service.Amount],[Service.Vehicle],{Vehicle})
Other Costs | =money SUMIFS([Expenses.Amount],[Expenses.Vehicle],{Vehicle})
Left | =money {Income#}-{Fuel#}-{Service#}-{Other Costs#}
Km For One Litre | =rate IF(SUMIFS([Fuel.Litres],[Fuel.Vehicle],{Vehicle})<=0,0,ROUND(SUMIFS([Trips.Km],[Trips.Vehicle],{Vehicle})/SUMIFS([Fuel.Litres],[Fuel.Vehicle],{Vehicle}),1))
Km Since Service | =num SUMIFS([Trips.Km],[Trips.Vehicle],{Vehicle},[Trips.Date],">"&{Last Service#})
Last Service | date ~ py:today-dt.timedelta(days=[210,60,30][k])
Service Now | =text IF(AND({Last Service#}>0,{Km Since Service#}>=SET(Service after so many km)),W(SERVICE),"")''', sample=3, rows=20, colours=[('Left', 'N({Left})<0', RED), ('Service Now', '{Service Now}<>""', RED)]),
        log('Trips', 'One row for each trip, or one row for the whole day.', '''
Date | date
Vehicle | ref Vehicles ~ py:['Car 1','Auto 1','Car 2'][k%3]
Driver | text ~ @drivers
Trip Type | list Trip Type
From | text ~ @from
To | text ~ py:rng.choice(['Guntur','Warangal','Tirupati'] if row['Trip Type']=='Outstation' else [t for t in pool['to'] if t!=row['From']])
Km | num ~ py:rng.randrange(150,320,10) if row['Trip Type']=='Outstation' else rng.randrange(20,92,2)
Fare | money ~ py:row['Km']*18
Extra | money ~ some30:50-300/50
Total | =money {Fare#}+{Extra#}
Paid By | list Paid By ~ Cash, UPI, UPI
Still To Pay | money ~ py:row['Km']*18 if k in (57,63,68) else None''', sample=70, colours=[('Still To Pay', 'N({Still To Pay})>0', RED)]),
        log('Fuel', 'Every time you fill petrol, diesel or gas.', '''
Date | date
Vehicle | ref Vehicles ~ py:['Car 1','Auto 1','Car 2'][k%3]
Litres | num ~ 15-32
Rate | rate ~ 95-95
Amount | =money {Litres#}*{Rate#}
Notes | note''', sample=34),
        log('Service', 'Repairs and service of every vehicle.', '''
Date | date
Vehicle | ref Vehicles
Work Done | text ~ @work
Km Now | num ~ 42000-69000/500
Amount | money ~ 600-3500/100
Notes | note''', sample=8),
        people('Papers', 'Insurance, pollution check and the others, with their last day.', '''
Vehicle | ref Vehicles ~ py:['Auto 1','Auto 1','Car 1','Car 1','Car 2','Car 2'][k]
Paper | list Paper ~ py:['Insurance','Pollution check','Insurance','Fitness','Permit','Pollution check'][k]
Valid Till | date ~ py:today+dt.timedelta(days=[12,95,160,-3,240,31][k])
Days Left | =num IF({Valid Till#}=0,"",{Valid Till#}-TODAY())
Sort | =num IF({Valid Till#}=0,"",{Valid Till#}+{ROW}/10000)
Notes | note''', sample=6, rows=60, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=15)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=45)', AMBER)]),
        log('Expenses', 'Money that goes out: one row for each cost.', '''
Date | date
Vehicle | ref Vehicles
Expense Type | list Expense Type
Details | text ~ for Expense Type
Amount | money ~ 100-1500/50
Notes | note''', sample=26),
        by_month('Your twelve months side by side.', ('Income', 'money', 'MSUM([Trips.Total]|[Trips.Date])'), ('Fuel', 'money', 'MSUM([Fuel.Amount]|[Fuel.Date])'),
                 ('Other Costs', 'money', 'MSUM([Service.Amount]|[Service.Date])+MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Income}-{Fuel}-{Other Costs}'), ('Km', 'num', 'MSUM([Trips.Km]|[Trips.Date])'))],
    dashboard=dict(
        cards=[('Income this month', 'money', 'MSUM([Trips.Total]|[Trips.Date])'), ('Fuel this month', 'money', 'MSUM([Fuel.Amount]|[Fuel.Date])'), ('Km this month', 'num', 'MSUM([Trips.Km]|[Trips.Date])'),
               ('Papers that end in 30 days', 'num', 'COUNTIF([Papers.Days Left],"<=30")', 'red'), ('Vehicles that need service', 'num', 'COUNTIF([Vehicles.Service Now],W(SERVICE))', 'red'), ('Still to come', 'money', 'SUM([Trips.Still To Pay])', 'amber')],
        top=('Which paper ends next?', 'Papers', 'Sort', 'small', ['Vehicle', 'Paper', 'Valid Till', 'Days Left']),
        months=['Income', 'Fuel', 'Other Costs', 'Left'], chart=['Income', 'Fuel'], group=('Which trips bring the money', 'Trips', 'Trip Type', 'Total', 'Date')),
    example='Trips',
    steps=['Write every vehicle once with its km today and the day of the last service.', 'Every evening: the trips, and the fuel when you filled it.', 'Write the last day of every paper. The Dashboard shows which one ends next.'],
    help={'Still To Pay': 'Only when the customer pays later. Empty it when the money has come.', 'Km Now': 'The km of the vehicle.'})

MILK = dict(
    key='milk', title='Milk Collection Book', shop='Gokul Milk Point', accent='#0369A1', first_month=4,
    who='For milk collection points and dairies that pay farmers by litre, fat and SNF.',
    settings=[('Rupees for each fat point', 'rate', None), ('Rupees for each SNF point', 'rate', None)], settings_shown={'Rupees for each fat point': 6, 'Rupees for each SNF point': 1},
    lists={'Time': ['Morning', 'Evening'], 'Animal': ['Buffalo', 'Cow', 'Both'], 'Paid By': PAID_BY, 'Given As': ['Money', 'Cattle feed', 'Medicine for animals', 'Other'], 'Expense Type': ['Transport', 'Ice and cooling', 'Helper', 'Cans', 'Rent', 'Other']},
    pools={'villages': ['Rampur', 'Kothapalli', 'Lingapur'], 'buyers': ['Town dairy', 'Tea shops', 'Sweet shop']},
    tabs=[
        people('Farmers', 'Every farmer once. Milk, money and advances fill in by themselves.', '''
Farmer | text
Village | text ~ @villages
Phone | phone
Animal | list Animal ~ Buffalo, Buffalo, Cow
Old Balance | money ~ none
Litres | =rate SUMIFS([Collection.Litres],[Collection.Farmer],{Farmer})
Milk Money | =money SUMIFS([Collection.Amount],[Collection.Farmer],{Farmer})
Advances | =money SUMIFS([Advances.Amount],[Advances.Farmer],{Farmer})
Paid | =money SUMIFS([Payments.Amount],[Payments.Farmer],{Farmer})
Balance | =money {Old Balance#}+{Milk Money#}-{Advances#}-{Paid#}
''' + ORDER, sample=10, colours=[('Balance', 'N({Balance})<0', RED)]),
        log('Collection', 'One row for each can: litres, fat and SNF. The rate fills in by itself.', '''
Date | date ~ py:today-dt.timedelta(days=(199-k)//20)
Time | list Time ~ py:['Morning','Evening'][k//10%2]
Farmer | ref Farmers ~ py:PEOPLE[k%10]
Litres | num ~ py:rng.randrange(20,90)/10
Fat | num ~ py:rng.randrange(38,72)/10
SNF | num ~ py:rng.randrange(82,92)/10
Other Rate | rate ~ none
Rate | =rate IF({Other Rate}="",ROUND({Fat#}*SET(Rupees for each fat point)+{SNF#}*SET(Rupees for each SNF point),2),{Other Rate#})
Amount | =money ROUND({Litres#}*{Rate#},2)''', rows=1200, sample=200),
        log('Advances', 'Money or feed that a farmer has already received.', '''
Date | date ~ py:today-dt.timedelta(days=9-k)
Farmer | ref Farmers
Given As | list Given As ~ Money, Cattle feed
Amount | money ~ 200-600/100
Notes | note''', sample=6),
        log('Payments', 'What you paid to the farmers.', '''
Date | date ~ py:today-dt.timedelta(days=4)
Farmer | ref Farmers ~ py:PEOPLE[k]
Amount | money ~ 800-1800/100
Paid By | list Paid By ~ Cash, UPI, Bank
Notes | note''', sample=7),
        log('Milk Sales', 'Milk that you sell, and what is still to come.', '''
Date | date ~ py:today-dt.timedelta(days=9-k//3)
Buyer | text ~ @buyers!
Litres | num ~ 15-45
Rate | rate ~ 52-60
Amount | =money {Litres#}*{Rate#}
Received | money ~ py:row['Litres']*row['Rate'] if k%4 else None
Balance | =money {Amount#}-{Received#}''', sample=30, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        _expenses(sample=18),
        slip('Farmer Slip', 'Choose a farmer. Print the page or send a photo of it.', 'Farmers.Farmer', 'Milk slip',
             [('Village', 'text', 'Village'), ('Litres', 'rate', 'Litres'), ('Milk Money', 'rate', 'Milk Money'), ('Advances', 'rate', 'Advances'), ('Paid', 'rate', 'Paid'), ('Balance', 'rate', 'Balance')]),
        by_month('Your twelve months side by side.', ('Litres', 'num', 'MSUM([Collection.Litres]|[Collection.Date])'), ('Milk Money', 'money', 'MSUM([Collection.Amount]|[Collection.Date])'),
                 ('Milk Sales', 'money', 'MSUM([Milk Sales.Amount]|[Milk Sales.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Milk Sales}-{Milk Money}-{Expenses}'))],
    dashboard=dict(
        cards=[('Litres today', 'num', 'SUMIFS([Collection.Litres],[Collection.Date],TODAY())'), ('Litres this month', 'num', 'MSUM([Collection.Litres]|[Collection.Date])'), ('Milk money this month', 'money', 'MSUM([Collection.Amount]|[Collection.Date])'),
               ('To pay to farmers', 'money', 'SUMIF([Farmers.Balance],">0")', 'amber'), ('Milk sold this month', 'money', 'MSUM([Milk Sales.Amount]|[Milk Sales.Date])'), ('Buyers still to pay', 'money', 'SUM([Milk Sales.Balance])', 'red')],
        top=('Which farmers have to be paid?', 'Farmers', 'Sort', 'large', ['Farmer', 'Village', 'Litres', 'Milk Money', 'Advances', 'Balance']),
        months=['Litres', 'Milk Money', 'Milk Sales', 'Expenses', 'Left'], chart=['Milk Money', 'Milk Sales'], group=('Who brings the most milk', 'Collection', 'Farmer', 'Litres', 'Date')),
    example='Collection',
    steps=['Type your rate for each fat point and each SNF point on the Settings tab. They are yours, not ours.', 'Morning and evening: one row for each can.', 'There is room for 1,200 cans: that is one month with 20 farmers. For each new month save a new copy and carry the balances over.'],
    help={'Other Rate': 'Leave empty to use fat and SNF, or type a fixed rate for this can.', 'Fat': 'Type the number of the machine, like 6.2.', 'SNF': 'Type the number of the machine, like 8.6.'})

FARM = dict(
    key='farm', title='Farm Diary By Field And Season', shop='Our Farm', accent='#4D7C0F', first_month=6,
    who='For farmers who want to know what each field and each crop has really brought.',
    lists={'Season': ['Kharif', 'Rabi', 'Summer', 'Whole year'], 'Work Type': ['Seeds', 'Fertiliser', 'Spray', 'Workers', 'Tractor', 'Water and current', 'Transport', 'Land rent', 'Other'], 'Paid By': PAID_BY,
           'Weather': ['Sunny', 'Cloudy', 'Light rain', 'Heavy rain', 'Wind']},
    pools={'fields': ['Home field', 'Canal field', 'Hill field'], 'soil': ['Black soil', 'Red soil', 'Sandy'], 'saw': ['Leaves are yellow at the edge', 'Good growth', 'Some insects', 'Water stands in the corner'], 'did': ['Watered', 'Weeding', 'Sprayed in the evening', 'Opened the canal'],
           'buyers': ['Market yard', 'Rice mill', 'Village trader']},
    tabs=[
        people('Fields', 'Every field once.', '''
Field | text ~ @fields
Acres | num ~ py:[2,3,1.5][k]
Soil | text ~ @soil
Water From | text ~ py:['Borewell','Canal','Rain'][k]
Notes | note''', sample=3, rows=30),
        people('Crops', 'One row for each crop in a season. Cost, sale and what is left fill in by themselves.', '''
Crop | text ~ py:['Paddy, Kharif','Cotton, Kharif','Groundnut, Rabi','Vegetables, Rabi'][k]
Field | ref Fields ~ py:['Canal field','Home field','Canal field','Hill field'][k]
Season | list Season ~ py:['Kharif','Kharif','Rabi','Rabi'][k]
Acres | num ~ py:[3,2,3,1.5][k]
Sown On | date ~ py:[dt.date(book.year,6,20),dt.date(book.year,6,28),dt.date(book.year,11,8),dt.date(book.year,11,20)][k]
Harvest On | date ~ py:[dt.date(book.year,11,2),dt.date(book.year,12,5),dt.date(book.year+1,3,1),dt.date(book.year+1,1,25)][k]
Cost | =money SUMIFS([Costs.Amount],[Costs.Crop],{Crop})
Sale | =money SUMIFS([Sales.Amount],[Sales.Crop],{Crop})
Left | =money {Sale#}-{Cost#}
Left For One Acre | =money IF({Acres#}<=0,0,ROUND({Left#}/{Acres#},0))
Days To Harvest | =num IF(OR({Harvest On#}=0,{Harvest On#}<TODAY()),"",{Harvest On#}-TODAY())
Sort | =num IF({Cost#}+{Sale#}=0,"",{Left#}-{ROW}/10000000)''', sample=4, rows=60, colours=[('Left', 'N({Left})<0', RED)]),
        log('Costs', 'Everything you spend on a crop: seeds, workers, tractor and more.', '''
Date | date ~ py:start+dt.timedelta(days=10+k*4)
Crop | ref Crops ~ py:'Cotton, Kharif' if k%2 and k<34 else 'Paddy, Kharif' if k<34 else ['Groundnut, Rabi','Vegetables, Rabi'][k%2]
Work Type | list Work Type ~ py:['Seeds','Tractor','Workers','Fertiliser','Workers','Spray','Water and current','Workers'][k//2%8]
Details | text ~ for Work Type
Workers | num ~ py:rng.randrange(2,8) if row['Work Type']=='Workers' else None
Amount | money ~ 600-4200/100
Paid By | list Paid By ~ Cash, Cash, UPI''', sample=44),
        log('Sales', 'What you sold, to whom, and what is still to come.', '''
Date | date ~ py:today-dt.timedelta(days=45-k*6)
Crop | ref Crops ~ py:['Paddy, Kharif','Cotton, Kharif'][k%2]
Buyer | text ~ @buyers
Quintals | num ~ py:[22,6,20,5,14,4][k]
Rate For One Quintal | rate ~ py:[2300,7100][k%2]
Amount | =money {Quintals#}*{Rate For One Quintal#}
Received | money ~ py:None if k==5 else row['Quintals']*row['Rate For One Quintal']
Balance | =money {Amount#}-{Received#}''', sample=6, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Diary', 'What you saw and what you did. Next year it is worth gold.', '''
Date | date
Field | ref Fields
Weather | list Weather
What I Saw | text ~ @saw
What I Did | text ~ @did
Next Step On | date ~ +3-10''', sample=20, colours=[('Next Step On', 'AND(N({Next Step On})>0,N({Next Step On})=TODAY())', AMBER)]),
        log('Workers', 'Days and pay of your workers, when you want it by name.', '''
Date | date
Name | text
Work | text ~ @did
Days | num ~ 1-3
Pay For One Day | rate ~ 400-500/50
Amount | =money {Days#}*{Pay For One Day#}
Paid | money ~ py:row['Days']*row['Pay For One Day'] if k%5 else None
Balance | =money {Amount#}-{Paid#}''', sample=20, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        by_month('Your twelve months side by side.', ('Sale', 'money', 'MSUM([Sales.Amount]|[Sales.Date])'), ('Cost', 'money', 'MSUM([Costs.Amount]|[Costs.Date])'), ('Left', 'money', '{Sale}-{Cost}'), ('Diary', 'num', 'MCOUNT([Diary.Date])'))],
    dashboard=dict(
        cards=[('Cost of the whole year', 'money', 'SUM([Crops.Cost])'), ('Sale of the whole year', 'money', 'SUM([Crops.Sale])'), ('Left', 'money', 'SUM([Crops.Left])'),
               ('Buyers still to pay', 'money', 'SUM([Sales.Balance])', 'amber'), ('Workers still to be paid', 'money', 'SUM([Workers.Balance])', 'amber'), ('Days to the next harvest', 'num', 'IF(COUNT([Crops.Days To Harvest])=0,0,MIN([Crops.Days To Harvest]))')],
        top=('What did each crop bring?', 'Crops', 'Sort', 'large', ['Crop', 'Field', 'Cost', 'Sale', 'Left', 'Left For One Acre']),
        months=['Sale', 'Cost', 'Left', 'Diary'], chart=['Sale', 'Cost'], group=('Where the costs go', 'Costs', 'Work Type', 'Amount', 'Date')),
    example='Costs',
    steps=['Write your fields, then one row for each crop of a season, for example: Paddy, Kharif.', 'Write every cost with its crop. Pay of workers for a crop belongs on the Costs tab too.', 'After the sale the Crops tab shows what is left for one acre.'],
    help={'Workers': 'How many people worked that day.', 'Quintals': 'Type the weight in quintals. One quintal is 100 kg.', 'Work': 'What the worker did.', 'Name': 'The name of the worker.'})

STAFF = dict(
    key='staff', title='Staff Attendance And Wages Book', shop='Ganesh Stores', accent='#4338CA', first_month=4,
    who='For shops, workshops and houses with up to 50 workers.',
    settings=[('Days counted in one month', 'num', 30), ('Days off with pay in one month', 'num', 0)], settings_shown={'Days off with pay in one month': 2},
    lists={'Pay Type': ['For a month', 'For a day'], 'Day Off': ['Full day', 'Half day'], 'Reason': ['Not well', 'Family work', 'Festival', 'No message', 'Village', 'Other'], 'Paid By': PAID_BY},
    pools={'work': ['Sales', 'Packing', 'Delivery', 'Cook', 'Tailor', 'Cleaning']},
    tabs=[
        people('Staff', 'Every worker once, with the pay you agreed on.', '''
Name | text
Phone | phone
Work | text ~ @work
Joined On | date ~ py:start-dt.timedelta(days=100+k*40)
Left On | date ~ none
Pay Type | list Pay Type ~ py:'For a day' if k in (3,6) else 'For a month'
Pay | money ~ py:600 if k in (3,6) else 11000+k*500
Notes | note''', sample=8, rows=50),
        people('Wages', 'The wages of the month chosen on the Dashboard. You type nothing here.', '''
Name | =text ^Staff.Name
Pay Type | =text LOOKT({Name}|Staff|Pay Type)
Pay For One Day | =money IF(IS({Pay Type}|For a day),LOOK({Name}|Staff|Pay),IF(SET(Days counted in one month)<=0,0,LOOK({Name}|Staff|Pay)/SET(Days counted in one month)))
Days Off | =rate SUMIFS([Days Off.Days],[Days Off.Name],{Name},[Days Off.Date],">="&SHOWN,[Days Off.Date],"<"&EDATE(SHOWN,1))
Days Here | =num IF(AND(LOOK({Name}|Staff|Joined On)<=SHOWN,OR(LOOK({Name}|Staff|Left On)=0,LOOK({Name}|Staff|Left On)>=EDATE(SHOWN,1)-1)),SET(Days counted in one month),MIN(SET(Days counted in one month),MAX(0,MIN(EDATE(SHOWN,1),IF(LOOK({Name}|Staff|Left On)=0,EDATE(SHOWN,1),LOOK({Name}|Staff|Left On)+1))-MAX(SHOWN,LOOK({Name}|Staff|Joined On)))))
Paid Days | =rate MAX(0,{Days Here#}-MAX(0,{Days Off#}-SET(Days off with pay in one month)))
Wage | =money ROUND({Paid Days#}*{Pay For One Day#},0)
Extra Work | =money SUMIFS([Extra Work.Amount],[Extra Work.Name],{Name},[Extra Work.Date],">="&SHOWN,[Extra Work.Date],"<"&EDATE(SHOWN,1))
Advances | =money SUMIFS([Advances.Amount],[Advances.Name],{Name},[Advances.Date],">="&SHOWN,[Advances.Date],"<"&EDATE(SHOWN,1))
Paid | =money SUMIFS([Paid Wages.Amount],[Paid Wages.Name],{Name},[Paid Wages.Month Number],MONTH(SHOWN))
Balance | =money {Wage#}+{Extra Work#}-{Advances#}-{Paid#}
Sort | =num IF({Balance#}<=0,"",{Balance#}-{ROW}/10000000)''', rows=50, colours=[('Balance', 'N({Balance})<0', RED)]),
        log('Days Off', 'Write only who did not come. All other days count as worked.', '''
Date | date
Name | ref Staff
Day Off | list Day Off ~ Full day, Full day, Half day
Reason | list Reason
Days | =rate IF(IS({Day Off}|Half day),0.5,1)
Notes | note''', sample=44),
        log('Extra Work', 'Hours after the normal time, with the rate you agreed on.', '''
Date | date
Name | ref Staff
Hours | num ~ 1-4
Rate For One Hour | rate ~ 60-80/10
Amount | =money {Hours#}*{Rate For One Hour#}
Notes | note''', sample=22),
        log('Advances', 'Money that a worker took before the pay day.', '''
Date | date
Name | ref Staff
Amount | money ~ 500-2000/500
Paid By | list Paid By ~ Cash, UPI
Notes | note''', sample=20),
        log('Paid Wages', 'What you paid, and for which month.', '''
Date | date ~ py:min(today,start+dt.timedelta(days=30+(k//8)*30))
Name | ref Staff ~ py:PEOPLE[k%8]
For Month | month ~ py:['April','May','June','July','August','September','October','November'][k//8]
Amount | money ~ 9000-12000/500
Paid By | list Paid By ~ Cash, UPI, Bank
Month Number | =num MNUM({For Month})''', sample=64),
        months('Days Off By Month', 'Who was away how many days in each month.', 'Staff', 'SUMIFS([Days Off.Days],[Days Off.Name],{NAME},[Days Off.Date],">="&MS,[Days Off.Date],"<"&ME)', kind='rate', rows=50),
        slip('Wage Slip', 'Choose a name. Print the page or send a photo of it.', 'Wages.Name', 'Wage slip',
             [('Pay For One Day', 'rate', 'Pay For One Day'), ('Days Off', 'rate', 'Days Off'), ('Paid Days', 'rate', 'Paid Days'), ('Wage', 'rate', 'Wage'), ('Extra Work', 'rate', 'Extra Work'), ('Advances', 'rate', 'Advances'), ('Paid', 'rate', 'Paid'), ('Balance', 'rate', 'Balance')]),
        by_month('Your twelve months side by side.', ('Paid Wages', 'money', 'MSUM([Paid Wages.Amount]|[Paid Wages.Date])'), ('Advances', 'money', 'MSUM([Advances.Amount]|[Advances.Date])'),
                 ('Together', 'money', '{Paid Wages}+{Advances}'), ('Days Off', 'num', 'MSUM([Days Off.Days]|[Days Off.Date])'), ('Extra Hours', 'num', 'MSUM([Extra Work.Hours]|[Extra Work.Date])'))],
    dashboard=dict(
        cards=[('Wages of this month', 'money', 'SUM([Wages.Wage])+SUM([Wages.Extra Work])'), ('Still to pay for this month', 'money', 'SUMIF([Wages.Balance],">0")', 'amber'), ('Advances this month', 'money', 'MSUM([Advances.Amount]|[Advances.Date])'),
               ('Away today', 'num', 'COUNTIFS([Days Off.Date],TODAY())', 'amber'), ('Days off this month', 'num', 'MSUM([Days Off.Days]|[Days Off.Date])'), ('Workers', 'num', 'COUNTA([Staff.Name])-COUNT([Staff.Left On])')],
        top=('Whose wages are still to be paid?', 'Wages', 'Sort', 'large', ['Name', 'Days Off', 'Paid Days', 'Wage', 'Advances', 'Balance']),
        months=['Paid Wages', 'Advances', 'Together', 'Days Off', 'Extra Hours'], chart=['Paid Wages', 'Advances'], group=('Why people are away', 'Days Off', 'Reason', None, 'Date')),
    holidays=True, example='Days Off',
    steps=['On the Settings tab type how many days your month counts, and how many days off you pay. These are your own rules.', 'Write only who did not come, extra hours and advances.', 'Choose the month on the Dashboard. The Wages tab and the wage slip fill in by themselves.'],
    help={'Days Here': 'All days of the month, or fewer when the worker joined or left in it.', 'Left On': 'Only when the worker stops.', 'Pay': 'The pay for a month or for a day, as you chose before it.', 'Month Number': 'Fills in by itself. The Wages tab needs it.', 'Paid Days': 'Days of the month minus the days off that are not paid.'})

TEMPLE = dict(
    key='temple', title='Festival And Temple Committee Book', shop='Sri Ganesh Utsav Committee', accent='#EA580C', first_month=4,
    who='For festival, temple and event committees that collect money and must show where it went.',
    settings=[('Money in hand from last year', 'money', None)], settings_shown={'Money in hand from last year': 8500},
    lists={'Collected For': ['Festival', 'Food for all', 'Building work', 'Daily prayer', 'Other'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'], 'Status': ['Open', 'Work going on', 'Done'],
           'Cost Type': ['Idol', 'Decoration', 'Lights and sound', 'Food', 'Priest', 'Printing', 'Tent and chairs', 'Transport', 'Permission and safety', 'Other']},
    pools={'streets': ['Temple Street', 'Main Road', 'Lake Road', 'School Lane'],
           'fits': {'Food': 'Rice and dal', 'Rice and dal': 'Cook', 'Idol': 'Clay idol', 'Clay idol': 'Idol maker'}, 'things': ['Rice', 'Oil', 'Ghee', 'Flowers', 'Water bottles'], 'duty': ['Collect from Lake Road', 'Talk to the tent house', 'Buy vegetables', 'Queue and safety', 'Clean the place', 'Print the accounts']},
    tabs=[
        people('Donors', 'People who give or have promised. What is still to come fills in by itself.', '''
Donor | text
Street | text ~ @streets
Phone | phone
Promised | money ~ 500-5000/500
Given | =money SUMIFS([Collection.Amount],[Collection.Donor],{Donor})
Balance | =money MAX(0,{Promised#}-{Given#})
''' + ORDER, sample=18, rows=300, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Collection', 'One row and one receipt number for every gift.', '''
Receipt No | num ~ no 1
Date | date ~ py:today-dt.timedelta(days=100-k*3)
Donor | ref Donors ~ py:PEOPLE[k%18]
Collected For | list Collected For ~ Festival, Festival, Food for all
Amount | money ~ py:next(r['Promised'] for r in rows('Donors') if r['Donor']==row['Donor'])*(.5 if k%5==2 else 1)
Paid By | list Paid By ~ Cash, UPI
Street | =text LOOKT({Donor}|Donors|Street)''', sample=14),
        log('Spending', 'Every rupee that goes out, with the bill.', '''
Date | date ~ py:today-dt.timedelta(days=80-k*4)
Cost Type | list Cost Type ~ py:['Decoration','Lights and sound','Food','Printing','Idol','Priest'][k%6]
What | text ~ for Cost Type
Paid To | text ~ for What
Amount | money ~ 600-4200/100
Paid By | list Paid By ~ Cash, UPI
Bill Kept | list Yes or No ~ py:'No' if k%6==4 else 'Yes'
Bill Missing | =num IF(IS({Bill Kept}|Yes),0,1)''', sample=13, colours=[('Bill Missing', 'N({Bill Missing})=1', AMBER)]),
        people('Plan', 'How much you want to spend on each thing, and what is left of it.', '''
Cost Type | list Cost Type ~ py:['Idol','Decoration','Lights and sound','Food','Priest','Printing','Tent and chairs'][k]
Planned | money ~ py:[6000,8000,7000,12000,3000,4000,5000][k]
Spent | =money SUMIFS([Spending.Amount],[Spending.Cost Type],{Cost Type})
Left | =money {Planned#}-{Spent#}''', sample=7, rows=20, colours=[('Left', 'N({Left})<0', RED)]),
        log('Duties', 'Who does what, and by when.', '''
Work | text ~ @duty!
Who Does It | text
Phone | phone
By When | date ~ py:today+dt.timedelta(days=k*3-6)
Status | list Status ~ py:['Done','Done','Work going on','Open','Open','Open'][k]
Days Left | =num IF(OR({By When#}=0,IS({Status}|Done)),"",{By When#}-TODAY())
Sort | =num IF(OR({By When#}=0,IS({Status}|Done)),"",{By When#}+{ROW}/10000)''', sample=6, undated=True, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=2)', RED)]),
        log('Things Given', 'Rice, oil, flowers and other gifts that are not money.', '''
Date | date
Donor | ref Donors
Thing | text ~ @things
How Much | text ~ py:{'Rice':'25 kg','Oil':'5 litres','Ghee':'2 kg','Flowers':'3 baskets','Water bottles':'10 boxes'}[row['Thing']]
Used For | list Collected For ~ Food for all, Festival''', sample=10),
        slip('Print Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Collection.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Donor', 'text', 'Donor'), ('Street', 'text', 'Street'), ('Collected For', 'text', 'Collected For'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')], foot='Thank you for your gift.'),
        by_month('Your twelve months side by side.', ('Collected', 'money', 'MSUM([Collection.Amount]|[Collection.Date])'), ('Spent', 'money', 'MSUM([Spending.Amount]|[Spending.Date])'), ('Left', 'money', '{Collected}-{Spent}'), ('Receipts', 'num', 'MCOUNT([Collection.Date])'))],
    dashboard=dict(
        cards=[('Collected', 'money', 'SUM([Collection.Amount])'), ('Spent', 'money', 'SUM([Spending.Amount])'), ('Money in hand now', 'money', 'SET(Money in hand from last year)+SUM([Collection.Amount])-SUM([Spending.Amount])'),
               ('Promised, still to come', 'money', 'SUM([Donors.Balance])', 'amber'), ('Costs without a bill', 'num', 'SUM([Spending.Bill Missing])', 'red'), ('Open duties', 'num', 'COUNT([Duties.Sort])', 'amber')],
        top=('Who has promised and not yet given?', 'Donors', 'Sort', 'large', ['Donor', 'Street', 'Phone', 'Promised', 'Given', 'Balance']),
        months=['Collected', 'Spent', 'Left', 'Receipts'], chart=['Collected', 'Spent'], group=('Where the money went', 'Spending', 'Cost Type', 'Amount', 'Date')),
    example='Collection',
    steps=['Write the donors and what they promised. A gift without a promise is fine too.', 'Give a receipt number for every gift, also for small ones.', 'Before the last meeting print the Dashboard: collected, spent, in hand.'])

WEDDING = dict(
    key='wedding', title='Indian Wedding Book', shop='', accent='#BE123C', first_month=4,
    who='For families who plan several functions, two sides and many guests.',
    settings=[('Money planned for everything', 'money', None)], settings_shown={'Money planned for everything': 900000},
    lists={'Side': ['Bride', 'Groom', 'Both'], 'Coming': ['Yes', 'No', 'Not yet known'], 'Yes or No': ['Yes', 'No'], 'Status': ['Open', 'Work going on', 'Done'], 'Paid By': PAID_BY,
           'Work For': ['Hall', 'Food', 'Decoration', 'Photo and video', 'Clothes', 'Jewellery', 'Make-up', 'Music', 'Priest', 'Cards', 'Cars', 'Rooms', 'Other']},
    pools={'functions': ['Engagement', 'Haldi', 'Mehendi', 'Sangeet', 'Wedding', 'Reception'], 'places': ['Home', 'Home', 'Aunt\'s house', 'Garden hall', 'Temple hall', 'Function hall'],
           'vendors': ['Function hall', 'Cook and team', 'Flower shop', 'Photo studio', 'Saree shop', 'Band'], 'cities': ['Hyderabad', 'Vijayawada', 'Bengaluru', 'Pune'], 'gifts': ['Silver lamp', 'Envelope', 'Dinner set', 'Envelope', 'Wall clock'],
           'tasks': ['Book the hall', 'Choose the cards', 'Send the cards', 'Try the blouse', 'Talk to the cook', 'Rooms for guests', 'Cars for the family', 'Return gifts']},
    tabs=[
        people('Functions', 'Haldi, sangeet, wedding and the others, with date and place.', '''
Function | text ~ @functions
Date | date ~ py:today+dt.timedelta(days=[20,44,45,46,48,50][k])
Place | text ~ @places
Guests Planned | num ~ py:[60,80,80,200,400,500][k]
Money Planned | money ~ py:[60000,40000,40000,120000,350000,250000][k]
Days Left | =num IF({Date#}=0,"",{Date#}-TODAY())
Notes | note''', sample=6, rows=20),
        people('Guests', 'One row for each family. Say yes for every function they come to.', '''
Family | text
Side | list Side ~ Bride, Groom, Both
City | text ~ @cities
Phone | phone
People | num ~ 2-6
Card Sent | list Yes or No ~ Yes, Yes, No
Coming | list Coming ~ Yes, Yes, Not yet known, No
Haldi | list Yes or No ~ No, No, Yes
Mehendi | list Yes or No ~ No, No, Yes
Sangeet | list Yes or No ~ Yes, No
Wedding | list Yes or No ~ Yes, Yes, Yes, No
Reception | list Yes or No ~ Yes, Yes, No
Need A Room | list Yes or No ~ No, No, Yes
People Coming | =num IF(IS({Coming}|Yes),{People#},0)
For The Wedding | =num IF(IS({Wedding}|Yes),{People Coming#},0)
For The Reception | =num IF(IS({Reception}|Yes),{People Coming#},0)''', sample=20, rows=400),
        people('Vendors', 'Hall, food, photo and the others. The next payment stands on the Dashboard.', '''
Vendor | text ~ @vendors
Work For | list Work For ~ py:['Hall','Food','Decoration','Photo and video','Clothes','Music'][k]
Phone | phone
Agreed Price | money ~ py:[180000,240000,60000,70000,90000,25000][k]
Paid | =money SUMIFS([Payments.Amount],[Payments.Vendor],{Vendor})
Balance | =money {Agreed Price#}-{Paid#}
Next Payment On | date ~ py:today+dt.timedelta(days=[6,20,-2,35,12,46][k])
Days Left | =num IF(OR({Balance#}<=0,{Next Payment On#}=0),"",{Next Payment On#}-TODAY())
Sort | =num IF(OR({Balance#}<=0,{Next Payment On#}=0),"",{Next Payment On#}+{ROW}/10000)''', sample=6, rows=60, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=7)', RED)]),
        log('Payments', 'Every payment, also the small ones without a vendor.', '''
Date | date ~ py:today-dt.timedelta(days=70-k*6)
Vendor | ref Vendors
For What | list Work For ~ py:next(v['Work For'] for v in rows('Vendors') if v['Vendor']==row['Vendor'])
Amount | money ~ 5000-40000/5000
Paid By | list Paid By ~ UPI, Bank, Cash
From Which Side | list Side ~ Bride, Groom
Notes | note''', sample=11),
        log('To Do', 'What has to be done, who does it and by when.', '''
Task | text ~ @tasks!
Who Does It | text
By When | date ~ py:today+dt.timedelta(days=k*5-8)
Status | list Status ~ py:['Done','Done','Work going on','Open','Open','Open','Open','Open'][k]
Days Left | =num IF(OR({By When#}=0,IS({Status}|Done)),"",{By When#}-TODAY())
Notes | note''', sample=8, undated=True, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=3)', RED)]),
        log('Gifts', 'What you received, so that you can give back and say thank you.', '''
Date | date ~ py:today-dt.timedelta(days=2)
Family | ref Guests
Gift | text ~ @gifts
Amount | money ~ py:[None,1100,None,2100,None][k%5]
Thanked | list Yes or No ~ Yes, No
Notes | note''', sample=5, rows=400),
        by_month('Your twelve months side by side.', ('Paid', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Gift Money', 'money', 'MSUM([Gifts.Amount]|[Gifts.Date])'), ('Payments', 'num', 'MCOUNT([Payments.Date])'))],
    dashboard=dict(
        cards=[('Paid until now', 'money', 'SUM([Payments.Amount])'), ('Still to pay to vendors', 'money', 'SUMIF([Vendors.Balance],">0")', 'amber'), ('Left of the plan', 'money', 'SET(Money planned for everything)-SUM([Payments.Amount])-SUMIF([Vendors.Balance],">0")'),
               ('People coming to the wedding', 'num', 'SUM([Guests.For The Wedding])'), ('People coming to the reception', 'num', 'SUM([Guests.For The Reception])'), ('Tasks that are late', 'num', 'COUNTIF([To Do.Days Left],"<0")', 'red')],
        top=('Which payment comes next?', 'Vendors', 'Sort', 'small', ['Vendor', 'Phone', 'Next Payment On', 'Days Left', 'Paid', 'Balance']),
        months=['Paid', 'Gift Money', 'Payments'], chart=['Paid', 'Gift Money'], group=('Where the money goes', 'Payments', 'For What', 'Amount', 'Date')),
    example='Payments',
    steps=['Write the functions with date and place.', 'Write one row for each family. The people for food are counted by themselves.', 'Write each vendor with the agreed price and the day of the next payment.'],
    help={'Family': 'The name on the card.', 'Haldi': 'Are they invited to this function?', 'Mehendi': 'Are they invited to this function?', 'Sangeet': 'Are they invited to this function?', 'Wedding': 'Are they invited to this function?', 'Reception': 'Are they invited to this function?'})

FAMILY = dict(
    key='family', title='Family Month Book', shop='Our Home', accent='#0D9488', first_month=4,
    who='For families who want to see salary, rent, school and festivals on one page.',
    lists={'Spent For': ['Vegetables and groceries', 'Milk', 'Rent', 'School', 'Petrol', 'Electricity and water', 'Phone and internet', 'Doctor', 'Clothes', 'Festival', 'Travel', 'Help at home', 'Eating out', 'Other'],
           'Income From': ['Salary', 'Shop', 'Rent received', 'Farm', 'Other'], 'Person': ['Father', 'Mother', 'Children', 'Grandparents', 'Everybody'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No']},
    pools={'bills': ['House rent', 'School bus', 'Milk', 'Internet', 'Current bill', 'Gas', 'Phone'], 'festivals': ['Dussehra', 'Diwali', 'Sankranti', 'Ugadi', 'Birthday'], 'children': ['Son', 'Daughter']},
    tabs=[
        log('Income', 'Money that comes in.', '''
Date | date ~ py:min(today,(start+dt.timedelta(days=31*k)).replace(day=1))
Income From | list Income From ~ py:'Salary'
Person | list Person ~ py:'Father'
Amount | money ~ 42000-42000
Notes | note''', sample=9),
        log('Spending', 'Daily spending. One row a day is enough, when you add it up.', '''
Date | date
What | text ~ for Spent For
Spent For | list Spent For ~ Vegetables and groceries, Vegetables and groceries, Petrol, Doctor, Clothes, Eating out, School
Person | list Person
Amount | money ~ 150-1900/50
Paid By | list Paid By ~ UPI, UPI, Cash''', sample=90),
        people('Monthly Bills', 'Bills that come every month. The tab says which ones are still open.', '''
Bill | text ~ @bills
Spent For | list Spent For ~ py:['Rent','School','Milk','Phone and internet','Electricity and water','Electricity and water','Phone and internet'][k]
Usual Amount | money ~ py:[11000,1500,1800,800,1200,900,400][k]
Day Of The Month | num ~ py:[5,5,1,10,12,20,26][k]
Paid This Month | =money SUMIFS([Bills Paid.Amount],[Bills Paid.Bill],{Bill},[Bills Paid.Date],">="&SHOWN,[Bills Paid.Date],"<"&EDATE(SHOWN,1))
Open | =money MAX(0,{Usual Amount#}-{Paid This Month#})
Sort | =num IF({Open#}<=0,"",{Day Of The Month#}+{ROW}/10000)''', sample=7, rows=40, colours=[('Open', 'N({Open})>0', AMBER)]),
        log('Bills Paid', 'One row when a monthly bill is paid.', '''
Date | date ~ py:min(today,(start+dt.timedelta(days=31*(k//7))).replace(day=3+k%7))
Bill | ref Monthly Bills ~ py:pool['bills'][k%7]
Amount | money ~ py:[11000,1500,1800,800,1200,900,400][k%7]
Paid By | list Paid By ~ UPI, UPI, Cash''', sample=60),
        people('Festivals', 'Festivals and big days: plan early and put money aside.', '''
Festival | text ~ @festivals
Date | date ~ py:[dt.date(book.year,10,20),dt.date(book.year,11,8),dt.date(book.year+1,1,14),dt.date(book.year+1,3,28),today+dt.timedelta(days=40)][k]
Planned | money ~ py:[4000,9000,6000,3000,5000][k]
Put Aside | money ~ py:[4000,9000,3500,500,1000][k]
Still Needed | =money MAX(0,{Planned#}-{Put Aside#})
Days Left | =num IF(OR({Date#}=0,{Date#}<TODAY()),"",{Date#}-TODAY())''', sample=5, rows=40),
        people('School Fees', 'Fees of every child, with the last day.', '''
Child | text ~ @children!
For What | text ~ py:['Term 2','Term 2','Term 3','Term 3','Books'][k]
Pay Before | date ~ py:today+dt.timedelta(days=[-60,-60,25,25,110][k])
Amount | money ~ py:[9000,7500,9000,7500,3000][k]
Paid | money ~ py:[9000,7500,None,2500,None][k]
Balance | =money MAX(0,{Amount#}-{Paid#})
Days Left | =num IF(OR({Balance#}<=0,{Pay Before#}=0),"",{Pay Before#}-TODAY())''', sample=5, rows=60, colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=15)', RED)]),
        by_month('Your twelve months side by side.', ('Income', 'money', 'MSUM([Income.Amount]|[Income.Date])'), ('Bills', 'money', 'MSUM([Bills Paid.Amount]|[Bills Paid.Date])'), ('Spending', 'money', 'MSUM([Spending.Amount]|[Spending.Date])'), ('Left', 'money', '{Income}-{Bills}-{Spending}'))],
    dashboard=dict(
        cards=[('Income this month', 'money', 'MSUM([Income.Amount]|[Income.Date])'), ('Bills paid this month', 'money', 'MSUM([Bills Paid.Amount]|[Bills Paid.Date])'), ('Spending this month', 'money', 'MSUM([Spending.Amount]|[Spending.Date])'),
               ('Left this month', 'money', 'MSUM([Income.Amount]|[Income.Date])-MSUM([Bills Paid.Amount]|[Bills Paid.Date])-MSUM([Spending.Amount]|[Spending.Date])'), ('School fees still to pay', 'money', 'SUM([School Fees.Balance])', 'amber'), ('Bills still open this month', 'money', 'SUM([Monthly Bills.Open])', 'red')],
        top=('Which bill is still open?', 'Monthly Bills', 'Sort', 'small', ['Bill', 'Day Of The Month', 'Usual Amount', 'Paid This Month', 'Open']),
        months=['Income', 'Bills', 'Spending', 'Left'], chart=['Income', 'Spending'], group=('Where the daily money goes', 'Spending', 'Spent For', 'Amount', 'Date')),
    example='Spending',
    steps=['Write the monthly bills once, with their day. When you pay one, add a row on Bills Paid.', 'Write daily spending, or one sum in the evening.', 'Write school fees and festivals early. The days left are counted for you.'],
    help={'What': 'What you bought.', 'Put Aside': 'Money you already keep for this day.'})

SECOND_EIGHT = [PARLOUR, TAXI, MILK, FARM, STAFF, TEMPLE, WEDDING, FAMILY]
