"""V4-E-2: /india/ on the public site: free files and workbooks for people in India, phone first.

One page for each workbook that has a free edition (site_assets/india, made by india_free.py) or is in the shop, one for the
2027 calendar, and the hub. Simple English, with the Hindi and Telugu words people type. Plain Python: no Pillow, no browser.
"""
import json

import india_packs
import site_extras as sx

UPI = 'Buyers in India see UPI at checkout.'
NAMES = {'en': 'English', 'hi': 'हिन्दी', 'te': 'తెలుగు'}
# key: slug, page title, description, (Hindi line, Telugu line), words people type, the free file in one line
PAGES = {
    'kirana': ('kirana-udhaar-stock-sheet', 'Free Kirana Shop Udhaar and Stock Sheet for Excel', 'Free kirana sheet: udhaar khata, daily sales and stock in Hindi, Telugu or English. Opens in Excel and Google Sheets, also on a phone.',
               ('उधार खाता, रोज़ की बिक्री और स्टॉक एक ही शीट में।', 'ఉద్దర ఖాతా, రోజువారీ అమ్మకాలు, స్టాక్ ఒకే షీట్‌లో.'),
               ('udhaar khata excel', 'kirana stock list', 'उधार खाता', 'दुकान का हिसाब', 'ఉద్దర ఖాతా', 'కిరాణా షాప్ లెక్కలు')),
    'billbook': ('bill-book-sheet', 'Free Bill Book in Excel for a Small Shop', 'Free bill book sheet for small shops: write bills in rupees, note payments and see unpaid bills. Hindi, Telugu or English.',
                 ('बिल लिखें, पैसा लिखें, बाकी अपने आप दिखता है।', 'బిల్లు రాయండి, వచ్చిన డబ్బు రాయండి, బాకీ అదే కనిపిస్తుంది.'),
                 ('bill book excel', 'bill format for shop', 'बिल बुक', 'दुकान का बिल', 'బిల్ బుక్', 'షాప్ బిల్లు')),
    'tuition': ('tuition-fees-attendance-sheet', 'Free Tuition Fees and Attendance Sheet in Excel', 'Free sheet for tuition teachers: fees, absent days and tests of up to 30 students. See who has not paid. Hindi, Telugu, English.',
                ('किस बच्चे की फ़ीस बाकी है, एक नज़र में देखें।', 'ఏ విద్యార్థి ఫీజు బాకీ ఉందో ఒక్క చూపులో తెలుస్తుంది.'),
                ('tuition fees excel sheet', 'attendance sheet excel', 'ट्यूशन फीस रजिस्टर', 'हाजिरी रजिस्टर', 'ట్యూషన్ ఫీజు', 'హాజరు పట్టిక')),
    'society': ('housing-society-maintenance-sheet', 'Free Housing Society Maintenance Sheet in Excel', 'Free society maintenance sheet for up to 30 flats: receipts, expenses, complaints and who has to pay. Hindi, Telugu or English.',
                ('किस फ़्लैट ने मेंटेनेंस दिया और पैसा कहाँ खर्च हुआ।', 'ఏ ఫ్లాట్ మెయింటెనెన్స్ ఇచ్చింది, డబ్బు ఎక్కడ ఖర్చయింది.'),
                ('society maintenance format excel', 'apartment expenses sheet', 'सोसायटी मेंटेनेंस', 'अपार्टमेंट खर्च', 'అపార్ట్‌మెంట్ మెయింటెనెన్స్', 'అసోసియేషన్ లెక్కలు')),
    'tailor': ('tailor-order-measurement-sheet', 'Free Tailor Order and Measurement Sheet in Excel', 'Free tailor sheet: measurements, orders, delivery days and advance for each customer. Opens on a phone. Hindi, Telugu or English.',
               ('नाप, ऑर्डर और डिलीवरी की तारीख एक साथ।', 'కొలతలు, ఆర్డర్లు, డెలివరీ తేదీ ఒకే చోట.'),
               ('tailor measurement format', 'blouse measurement sheet', 'दर्जी का नाप', 'सिलाई ऑर्डर', 'టైలర్ కొలతలు', 'బ్లౌజ్ కొలతలు')),
    'tiffin': ('tiffin-service-sheet', 'Free Tiffin Service Sheet: Meals, Skips and Payments', 'Free tiffin sheet: count meals for each customer, skipped and extra days, payments and party orders. Hindi, Telugu or English.',
               ('कौन-सा दिन बंद, कितने टिफ़िन, कितना पैसा बाकी।', 'ఏ రోజు వద్దు, ఎన్ని భోజనాలు, ఎంత బాకీ.'),
               ('tiffin service excel', 'tiffin hisab', 'टिफिन का हिसाब', 'मेस का हिसाब', 'టిఫిన్ సర్వీస్ లెక్కలు', 'క్యాటరింగ్ ఆర్డర్లు')),
    'hostel': ('hostel-pg-rent-sheet', 'Free Hostel and PG Rent Sheet in Excel', 'Free hostel and PG sheet: rooms, guests, rent, deposit and electricity. See who has to pay this month. Hindi, Telugu or English.',
               ('कमरे, किराया, डिपॉज़िट और बिजली एक ही जगह।', 'గదులు, అద్దె, డిపాజిట్, కరెంటు ఒకే చోట.'),
               ('pg rent register excel', 'hostel register format', 'किराया रजिस्टर', 'पीजी का हिसाब', 'హాస్టల్ అద్దె', 'గది అద్దె లెక్కలు')),
    'family': ('ghar-kharch-budget-sheet', 'Free Ghar Kharch Budget Sheet in Excel', 'Free family budget sheet for India: salary, rent, school fees and festivals on one page. Hindi, Telugu or English, also on a phone.',
               ('सैलरी, किराया, स्कूल फ़ीस और त्योहार एक पेज पर।', 'జీతం, అద్దె, స్కూల్ ఫీజు, పండుగలు ఒకే పేజీలో.'),
               ('ghar kharch excel', 'monthly budget india', 'घर का हिसाब', 'घर खर्च', 'ఇంటి ఖర్చులు', 'నెల బడ్జెట్')),
    'medical': ('medical-shop-stock-expiry-sheet', 'Free Medical Shop Stock and Expiry Sheet in Excel', 'Free medical shop sheet: stock, last dates, purchases and udhaar. See what ends soon. Records only. Hindi, Telugu or English.',
                ('किस माल की तारीख खत्म हो रही है, पहले ही दिखता है।', 'ఏ సరుకు తేదీ ముగుస్తుందో ముందే కనిపిస్తుంది.'),
                ('medical shop stock excel', 'expiry date list', 'मेडिकल दुकान का स्टॉक', 'एक्सपायरी लिस्ट', 'మెడికల్ షాప్ స్టాక్', 'ఎక్స్‌పైరీ లిస్ట్')),
    'mobile': ('mobile-repair-job-sheet', 'Free Mobile Repair Job Sheet in Excel', 'Free mobile repair sheet: phone, problem, price, advance and delivery day of every job, plus spare parts. Hindi, Telugu or English.',
               ('कौन-सा फ़ोन कब देना है और कितना पैसा बाकी है।', 'ఏ ఫోన్ ఎప్పుడు ఇవ్వాలి, ఎంత డబ్బు రావాలి.'),
               ('mobile repair job card', 'repair shop register', 'मोबाइल रिपेयर रजिस्टर', 'रिपेयर जॉब कार्ड', 'మొబైల్ రిపేర్ రిజిస్టర్', 'సెల్ షాప్ లెక్కలు')),
    'gym': ('gym-member-fees-sheet', 'Free Gym Member and Fees Sheet in Excel', 'Free gym sheet: members, plans, last day of each plan and fees. See whom to call this week. Hindi, Telugu or English.',
            ('किसका प्लान खत्म हो रहा है, आज ही फ़ोन करें।', 'ఎవరి ప్లాన్ ముగుస్తుందో చూసి ఈ రోజే ఫోన్ చేయండి.'),
            ('gym member list excel', 'gym fees register', 'जिम मेंबर लिस्ट', 'जिम फीस रजिस्टर', 'జిమ్ సభ్యుల లిస్ట్', 'జిమ్ ఫీజు')),
    'cable': ('cable-internet-collection-sheet', 'Free Cable and Internet Collection Sheet in Excel', 'Free collection sheet for cable and internet people: homes, streets, monthly amount and complaints. Hindi, Telugu or English.',
              ('किस गली में कितना पैसा बाकी है, निकलने से पहले देखें।', 'ఏ వీధిలో ఎంత డబ్బు మిగిలిందో వెళ్లే ముందే చూడండి.'),
              ('cable collection excel', 'internet customer list', 'केबल कलेक्शन', 'केबल का हिसाब', 'కేబుల్ కలెక్షన్', 'కేబుల్ బిల్లు లిస్ట్')),
    'dance': ('dance-music-class-fees-sheet', 'Free Dance and Music Class Fees Sheet in Excel', 'Free sheet for dance and music teachers: batches, free seats, monthly fees and costume money. Hindi, Telugu or English.',
              ('बैच, फ़ीस और ड्रेस का पैसा एक ही जगह।', 'బ్యాచ్‌లు, ఫీజు, డ్రెస్ డబ్బు ఒకే చోట.'),
              ('dance class fees excel', 'music class register', 'डांस क्लास फीस', 'संगीत क्लास रजिस्टर', 'డాన్స్ క్లాస్ ఫీజు', 'సంగీతం క్లాస్ లిస్ట్')),
    'driving': ('driving-school-lesson-sheet', 'Free Driving School Lesson and Fees Sheet in Excel', 'Free driving school sheet: lessons left, test days, fees and the last dates of the car papers. Hindi, Telugu or English.',
                ('कितनी क्लास बची हैं और टेस्ट किस दिन है।', 'ఎన్ని క్లాసులు మిగిలాయి, టెస్ట్ ఏ రోజు.'),
                ('driving school register', 'driving class schedule', 'ड्राइविंग स्कूल रजिस्टर', 'ड्राइविंग क्लास', 'డ్రైవింగ్ స్కూల్ రిజిస్టర్', 'డ్రైవింగ్ క్లాసులు')),
    'pickle': ('home-food-pickle-order-sheet', 'Free Pickle and Home Food Order Sheet in Excel', 'Free sheet for home food sellers: orders, parcel numbers, jars in hand and what one jar costs you. Hindi, Telugu or English.',
               ('एक जार असल में कितने का पड़ता है, और कौन सा ऑर्डर भेजना है।', 'ఒక జార్‌కి ఎంత ఖర్చు, ఏ ఆర్డర్ ముందు పంపాలి.'),
               ('pickle business excel', 'home food orders', 'अचार का बिज़नेस', 'घर का खाना ऑर्डर', 'పచ్చళ్ల వ్యాపారం', 'హోమ్ ఫుడ్స్ ఆర్డర్లు')),
}
CALENDAR = ('calendar-2027', 'India 2027 Calendar PDF with Public Holidays, Free', 'Free India 2027 calendar with the public holidays of the central government, in English, Hindi and Telugu. 13 pages in A4 to print.')
CALENDAR_LINES = ('भारत का 2027 कैलेंडर, सरकारी छुट्टियों के साथ।', '2027 భారత్ క్యాలెండర్, ప్రభుత్వ సెలవులతో.')
CALENDAR_WORDS = ('india calendar 2027', '2027 holidays list', 'कैलेंडर 2027', 'सरकारी छुट्टियाँ 2027', 'క్యాలెండర్ 2027', 'సెలవులు 2027')
EXAM = ('exam-study-planner', 'Free Exam Study Planner PDF: Chapters, Mock Tests', 'Free study planner for entrance and government exams: exam page, month, week, chapter list, mock test log and error book. A4 to print.')
EXAM_LINES = ('परीक्षा की तैयारी: अध्याय, हफ़्ते, मॉक टेस्ट और गलतियाँ एक जगह।', 'పరీక్ష ప్రిపరేషన్: చాప్టర్లు, వారం ప్లాన్, మాక్ టెస్టులు, తప్పులు ఒకే చోట.')
EXAM_WORDS = ('exam study plan pdf', 'study timetable for exam', 'पढ़ाई का टाइम टेबल', 'परीक्षा की तैयारी', 'పరీక్ష టైమ్ టేబుల్', 'స్టడీ ప్లాన్')
EXAM_FAQ = (('For which exam is it?', 'For any exam. You write the name, the date and the subjects yourself.'), ('Which language is it in?', 'The printed words are in simple English. Write your own words in any language.'),
            ('Can I print a page more than once?', 'Yes. Print one week page for each week and one chapter list for each subject.'))
