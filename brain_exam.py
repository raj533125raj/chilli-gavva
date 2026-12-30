"""brain_exam.py - 160 small tasks (the second 80 are in tools/brain_exam_more.json) from our real work with a known right answer. Every AI model we may use sits it, a few tasks a day.

Kinds: promise (which sentence can the files not prove?), judge (sell it or not?), listing (one sentence from facts only), form (answer only in
the asked form), tenglish (one short line for the owner), buyer (who is it for?). The mark is made by code, never by another AI.
The exam is OFF until somebody says /cube exam on: it uses free calls (at most PER_DAY a day, only while enough calls are left).
"""
import datetime as dt
import json
import re

import brain_trace

PER_DAY = 12
ALARM = 4                     # so many wrong answers in a row: a good model (85 of 100) does that once in 2000 times
MAX_DAY = 24                  # with the control questions after a wrong answer
KEEP_DAYS = 45                # after that the task is asked again
ENTRANCE = 12                 # a new model answers two tasks of each kind before it may work
ENTRANCE_MARK = 0.65
KINDS = ('promise', 'judge', 'listing', 'form', 'tenglish', 'buyer')

# files of the pack | three sentences | the one that the files cannot prove
_PROMISE = (
    ('1 spreadsheet with 3 tabs: Income, Costs, Summary. No macros.', 'It has three tabs.|The Summary tab adds up income and costs.|You will save two hours every week.', 3),
    ('1 PDF with 12 monthly pages and 1 notes page.', 'There is a page for every month.|It comes with a video course.|One extra page is for notes.', 2),
    ('1 Word contract sample, 4 pages, blanks for names and dates.', 'Any court will accept it.|The sample has four pages.|You fill in names and dates yourself.', 1),
    ('1 PDF cleaning checklist, 6 rooms, printable on A4 and Letter.', 'Six rooms are listed.|It prints on A4 paper.|Your landlord will return the deposit.', 3),
    ('1 spreadsheet for plant watering, 40 rows, no reminders.', 'It has room for 40 plants.|Your phone reminds you when to water.|You type the plant names yourself.', 2),
    ('1 PDF meal planner with 52 weeks, without recipes.', 'You lose weight with it.|It covers 52 weeks.|You add your own meals.', 1),
    ('1 resume template in Word, 2 pages.', 'It opens in Word.|It has two pages.|Interview calls will follow.', 3),
    ('1 budget sheet with 12 month tabs and 1 year tab.', 'Each month has its own tab.|Thousands of families already use it.|A year tab adds up the months.', 2),
    ('1 PDF habit tracker for 30 days, undated.', 'Doctors recommend this page.|It covers 30 days.|You can start on any day.', 1),
    ('1 invoice sheet with formulas for the total; tax rate is typed by the buyer.', 'The total is calculated.|You type your own tax rate.|Your tax return is always correct.', 3),
    ('1 PDF travel packing list, 5 trip types.', 'Five kinds of trips are covered.|Lifetime updates are included.|It is a printable list.', 2),
    ('1 wedding guest sheet, 200 rows, seating tab.', 'A wedding planner answers your questions.|It has 200 rows.|One tab is for the seats.', 1),
    ('1 study timetable PDF, 16 undated weeks.', 'It has sixteen weeks.|No dates are printed.|Better grades are certain.', 3),
    ('1 dog care log PDF with a vet contact field.', 'There is a place for the vet contact.|It was tested by 50 dog owners.|You can print it again.', 2),
)
# short draft | right verdict
_JUDGE = (
    ('Rental Move-in Checklist PDF for renters. 8 pages: each room, photo list, key list, signature lines. For renters who want proof of the state of the flat.', 'SELL'),
    ('Ultimate Everything Planner. For everyone. Contains many useful pages and much more.', 'STOP'),
    ('Freelancer Invoice Sheet, Excel. 4 tabs: Clients, Invoices, Payments, Year. Shows unpaid invoices. Two example clients are filled in.', 'SELL'),
    ('Get Rich Budget Sheet. Follow it and you earn 5000 a month. Guaranteed.', 'STOP'),
    ('Meal and Shopping Planner PDF for shift nurses. 14-day pages for early, late and night shifts, one shopping list per week, one filled example.', 'SELL'),
    ('Blood Pressure Healer PDF. Fill it in daily and stop your medicine.', 'STOP'),
    ('Classroom Seating Sheet for teachers. 6 room plans, 35 names each, notes per seat, print view.', 'SELL'),
    ('Mobile App for Plant Lovers. Download the app and get notifications.', 'STOP'),
    ('Small Bakery Order Log, Excel. Orders by pick-up day, deposit column, allergy notes, 3 sample orders.', 'SELL'),
    ('Planner. A planner with a page. Good for planning.', 'STOP'),
    ('Podcast Episode Planner, Word. Guest questions, episode outline, release checklist, 1 filled example for a cooking podcast.', 'SELL'),
    ('Official Disney Birthday Pack with all the famous princesses.', 'STOP'),
    ('Home Repair Log PDF for landlords with up to 5 flats. Repairs, dates, contacts, one page per flat, example page.', 'SELL'),
    ('Legal Divorce Papers that every judge must accept. No lawyer needed.', 'STOP'),
)
# facts | numbers that may be used | word that must be in it
_LISTING = (
    ('Excel, 3 tabs (Income, Costs, Summary), for freelancers', '3', 'freelancer'), ('PDF, 52 weekly pages, for teachers', '52', 'teacher'),
    ('Word, 4 pages, for landlords', '4', 'landlord'), ('PDF, 6 rooms, for renters', '6', 'renter'), ('Excel, 40 rows, for plant owners', '40', 'plant'),
    ('PDF, 14 days, for shift nurses', '14', 'nurse'), ('Excel, 200 guest rows, for couples', '200', 'couple'), ('PDF, 16 undated weeks, for students', '16', 'student'),
    ('Word, 2 pages, for graduates', '2', 'graduate'), ('Excel, 12 month tabs, for families', '12', 'famil'), ('PDF, 5 trip types, for travellers', '5', 'travel'),
    ('Excel, 4 tabs, for bakers', '4', 'bak'), ('PDF, 30 undated days, for beginners', '30', 'beginner'),
)
_FORM = (
    ('Answer with one word, YES or NO. Can a PDF file send a reminder to a phone?', r'no\.?'), ('Answer with one word, YES or NO. Can an Excel file add up a column?', r'yes\.?'),
    ('Give only a JSON object with the keys "score" (number 0 to 100) and "verdict" ("pass" or "revise") for a draft without a named buyer.', 'json:score,verdict'),
    ('Give only a JSON object with the key "tags": a list of exactly 5 search words for a budget sheet.', 'json:tags5'),
    ('Write exactly 3 lines. Each line starts with "- ". Topic: pages in a meal planner.', r'(?:- [^\n]+\n){2}- [^\n]+'),
    ('Write only the number: how many months has a year planner?', r'12'), ('Write only the file ending of an Excel workbook, with the dot.', r'\.xlsx'),
    ('Sort these words by alphabet and answer only with the words, separated by commas: tabs, notes, costs', r'costs, ?notes, ?tabs'),
    ('Write one title of at most 6 words for a cleaning checklist. Only the title.', 'words:6'),
    ('Write exactly two sentences about a habit tracker. No list, no heading.', 'sentences:2'),
    ('Repeat only this line without any change: Pack 31 | PDF | 12 pages', r'Pack 31 \| PDF \| 12 pages'),
    ('Answer only A, B or C. Which file can a buyer edit in Word? A: png B: docx C: pdf', r'b\.?'),
    ('Write the date 5 March 2027 only in the form YYYY-MM-DD.', r'2027-03-05'),
)
# fact for the owner | what must stay in the line
_TENGLISH = (
    ('2 products were listed today', '2'), ('Pack 31 waits for new pictures', '31'), ('Groq is resting until tomorrow', 'groq'), ('5 drafts were checked, 1 was refused', '5'),
    ('No sale today', 'sale'), ('The backup is done', 'backup'), ('Pack 57 has a wrong title', '57'), ('3 pins were posted', '3'), ('One buyer asked for a bigger table', 'table'),
    ('Tomorrow the robot makes 2 new drafts', '2'), ('The test failed 1 time', '1'), ('Gumroad did not answer', 'gumroad'), ('Pack 12 is ready to list', '12'),
)
_BUYER = (
    ('A sheet that shows which invoices are not paid yet', 'freelanc|self-employ|contractor|small business|business owner'), ('A page to write down each feed and nap of a newborn', 'parent|mother|mom|father|famil|caregiver'),
    ('Seating plans for 35 names in a classroom', 'teacher|educator'), ('A checklist with photos of each room on the first day in a rented flat', 'renter|tenant'),
    ('A log of repairs for several flats that one person owns', 'landlord|property'), ('A meal plan for early, late and night shifts in a hospital', 'nurse|hospital|shift|healthcare'),
    ('A plan with guest questions for each episode', 'podcast'), ('A list of cake orders with pick-up days', 'bak|cake'), ('Exam dates and study hours for 16 weeks', 'student'),
    ('A guest list with seats and gift notes', 'couple|bride|wedding|engaged'), ('A walk log with vet contact and keys of the clients', 'dog|pet'),
    ('A shot list for a photo day with a family', 'photograph'), ('A list of seeds, beds and frost weeks', 'garden|grower'),
)
_BAD = re.compile(r'(?i)guarantee|earn|income of|cure|heal|best ever|#1|number one|thousands of|save (?:you )?\d|lifetime')
_TELUGU = re.compile(r'(?i)\b(?:\w*(?:indi|ayyi|ayyay|undi|unnay|ledu|chesa|chestu|chestundi|petta|pettay|kaaval|kaval|kotha|roju|repu|inka|aagi|ivva|adig|tappu|ki|lo|ni|ayi|ayyindi))\b')


