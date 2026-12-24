"""V4-C-4: the Indian workbooks as packs for the shop (plug point of proven_specs_p1), and the builder that makes their files.

specs(module)       -> drafts for the no-AI writer. Name, first sentences and search words of the shop page come from here.
topics(niche)       -> ideas that lead the writer to these drafts (offer_next puts them into the idea pool, one at a time).
build(folder, spec) -> (files, how-to steps) when a draft names the tabs of one of our workbooks, else None (deep_sheets asks first).
Records only: no tax, legal, health or money advice, no promised result. Search words have at most 19 letters.
"""
from __future__ import annotations

SHOPS, HOMES = 'niche_freelancer_trackers', 'niche_budget_sheets'
SWITCH = 'One switch on the Settings tab: headings, menus and help in English, Hindi or Telugu'
GUIDES = 'Picture guide as PDF: A4 in English, Hindi and Telugu, US Letter in English'

# key: (niche, buyer, job, who it is for, what goes wrong today, five tabs, search words, words of the idea)
PACKS = {
    'kirana': (SHOPS, 'Kirana Shop', 'Stock And Udhaar', 'kirana shop owners who write udhaar, daily sales and stock in notebooks',
               'Udhaar, daily sales and stock stand in three notebooks, and nobody knows in the evening what is still to come.',
               ['Day Book', 'Customers', 'Udhaar', 'Stock', 'Purchases'], ['kirana shop', 'udhaar khata', 'stock register', 'shop sales sheet', 'hindi telugu sheet'],
               ('kirana', 'udhaar', 'grocery', 'khata')),
    'billbook': (SHOPS, 'Small Shop', 'Bill Book And Payment', 'small shops and repair people in India who write bills and wait for payments',
                 'A paper bill book shows one bill at a time, so the bills that nobody has paid yet are easy to miss.',
                 ['Customers', 'Items', 'Bills', 'Bill Lines', 'Payments'], ['bill book', 'bill format excel', 'unpaid bills', 'small shop bills', 'rupee bill sheet'],
                 ('bill', 'repair', 'unpaid', 'rupee')),
    'tuition': (SHOPS, 'Tuition Teacher', 'Fees And Attendance', 'tuition teachers and coaching centres with up to 150 students',
                'With many students and different joining days, it takes an evening to find out who has not paid for this month.',
                ['Students', 'Fees', 'Absent', 'Tests', 'Lessons'], ['tuition fees', 'attendance register', 'coaching centre', 'student fee sheet', 'tuition teacher'],
                ('tuition', 'coaching', 'fees', 'attendance')),
    'school': (SHOPS, 'Small School', 'Fee Register', 'small private schools and play schools with up to 300 children',
               'Class fee, bus fee, old balance and discount are added up by hand for every child before anybody can be reminded.',
               ['Classes', 'Terms', 'Children', 'Payments', 'Calls'], ['school fee register', 'fee receipt', 'play school', 'pending fee list', 'class wise fees'],
               ('school', 'play', 'classes', 'pending')),
    'society': (HOMES, 'Housing Society', 'Maintenance And Expense', 'housing society secretaries and treasurers with up to 150 flats',
                'The secretary is asked at every meeting who has paid and where the money went, and the answer is in a register at home.',
                ['Flats', 'Receipts', 'Expenses', 'Complaints', 'Meeting Notes'], ['society maintenance', 'apartment expenses', 'flat owners list', 'maintenance receipt', 'society register'],
                ('society', 'apartment', 'flats', 'secretary')),
    'hostel': (SHOPS, 'Hostel Owner', 'Room Rent And Deposit', 'hostel owners, PG owners and landlords with up to 150 people',
               'People come and go in the middle of a month, and rent, deposit and electricity are kept on different pages.',
               ['Rooms', 'Guests', 'Rent Received', 'Electricity', 'Repairs'], ['pg rent register', 'hostel register', 'room rent receipt', 'rent tracker', 'electricity units'],
               ('hostel', 'pg', 'beds', 'landlords')),
    'tailor': (SHOPS, 'Tailor Shop', 'Order And Measurement', 'tailor shops and boutiques that promise a delivery day',
               'Measurements are in one book and delivery days in another, so a blouse is remembered only when the customer stands in the shop.',
               ['Customers', 'Measurements', 'Orders', 'Payments', 'Expenses'], ['tailor measurement', 'tailor order book', 'boutique orders', 'delivery dates', 'blouse measurement'],
               ('tailor', 'boutique', 'measurements', 'garment')),
    'tiffin': (SHOPS, 'Kitchen Owner', 'Tiffin And Catering Order', 'home kitchen owners with monthly tiffin customers and party orders',
               'One customer skips a day, another wants two meals more, and at the end of the month nobody remembers how many meals to charge.',
               ['Customers', 'Skip And Extra', 'Closed Days', 'Payments', 'Party Orders'], ['tiffin service', 'catering orders', 'meal count sheet', 'party order book', 'home kitchen'],
               ('tiffin', 'catering', 'cooks', 'kitchens')),
    'parlour': (SHOPS, 'Beauty Parlour Owner', 'Appointment', 'beauty parlour owners and small salons that note appointments on paper',
                'Appointments on paper slips get lost, and two customers come at the same time.',
                ['Services', 'Staff', 'Customers', 'Appointments', 'Products'], ['beauty parlour', 'appointment book', 'salon appointments', 'parlour customers', 'salon stock'],
                ('beauty', 'parlour', 'salon', 'appointments')),
    'taxi': (SHOPS, 'Taxi And Auto Owner', 'Trip And Fuel', 'taxi and auto owners who also drive or have a driver',
             'The fare is in the pocket and the fuel slip in the car, so nobody sees what one vehicle really leaves after fuel and service.',
             ['Vehicles', 'Trips', 'Fuel', 'Service', 'Papers'], ['taxi trip sheet', 'auto rickshaw', 'fuel log', 'vehicle papers', 'driver trip log'],
             ('taxi', 'auto', 'fuel', 'fare')),
    'milk': (SHOPS, 'Dairy Owner', 'Milk Collection And Payment', 'dairy owners and milk collection points that pay farmers by litre, fat and SNF',
             'Every can has its own litres, fat and SNF, and one wrong line in the notebook starts an argument on payment day.',
             ['Farmers', 'Collection', 'Advances', 'Payments', 'Milk Sales'], ['milk collection', 'fat snf rate', 'dairy register', 'farmer payment', 'milk book'],
             ('milk', 'dairy', 'snf', 'litre')),
    'farm': (HOMES, 'Farm Owner', 'Field Diary And Crop Expense', 'farm owners in India who want to see what every field and every crop has brought',
             'Seeds, workers, spray and tractor are paid on different days, and after the harvest nobody can say which field was worth it.',
             ['Fields', 'Crops', 'Costs', 'Sales', 'Diary'], ['farm diary', 'crop expenses', 'kheti hisab', 'field record', 'harvest sales'],
             ('farmer', 'farm', 'crop', 'harvest')),
    'staff': (SHOPS, 'Small Business', 'Staff Attendance And Wages', 'small business owners who pay up to 50 workers by the day or by the month',
              'Days off, extra hours and advances are written in different places, and every pay day begins with counting.',
              ['Staff', 'Days Off', 'Extra Work', 'Advances', 'Paid Wages'], ['staff attendance', 'wages register', 'advance register', 'days off tracker', 'wage slip'],
              ('staff', 'wages', 'workers', 'advances')),
    'temple': (HOMES, 'Festival Committee', 'Collection And Expense', 'festival committees and temple committees that collect money and must show where it went',
               'After the festival everybody asks how much was collected and what it was spent on, and the receipts are in three bags.',
               ['Donors', 'Collection', 'Spending', 'Plan', 'Duties'], ['festival committee', 'temple donations', 'chanda hisab', 'donation receipt', 'committee expenses'],
               ('festival', 'temple', 'committee', 'donors')),
    'wedding': (HOMES, 'Indian Family', 'Wedding Guest And Vendor', 'Indian families who plan several wedding functions with two sides and many guests',
                'Haldi, mehendi, sangeet and reception each have their own guest list, and the list changes every evening.',
                ['Functions', 'Guests', 'Vendors', 'Payments', 'To Do'], ['indian wedding', 'haldi sangeet', 'wedding guest list', 'wedding vendors', 'shaadi planner'],
                ('indian', 'haldi', 'sangeet', 'shaadi', 'functions')),
    'family': (HOMES, 'Indian Household', 'Month And Festival Budget', 'Indian households who want salary, rent, school fees and festivals on one page',
               'Festivals and school fees come every year, and every year they come as a surprise.',
               ['Income', 'Spending', 'Monthly Bills', 'Festivals', 'School Fees'], ['ghar kharch', 'indian budget sheet', 'festival savings', 'school fees plan', 'rupee budget'],
               ('indian', 'household', 'festivals', 'rent', 'salary')),
}
MOST_COLUMNS = 12                                  # a draft line may name at most twelve columns


