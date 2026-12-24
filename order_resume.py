"""U2-D: a client's own facts -> resume in two layouts and a cover letter (Word and PDF).

read(text) sorts the client's words into a person; it never adds one. ask(person) lists what is missing as questions.
build(folder, person, paper) writes the files. foreign_words(person, source) is the proof: every word of the resume that
the client did not write (must be empty). The letter joins his facts with the fixed sentences of GLUE, which claim nothing.
"""
import os
import re

import order_files
import pdf_design
from docx_writer import LOOKS, Doc

HEADINGS = [('text', 'Summary', r'(?:professional )?summary|profile|about me|objective'),
            ('jobs', 'Experience', r'(?:work |professional |job )?(?:experience|history)|employment(?: history)?|jobs?|work'),
            ('facts', 'Education', r'education|schools?|studies|courses?|training|certificates?|certifications?|qualifications?'),
            ('list', 'Skills', r'(?:my |key |core )?skills?|strengths|i am good at|tools|software'),
            ('list', 'Languages', r'languages?'),
            ('bullets', 'Volunteering', r'volunteer(?:ing)?(?: work)?'),
            ('bullets', 'Projects', r'projects?'),
            ('bullets', 'Interests', r'interests|hobbies')]
FIELDS = [('name', r'(?:full |my )?name(?: is)?'), ('phone', r'(?:tele)?phone(?: number)?|mobile|cell|tel'), ('email', r'e-?mail(?: address)?'),
          ('city', r'city|address|location|i live in|town'), ('link', r'linkedin|website|portfolio'),
          ('headline', r'(?:current )?(?:job )?title|headline|profession'),
          ('target', r'(?:job i want|target(?: job| role)?|applying for|position|the job|new job|role i want)')]
MONTH = r'(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?'
NOW = r'now|present|today|current(?:ly)?'
SPAN = re.compile(rf'(?i)\(?\b(?:from\s+)?(?P<a>{MONTH}(?:19|20)\d\d)\s*(?:-|–|—|to|until|till)\s*(?P<b>{MONTH}(?:19|20)\d\d|{NOW})\)?')
SINCE = re.compile(rf'(?i)\(?\bsince\s+(?P<a>{MONTH}(?:19|20)\d\d)\)?')
YEAR = re.compile(r'\(?\b((?:19|20)\d\d)\b\)?')
MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]*\w')
PHONE = re.compile(r'(?<![\w@])\+?\(?\d[\d ()./-]{6,18}\d(?!\w)')
GLUE = {'apply': 'I am applying for the position of {role}{firm}.', 'now': 'I work at {firm} at the moment ({role}).', 'last': 'My last job was at {firm} ({role}).',
        'did': 'From my work there:', 'know': 'What I bring with me: {skills}.', 'school': 'My training: {facts}.',
        'close': 'I would be glad to tell you more in a conversation.', 'thanks': 'Thank you for reading my application.'}


def _tidy(text):
    text = re.sub(r'\s+', ' ', str(text)).strip(' ,;-–—•*\t')
    return re.sub(r'\s+([.,;])', r'\1', text)


def _sentence(text):
    """'I answered the phone' -> 'Answered the phone.' Only the first word and the full stop change."""
    text = re.sub(r"(?i)^(?:and |also |then |there |where |here )*(?:i |we )(?:also |then )?(?=[a-z])", '', _tidy(text))
    text = re.sub(r'(?i)^(?:where|and)\s+', '', text)
    if not text:
        return ''
    text = text[0].upper() + text[1:]
    return text if text[-1] in '.!?' else text + '.'


def _heading(line):
    """(kind, name, rest of the line) when a line is a heading such as 'Skills: typing, French'."""
    for kind, name, words in HEADINGS:
        found = re.match(rf'(?i)^(?:my\s+)?({words})\s*(?::|-\s|$)\s*(.*)$', line)
        if found:
            return kind, name, found[2].strip()
    return None


