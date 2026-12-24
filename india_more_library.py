"""A small library or reading room: books lent and brought back, fines, monthly fees, seats."""
import datetime as dt

from india_books import AMBER, ORDER, PAID_BY, RED, _due, _expenses, monthly_rows
from india_kit import by_month, log, months, people, slip
from india_packs import SHOPS

OUT = 'OR({Lent On#}=0,{Back On#}>0)'
BOOK = dict(
    key='library', title='Library And Reading Room Book', shop='Gyan Library', accent='#1E40AF', first_month=4,
    who='For small libraries and reading rooms with members, seats and books to lend.',
    settings=[('Days a member may keep a book', 'num', 14), ('Fine for each late day in rupees', 'num', 0)], settings_shown={'Fine for each late day in rupees': 2},
    lists={'Book Type': ['Story', 'Exam books', 'Children', 'History', 'Science', 'Religion', 'Newspaper and magazine', 'Other'], 'Paid By': PAID_BY,
           'Expense Type': ['Rent', 'Electricity', 'Internet', 'New books', 'Newspapers', 'Staff', 'Repair', 'Other']},
    pools={'books': [('Village stories', 'Story'), ('Maths practice', 'Exam books'), ('Birds of our garden', 'Children'), ('Old temples', 'History'), ('General knowledge', 'Exam books'), ('Light and sound', 'Science'), ('Moon tales', 'Children'),
                     ('The long road', 'Story'), ('English grammar', 'Exam books'), ('Plants at home', 'Science'), ('River of songs', 'Story'), ('Kings and forts', 'History'), ('Reasoning practice', 'Exam books'), ('Clever rabbit', 'Children')],
           'writers': ['R. Mohan', 'S. Lata', 'K. Nair', 'P. Joshi'], 'fits': {'New books': ['Two exam books', 'Story books'], 'Newspapers': 'Newspapers of the month'}},
    tabs=[
        people('Books', 'Every book once, with the number on its back. Who has it fills in by itself.', '''
Book No | text ~ py:'B-%03d' % (k+1)
Title | text ~ py:pool['books'][k][0]
Writer | text ~ @writers
Book Type | list Book Type ~ py:pool['books'][k][1]
Shelf | text ~ py:'ABC'[k%3]+str(1+k//3)
Out Now | =num COUNTIFS([Lending.Book No],{Book No},[Lending.Is Out],1)
Where | =text IF({Out Now#}>0,W(Lent),W(On the shelf))
Times Lent | =num COUNTIF([Lending.Book No],{Book No})
Notes | note''', sample=14, rows=1000, colours=[('Where', 'N({Out Now})>0', AMBER)]),
        people('Members', 'Every member once. Fees and books fill in by themselves.', f'''
Member | text
Phone | phone
Seat No | text ~ py:'S'+str(k+1) if k%3 else None
Joined On | date ~ py:start+dt.timedelta(days=3+(k%5)*30)
Left On | date ~ none
Monthly Fee | money ~ py:900 if k%3 else 200
Old Balance | money ~ none
Due Till Today | =money {{Old Balance#}}+IF({{Joined On#}}=0,0,{_due('Joined On', 'Left On')}*{{Monthly Fee#}})
Fines Open | =money SUMIFS([Lending.Fine Open],[Lending.Member],{{Member}})
Paid | =money SUMIFS([Fees.Amount],[Fees.Member],{{Member}},[Fees.Date],">="&START)
Balance | =money {{Due Till Today#}}+{{Fines Open#}}-{{Paid#}}
Books At Home | =num COUNTIFS([Lending.Member],{{Member}},[Lending.Is Out],1)
''' + ORDER, sample=14, rows=300, colours=[('Balance', 'N({Balance})>0', RED)]),
        log('Lending', 'One row for each book that goes out. Write the day when it comes back.', f'''
Lent On | date ~ py:today-dt.timedelta(days=int((59-k)**1.33))
Book No | ref Books ~ py:'B-%03d' % {{31:13,44:12}}.get(k,1+(k*5)%11)
Title | =text LOOKT({{Book No}}|Books|Title)
Member | ref Members
Phone | =text LOOKT({{Member}}|Members|Phone)
Bring Back By | =date {{Lent On#}}+SET(Days a member may keep a book)
Back On | date ~ py:row['Lent On']+dt.timedelta(days=5+(k*7)%13) if row['Lent On']+dt.timedelta(days=5+(k*7)%13)<today and k not in (31,44) else None
Days Late | =num MAX(0,IF({{Back On#}}>0,{{Back On#}},TODAY())-{{Bring Back By#}})
Fine | =money {{Days Late#}}*SET(Fine for each late day in rupees)
Fine Paid | money ~ py:2*(5+(k*7)%13-14) if 5+(k*7)%13>14 and k%2 and row['Back On'] else None
Fine Open | =money MAX(0,{{Fine#}}-{{Fine Paid#}})
Is Out | =num IF({OUT},0,1)
Sort | =num IF({OUT},"",{{Bring Back By#}}+{{ROW}}/10000)''', sample=60, rows=2000,
            colours=[('Days Late', 'N({Days Late})>0', RED)]),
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
        log('Asked For', 'What members asked for and you did not have. Buy it when many ask.', '''
Date | date
What They Want | text ~ py:['Bank exam book','Comics','Cook book','Bank exam book'][k%4]
Member | ref Members
Notes | note''', sample=9, rows=300),
        _expenses(sample=12),
        slip('Fee Receipt', 'Choose a receipt number. The page is ready to print or to send as a photo.', 'Fees.Receipt No', 'Receipt',
             [('Date', 'date', 'Date'), ('Member', 'text', 'Member'), ('For Month', 'text', 'For Month'), ('Amount', 'rate', 'Amount'), ('Paid By', 'text', 'Paid By')]),
        by_month('Your twelve months side by side.', ('Fees', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Fines', 'money', 'MSUM([Lending.Fine Paid]|[Lending.Back On])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Fees}+{Fines}-{Expenses}'),
                 ('Books Lent', 'num', 'MCOUNT([Lending.Lent On])'))],
    dashboard=dict(
        cards=[('Books lent out now', 'num', 'SUM([Lending.Is Out])'), ('Books that are late', 'num', 'COUNTIFS([Lending.Is Out],1,[Lending.Days Late],">0")', 'red'), ('Members', 'num', 'COUNTA([Members.Member])-COUNT([Members.Left On])'),
               ('Fees this month', 'money', 'MSUM([Fees.Amount]|[Fees.Date])'), ('Fees still to come', 'money', 'SUMIF([Members.Balance],">0")', 'amber'), ('Fines still to come', 'money', 'SUM([Lending.Fine Open])', 'amber')],
        top=('Which book has to come back next?', 'Lending', 'Sort', 'small', ['Book No', 'Title', 'Member', 'Phone', 'Bring Back By', 'Days Late']),
        months=['Fees', 'Fines', 'Expenses', 'Left', 'Books Lent'], chart=['Fees', 'Expenses'], group=('Who reads most', 'Lending', 'Member', None, 'Lent On')),
    example='Lending',
    steps=['On the Settings tab type how many days a member may keep a book, and the fine for a late day, or 0.', 'Write every book and every member once. Stick the number on the back of the book.',
           'When a book goes out: one row on Lending. When it comes back, write the day in the same row.'],
    help={'Left On': 'Only when the member stops. Fees stop with that month.', 'Month Number': 'Fills in by itself. The month table needs it.', 'Seat No': 'Only when the member has a fixed seat in the reading room.', 'Back On': 'Leave empty until the book is back.'})

PACK = (SHOPS, 'Library And Reading Room', 'Book Lending And Fee', 'library and reading room owners with members, seats and books to lend',
        'A lent book is forgotten, a seat is promised twice, and the monthly fee is asked only when the owner remembers it.',
        ['Books', 'Members', 'Lending', 'Fees', 'Asked For'], ['library register', 'reading room', 'book lending list', 'study room fees', 'library members'],
        ('library', 'reading', 'lending', 'members'))
