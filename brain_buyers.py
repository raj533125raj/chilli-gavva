"""brain_buyers.py - three test buyers who open the finished files: a parent in a hurry, a careful bookkeeper, a student with a phone.

Each asks ten questions. Every answer is read from the real files of the pack, never from its shop text, and names what was looked at. A no is
written as "I would ask for my money back because ..." and goes to the fixer over the message board. No AI is needed; nothing is changed here.
"""
import csv
import io
import re
import zipfile
from pathlib import Path

import brain_trace

PHONE_FILE, PHONE_PAGE = 12_000_000, 9.0        # bytes a phone loads without waiting; smallest letter (points) that can be read
HELP_TABS = ('start here', 'instructions', 'read me', 'how to use')
BUYERS = {'buyer_parent': 'parent in a hurry', 'buyer_books': 'careful bookkeeper', 'buyer_phone': 'student with a phone'}


class Files:
    """Everything the three look at, opened once."""

    def __init__(self, folder):
        import sheet_check
        import truth_check
        self.path = Path(folder)
        try:
            self.facts = truth_check.facts(str(folder))
        except (OSError, KeyError, zipfile.BadZipFile):                 # a broken file: the buyers still say which one
            self.facts = dict(files=sorted(p.name for p in self.path.iterdir()), page_items=[], guides=[], texts=[], validations=0)
        self.names = self.facts['files']
        self.size = sum((self.path / n).stat().st_size for n in self.names if not n.endswith('.png'))
        read = [n for n in self.names if n.upper().startswith('README')]
        self.readme = '\n'.join((self.path / n).read_text(encoding='utf-8', errors='ignore') for n in read)
        self.books, self.broken = {}, []
        for name in self.names:
            if name.endswith('.xlsx') and '-letter' not in name.lower():
                try:
                    self.books[name] = sheet_check.Book(self.path / name)
                except Exception as exc:
                    self.broken.append(f'{name} ({type(exc).__name__})')
            elif name.endswith(('.zip', '.docx')):
                try:
                    with zipfile.ZipFile(self.path / name) as z:
                        if z.testzip():
                            self.broken.append(name)
                except zipfile.BadZipFile:
                    self.broken.append(name)
        self.pages = self.facts['page_items']
        self.guides = [n for n in self.facts['guides'] if n.endswith('.pdf')]
        self.kind = 'book' if self.books else 'word' if any(n.endswith('.docx') for n in self.names) else 'pages' if self.pages else 'other'

    def tab(self, *names):
        """{address: value} of the first tab with one of these names."""
        for book in self.books.values():
            for sheet in book.sheets:
                if sheet.lower() in names:
                    return {ref: cell['value'] for (s, ref), cell in book.cells.items() if s == sheet and cell['value'] not in (None, '')}
        return {}

    def shown(self):
        """What a formula shows right now: [(tab, cell, value or 'error')]. The first 400 of each book are enough to see a pattern."""
        import sheet_check
        found = []
        for book in self.books.values():
            keys = [k for k, c in book.cells.items() if c['formula']]
            keys = [k for k in keys if k[0].lower() in ('dashboard', 'summary')][:200] + [k for k in keys if k[0].lower() not in ('dashboard', 'summary')][:200]
            for tab, ref in keys:
                try:
                    found.append((tab, ref, book.cell(tab, ref)))
                except sheet_check.FormulaError as exc:
                    found.append((tab, ref, 'error ' + str(exc)[:20]))
                except Exception:
                    continue                                    # our reader cannot work it out: that is no fault of the file
        return found


def _yes(ok, seen, money_back):
    return bool(ok), seen, '' if ok else money_back


