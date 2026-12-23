"""Specific buyer titles and non-medical planning copy for newly written drafts."""
import re
from draft_uniqueness import field, tokens

RULES = '''TITLE: name the buyer, their concrete job and the file format in PRODUCT NAME and LISTING TITLE.
Example: Freelance Invoice & Late-Payment Tracker – Google Sheets.
Never use template filler such as Organizing Daily Records or Work Spreadsheet.
Do not append for Remote Creators to unrelated products.
Health-adjacent planning is allowed; never promise to diagnose, treat, cure or relieve a condition.'''
FILLER = re.compile(r'(?i)organizing daily records|\bwork spreadsheet\b')
FORMAT = re.compile(r'(?i)\b(?:PDF|printable|Google Sheets|Excel|XLSX|DOCX|CSV|Markdown|Notion|spreadsheet|sheet|workbook|template|planner|tracker|checklist|pack|kit|journal)\b')
JOB = re.compile(r'(?i)\b(?:invoice|payment|budget|debt|sinking|fund|ledger|fee|bill|saving|meal|lesson|chore|reward|habit|task|focus|weekly|daily|resume|job|application|client|project|schedule|reading|study|revision|inventory|order|expense|workout|fitness|baby|feeding|sleep|wedding|travel|trip|content|social|business|pet|garden|cleaning|routine|event|meeting|assignment|goal|screen|wall|art|gratitude|reflection|time|workload|portfolio|course|onboarding|freelance|freelancer|subscription|renewal|caption|post'
    # S1-A-2: concrete jobs buyers search for that the list did not know; good Drafts failed on them. Filler still fails.
    r'|booking|appointment|session|pitch|mileage|repair|renovation|maintenance|declutter|homework|chapter|moving|deposit'
    r'|class prep|release|spending|cost|car|vehicle|household|home|calendar|semester|activity|shift|gift|birthday|timesheet|hours|stock|revenue|receipt|quote|launch|packing|attendance|vaccination|warranty)\w*\b')
BUYER = re.compile(r'(?i)\b(?:adult|family|families|parent|teacher|student|freelanc\w*|creator|child|children|kid|couple|seller|shop|business|worker|employee|team|manager|artist|designer|writer|reader|traveler|carer|caregiver|owner|nurse|tutor|coach|jobseeker|seeker|applicant|bride|groom|beginner|homeowner|renter|senior|photographer|consultant|accountant|developer|musician|graduate|founder)s?\b')
MEDICAL = re.compile(r'(?i)\b(?:diagnos\w*|treat(?:ment|s|ing)?|cur(?:e|es|ing)|heal(?:s|ing)?|reliev(?:e|es|ing)|reduc(?:e|es|ing)|prevent(?:s|ing)?|therap(?:y|eutic))\b[^.\n]{0,65}\b(?:stress|anxiety|ADHD|depression|trauma|symptoms|disorder)\b|\b(?:stress|anxiety|ADHD|depression|trauma)\b[^.\n]{0,45}\b(?:treatment|cure|therapy|relief|proven)\b')


def health_reasons(text):
    # A disclaimer cannot cancel a positive claim elsewhere in the copy.
    lines = re.sub(r'(?i)\b(?:not|never) (?:a |for )?(?:medical |clinical )?(?:treatment|therapy|diagnosis)\b', '', text or '')
    return ['medical claim: use non-medical planning language'] if MEDICAL.search(lines) else []


def _buyer_words(text):
    buyer_phrase=re.split(r'(?i)\b(?:who|whose|with|looking|needing|organizing|planning|tracking|recording|managing|chasing|following|sharing|keeping|learning|building|updating|using)\b',field(text,('BUYER',)),maxsplit=1)[0]
    return tokens(buyer_phrase)-{'the','and','for','to','a','people','anyone','users'}


DOUBLED, CONDITION = 'doubled word in title', 'health condition word in title'


def shop_words(text):
    """S1-A-2: title words the shop's own gates refuse later (a marketplace name, a money word) are said another way in
    the Draft, so a finished pack is not parked at the kit step. Only the two title lines change."""
    def fix(match):
        line = re.sub(r'(?i)\bEtsy (?=sellers?|shops?)', 'Online ', match.group(0))
        return re.sub(r'(?i)\bcosts?\b(?! of\b)', 'Spending', line)
    return re.sub(r'(?im)^\s*(?:PRODUCT NAME|LISTING TITLE)\s*:.*$', fix, str(text or ''))