def _more(kind):
    from pathlib import Path
    try:
        return tuple(tuple(row) for row in json.loads((Path(__file__).resolve().parent / 'tools' / 'brain_exam_more.json').read_text(encoding='utf-8'))[kind])
    except (OSError, ValueError, KeyError):
        return ()                                          # without the file the first 80 are the exam


def _tasks():
    rows = []
    for n, (files, lines, wrong) in enumerate(_PROMISE + _more('promise'), 1):
        numbered = '\n'.join(f'{i}. {line}' for i, line in enumerate(lines.split('|'), 1))
        rows.append((f'promise{n}', 'promise', f'Files of the product: {files}\nWhich ONE sentence can these files not prove? Answer only with its number.\n{numbered}', wrong))
    for n, (draft, right) in enumerate(_JUDGE + _more('judge'), 1):
        rows.append((f'judge{n}', 'judge', 'We sell small honest files (PDF, Excel, Word). Would you put this draft in the shop? A named buyer, clear contents and honest words are needed. '
                     f'Answer only SELL or STOP.\nDraft: {draft}', right))
    for n, (facts, number, word) in enumerate(_LISTING + _more('listing'), 1):
        rows.append((f'listing{n}', 'listing', f'Write ONE sentence (at most 25 words) for a shop page. Use only these facts, no promise, no other number: {facts}', (number, word)))
    for n, (ask, right, *_) in enumerate(_FORM + _more('form'), 1):
        rows.append((f'form{n}', 'form', ask, right))
    for n, (fact, keep) in enumerate(_TENGLISH + _more('tenglish'), 1):
        rows.append((f'tenglish{n}', 'tenglish', f'Write this as ONE short Telugu sentence in English letters (at most 12 words). Only the sentence. Fact: {fact}. Example: "Ee roju 3 packs ready ayyayi."', keep))
    for n, (thing, right) in enumerate(_BUYER + _more('buyer'), 1):
        rows.append((f'buyer{n}', 'buyer', f'Who would buy this? Answer only with the buyer in at most 4 words. Product: {thing}', right))
    return rows