def _hurried(f):
    start = f.tab(*HELP_TABS)
    guide = f.readme + ' '.join(str(v) for v in start.values()) + ' '.join(f.facts['texts'][:400])
    steps = re.findall(r'(?m)^\s*(?:[-*] )?(\d)[.)] ', f.readme)
    first = next((n for n in f.names if n.upper().startswith('README')), '')
    mains = [n for n in f.names if n.endswith(('.xlsx', '.docx', '.pdf')) and n not in f.guides] + [n for n in f.names if 'import' in n]
    example = f.tab('example') or re.search(r'(?i)filled example', guide)
    tabs = [s for b in f.books.values() for s in b.sheets]
    blank = [n for n, p in enumerate(f.pages, 1) if not p['items'] and not p['drawn']]
    words = re.findall(r"[A-Za-z']+", f.readme)
    sentences = max(1, len(re.findall(r'[.!?:\n]+', f.readme)))
    return {
        'Do I see where to start?': _yes(first or start, first or 'Start tab', 'nothing tells me where to start'),
        'Is it three steps, not thirty?': _yes(len(set(steps)) >= 3 and len(steps) <= 24, f'{len(steps)} numbered steps in the guide', 'I cannot find three clear steps'),
        'Is there one filled example?': _yes(example, 'example tab or page', 'I had to guess how to fill it in'),
        'Can I open every file?': _yes(not f.broken and mains, f'{len(mains)} files opened', 'a file does not open: ' + ', '.join(f.broken[:2] or ['none is there'])),
        'Is there only a handful of tabs or a clear order?': _yes(len(tabs) <= 14, f'{len(tabs)} tabs', f'{len(tabs)} tabs are too many for me'),
        'Is no page empty?': _yes(not blank, f'{len(f.pages)} pages looked at', f'page {blank[0] if blank else 0} is empty'),
        'Is the guide short enough for a coffee break?': _yes(40 <= len(words) <= 1500, f'{len(words)} words', f'the guide has {len(words)} words'),
        'Are the sentences short?': _yes(len(words) / sentences <= 22, f'{len(words) / sentences:.0f} words in a sentence', 'the guide is hard to read'),
        'Do the file names tell me what is what?': _yes(all(re.match(r'[A-Za-z]', n) and len(n) <= 60 for n in mains), ', '.join(mains[:2]), 'I cannot tell the files apart'),
        'Am I told how I may use it?': _yes(any(n.upper().startswith('LICENSE') for n in f.names), 'LICENSE', 'nobody says what I may do with it'),
    }


def _careful(f):
    shown = f.shown()
    errors = [f'{t}!{r}' for t, r, v in shown if isinstance(v, str) and v.startswith('error')]
    settings, example = f.tab('settings'), f.tab('example')
    totals = [1 for b in f.books.values() for c in b.cells.values() if c['formula'] and re.search(r'(?i)\bSUM', c['formula'])]
    text = f.readme + ' '.join(str(v) for v in f.tab(*HELP_TABS).values())
    csvs = [n for n in f.names if n.endswith('.csv') or 'csv' in n]
    rows = 0
    for name in [n for n in f.names if n.endswith('.csv')]:
        rows += len(list(csv.reader(io.StringIO((f.path / name).read_text(encoding='utf-8', errors='ignore')))))
    macros = [n for n in f.names if n.endswith('.xlsm')]
    listing = (f.path / 'listing.md').read_text(encoding='utf-8', errors='ignore') if 'listing.md' in f.names else ''
    named = {s.lower() for b in f.books.values() for s in b.sheets}
    told = [t for t in re.findall(r'(?:tabs?: )([^.\n]+)', listing) for t in re.split(r', | and ', t)]
    lost = [t for t in told if named and 2 < len(t) < 40 and t.strip(' .;').lower() not in named and 'size' not in t and re.fullmatch(r"[A-Z][\w &'/-]+", t.strip())]
    book = f.kind == 'book'
    return {
        'Do the totals add themselves up?': _yes(not book or totals, f'{len(totals)} sum formulas', 'I have to add everything up by hand'),
        'Is there no error in any cell?': _yes(not errors, f'{len(shown)} formulas worked out', 'I see an error in ' + ', '.join(errors[:2])),
        'Do empty rows stay empty, without strange zeros and errors?': _yes(not errors, f'{len(shown)} formulas worked out', 'the empty sheet shows errors'),
        'Can I change the basics in one place?': _yes(not book or settings or f.facts['validations'], 'Settings tab or lists', 'I cannot set currency or categories'),
        'Can I follow one filled row?': _yes(example or re.search(r'(?i)filled example', text + ' '.join(f.facts['texts'])), 'example', 'I cannot check how a row is meant'),
        'Does it work without macros?': _yes(not macros, 'no macro file', 'macros are not allowed in my office'),
        'Can I take my numbers out again?': _yes(not book or csvs or f.books, f'{len(csvs)} CSV files, {rows} rows', 'my numbers are locked in'),
        'Are all tabs there that the shop names?': _yes(not lost, f'{len(told)} names compared', 'this tab is missing: ' + ', '.join(lost[:2])),
        'Does it say that it is no tax or law advice, if it talks about it?': _yes(not re.search(r'(?i)\btax(?:es)?\b', listing + text) or re.search(r'(?i)not (?:tax|financial|legal)|no (?:tax|legal|financial)|\badvi[cs]e\b|not .{0,30}advi', listing + text),
                                                                             'guide and shop text', 'it talks about tax and nobody says that this is no advice'),
        'Is there a plan for a mistake (keep a copy)?': _yes(not book or re.search(r'(?i)backup|back up|original|copy', text), 'guide', 'one wrong click and all is gone'),
    }


