"""A small NGO or service club: programmes, activity days, money that came for a purpose. No tax or legal rule."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED
from india_kit import by_month, log, people, slip
from india_packs import HOMES

BOOK = dict(
    key='ngo', title='NGO Programme And Activity Book', shop='Asha Helping Hands', accent='#0369A1', first_month=4,
    who='For small NGOs, trusts and service clubs with programmes, volunteers and donors.',
    lists={'Activity Type': ['Class', 'Camp', 'Home visit', 'Distribution', 'Tree planting', 'Meeting', 'Training', 'Other'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'],
           'Expense Type': ['Material', 'Food', 'Travel', 'Hall rent', 'Printing', 'Pay', 'Office', 'Other']},
    pools={'programmes': [('Evening study centre', 'Gandhi Nagar', 900, 60000), ('Clean lake', 'Lake Road', 400, 25000), ('Winter blankets', 'Station Road', 300, 45000), ('Sewing class', 'Temple Street', 200, 38000)],
           'does': [('Class', 'Maths and reading'), ('Tree planting', '40 plants near the lake'), ('Distribution', 'Blankets given'), ('Training', 'Sewing, lesson of the week')],
           'donors': ['Sri Venkata Traders', 'Mary Joseph', 'Friends of Lake Road', 'Ravi Kumar', 'Old students group'],
           'fits': {'Material': ['Notebooks', 'Cloth and thread', 'Plants'], 'Food': 'Lunch for the volunteers', 'Travel': 'Auto and bus', 'Hall rent': 'Hall for one day', 'Printing': 'Banners', 'Office': 'Paper and pens'}},
    tabs=[
        people('Programmes', 'Every programme once, with its goal and its budget. The rest fills in by itself.', '''
Programme | text ~ py:pool['programmes'][k][0]
Place | text ~ py:pool['programmes'][k][1]
Started On | date ~ py:start+dt.timedelta(days=5+k*30)
Goal: People | num ~ py:pool['programmes'][k][2]
People Reached | =num SUMIFS([Activities.People],[Activities.Programme],{Programme})
Reached Percent | =pct IF({Goal: People#}<=0,0,{People Reached#}/{Goal: People#})
Budget | money ~ py:pool['programmes'][k][3]
Money In | =money SUMIFS([Donations.Amount],[Donations.Programme],{Programme})
Spent | =money SUMIFS([Expenses.Amount],[Expenses.Programme],{Programme})
Money Left | =money {Money In#}-{Spent#}
Sort | =num IF({Programme}="","",{Money Left#}-{ROW}/1000000)
Notes | note''', sample=4, rows=60, colours=[('Money Left', 'N({Money Left})<0', RED), ('Spent', 'AND(N({Budget})>0,N({Spent})>N({Budget}))', RED)]),
        log('Activities', 'One row for each day of work: what, where, how many people. Write numbers, not names.', '''
Date | date
Programme | ref Programmes ~ each
Activity Type | list Activity Type ~ py:pool['does'][k%4][0]
What Was Done | text ~ py:pool['does'][k%4][1]
Women | num ~ 4-14
Men | num ~ 2-9
Children | num ~ py:rng.randint(8,22) if k%4 in (0,1) else 0
People | =num {Women#}+{Men#}+{Children#}
Volunteers | num ~ 1-5
Photo Taken | list Yes or No ~ py:'Yes' if k%6 else 'No'
Notes | note''', sample=48, rows=1500, example=True, colours=[('Photo Taken', 'IS({Photo Taken}|No)', AMBER)]),
        log('Donations', 'Money that comes in, from whom, and for which programme it was given.', '''
Receipt No | num ~ no 1
Date | date
Donor | text ~ @donors
Phone | phone
Programme | ref Programmes ~ each
Amount | money ~ 3000-9000/500
Paid By | list Paid By ~ UPI, Bank, Cash
Receipt Given | list Yes or No ~ py:'No' if k in (19,22) else 'Yes'
Notes | note''', sample=24, rows=1000, colours=[('Receipt Given', 'AND({Donor}<>"",NOT(IS({Receipt Given}|Yes)))', RED)]),
        log('Expenses', 'Every cost with its programme, so you can show where the money went.', '''
Date | date
Programme | ref Programmes ~ each
Expense Type | list Expense Type
Details | text ~ for Expense Type
Amount | money ~ 400-3800/50
Paid By | list Paid By ~ Cash, UPI
Bill No | text ~ py:'B'+str(211+k) if k%7 else None
Notes | note''', sample=36, rows=1500, colours=[('Bill No', 'AND({Amount}<>"",{Bill No}="")', AMBER)]),
        log('Things Given', 'Blankets, books, food: what was given out, and what is still in the room.', '''
Date | date
Programme | ref Programmes ~ py:['Winter blankets','Evening study centre'][k%2]
Item | text ~ py:['Blankets','Notebooks'][k%2]
Came In | num ~ py:[120,150,None,None,None,100,None,None][k]
Given Out | num ~ py:[None,None,45,60,40,None,25,70][k]
Still Here | =num IF({Item}="","",SUMIFS([Things Given.Came In],[Things Given.Item],{Item})-SUMIFS([Things Given.Given Out],[Things Given.Item],{Item}))
Notes | note''', sample=8, rows=600, colours=[('Still Here', 'AND(ISNUMBER({Still Here}),N({Still Here})<0)', RED)]),
        people('Volunteers', 'Who helps, with what, and on which days they can come.', '''
Volunteer | text ~ py:PEOPLE[(k*3)%len(PEOPLE)]
Phone | phone
Can Help With | text ~ py:['Teaching','Driving','Photos','Cooking','Sewing','Accounts'][k%6]
Free On | text ~ py:['Sunday','Evenings','Saturday','Any day'][k%4]
Since | date ~ py:start+dt.timedelta(days=k*17)
Notes | note''', sample=9, rows=200),
        slip('Thank You Receipt', 'Choose a receipt number. Print it, or send a photo to the donor.', 'Donations.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Donor', 'text', 'Donor'), ('Programme', 'text', 'Programme'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')], foot='Thank you for your help.', pick=20),
        by_month('Your twelve months side by side.', ('People', 'num', 'MSUM([Activities.People]|[Activities.Date])'), ('Activity Days', 'num', 'MCOUNT([Activities.Date])'), ('Money In', 'money', 'MSUM([Donations.Amount]|[Donations.Date])'),
                 ('Money Out', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Money In}-{Money Out}'))],
    dashboard=dict(
        cards=[('People reached this month', 'num', 'MSUM([Activities.People]|[Activities.Date])'), ('Activity days this month', 'num', 'MCOUNT([Activities.Date])'), ('People reached in all', 'num', 'SUM([Activities.People])'),
               ('Donations this month', 'money', 'MSUM([Donations.Amount]|[Donations.Date])'), ('Spent this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Money left in all', 'money', 'SUM([Programmes.Money Left])')],
        top=('Which programme has the most money left?', 'Programmes', 'Sort', 'large', ['Programme', 'People Reached', 'Money In', 'Spent', 'Money Left']),
        months=['People', 'Activity Days', 'Money In', 'Money Out', 'Left'], chart=['Money In', 'Money Out'], group=('Where people were reached', 'Activities', 'Programme', 'People', 'Date')),
    example='Activities',
    steps=['Write your programmes first, each with a goal and a budget.', 'After every activity day: one row with the number of people. No names of children.', 'Every donation and every cost gets its programme. The report counts itself.'],
    help={'Goal: People': 'How many people you want to reach this year.', 'Programme': 'Choose the programme from your list.', 'Bill No': 'The number on the bill, so you find the paper again.'})

PACK = (HOMES, 'Small NGO Team', 'Event And Donation Expense', 'small NGOs, trusts and service clubs with a few volunteers',
        'A donor asks what became of the money, and the answer is in three notebooks, forty photos and the memory of one volunteer.',
        ['Programmes', 'Activities', 'Donations', 'Expenses', 'Volunteers'], ['NGO report', 'volunteer list', 'donation record', 'activity log', 'community programme'],
        ('NGO', 'donors', 'volunteers', 'programmes'))