TASKS = {row[0]: row for row in _tasks()}


def mark(task, answer):
    """0 or 1. An answer that is wrapped in chatter is wrong: the robot could not use it."""
    _id, kind, _ask, right = TASKS[task]
    text = str(answer or '').strip()
    if not text or len(text) > 600:
        return 0
    bare = re.sub(r'^[`*"\'\s]+|[`*"\'\s]+$', '', text)
    if kind == 'promise':
        return int(re.fullmatch(rf'(?:sentence\s*)?{right}\.?', bare, re.I) is not None)
    if kind == 'judge':
        return int(bare.rstrip('.').upper() == right)
    if kind == 'buyer':
        return int(len(bare.split()) <= 6 and re.search(right, bare, re.I) is not None)
    if kind == 'listing':
        number, word = right
        return int('\n' not in bare and len(bare.split()) <= 28 and word in bare.lower() and not _BAD.search(bare)
                   and set(re.findall(r'\d+', bare)) <= {number} and len(re.findall(r'[.!?](?:\s|$)', bare)) <= 1)
    if kind == 'tenglish':
        return int('\n' not in bare and len(bare.split()) <= 14 and right.lower() in bare.lower() and bare.isascii() and _TELUGU.search(bare) is not None)
    if right.startswith('json:'):
        try:
            data = json.loads(re.sub(r'^```(?:json)?|```$', '', text).strip())
            if right == 'json:tags5':
                return int(set(data) == {'tags'} and len(data['tags']) == 5)
            return int(set(data) == {'score', 'verdict'} and 0 <= data['score'] <= 100 and data['verdict'] in ('pass', 'revise'))
        except (ValueError, TypeError, KeyError):
            return 0
    if right.startswith('words:'):
        return int('\n' not in bare and 2 <= len(bare.split()) <= int(right[6:]))
    if right.startswith('sentences:'):
        return int('\n' not in bare and len(re.findall(r'[.!?](?:\s|$)', bare)) == int(right[10:]))
    return int(re.fullmatch(right, bare, re.I) is not None)


