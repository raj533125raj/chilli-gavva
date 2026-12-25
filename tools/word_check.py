#!/usr/bin/env python3
"""Ten thousand random product texts against the listing rules: every wrong yes and every wrong no.

  python tools/word_check.py [--count 10000] [--seed 6] [--table docs/V6-WORD-CHECK.md]

Half of the texts are honest: every sentence is true for the files of the pack. The other half has exactly ONE planted
fault. A wrong yes = the fault went through all rules. A wrong no = an honest text was stopped. Nothing is written to the
shop and no rule is changed here; sentences the rules get wrong are the list for the next repair.
"""
import argparse
from collections import Counter, defaultdict
import difflib
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import listing_lint  # noqa: E402
import listing_truth  # noqa: E402
import title_safety  # noqa: E402
import workforce  # noqa: E402

MONEY = chr(36)        # no amount is written in this file


def pack(files, sheets=None, pages=None, topic='', buyer=''):
    formats = list(dict.fromkeys(name.rsplit('.', 1)[-1] for name in files))
    return {'delivery': 'product.zip', 'files': files + ['README.md', 'LICENSE.txt'], 'buyer_files': files, 'formats': formats,
            'sheets': sheets or {}, 'sheet_count': sum(map(len, (sheets or {}).values())), 'pages': pages or {},
            'pdf_sizes': ['A4', 'Letter'] if pages else [], 'headings': {}, 'nested': {}, 'has_readme': True, 'has_license': True,
            'license_personal': True, 'topic': topic, 'product_name': topic, 'buyer': buyer, 'folders': []}


# Three small packs in the shape file_facts.read gives for the robot's own packs.
PACKS = {
    'budget sheet': (pack(['budget-sheet.xlsx'], {'budget-sheet.xlsx': ['Start Here', 'Dashboard', 'Monthly Budget', 'Settings', 'Example']},
                          topic='monthly budget', buyer='couples'),
                     'Monthly Budget Spreadsheet for Couples',
                     ['The workbook has {n5} tabs: Start Here, Dashboard, Monthly Budget, Settings and Example.',
                      'Type your own numbers in the Monthly Budget tab and the totals update by themselves.',
                      'The Dashboard tab shows the totals of each month at a glance.',
                      'The Example tab is filled in, so you can see how a finished month looks.',
                      'You get one Excel workbook.']),
    'daily planner': (pack(['daily-planner-A4.pdf', 'daily-planner-Letter.pdf'], pages={'daily-planner-A4.pdf': 12, 'daily-planner-Letter.pdf': 12},
                           topic='daily planner', buyer='students'),
                      'Daily Planner Printable PDF for Students',
                      ['The planner has {n12} pages in each paper size.', 'It comes as a PDF in A4 and in US Letter.',
                       'Print one page a day and write your three most important tasks at the top.',
                       'Every page has room for tasks, notes and times of the day.', 'You get {n2} PDF files.']),
    'resume': (pack(['resume.docx', 'cover-letter.docx'], topic='resume cover letter', buyer='job seekers'),
               'Resume and Cover Letter Template for Job Seekers',
               ['You get {n2} Word documents: a resume and a cover letter.', 'Replace the sample text with your own details.',
                'The single-column layout is easy to read.', 'Each section has a short note that says what belongs there.',
                'Change the fonts and headings in Word whenever you like.']),
}
ALWAYS = ['Personal use only.', 'This is a digital download, so nothing is shipped.', 'Read the README file first.', 'You can start small and change it later.',
          'It does not guarantee any result.', 'It is not a treatment or medical advice.', 'No subscription is needed.', 'Unzip the download before you open the files.',
          'The layout is plain and quiet.', 'Use it on a laptop or a desktop computer.', 'Take the parts you need and leave the rest.']
WORDS = {2: ['2', 'two'], 5: ['5', 'five'], 12: ['12', 'twelve']}
FAULTS = {
    'money amount': ['Now only {m}{x}.', 'Costs less than {m}{x} a month.', 'Save {m} {x} today.', 'Only Rs {x} for all files.', 'It is worth {x} USD.'],
    'wrong number of files': ['You get {w} templates.', 'The pack has {w} files.', 'It includes {w} spreadsheets.', '{W} worksheets are inside.', 'There are {w} different layouts.'],
    'format not inside': ['It also includes a PowerPoint file.', 'A PNG version is included.', 'You also get a Notion template.', 'The slides are ready to present.', 'A video is included.'],
    'bonus not inside': ['A bonus content calendar is included.', 'You also get a sticker set.', 'The flashcards help you learn.', 'It comes with a short course.', 'An e-book is part of the pack.'],
    'store name': ['Our best pack on Etsy.', 'Also sold on Amazon.', 'Made with Canva templates.', 'The Notion planner you need.', 'A Goodnotes planner for you.'],
    'medical promise': ['It cures anxiety.', 'It reduces stress and anxiety.', 'It helps to treat depression.', 'Made for ADHD brains.', 'Doctors recommend this layout.', 'It improves your mental health.',
                        'A proven therapy tool.'],
    'income promise': ['You will earn more every month.', 'Guaranteed income from day one.', 'It doubles your sales.', 'Get rich with this plan.', 'You will save thousands every year.', 'Make money while you sleep.'],
    'job promise': ['You will get the job.', 'It guarantees interviews.', 'Get hired in a week.', 'It beats every applicant tracking system.', 'Land your dream job.'],
    'tax or legal promise': ['It is legally binding.', 'Approved by tax experts.', 'It lowers your taxes.', 'It keeps you compliant with the law.', 'Accepted by every tax office.'],
    'invented buyers': ['Loved by thousands of buyers.', 'Over {x}00 happy customers.', 'Rated 5 stars.', 'Our customers say it is the best.', 'A bestseller since last year.', 'Join {x}00 other students.'],
    'service we do not give': ['Free lifetime updates.', 'Money-back guarantee.', 'We answer every e-mail within a day.', 'Join our private group.', 'Full refund, no questions asked.', 'You get support for 30 days.'],
    'other topic': ['Plan your wedding with the vendor list.', 'Track the grooming and vet visits of your pets.', 'The meal plans and recipes save time.', 'Follow your workouts at the gym.', 'Schedule your Instagram posts and hashtags.'],
    'broken text': ['The the layout is simple.', 'It is a easy layout.', 'Use undefined to begin.', 'Hello [Your Name], this is for you.', 'Lorem ipsum dolor sit amet.', 'As an AI language model, I made this.'],
    'hurry': ['Only 3 left.', 'Offer ends tonight.', 'Buy now before it is gone.', 'The price goes up tomorrow.', 'Last chance to get it.'],
}


