"""U4-B: one short video a day from 26 December 2026 to 24 January 2027: what it shows, its words, caption, hashtags and link.

Every day shows something real: a free page or tool of our site, or the workbook of a listed product. A 'sheet' day needs a
listed product whose own workbook can be shown; without one the day's stand-in ('other') is made, so no day is empty and no
video shows a sheet the link does not lead to. Entries on pages and sheets are made up, and the caption says so.
"""
import datetime as dt
import re

START, DAYS = dt.date(2026, 12, 26), 30
TIMES = ('18:30', '19:00', '18:00', '19:30', '18:30', '11:00', '11:30')      # Monday .. Sunday, only a suggestion: nobody measured our viewers yet
FREE, SAVE, OURS = 'Free page: link on our page', 'Save this for later', 'Link is on our page'
MADE_UP = 'The entries are made up to show the idea.'
TAGS = {'budget': '#budgetplanner #moneytips #monthlybudget #billtracker #savingmoney', 'debt': '#debtpayoff #debtfreejourney #moneytips #payoffplan #budgeting',
        'calendar': '#weeklyplanner #planwithme #2027planner #organizedlife #printableplanner', 'habits': '#habittracker #dailyroutine #smallhabits #planwithme #homeroutine',
        'resume': '#jobsearch #resumetips #jobapplication #careertips #interviewtips', 'study': '#studytips #studyplanner #timetable #studentlife #examprep',
        'shop': '#freelancetips #smallbusinesstips #invoicetips #shopowner #selfemployed'}


def _d(topic, kind, hook, show, lines, end, title, caption, link, other=None):
    return dict(topic=topic, kind=kind, hook=hook, show=show, lines=lines, end=end, title=title, caption=caption, link=link, other=other)


def P(topic, slug, hook, lines, title, caption):
    return _d(topic, 'page', hook, slug, lines, FREE, title, caption, 'printables/' + slug)


def B(topic, slug, hook, mess, lines, title, caption):
    return _d(topic, 'before', hook, (slug, mess), lines, FREE, title, caption, 'printables/' + slug)


def T(topic, hook, tips, title, caption, link):
    return _d(topic, 'tips', hook, tips, [], SAVE, title, caption, link)


def S(topic, hook, lines, title, caption, words, other):
    """words = what the name of a fitting product says."""
    return _d(topic, 'sheet', hook, words, lines, OURS, title, caption, '', other)