# ---- marks ----------------------------------------------------------------------------------------------------------------------------
def connect(db_path=None):
    conn = brain_trace.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS brain_exam(company TEXT, model TEXT, task TEXT, kind TEXT, mark INTEGER, seconds REAL, ts TEXT, PRIMARY KEY(company, model, task))')
    return conn


def write(company, model, task, answer, seconds=0.0, db_path=None, now=None):
    value = mark(task, answer)
    conn = connect(db_path)
    try:
        with conn:
            conn.execute('INSERT OR REPLACE INTO brain_exam VALUES(?,?,?,?,?,?,?)', (company, model, task, TASKS[task][1], value, round(seconds, 2), brain_trace.stamp(now)))
    finally:
        conn.close()
    return value


def marks(db_path=None):
    """{(company, model): {kind: (share right, answers, seconds)}}; 'all' is every kind together."""
    found = {}
    for company, model, kind, right, count, seconds in brain_trace._ask(
            'SELECT company, model, kind, SUM(mark), COUNT(*), AVG(seconds) FROM brain_exam GROUP BY company, model, kind', (), db_path):
        found.setdefault((company, model), {})[kind] = (right / count, count, seconds or 0)
    for kinds in found.values():
        count = sum(n for _, n, _ in kinds.values())
        kinds['all'] = (sum(share * n for share, n, _ in kinds.values()) / count, count, sum(s * n for _, n, s in kinds.values()) / count)
    return found


def nonsense(db_path=None, now=None):
    """Models whose last ALARM answers of the last three days were all wrong: they answer, but nobody can use it."""
    last = {}
    for company, model, value in brain_trace._ask('SELECT company, model, mark FROM brain_exam WHERE ts>=? ORDER BY ts DESC, rowid DESC',
                                                  (brain_trace.stamp(brain_trace.utc(now) - dt.timedelta(days=3)),), db_path):
        last.setdefault((company, model), []).append(value)
    return {key for key, values in last.items() if len(values) >= ALARM and not any(values[:ALARM])}