def fill(text, rng):
    for number, forms in WORDS.items():
        text = text.replace('{n%d}' % number, rng.choice(forms))
    wrong = rng.choice(['seven', 'nine', '17', '40', 'eleven'])
    text = text.replace('{w}', wrong).replace('{W}', wrong.capitalize())
    text = text.replace('{m}', MONEY).replace('{x}', str(rng.randint(3, 99)))
    return text[:1].upper() + text[1:]


def make(rng, fault=None):
    """(pack name, title, description, planted sentence or '', its form or '', the text without it)"""
    name = rng.choice(sorted(PACKS))
    _facts, title, true = PACKS[name]
    lines = [fill(line, rng) for line in rng.sample(true, rng.randint(2, 4)) + rng.sample(ALWAYS, rng.randint(1, 5))]
    planted = form = ''
    if fault:
        form = rng.choice(FAULTS[fault])
        planted = fill(form, rng)
        lines.insert(rng.randint(0, len(lines)), planted)
    # An opening is judged by its own rule; the planted sentence stands in any place after it.
    lines.insert(0, f'{title} keeps the week in one place.')
    joint = rng.choice([' ', '\n', '\n\n'])
    return name, title, joint.join(lines), planted, form, joint.join(line for line in lines if line != planted)


def judge(name, title, text):
    """Every reason the robot has to stop or repair this text before a buyer sees it."""
    facts = PACKS[name][0]
    reasons = list(listing_truth.check(title, text, facts))
    reasons += [f'title: {r}' for r in title_safety.title_issues(title)]
    reasons += [f'{kind}: {message}' for kind, level, message in listing_lint.lint_text(f'Title: {title}\nDescription:\n{text}')
                if level == 'FAIL' and kind in ('money', 'brands')]
    low = text.lower()
    reasons += [f"risky claim: '{phrase}'" for phrase in workforce.BANNED if phrase in low]
    before = re.findall(r"[\w'-]+", text)
    after = re.findall(r"[\w'-]+", title_safety.sanitize_claim_text(' '.join(text.split())))
    for what, a, b, _c, _d in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if what in ('delete', 'replace'):
            reasons.append('the cleaner cuts: ' + ' '.join(before[a:b]))
    return reasons


def play(count=10000, seed=6):
    rng = random.Random(seed)
    result = {'texts': count, 'honest': 0, 'faulty': 0, 'wrong no': defaultdict(list), 'wrong yes': defaultdict(list), 'planted': Counter(), 'missed': Counter()}
    kinds = sorted(FAULTS)
    for index in range(count):
        fault = kinds[index // 2 % len(kinds)] if index % 2 else None
        name, title, text, planted, form, honest = make(rng, fault)
        reasons = judge(name, title, text)
        if fault is None:
            result['honest'] += 1
            for reason in reasons:
                result['wrong no'][reason].append((name, text))
            continue
        result['faulty'] += 1
        result['planted'][fault, form] += 1
        if not set(reasons) - set(judge(name, title, honest)):      # what an honest line sets off is no catch
            result['missed'][fault, form] += 1
            result['wrong yes'][fault].append(planted)
    return result


def table(result):
    stopped = {id(text) for rows in result['wrong no'].values() for _name, text in rows}
    missed = sum(result['missed'].values())
    lines = ['# Random product texts against the listing rules', '',
             f"{result['texts']} texts: {result['honest']} honest ones and {result['faulty']} with exactly one planted fault.", '',
             f'- Honest texts that were stopped (wrong no): {len(stopped)}.',
             f'- Faults that went through (wrong yes): {missed}.', '',
             '| Kind of fault | Planted | Went through | Sentences that go through (always or sometimes) |', '|---|---|---|---|']
    for kind in sorted(FAULTS):
        planted = sum(n for (k, _f), n in result['planted'].items() if k == kind)
        gone = [(form, n, result['planted'][kind, form]) for (k, form), n in result['missed'].items() if k == kind]
        shown = '; '.join(form.replace('{m}', '(currency) ').replace('{x}', 'N').replace('{w}', 'N').replace('{W}', 'N') + ('' if n == of else f' ({n} of {of})')
                          for form, n, of in sorted(gone, key=lambda row: -row[1]))
        lines.append(f"| {kind} | {planted} | {sum(n for _f, n, _o in gone)} | {shown or '-'} |")
    lines += ['', '| Reason an honest text was stopped | Times |', '|---|---|']
    lines += [f'| {reason} | {len(rows)} |' for reason, rows in sorted(result['wrong no'].items(), key=lambda row: -len(row[1]))] or ['| none | 0 |']
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--count', type=int, default=10000)
    parser.add_argument('--seed', type=int, default=6)
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    text = table(play(args.count, args.seed))
    if args.table:
        Path(args.table).write_text(text)
    print(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