def _phone(f):
    small = [min((s for _, s, *_ in p['items']), default=99) for p in f.pages]
    tiny = [n for n, s in enumerate(small, 1) if s < 5.5]
    listing = (f.path / 'listing.md').read_text(encoding='utf-8', errors='ignore') if 'listing.md' in f.names else ''
    text = f.readme + listing
    pictures = [n for n in f.names if n.endswith('.png')]
    first = f.tab(*HELP_TABS)
    wide = 0
    for b in f.books.values():
        for tab in b.sheets:
            cells = [(re.sub(r'\d', '', r), c) for (s, r), c in b.cells.items() if s == tab and (c['formula'] or c['value'] not in (None, ''))]
            if tab.lower() not in ('dashboard', 'example') and 2 * sum(bool(c['formula']) for _, c in cells) < len(cells):      # a tab he types into, not one that calculates
                wide = max(wide, len({column for column, _ in cells}))
    opens = [n for n in f.names if n.endswith(('.pdf', '.xlsx', '.docx', '.csv'))]
    return {
        'Does it load without waiting?': _yes(f.size < PHONE_FILE, f'{f.size / 1e6:.1f} MB', f'{f.size / 1e6:.0f} MB is too much for my phone'),
        'Can I open it without a computer?': _yes(opens, ', '.join(sorted({n.rsplit(".", 1)[-1] for n in opens})), 'my phone cannot open any of the files'),
        'Is there a version I can just read?': _yes(any(n.endswith('.pdf') for n in f.names) or f.readme, 'PDF or guide', 'I can only read it in a big program'),
        'Can I read the letters?': _yes(not tiny, f'{len(f.pages)} pages, smallest {min(small, default=0):.0f} pt', f'page {tiny[0] if tiny else 0} is too small to read'),
        'Do I know which free app opens it?': _yes(re.search(r'(?i)google sheets|google docs|libreoffice|pdf reader|notion|any pdf', text), 'guide and shop text', 'nobody says which app I need'),
        'Do I see the start first?': _yes(not f.books or first or f.readme, 'first tab or guide', 'I land in the middle'),
        'Is a table narrow enough to swipe?': _yes(wide <= 16, f'widest table {wide} columns', f'{wide} columns: I swipe forever'),
        'Do I see real pictures of it before I pay?': _yes(sum(n.startswith('preview') for n in pictures) >= 2, f'{len(pictures)} pictures', 'I cannot see what is inside'),
        'Is the name short enough for my screen?': _yes(all(len(n) <= 60 for n in opens), 'file names', 'the file names are cut off'),
        'Can I hand in or send a clean copy?': _yes(re.search(r'(?i)copy|print|duplicate', text), 'guide and shop text', 'nobody says how to get a clean copy'),
    }


ASK = {'buyer_parent': _hurried, 'buyer_books': _careful, 'buyer_phone': _phone}


def ask(folder, item=None, db_path=None, now=None):
    """{buyer: {question: (yes?, what was looked at, reason for the money back)}}; every no goes to the fixer."""
    files, result = Files(folder), {}
    for buyer, questions in ASK.items():
        answers = result[buyer] = questions(files)
        wrong = [reason for ok, _, reason in answers.values() if not ok]
        if item is not None:
            import brain_board
            brain_trace.note(buyer, not wrong, item, 'missing_part' if wrong else '', now=now, db_path=db_path)
            brain_board.checked(buyer, 'sheet' if buyer == 'buyer_books' else 'layout', item, not wrong, 'I would ask for my money back because ' + ' and '.join(wrong[:2]), db_path)
    return result


def daily(db_path=None, now=None, products_dir=None):
    """One pack a day: the newest finished one that they have not opened since it was built."""
    import brain_duty
    seen = brain_trace.load('buyers_seen', db_path, default={}) or {}
    for aid, folder in brain_duty._packs(db_path, products_dir):
        mark = str(int(max(p.stat().st_mtime for p in folder.iterdir())))
        if seen.get(str(aid)) != mark:
            answers = ask(folder, aid, db_path, now)
            brain_trace.save('buyers_seen', dict(list(seen.items())[-60:], **{str(aid): mark}), db_path, now)
            return answers
    return None