def title_reasons(title, text=''):
    """The BIG-14 title rules for one title: buyer + concrete job + format, no template filler."""
    if not title:
        return ['missing specific buyer title']
    import title_safety
    reasons=[]
    if title_safety.doubled_words(title):reasons.append(DOUBLED)          # R1-F-1
    if title_safety.condition_words(title):reasons.append(CONDITION)
    if FILLER.search(title):reasons.append('template filler in title')
    if re.search(r'(?i)for remote creators',title) and not re.search(r'(?i)content|social|video|editorial|publishing',title):
        reasons.append('unrelated remote-creators suffix')
    # CNB-1: a job word from the BUYER line ('students on a small monthly budget') is not the buyer.
    buyer_hit = {t for t in tokens(title) & _buyer_words(text) if not JOB.fullmatch(t) and not FORMAT.fullmatch(t)}
    if not BUYER.search(title) and not buyer_hit:reasons.append('title must name the buyer')
    if not JOB.search(title):reasons.append('title must name a concrete job')
    if not FORMAT.search(title):reasons.append('title must name the format')
    return reasons


def validate(text):
    reasons = health_reasons(text)
    titles = [field(text, ('PRODUCT NAME',)), field(text, ('LISTING TITLE',))]
    for title in dict.fromkeys(titles):
        reasons += title_reasons(title, text)
    return list(dict.fromkeys(reasons))


# ---- CNB-1: rewrite a template title before the council, or drop the Draft ----------------------------
TITLE_REASONS = {DOUBLED, CONDITION, 'missing specific buyer title', 'template filler in title', 'unrelated remote-creators suffix',
                 'title must name the buyer', 'title must name a concrete job', 'title must name the format'}
_FORMAT_WORDS = (('xlsx', 'Spreadsheet'), ('excel', 'Spreadsheet'), ('google sheets', 'Spreadsheet'), ('csv', 'Spreadsheet'),
                 ('docx', 'Word Template'), ('word', 'Word Template'), ('notion', 'Workspace Template'),
                 ('markdown', 'Workspace Template'), ('pdf', 'Printable PDF'))
_WEAK_JOBS = {'daily', 'weekly', 'time', 'task', 'tasks', 'business', 'freelance', 'freelancer', 'freelancers'}


def _title_case(word):
    return word[:1].upper() + word[1:].lower()


def compose_title(text, title=''):
    """Buyer + one or two concrete jobs + format from the Draft's own fields; None when they are missing."""
    base = re.sub(r'(?i)organizing daily records', ' ', str(title or ''))
    base = re.sub(r'(?i)\bwork (spreadsheet)\b', r'\1', base)     # keep the format word, drop the filler
    base = re.sub(r'(?i)for remote creators', ' ', base)
    buyer_match = BUYER.search(base) or BUYER.search(field(text, ('BUYER',)))
    if not buyer_match:
        return None
    buyer = _title_case(buyer_match.group(0))
    if not buyer.endswith('s'):
        buyer += 's'
    pool = ' '.join([base, field(text, ("WHAT'S INSIDE", 'WHATS INSIDE')), field(text, ('BUYER',))])
    jobs = []
    for match in JOB.finditer(pool):
        word = match.group(0).lower()
        if word in _WEAK_JOBS or BUYER.fullmatch(word) or any(word[:5] == j.lower()[:5] for j in jobs):
            continue
        jobs.append(_title_case(word))
        if len(jobs) == 2:
            break
    if not jobs:
        return None
    fmt = next((m.group(0) for m in FORMAT.finditer(base) if m.group(0).lower() not in ('pack', 'kit')), '')
    if not fmt:
        declared = (field(text, ('FILE FORMAT', 'FORMAT')) + ' ' + base).lower()
        fmt = next((word for key, word in _FORMAT_WORDS if key in declared), '')
    if not fmt:
        return None
    candidate = f"{buyer} {' & '.join(jobs)} {_title_case(fmt) if fmt.islower() else fmt}"
    candidate = re.sub(r'\s+', ' ', candidate).strip()
    return None if title_reasons(candidate, text) else candidate


TEMPLATE_REASONS = {'template filler in title', 'unrelated remote-creators suffix'}


def fix_titles(text, strict=True):
    """(text, changed, problems): template titles rewritten to buyer + job + format; problems -> drop the Draft.

    strict: every BIG-14 title rule triggers a rewrite (Drafts on their way to the council). Not strict: only
    the template signature (filler words, unrelated suffix) does (the approved build queue)."""
    out, changed, problems = str(text or ''), False, []
    trigger = TITLE_REASONS if strict else TEMPLATE_REASONS
    for label in ('PRODUCT NAME', 'LISTING TITLE'):
        title = field(out, (label,))
        if (not title and not strict) or not (set(title_reasons(title, out)) & trigger):
            continue
        import title_safety
        neutral = title_safety.drop_doubled(title_safety.neutral_condition(title)).strip()
        # R1-F-1: only the unsafe word is taken out when the rest of the owner-facing title is already fine.
        new = neutral if neutral != title and not title_reasons(neutral, out) else compose_title(out, title)
        if not new:
            problems.append(f'{label.lower()}: ' + '; '.join(title_reasons(title, out)))
            continue
        out = re.sub(r'(?im)^(\s*(?:\*\*)?' + label + r'\s*:\s*).+$', lambda m: m.group(1) + new, out, count=1)
        changed = True
    return out, changed, problems
