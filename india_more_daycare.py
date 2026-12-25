"""A day care: children, who may fetch them, fees, late fetching, what the parents want to know in the evening. No health advice."""
import datetime as dt

from india_books import AMBER, ORDER, PAID_BY, RED, _due, _expenses, monthly_rows
from india_kit import by_month, log, months, people, slip
from india_packs import SHOPS

BOOK = dict(
    key='daycare', title='Day Care Book', shop='Little Nest Day Care', accent='#B45309', first_month=4,
    who='For day care centres and crèches with up to 25 children.',
    settings=[('Rupees for each half hour of late fetching', 'num', 0)], settings_shown={'Rupees for each half hour of late fetching': 50},
    lists={'How Much': ['Everything', 'Half', 'A little', 'Nothing'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'],
           'Expense Type': ['Rent', 'Electricity', 'Helper', 'Food', 'Toys and books', 'Cleaning', 'Repair', 'Other']},
    pools={'fits': {'Toys and books': ['Colours and paper', 'Story books'], 'Cleaning': 'Floor cleaner'}},
    tabs=[
        people('Children', 'Every child once, with the people who may fetch it. The fees fill in by themselves.', f'''
Child | text ~ py:['Aarav','Diya','Kabir','Ananya','Rohan','Sara','Vihaan','Meera','Zoya','Arjun','Tara','Ishaan'][k]
Father Or Mother | text ~ py:PEOPLE[k%len(PEOPLE)]
Phone | phone
Second Phone | phone ~ py:'90000 %05d' % (31400+k*137)
Who May Fetch | text ~ py:['Mother, grandfather','Father','Mother, uncle Ravi','Grandmother'][k%4]
Must Not Eat | text ~ py:['Nothing noted','Peanuts','Nothing noted','Egg','Nothing noted'][k%5]
Joined On | date ~ py:start+dt.timedelta(days=2+(k%5)*30)
Left On | date ~ none
Monthly Fee | money ~ 2500-4000/500
Old Balance | money ~ none
Due Till Today | =money {{Old Balance#}}+IF({{Joined On#}}=0,0,{_due('Joined On', 'Left On')}*{{Monthly Fee#}})
Late Fetching | =money SUMIFS([Late Fetching.Amount],[Late Fetching.Child],{{Child}})
Paid | =money SUMIFS([Fees.Amount],[Fees.Child],{{Child}},[Fees.Date],">="&START)
Balance | =money {{Due Till Today#}}+{{Late Fetching#}}-{{Paid#}}
''' + ORDER, sample=12, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Fees', 'One row for each payment, with the month it is for.', '''
Receipt No | num ~ no 1
Date | date
Child | ref Children
For Month | month
Amount | money
Paid By | list Paid By
Month Number | =num MNUM({For Month})''', sample_rows=monthly_rows('Children', 'Child', 'Monthly Fee', 'Joined On'), rows=1000),
        months('Fees By Month', 'Who has paid which month. Red means: that month has begun and nothing was paid.', 'Children',
               'SUMIFS([Fees.Amount],[Fees.Child],{NAME},[Fees.Month Number],MONTH(MS))', red=True, since='Joined On', until='Left On'),
        log('Day Notes', 'A few words for the parents: who came, who ate, who slept.', '''
Date | date ~ py:today-dt.timedelta(days=(59-k)//10)
Child | ref Children ~ each
Came At | text ~ py:['8:30','9:00','9:15'][k%3]
Went At | text ~ py:None if (59-k)//10==0 else ['17:00','17:30','18:15'][k%3]
Lunch | list How Much ~ Everything, Everything, Half, A little
Slept From To | text ~ py:['13:00 to 14:30','13:15 to 14:00','Did not sleep'][k%3]
What We Did | text ~ py:['Painting','Songs','Garden','Building blocks','Stories'][k%5]
Tell The Parents | note ~ py:'Please bring extra clothes' if k%14==5 else None''', sample=60, rows=6500),
        log('Late Fetching', 'One row when a child is fetched late. The amount follows your rule on the Settings tab.', '''
Date | date
Child | ref Children
Minutes Late | num ~ 15-70/5
Amount | =money INT(({Minutes Late#}+29)/30)*SET(Rupees for each half hour of late fetching)
Notes | note''', sample=8, rows=500),
        log('Things To Bring', 'What you asked the parents to bring, until it is there.', '''
Asked On | date ~ py:today-dt.timedelta(days=int((13-k)*4))
Child | ref Children ~ each
Thing | text ~ py:['Extra clothes','Blanket','Water bottle','Family photo','Cap for the garden'][k%5]
Brought | list Yes or No ~ py:'Yes' if k<9 else None
Still Open | =num IF(IS({Brought}|Yes),0,1)''', sample=14, rows=500, colours=[('Still Open', 'N({Still Open})>0', AMBER)]),
        _expenses(sample=22),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Fees.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Child', 'text', 'Child'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Fees}-{Expenses}'),
                 ('Late Fetching', 'num', 'MCOUNT([Late Fetching.Date])'))],
    dashboard=dict(
        cards=[('Children', 'num', 'COUNTA([Children.Child])-COUNT([Children.Left On])'), ('Children noted today', 'num', 'COUNTIF([Day Notes.Date],TODAY())'), ('Things still to bring', 'num', 'SUM([Things To Bring.Still Open])', 'amber'),
               ('Fees this month', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Fees still to come', 'money', 'SUMIF([Children.Balance],">0")', 'amber'), ('Late fetching this month', 'num', 'MCOUNT([Late Fetching.Date])')],
        top=('Whose fees are still to come?', 'Children', 'Sort', 'large', ['Child', 'Father Or Mother', 'Phone', 'Late Fetching', 'Balance']),
        months=['Fees', 'Expenses', 'Left', 'Late Fetching'], chart=['Fees', 'Expenses'], group=('Where the expenses go', 'Expenses', 'Expense Type', 'Amount', 'Date')),
    example='Day Notes',
    steps=['Write every child once, with two phone numbers and the people who may fetch it.', 'During the day: one row for each child on Day Notes. In the evening show it to the parents or send a photo.',
           'When a fee comes: one row on the Fees tab. The month table and the receipt fill in by themselves.'],
    help={'Left On': 'Only when the child stops. Fees stop with that month.', 'Month Number': 'Fills in by itself. The month table needs it.', 'Who May Fetch': 'Only the people the parents have named.',
          'Must Not Eat': 'Write exactly what the parents told you.'})

PACK = (SHOPS, 'Day Care Centre', 'Child Day Note And Fee', 'day care owners who look after up to 25 children',
        'In the evening every parent asks the same: did my child eat, did it sleep, what is still to pay, and the answers are on loose papers.',
        ['Children', 'Fees', 'Day Notes', 'Late Fetching', 'Things To Bring'], ['day care fees', 'daycare daily sheet', 'creche register', 'child day notes', 'day care centre'],
        ('daycare', 'creche', 'children', 'parents'))
