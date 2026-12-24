"""A gym: plans that end on a day, who has to renew, machines and their service. No health or training advice."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS


def _plans(book, rng):
    """Each member takes a plan, and most of them take the next one when it ends."""
    out, plans = [], {p['Plan']: p for p in samples(book, book.tab('Plans'))}
    for k, member in enumerate(samples(book, book.tab('Members'))):
        start, plan = member['Joined On'], plans[['1 month', '3 months', '1 month', '6 months'][k % 4]]
        for n in range(12):
            month = start.month - 1 + n * plan['Months']
            begin = dt.date(start.year + month // 12, month % 12 + 1, min(start.day, 28))
            if begin > book.today or (k in (5, 11) and n * plan['Months'] >= 3):
                break
            late = k in (4, 8, 13) and (book.today - begin).days < 80
            out.append({'Date': begin, 'Member': member['Member'], 'Plan': plan['Plan'], 'Start On': begin, 'Price': plan['Price'], 'Paid': plan['Price'] // 2 if late else plan['Price'], 'Paid By': ['UPI', 'Cash', 'UPI'][(k + n) % 3]})
    out.sort(key=lambda r: r['Date'])
    for number, row in enumerate(out, 1):
        row['Receipt No'] = number
    return out


BOOK = dict(
    key='gym', title='Gym Member And Plan Book', shop='Iron Corner Gym', accent='#4338CA', first_month=4,
    who='For gym and fitness room owners with monthly, three-month and yearly plans.',
    lists={'Timing': ['Morning', 'Evening', 'Any time'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'],
           'Expense Type': ['Rent', 'Electricity', 'Trainer', 'Cleaning', 'Machine repair', 'Water', 'Advertising', 'Other']},
    pools={'plans': [('1 month', 1, 900), ('3 months', 3, 2400), ('6 months', 6, 4200), ('1 year', 12, 7500)],
           'machines': [('Treadmill 1', 3), ('Treadmill 2', 3), ('Cycle', 6), ('Cable machine', 6), ('Bench', 12)],
           'fits': {'Trainer': 'Trainer pay', 'Machine repair': 'Belt for the treadmill', 'Cleaning': 'Cleaning for the month', 'Water': 'Water cans', 'Advertising': 'Pamphlets'}},
    tabs=[
        people('Plans', 'Your plans once: how many months and what they cost.', '''
Plan | text ~ py:pool['plans'][k][0]
Months | num ~ py:pool['plans'][k][1]
Price | money ~ py:pool['plans'][k][2]
Members Now | =num COUNTIFS([Memberships.Plan],{Plan},[Memberships.Days Left],">=0")
Notes | note''', sample=4, rows=40),
        people('Members', 'Every member once. The day the plan ends fills in by itself.', '''
Member | text
Phone | phone
Timing | list Timing ~ Morning, Evening, Evening
Joined On | date ~ py:start+dt.timedelta(days=4+(k*49)%236)
Locker No | text ~ py:'L'+str(k+1) if k%3==0 else None
Left On | date ~ none
Plan Ends On | =date IF({Member}="","",IF(COUNTIFS([Memberships.Member],{Member},[Memberships.Renewed],0)=0,"",SUMIFS([Memberships.Ends On],[Memberships.Member],{Member},[Memberships.Renewed],0)))
Balance | =money SUMIFS([Memberships.Balance],[Memberships.Member],{Member})
Notes | note''', sample=18, rows=400, colours=[('Balance', 'N({Balance})>0', RED), ('Plan Ends On', 'AND(ISNUMBER({Plan Ends On}),{Left On}="",N({Plan Ends On})<TODAY())', RED)]),
        log('Memberships', 'One row each time somebody takes or renews a plan. The last day fills in by itself.', '''
Receipt No | num ~ no 1
Date | date
Member | ref Members
Plan | ref Plans
Start On | date
Ends On | =date IF({Start On#}=0,"",EDATE({Start On#},LOOK({Plan}|Plans|Months))-1)
Price | money
Paid | money
Paid Later | money
Balance | =money {Price#}-{Paid#}-{Paid Later#}
Paid By | list Paid By
Renewed | =num IF({Start On#}=0,"",COUNTIFS([Memberships.Member],{Member},[Memberships.Start On],">"&{Start On#}))
Days Left | =num IF(OR({Start On#}=0,{Renewed#}>0,LOOK({Member}|Members|Left On)>0),"",{Ends On#}-TODAY())
Sort | =num IF(ISNUMBER({Days Left}),IF({Days Left#}<=WARN,{Ends On#}+{ROW}/10000,""),"")''', sample_rows=_plans, rows=2000, example=True,
            colours=[('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<0)', RED), ('Days Left', 'AND(ISNUMBER({Days Left}),N({Days Left})<=7)', AMBER), ('Balance', 'N({Balance})>0', AMBER)]),
        log('Visits', 'Count the heads: how many came in the morning and in the evening.', '''
Date | date ~ py:today-dt.timedelta(days=39-k)
Morning | num ~ 4-9
Evening | num ~ 7-14
All Day | =num {Morning#}+{Evening#}
Notes | note''', sample=40, rows=400),
        people('Machines', 'Every machine once. The next service day fills in by itself.', '''
Machine | text ~ py:pool['machines'][k][0]
Last Service | date ~ py:today-dt.timedelta(days=[80,95,40,120,200][k])
Every How Many Months | num ~ py:pool['machines'][k][1]
Next Service | =date IF(OR({Last Service#}=0,{Every How Many Months#}=0),"",EDATE({Last Service#},{Every How Many Months#}))
Broken Now | list Yes or No ~ py:'Yes' if k==4 else 'No'
Notes | note''', sample=5, rows=80, colours=[('Next Service', 'AND(ISNUMBER({Next Service}),N({Next Service})<=TODAY())', RED), ('Broken Now', 'IS({Broken Now}|Yes)', RED)]),
        _expenses(sample=10),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Memberships.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Member', 'text', 'Member'), ('Plan', 'text', 'Plan'), ('Start On', 'date', 'Start On'), ('Ends On', 'date', 'Ends On'), ('Price', 'rate', 'Price'), ('Balance', 'rate', 'Balance')], pick=20),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Memberships.Paid]|[Memberships.Date])+MSUM([Memberships.Paid Later]|[Memberships.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'),
                 ('Left', 'money', '{Fees}-{Expenses}'), ('Plans Sold', 'num', 'MCOUNT([Memberships.Date])'), ('New Members', 'num', 'MCOUNT([Members.Joined On])'))],
    dashboard=dict(
        cards=[('Members with a running plan', 'num', 'COUNTIF([Memberships.Days Left],">=0")'), ('Plans that end in 7 days', 'num', 'COUNTIFS([Memberships.Days Left],">=0",[Memberships.Days Left],"<=7")', 'amber'), ('Ended and not renewed', 'num', 'COUNTIF([Memberships.Days Left],"<0")', 'red'),
               ('Fees this month', 'money', 'MSUM([Memberships.Paid]|[Memberships.Date])+MSUM([Memberships.Paid Later]|[Memberships.Date])'), ('Fees still to come', 'money', 'SUM([Memberships.Balance])', 'amber'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Whom to call: the plan ends or has ended', 'Memberships', 'Sort', 'small', ['Member', 'Plan', 'Ends On', 'Days Left', 'Balance']),
        months=['Fees', 'Expenses', 'Left', 'Plans Sold', 'New Members'], chart=['Fees', 'Expenses'], group=('Which plans people take', 'Memberships', 'Plan', 'Price', 'Date')),
    example='Memberships',
    steps=['Write your plans first, with months and price. Then every member once.', 'When somebody takes or renews a plan: one row on Memberships.', 'Open the Dashboard in the morning and call the people whose plan ends.'],
    help={'Renewed': 'Fills in by itself: 0 means this is the last plan of the member.', 'Left On': 'Only when the member stops. Then the name leaves the call list.', 'Start On': 'The first day of this plan.'})

PACK = (SHOPS, 'Gym Owner', 'Member Fee And Renewal', 'gym and fitness room owners who sell plans for one, three or six months',
        'Plans end quietly. Nobody calls the member, the member stays at home, and the owner notices it two months later.',
        ['Plans', 'Members', 'Memberships', 'Visits', 'Machines'], ['gym members', 'gym fee tracker', 'membership renewal', 'fitness studio', 'gym register'],
        ('gym', 'renewal', 'plans', 'membership'))
