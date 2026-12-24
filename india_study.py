"""V4-D-1: four printable study planners for entrance and government exams in India (undated and 2027).

The student writes the name and the date of the exam; no exam, board or institute is named and no result is promised.
PLANNERS lists the four; pages(key) -> [(group, title, layout, line under the title)]; build(folder, spec) makes the four
PDFs (A4 and US Letter, each also ink-saving) when a draft names the pages of one of them, else None. Drawn by pdf_book.
"""
from __future__ import annotations

import datetime as dt
import os

from planner_pages import C, DAYS, EX, G, K, L, MONTHS, R, T

YEAR = 2027
OWN = 'EXAMPLE of an invented student. The next page is yours.'
ROUNDS = ['Read', 'Notes', 'Questions', 'Repeat 1', 'Repeat 2', 'Repeat 3']

BEGIN = [
    ('My exam on one page', R((1.2, K(L('Name of the exam'), L('Date of the exam'))), (1.2, K(L('Last day for the form'), L('Hall ticket comes on'))),
                              (2, T('Papers of the exam', ['Paper or part', 'Questions', 'Minutes', 'Marks', 'Minus marks'], [2.6, 1, 1, 1, 1], [], 24)), (1.2, L('Where I read the official rules'))),
     'Copy everything from the official notice, not from a message.'),
    ('Papers to keep ready', R((3, C('In one folder', 'Photo in the size of the form', 'Signature as a picture', 'School or college certificates', 'Identity card', 'Community or income papers, if the form asks', 'Copy of the filled form', 'Receipt of the fee')),
                               (2, T('Still missing', ['Paper', 'Where I get it', 'By', 'Done'], [2, 2.4, 1, .6], [], 24))), 'Most stress before a form comes from one missing paper.'),
    ('Where I stand today', R((4, T('', ['Subject', 'Strong', 'Middle', 'Weak', 'What I do first'], [1.8, .7, .7, .7, 3], [], 28)), (1.2, ('scale', 'How ready do I feel today?', ('Just starting', 'Ready'))), (1.2, L('One old question paper without preparation: what happened?'))),
     'An honest start saves weeks. Fill it in again after two months.'),
    ('Why I do this', R((1.4, L('What I want to learn or become')), (1.4, L('What gets easier when I pass')), (1.4, L('What I do if it takes a second try')), (1, K(L('Who helps me'), L('Whom I can call on a bad day')))), 'Read this page when a week goes wrong.'),
]
MONTHS_LEFT = [
    ('From today to the exam', T('', ['Months left', 'Month', 'Main subjects', 'Mock tests', 'Done'], [.9, 1.2, 3.4, 1, .6], [], 18, [str(n) for n in range(12, -1, -1)]), 'Write the exam month beside 0 and count upwards.'),
    ('The months: filled example', T('', ['Months left', 'Month', 'Main subjects', 'Mock tests', 'Done'], [.9, 1.2, 3.4, 1, .6],
                                     [['', 'June', 'Basics of every subject, one chapter a week', '1', 'x'], ['', 'July', 'Two weak subjects first', '1', 'x'], ['', 'August', 'Finish half of the chapters', '2', 'x'],
                                      ['', 'September', 'Other half, first repeat round', '2', ''], ['', 'October', 'Second repeat round, old papers', '4', ''], ['', 'November', 'Only repeating and mock tests', '6', ''], ['', 'December', 'Exam', '', '']], 24, [str(n) for n in range(6, -1, -1)]), OWN),
    ('Month plan', R((5, ('month', 0)), (1.2, K(L('Chapters this month'), L('Mock tests on'), L('Family days')))), 'Print one for each month and write the numbers into the small boxes.'),
    ('Month targets', R((2.6, T('Four weeks', ['Week', 'Chapters', 'Questions', 'Repeat'], [.6, 3, 1, 1.6], [], 26, ['1', '2', '3', '4'])), (1.6, K(L('Must be finished'), L('Can move to next month'))), (1, L('My reward at the end of the month'))), 'Fewer chapters, really finished, are worth more.'),
    ('Look back at the month', R((1.6, K(L('Finished chapters'), L('Left behind, and why'))), (1.2, K(L('Mock tests: best and lowest marks'), L('What helped most'))), (1.2, L('What I change next month')), (1, ('scale', 'My energy this month', ('Empty', 'Full')))), 'Fifteen minutes on the last evening of the month.'),
]
WEEKS = [
    ('Study week: filled example', ('week', 0, {'Monday': ['6:00 Physics, motion', '19:00 30 questions'], 'Tuesday': ['6:00 Chemistry notes', '19:00 Repeat Monday'], 'Wednesday': ['Coaching class', '20:00 Class notes'],
                                                'Thursday': ['6:00 Maths, chapter 4', '19:00 30 questions'], 'Friday': ['6:00 Weak topics', 'Early sleep'], 'Saturday': ['9:00 Mock test', '14:00 Error book'],
                                                'Sunday': ['Repeat the week', 'Afternoon free'], 'Notes for the week': [], 'Notes': ['Goal: finish chapter 4', 'Ask sir about sum 12']}), OWN),
    ('Study week', ('week', 0), 'Date: ____________________     Goal of the week: ________________________________'),
    ('Week by subject', R((4.4, T('', ['Subject'] + DAYS, [1.8] + [1] * 7, [], 30)), (1.2, K(L('Hours planned'), L('Hours done'), L('Moved to next week')))), 'Write minutes or chapter numbers into the boxes.'),
    ('Timetable beside school or work', T('', ['Time'] + DAYS, [.9] + [1] * 7, [], 22, ['5:00', '6:00', '7:00', '8:00', '9:00', '10:00', '12:00', '14:00', '16:00', '17:00', '18:00', '19:00', '20:00', '21:00', '22:00']),
     'Colour what is fixed: school, travel, work, meals. Study fits into the rest.'),
    ('Sunday: catch up', R((2, T('Left from the week', ['What', 'Minutes', 'Do it, move it or drop it'], [3, .8, 2], [], 24)), (1.4, K(C('Repeat in one hour', 'Formulas of the week', 'Error book of the week', 'Ten old questions'), L('Three goals for the new week'))), (1, L('Something nice today'))), 'Keep half of the day free.'),
]
DAY_PAGES = [
    ('Study day: filled example', R((3.6, K((1.5, T('Rounds', ['From', 'Topic', 'Done'], [.8, 3, .6], [['', 'Physics: laws of motion, notes', 'x'], ['', 'Short break, tea', 'x'], ['', '25 questions on motion', 'x'], ['', 'Chemistry: read chapter 3', ''], ['', 'Repeat yesterday', 'x']], 24, ['5:30', '6:20', '6:30', '19:00', '20:30'])),
                                                (1, R((1.2, C('Must finish today', 'Motion notes', '25 questions', done=(0, 1))), (1, L('Ask tomorrow', '', 'Sum 12: why minus?')))))), (1, K(L('Right answers', '', '18 of 25'), L('Tomorrow first', '', 'Chemistry, chapter 3')))), OWN),
    ('Study day', R((4, K((1.5, T('Rounds', ['From', 'Topic', 'Done'], [.8, 3, .6], [], 24)), (1, R((1.2, C('Must finish today')), (1, L('Ask tomorrow')))))), (1, K(L('Right answers'), L('Tomorrow first')))), 'Short rounds with real breaks.'),
    ('Holiday with many hours', T('', ['Time', 'Subject and topic', 'Questions', 'Right', 'Break'], [.9, 3.4, .9, .8, 1], [], 24, ['6:00', '7:00', '8:00', '9:00', '10:00', '11:00', '12:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00', '20:00']), 'Change the subject after two hours. Leave empty hours empty.'),
    ('Day with only one hour', R((1, L('The one topic')), (1.4, K(L('20 minutes: read'), L('20 minutes: questions'), L('20 minutes: repeat'))), (1, L('One line I want to remember'))), 'For wedding days, travel and fever. One hour keeps the chain.'),
]
REPEAT = [
    ('Repeat rounds: filled example', T('', ['Chapter', 'Learned on', 'Next day', 'Day 7', 'Day 21', 'Day 45', 'Before exam'], [2.4, 1.1, .9, .9, .9, .9, 1.1], [['Laws of motion', '4 Aug', 'x', 'x', 'x', '', ''], ['Work and energy', '11 Aug', 'x', 'x', '', '', ''], ['Atoms', '14 Aug', 'x', '', '', '', '']], 24), OWN),
    ('Repeat rounds', T('', ['Chapter', 'Learned on', 'Next day', 'Day 7', 'Day 21', 'Day 45', 'Before exam'], [2.4, 1.1, .9, .9, .9, .9, 1.1], [], 22), 'Tick each round. An empty box shows what to do this evening.'),
    ('What to repeat today', T('', ['Date', 'Chapter 1', 'Chapter 2', 'Chapter 3', 'Done'], [.9, 2, 2, 2, .6], [], 20), 'Copy from the repeat rounds page on Sunday for the whole week.'),
    ('Thirty days before the exam', K(T('', ['Days left', 'Repeat', 'Done'], [.9, 3, .6], [], 18, [str(n) for n in range(30, 15, -1)]), T('', ['Days left', 'Repeat', 'Done'], [.9, 3, .6], [], 18, [str(n) for n in range(15, 0, -1)])), 'No new books now.'),
    ('The last seven days', R((4, T('', ['Days left', 'Morning', 'Afternoon', 'Evening', 'Sleep at'], [.8, 2, 2, 2, .9], [], 34, ['7', '6', '5', '4', '3', '2', '1'])), (1.2, K(L('Only these pages'), L('Not any more')))), 'Same waking time as on the exam day.'),
    ('100 days: colour one box a day', G('', [], 10, 'Days left', None, 10, [str(n) for n in range(1, 11)]), 'Write 100, 90, 80 ... on the left. Colour a box after each study day.'),
]
MOCKS = [
    ('Mock test log: filled example', T('', ['Date', 'Test', 'Right', 'Wrong', 'Left out', 'Marks', 'Time over?', 'First thing to repair'], [.9, 1.5, .7, .7, .8, .8, .9, 2.4], [['3 Oct', 'Full test 1', '92', '40', '48', '328', 'yes', 'Too long on Part B'], ['10 Oct', 'Full test 2', '101', '38', '41', '366', 'no', 'Organic names'], ['17 Oct', 'Old paper', '110', '29', '41', '411', 'no', 'Reading too fast']], 26), OWN),
    ('Mock test log', T('', ['Date', 'Test', 'Right', 'Wrong', 'Left out', 'Marks', 'Time over?', 'First thing to repair'], [.9, 1.5, .7, .7, .8, .8, .9, 2.4], [], 24), 'One line on the same evening.'),
    ('After a mock test', R((2.2, T('Part by part', ['Part', 'Minutes', 'Right', 'Wrong', 'Left out'], [2, 1, 1, 1, 1], [], 24)), (2, T('Why were they wrong?', ['Reason', 'How many'], [3, 1], [], 22, ['I did not know it', 'I knew it, but forgot', 'I read the question too fast', 'Calculation', 'I guessed'])), (1, K(L('Three topics to repeat'), L('Next test on')))), 'The test takes hours; this page takes twenty minutes and is worth more.'),
    ('My marks as a line', R((5, G('', [f'{n} %' for n in range(100, 0, -10)], 15, 'Marks', None, 10)), (.8, L('What I see in the line'))), 'One column for each test. Put a dot at your marks and join the dots.'),
    ('Order and minutes in the exam', R((2.6, T('', ['Which part', 'Start at', 'Minutes', 'Stop even if not finished'], [2.4, 1, 1, 2], [], 28, ['First', 'Second', 'Third', 'Fourth', 'Check'])), (1.4, K(L('Questions I leave out at once'), L('When I may guess')))), 'Try two orders in two mock tests and keep the better one.'),
    ('Old question papers', T('', ['Year', 'Paper', 'Done on', 'Marks', 'Topics that came again'], [.7, 1.6, 1, .9, 3], [], 24), 'Use papers from the official page where they are free.'),
]
ERRORS = [
    ('Error book: filled example', T('', ['Date and test', 'Question', 'My mistake', 'The right way', 'Again on'], [1.1, 1.8, 1.8, 2.2, .8], [['3 Oct, no. 14', 'Speed of two trains', 'Added instead of subtracted', 'Same direction: subtract', '10 Oct'], ['3 Oct, no. 51', 'Past tense', 'Read too fast', 'Look for the time word', '10 Oct']], 34), OWN),
    ('Error book', T('', ['Date and test', 'Question', 'My mistake', 'The right way', 'Again on'], [1.1, 1.8, 1.8, 2.2, .8], [], 34), 'Only mistakes that could happen again.'),
    ('Mistakes by subject', R((4, G('', [], 15, 'Subject or topic', None, 12)), (1, K(L('The topic with the most marks here'), L('What I do about it this week')))), 'One tick for every mistake. The longest row is your next chapter.'),
    ('Doubts to ask', T('', ['Date', 'Subject', 'My question', 'Whom I ask', 'Answer in short', 'Done'], [.8, 1.1, 2.2, 1.1, 2.4, .6], [], 34), 'A doubt that is written down does not stop the study round.'),
]
CARE = [
    ('Sleep and breaks', R((3, T('', ['Night', 'To bed', 'Up', 'Hours', 'Breaks today', 'Moved my body'], [.8, 1, 1, .8, 1.6, 1.6], [], 26, DAYS)), (1.4, K(C('Good breaks', 'Walk to the shop', 'Water and fruit', 'Talk to somebody', 'Stretch at the window'), L('What steals my sleep')))), 'Tired hours are not study hours.'),
    ('Breaks: one box each', R((3.4, G('', DAYS, 12, 'Day', None, 7)), (1, K(L('My break after how many minutes'), L('Where the phone stays')))), 'Tick a box for every real break without the phone.'),
    ('Phone and noise', R((1.6, K(L('When the phone is off'), L('Who knows about it'))), (1.6, K(L('My quiet place'), L('Second place, when guests come'))), (1.4, C('Tonight', 'Alarm on, internet off', 'Books for the morning on the table', 'Water bottle filled'))), 'Decide once, then do not discuss it every day.'),
    ('A bad week', R((1.2, L('What happened')), (1.4, K(L('What I drop without guilt'), L('What I keep, even if small'))), (1.2, T('Three easy days', ['Day', 'One hour of', 'Done'], [.6, 4, .6], [], 24, ['1', '2', '3'])), (1, L('Whom I talk to today'))), 'If the pressure gets too big, talk to somebody you trust today.'),
    ('For my family', R((1.4, K(L('My quiet hours'), L('My free hours'))), (1.6, C('You help me when you', 'Do not ask about marks every day', 'Call me for meals', 'Keep one evening a week free with me', 'Wake me at the agreed time')), (1, L('Days on which I am there for you'))), 'Hang this page on the kitchen wall.'),
]
DAY_X = [
    ('Exam day: what goes into the bag', R((2.4, K(C('The evening before', 'Hall ticket and a copy', 'Identity card', 'Pens that are allowed', 'Photos, if asked', 'Water bottle, if allowed', 'Clothes as the rules say'), C('In the morning', 'Light breakfast', 'Leave one hour earlier', 'Phone stays outside', 'Look at one page, not a book'))), (1.2, K(L('Centre and address'), L('Bus, train or auto')))), 'Check the official rules: they differ from exam to exam.'),
    ('In the exam hall', R((2, C('First ten minutes', 'Read the rules on the paper', 'Write name and number slowly', 'Look at all parts once', 'Begin with the part I planned')), (1.6, K(L('If I panic, I ...', ), L('If time runs out, I ...'))), (1, L('One sentence for me'))), 'Fill it in two weeks before and read it on the morning.'),
    ('After the exam', R((1.4, K(L('What went well'), L('What I would do differently'))), (1.2, T('Next dates', ['What', 'Date', 'Where I look'], [2, 1, 2.4], [], 24)), (1, L('How I rest this week'))), 'Write it on the same evening, then close the book.'),
]
# ---- only entrance exams ----
ENTRANCE = [
    ('Subjects and chapters', T('', ['Subject', 'Chapters in all', 'Easy', 'Middle', 'Hard', 'Finish by'], [2.2, 1.1, .8, .8, .8, 1.2], [], 30), 'Count the chapters in your own syllabus first.'),
    ('Chapter list: filled example', T('', ['Chapter'] + ROUNDS, [2.6] + [.9] * 6, [['Laws of motion', 'x', 'x', 'x', 'x', '', ''], ['Work and energy', 'x', 'x', 'x', '', '', ''], ['Gravitation', 'x', '', '', '', '', '']], 24), OWN),
    ('Chapter list', T('', ['Chapter'] + ROUNDS, [2.6] + [.9] * 6, [], 20), 'Print one for each subject and write the subject on top.'),
    ('One chapter on one page', R((1, K((2, L('Chapter')), (1, L('Class and book')))), (2.6, K((1, L('Words and formulas')), (2, L('The idea in my own words')))), (1.4, K(L('Two typical questions'), L('Where I get stuck')))), 'The page you read again before the exam.'),
    ('Formula page', T('', ['Formula', 'What the letters mean', 'Unit', 'When I use it'], [2.2, 2.2, .9, 2.2], [], 30), 'Write it by hand; reading a printed list is not the same.'),
    ('Drawings to know by heart', R((2, K(L('Name of the drawing'), L('Name of the drawing'))), (2, K(('dots', 'Draw'), ('dots', 'Draw again without looking')))), 'Diagrams, graphs, circuits, structures.'),
    ('Reactions, laws and names', T('', ['Name', 'In one line', 'Example', 'Known'], [1.6, 3, 2, .6], [], 26), 'Cover the right side with a sheet and test yourself.'),
    ('School exam and entrance exam together', R((3, T('', ['Chapter', 'Asked in school', 'Asked in entrance', 'Do first'], [2.4, 1.2, 1.2, 1.6], [], 24)), (1.2, L('Weeks in which only the school counts'))), 'Many chapters are the same. Study them once, well.'),
    ('Daily questions', R((4, T('', ['Date', 'Topic', 'Questions', 'Right', 'Minutes'], [.9, 3, 1, .8, 1], [], 20)), (.8, L('My number of questions for a normal day'))), 'Few questions every day are better than two hundred on Sunday.'),
    ('Coaching class notes', R((.8, K((2, L('Class and topic')), (1, L('Date')))), (3.6, K((1, L('Key words')), (2.4, L('Notes')))), (1.2, K(L('Homework'), L('What I did not understand')))), 'Clean them up on the same evening.'),
    ('Colleges and choices', T('', ['College and place', 'Course', 'Last day', 'Fee papers', 'My order'], [2.4, 1.6, 1, 1.2, .8], [], 30), 'Write only what stands on the official pages.'),
    ('Counselling and seat dates', R((3, T('', ['Round', 'From', 'To', 'Papers', 'Done'], [1.6, 1, 1, 2.4, .6], [], 28)), (1.4, K(C('Take with me', 'Originals', 'Two sets of copies', 'Photos', 'Marks card'), L('Questions for the desk')))), 'Dates change. Look at the official page twice a week.'),
]
# ---- only government exams ----
GOVERNMENT = [
    ('Exams I apply for', T('', ['Exam and post', 'Form opens', 'Last day', 'Age and papers checked', 'Fee paid', 'Exam on'], [2.2, .9, .9, 1.5, .8, 1], [], 32), 'Several forms at once: this page keeps the last days.'),
    ('Stages of the exam', R((3, T('', ['Stage', 'Kind of paper', 'Date', 'What counts', 'Result'], [1.4, 1.6, 1, 2, 1], [], 30, ['First', 'Second', 'Third', 'Interview or skill'])), (1.2, L('Which stage I prepare for now'))), 'Prepare the next stage before the result of the last one comes.'),
    ('Syllabus tick list: filled example', T('', ['Topic'] + ROUNDS, [2.6] + [.9] * 6, [['Percent and average', 'x', 'x', 'x', 'x', '', ''], ['Rivers of India', 'x', 'x', '', '', '', ''], ['Coding and decoding', 'x', '', 'x', '', '', '']], 24), OWN),
    ('Syllabus tick list', T('', ['Topic'] + ROUNDS, [2.6] + [.9] * 6, [], 20), 'Print one for each part: general knowledge, reasoning, numbers, language.'),
    ('News of the day', R((3.6, T('', ['What happened', 'Who and where', 'Why it matters'], [2.4, 1.6, 2.4], [], 34)), (1, K(L('New word or name'), L('Number to remember')))), 'Fifteen minutes with one newspaper, not five channels.'),
    ('News of the month', R((2, K(L('Country and states'), L('World'))), (2, K(L('Science and environment'), L('Sport, prizes and people'))), (1.4, K(L('New schemes and laws'), L('Asked in mock tests')))), 'On the last day of the month, copy only what you still remember.'),
    ('General knowledge in one line', T('', ['Fact', 'Topic', 'Known on day 1', 'Day 7', 'Day 30'], [3.6, 1.4, 1, .7, .7], [], 22), 'One fact on one line, short enough to say aloud.'),
    ('My state', R((1.4, K(L('Districts and rivers'), L('History in five dates'))), (1.4, K(L('Festivals, dance, crafts'), L('Crops, dams, factories'))), (1.2, K(L('People to know'), L('Schemes of the state')))), 'State papers ask what the big books leave out.'),
    ('History as a line', T('', ['Year', 'What happened', 'Because of', 'Leads to'], [.8, 2.6, 2, 2], [], 26), 'Dates are easier when each one has a reason.'),
    ('Map page', R((4, ('dots', 'Draw the map by hand')), (1.4, K(L('Rivers and hills'), L('Towns and borders'), L('Asked in old papers')))), 'Draw it again next week without looking.'),
    ('Reasoning: which kind of question', T('', ['Kind', 'My short way', 'Seconds', 'Right of 10'], [1.8, 3.4, .9, 1], [], 28, ['Series', 'Coding', 'Family relations', 'Directions', 'Seating', 'Statements', 'Odd one out', 'Clock and calendar']), 'Measure the seconds; speed decides here.'),
    ('Numbers: short ways', R((3, T('', ['Topic', 'Short way', 'Example'], [1.6, 2.6, 2.4], [], 30)), (1.2, K(L('Squares and tables I still mix up'), L('Ten sums in ten minutes: right')))), 'Tables, squares and percent values by heart save minutes.'),
    ('Words of the day', T('', ['Word', 'Meaning in my language', 'In a sentence', 'Known'], [1.3, 1.8, 3.2, .6], [], 24), 'Five words a day, and all of them again on Sunday.'),
    ('Letter and essay practice', R((1, K((2, L('Topic')), (1, L('Minutes')))), (1.6, K(L('Beginning'), L('Three points'), L('End'))), (2.4, L('First lines'))), 'Write one a week and let somebody read it.'),
    ('Study beside a job', R((3, T('', ['Day', 'Before work', 'On the way', 'After work'], [.7, 2, 2, 2], [], 28, DAYS)), (1.2, K(L('Leave days before the exam'), L('Who takes over at home')))), 'Two fixed hours each day are more than ten hours on Sunday.'),
    ('Interview: questions about me', T('', ['Question', 'My answer in key words'], [2, 3.4], [], 34, ['Tell us about yourself', 'Why this post?', 'Your district', 'Your subject in one minute', 'A problem you solved', 'News of this week']), 'Say the answers aloud; do not learn them by heart.'),
    ('Fitness or skill test', R((3, T('', ['Date', 'What', 'Result', 'Needed'], [.9, 2.4, 1.2, 1.2], [], 24)), (1.2, K(L('Where I practise'), L('What the official rules ask')))), 'Only for posts that ask for running, typing or driving.'),
]