PLAN = [
    P('calendar', 'goal-page', 'One goal for 2027 on one page', ['Write it in one sentence', 'Then only small steps'],
      'One goal for 2027 on one page (free printable)', 'One goal, a reason, and four small steps with a date. The empty page is free to print.'),
    T('budget', '3 steps for bills that surprise you', [('Write the yearly cost first', ['Insurance 480', '480 / 12', '> 40']),
      ('Give it a month', ['Car: June', 'Gifts: December', 'o Insurance: March']), ('Put a small part aside', ['# 1 2 3 4'])],
      '3 steps for bills that come once a year', 'Yearly bills are easier in twelve small parts. The free calculator does the sum for a whole list.', 'tools/sinking-fund-calculator'),
    P('habits', 'habit-grid', 'Colour one box a day', ['Two or three habits are enough', 'An empty box is only an empty box'],
      'Habit tracker: colour one box a day (free printable)', 'Twelve lines, thirty-one boxes, any month. Start with two habits.'),
    P('budget', '52-week-savings-chart', '52 weeks, 52 small boxes', ['You choose what a step is worth', 'Hard month? Colour a small one'],
      '52-week savings chart you colour in (free printable)', 'Week 1 is one step, week 52 is 52 steps. You choose what one step is worth.'),
    B('calendar', 'week-planner', 'From a full head to a clear week', ['report!!', '-call dentist', 'milk', 'gym? when?', 'walk with Sam', 'where is my list', 'dentist AGAIN', 'Friday = ?'],
      ['All of it in your head', 'Three things, seven days'], 'From a full head to a clear week (free week planner)', 'Write everything down once, then choose three things that count.'),
    P('debt', 'debt-payoff-chart', '20 small steps to zero', ['Write each payment down', 'Then colour the steps you paid'],
      'Debt payoff chart: 20 steps to colour in (free printable)', 'One debt, twenty steps. Each coloured step is a twentieth of it. A chart does not replace advice; it keeps the numbers in view.'),
    T('calendar', 'Start 2027 with 3 short lists', [('What stays the same', ['Work', 'Gym on Tuesday', '+ Call Mum']), ('What stops', ['- 3 to-do apps', '- late e-mails']),
      ('What is new, only one', ['o Read 5 pages', 'every evening'])],
      'Start 2027 with 3 short lists', 'Keep, stop, start. Three short lists are a calmer beginning than ten big plans.', 'tools/calendar-2027-maker'),
    S('budget', 'Type a bill once. The total follows.', ['One line for each bill', 'The bars move by themselves'], 'A budget sheet that adds up by itself',
      'One line for each bill, and the total and the bars follow.', r'budget|bill|expense|paycheck',
      B('budget', 'monthly-budget', 'From sticky notes to one clear month', ['rent 850??', '-phone 35', 'electricity 64', 'what was this?', 'pay day 2150', 'ask Sam', 'bus...', 'total = ?'],
        ['Notes everywhere', 'Planned next to real'], 'From sticky notes to one clear month (free budget page)', 'Planned on the left, real on the right, one page for one month.')),
    P('study', 'study-timetable', 'Give every lesson a box', ['Fixed lessons first', 'Then a few study blocks'],
      'Study timetable: fixed lessons first (free printable)', 'Fill in the fixed lessons, then two or three study blocks. Leave some boxes empty on purpose.'),
    S('debt', 'Watch the debt line go down', ['One line for each payment', 'The balance follows'], 'Debt tracker: every payment moves the line',
      'Write a payment once; the balance and the bars follow. Record-keeping only, not financial advice.', r'debt|payoff|loan',
      T('debt', 'A debt list you can look at', [('One line for each debt', ['Blue card 900', 'Car loan 4,200', 'Sofa 350']), ('Add the smallest payment', ['Blue card 900', '+ 45 a month']),
        ('Put a date on the list', ['o 4 January', 'Look again: 4 Feb'])], 'Make a debt list you can look at', 'Name, balance, smallest payment, date. A list turns a worry into a few lines. Not financial advice.', 'tools/debt-payoff-calculator')),
    T('resume', '3 small fixes before you send a resume', [('Mark the tasks in the job ad', ['We need someone to', 'o plan the stock count', 'and train new staff']),
      ('Say what you really did', ['- Planning', 'Planned the count', '+ for 2 stores']), ('Save it with a new name', ['- resume final 2', '+ Sam Lee, Hill Books'])],
      '3 small fixes before you send a resume', 'Read the ad like a list, use its words only where they are true for you, and give the file a clear name.', 'tools/resume-keyword-match'),
    T('habits', 'Make the habit smaller', [('Shrink it until it is easy', ['- Run 5 km', '+ Shoes on, go out']), ('Tie it to something you do', ['Coffee', '> 5 pages']),
      ('Missed a day? Go on.', ['# 3 3 1 3 3'])],
      'Make the habit smaller: 3 ideas', 'A tiny version on a busy day still counts. The free grid has a box for each day.', 'printables/habit-grid'),
    P('budget', 'monthly-budget', 'Your January on one page', ['Plan first', 'Then write what really happened'],
      'Monthly budget on one page (free printable)', 'Income, fixed bills and the spending that changes. Planned next to real, so you see where the month went another way.'),
    T('shop', '3 lines that make an invoice clear', [('A full due date', ['- in 14 days', '+ Due 22 January']), ('What it was for', ['Logo, 3 versions', 'and 2 changes']),
      ('A number you can find', ['o Invoice 2027-004'])],
      '3 lines that make an invoice clear', 'A full date, the work in plain words and a number. The free tool finds the due date and writes the reminder text.', 'tools/invoice-due-date'),
    P('calendar', 'week-planner', 'Three things count this week', ['Choose them on Sunday', 'The rest finds a day'],
      'Week planner: three things that count (free printable)', 'Three things at the top, seven boxes below, and one list for later.'),
    P('resume', 'job-application-list', 'One line for each application', ['Where you saw it, and when', 'So no follow-up gets lost'],
      'Job application list (free printable)', 'Date, company, role and the day you want to follow up. When the phone rings you know which role it is.'),
    T('budget', 'A budget check in 5 minutes', [('Open last month', ['Food 310', 'Bus 52', 'Eating out 145']), ('Ring the biggest surprise', ['Food 310', 'o Eating out 145']),
      ('Change only that one', ['- 145', '+ 100 next month'])],
      'A budget check in 5 minutes', 'Look at one month, find one surprise, change one plan. That is enough for today.', 'tools/budget-50-30-20'),
    B('study', 'study-timetable', 'From loose notes to a clear week', ['maths = mon?', '-essay', 'biology room??', 'exam in MARCH', 'history fri', 'ask Priya', 'library', 'when to study?'],
      ['Every date somewhere else', 'One box for each lesson'], 'From loose notes to a clear study week (free timetable)', 'One page for the lessons and the study blocks, so the week is not only in your head.'),
    T('debt', 'Two ways to order your debts', [('Smallest one first', ['+ Sofa 350', 'Blue card 900', 'Car loan 4,200']), ('Or highest rate first', ['+ Blue card 19%', 'Car loan 7%', 'Sofa 0%']),
      ('Choose one and stay with it', ['# 4 3 2 1'])],
      'Two ways to order your debts', 'Smallest first shows a result early; highest rate first normally costs less interest. The free calculator runs both. Not financial advice.', 'tools/debt-payoff-calculator'),
    P('habits', 'cleaning-list', 'Small jobs, a few ticks a day', ['Daily jobs stay tiny', 'Big jobs take turns'],
      'Cleaning list: a few ticks a day (free printable)', 'Small jobs most days, bigger jobs in turns, and empty lines for your own.'),
    S('shop', 'One line per order. One clear total.', ['Write it the same day', 'The bars move by themselves'], 'A small shop sheet that adds up by itself',
      'One line for each order, and the total follows. Record-keeping only, not tax advice.', r'invoice|shop|business|freelanc|order|bookkeep',
      T('shop', 'Sort the paper pile in 3 moves', [('One box for each month', ['[] January', '[] February', '[] March']), ('Write the total on top', ['Paper 18', 'Post 12', '= 30']),
        ('Same day, every week', ['o Friday 16:00', '10 minutes'])], 'Sort the receipt pile in 3 moves', 'One box a month, a total on top and a fixed time in the week.', 'tools/freelance-hourly-rate')),
    B('resume', 'job-application-list', 'From open tabs to one list', ['cafe job??', '-library', 'call back WHEN', 'bookshop, sent?', 'who was Anna', 'cv version 7', 'Tuesday 10:00?', 'which role...'],
      ['Which job was that?', 'One line each'], 'From open tabs to one job list (free printable)', 'Company, role and follow-up day in one line. No more guessing which role the call is about.'),
    T('calendar', 'A calm Sunday in 3 steps', [('Empty your head', ['milk', 'dentist', 'report', 'call Sam']), ('Pick three', ['o report', '+ dentist', '+ call Sam']),
      ('Give each one a day', ['[x] Mon: report', '[] Tue: dentist', '[] Thu: Sam'])],
      'A calm Sunday reset in 3 steps', 'Write it all down, pick three, give each one a day. The free week page has room for the rest.', 'printables/week-planner'),
    B('budget', 'bill-list', 'From a paper pile to one bill page', ['PHONE BILL', '-rent ok', 'internet 40?', 'due when??', 'insurance 20th', 'paid this?', 'bus pass', 'find letter'],
      ['Which one is paid?', 'One tick for each month'], 'From a paper pile to one bill page (free printable)', 'Every bill once, with its day. Tick the month when it is paid.'),
    T('study', 'Plan backwards from the exam', [('Write the date first', ['o Exam: 12 March']), ('Count the weeks back', ['7 weeks', 'minus 1 to repeat', '= 6']),
      ('Put one topic in each week', ['[x] Cells', '[] Plants', '[] Blood'])],
      'Plan backwards from the exam', 'Date first, then the weeks, then one topic for each. The free planner splits the hours over the days you have.', 'tools/study-hours-planner'),
    S('habits', 'Small entries, one clear picture', ['One line a day is enough', 'The bars move by themselves'], 'A habit sheet that adds up by itself',
      'One line a day, and the bars show where the time went.', r'habit|routine|goal',
      B('habits', 'habit-grid', 'From "did I?" to a row of boxes', ['walked monday?', '-read', 'water...', 'bed by 11 ha', 'day 3 or 4?', 'start again', 'walk 10 min', 'which week'],
        ['Hard to remember', 'Easy to see'], 'From "did I?" to a row of boxes (free habit grid)', 'A coloured box is quicker than a diary, and you see the month at once.')),
    T('shop', 'The hours nobody pays you for', [('Write one normal week', ['Client work 24', 'E-mails 6', 'Offers 5']), ('Add the unpaid part', ['E-mails 6', 'Offers 5', '= 11']),
      ('Now look at your rate', ['35 hours worked', 'o 24 hours paid'])],
      'The hours nobody pays you for', 'A rate has to carry the unpaid hours too. The free tool works back from the income you need. Not tax advice.', 'tools/freelance-hourly-rate'),
    B('debt', 'debt-payoff-chart', 'From guessing to one clear number', ['card = 2000?', '-paid 100', 'or was it 200', 'letter from bank', 'how much left', 'since january', 'ask again', '???'],
      ['How much is left?', 'Every payment has a line'], 'From guessing to one clear number (free debt chart)', 'Date, paid, balance left. One line for each payment and a chart to colour. Not financial advice.'),
    T('resume', '3 short stories for your interview', [('A problem you solved', ['Wrong delivery', '> called, fixed it']), ('A day that went wrong', ['Till was 20 short', '> found the slip']),
      ('How you work with others', ['Trained 2 new', '+ people in May'])],
      '3 short stories for your interview', 'Most questions ask about the same few things. One real story for each and you can listen instead of searching for words.', 'printables/job-application-list'),
    P('budget', 'bill-list', 'Tick the month when it is paid', ['Every bill once', 'Its day next to it'],
      'Bill list for the whole year (free printable)', 'Twelve little boxes behind every bill. One look shows what is still open.'),
]