def _field(line):
    for key, words in FIELDS:
        found = re.match(rf'(?i)^(?:my\s+)?(?:{words})\s*(?::|=|\bis\b)?\s+?(.+)$' if key in ('target',) else rf'(?i)^(?:my\s+)?(?:{words})\s*(?::|=)\s*(.+)$', line)
        if found:
            return key, _tidy(found[1])
    return None


def _dates(text):
    """(the text without its dates, '2019 - 2022')."""
    for pattern in (SPAN, SINCE):
        found = pattern.search(text)
        if found:
            end = found.groupdict().get('b') or 'present'
            end = 'present' if re.fullmatch(rf'(?i){NOW}', end) else end
            return _tidy(text[:found.start()] + ' ' + text[found.end():]), f"{found['a'][0].upper()}{found['a'][1:]} - {end[0].upper() + end[1:] if end != 'present' else end}"
    return text, ''


def _job(line):
    """[role, firm and place, dates, points] from 'Cashier at Green Market, Leeds (2019 - 2022)' or a whole sentence."""
    rest, dates = _dates(line)
    if not dates:
        return None
    points = ''
    found = re.match(r'(?i)^(.*?)\s*(?:,\s*|\.\s+)(?:where\s+)?(?:there\s+)?(i\s+.+|where\s+.+)$', rest)
    if found:
        rest, points = found[1], found[2]
    rest = re.sub(r'(?i)^(?:before that|after that|then|now|currently|earlier|at the moment)[, ]+', '', rest.rstrip('. '))
    rest = re.sub(r"(?i)^(?:i\s+(?:am|was|have been|have worked|worked|work)\s+(?:working\s+)?)(?:as\s+)?(?:an?\s+|the\s+)?", '', rest)
    rest = re.sub(r'(?i)^(?:at|for)\s+(.+?)\s+as\s+(?:an?\s+)?(.+)$', r'\2 at \1', rest)
    split = re.split(r'(?i)\s+(?:at|for|in|with|en|bei|chez|presso)\s+(?:the\s+)?|\s*[|–—]\s*|\s+-\s+|,\s*', rest, maxsplit=1)
    role, firm = _tidy(split[0]), _tidy(split[1]) if len(split) > 1 else ''
    if not role or len(role) > 70:
        return None
    if re.match(r'(?i)^i\s+[a-z]+', role):                    # 'I helped at the animal shelter since 2024': a place and what he did, no invented title
        if not firm:
            return None
        place = re.split(r'(?i)\s+(?:every|each|on|most|twice|once)\b', firm)[0]
        return [place[0].upper() + place[1:], '', dates, [_sentence(re.sub(r'(?i)\s+\.', '.', rest))]]
    firm = firm.strip(' |')
    return [role[0].upper() + role[1:], firm, dates, [_sentence(points)] if points else []]


def _items(text):
    return [_tidy(p) for p in re.split(r'[,;|\n]|\s+and\s+(?=[^,]*$)', text) if _tidy(p).strip('.')]


def _facts(text):
    """[left, year, ''] of one line about a school or a course."""
    rest, dates = _dates(text)
    if not dates:
        found = YEAR.search(text)
        dates = found[1] if found else ''
        rest = _tidy(text[:found.start()] + ' ' + text[found.end():]) if found else text
    rest = re.sub(r'(?i)[\s,]*\b(?:finished|graduated|until|since)?\s*(?:in|from)?\.?$', '', re.sub(r'(?i)^i\s+(?:finished|completed|have|did|went to|studied(?: at)?)\s+(?:an?\s+|the\s+)?', '', rest))
    return (rest[:1].upper() + rest[1:], dates, '')