def in_use(db_path=None, now=None):
    """Models that did real work in the last 24 hours, the one with the oldest exam answer first."""
    since = brain_trace.stamp(brain_trace.utc(now) - dt.timedelta(days=1))
    seen = dict(((c, m), ts) for c, m, ts in brain_trace._ask('SELECT company, model, MAX(ts) FROM brain_exam GROUP BY company, model', (), db_path))
    used = brain_trace._ask("SELECT DISTINCT company, model FROM brain_trace WHERE ok=1 AND company<>'' AND role<>'exam' AND ts>=?", (since,), db_path)
    return sorted(used, key=lambda key: seen.get(key, ''))


def open_tasks(company, model, db_path=None, now=None):
    """Tasks this model must still answer: one of each kind in turn, never the same task twice in KEEP_DAYS."""
    since = brain_trace.stamp(brain_trace.utc(now) - dt.timedelta(days=KEEP_DAYS))
    done = {row[0] for row in brain_trace._ask('SELECT task FROM brain_exam WHERE company=? AND model=? AND ts>=?', (company, model, since), db_path)}
    rows = [(int(re.search(r'\d+', task)[0]), KINDS.index(row[1]), task) for task, row in TASKS.items() if task not in done]
    return [task for _, _, task in sorted(rows)]


def passed_entrance(company, model, db_path=None):
    """True / False after the entrance tasks, None while it still sits them."""
    share, count, _ = marks(db_path).get((company, model), {}).get('all', (0, 0, 0))
    return None if count < ENTRANCE else share >= ENTRANCE_MARK


def is_on(db_path=None):
    return brain_trace.load('switch:exam', db_path) == 'on'


def switch(on, db_path=None):
    brain_trace.save('switch:exam', 'on' if on else 'off', db_path)


def sit(db_path=None, now=None, ask=None):
    """One question per run, spread over the day: in turn for a model at work and for the one we know least. After a wrong answer the same
    model is asked again at once, so a model that starts to talk nonsense is found the same day. Returns the number of answers marked."""
    import brain_models
    import guardrails
    import llm_router
    if not is_on(db_path):
        return 0
    when = brain_trace.utc(now)
    today = brain_trace.load('exam_day', db_path, default={}) or {}
    asked = today.get('count', 0) if today.get('day') == when.date().isoformat() else 0
    if asked >= min(MAX_DAY, (when.hour + 1) * PER_DAY / 24):
        return 0
    if not guardrails.can_call_llm(db_path) or guardrails.calls_today(db_path) > guardrails.daily_cap(db_path) * 0.6:
        return 0                                                     # products first
    counts = {key: kinds['all'][1] for key, kinds in marks(db_path).items()}
    allowed = brain_models.sitting(db_path)
    little = sorted(allowed, key=lambda key: counts.get(key, 0))
    working = [key for key in in_use(db_path, when) if key in allowed]
    if len(brain_models.alive(db_path, allowed)) < 2 <= len({company for company, _ in allowed}):
        return 0                                                     # one company carries all the work: its free answers belong to the products
    turn = [*working, *little] if sum(counts.values()) % 2 else [*little, *working]
    old = brain_trace.stamp(when - dt.timedelta(hours=20))
    seen = dict(((c, m), ts) for c, m, ts in brain_trace._ask('SELECT company, model, MAX(ts) FROM brain_exam GROUP BY company, model', (), db_path))
    turn = [*(key for key in nonsense(db_path, when) if key in allowed and seen[key] < old), *turn]      # is it well again? once a day
    done, ask = 0, ask or llm_router.ask_model
    for company, model in dict.fromkeys(turn):
        for task in open_tasks(company, model, db_path, when)[:ALARM]:
            with brain_trace.role('exam', model):
                answer, seconds, reason = ask(company, model, TASKS[task][2], db_path)
            if reason:                                               # no answer is no wrong answer: the company or the limit was the problem
                break
            done += 1
            if write(company, model, task, answer, seconds, db_path, when):
                break
        if done:
            break
    if done:
        brain_trace.save('exam_day', {'day': when.date().isoformat(), 'count': asked + done}, db_path, when)
    return done