START = {'en': ('Tap the button and save the file.', 'On a phone, open it with the free Google Sheets app. On a computer, use Excel or Google Sheets.', 'On the Settings tab choose English, Hindi or Telugu.', 'Look at the Example tab, then type your own rows in the pale blue cells.'),
         'hi': ('बटन दबाएँ और फ़ाइल सेव करें।', 'फ़ोन पर मुफ़्त Google Sheets ऐप से खोलें। कंप्यूटर पर Excel या Google Sheets से।', 'Settings टैब पर अपनी भाषा चुनें।', 'Example टैब देखें, फिर हल्के नीले खानों में अपनी पंक्तियाँ लिखें।'),
         'te': ('బటన్ నొక్కి ఫైల్ సేవ్ చేసుకోండి.', 'ఫోన్‌లో ఉచిత Google Sheets యాప్‌తో తెరవండి. కంప్యూటర్‌లో Excel లేదా Google Sheets తో.', 'Settings ట్యాబ్‌లో మీ భాష ఎంచుకోండి.', 'Example ట్యాబ్ చూడండి, తర్వాత లేత నీలం గడుల్లో మీ వరుసలు రాయండి.')}
FAQ = (('Does it work on a phone?', 'The file is made to open with the free Google Sheets app. Typing long lists is easier on a computer.'),
       ('Do I need Excel?', 'No. Google Sheets is free and opens the same file.'),
       ('What is different in the full workbook?', 'The free file has 30 rows in each list. The full workbook has 300 rows and more and a picture guide as PDF.'),
       ('Does it calculate tax?', 'No. It only keeps your own records and gives no tax, legal or money advice.'))