ENTRANCE_NAMES = ('My exam on one page', 'Chapter list', 'Repeat rounds', 'Mock test log', 'Error book')
GOVERNMENT_NAMES = ('Exams I apply for', 'Syllabus tick list', 'News of the day', 'Mock test log', 'Error book')
START = {'entrance': ['Write the name and the date of your exam on the first page.', 'Count the months and give each one its subjects.', 'Plan the week on Sunday: school first, then study rounds, then free time.',
                      'Tick every chapter and every repeat round.', 'After each mock test: log, reasons, error book.'],
         'government': ['Write every form with its last day on the page Exams I apply for.', 'Tick the syllabus of the first stage; prepare one stage at a time.', 'Fifteen minutes of news a day, one page a month.',
                        'Give reasoning and numbers a short round every day.', 'After each mock test: log, reasons, error book.']}
PLANNERS = {
    'entrance': dict(name='Entrance Exam Study Planner', kind='entrance', year=None, names=ENTRANCE_NAMES),
    'government': dict(name='Government Exam Study Planner', kind='government', year=None, names=GOVERNMENT_NAMES),
    'entrance2027': dict(name='2027 Entrance Exam Study Planner', kind='entrance', year=YEAR, names=ENTRANCE_NAMES + ('Holidays 2027',)),
    'government2027': dict(name='2027 Government Exam Study Planner', kind='government', year=YEAR, names=GOVERNMENT_NAMES + ('Holidays 2027',)),
}


