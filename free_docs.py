"""Free letters and forms: Word file and PDF (A4 and US Letter), job V2, path D.

Every document is written once. {what to write|an example} becomes [what to write] in the empty letter, a line in an empty form and
the example in the filled one. The Word file holds the empty page first and the filled example after it.
"""
import re

SIZES = ('A4', 'Letter')
NOTE = 'A simple pattern, not legal advice. Free page from Chilli Gavva, for personal use.'
LIST_NOTE = 'A simple list to change as you like, not legal advice. Free page from Chilli Gavva, for personal use.'
ACCENT = '1E5A7A'
LOOK = {'font': 'Calibri', 'head_font': 'Calibri', 'accent': ACCENT, 'size': 22, 'title': 44, 'title_align': 'left', 'heading': 'rule', 'caps': False, 'margin': 1080}
SLOT = re.compile(r'\{([^{}|]+)\|([^{}|]*)\}')
DOCS = []


def D(slug, title, phrase, kind, topic, words, blocks, line, intro, fill, how, mistakes, faq, heading=None):
    """kind 'letter' = [hints] in the text, 'form' = lines to write on. The page texts have the same keys as those of the sheets."""
    DOCS.append(dict(slug=slug, title=title, phrase=phrase, kind=kind, group='letters', topic=topic, words=words, parts=blocks, heading=heading or title, tags=(), long=False,
                     page=dict(line=line, intro=intro, fill=fill, how=(how, ''), mistakes=mistakes, faq=faq)))


def L(slug, title, phrase, topic, words, top, sections, line, intro, fill, how, mistakes, faq):
    """A checklist to print: lines at the top and sections of tick boxes in two columns ('+' = ticked in the example)."""
    D(slug, title, phrase, 'form', topic, words, ([('f', top)] if top else []) + [('k', sections)], line, intro, fill, how, mistakes, faq)
    DOCS[-1]['group'] = 'lists'


def note(item):
    return LIST_NOTE if item['group'] == 'lists' else NOTE


def text(value, kind, filled):
    def one(m):
        if filled:
            return m[2]
        return f'[{m[1]}]' if kind == 'letter' else '_' * max(8, min(34, round(len(m[2]) * 1.5)))
    return SLOT.sub(one, value)


# ---- Word ------------------------------------------------------------------------------------------------------------
def _word_page(doc, item, filled):
    kind = item['kind']
    if kind == 'form':
        doc.para(item['heading'] + (' (example)' if filled else ''), 'Title')
    else:                                      # a real letter carries no title and no line about us
        doc.para('This page is a filled example.' if filled else 'Write over the words in [brackets], then delete this line. A simple pattern, not legal advice.', 'Hint')
    for block in item['parts']:
        what, rest = block[0], block[1:]
        if what == 'p':
            for part in rest[0].split('\n'):
                doc.para(text(part, kind, filled))
        elif what == 'h':
            doc.heading(rest[0])
        elif what == 'f':
            rows = rest[0]
            for i in range(0, len(rows), 2):
                pair = rows[i:i + 2]
                doc.table([[c for name, sample in pair for c in (f'**{name}**', sample if filled else '')]], [3, 5] * len(pair), header=False)
        elif what == 't':
            cols, samples, count = rest
            lines = [list(r) + [''] * (len(cols) - len(r)) for r in samples] if filled else []
            doc.table([[c for c, _w in cols]] + lines + [[''] * len(cols)] * max(0, count - len(lines)), [w for _c, w in cols])
        elif what in ('c', 'b'):
            for row in rest[0]:
                if filled and row[0] == '+':
                    doc.para('☒ ' + text(row[1:], kind, True))
                else:
                    (doc.check if what == 'c' else doc.bullet)(text(row.lstrip('+'), kind, filled))
        elif what == 'k':
            for name, rows in rest[0]:
                doc.heading(name)
                for row in rows:
                    doc.para('☒ ' + text(row[1:], kind, True)) if filled and row[0] == '+' else doc.check(text(row.lstrip('+'), kind, filled))
            if not filled:
                doc.heading('Your own points')
                for _n in range(3):
                    doc.check('_' * 34)
        elif what == 'space':
            doc.table([[rest[1] if filled else '\n']], [1], header=False) if rest[1] and filled else doc.table([['']] * rest[0], [1], header=False)
        elif what == 'sign':
            doc.table([[f'{name}: ' + (sample if filled else '') for name, sample in rest[0]]], [1] * len(rest[0]), header=False)