def entry(number):
    """Day `number` (1..30) with its date, time and hashtags."""
    day = START + dt.timedelta(days=number - 1)
    row = PLAN[number - 1]
    return dict(row, n=number, day=day, time=TIMES[day.weekday()], tags=TAGS[row['topic']].split())


def number_of(day):
    return (day - START).days + 1


def site_link(path, number, base):
    """A page of our own site with the source of the visit in the link."""
    return f"{base.rstrip('/')}/{path.strip('/')}/?utm_source=video&utm_medium=social&utm_campaign=day{number:02d}"


def clip(row, workbook=None):
    """The video of a day (short_kinds). A sheet day needs the workbook of the product its link leads to."""
    import short_kinds as k
    topic, kind = row['topic'], row['kind']
    if kind == 'sheet':
        return k.SheetClip(workbook, topic, row['hook'], row['lines'], row['end'])
    if kind == 'page':
        return k.PageClip(row['show'], topic, row['hook'], row['lines'], row['end'])
    if kind == 'before':
        slug, mess = row['show']
        return k.BeforeClip(k.Page(slug), mess, topic, row['hook'], row['lines'], row['end'])
    return k.TipsClip(row['show'], topic, row['hook'], row['end'])


def words_of(row):
    """Every text of a day a viewer can read (for the checks)."""
    out = [row['hook'], *row['lines'], row['end'], row['title'], row['caption']]
    return out + ([tip for tip, _lines in row['show']] if row['kind'] == 'tips' else [])


