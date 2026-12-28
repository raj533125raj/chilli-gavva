"""Buyer and job from explicit topic evidence, with conservative unknown fallback."""
import re

RULES = (
    (r'(?m)^(?=.*\b(?:musicians?|guitar|instruments?|recording studio|band)\b)(?=.*\b(?:gear|budget)\b)', 'Musicians', 'independent musicians',
     'Gear Budget Spreadsheet'),
    (r'\b(?:mrr|recurring revenue)\b', 'SaaS Founders', 'SaaS founders',
     'Monthly Revenue Tracker Spreadsheet'),
    (r'\b(?:college students?|college student|university students?)\b', 'College Students', 'college students',
     'Study Records Spreadsheet'),
    (r'\b(?:freelancers?|freelance)\b.*\bsmall online\b',
     'Freelancers', 'independent freelancers', 'Income And Expense Tracker Spreadsheet'),
)


def match(text):
    for pattern, title_buyer, buyer, job in RULES:
        if re.search(pattern, str(text), re.I):
            if title_buyer == 'College Students' and re.search(r'\bbudget\b', str(text), re.I):
                job = 'Monthly Budget Spreadsheet'
            return {'title_buyer': title_buyer, 'buyer': buyer, 'job': job}
    return None


def tidy(text):
    text = re.sub(r'(?i)\bsmall online\b|\bdaily\s+(?=college student|revenue tracker)', '', str(text))
    text = re.sub(r'(?i)\b(\w+)(?:\s+\1\b)+', r'\1', text)
    return re.sub(r'\s+', ' ', text).strip(' -;')


def idea(text):
    """Correct only known mismatches; keep unknown jobs and approved details."""
    found = match(text)
    if not found:
        return tidy(text)
    # Original details remain as evidence, not a replacement buyer/title.
    detail = tidy(text)
    return f"{found['title_buyer']} {found['job']}; buyer: {found['buyer']}; job: {found['job']}; topic: {detail}"
