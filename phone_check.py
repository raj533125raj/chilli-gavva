"""phone_check.py - what makes an answer on the owner's phone right. Used by the daily self-check in the robot and by tools/phone_answers.py.

An answer is {'messages': [(kind, text, buttons)], 'seconds', 'crash', 'part'}; judge() names everything that is wrong with it.
"""
import contextlib
import re
import sqlite3

LINES, WALL, SLOW = 5, 640, 2.0
INSIDE = re.compile(r'\b(?:tg_[a-z_]+|agent_data|DB_PATH|Traceback|sqlite3?|JSON|HTTP ?\d*|\w+Error|\w+Exception|stdout|stderr|None|null)\b')
LOST = ('ardam kaaledu', 'lo problem vachindi', 'lo chinna problem vachindi')
STEP = re.compile(r'(?<![\w/.:])/[a-z][a-z0-9_]*(?: (?:\d+|[a-z]+))*')


def truth(db):
    """The numbers of this robot, counted straight from its tables (not with the code that writes the answers)."""
    with contextlib.closing(sqlite3.connect(db)) as conn:
        def one(sql):
            try:
                return conn.execute(sql).fetchone()[0] or 0
            except sqlite3.OperationalError:
                return 0
        return {'waiting': one("SELECT COUNT(*) FROM approvals WHERE status='pending' AND kind='public_draft'"), 'listed': one("SELECT COUNT(*) FROM gumroad_attempts WHERE state='listed'"),
                'sales': one('SELECT SUM(count) FROM sales')}


CLAIMS = (('waiting', re.compile(r'(?i)(?:waiting drafts?|drafts? waiting|pending drafts?)\s*[:=-]?\s*(\d+)|(\d+)\s*(?:drafts? (?:waiting|pending)|waiting drafts?|pending drafts?)')),
          ('listed', re.compile(r'(?i)\blisted\s*[:=]\s*(\d+)|(\d+)\s+(?:products?|packs?) (?:listed|store lo|shop lo|amma?kaniki)')),
          ('sales', re.compile(r'(?i)(?:total sales?|sales? total|motham sales?)\s*[:=-]?\s*(\d+)|motham (\d+) sales?')))


def false_numbers(text, facts):
    found = []
    for name, pattern in CLAIMS:
        for match in pattern.finditer(text):
            said = int(next(g for g in match.groups() if g is not None))
            if said != facts[name]:
                found.append(f'{name}: said {said}, is {facts[name]}')
    return found


def next_line(text):
    lines = [line for line in text.split('\n') if line.startswith('Next:')]
    return lines[-1] if lines else ''


def judge(answer, facts):
    """Everything that is wrong with one answer, as short words."""
    texts, wrong = [m[1] for m in answer['messages']], []
    if answer['crash']:
        wrong.append('crash ' + answer['crash'])
    if not texts:
        return wrong + ['no answer']
    whole = '\n'.join(texts)
    if any(word in whole.lower() for word in LOST):
        wrong.append('not understood')
    import phone_edge
    for kind, text, _buttons in answer['messages']:
        copied = answer.get('copied', answer.get('part') in phone_edge.COPY | phone_edge.WITH_NUMBER) or 'Roju kavalsinavi' in text          # a text to paste somewhere keeps its own shape
        if kind == 'text' and not copied and len(text.split('\n')) > LINES:
            wrong.append(f"{len(text.split(chr(10)))} lines")
        if kind == 'text' and not copied and len(text) > WALL:
            wrong.append(f'wall of {len(text)} letters')
    said = [m for m in answer['messages'] if m[0] == 'text']
    if said and not any(line.startswith('Next:') for line in said[-1][1].split('\n')):
        wrong.append('no Next line')
    elif said and not said[-1][1].split('\n')[-1].startswith('Next:'):
        wrong.append('Next is not last')
    if len(said) > 4:
        wrong.append(f'{len(said)} messages')
    if '[redacted]' in whole:                              # the safety filter blacked out a word that he needs
        wrong.append('a word is blacked out')
    inside = INSIDE.search(whole)
    if inside:
        wrong.append('inside word ' + inside.group(0))
    wrong += false_numbers(whole, facts)
    if answer['seconds'] > SLOW:
        wrong.append(f"slow {answer['seconds']}s")
    return wrong


def core(answer):
    """The first real line of an answer without numbers, to compare two answers."""
    for message in answer['messages']:
        for line in message[1].split('\n'):
            if line.strip() and not line.startswith('Next:'):
                return re.sub(r'[\d\W_]+', ' ', line.lower()).strip()
    return ''


def same(answer, command_answer, command):
    """A word must bring what its command brings: the same part of the robot, or nearly the same first line."""
    import difflib
    if answer['part'] and answer['part'] == command_answer['part']:
        return True
    if any(next_line(m[1]).startswith(f'Next: {command}') for m in answer['messages']):       # it names the command and waits for his press
        return True
    return difflib.SequenceMatcher(None, core(answer), core(command_answer)).ratio() > .6
