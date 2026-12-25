"""A driving school: lessons left, test days, fees, papers of the cars. No legal advice."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS


def _payments(book, rng):
    out = []
    for k, s in enumerate(samples(book, book.tab('Students'))):
        out.append({'Date': s['Joined On'], 'Student': s['Student'], 'Amount': s['Fee'] // 2, 'Paid By': ['UPI', 'Cash'][k % 2]})
        later = s['Joined On'] + dt.timedelta(days=12)
        if later <= book.today and k % 9 != 7:
            out.append({'Date': later, 'Student': s['Student'], 'Amount': s['Fee'] - s['Fee'] // 2, 'Paid By': ['UPI', 'Cash'][(k + 1) % 2]})
    out.sort(key=lambda r: r['Date'])
    return [{'Receipt No': n, **row} for n, row in enumerate(out, 1)]


def _lessons(book, rng):
    out, size = [], {c['Course']: c['Lessons'] for c in samples(book, book.tab('Courses'))}
    for k, s in enumerate(samples(book, book.tab('Students'))):
        for n in range(size[s['Course']]):
            day = s['Joined On'] + dt.timedelta(days=2 + n * 2)
            if day > book.today + dt.timedelta(days=2):
                break
            came = None if day > book.today else 'No' if (k + n) % 13 == 5 else 'Yes'
            out.append({'Date': day, 'From Time': ['06:30', '07:30', '17:00', '18:00'][k % 4], 'Student': s['Student'], 'Teacher': ['Imran', 'Lakshmi'][k % 2], 'Car': 'Scooter' if 'Scooter' in s['Course'] else ['Small car 1', 'Small car 2'][k % 2],
                        'Kilometres': rng.randint(6, 11) if came == 'Yes' else None, 'Came': came})
    return sorted(out, key=lambda r: (r['Date'], r['From Time']))


BOOK = dict(
    key='driving', title='Driving School Book', shop='Safe Road Driving School', accent='#B45309', first_month=4,
    who='For driving schools with one or more cars, daily lessons and test days.',
    lists={'Test Result': ['Passed', 'Try again', 'Did not go'], 'Paid By': PAID_BY, 'Yes or No': ['Yes', 'No'], 'Expense Type': ['Petrol', 'Teacher pay', 'Car service', 'Tyres', 'Car papers', 'Office rent', 'Advertising', 'Other']},
    pools={'courses': [('Car, 15 lessons', 15, 4500), ('Car, 10 lessons', 10, 3200), ('Scooter, 8 lessons', 8, 1800)],
           'fits': {'Petrol': 'Petrol for the week', 'Teacher pay': 'Teacher pay', 'Car service': 'Oil and filter', 'Tyres': 'One tyre', 'Office rent': 'Rent for the month', 'Advertising': 'Pamphlets'}},
    tabs=[
        people('Courses', 'Your courses once: how many lessons and the usual price.', '''
Course | text ~ py:pool['courses'][k][0]
Lessons | num ~ py:pool['courses'][k][1]
Price | money ~ py:pool['courses'][k][2]
Students | =num COUNTIFS([Students.Course],{Course})
Notes | note''', sample=3, rows=30),
        people('Students', 'Every student once. Lessons left and money still to come fill in by themselves.', '''
Student | text
Phone | phone
Course | ref Courses ~ each
Joined On | date ~ py:today-dt.timedelta(days=int((17-k)**1.96))
Fee | money ~ py:pool['courses'][k%3][2]
Paid | =money SUMIFS([Payments.Amount],[Payments.Student],{Student})
Balance | =money {Fee#}-{Paid#}
Lessons Done | =num SUMIFS([Lessons.Counts],[Lessons.Student],{Student})
Lessons Left | =num IF({Course}="","",MAX(0,LOOK({Course}|Courses|Lessons)-{Lessons Done#}))
Learner Paper Until | date ~ py:row['Joined On']+dt.timedelta(days=175)
Test Day | date ~ py:row['Joined On']+dt.timedelta(days=42)
Test Result | list Test Result ~ py:None if row['Test Day']>today else 'Try again' if k%6==4 else 'Passed'
Sort | =num IF(OR({Test Day#}=0,{Test Day#}<TODAY(),{Test Result}<>""),"",{Test Day#}+{ROW}/10000)
Notes | note''', sample=18, rows=500, colours=[('Balance', 'N({Balance})>0', RED), ('Test Day', 'AND(ISNUMBER({Sort}),N({Test Day})<=TODAY()+14)', AMBER),
                ('Learner Paper Until', 'AND(NOT(IS({Test Result}|Passed)),N({Learner Paper Until})>0,N({Learner Paper Until})<=TODAY()+30)', RED)]),
        log('Lessons', 'One row for each lesson. Write tomorrow in the evening, and Yes when the student came.', '''
Date | date
From Time | text
Student | ref Students
Teacher | text
Car | ref Cars
Kilometres | num
Came | list Yes or No
Counts | =num IF(IS({Came}|Yes),1,0)
Notes | note''', sample_rows=_lessons, rows=5000, example=True, colours=[('Came', 'IS({Came}|No)', RED)]),
        log('Payments', 'One row for each payment. Two parts for one course: two rows.', '''
Receipt No | num ~ no 1
Date | date
Student | ref Students
Amount | money
Paid By | list Paid By
Notes | note''', sample_rows=_payments, rows=1500),
        people('Cars', 'Every car once: kilometres, next service, and until when the papers run.', '''
Car | text ~ py:['Small car 1','Small car 2','Scooter'][k]
Kilometres At The Start | num ~ py:[42100,18750,9300][k]
Kilometres Now | =num {Kilometres At The Start#}+SUMIFS([Lessons.Kilometres],[Lessons.Car],{Car})
Next Service At | num ~ py:[43000,20000,10000][k]
Kilometres To Go | =num IF({Next Service At#}=0,"",{Next Service At#}-{Kilometres Now#})
Insurance Until | date ~ py:today+dt.timedelta(days=[21,190,88][k])
Smoke Paper Until | date ~ py:today+dt.timedelta(days=[120,-3,64][k])
Notes | note''', sample=3, rows=30, colours=[('Kilometres To Go', 'AND(ISNUMBER({Kilometres To Go}),N({Kilometres To Go})<=200)', RED),
               ('Insurance Until', 'AND(N({Insurance Until})>0,N({Insurance Until})<=TODAY()+30)', RED), ('Smoke Paper Until', 'AND(N({Smoke Paper Until})>0,N({Smoke Paper Until})<=TODAY()+30)', RED)]),
        _expenses(sample=11),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Payments.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Student', 'text', 'Student'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')], pick=20),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Fees}-{Expenses}'),
                 ('New Students', 'num', 'MCOUNT([Students.Joined On])'), ('Kilometres', 'num', 'MSUM([Lessons.Kilometres]|[Lessons.Date])'))],
    dashboard=dict(
        cards=[('Lessons today', 'num', 'COUNTIF([Lessons.Date],TODAY())'), ('Tests in the next 14 days', 'num', 'COUNTIFS([Students.Sort],">=1",[Students.Sort],"<"&(TODAY()+15))', 'amber'),
               ('Car papers that end in 30 days', 'num', 'COUNTIFS([Cars.Insurance Until],">0",[Cars.Insurance Until],"<="&(TODAY()+30))+COUNTIFS([Cars.Smoke Paper Until],">0",[Cars.Smoke Paper Until],"<="&(TODAY()+30))', 'red'),
               ('Fees this month', 'money', 'MSUM([Payments.Amount]|[Payments.Date])'), ('Fees still to come', 'money', 'SUM([Students.Balance])', 'amber'), ('Expenses this month', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])')],
        top=('Who has the next test?', 'Students', 'Sort', 'small', ['Student', 'Phone', 'Test Day', 'Lessons Left', 'Balance']),
        months=['Fees', 'Expenses', 'Left', 'New Students', 'Kilometres'], chart=['Fees', 'Expenses'], group=('Which courses people take', 'Students', 'Course', 'Fee', 'Joined On')),
    example='Lessons',
    steps=['Write your courses and your cars first.', 'Every student once, with the course, the fee and the test day.', 'Every lesson is one row. Lessons left and kilometres count themselves.'],
    help={'Learner Paper Until': 'The last day written on the paper of the student.', 'Smoke Paper Until': 'The last day written on the pollution paper of the car.', 'Next Service At': 'At how many kilometres the car goes to the workshop.'})

PACK = (SHOPS, 'Driving School Owner', 'Lesson Schedule And Fee', 'driving school owners with one to five cars',
        'Two students stand at one car at half past six, nobody knows how many lessons are left, and the insurance paper of the car ended last week.',
        ['Courses', 'Students', 'Lessons', 'Payments', 'Cars'], ['driving school', 'lesson schedule', 'driving lessons', 'student fee record', 'car papers'],
        ('driving', 'lessons', 'cars', 'test day'))