def _target(text):
    text = re.sub(r'(?i)^(?:an?|the|as an?|to be an?|position (?:of|as)|job (?:of|as)|role of)\s+', '', _tidy(text).rstrip('.'))
    found = re.match(r'(?i)^(.*?)\s+(?:at|with|for)\s+(?:the\s+)?(.+)$', text)
    role, firm = (found[1], found[2]) if found else (text, '')
    return {'role': re.sub(r'(?i)\s+(?:job|position|role)$', '', _tidy(role)), 'firm': _tidy(firm)}


ORDER = ('Summary', 'Experience', 'Education', 'Skills', 'Languages', 'Projects', 'Volunteering', 'Interests')


NOT_A_FACT = re.compile(r"(?i)^(?:(?:in |on |paper:? ?|i (?:need|want|use) |please )*(?:a4|us letter|letter (?:size|paper)|word|pdf|docx)(?: (?:and|or) (?:a4|us letter|word|pdf))*(?: (?:paper|format|size|file|please|thanks?))*"
                        r"|(?:many |ok(?:ay)?,? )?(?:thanks?|thank you|please|regards|best regards|kind regards|cheers|hi|hello|hey|hi there|hello there|good (?:morning|evening|day))(?: (?:a lot|in advance|so much|very much|you|there))*"
                        r"|(?:i|we) (?:need|want|would like|am looking for|'d like) (?:an? |my |a new |the |to (?:get|have) (?:an? )?)*(?:new |good |professional |simple |modern )*(?:resume|cv|cover letter)\b.*"
                        r"|(?:can|could|would|will) you .*|(?:do|need) .*(?:cv|resume)\b.*|(?:urgent|asap|today|fast)\b.*|please (?:make|write|help|do|send|keep) .*|(?:how much|how long|when can|what do you) .*|(?:please|i need|i want|it|send|can|is it|must)\b.*\b(?:by|until|before|on) (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|tonight)\b.*|(?:please )?make it .*|.*\?)[.!?]*$")


LETTER_FOR = re.compile(r"(?i)\b(?:cover|application) letters? for (?:the |an? )?(?:job|position|role)?\s*(?:of |as )?(?:an? )?(?!(?:my|this|that|it|each|every|me|him|her|two|three|both|application|job)\b)([^.;]{4,90})")