def holidays():
    import holidays_2027
    return [day for day in holidays_2027.holidays('in', YEAR) if day.kind == 'day']


def dated():
    """The months of 2027 with India's public holidays, and every week with its dates."""
    days = holidays()
    rows = [[day.day.strftime('%d-%m-%Y'), day.day.strftime('%A'), day.name, ''] for day in days]
    out = [('Holidays 2027', T('', ['Date', 'Day', "Central government's public holidays", 'My plan'], [1.1, 1.1, 2.6, 2], rows, 22), 'Your state may have other days: add them in the empty lines.')]
    for month in range(1, 13):
        marks = {}
        for day in days:
            if day.day.month == month:
                marks[day.day.day] = '; '.join(filter(None, [marks.get(day.day.day), day.name]))
        out.append((f'{MONTHS[month - 1]} {YEAR}', R((5, ('month', 0, (YEAR, month), marks)), (1.1, K(L('Chapters'), L('Mock tests'), L('Form dates')))), 'The week begins on Monday.'))
    monday = dt.date(YEAR, 1, 1) - dt.timedelta(days=dt.date(YEAR, 1, 1).weekday())
    while monday.year <= YEAR:
        week = [monday + dt.timedelta(days=i) for i in range(7)]
        free = {day.day: day.name for day in days}
        labels = [f'{d:%A} {d.day} {d:%b}' for d in week]
        printed = {label: [free[d]] for label, d in zip(labels, week) if d in free}
        out.append((f'Week {week[0].day} {week[0]:%b} to {week[6].day} {week[6]:%b}', ('week', 0, printed, labels), 'Goal of the week: ________________________________     Hours: __________'))
        monday += dt.timedelta(days=7)
    return out


