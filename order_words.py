"""U2-H: what the client reads. Short friendly English, no pressure, no promise that we cannot keep.

Every function returns one message, ready to forward. The first message to a client who wrote in another language opens with one
line in his language and says that we go on in simple English. Nothing in here invents a number: days come from the order,
the price only from the owner.
"""
import re

HELLO = {
    'es': 'Hola, gracias por tu mensaje. Lo he entendido y sigo en inglés sencillo.', 'de': 'Hallo, danke für deine Nachricht. Ich habe sie verstanden und schreibe in einfachem Englisch weiter.',
    'fr': 'Bonjour, merci pour ton message. Je l’ai compris et je continue en anglais simple.', 'pt': 'Olá, obrigado pela mensagem. Eu entendi e continuo em inglês simples.',
    'it': 'Ciao, grazie per il messaggio. L’ho capito e continuo in inglese semplice.'}
THING = {'sheet': 'spreadsheet', 'planner': 'printable', 'resume': 'resume', '': 'files'}
GETS = {'sheet': 'an Excel file that also opens in Google Sheets, and a short PDF guide', 'planner': 'print-ready PDF files, and a second copy that saves ink',
        'resume': 'the resume in two layouts, as Word files you can change and as PDF files'}
NO_AI = ('You asked for work without AI, so here is the honest answer: I build files with my own software, and that software was made with AI help. '
         'If that is not okay for you, I am not the right person, and that is fine. Is it okay for you?')
MAX_POINTS = 8


def _days(n):
    return 'one day' if n == 1 else f'{n} days'


def _hello(order):
    return HELLO.get(order.get('lang'), 'Hi! Thank you for your message.')


def _points(order):
    """What the client wants, as short points. Our own ideas are marked as ideas."""
    out = []
    for page in order['spec'].get('pages', [])[:4] if order['service'] == 'planner' else []:
        boxes = [n for s in page['sections'] for n in (s['columns'] or [s['heading']]) if n]
        out.append(f'{page["title"]}: ' + ', '.join({'Week': 'a box for every day', 'Hours': 'the hours of the day'}.get(b, b) for b in boxes))
    for tab in order['spec'].get('tabs', [])[:5] if order['service'] == 'sheet' else []:
        out.append(f'{tab["name"]}: ' + ', '.join(c['name'] for c in tab['columns']) + (' (my idea)' if tab.get('ours') and all(c['ours'] for c in tab['columns']) else ''))
    if order['service'] == 'planner':
        out += [r['text'] for r in order['reqs'] if r['kind'] in ('title', 'start', 'paper', 'count', 'logo')]
    if order['service'] == 'resume':
        person = order['spec']['person']
        jobs = next((c for k, _n, c in person['sections'] if k == 'jobs'), [])
        out += [f'A resume for {person["name"]}'] if person['name'] else ['A resume']
        out += [f'{role}, {firm}' if firm else role for role, firm, _d, _p in jobs[:3]]
        out += [r['text'] for r in order['reqs'] if r['kind'] == 'letter']
    else:
        out += [r['text'] for r in order['reqs'] if r['kind'] not in ('tab', 'column', 'title', 'page', 'section', 'start', 'paper', 'count', 'logo', 'other', 'file', 'week_start')]
    more = len(out) - MAX_POINTS
    return ['- ' + p.replace(' (our idea)', ' (my idea)') for p in out[:MAX_POINTS]] + ([f'- and {more} more points from your message'] if more > 0 else [])