def read(text):
    """The person as the client describes himself. Nothing is guessed: an empty place stays empty."""
    text = str(text).replace('\r', '')
    person = {'name': '', 'headline': '', 'contact': [], 'sections': [], 'targets': [], 'left': []}
    parts, current = {}, None
    contact = {}
    lines = []
    for raw in text.split('\n'):
        raw = raw.strip()
        if not raw:
            continue
        raw = re.sub(r'(?i)(?<=[.!?])\s+(?=(?:name|experience|work experience|skills|education|schools?|courses?|certificates?|languages|email|phone|projects|volunteering|interests|hobbies)\s*:)', '\n', raw)
        # a long line of prose is read sentence by sentence; short lines and lists stay whole
        for raw in raw.split('\n'):
            lines += [s for s in re.split(r'(?<=[a-z0-9)][.!?])(?<!\bSt\.)(?<!\b[MD]r\.)(?<!\bMrs\.)(?<!\bNo\.)(?<!\bCo\.)(?<!\bLtd\.)(?<!\bInc\.)\s+(?=[A-Z])', raw)] if not re.match(r'^[-•*]', raw) else [raw]
    for line in lines:
        point = bool(re.match(r'^[-•*·]\s*', line))
        plain = _tidy(line)
        asked = None if point else LETTER_FOR.search(plain)
        if asked:
            person['targets'].append(_target(asked[1]))
            continue
        if not point and NOT_A_FACT.match(plain) and not MAIL.search(plain):                           # a wish for the paper or a greeting is no line of a resume
            person['left'].append(plain)
            continue
        found = MAIL.search(plain)
        if found:
            contact['email'] = found[0]
        phone = PHONE.search(MAIL.sub(' ', SPAN.sub(' ', plain)))
        if phone and 'phone' not in contact and len(re.sub(r'\D', '', phone[0])) >= 7:
            contact['phone'] = _tidy(phone[0])
        field = _field(plain)
        if field:
            key, value = field
            if key in ('name', 'headline'):
                person[key] = person[key] or value.rstrip('.')
            elif key == 'target':
                person['targets'].append(_target(value))
            elif key not in contact:
                contact[key] = value
            continue
        named = re.match(r"^(?i:hi|hello|hey|dear \w+)?[,!. ]*(?i:my name is|i am called|i'm called|i am|i'm)\s+([A-Z][\w'-]*(?:\s+[A-Z][\w'-]*){1,3}|(?<=name is )[A-Z][\w'-]*)", plain)
        if named and not person['name']:
            person['name'] = named[1]
            place = re.search(r'(?i)\bi live in\s+([^.,;]+(?:,\s*[A-Z][\w ]+)?)', plain)
            if place:
                contact.setdefault('city', _tidy(place[1]))
            continue
        place = re.search(r'(?i)^i live in\s+([^.;]+)', plain)
        if place:
            contact.setdefault('city', _tidy(place[1]))
            continue
        wants = re.search(r"(?i)\b(?:i (?:want|would like|need|am looking) to (?:apply|send it) (?:for|to)|i(?:'m| am) applying (?:for|to)|i want to (?:become|work as)|apply(?:ing)? for)\s*:?\s+(.+)$", plain)
        if wants:
            person['targets'].append(_target(re.split(r'(?i)[.;]|\s+(?:and|but) i\b', wants[1])[0]))
            continue
        head = None if point else _heading(plain)
        if head:
            kind, current, plain = head
            parts.setdefault(current, (kind, []))
            if not plain:
                continue
        elif current is None or not point:
            job = _job(plain) if not (current and parts[current][0] == 'facts') else None
            if job:
                current = 'Experience'
                parts.setdefault(current, ('jobs', []))
                parts[current][1].append(job)
                continue
            school = re.match(r'(?i)^(?:i\s+(?:went to|studied|finished|completed|have an?)\b.*(?:school|college|university|course|degree|diploma|certificate)|.*\b(?:diploma|degree|certificate)\b.*(?:19|20)\d\d)', plain)
            if school and not (current and parts[current][0] == 'facts'):
                parts.setdefault('Education', ('facts', []))
                parts['Education'][1].append(_facts(plain.rstrip('.')))
                continue
            can = re.match(r'(?i)^i\s+(speak)\s+(.+)$', plain)
            if can:
                parts.setdefault('Languages', ('list', []))
                parts['Languages'][1].extend(_items(can[2].rstrip('.')))
                continue
            can = re.match(r'(?i)^(?:i(?:\s+am|\'m)\s+)?(?:good\s+at\s+(.+)|(good\s+with\s+.+))$|^i can\s+(.+)$', plain)
            if can:
                parts.setdefault('Skills', ('list', []))
                parts['Skills'][1].extend(_items((can[1] or can[2] or can[3]).rstrip('.')))
                continue
        if current is None:
            if plain and not (found or phone):
                person['left'].append(plain)
            continue
        kind, rows = parts[current]
        if kind == 'jobs':
            job = None if point else _job(plain)
            if job:
                rows.append(job)
            elif rows and plain:
                rows[-1][3].append(_sentence(plain))
            elif plain:
                person['left'].append(plain)
        elif kind == 'list':
            rows.extend(_items(plain.rstrip('.')))
        elif kind == 'facts':
            rows.append(_facts(plain.rstrip('.')))
        elif plain:
            rows.append(_sentence(plain))
    if 'Experience' in parts:                             # the newest job stands first, as every reader expects
        year = lambda text: [9999] if text.endswith('present') else [int(y) for y in re.findall(r'(?:19|20)\d\d', text)] or [0]
        parts['Experience'][1].sort(key=lambda job: (max(year(job[2])), max([int(y) for y in re.findall(r'(?:19|20)\d\d', job[2])] or [0])), reverse=True)
    if not person['name']:                                # a first line of two or three capital words is a name
        head = [l.strip() for l in text.split('\n') if l.strip()][:2]
        first = head[0] if head else ''
        if len(head) > 1 and NOT_A_FACT.match(first):
            first = head[1]
        first = re.sub(r"(?i)^(?:(?:hi|hello|hey|please|cv|resume|for|my|a|new)\b[ ,.!:]*)+", '', first).strip(' .')
        if re.fullmatch(r"[A-Z][\w'’-]+(?: [A-Z][\w'’.-]*){1,3}", first) and not _heading(first):
            person['name'] = first
            person['left'] = [l for l in person['left'] if l != first]
    person['contact'] = [contact[k] for k in ('city', 'phone', 'email', 'link') if contact.get(k)]
    person['fields'] = contact
    for name in ORDER:
        if name in parts and parts[name][1]:
            kind, rows = parts[name]
            if kind == 'list':
                rows = list(dict.fromkeys(r[:1].upper() + r[1:] for r in rows))
            person['sections'].append((kind, name, ' '.join(rows) if kind == 'text' else [tuple(r) if kind in ('jobs', 'facts') else r for r in rows]))
    person['targets'] = [t for t in person['targets'] if t['role']]
    if not person['headline']:                            # his own newest job title, else the job he wants is NOT claimed
        jobs = next((c for k, _n, c in person['sections'] if k == 'jobs'), [])
        person['headline'] = jobs[0][0] if jobs and jobs[0][1] else ''
    return person


