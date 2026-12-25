"""Village meeting notes: what was decided, who does it, which requests are open. A private notebook, not an official register."""
import datetime as dt

from india_books import AMBER, RED
from india_kit import by_month, log, people, slip
from india_packs import HOMES

BOOK = dict(
    key='village', title='Village Meeting Notes Book', shop='Our Village', accent='#166534', first_month=4,
    who='For village groups, youth clubs and colony committees that meet and want to remember what was decided.',
    lists={'Subject': ['Water', 'Road', 'Lights', 'Cleaning', 'School', 'Festival', 'Farming', 'Money', 'Other'], 'Status': ['Open', 'Working on it', 'Done', 'Dropped'],
           'Paid By': ['Cash', 'UPI', 'Bank', 'Cheque']},
    pools={'decided': [('Water', 'Repair the hand pump near the school'), ('Lights', 'Three new bulbs on Temple Street'), ('Cleaning', 'Clean the drain before the rain'), ('Festival', 'Collect for the festival tent'), ('Road', 'Fill the holes at the bus stop'), ('School', 'Paint the class room wall')],
           'asked': [('Water', 'No water in the morning'), ('Lights', 'Street light is off'), ('Cleaning', 'Waste near the well'), ('Road', 'Water stands on the road')],
           'streets': ['Temple Street', 'Station Road', 'Lake Road', 'Gandhi Nagar']},
    tabs=[
        log('Meetings', 'One row for each meeting: when, where, how many came, and what it was about.', '''
Meeting No | num ~ no 1
Date | date ~ py:today-dt.timedelta(days=(8-k)*29+3)
Place | text ~ py:['Community hall','School','Under the neem tree'][k%3]
Main Subject | list Subject ~ py:['Water','Cleaning','Festival','Road'][k%4]
Women | num ~ 6-18
Men | num ~ 9-24
People | =num {Women#}+{Men#}
Notes Written By | text ~ py:['Lakshmi Devi','Ravi Kumar'][k%2]
Decisions Made | =num COUNTIFS([Decisions.Meeting No],{Meeting No})
Next Meeting | date ~ py:row['Date']+dt.timedelta(days=29)
Notes | note''', sample=9, rows=200),
        log('Decisions', 'What was decided, who does it, and until when. This tab is the heart of the book.', '''
Decision No | num ~ no 1
Meeting No | ref Meetings ~ py:1+k//2
Subject | list Subject ~ py:pool['decided'][k%6][0]
What Was Decided | text ~ py:pool['decided'][k%6][1]
Who Does It | text ~ py:PEOPLE[(k*3)%len(PEOPLE)]
Do It Before | date ~ py:today-dt.timedelta(days=(8-k//2)*29+3)+dt.timedelta(days=[21,30][k%2])
Status | list Status ~ py:'Done' if k<13 else ['Open','Working on it','Done','Open','Open'][k-13]
Done On | date ~ py:row['Do It Before']-dt.timedelta(days=k%5) if k<13 else today-dt.timedelta(days=1) if row['Status']=='Done' else None
Days Late | =num IF(OR({Do It Before#}=0,IS({Status}|Done),IS({Status}|Dropped)),"",MAX(0,TODAY()-{Do It Before#}))
Sort | =num IF({Days Late}="","",{Do It Before#}+{ROW}/10000)
Notes | note''', sample=18, rows=1000, example=True, colours=[('Days Late', 'AND(ISNUMBER({Days Late}),N({Days Late})>0)', RED)]),
        log('Requests', 'What people ask for or complain about, so nothing is forgotten until the next meeting.', '''
Date | date
Street | text ~ @streets
Subject | list Subject ~ py:pool['asked'][k%4][0]
What Is Asked | text ~ py:pool['asked'][k%4][1]
Told By | text ~ py:PEOPLE[(k*5)%len(PEOPLE)]
Told To | text ~ py:['Water man','Line man','Ward member','Ward member'][k%4]
Status | list Status ~ py:'Done' if k<15 else ['Open','Working on it'][k%2]
Closed On | date ~ py:min(today,row['Date']+dt.timedelta(days=4+k%9)) if k<15 else None
Days Open | =num IF({Date#}=0,"",IF({Closed On#}>0,{Closed On#},TODAY())-{Date#})
Open Now | =num IF(OR({Date#}=0,IS({Status}|Done),IS({Status}|Dropped)),0,1)
Notes | note''', sample=20, rows=1000, colours=[('Days Open', 'AND(N({Open Now})=1,N({Days Open})>30)', RED)]),
        people('Works', 'Bigger works: what was planned, what it cost, and how far it is.', '''
Work | text ~ py:['Hand pump near the school','Drain on Lake Road','Festival tent'][k]
Started On | date ~ py:start+dt.timedelta(days=[20,75,95][k])
Ready Before | date ~ py:start+dt.timedelta(days=[60,300,125][k])
Budget | money ~ py:[8000,26000,15000][k]
Spent | =money SUMIFS([Money.Money Out],[Money.Work],{Work})
Ready Percent | pct ~ py:[100,60,100][k]
Status | list Status ~ py:['Done','Working on it','Done'][k]
Notes | note''', sample=3, rows=60, colours=[('Spent', 'AND(N({Budget})>0,N({Spent})>N({Budget}))', RED)]),
        log('Money', 'Money the group collects and spends. Everybody can see the same page.', '''
Date | date ~ py:start+dt.timedelta(days=12+k*19)
For What | text ~ py:['Collected at the meeting','Pump parts','Collected for the drain','Pipes','Collected for the festival','Tent and lights','Collected at the meeting','Worker for the drain'][k%8]
Money In | money ~ py:[6500,None,9000,None,14000,None,7500,None][k%8]
Money Out | money ~ py:[None,3800,None,5200,None,12400,None,3000][k%8]
Work | ref Works ~ py:[None,'Hand pump near the school',None,'Drain on Lake Road',None,'Festival tent',None,'Drain on Lake Road'][k%8]
Paid By | list Paid By ~ Cash, UPI
Bill No | text ~ py:'B'+str(31+k) if k%2 else None
Notes | note''', sample=13, rows=800, colours=[('Bill No', 'AND({Money Out}<>"",{Bill No}="")', AMBER)]),
        slip('Decision Slip', 'Choose a decision number. Print it for the board, or send a photo to the group.', 'Decisions.Decision No', 'Decision',
             [('Meeting No', 'num', 'Meeting No'), ('Subject', 'text', 'Subject'), ('What Was Decided', 'text', 'What Was Decided'), ('Who Does It', 'text', 'Who Does It'), ('Do It Before', 'date', 'Do It Before'), ('Status', 'text', 'Status')], foot='Our own notes, not an official register.', pick=16),
        by_month('Your twelve months side by side.', ('Meetings', 'num', 'MCOUNT([Meetings.Date])'), ('People', 'num', 'MSUM([Meetings.People]|[Meetings.Date])'), ('Requests', 'num', 'MCOUNT([Requests.Date])'),
                 ('Money In', 'money', 'MSUM([Money.Money In]|[Money.Date])'), ('Money Out', 'money', 'MSUM([Money.Money Out]|[Money.Date])'))],
    dashboard=dict(
        cards=[('Decisions still open', 'num', 'COUNT([Decisions.Days Late])', 'amber'), ('Decisions that are late', 'num', 'COUNTIF([Decisions.Days Late],">0")', 'red'), ('Requests still open', 'num', 'SUM([Requests.Open Now])', 'amber'),
               ('Meetings this year', 'num', 'COUNTIFS([Meetings.Date],">="&START,[Meetings.Date],"<"&EDATE(START,12))'), ('Money in the box', 'money', 'SUM([Money.Money In])-SUM([Money.Money Out])'), ('Requests this month', 'num', 'MCOUNT([Requests.Date])')],
        top=('What has to be done first?', 'Decisions', 'Sort', 'small', ['Decision No', 'What Was Decided', 'Who Does It', 'Do It Before', 'Days Late']),
        months=['Meetings', 'People', 'Requests', 'Money In', 'Money Out'], chart=['Money In', 'Money Out'], group=('What people ask for', 'Requests', 'Subject', None, 'Date')),
    example='Decisions',
    steps=['At the meeting: one row on Meetings, and one row on Decisions for each thing you decide.', 'Every decision gets one name and one day. Without a name nobody does it.', 'Begin the next meeting with the Dashboard: it shows what is late.'],
    help={'Do It Before': 'The day on which the group wants to see it done.', 'Who Does It': 'One name, not a group.', 'Told To': 'The person or the office you told about it.'})

PACK = (HOMES, 'Village And Colony Group', 'Meeting Notes And Task', 'village groups, youth clubs and colony committees',
        'Everybody said yes at the meeting. Three weeks later nobody remembers who wanted to call the man for the pump.',
        ['Meetings', 'Decisions', 'Requests', 'Works', 'Money'], ['meeting notes', 'village committee', 'decision log', 'community group', 'meeting minutes'],
        ('village', 'meeting', 'decisions', 'colony'))
