"""U5-E: the public page /partners/ and the partner kit (ZIP).

The page exists only after the owner gave the shop's sign-up link (/partners link ...); a percent is shown only when the
owner said one (/partners share N). No money amounts, no promise about income.
"""
import tempfile
import zipfile
from pathlib import Path

import gumroad_autolist as auto
import partners

TITLE = 'Partners: Share Our Planners and Spreadsheets'
DESC = 'Recommend our planners, spreadsheets and job kits with your own link: what a partner gets, three steps and short rules.'
STEPS = ('Open the sign-up form of the shop and say in a few words where you would share the link.',
         'We read every request by hand. When it fits, the shop sends you your own link.',
         'Put the link where it helps your readers, and tell them that it is a partner link.')
DO = ('Say close to the link that it is a partner link.', 'Describe only what you saw in the files.', 'Use the pictures of the kit as they are.',
      'Send us questions of your readers.')
DONT = ('No spam: no mass mails, no comments under strangers\' posts, no fake accounts.', 'No promise of income, savings, grades or a job.',
        'No invented reviews and no invented numbers.', 'No adverts on our shop name.', 'No reselling or sharing of the files.')
FAQ = (('Who fits?', 'People who already write or talk about budgets, job search, small shops, studying or planning, in a blog, a newsletter, a class or a group.'),
       ('How long does a partner link count?', 'The shop counts a sale when the reader buys within thirty days after the click. The last partner link counts.'),
       ('What happens after a refund?', 'A refunded sale does not count for the partner.'),
       ('Can I look at the files first?', 'Yes. Ask for a test copy; it is free for people who want to write about a pack. You are free to say what you do not like.'))
DISCLOSURE = 'This is a partner link: if you buy through it, I get a share of the sale. The price for you does not change.'
TEXTS = (
    ('budget.txt', 'Budget post', 'If you want one place for the money of a month, have a look at these budget sheets by Chilli Gavva. You type in your own numbers; nothing connects to your bank. '
     'The shop page shows the real pages before you buy.'),
    ('job-search.txt', 'Job search post', 'Keeping twenty applications in your head does not work. This job kit has a tracker, a cover letter and a resume in files you can edit. '
     'It does not promise a job, but it keeps dates and follow-ups in one list.'),
    ('small-business.txt', 'Freelancers and small shops', 'For everybody who writes invoices alone: a simple tracker for invoices and due days. It is a spreadsheet for your own records and no replacement for tax advice.'),
    ('students.txt', 'Students', 'A new term means new books and new deadlines. These student files keep courses, book costs and plans in a few simple lists. You fill them in yourself.'),
    ('newsletter.txt', 'Two lines for a newsletter', 'Small tip: Chilli Gavva makes plain planners and spreadsheets, and every shop page shows what is inside. There are free tools and one-page printables on their site, too.'))
KIT_PACKS = 4


def build_pages(ctx):
    link = partners.signup_link(ctx['db'])
    if not link or 'partners' in ctx['skip']:
        return []
    import site_extras as sx
    base, share = ctx['base'], partners.percent(ctx['db'])
    get = [f'{share} percent of what the buyer pays for a pack' if share else 'A share of every sale through your own link; ask us for the exact share before you decide',
           'Your own link and a page with your numbers in the shop', 'A kit with pictures and short texts', 'A free test copy of the pack you want to write about']

    def ul(rows, tag='ul'):
        return f'<{tag}>' + ''.join('<li>' + sx.e(r) + '</li>' for r in rows) + f'</{tag}>'
    button = '<p><a class="button" rel="noopener" href="' + sx.e(link) + '">Open the sign-up form</a></p>'
    body = ('<p>We make printable planners, simple spreadsheets and job kits. If your readers could use them, you can recommend them with your own link.</p>'
            + '<section class="about-tool"><h2>What a partner gets</h2>' + ul(get) + '<h2>Three steps</h2>' + ul(STEPS, 'ol') + button + '</section>')
    free = [i for i in ctx['items'] if i['kind'] in ('tool', 'printable')][:3]
    if free:
        body += '<h2>Free pages you can link to today</h2><p>No sign-up and no partner link needed.</p>' + sx.tiles(
            [(i['link'], i['title'].split(':')[0], i['line'], i['picture']) for i in free]).replace('<h2>', '<h3>').replace('</h2>', '</h3>')
    body += '<section class="about-tool"><h2>Please do</h2>' + ul(DO) + '<h2>Please do not</h2>' + ul(DONT) + '<h2>A sentence you can use</h2><p>“' + sx.e(DISCLOSURE) + '”</p></section>'
    body += sx.faq_html(FAQ)
    url = base + '/partners/'
    return [sx.write_page(ctx, 'partners', TITLE, DESC, body, [('Partners', url)], sx.copy_asset(ctx, 'share/shop.jpg', 'partners/share.jpg'), (sx.faq_schema(FAQ),))]