def ask(person):
    """What is missing, as questions to the client: the most important first, at most five."""
    out = []
    have = {name: content for _k, name, content in person['sections']}
    if not person['name']:
        out.append('What is your full name, the way it should stand on the page?')
    if not (person['fields'].get('email') or person['fields'].get('phone')):
        out.append('Which phone number and email address should stand at the top?')
    jobs = have.get('Experience') or []
    if not jobs:
        out.append('Where did you work so far? Please send job, company, and from year to year. School projects and helping out count too.')
    empty = [j for j in jobs if not j[3]]
    if empty:
        out.append(f'What did you do as {empty[0][0]}{" at " + empty[0][1] if empty[0][1] else ""}? Two or three things are enough, with a number if you know one.')
    if not have.get('Education'):
        out.append('Which school, course or certificate should be on the page, and which year?')
    if not have.get('Skills'):
        out.append('Which skills or programs do you use well?')
    if not person['targets']:
        out.append('Which job do you want to apply for, and at which company?')
    return out[:5]


def lines(person):
    """Every printed line that states something."""
    out = [person['name'], person['headline'], *person['contact']]
    for kind, _name, content in person['sections']:
        if kind == 'text':
            out.append(content)
        elif kind == 'jobs':
            for role, firm, dates, points in content:
                out += [role, firm, dates, *points]
        elif kind == 'facts':
            out += [part for row in content for part in row]
        else:
            out += content
    for target in person['targets']:
        out += [target['role'], target['firm']]
    return [line for line in out if line]


def foreign_words(person, source):
    """Words of the resume that the client never wrote."""
    words = lambda text: re.findall(r'[^\W_]+', str(text).lower())
    known = set(words(source)) | ({'present'} if re.search(rf'(?i)\b(?:{NOW}|since)\b', source) else set())
    return sorted({w for line in lines(person) for w in words(line)} - known)