CALENDAR_FAQ = (('Which holidays are in it?', 'The public holidays on the central government list for 2027. Your state may have other days, and some dates can still be changed.'),
                ('Can I print it for my shop?', 'Yes, print as many copies as you use yourself. Please do not sell it.'))


def facts():
    try:
        return json.loads((sx.ASSETS / 'india' / 'files.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def product_of(models, key):
    """The product of this workbook: buyer and job of its pack name stand in the title. Never a lookalike."""
    row = india_packs.all_packs().get(key)
    wanted = {w for w in f'{row[1]} {row[2]}'.lower().split() if len(w) > 3} if row else None
    return next((m for m in models if wanted and wanted <= set(str(m.get('title', '')).lower().replace('-', ' ').split())), None)


def _said(code, text, tag='p'):
    return f'<{tag} lang="{code}">{sx.e(text)}</{tag}>'


def _button(link, text):
    return f'<a class="button" href="{sx.e(link)}" download>{sx.e(text)}</a>'


def _words(words):
    return '<section class="about-tool"><h2>People also type</h2><p>' + sx.e(' · '.join(words)) + '</p></section>'


def _shop(model, slug):
    if model is None:
        return ''
    return sx.product_card(model, 'topic', 'india-' + slug, 'The full workbook') + f'<p>{sx.e(UPI)}</p>'


def workbook_page(ctx, key, known):
    slug, title, desc, lines, words = PAGES[key]
    url, folder, row = f"{ctx['base']}/india/{slug}/", f'india/{slug}', india_packs.all_packs()[key]
    name = known['files'][0]
    link = sx.copy_asset(ctx, f'india/{name}', f'{folder}/{name}')
    picture = sx.copy_asset(ctx, f'india/{key}.jpg', f'{folder}/sheet.jpg')
    if not link or not picture:
        raise sx.PageProblem(folder, 'file or picture missing')
    steps = ''.join(f'<h3 lang="{code}">{NAMES[code]}</h3><ol lang="{code}">' + ''.join(f'<li>{sx.e(s)}</li>' for s in START[code]) + '</ol>' for code in NAMES)
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="1200" height="630" style="height:auto;aspect-ratio:40/21" alt="{sx.e(title)}, filled with invented rows"><div>' + _said('hi', lines[0]) + _said('te', lines[1])
            + f'<p class="acts">{_button(link, "Download the free Excel file")}</p><p><small>Free, no sign-up. {known["rows"]} rows in each list.</small></p><p>{sx.e(row[4])}</p></div></div>'
            + f'<section class="about-tool"><h2>What is in the file</h2><ul>' + ''.join(f'<li>{sx.e(t)}</li>' for t in known['tabs'])
            + '<li>Dashboard: the month you choose, added up by itself</li></ul><h2>How to start</h2>' + steps + '</section>'
            + _shop(product_of(ctx['models'], key), slug) + _words(words) + sx.faq_html(FAQ))
    work = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': title, 'url': url, 'description': desc, 'image': picture, 'inLanguage': list(NAMES), 'isAccessibleForFree': True}
    sx.write_page(ctx, folder, title, desc, body, [('India', f"{ctx['base']}/india/"), (title, url)], picture, (work, sx.faq_schema(FAQ)))
    ctx['items'].append(dict(kind='india', slug=slug, title=title, line=lines[1], topic='', picture=picture, link=url))
    return url, title, lines, picture


def calendar_page(ctx, known):
    slug, title, desc = CALENDAR
    url, folder = f"{ctx['base']}/india/{slug}/", f'india/{slug}'
    picture = sx.copy_asset(ctx, 'india/india-calendar-2027.jpg', f'{folder}/calendar.jpg')
    links = [sx.copy_asset(ctx, f'india/{name}', f'{folder}/{name}') for name in known['files']]
    if not picture or not all(links):
        raise sx.PageProblem(folder, 'file or picture missing')
    import holidays_2027
    rows = ''.join(f'<tr><td style="white-space:nowrap">{day.day:%d-%m-%Y}</td><td>{day.day:%A}</td><td>{sx.e(day.name)}</td></tr>' for day in holidays_2027.holidays('in', 2027) if day.kind == 'day')
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="1200" height="630" style="height:auto;aspect-ratio:40/21" alt="{sx.e(title)}"><div>' + _said('hi', CALENDAR_LINES[0]) + _said('te', CALENDAR_LINES[1])
            + '<p class="acts">' + ' '.join(_button(link, f'{NAMES[code]} PDF') for code, link in zip(NAMES, links)) + '</p><p><small>13 pages in A4: the year, then one page for each month. Free, no sign-up.</small></p></div></div>'
            + f'<section class="about-tool"><h2>Public holidays of India in 2027</h2><p>From the list of the central government. Your state may have other days.</p><table><tr><th>Date</th><th>Day</th><th>Holiday</th></tr>{rows}</table></section>'
            + _words(CALENDAR_WORDS) + sx.faq_html(CALENDAR_FAQ))
    sx.write_page(ctx, folder, title, desc, body, [('India', f"{ctx['base']}/india/"), (title, url)], picture, (sx.faq_schema(CALENDAR_FAQ),))
    ctx['items'].append(dict(kind='india', slug=slug, title=title, line=CALENDAR_LINES[1], topic='', picture=picture, link=url))
    return url, title, CALENDAR_LINES, picture