def first_answer(order):
    """The first answer: what I understood, what I cannot do, and at most five questions."""
    if order['refused']:
        return polite_no(order)
    out = [_hello(order)]
    if not order['service']:
        out += ['I make three things: custom spreadsheets, resumes with a cover letter, and printable planners or log books.', 'Please tell me:']
        return '\n'.join(out + [f'{n}. {q}' for n, q in enumerate(order['questions'], 1)])
    points = _points(order)
    if order.get('too_big'):
        out += too_big(order).split('\n')
    elif points:
        out += ['', 'This is what I understood:'] + points
    others = [r['text'] for r in order['reqs'] if r['kind'] == 'other']
    if order['cannot']:
        out += ['', f'One honest word: I cannot do this part: {", ".join(order["cannot"])}. The rest is possible.']
    if others:
        out += ['', 'I am not sure about this wish yet: "' + others[0].strip('. ') + '". Can you tell me a little more?']
    if order['flags']['no_ai']:
        out += ['', NO_AI]
    asks = list(order['questions'])
    if order.get('too_big') and order['service'] == 'sheet':
        later = [t['name'] for t in order['spec']['tabs'][3:]]
        asks = ['Is step 1 right for you? If other parts are more important, write: only these tabs, and their names.'] + [q for q in asks if not any(f'"{name}"' in q for name in later)][:4]
    if asks:
        out += ['', 'Before I start, please answer in one message:' if len(asks) > 1 else 'One question before I start:']
        out += [f'{n}. {q}' for n, q in enumerate(asks, 1)] if len(asks) > 1 else asks
        out += ['If you do not know an answer, write "your choice".']
    if order['flags']['rush']:
        out += ['', f'You need it fast. My normal time is {_days(order["days"])}. I will try to be faster, but I do not want to promise it.']
    return '\n'.join(out)


def offer(order, price='', hello=False):
    """After the answers: what he gets, when, and (only when the owner set it) the price."""
    out = [_hello(order) + ' I have everything I need.' if hello else 'Thank you, now everything is clear.' if not order['questions'] else 'Here is my offer.', f'You get {GETS[order["service"]]}.']
    out += _points(order)
    out += [f'Time: {_days(order["days"])} after your yes.', 'One round of changes is included.']
    if price:
        out.append(f'Price: {price}')
    return '\n'.join(out + ['Shall I start?'])


def too_big(order):
    """Start small: the first part now, the rest as a second step."""
    names = [t['name'] for t in order['spec'].get('tabs', [])]
    first, later = names[:3], names[3:]
    out = ['', 'This is a big wish, so let us start small. Then you see quickly if you like my work.']
    if first:
        out += [f'Step 1: {", ".join(first)}, with a dashboard.', f'Step 2, when step 1 is right: {", ".join(later[:6])}' + (' and the rest.' if len(later) > 6 else '.')]
    else:
        out.append('Step 1: the first part of it, about 100 pages. Step 2, when step 1 is right: the rest.')
    return '\n'.join(out)


def delivery(order, files):
    """With the files: three steps, then one free change."""
    if order['service'] == 'sheet':
        steps = ['Open the Excel file (or upload it to Google Drive and open it with Google Sheets).', 'Read the tab "Start Here". It takes two minutes.',
                 'Type your data in the pale blue cells. The dashboard fills in by itself.']
        if any(r['kind'] == 'file' for r in order['reqs']):
            steps[2] = 'Your own rows are already inside. Please compare a few of them with your old list.'
    elif order['service'] == 'planner':
        steps = ['Open the PDF for your paper size: ' + ' or '.join('US Letter' if p == 'Letter' else p for p in order['spec']['papers']) + '.', 'Print one page first and choose "Actual size" or 100 %.',
                 'Print the rest. The file with "ink-saving" in its name uses less ink.']
    else:
        steps = ['Read every line. All facts come from your message, so please check names and years.', 'Choose the layout you like: "classic" or "modern".',
                 'Send the PDF. Use the Word file when you want to change something.' if any(f.endswith('.pdf') for f in files) else 'Change the Word file whenever you like and save it as PDF.']
    out = [f'Hi! Your {THING[order["service"]]} is ready.'] + [f'{n}. {s}' for n, s in enumerate(steps, 1)]
    return '\n'.join(out + ['The picture shows your list. Every point was checked in the finished files.', 'One round of changes is free. Just tell me what you would like different.'])


