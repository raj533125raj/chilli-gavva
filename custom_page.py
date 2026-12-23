"""U2-I: /made-for-you/ - three things we make to order. The page exists only when the owner gave the address where people can order
(/order link https://...). Pictures are our own samples, made for invented clients and labelled so. No price stands on the page.
"""
import gig_pages
import gumroad_autolist as auto
import site_extras as sx

SLUG = 'made-for-you'
TITLE = 'Made for You: Spreadsheets, Resumes and Planners'
DESC = 'Tell us what you need in your own words. We build the spreadsheet, resume or printable planner and check it against your list.'
INTRO = ('Sometimes no template fits. Write what you need in your own words, and we build a file for exactly that. '
         'Before we start you get a numbered list of what we will build. With the files you get the same list again, checked point by point.')
SERVICES = (
    ('sheet', 'A spreadsheet with your own words', 'Your tabs and columns, totals that add up by themselves, menus, and a dashboard with charts. It works in Excel and in Google Sheets, without macros.',
     1, 'Orders and stock for a candle shop'),
    ('resume', 'A resume and a cover letter', 'We sort your facts into a clean resume in two layouts, as Word and PDF files. Nothing is added that you did not tell us.',
     3, 'Resume for a shop assistant'),
    ('planner', 'A printable planner or log book', 'Your boxes, your title, your start day. You get print-ready PDF files for A4 or US Letter, and a copy that saves ink.',
     5, 'Walking log for a dog walker'))
STEPS = ('You write what you need. A few sentences are enough.', 'We answer with what we understood and at most five questions.',
         'You say yes to the list, and we build it.', 'You get the files with three short steps to begin. One round of changes is included.')
NEED = ('What the file is for, in one or two sentences', 'Your columns, boxes or facts, in any order', 'Excel or Google Sheets, A4 or US Letter', 'The day you need it',
        'An old list if you have one. Please take private data out first')
NOT = ('Advice about health, law, tax or investing', 'Homework, exams or papers that are not true', 'Links to a bank, apps or macros', 'Anything that needs your password', 'Copies of another shop’s work')
FAQ = (('How long does it take?', 'Most orders take two to five days after your yes. The exact number stands in our answer before you order.'),
       ('Do you use AI?', gig_pages.TOOLS_LINE.split(': ', 1)[1]),
       ('What happens to my data?', 'We keep only what the order needs. Our order record is deleted 60 days after you paid, or sooner when you ask. Your own file is used only for the work.'),
       ('What if something is not right?', 'Tell us the two or three things you want different. One round of changes is included.'))


def link(db_path=None):
    return str(auto.get('order_link', '', db_path) or '')


def _picture(ctx, number):
    source = gig_pages.FOLDER / 'samples' / f'sample-{number}.jpg'
    if not source.is_file():
        return ''
    folder = ctx['site'] / SLUG
    folder.mkdir(parents=True, exist_ok=True)
    (folder / source.name).write_bytes(source.read_bytes())
    return f'{ctx["base"]}/{SLUG}/{source.name}'


def _list(tag, rows):
    return f'<{tag}>' + ''.join(f'<li>{sx.e(r)}</li>' for r in rows) + f'</{tag}>'


def body(ctx, address):
    button = f'<p><a class="button" rel="noopener" href="{sx.e(address)}">Tell us what you need</a></p>'
    out = [f'<p>{sx.e(INTRO)}</p>', button, '<p>The samples below were made for invented clients, so that you can see the kind of work. On the left stands the message, on the right the finished file.</p>']
    for _service, name, text, sample, alt in SERVICES:
        picture = _picture(ctx, sample)
        out.append(f'<h2>{sx.e(name)}</h2><p>{sx.e(text)}</p>' + (f'<p><img src="{sx.e(picture)}" width="1280" height="769" loading="lazy" style="width:100%;height:auto;aspect-ratio:auto" alt="{sx.e("Message and result: " + alt)}"></p>' if picture else ''))
    out += ['<h2>How it works</h2>', _list('ol', STEPS), '<h2>What we need from you</h2>', _list('ul', NEED), '<h2>What we do not do</h2>', _list('ul', NOT), button, sx.faq_html(FAQ)]
    return ''.join(out)