def exam_page(ctx, known):
    slug, title, desc = EXAM
    url, folder, name = f"{ctx['base']}/india/{slug}/", f'india/{slug}', known['files'][0]
    link, picture = sx.copy_asset(ctx, f'india/{name}', f'{folder}/{name}'), sx.copy_asset(ctx, 'india/exam.jpg', f'{folder}/pages.jpg')
    if not link or not picture:
        raise sx.PageProblem(folder, 'file or picture missing')
    model = next((m for m in ctx['models'] if {'exam', 'planner'} <= set(str(m.get('title', '')).lower().split())), None)
    body = (f'<div class="sheet"><img src="{sx.e(picture)}" width="1200" height="630" style="height:auto;aspect-ratio:40/21" alt="{sx.e(title)}"><div>' + _said('hi', EXAM_LINES[0]) + _said('te', EXAM_LINES[1])
            + f'<p class="acts">{_button(link, "Download the free PDF")}</p><p><small>{len(known["pages"])} pages to print in A4, in English. Free, no sign-up.</small></p>'
            '<p>Write the exam and its date on the first page, count the weeks, and tick every chapter you have repeated.</p></div></div>'
            '<section class="about-tool"><h2>What is in the file</h2><ul>' + ''.join(f'<li>{sx.e(t)}</li>' for t in known['pages']) + '</ul></section>'
            + (sx.product_card(model, 'topic', 'india-' + slug, 'The full planner') + f'<p>{sx.e(UPI)}</p>' if model else '') + _words(EXAM_WORDS) + sx.faq_html(EXAM_FAQ))
    sx.write_page(ctx, folder, title, desc, body, [('India', f"{ctx['base']}/india/"), (title, url)], picture, (sx.faq_schema(EXAM_FAQ),))
    ctx['items'].append(dict(kind='india', slug=slug, title=title, line=EXAM_LINES[1], topic='', picture=picture, link=url))
    return url, title, EXAM_LINES, picture


