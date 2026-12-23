"""U2-A-1: the three services we offer, as text the owner pastes into a gig page.

One dict per service. problems() checks every limit; write(folder) makes one page per service with a copy box for each
field (docs/u2-gigs/). Prices are never in here: the owner types them on the site himself.
"""
import html
import re
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / 'docs' / 'u2-gigs'
# The first two limits come from the job sheet; the others are our own, on the safe side.
LIMITS = {'title': 80, 'description': 1200, 'package': 100, 'tag': 20, 'question': 300, 'answer': 300}
PACKAGES = ('Basic', 'Standard', 'Premium')
TOOLS_LINE = ('About our tools: I build files with my own software, which was made with AI help, and I check every file against your list '
              'before you get it. If you want work without any AI, tell me first.')

GIGS = [
    {
        'slug': 'custom-spreadsheet', 'service': 'sheet', 'name': 'Custom spreadsheet',
        'title': 'I will build a custom Excel or Google Sheets tracker with a dashboard',
        'description': (
            'You tell me what you want to keep track of. I build one spreadsheet that does exactly that.\n\n'
            'Good for: a budget, a small shop with orders and stock, clients and invoices, rent, projects, lessons, events.\n\n'
            'What you get:\n'
            '- Tabs and columns with YOUR words\n'
            '- Totals that add up by themselves\n'
            '- Menus, so you choose instead of typing\n'
            '- Late dates and low stock turn red\n'
            '- A dashboard with your key numbers and charts\n'
            '- A short guide with pictures\n\n'
            'How it works: you answer five questions, I send you a numbered list of what I will build, you say yes, I build it. '
            'With the file you get the same list again, with the place of every point.\n\n'
            'The file works in Excel and in Google Sheets. No macros and no password.\n\n'
            'What I do not do: links to a bank, apps, and advice about tax, law or investing.\n\n' + TOOLS_LINE),
        'packages': [
            ('Up to 2 tabs with totals and menus. Your words, your columns.', {'tabs': 2, 'columns in each tab': 8, 'charts': 1, 'rounds of changes': 1, 'days': 2}),
            ('Up to 4 linked tabs, warnings and a dashboard with charts.', {'tabs': 4, 'columns in each tab': 12, 'charts': 2, 'rounds of changes': 2, 'days': 3}),
            ('Up to 8 linked tabs, dashboard, and the start from your own list.', {'tabs': 8, 'columns in each tab': 15, 'charts': 2, 'rounds of changes': 3, 'days': 5})],
        'tags': ['custom spreadsheet', 'google sheets', 'excel tracker', 'budget template', 'dashboard'],
        'questions': [
            'What do you want to keep track of? One or two sentences are enough.',
            'Which columns do you need? For example: date, customer, item, price, paid.',
            'Which numbers do you want to see at a glance? For example: income each month, what is still unpaid.',
            'Will you open it in Excel or in Google Sheets?',
            'Do you have a list or an old file? Please remove private data first, then attach it.'],
        'faq': [
            ('Does it work on my phone?', 'Yes, in the Google Sheets app or the Excel app. Typing rows is easy on a phone. The dashboard is nicer on a bigger screen.'),
            ('Can I change it later?', 'Yes. There is no password. A guide inside the file shows which cells you type in and which ones calculate.'),
            ('Do you use macros?', 'No. Only normal formulas, so the file opens without a warning.'),
            ('Can you start from my own file?', 'Yes, with a CSV or XLSX file. Your columns become the start of the new workbook. I delete your file after the work is finished.'),
            ('What if something is missing?', 'You get a numbered list before I start. If a point of that list is missing in the file, I add it, and it does not count as a change.')],
    },
    {
        'slug': 'resume-cover-letter', 'service': 'resume', 'name': 'Resume and cover letter',
        'title': 'I will turn your facts into a clean resume and cover letter in Word and PDF',
        'description': (
            'Send me your facts the way you have them: an old resume, notes, a list. I put them into a clean, easy to read resume and a matching cover letter.\n\n'
            'What you get:\n'
            '- Your resume in 2 layouts, so you can choose\n'
            '- A cover letter for one job\n'
            '- Word files you can change yourself, and PDF files to send\n'
            '- US Letter or A4 paper\n\n'
            'How it works: you send your facts and the job ad. If something is missing, I ask. Then I sort, shorten and set the text.\n\n'
            'My rule: every line comes from what you tell me. I never invent a job, a date, a number or a skill. '
            'That way you can explain every line in the interview.\n\n'
            'The layout is one column with normal headings, without photos, boxes or icons, so that people and software can read it.\n\n'
            'What I do not do: false experience, certificates, and promises about interviews or jobs.\n\n' + TOOLS_LINE),
        'packages': [
            ('Your resume, 1 page, in 2 layouts. Word and PDF.', {'pages': 1, 'cover letters': 0, 'rounds of changes': 1, 'days': 2}),
            ('Your resume, up to 2 pages, in 2 layouts, and 1 cover letter.', {'pages': 2, 'cover letters': 1, 'rounds of changes': 2, 'days': 3}),
            ('Your resume, up to 2 pages, in 2 layouts, and 3 cover letters for 3 jobs.', {'pages': 2, 'cover letters': 3, 'rounds of changes': 3, 'days': 4})],
        'tags': ['resume', 'cover letter', 'resume layout', 'cv design', 'word resume'],
        'questions': [
            'Please send your work history: job, company, place, from year to year, and two or three things you did there.',
            'Which school, courses or certificates should be on the page, with the year?',
            'Which job do you want to apply for? Paste the job ad if you have it.',
            'Which phone number, email and city should stand at the top?',
            'Do you need US Letter or A4 paper?'],
        'faq': [
            ('Do you write things that are not true?', 'No. If a fact is missing, I ask you. I leave out what you cannot confirm.'),
            ('I have little experience. Can you help?', 'Yes. School projects, clubs, helping in a family shop and courses are real experience. Tell me about them.'),
            ('Will this get me the job?', 'Nobody can promise that. You get a clear page with your own facts.'),
            ('Can I change the file myself?', 'Yes. You get a normal Word file with real headings and bullets.'),
            ('What happens to my data?', 'I use it only for your order and delete it after the work is finished.')],
    },
    {
        'slug': 'custom-planner-log-book', 'service': 'planner', 'name': 'Custom printable planner or log book',
        'title': 'I will design a custom printable planner or log book as a print ready PDF',
        'description': (
            'A planner that asks what YOU want to write down. You name the boxes, I set the pages.\n\n'
            'Good for: a day or week planner, a cleaning list, a garden log, a dog walking log, a visitor book, a machine check list, a reading log.\n\n'
            'What you get:\n'
            '- Your title on the cover\n'
            '- Your sections with your words\n'
            '- Weeks that begin on Monday or Sunday\n'
            '- With dates from the day you choose, or without dates\n'
            '- A4 and US Letter, ready to print at home or in a copy shop\n'
            '- A second copy that saves ink\n'
            '- Your own logo on the cover, if you send it\n\n'
            'How it works: you answer five questions, I send a numbered list, you say yes, I make the pages. '
            'With the file you get the page number of every point.\n\n'
            'What I do not do: characters, brand names or pictures that belong to somebody else, and pages with health advice.\n\n' + TOOLS_LINE),
        'packages': [
            ('One page design with your sections, repeated as often as you need.', {'page designs': 1, 'pages up to': 30, 'rounds of changes': 1, 'days': 2}),
            ('Up to 4 page designs, cover, contents page, A4 and US Letter.', {'page designs': 4, 'pages up to': 120, 'rounds of changes': 2, 'days': 3}),
            ('Up to 8 page designs with dates for a full year and your logo.', {'page designs': 8, 'pages up to': 400, 'rounds of changes': 3, 'days': 5})],
        'tags': ['printable planner', 'custom planner', 'log book', 'planner design', 'pdf planner'],
        'questions': [
            'What is the planner or log book for, and who writes in it?',
            'Which boxes or columns should be on a page? For example: date, time, name, notes.',
            'Which title should be on the cover?',
            'With dates (from which day?) or without dates? Does your week begin on Monday or Sunday?',
            'Which paper: A4 or US Letter? How many pages?'],
        'faq': [
            ('Can I print it as often as I like?', 'Yes, for yourself or for your own team.'),
            ('Can I sell it?', 'Please tell me before you order. The normal order is for your own use.'),
            ('Can I write in it on a tablet?', 'Yes. Open the PDF in an app that can write on PDF files. The contents page has links to the pages.'),
            ('Do you print and send it?', 'No. You get PDF files. Every home printer or copy shop can print them.'),
            ('Which logo file do you need?', 'A PNG or JPG file that belongs to you or your business.')],
    },
]


