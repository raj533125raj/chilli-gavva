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
JOB = re.compile(r'(?i)\b(?:invoice|payment|budget|debt|sinking|fund|ledger|fee|bill|saving|meal|lesson|chore|reward|habit|task|focus|weekly|daily|resume|job|application|client|project|schedule|reading|study|revision|inventory|order|expense|workout|fitness|baby|feeding|sleep|wedding|travel|trip|content|social|business|pet|garden|cleaning|routine|event|meeting|assignment|goal|screen|wall|art|gratitude|reflection|time|workload|portfolio|course|onboarding|freelance|freelancer)\w*\b')
BUYER = re.compile(r'(?i)\b(?:adult|family|families|parent|teacher|student|freelanc\w*|creator|child|children|kid|couple|seller|shop|business|worker|employee|team|manager|artist|designer|writer|reader|traveler|carer|caregiver|owner|nurse|tutor|coach|jobseeker|applicant|bride|groom|beginner)s?\b')
MEDICAL = re.compile(r'(?i)\b(?:diagnos\w*|treat(?:ment|s|ing)?|cur(?:e|es|ing)|heal(?:s|ing)?|reliev(?:e|es|ing)|reduc(?:e|es|ing)|prevent(?:s|ing)?|therap(?:y|eutic))\b[^.\n]{0,65}\b(?:stress|anxiety|ADHD|depression|trauma|symptoms|disorder)\b|\b(?:stress|anxiety|ADHD|depression|trauma)\b[^.\n]{0,45}\b(?:treatment|cure|therapy|relief|proven)\b')


def health_reasons(text):
    # A disclaimer cannot cancel a positive claim elsewhere in the copy.
    lines = re.sub(r'(?i)\b(?:not|never) (?:a |for )?(?:medical |clinical )?(?:treatment|therapy|diagnosis)\b', '', text or '')
    return ['medical claim: use non-medical planning language'] if MEDICAL.search(lines) else []


def validate(text):
    reasons = health_reasons(text)
    titles = [field(text, ('PRODUCT NAME',)), field(text, ('LISTING TITLE',))]
    buyer_phrase=re.split(r'(?i)\b(?:who|whose|with|looking|needing|organizing|planning|tracking|recording|managing|chasing|following|sharing|keeping|learning|building|updating|using)\b',field(text,('BUYER',)),maxsplit=1)[0]
    buyer=tokens(buyer_phrase)-{'the','and','for','to','a','people','anyone','users'}
    for title in dict.fromkeys(titles):
        if not title:
            reasons.append('missing specific buyer title');continue
        if FILLER.search(title):reasons.append('template filler in title')
        if re.search(r'(?i)for remote creators',title) and not re.search(r'(?i)content|social|video|editorial|publishing',title):
            reasons.append('unrelated remote-creators suffix')
        if not BUYER.search(title) and not (tokens(title) & buyer):reasons.append('title must name the buyer')
        if not JOB.search(title):reasons.append('title must name a concrete job')
        if not FORMAT.search(title):reasons.append('title must name the format')
    return list(dict.fromkeys(reasons))