def write_word(item, path, paper='A4'):
    from docx_writer import Doc
    doc = Doc(paper, LOOK, title=item['title'], footer=note(item) if item['kind'] == 'form' else '')
    _word_page(doc, item, False)
    doc.page_break()
    _word_page(doc, item, True)
    return doc.save(path)


# ---- PDF ------------------------------------------------------------------------------------------------------------------
def draw_pdf(item, size, filled=False):
    """One page that is well filled: the largest spacing that still fits. Returns (pdf, room left in points)."""
    for step in range(8):
        pdf, room = _draw(item, size, filled, 1.7 - step / 10)
        if room >= 0:
            break
    return pdf, room


def _draw(item, size, filled, air):
    """air = how much larger lines and gaps are than the smallest setting; the letters grow a little with it."""
    import pdf_design as pd
    style, margin, kind = pd.STYLES['A'], 54, item['kind']
    pdf = pd.Pdf(size, footer='', style='A')
    pdf.auto_notes = False
    pdf.new_page()
    ink, soft, line, accent = '#1D2B2A', '#5B6864', '#9AA7A2', '#' + ACCENT
    width, y, big = pdf.w - 2 * margin, pdf.h - 66, min(1.12, air)
    if kind == 'form':
        pdf.text(margin, y, item['heading'], 24, True, accent)
        y -= 12
        pdf.line(margin, y, margin + width, y, color=accent, width=1.4)
        y -= 18 + 8 * air

    def paragraph(value, x, room, y, size_=11, lead=15.5):
        size_, lead, at, bold = size_ * big, lead * min(air, 1.3), x, False
        for part in re.split(r'(\*\*)', value):
            if part == '**':
                bold = not bold
                continue
            at += pd.text_width(' ', size_) if part[:1] == ' ' and at > x else 0
            for word in re.findall(r'\S+\s*', part):
                wide = pd.text_width(word.rstrip(), size_, bold)
                if at > x and at + wide > x + room:
                    at, y = x, y - lead
                pdf.text(at, y, word.rstrip(), size_, bold, ink)
                at += pd.text_width(word, size_, bold)
        return y - lead
    for block in item['parts']:
        what, rest = block[0], block[1:]
        if what == 'p':
            for part in rest[0].split('\n'):
                y = paragraph(text(part, kind, filled), margin, width, y, lead=19 if kind == 'form' and not filled else 15.5) if part else y - 8 * air
            y -= 7 * air
        elif what == 'h':
            y -= 5
            pdf.text(margin, y, rest[0], 12.5 * big, True, accent)
            y -= 13 + 6 * air
        elif what == 'f':
            half = (width - 20) / 2
            for i, (name, sample) in enumerate(rest[0]):
                x = margin + (i % 2) * (half + 20)
                pdf.text(x, y, name, 10 * big, True, soft)
                left = x + pd.text_width(name, 10 * big, True) + 8
                pdf.line(left, y - 3, x + half, y - 3, color=line)
                if filled and sample:
                    rows, small = pd.fit_text(sample, 11 * big, x + half - left, False, 1, 8)
                    pdf.text(left + 2, y, rows[0], small, False, ink)
                if i % 2 or i == len(rest[0]) - 1:
                    y -= 25 * air
            y -= 4
        elif what == 't':
            cols, samples, count = rest
            total, high, left = sum(w for _c, w in cols), 23 * air, [margin]
            for _c, w in cols:
                left.append(left[-1] + width * w / total)
            y += 10
            pdf.fill(margin, y - 21, width, 21, accent)
            for (name, _w), a, b in zip(cols, left, left[1:]):
                rows, small = pd.fit_text(name, 9.5, b - a - 8, True, 1, 7)
                pdf.text(a + 5, y - 14.5, rows[0], small, True, '#FFFFFF')
            y -= 21
            for r in range(count):
                for a, b, value in zip(left, left[1:], samples[r] if filled and r < len(samples) else ()):
                    rows, small = pd.fit_text(str(value), 10 * big, b - a - 8, False, 1, 7)
                    pdf.text(a + 5, y - high / 2 - 3.5, rows[0], small, False, ink)
                y -= high
                pdf.line(margin, y, margin + width, y, color=line, width=0.6)
            for x in left:
                pdf.line(x, y, x, y + count * high, color=line, width=0.6)
            y -= 12 + 14 * air
        elif what in ('c', 'b'):
            for row in rest[0]:
                if what == 'c':
                    pdf.box(margin, y - 1.5, 10, accent)
                    if filled and row[0] == '+':
                        pdf.line(margin + 2, y + 3, margin + 4.5, y + 0.5, color=ink, width=1.4)
                        pdf.line(margin + 4.5, y + 0.5, margin + 9, y + 7.5, color=ink, width=1.4)
                else:
                    pdf.text(margin + 2, y, '•', 11, True, accent)
                y = paragraph(text(row.lstrip('+'), kind, filled), margin + 18, width - 18, y) - 4 * air
            y -= 6 * air
        elif what == 'k':
            y = _columns(pdf, rest[0], margin, width, y, filled, air, big)
        elif what == 'space':
            top = y
            for n in range(rest[0]):
                pdf.line(margin, y - 8, margin + width, y - 8, color=line, width=0.5)
                y -= 22 * air
            if filled and rest[1]:
                spot = top - 4
                for row in pd.wrap_text(rest[1], 11 * big, width - 6):
                    pdf.text(margin + 2, spot, row, 11 * big, False, ink)
                    spot -= 22 * air
            y -= 6
        elif what == 'sign':
            y -= 26 * air
            share = (width - 20 * (len(rest[0]) - 1)) / len(rest[0])
            for i, (name, sample) in enumerate(rest[0]):
                x = margin + i * (share + 20)
                if filled and sample:
                    pdf.text(x + 4, y + 4, sample, 11, False, ink)
                pdf.line(x, y, x + share, y, color=line)
                pdf.text(x, y - 13, name, 9, False, soft)
            y -= 32
    pdf.text(margin, 34, note(item), 8, color=soft)
    return pdf, y - 46