def by_service(service):
    return next(g for g in GIGS if g['service'] == service)


def problems(gig):
    """Every limit and every rule that this gig breaks (empty = good)."""
    from listing_fields import MONEY_PATTERNS
    out = []
    for field in ('title', 'description'):
        if not 1 <= len(gig[field]) <= LIMITS[field]:
            out.append(f'{field} has {len(gig[field])} characters')
    if len(gig['packages']) != 3 or any(len(text) > LIMITS['package'] for text, _limits in gig['packages']):
        out.append('packages')
    if any(not limits.get('days') or not limits.get('rounds of changes') for _text, limits in gig['packages']):
        out.append('a package has no days or changes')
    if len(set(gig['tags'])) != 5 or any(len(t) > LIMITS['tag'] or not re.fullmatch(r'[a-z0-9 ]+', t) for t in gig['tags']):
        out.append('tags')
    if len(gig['questions']) != 5 or any(len(q) > LIMITS['question'] for q in gig['questions']):
        out.append('questions')
    if len(gig['faq']) != 5 or any(len(a) > LIMITS['answer'] for _q, a in gig['faq']):
        out.append('faq')
    if TOOLS_LINE not in gig['description']:
        out.append('the honest line about our tools is missing')
    everything = as_text(gig)
    if any(p.search(everything) for p in MONEY_PATTERNS):
        out.append('money amount')
    if re.search(r'(?i)\bguarantee|\b(?:earn|income of|get hired|best|cheapest|#1)\b|https?://|@', everything):
        out.append('a promise, a link or an address')
    return out


