"""A sports club: members, monthly fees, court bookings, teams, things lent to players."""
import datetime as dt

from india_books import AMBER, ORDER, PAID_BY, RED, _due, _expenses, monthly_rows
from india_kit import by_month, log, months, people, slip
from india_packs import SHOPS

BOOK = dict(
    key='sports', title='Sports Club Book', shop='Green Field Sports Club', accent='#15803D', first_month=4,
    who='For sports clubs and coaching grounds with members, court bookings and things to lend.',
    lists={'Sport': ['Cricket', 'Badminton', 'Football', 'Swimming', 'Table tennis', 'Kabaddi', 'Volleyball', 'Other'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'],
           'Result': ['Won', 'Lost', 'Equal', 'Not played'], 'Expense Type': ['Ground rent', 'Coach', 'Balls and nets', 'Electricity', 'Water', 'Repair', 'Prizes', 'Other']},
    pools={'places': [('Court 1', 'Badminton', 200), ('Court 2', 'Badminton', 200), ('Cricket lane', 'Cricket', 300), ('Big ground', 'Cricket', 1500)],
           'things': [('Bat', 8), ('Pads', 6), ('Badminton racket', 10), ('Football', 4), ('Helmet', 6)],
           'fits': {'Ground rent': 'Ground for the month', 'Coach': 'Coach pay', 'Balls and nets': ['Shuttle box', 'Leather balls'], 'Prizes': 'Medals'}},
    tabs=[
        people('Members', 'Every member once. What is due and what is paid fill in by themselves.', f'''
Member | text
Phone | phone
Sport | list Sport ~ Cricket, Badminton, Badminton, Football
Emergency Phone | phone ~ py:'90000 %05d' % (42500+k*173)
Joined On | date ~ py:start+dt.timedelta(days=3+(k%5)*30)
Left On | date ~ none
Monthly Fee | money ~ 500-900/100
Old Balance | money ~ none
Due Till Today | =money {{Old Balance#}}+IF({{Joined On#}}=0,0,{_due('Joined On', 'Left On')}*{{Monthly Fee#}})
Paid | =money SUMIFS([Fees.Amount],[Fees.Member],{{Member}},[Fees.Date],">="&START)
Balance | =money {{Due Till Today#}}-{{Paid#}}
Things At Home | =num SUMIFS([Things Lent.Still Out],[Things Lent.Member],{{Member}})
''' + ORDER, sample=14, rows=300, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Fees', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Member | ref Members
For Month | month
Amount | money
Paid By | list Paid By
Month Number | =num MNUM({For Month})''', sample_rows=monthly_rows('Members', 'Member', 'Monthly Fee', 'Joined On'), rows=2500),
        months('Fees By Month', 'Who has paid which month. Red means: that month has begun and nothing was paid.', 'Members',
               'SUMIFS([Fees.Amount],[Fees.Member],{NAME},[Fees.Month Number],MONTH(MS))', red=True, since='Joined On', until='Left On', rows=300),
        people('Courts', 'Every court, net or ground once, with the price of one hour.', '''
Court | text ~ py:pool['places'][k][0]
Sport | list Sport ~ py:pool['places'][k][1]
Price For One Hour | rate ~ py:pool['places'][k][2]
Hours This Month | =num SUMIFS([Bookings.Hours],[Bookings.Court],{Court},[Bookings.Counts],1,[Bookings.Date],">="&SHOWN,[Bookings.Date],"<"&EDATE(SHOWN,1))
Money This Month | =money SUMIFS([Bookings.Amount],[Bookings.Court],{Court},[Bookings.Date],">="&SHOWN,[Bookings.Date],"<"&EDATE(SHOWN,1))''', sample=4, rows=40),
        log('Bookings', 'One row for each booking. Red means: the same court is given twice at that time.', '''
Date | date ~ py:start+dt.timedelta(days=(days-1)*k//50) if k<50 else today+dt.timedelta(days=(k-50)//2)
Court | ref Courts ~ each
From Hour | num ~ py:[6,7,17,18,19][(k//4+k)%5]
Hours | num ~ py:[1,1,2,1][k%4]
Name | text ~ py:PEOPLE[(k*3)%len(PEOPLE)]
Phone | phone ~ py:'90000 %05d' % (51000+k*61)
Amount | =money IF(IS({Cancelled}|Yes),0,{Hours#}*LOOK({Court}|Courts|Price For One Hour))
Paid | money ~ py:row['Hours']*[200,200,300,1500][k%4] if k<50 and k not in (41,47) and k%17!=16 else None
Balance | =money {Amount#}-{Paid#}
Cancelled | list Yes or No ~ py:'Yes' if k%17==16 else None
Counts | =num IF(IS({Cancelled}|Yes),0,1)
Two At Once | =num IF({Counts#}=0,0,IF(COUNTIFS([Bookings.Date],{Date},[Bookings.Court],{Court},[Bookings.Counts],1,[Bookings.From Hour],"<"&({From Hour#}+{Hours#}),[Bookings.Until],">"&{From Hour#})>1,1,0))
Until | =num {From Hour#}+{Hours#}
Sort | =num IF(AND({Counts#}=1,{Date#}>=TODAY()),{Date#}+{From Hour#}/24+{ROW}/10000000,"")''', sample=58, rows=2000, example=True,
            colours=[('Two At Once', 'N({Two At Once})>0', RED), ('Balance', 'N({Balance})>0', AMBER)]),
        people('Things', 'Bats, rackets and balls of the club. What is lent fills in by itself.', '''
Thing | text ~ py:pool['things'][k][0]
How Many | num ~ py:pool['things'][k][1]
Lent Now | =num SUMIFS([Things Lent.Still Out],[Things Lent.Thing],{Thing})
Here Now | =num {How Many#}-{Lent Now#}
Notes | note''', sample=5, rows=100, colours=[('Here Now', 'AND({Thing}<>"",N({Here Now})<=0)', RED)]),
        log('Things Lent', 'What a member takes home, and the day it comes back.', '''
Lent On | date
Thing | ref Things ~ each
Member | ref Members
Quantity | num ~ 1-2
Back On | date ~ py:row['Lent On']+dt.timedelta(days=4) if k<16 else None
Still Out | =num IF({Back On#}>0,0,{Quantity#})''', sample=19, rows=600, colours=[('Still Out', 'N({Still Out})>0', AMBER)]),
        log('Matches', 'Every match: against whom, where, and how it ended.', '''
Date | date ~ py:start+dt.timedelta(days=20+k*35)
Sport | list Sport ~ Cricket, Badminton, Football
Against | text ~ py:['Lake View Club','City Youth','Station Road Team'][k%3]
Place | text ~ py:['Our ground','Town ground'][k%2]
Result | list Result ~ Won, Lost, Won, Equal
Notes | note''', sample=7, rows=300),
        _expenses(sample=16),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Fees.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Member', 'text', 'Member'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Bookings', 'money', 'MSUM([Bookings.Paid]|[Bookings.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Fees}+{Bookings}-{Expenses}'), ('Matches', 'num', 'MCOUNT([Matches.Date])'))],
    dashboard=dict(
        cards=[('Fees this month', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Fees still to come', 'money', 'SUMIF([Members.Balance],">0")', 'amber'), ('Members', 'num', 'COUNTA([Members.Member])-COUNT([Members.Left On])'),
               ('Bookings from today on', 'num', 'COUNT([Bookings.Sort])'), ('Bookings at the same time', 'num', 'SUM([Bookings.Two At Once])', 'red'), ('Things still out', 'num', 'SUM([Things Lent.Still Out])', 'amber')],
        top=('Who plays next?', 'Bookings', 'Sort', 'small', ['Date', 'Court', 'From Hour', 'Hours', 'Name', 'Phone']),
        months=['Fees', 'Bookings', 'Expenses', 'Left'], chart=['Fees', 'Bookings'], group=('Which court brings the money', 'Bookings', 'Court', 'Amount', 'Date')),
    example='Bookings',
    steps=['Write every member once, with the joining date and the monthly fee.', 'Write your courts with the price of one hour. Every booking is one row.', 'Before you promise a court, look at Two At Once: 1 means it is already given.'],
    help={'Left On': 'Only when the member stops. Fees stop with that month.', 'Month Number': 'Fills in by itself. The month table needs it.', 'From Hour': 'Type only the hour: 6 for 6 in the morning, 18 for 6 in the evening.',
          'Back On': 'Leave empty until it is back.', 'Emergency Phone': 'Somebody at home who can come.'})

PACK = (SHOPS, 'Sports Club', 'Member And Court Booking', 'sports club owners and coaches with members, courts and things to lend',
        'Two groups stand on one court at six in the evening, and nobody knows who took the new bat home.',
        ['Members', 'Fees', 'Courts', 'Bookings', 'Matches'], ['sports club', 'court booking', 'badminton court', 'cricket academy', 'club membership'],
        ('sports', 'court', 'bookings', 'badminton'))