def letter(person, target):
    """[paragraph or ('point', text)]: his facts, joined by GLUE."""
    jobs = next((c for k, _n, c in person['sections'] if k == 'jobs'), [])
    skills = next((c for _k, n, c in person['sections'] if n == 'Skills'), [])
    schools = next((c for _k, n, c in person['sections'] if n == 'Education'), [])
    out = [GLUE['apply'].format(role=target['role'], firm=f" at {target['firm']}" if target['firm'] else '')]
    if jobs:
        role, firm, dates, points = jobs[0]
        if firm:
            out[0] += ' ' + GLUE['now' if dates.endswith('present') else 'last'].format(role=role[0].lower() + role[1:] if not role[:2].isupper() else role, firm=firm)
        if points:
            out.append(GLUE['did'])
            out += [('point', p) for p in points[:3]]
    if skills:
        out.append(GLUE['know'].format(skills=', '.join(skills[:5])))
    elif schools:
        out.append(GLUE['school'].format(facts=', '.join(s[0] for s in schools[:2])))
    out.append(GLUE['close'] + ' ' + GLUE['thanks'])
    return out


# ---- files ------------------------------------------------------------------------------------------------
LAYOUTS = ('classic', 'modern')


def resume_docx(path, person, paper, layout):
    doc = Doc(paper, LOOKS[layout], f"Resume {person['name']}")
    doc.para(person['name'], 'Title')
    if person['headline']:
        doc.para(person['headline'], 'Subtitle')
    if person['contact']:
        doc.para(' | '.join(person['contact']), 'Contact')
    for kind, heading, content in person['sections']:
        doc.heading(heading)
        if kind == 'text':
            doc.para(content)
        elif kind == 'list':
            doc.para(' | '.join(content))
        elif kind == 'bullets':
            for item in content:
                doc.bullet(item)
        elif kind == 'facts':
            for left, right, _note in content:
                doc.split(left, right, bold=True)
        else:
            for role, firm, dates, points in content:
                doc.split(f'**{role}**' + (f', {firm}' if firm else ''), dates)
                for item in points:
                    doc.bullet(item)
    doc.save(path)


def letter_docx(path, person, target, paper, date):
    doc = Doc(paper, dict(LOOKS['modern'], title=40), f"Letter {person['name']}")
    doc.para(person['name'], 'Title')
    if person['contact']:
        doc.para(' | '.join(person['contact']), 'Contact')
    if date:
        doc.para(date)
    if target['firm']:
        doc.para(target['firm'])
    doc.para(f"Application: {target['role']}", bold=True)
    doc.para('Dear hiring team,')
    for part in letter(person, target):
        doc.bullet(part[1]) if isinstance(part, tuple) else doc.para(part)
    doc.para('Sincerely,', keep_next=True)
    doc.para(person['name'])
    doc.save(path)


class _Page:
    """A plain flowing page for the PDF copies: same order and same words as the Word file."""
    def __init__(self, size, layout, title):
        self.pdf = pdf_design.Pdf(size, None, None)
        self.pdf.auto_notes = False
        self.pdf.footer_from = 99                    # an application carries no footer of ours
        self.layout, self.title = layout, title
        self.accent = '#' + LOOKS[layout]['accent']
        self.left, self.right = 54, self.pdf.w - 54
        self.new()

    def new(self):
        self.pdf.new_page()
        self.y = self.pdf.h - 54

    def need(self, height):
        if self.y - height < 50:
            self.new()

    def write(self, text, size=10.5, bold=False, indent=0, color='#1F2933', center=False, right='', lead='', keep=0):
        room = self.right - self.left - indent - (pdf_design.text_width(right, size) + 18 if right else 0)
        rows = pdf_design.wrap_text(text, size, room, bold or bool(lead))
        self.need(len(rows) * size * 1.4 + keep)
        for n, row in enumerate(rows):
            self.y -= size * 1.4
            x = self.left + indent
            if center:
                self.pdf.text_center(self.pdf.w / 2, self.y, row, size, bold, color)
            elif lead and not n and row.startswith(lead):
                self.pdf.text(x, self.y, lead, size, True, color)
                self.pdf.text(x + pdf_design.text_width(lead, size, True), self.y, row[len(lead):], size, False, color)
            else:
                self.pdf.text(x, self.y, row, size, bold, color)
            if right and not n:
                self.pdf.text_right(self.right, self.y, right, size, False, '#52606D')

    def heading(self, text):
        self.need(60)
        self.y -= 12
        self.write(text.upper() if LOOKS[self.layout]['caps'] else text, 12, True, color=self.accent)
        self.pdf.line(self.left, self.y - 4, self.right, self.y - 4, color=self.accent, width=.8)
        self.y -= 5

    def point(self, text):
        size = 10.5
        self.need(size * 1.4 * len(pdf_design.wrap_text(text, size, self.right - self.left - 14)))
        self.pdf.circle(self.left + 4, self.y - size * 1.4 + 3.4, 1.4, fill=self.accent)
        self.write(text, size, indent=14)

    def head(self, person, headline=True):
        center = self.layout == 'classic'
        self.write(person['name'], 24 if center else 27, True, color=self.accent, center=center)
        if headline and person['headline']:
            self.y -= 2
            self.write(person['headline'], 12, color=self.accent, center=center)
        if person['contact']:
            self.y -= 2
            self.write(' | '.join(person['contact']), 9.5, color='#52606D', center=center)

    def save(self, path):
        self.pdf.save(path, self.title, meta={'Title': self.title, 'Author': '', 'Creator': ''})
        order_files.neutral(path)
        return len(self.pdf.pages)