def _columns(pdf, sections, margin, width, y, filled, air, big):
    """Sections of tick boxes in two columns; a section is never cut, both columns end as evenly as possible."""
    import pdf_design as pd
    half, size, lead, soft = (width - 24) / 2, 10.5 * big, 13.5 * min(air, 1.25), 5.5 * air
    rows = [(name, [(row, pd.wrap_text(text(row.lstrip('+'), 'form', filled), size, half - 18)) for row in items]) for name, items in sections]
    high = [22 * big + 6 * air + sum(len(lines) * lead + soft for _r, lines in items) + 6 * air for _n, items in rows]
    cut = min(range(1, len(rows) + 1), key=lambda n: max(sum(high[:n]), sum(high[n:])))
    for x, part in ((margin, rows[:cut]), (margin + half + 24, rows[cut:])):
        at = y
        for name, items in part:
            at -= 12 * big
            pdf.text(x, at, name, 12 * big, True, '#' + ACCENT)
            at -= 10 * big + 6 * air
            for row, lines in items:
                pdf.box(x, at - 1.5, 10, '#' + ACCENT)
                if filled and row[0] == '+':
                    pdf.line(x + 2, at + 3, x + 4.5, at + 0.5, color='#1D2B2A', width=1.4)
                    pdf.line(x + 4.5, at + 0.5, x + 9, at + 7.5, color='#1D2B2A', width=1.4)
                for one in lines:
                    pdf.text(x + 18, at, one, size, False, '#1D2B2A')
                    at -= lead
                at -= soft
            at -= 6 * air
        free = int((at - 62 - 28) // 25)                       # the shorter column has room for the reader's own points
        if free >= 3 and sum(high[:cut] if x == margin else high[cut:]) < max(sum(high[:cut]), sum(high[cut:])):
            pdf.text(x, at - 12 * big, 'Your own points', 12 * big, True, '#' + ACCENT)
            for n in range(min(free, 7)):
                spot = at - 12 * big - 20 - 25 * n
                pdf.box(x, spot - 1.5, 10, '#' + ACCENT)
                pdf.line(x + 18, spot - 2, x + half, spot - 2, color='#9AA7A2')
    return y - max(sum(high[:cut]), sum(high[cut:]))


def write_pdf(item, path, size, filled=False):
    pdf, room = draw_pdf(item, size, filled)
    if room < 0:
        raise ValueError(f"{item['slug']} {size}: {-room:.0f} points too long")
    pdf.save(path, title=item['title'])
    return room


def load():
    if not DOCS:
        import free_docs_texts  # noqa: F401  (fills DOCS)
        import free_docs_lists  # noqa: F401
    return DOCS


def get(slug):
    return next(d for d in load() if d['slug'] == slug)
