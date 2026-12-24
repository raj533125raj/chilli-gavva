"""A dance or music class: batches with seats, monthly fees, costumes and other extras, share of the teacher."""
import datetime as dt

from india_books import AMBER, ORDER, PAID_BY, RED, _due, _expenses, monthly_rows
from india_kit import by_month, log, months, people, slip
from india_packs import SHOPS

BOOK = dict(
    key='dance', title='Dance And Music Class Book', shop='Nritya Kala Class', accent='#BE123C', first_month=6,
    who='For dance and music teachers with batches, monthly fees and stage shows.',
    lists={'For What': ['Joining fee', 'Costume', 'Exam fee', 'Stage show', 'Book or instrument', 'Other'], 'Paid By': PAID_BY, 'Reason': ['Not well', 'Family work', 'No message', 'Function', 'Exam at school', 'Other'],
           'Yes or No': ['Yes', 'No'], 'Expense Type': ['Hall rent', 'Electricity', 'Teachers', 'Costumes', 'Sound and lights', 'Travel', 'Advertising', 'Other']},
    pools={'batches': [('Dance beginners', 'Mon, Wed', '17:00', 'Meena', 8), ('Dance seniors', 'Tue, Thu', '18:00', 'Meena', 6), ('Singing', 'Saturday', '10:00', 'Gopal', 6), ('Keyboard', 'Sunday', '09:00', 'Gopal', 4)],
           'learned': ['First steps, line 1 to 4', 'Hand signs', 'Morning song, first part', 'Slow and fast rhythm', 'Song for the show'],
           'fits': {'Hall rent': 'Hall for the month', 'Teachers': 'Teacher pay', 'Costumes': ['Cloth for skirts', 'Ankle bells'], 'Sound and lights': 'Speaker for one day', 'Travel': 'Auto to the show', 'Advertising': 'Pamphlets',
                    'Exam fee': None, 'Dance beginners': ['First steps, line 1 to 4', 'Hand signs'], 'Dance seniors': ['Slow and fast rhythm', 'Song for the show'], 'Singing': 'Morning song, first part', 'Keyboard': 'Left hand, page 6'}},
    tabs=[
        people('Batches', 'Every batch once: days, time, teacher and seats. Free seats fill in by themselves.', '''
Batch | text ~ py:pool['batches'][k][0]
Days | text ~ py:pool['batches'][k][1]
Time | text ~ py:pool['batches'][k][2]
Teacher | text ~ py:pool['batches'][k][3]
Seats | num ~ py:pool['batches'][k][4]
Students Now | =num COUNTIFS([Students.Batch],{Batch},[Students.Left On],"")
Free Seats | =num MAX(0,{Seats#}-{Students Now#})
Fees This Month | =money SUMIFS([Fees.Amount],[Fees.Batch],{Batch},[Fees.Date],">="&SHOWN,[Fees.Date],"<"&EDATE(SHOWN,1))
Share Percent | pct ~ py:[0,0,50,50][k]
Share | =money ROUND({Fees This Month#}*{Share Percent#}/100,0)''', sample=4, rows=40),
        people('Students', 'Every student once. What is due and what is paid fill in by themselves.', f'''
Student | text
Parent | text ~ py:['Mr Rao','Mrs Devi','Mr Khan','Mrs Joseph','Mr Singh','Mrs Naidu'][k%6]
Phone | phone
Batch | ref Batches ~ each
Joined On | date ~ py:start+dt.timedelta(days=3+(k%4)*31)
Left On | date ~ none
Monthly Fee | money ~ py:[700,900,600,800][k%4]
Old Balance | money ~ none
Due Till Today | =money {{Old Balance#}}+IF({{Joined On#}}=0,0,{_due('Joined On', 'Left On')}*{{Monthly Fee#}})
Paid | =money SUMIFS([Fees.Amount],[Fees.Student],{{Student}},[Fees.Date],">="&START)
Extras Open | =money SUMIFS([Extras.Balance],[Extras.Student],{{Student}})
Balance | =money {{Due Till Today#}}-{{Paid#}}+{{Extras Open#}}
Days Absent | =num COUNTIF([Absent.Student],{{Student}})
''' + ORDER, sample=16, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Fees', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Student | ref Students
For Month | month
Amount | money
Paid By | list Paid By
Batch | =text LOOKT({Student}|Students|Batch)
Month Number | =num MNUM({For Month})''', sample_rows=monthly_rows('Students', 'Student', 'Monthly Fee', 'Joined On'), rows=1800),
        months('Fees By Month', 'Who has paid which month. Red means: that month has begun and nothing was paid.', 'Students',
               'SUMIFS([Fees.Amount],[Fees.Student],{NAME},[Fees.Month Number],MONTH(MS))', red=True, since='Joined On', until='Left On'),
        log('Extras', 'Joining fee, costume, exam: everything that is not the monthly fee.', '''
Date | date
Student | ref Students ~ each
For What | list For What ~ Joining fee, Costume, Costume, Exam fee
Amount | money ~ py:{'Joining fee':500,'Costume':1500,'Exam fee':350}[row['For What']]
Paid | money ~ py:row['Amount'] if k%5 else round(row['Amount']/2,-1)
Balance | =money {Amount#}-{Paid#}
Costume Given Back | list Yes or No ~ py:'Yes' if row['For What']=='Costume' and k%3 else None
Notes | note''', sample=18, rows=600, colours=[('Balance', 'N({Balance})>0', AMBER)]),
        log('Absent', 'Write only the students who did not come. That is quicker than ticking everybody.', '''
Date | date
Student | ref Students
Reason | list Reason
Parent Told | list Yes or No ~ Yes, Yes, No
Notes | note''', sample=20, rows=1000),
        log('Lessons', 'What you taught, and what to practise at home.', '''
Date | date
Batch | ref Batches ~ each
Lesson | text ~ for Batch
Practice At Home | text ~ py:['Ten minutes every day','Watch the video again','Sing with the tune'][k%3]
Notes | note''', sample=28, rows=600),
        log('Stage Shows', 'Every show and competition, with place, date and what comes in and goes out.', '''
Date | date ~ py:[start+dt.timedelta(days=75),start+dt.timedelta(days=140),today+dt.timedelta(days=32)][k]
Show | text ~ py:['Independence Day','Dussehra evening','Republic Day'][k]
Place | text ~ py:['Town Hall','Ganesh Temple','School ground'][k]
Batch | ref Batches ~ py:['Dance seniors','Singing','Dance beginners'][k]
Money In | money ~ py:[4000,2500,None][k]
Money Out | money ~ py:[2600,900,None][k]
Left | =money {Money In#}-{Money Out#}
Notes | note''', sample=3, rows=300),
        _expenses(sample=14),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Fees.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Student', 'text', 'Student'), ('Batch', 'text', 'Batch'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Extras', 'money', 'MSUM([Extras.Paid]|[Extras.Date])'), ('Stage Shows', 'money', 'MSUM([Stage Shows.Left]|[Stage Shows.Date])'),
                 ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Fees}+{Extras}+{Stage Shows}-{Expenses}'), ('Absent', 'num', 'MCOUNT([Absent.Date])'))],
    dashboard=dict(
        cards=[('Fees this month', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Fees still to come', 'money', 'SUMIF([Students.Balance],">0")', 'amber'), ('Students who owe fees', 'num', 'COUNT([Students.Sort])', 'red'),
               ('Students', 'num', 'COUNTA([Students.Student])-COUNT([Students.Left On])'), ('Free seats', 'num', 'SUM([Batches.Free Seats])'), ('Share of the teachers this month', 'money', 'SUM([Batches.Share])')],
        top=('Whose fees are still to come?', 'Students', 'Sort', 'large', ['Student', 'Phone', 'Batch', 'Extras Open', 'Balance']),
        months=['Fees', 'Extras', 'Stage Shows', 'Expenses', 'Left'], chart=['Fees', 'Expenses'], group=('Which extras people pay for', 'Extras', 'For What', 'Amount', 'Date')),
    example='Extras', holidays=True,
    steps=['Write your batches first: days, time, teacher and seats.', 'Write every student once, with the joining date and the monthly fee.', 'When a fee comes: one row on the Fees tab. Costumes and exams go to the Extras tab.'],
    help={'Left On': 'Only when the student stops. Fees stop with that month.', 'Month Number': 'Fills in by itself. The month table needs it.', 'Costume Given Back': 'Only for a costume that belongs to the class.',
          'Share Percent': 'The share you agreed on with the teacher. Type 0 when there is no share.'})

PACK = (SHOPS, 'Dance And Music Class', 'Batch And Fee', 'dance and music teachers who run batches and collect fees every month',
        'Fees, costume money and seats are in the head of the teacher, and before every stage show the same phone calls begin again.',
        ['Batches', 'Students', 'Fees', 'Extras', 'Stage Shows'], ['dance class fees', 'music class', 'batch register', 'dance teacher', 'costume money'],
        ('dance', 'music', 'batches', 'costume'))