def build_pages(ctx):
    known, made = facts(), []
    if 'calendar' in known and f'india/{CALENDAR[0]}' not in ctx['skip']:
        made.append(calendar_page(ctx, known['calendar']))
    made += [workbook_page(ctx, key, known[key]) for key in PAGES if key in known and f'india/{PAGES[key][0]}' not in ctx['skip']]
    if 'exam' in known and f'india/{EXAM[0]}' not in ctx['skip']:
        made.append(exam_page(ctx, known['exam']))
    if not made or 'india' in ctx['skip']:
        return []
    base = ctx['base']
    tiles = ''.join(f'<article><a href="{sx.e(url)}"><img src="{sx.e(picture)}" width="600" height="315" style="height:auto;aspect-ratio:40/21" loading="lazy" alt="{sx.e(title)}"><h2>{sx.e(title)}</h2></a>'
                    + _said('hi', lines[0]) + _said('te', lines[1]) + '</article>' for url, title, lines, picture in made)
    others = [m for key in india_packs.all_packs() if key not in PAGES for m in [product_of(ctx['models'], key)] if m]
    body = ('<p>Sheets for shops, teachers, tailors, housing societies and homes in India. Every file speaks English, Hindi and Telugu: choose the language once on the Settings tab.</p>'
            + _said('hi', 'मुफ़्त फ़ाइलें: फ़ोन पर Google Sheets में खुलती हैं।') + _said('te', 'ఉచిత ఫైళ్లు: ఫోన్‌లో Google Sheets తో తెరుచుకుంటాయి.')
            + f'<section class="cards tiles">{tiles}</section>'
            + ('<section class="about-tool"><h2>More workbooks in the shop</h2><ul>' + ''.join(f'<li><a href="{sx.e(m["url"])}">{sx.e(m["title"])}</a></li>' for m in others) + f'</ul><p>{sx.e(UPI)}</p></section>' if others else ''))
    items = {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': title, 'url': url} for n, (url, title, _l, _p) in enumerate(made, 1)]}
    hub = sx.write_page(ctx, 'india', 'Free Excel Sheets for India in Hindi and Telugu', 'Free sheets for kirana shops, tuition teachers, tailors, societies and homes, and a 2027 India calendar. English, Hindi and Telugu.',
                        body, [('India', f'{base}/india/')], made[0][3], (items,))
    return [hub] + [url for url, _t, _l, _p in made]