def problems(rows=None):
    """[(day number, what is wrong)]: repeated hooks, the same topic two days in a row, words that fail a gate, wrong hashtags or links."""
    import cowork_gate
    import free_printables
    import free_tools
    import pin_ready
    import short_scripts
    links = {'tools/' + t['slug'] for t in free_tools.TOOLS} | {'printables/' + p['slug'] for p in free_printables.PRINTABLES}
    found, hooks = [], set()
    rows = rows or [entry(n) for n in range(1, DAYS + 1)]
    for before, row in zip([None] + rows, rows):
        if before and before['topic'] == row['topic']:
            found.append((row['n'], 'same topic as the day before'))
        if len(row['tags']) != 5 or not all(short_scripts._tag_ok(t) for t in row['tags']):
            found.append((row['n'], 'hashtags'))
        for one in [row] + ([row['other']] if row['other'] else []):
            hook = re.sub(r'\W+', ' ', one['hook'].lower()).strip()
            if hook in hooks:
                found.append((row['n'], 'hook used twice'))
            hooks.add(hook)
            if one['kind'] != 'sheet' and one['link'] not in links:
                found.append((row['n'], 'no such page: ' + one['link']))
            if len(one['title']) > 90:
                found.append((row['n'], 'title too long'))
            for text in words_of(one):
                if cowork_gate.sentence_problems(text) or pin_ready.BRAND_CHECK.search(text) or pin_ready.check_money_text(text):
                    found.append((row['n'], 'text: ' + text))
    return found