def changed(order):
    return f'Hi! I made your changes, and the new files are here.\nPlease use these and delete the older ones.\nIs your {THING[order["service"]]} right now?'


def nudge(order):
    """No answer for two days. Once, friendly, with a way out."""
    count = len(order['questions'])
    ask = 'I still need your answers to my questions, then I can start.' if count > 1 else f'I still need one answer: {order["questions"][0]}' if count else 'Shall I start with your order?'
    return f'Hi! A short reminder about your {THING[order["service"]]}.\n{ask}\nIf you do not need it any more, that is fine too. Just tell me.'


def goodbye(order):
    """He wants work without any AI: that is respected."""
    return 'Thank you for the clear answer. I respect that, so I will not start.\nI hope you find the right person for it. I wish you all the best.'


def late(order):
    return (f'Hi! I need more time for your {THING[order["service"]]} than I said, and I am sorry about that.\nI want to check it properly before you get it.\n'
            'I will write to you again tomorrow, with the files or with a clear new day.\nIf the delay is a problem for you, please tell me.')


def unhappy(order):
    return ('I am sorry that it is not what you hoped for. Thank you for telling me.\nPlease write the two or three things that bother you most. A screenshot helps.\n'
            'I will correct them first and show you the result. If I cannot make it right, we will find a fair end.')


def refund(order):
    return ('I understand, and I am sorry that it did not work out.\nYou will get your money back in the same way you paid. The site you paid on decides how many days that takes.\n'
            'I will delete your data from my side. If you like, tell me in one line what was missing, so that I can do better.')


def thanks(order):
    return (f'Thank you for your order. I hope your {THING[order["service"]]} helps you every week.\nIf you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.\n'
            'If something does not work later, just write to me.')


def polite_no(order):
    from order_words_lists import REFUSE
    line = next((text for key, _w, text in REFUSE if key == order['refused']), 'this kind of work')
    other = {'homework': 'I can make you a study planner or a table for your own notes.', 'false': 'I can make you a good resume or sheet from facts that are true.', 'medical': 'I can make you a plain log to write things down for your doctor.',
             'legal': 'I can make you a tracker for dates and papers.', 'tax': 'I can make you a sheet that keeps your income and costs in order for your tax adviser.', 'invest': 'I can make you a sheet that lists what you own.',
             'password': 'You can send me an empty copy of the file instead, without any login.', 'copy': 'I can make you a new one from your own list of wishes.', 'personal': 'I can make you a contact sheet that you fill in yourself.'}.get(order['refused'])
    return '\n'.join([_hello(order), f'I cannot help with this one: I do not do {line}.'] + ([other + ' Would that help you?'] if other else []) + ['I wish you all the best.'])


ALL = {'first answer': first_answer, 'offer': offer, 'start small': too_big, 'changed': changed, 'reminder': nudge, 'late': late, 'unhappy': unhappy, 'goodbye': goodbye, 'refund': refund, 'thank you': thanks, 'polite no': polite_no}
BANNED = re.compile(r'(?i)\b(?:guarantee\w*|100 ?% (?:sure|safe|satisf\w*)|best (?:in the world|price)|act now|hurry|last chance|only today|limited|risk[- ]free|you will (?:get the job|earn|save money)|5[- ]star|five stars?)\b')


def problems(text):
    """What is wrong with a message for a client: too long, pressure, a promise, a stray mark."""
    out = []
    if len(text) > 2600:
        out.append('longer than 2600 characters')
    if BANNED.search(text):
        out.append('pressure or a promise: ' + BANNED.search(text)[0])
    if re.search(r'⟦|⟧|\{|\}|\bNone\b|\(our idea\)', text):
        out.append('a stray mark')
    if any(len(s.split()) > 34 for s in re.split(r'[.!?\n]', re.sub(r'(?m)^- .*$', '', text))):
        out.append('a sentence of more than 34 words')
    return out