def _more():
    """Workbooks of the endless list, when their file exists."""
    try:
        import india_packs_more
    except ImportError:
        return {}
    return india_packs_more.PACKS


def all_packs():
    return {**PACKS, **_more()}


def _book(key):
    import india_books
    return india_books.spec_of(key)


def tab_line(tab):
    """The columns a buyer types in; the calculated ones are added by the workbook."""
    import india_kit
    names = [c.name for c in tab.columns if c.name not in india_kit.HELPERS and not c.formula][:MOST_COLUMNS]
    return f"{tab.name} (Columns: {', '.join(names)})"


def tab_count(book):
    return len(book['tabs']) + 6 + bool(book.get('holidays'))       # Start Here, Dashboard, Settings, Example, Instructions, Words


def specs(module):
    out = []
    for key, (_niche, buyer, job, who, problem, tabs, tags, words) in all_packs().items():
        book = _book(key)
        by_name = {t.name: t for t in book['tabs']}
        spec = module._sheet(job, tuple(words) + tuple(w.lower() for w in job.split() if len(w) > 3), problem, [tab_line(by_name[n]) for n in tabs], [(buyer, who)], tags,
                             how=['Open the workbook in Excel, or put it into Google Drive and open it with Google Sheets.',
                                  'On the Settings tab choose the language, the year and the first month.'] + list(book['steps']))
        spec['inside'] = spec['inside'][:len(tabs)] + [
            'Dashboard for the month you choose, and an Example tab with invented rows', SWITCH, GUIDES]
        spec['count'], spec['india'] = tab_count(book), key
        out.append(spec)
    import india_study                               # V4-D-1: four planners for exam students
    return out + india_study.specs(module._planner)