def resume_pdf(path, person, paper, layout):
    page = _Page(paper, layout, f"Resume {person['name']}")
    page.head(person)
    for kind, heading, content in person['sections']:
        page.heading(heading)
        if kind == 'text':
            page.write(content)
        elif kind == 'list':
            page.write(' | '.join(content))
        elif kind == 'bullets':
            for item in content:
                page.point(item)
        elif kind == 'facts':
            for left, right, _note in content:
                page.write(left, bold=True, right=right)
        else:
            for role, firm, dates, points in content:
                page.write(role + (f', {firm}' if firm else ''), right=dates, lead=role, keep=20 if points else 0)
                for item in points:
                    page.point(item)
                page.y -= 5
    return page.save(path)


def letter_pdf(path, person, target, paper, date):
    page = _Page(paper, 'modern', f"Letter {person['name']}")
    page.head(person, headline=False)
    page.y -= 20
    for line in (date, target['firm']):
        if line:
            page.write(line)
            page.y -= 8
    page.write(f"Application: {target['role']}", 11.5, True)
    page.y -= 10
    page.write('Dear hiring team,')
    for part in letter(person, target):
        page.y -= 4 if isinstance(part, tuple) else 9
        page.point(part[1]) if isinstance(part, tuple) else page.write(part)
    page.y -= 16
    page.write('Sincerely,')
    page.y -= 6
    page.write(person['name'], bold=True)
    return page.save(path)


def build(folder, person, paper='Letter', date='', letters=1):
    """Resume in two layouts, and one letter for each job. Returns (files, {'pages': n, 'pdf': made?})."""
    base = order_files.slug(person['name'], 'resume')
    files, pages = [], 1
    pdf = all(order_files.fits_pdf(line) for line in lines(person))
    for layout in LAYOUTS:
        name = f'{base}-resume-{layout}'
        resume_docx(os.path.join(folder, name + '.docx'), person, paper, layout)
        files.append(name + '.docx')
        if pdf:
            pages = max(pages, resume_pdf(os.path.join(folder, name + '.pdf'), person, paper, layout))
            files.append(name + '.pdf')
    for number, target in enumerate(person['targets'][:letters], 1):
        name = f"{base}-letter" + (f'-{number}' if min(letters, len(person['targets'])) > 1 else '')
        letter_docx(os.path.join(folder, name + '.docx'), person, target, paper, date)
        files.append(name + '.docx')
        if pdf:
            letter_pdf(os.path.join(folder, name + '.pdf'), person, target, paper, date)
            files.append(name + '.pdf')
    for name in files:
        order_files.neutral(os.path.join(folder, name))
    return files, {'pages': pages, 'pdf': pdf}