OTHER_WORDS = {'6:00 Physics, motion': '6:00 Percent and average', '6:00 Chemistry notes': '6:00 Rivers of India', '6:00 Maths, chapter 4': '6:00 Coding questions', 'Goal: finish chapter 4': 'Goal: finish percent',
               'Physics: laws of motion, notes': 'Numbers: percent, short ways', '25 questions on motion': '25 percent sums', 'Chemistry: read chapter 3': 'News of the day', 'Motion notes': 'Percent notes',
               'Chemistry, chapter 3': 'News of the day', 'Laws of motion': 'Percent and average', 'Work and energy': 'Rivers of India', 'Atoms': 'Family relations', 'Organic names': 'State capitals',
               'Basics of every subject, one chapter a week': 'Basics of every part, one topic a week', 'Finish half of the chapters': 'Finish half of the topics'}


def _reworded(node):
    """The same page with the example words of a government exam."""
    if isinstance(node, dict):
        return {key: _reworded(value) for key, value in node.items()}
    if isinstance(node, (list, tuple)):
        return type(node)(_reworded(part) for part in node)
    return OTHER_WORDS.get(node, node) if isinstance(node, str) else node


def pages(key):
    about = PLANNERS[key]
    own = ENTRANCE if about['kind'] == 'entrance' else GOVERNMENT
    groups = [('Begin', BEGIN), ('Months', MONTHS_LEFT)] + ([(f'Calendar {YEAR}', dated())] if about['year'] else []) + [
        ('Subjects and chapters' if own is ENTRANCE else 'Syllabus and news', own), ('Weeks', WEEKS), ('Days', DAY_PAGES), ('Repeat', REPEAT), ('Mock tests', MOCKS), ('Mistakes', ERRORS),
        ('Rest', CARE), ('Exam day', DAY_X)]
    out = [(group, *page) for group, found in groups for page in found]
    return [_reworded(page) for page in out] if own is GOVERNMENT else out


