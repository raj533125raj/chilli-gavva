"""A small travel office: bookings with service charge, what suppliers get, refunds that wait."""
import datetime as dt

from india_books import AMBER, PAID_BY, RED, _expenses
from india_kit import by_month, log, people, samples, slip
from india_packs import SHOPS

def _paid(book, rng):
    """Suppliers are paid once a month for the bookings of the month before."""
    due = {}
    for b in samples(book, book.tab('Bookings')):
        if b['Status'] in ('Booked', 'Travelled'):
            due.setdefault((b['Date'].year, b['Date'].month, b['Supplier']), []).append(b['Cost'])
    out = []
    for (year, month, supplier), costs in sorted(due.items()):
        day = dt.date(year + month // 12, month % 12 + 1, 5)
        if day <= book.today:
            out.append({'Date': day, 'Supplier': supplier, 'Amount': sum(costs), 'Paid By': 'UPI'})
    return out


BOOK = dict(
    key='travel', title='Travel Booking Book', shop='Happy Journey Travels', accent='#0F766E', first_month=4,
    who='For small travel offices that book buses, trains, rooms and cars for customers.',
    lists={'Travel Type': ['Bus', 'Train', 'Flight', 'Hotel room', 'Car', 'Group tour', 'Other'], 'Status': ['Asked', 'Booked', 'Travelled', 'Cancelled'], 'Paid By': PAID_BY,
           'Expense Type': ['Rent', 'Electricity', 'Internet', 'Staff', 'Advertising', 'Other']},
    pools={'trips': [('Bus', 'Hyderabad', 'Vijayawada', 550), ('Train', 'Vijayawada', 'Chennai', 480), ('Hotel room', 'Tirupati', 'Tirupati', 1400), ('Car', 'Guntur', 'Araku', 6200), ('Flight', 'Hyderabad', 'Delhi', 5200), ('Bus', 'Nellore', 'Bengaluru', 700)],
           'suppliers': ['City Bus Agency', 'Rail Counter', 'Hill View Rooms', 'Sai Cars', 'Air Ticket Desk']},
    tabs=[
        log('Bookings', 'One row for each booking. Cost and service charge stand apart, so you see what stays with you.', '''
Booking No | num ~ no 101
Date | date ~ py:today-dt.timedelta(days=int((59-k)**1.36))
Customer | text ~ py:PEOPLE[(k*5)%len(PEOPLE)]
Phone | phone
Travel Type | list Travel Type ~ py:pool['trips'][k%6][0]
From | text ~ py:pool['trips'][k%6][1]
To | text ~ py:pool['trips'][k%6][2]
Travel On | date ~ +3-14
People | num ~ py:1+k%4 if k%6!=3 else 5
Supplier | ref Suppliers ~ py:pool['suppliers'][[0,1,2,3,4,0][k%6]]
Cost | money ~ py:pool['trips'][k%6][3]*(1 if row['Travel Type'] in ('Car','Hotel room') else row['People'])
Service Charge | money ~ py:[50,40,150,500,300,50][k%6]*(1 if row['Travel Type'] in ('Car','Hotel room') else row['People'])
Supplier Gets | =money IF(OR(IS({Status}|Cancelled),IS({Status}|Asked)),0,{Cost#})
Stays With You | =money IF(IS({Status}|Cancelled),0,{Service Charge#})
Customer Pays | =money IF(IS({Status}|Cancelled),0,{Cost#}+{Service Charge#})
Paid | money ~ py:(row['Cost']+row['Service Charge'])*(.5 if k in (50,54,57) else 1) if k<59 else None
Balance | =money IF(IS({Status}|Cancelled),0,{Customer Pays#}-{Paid#})
Status | list Status ~ py:'Cancelled' if k in (20,41,52) else 'Travelled' if row['Travel On']<today else 'Asked' if k==59 else 'Booked'
Ticket No | text ~ py:'T'+str(48210+k*37) if k<59 else None
Sort | =num IF(OR({Travel On#}<TODAY(),IS({Status}|Cancelled),IS({Status}|Travelled)),"",{Travel On#}+{ROW}/10000)
Notes | note''', sample=60, rows=1500, example=True, colours=[('Travel On', 'AND(ISNUMBER({Sort}),N({Travel On})<=TODAY()+3)', RED), ('Balance', 'N({Balance})>0', AMBER)]),
        people('Suppliers', 'Bus agencies, rooms, cars: whom you pay. What you still have to pay fills in by itself.', '''
Supplier | text ~ py:pool['suppliers'][k]
Phone | phone
Old Balance | money ~ none
Bookings Cost | =money SUMIFS([Bookings.Supplier Gets],[Bookings.Supplier],{Supplier})
Paid To Them | =money SUMIFS([Paid To Suppliers.Amount],[Paid To Suppliers.Supplier],{Supplier})
Still To Pay | =money {Old Balance#}+{Bookings Cost#}-{Paid To Them#}
Notes | note''', sample=5, rows=80, colours=[('Still To Pay', 'N({Still To Pay})>0', AMBER)]),
        log('Paid To Suppliers', 'One row each time you pay a supplier.', '''
Date | date
Supplier | ref Suppliers
Amount | money
Paid By | list Paid By
Notes | note''', sample_rows=_paid, rows=800),
        log('Refunds', 'A cancelled booking: what comes back to you, and what you gave back to the customer.', '''
Booking No | ref Bookings ~ py:[121,142,153][k]
Cancelled On | date ~ py:today-dt.timedelta(days=[128,48,6][k])
Refund Expected | money ~ py:[900,1100,3900][k]
Came To Us On | date ~ py:today-dt.timedelta(days=[110,30,0][k]) if k<2 else None
Given To Customer | money ~ py:[900,None,None][k]
Given On | date ~ py:today-dt.timedelta(days=109) if k==0 else None
Still To Give | =money {Refund Expected#}-{Given To Customer#}
Notes | note''', sample=3, rows=300, colours=[('Still To Give', 'N({Still To Give})>0', RED)]),
        people('Group Tours', 'Your own tours: seats, cost for the whole group, and what is left.', '''
Tour | text ~ py:['Tirupati, 2 days','Araku, 3 days','Kerala, 6 days'][k]
Start On | date ~ py:today+dt.timedelta(days=[-95,-20,40][k])
Days | num ~ py:[2,3,6][k]
Seats | num ~ py:[40,26,35][k]
Seats Sold | num ~ py:[38,26,17][k]
Seats Free | =num MAX(0,{Seats#}-{Seats Sold#})
Price For One | money ~ py:[1900,3800,9800][k]
Cost Of The Tour | money ~ py:[58000,79000,None][k]
Left | =money IF({Cost Of The Tour#}=0,0,{Seats Sold#}*{Price For One#}-{Cost Of The Tour#})
Notes | note''', sample=3, rows=60),
        _expenses(sample=9),
        slip('Booking Slip', 'Choose a booking number. Print it, or send a photo to the customer.', 'Bookings.Booking No', 'Booking',
             [('Customer', 'text', 'Customer'), ('Travel Type', 'text', 'Travel Type'), ('From', 'text', 'From'), ('To', 'text', 'To'), ('Travel On', 'date', 'Travel On'), ('People', 'num', 'People'), ('Ticket No', 'text', 'Ticket No'),
              ('Customer Pays', 'rate', 'Customer Pays'), ('Balance', 'rate', 'Balance')], pick=57),
        by_month('Your twelve months side by side.', ('Bookings', 'num', 'MCOUNT([Bookings.Date])'), ('Customer Pays', 'money', 'MSUM([Bookings.Customer Pays]|[Bookings.Date])'),
                 ('Service Charge', 'money', 'MSUM([Bookings.Stays With You]|[Bookings.Date])'), ('Group Tours', 'money', 'MSUM([Group Tours.Left]|[Group Tours.Start On])'), ('Expenses', 'money', 'MSUM([Expenses.Amount]|[Expenses.Date])'), ('Left', 'money', '{Service Charge}+{Group Tours}-{Expenses}'))],
    dashboard=dict(
        cards=[('Travel in the next 3 days', 'num', 'COUNTIFS([Bookings.Sort],">=1",[Bookings.Sort],"<"&(TODAY()+4))', 'red'), ('Customers still pay', 'money', 'SUM([Bookings.Balance])', 'amber'), ('You still pay suppliers', 'money', 'SUM([Suppliers.Still To Pay])', 'amber'),
               ('Service charge this month', 'money', 'MSUM([Bookings.Stays With You]|[Bookings.Date])'), ('Refunds still to give', 'money', 'SUM([Refunds.Still To Give])', 'red'), ('Bookings this month', 'num', 'MCOUNT([Bookings.Date])')],
        top=('Who travels next?', 'Bookings', 'Sort', 'small', ['Booking No', 'Travel On', 'Customer', 'Travel Type', 'To', 'Balance']),
        months=['Bookings', 'Service Charge', 'Group Tours', 'Expenses', 'Left'], chart=['Service Charge', 'Expenses'], group=('What people book', 'Bookings', 'Travel Type', 'Stays With You', 'Date')),
    example='Bookings',
    steps=['Write your suppliers first: bus agency, rooms, cars.', 'Every booking is one row, with the cost and your service charge apart.', 'A booking is cancelled: change the status and write one row on Refunds.'],
    help={'Service Charge': 'What stays with you for the work.', 'Cost': 'What the supplier gets for this booking.', 'Refund Expected': 'What the supplier gives back, after their cut.'})

# The shop page never says "refund": our own shop has its own rule for that, and a buyer could mix up the two.
PACK = (SHOPS, 'Travel Agency Owner', 'Booking And Supplier Payment', 'owners of small travel offices who book buses, trains, rooms and cars',
        'The ticket is booked, half of the money is open, and what comes back for a cancelled trip waits because nobody wrote it down.',
        ['Bookings', 'Suppliers', 'Paid To Suppliers', 'Group Tours', 'Expenses'], ['travel agent', 'ticket booking', 'travel agency', 'supplier payments', 'tour bookings'],
        ('travel', 'booking', 'suppliers', 'tours'))