def package_lines(gig):
    out = []
    for name, (text, limits) in zip(PACKAGES, gig['packages']):
        out.append(f'{name}: {text}\n' + '; '.join(f'{key}: {value}' for key, value in limits.items()))
    return out


def fields(gig):
    """[(heading, text to paste)] in the order of a gig form."""
    out = [('Title', gig['title']), ('Search tags', ', '.join(gig['tags'])), ('Description', gig['description'])]
    out += [(f'Package {name}', line.split(': ', 1)[1]) for name, line in zip(PACKAGES, package_lines(gig))]
    out += [(f'Question to the buyer {n}', q) for n, q in enumerate(gig['questions'], 1)]
    for n, (question, answer) in enumerate(gig['faq'], 1):
        out += [(f'FAQ {n}: question', question), (f'FAQ {n}: answer', answer)]
    return out


def as_text(gig):
    return '\n\n'.join(f'{head}\n{text}' for head, text in fields(gig))


def markdown(gig):
    lines = [f"# {gig['name']}", '', 'Copy one box, paste it into the field with the same name. You type the price yourself.', '',
             'Pictures for this page: ' + ', '.join(f"`{gig['slug']}-{n}.jpg`" for n in (1, 2, 3)), '']
    for head, text in fields(gig):
        lines += [f'**{head}** ({len(text)} characters)', '', '```text', text, '```', '']
    return '\n'.join(lines)


PAGE = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gig texts to copy</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:16px;color:#1f2933;background:#f6f8fa}
h1{font-size:24px}h2{margin-top:40px;border-top:3px solid #1e5a7a;padding-top:16px}section{background:#fff;border:1px solid #dde3e8;border-radius:10px;margin:12px 0;padding:12px}
header{display:flex;justify-content:space-between;align-items:center;gap:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;margin:8px 0 0}
button{font:inherit;min-height:44px;padding:0 18px;border:0;border-radius:8px;background:#1e5a7a;color:#fff}button.done{background:#386641}</style></head><body>
<h1>Gig texts: tap Copy, then paste</h1><p>One box = one field on the gig page. You type the price yourself.</p>@@BODY@@
<script>document.addEventListener('click',function(e){var b=e.target;if(b.tagName!=='BUTTON')return;var t=b.closest('section').querySelector('pre').textContent;
function ok(){b.textContent='Copied';b.className='done'}
function old(){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();var y=document.execCommand('copy');a.remove();if(y)ok();else b.textContent='Mark the text'}
if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(ok,old);else old()});</script></body></html>
'''


def copy_page():
    body = ''
    for gig in GIGS:
        body += f"<h2>{html.escape(gig['name'])}</h2>"
        for head, text in fields(gig):
            body += f'<section><header><strong>{html.escape(head)}</strong><button type="button">Copy</button></header><pre>{html.escape(text)}</pre></section>'
    return PAGE.replace('@@BODY@@', body)


def write(folder=FOLDER):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    names = []
    for gig in GIGS:
        found = problems(gig)
        if found:
            raise ValueError(f"{gig['slug']}: {', '.join(found)}")
        (folder / f"{gig['slug']}.md").write_text(markdown(gig), encoding='utf-8')
        names.append(f"{gig['slug']}.md")
    (folder / 'COPY.html').write_text(copy_page(), encoding='utf-8')
    return names + ['COPY.html']


if __name__ == '__main__':
    print('\n'.join(write()))