def key_of(spec):
    """The planner whose pages a draft names, or None."""
    named = {str(p.get('title') or '') for p in spec.get('pages') or [] if isinstance(p, dict)}
    name = str(spec.get('name') or '')
    return next((key for key, about in PLANNERS.items() if len(named & set(about['names'])) >= 4 and bool(about['year']) == (str(YEAR) in name)), None)


TOPICS = {   # agent, topic: words the writer matches with the keys below
    'entrance': ('ADHD Planners Agent', 'printable entrance exam study planner with chapter list, repeat rounds and mock test log for students'),
    'government': ('ADHD Planners Agent', 'printable government exam planner with syllabus tick list, news of the day and form dates for applicants'),
    'entrance2027': ('ADHD Planners Agent', 'printable 2027 entrance exam calendar planner with dated weeks, holidays of India and chapter list for students'),
    'government2027': ('ADHD Planners Agent', 'printable 2027 government exam calendar planner with dated weeks, holidays of India and form dates for applicants'),
}


def _lines(node, found):
    """The headings on a page, for the draft."""
    if node[0] in ('rows', 'cols'):
        for _weight, child in node[1]:
            _lines(child, found)
    elif node[0] == 'table':
        found += list(node[2]) if not node[1] else [node[1]]
    elif node[1]:
        found.append(node[1])
    return found