def build_pages(ctx):
    address = link(ctx['db'])
    if not address or SLUG in ctx['skip']:
        return []
    url = f'{ctx["base"]}/{SLUG}/'
    text = body(ctx, address)
    image = _picture(ctx, 1)
    schema = {'@context': 'https://schema.org', '@type': 'Service', 'name': TITLE, 'url': url, 'description': DESC, 'provider': {'@type': 'Organization', 'name': sx.SHOP_NAME},
              'serviceType': [name for _s, name, *_ in SERVICES]}
    sx.write_page(ctx, SLUG, TITLE, DESC, text, [('Made for you', url)], image, (schema, sx.faq_schema(FAQ)))
    ctx['items'].append(dict(kind='custom', slug=SLUG, title=TITLE, line='Tell us what you need, and we build the file for you.', topic='', picture=image, link=url))
    return [url]


# ---- the same offer as a Gumroad "Commission", ready to paste ------------------------------------------------------------
COMMISSION = (
    ('Name', 'Custom Spreadsheet, Resume or Printable Planner, Made for You'),
    ('Summary', 'Tell me what you need in your own words. I build the file and check it against your list.'),
    ('Description', 'No template fits? Tell me what you need, and I build one file for exactly that.\n\nChoose one:\n- A spreadsheet for Excel or Google Sheets, with your columns, totals and a dashboard\n'
     '- A resume in two layouts with a cover letter, as Word and PDF files\n- A printable planner or log book with your title and your boxes\n\nHow it works:\n1. You order and pay the first half.\n'
     '2. I send you a numbered list of what I understood, and at most five questions.\n3. You say yes, and I build it.\n4. You get the files and the same list, checked point by point. The second half is due when the work is finished.\n\n'
     'One round of changes is included. If I cannot make what you need, I tell you at once and give the first half back.\n\n'
     'Not included: remote help on your computer, long projects, links to a bank, and advice about health, law, tax or investing.\n\n' + gig_pages.TOOLS_LINE),
    ('Question to the buyer', 'What should the file do for you? Two or three sentences are enough.'))


def commission_page():
    import html
    rows = ''.join(f'<section><header><strong>{html.escape(head)}</strong><button type="button">Copy</button></header><pre>{html.escape(text)}</pre></section>' for head, text in COMMISSION)
    return gig_pages.PAGE.replace('Gig texts', 'Gumroad Commission').replace('One box = one field on the gig page.', 'Choose the product type "Commission". One box = one field. Picture: gumroad-commission.jpg.').replace('@@BODY@@', rows)


def commission_picture(folder=None):
    """Three real samples side by side."""
    from PIL import Image
    import gig_pictures as pics
    folder = folder or gig_pages.FOLDER
    canvas, draw, font = pics._canvas('sheet', 'Made for you, from your own words', 'Send a message. Get a file that fits.')
    crops = ((1, (493, 161, 1249, 569)), (3, (493, 161, 999, 555)), (5, (489, 156, 1252, 702)))
    boxes = ((36, 150, 830, 600), (850, 150, 1244, 440), (850, 470, 1244, 745))
    for (number, crop), box in zip(crops, boxes):
        with Image.open(gig_pages.FOLDER / 'samples' / f'sample-{number}.jpg') as image:
            pics._paste(canvas, image.convert('RGB').crop(crop), box, top=True)
    for n, line in enumerate(('Spreadsheets', 'Resumes', 'Printable planners')):
        draw.text((40 + n * 250, 660), line, font=font(27, True), fill=pics.INK)
    return pics.save(canvas, folder / 'gumroad-commission.jpg')


if __name__ == '__main__':
    (gig_pages.FOLDER / 'COPY-GUMROAD.html').write_text(commission_page(), encoding='utf-8')
    print(commission_picture())