def topics(niche):
    """One idea for each workbook, in the words its draft is found by."""
    return [f'Google Sheets {buyer.lower()} {job.lower()} spreadsheet in English, Hindi and Telugu for {who}, about {", ".join(words[:3])}'
            for _key, (home, buyer, job, who, _p, _t, _s, words) in all_packs().items() if home == niche]


def offer_next(db_path=None, now=None):
    """Once a day (india_desk.run): each of the two sheet agents has at most one Indian idea waiting. Returns the ideas added."""
    import datetime as dt

    import niche_topics
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec='seconds')
    added, conn = [], niche_topics.connect(db_path)
    try:
        for niche in (SHOPS, HOMES):
            known = dict(conn.execute('SELECT idea, status FROM niche_topics WHERE niche = ?', (niche,)))
            ideas = topics(niche)
            idea = next((i for i in ideas if i not in known), None)
            if idea and not any(known.get(i) == 'new' for i in ideas):
                conn.execute("INSERT INTO niche_topics (niche, idea, status, source, ts) VALUES (?, ?, 'new', 'india', ?)", (niche, idea, stamp))
                added.append(idea)
        conn.commit()
    finally:
        conn.close()
    return added


def key_of(spec):
    """The workbook whose five tabs a draft names, or None."""
    named = [str(s.get('name') or '') for s in spec.get('sheets') or []]
    return next((key for key, row in all_packs().items() if row[5] == named), None)


def build(folder, spec, today=None):
    key = key_of(spec)
    if key is None:
        return None
    import datetime as dt

    import india_books
    import india_kit
    book = india_books.book(key, today or dt.date.today())
    files = india_kit.build(book, folder, spec['short_name'])
    tab = india_kit.example_tab_of(book)
    row = india_kit.samples(book, tab)[0]
    shown = [(c.name, '[amount]' if c.kind in ('money', 'rate') else row[c.name].strftime('%d-%m-%Y') if hasattr(row[c.name], 'strftime') else row[c.name])
             for c in tab.columns if not c.formula and row.get(c.name) not in (None, '')][:4]
    spec['readme_example'] = f'{tab.name} - ' + '; '.join(f'{name}: {value}' for name, value in shown)
    logs = [t.name for t in book.tabs if t.kind == 'log'][:3]
    return files, [f'Open {files[0]} in Excel, or put it into Google Drive and open it with Google Sheets.',
                   'On the Settings tab choose English, Hindi or Telugu, the year and the first month.',
                   'Look at the Example tab: its rows are invented.', f'Type your records in the pale blue cells of {", ".join(logs)}; the Dashboard adds everything up.']