def specs(_planner):
    """Four drafts for the no-AI writer; their page names lead build() to the real planners."""
    rows = {
        'entrance': ('Student', 'Entrance Exam Study', 'students in India who prepare for an entrance exam beside school or coaching', ('entrance', 'chapter', 'repeat', 'students'),
                     'Chapters, coaching notes and mock tests pile up, and nobody can say in November what was really repeated.',
                     ['entrance exam', 'study planner', 'chapter tracker', 'mock test log', 'exam timetable']),
        'government': ('Job Applicant', 'Government Exam Study', 'applicants for government jobs in India who study for one or more exams', ('government', 'syllabus', 'news', 'applicants'),
                       'Several forms, a long syllabus and the news of every day do not fit into one notebook.',
                       ['government exam', 'exam planner', 'current affairs log', 'syllabus tracker', 'mock test log']),
        'entrance2027': ('Student', '2027 Entrance Exam Calendar', 'students in India whose entrance exam is in 2027', ('2027', 'entrance', 'dated', 'holidays', 'students'),
                         'A plan without real dates forgets school exams, festivals and family weddings.',
                         ['2027 exam planner', '2027 study planner', 'entrance exam', 'weekly study plan', 'exam calendar']),
        'government2027': ('Job Applicant', '2027 Government Exam Calendar', 'applicants whose government exams and form dates are in 2027', ('2027', 'government', 'dated', 'form', 'applicants'),
                           'Last days of forms, hall tickets and exam days are spread over the whole year and are easy to miss.',
                           ['2027 exam calendar', 'government exam', 'form date tracker', '2027 weekly planner', 'job exam planner'])}
    out = []
    for key, (buyer, job, who, words, problem, tags) in rows.items():
        by_name = {title: node for _g, title, node, _s in pages(key)}
        names = [f"{name} (Sections: {', '.join(_lines(by_name[name], [])[:5])})" for name in PLANNERS[key]['names']]
        spec = _planner('planner', job, words, problem, names, [(buyer, who)], tags)
        spec['inside'].append(f'Months, weeks, days, sleep and breaks and the exam day: {len(by_name)} different pages in all')
        spec['count'], spec['india_study'] = len(by_name) + 3, key
        out.append(spec)
    return out