# ---- the kit ------------------------------------------------------------------------------------------
def live_folders(products_dir, db_path=None):
    """[(title, folder)] of live packs with their own pictures, one of each topic first."""
    import listed_site
    import shop_pictures
    import site_extras as sx
    rows, late, seen = [], [], set()
    for row in sorted(listed_site.live_rows(db_path, Path(products_dir)), key=lambda r: r['aid']):
        if row['kind'] != 'pack' or not row['folder'] or len(shop_pictures.own_covers(row['folder'])) < 2:
            continue
        topic = sx.topic_of(row['title']) or 'other'
        (late if topic in seen else rows).append((row['title'], row['folder']))
        seen.add(topic)
    return (rows + late)[:KIT_PACKS]


def pin(cover, preview, name, target):
    """1000x1500: the name, the pack's own cover and one real page picture."""
    from PIL import Image, ImageDraw
    import mockups
    import shop_pictures
    with Image.open(cover) as a, Image.open(preview) as b:
        a, b = a.convert('RGB'), b.convert('RGB')
    canvas = Image.new('RGB', (1000, 1500), '#f4f1e8')
    draw = ImageDraw.Draw(canvas)
    lines, font = mockups.fit(shop_pictures.main_name(name), 'bold', 76, 40, 860, 3)
    step = int(font.size * 1.15)
    y = 60 + (300 - step * len(lines)) // 2
    for line in lines:
        mockups.draw_text(draw, ((1000 - mockups.text_w(line, font)) / 2, y), line, font, '#1d2b2a')
        y += step
    for picture, top in ((a, 390), (b, 910)):
        width = 900
        picture = picture.resize((width, width * picture.height // picture.width), Image.LANCZOS)
        if picture.height > 490:
            picture = picture.resize((picture.width * 490 // picture.height, 490), Image.LANCZOS)
        left = (1000 - picture.width) // 2
        draw.rectangle((left - 2, top - 2, left + picture.width + 1, top + picture.height + 1), fill='#cfd8d2')
        canvas.paste(picture, (left, top))
    small = mockups.font('regular', 30)
    draw.text(((1000 - mockups.text_w('Chilli Gavva', small)) / 2, 1430), 'Chilli Gavva', font=small, fill='#43524e')
    return shop_pictures.save(canvas, target)


def readme():
    return ('PARTNER KIT - CHILLI GAVVA\n\nPictures: "wide" for blogs, "square" for social posts, "pin" for pin boards. Texts: change them as you like, but keep them true.\n'
            'Put your own partner link where it says [your partner link].\n\nA sentence for your readers:\n' + DISCLOSURE + '\n\nPLEASE DO\n' + '\n'.join('- ' + r for r in DO)
            + '\n\nPLEASE DO NOT\n' + '\n'.join('- ' + r for r in DONT) + '\n')


def build_kit(packs, target):
    """ZIP with 4 wide, 3 square and 3 pin pictures of the given packs [(title, folder)], 5 texts and the rules."""
    from PIL import Image
    import shop_pictures
    if len(packs) < KIT_PACKS:
        raise ValueError('not enough live packs with pictures')
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        temp, files = Path(temp), []
        for n, (title, folder) in enumerate(packs[:KIT_PACKS], 1):
            covers = shop_pictures.own_covers(folder)
            with Image.open(covers[0]) as image:
                wide = image.convert('RGB').resize((1200, 1200 * image.height // image.width), Image.LANCZOS)
            files.append(shop_pictures.save(wide, temp / f'wide-{n}.png'))
            if n <= 3:
                files.append(shop_pictures.square_from_cover(covers[0], title, temp / f'square-{n}.png'))
                files.append(pin(covers[0], covers[1], title, temp / f'pin-{n}.png'))
        part = target.with_suffix('.part')
        with zipfile.ZipFile(part, 'w', zipfile.ZIP_DEFLATED) as z:
            for path in sorted(files):
                z.write(path, 'pictures/' + path.name)
            for name, head, text in TEXTS:
                z.writestr('texts/' + name, f'{head}\n\n{text}\n[your partner link]\n\n{DISCLOSURE}\n')
            z.writestr('READ-ME-FIRST.txt', readme())
        part.replace(target)
    return target


def kit_path(products_dir, db_path=None):
    """The kit made now from the live packs, or None when there are not enough pictures here."""
    if not products_dir:
        return None
    try:
        return build_kit(live_folders(products_dir, db_path), Path(products_dir) / 'partner-kit' / 'chilli-gavva-partner-kit.zip')
    except (ImportError, OSError, ValueError):
        return None