def draw(path, key, size, saver=False, name=None, theme='ocean'):
    from pdf_book import Book
    about, found = PLANNERS[key], pages(key)
    book = Book(size, name or about['name'], theme, saver=saver)
    book.page('Start here', 'Five steps. You write the exam, the date and the subjects yourself.', 'How to use', group='Start')
    book.steps(START[about['kind']])
    book.h2('Printing')
    book.bullets(['Print at 100 % (actual size). The pack holds one copy for A4 paper and one for US Letter.', 'Print only what you use: one week page for each week, one chapter page for each chapter.',
                  'The ink-saving copy has the same pages without coloured areas. A copy shop can print it in black.', 'On a phone or tablet, open the PDF in an app that can write on PDFs.'])
    book.para('This planner only helps you to plan. It names no exam and promises no result; dates and rules stand on the official pages.')
    firsts = {}
    for group, title, _node, _sub in found:
        firsts.setdefault(group, title)
    book.y -= 8
    book.block(min(300, 34 + 17 * len(firsts)), ('links', 'Go to', list(firsts.values())))
    book.fill('My first week with this planner')
    for group, title, node, sub in found:
        book.layout(title, node, sub, group, group=group)
    facts = [f'{len({t for _g, t, _n, _s in found})} different pages', 'Months, weeks, days, chapters, repeat rounds', 'Mock test log, error book, sleep and breaks',
             f'All weeks of {YEAR} with public holidays of India' if about['year'] else 'Undated: begin on any day']
    return book.save(path, 'Ink-saving copy' if saver else f'Planner {YEAR}' if about['year'] else 'Undated planner', 'You write the name and the date of your exam.', facts, subject=f'Planner pages: {name or about["name"]}')


def build(folder, spec):
    """(files, how-to steps) for a draft that names our pages, else None."""
    key = key_of(spec)
    if key is None:
        return None
    import pdf_themes
    pdf_themes.register_themes_in_pdf_design()
    theme, base, files = pdf_themes.get_theme_for_spec(spec)['slug'], spec['short_name'], []
    for saver in (False, True):
        for size in ('A4', 'Letter'):
            files.append(f"{base}{'-ink-saving' if saver else ''}-{size}.pdf")
            count = draw(os.path.join(folder, files[-1]), key, size, saver, spec['name'], theme)
    return files, ['Open the PDF for your paper: A4 or US Letter. The file with ink-saving in its name has no coloured areas.', 'Write the name and the date of your exam on the first pages.',
                   f'Use the contents page to jump to any of the {count} pages.', 'Print as many copies as you need for yourself.']
