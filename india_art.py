"""V4-E, V4-F: pictures for India: big words in Telugu, Hindi or English beside the real sheet. Drawn by a browser (india_draw).

sheet_html(key, language, tab, ...)  the filled workbook tab, invented rows, as in the buyer's file
wide(key, path)                      1200 x 630, for the page of the site and for link previews
square(key, language, path, ...)     1080 x 1080, to forward
"""
from __future__ import annotations

import html
import tempfile
from functools import lru_cache
from pathlib import Path

import india_draw
import india_kit as kit

EXAMPLE = {'en': 'Example with invented names', 'hi': 'उदाहरण: नाम बनाए हुए हैं', 'te': 'ఉదాహరణ: కల్పిత పేర్లు'}
FREE = {'en': 'Free file', 'hi': 'मुफ़्त फ़ाइल', 'te': 'ఉచిత ఫైల్'}
PHONE = {'en': 'Works on a phone with Google Sheets', 'hi': 'फ़ोन पर भी चलती है (Google Sheets)', 'te': 'ఫోన్‌లో కూడా పని చేస్తుంది (Google Sheets)'}
# key: the big words of each language
TITLES = {
    'kirana': {'en': 'Udhaar, sales and stock in one sheet', 'hi': 'उधार, बिक्री और स्टॉक एक ही शीट में', 'te': 'ఉద్దర, అమ్మకాలు, స్టాక్ ఒకే షీట్‌లో'},
    'billbook': {'en': 'Which bills are not paid yet?', 'hi': 'किस बिल का पैसा बाकी है?', 'te': 'ఏ బిల్లు డబ్బు ఇంకా రాలేదు?'},
    'tuition': {'en': 'Who has not paid this month?', 'hi': 'इस महीने किसकी फ़ीस बाकी है?', 'te': 'ఈ నెల ఫీజు ఎవరు ఇవ్వలేదు?'},
    'society': {'en': 'Maintenance: who paid, where it went', 'hi': 'मेंटेनेंस: किसने दिया, कहाँ खर्च हुआ', 'te': 'మెయింటెనెన్స్: ఎవరు ఇచ్చారు, ఎక్కడ ఖర్చయింది'},
    'tailor': {'en': 'Measurements and delivery days together', 'hi': 'नाप और डिलीवरी की तारीख एक साथ', 'te': 'కొలతలు, డెలివరీ తేదీ ఒకే చోట'},
    'tiffin': {'en': 'How many meals this month?', 'hi': 'इस महीने कितने टिफ़िन हुए?', 'te': 'ఈ నెల ఎన్ని భోజనాలు?'},
    'hostel': {'en': 'Room rent, deposit and electricity', 'hi': 'कमरे का किराया, डिपॉज़िट और बिजली', 'te': 'గది అద్దె, డిపాజిట్, కరెంటు'},
    'family': {'en': 'Salary, rent, festivals on one page', 'hi': 'सैलरी, किराया, त्योहार एक पेज पर', 'te': 'జీతం, అద్దె, పండుగలు ఒకే పేజీలో'},
    'medical': {'en': 'What ends soon, and what to buy', 'hi': 'किसकी तारीख खत्म हो रही है?', 'te': 'ఏ సరుకు తేదీ ముగుస్తోంది?'},
    'mobile': {'en': 'Which phone is ready, who has to pay?', 'hi': 'कौन-सा फ़ोन तैयार है?', 'te': 'ఏ ఫోన్ రెడీ అయింది?'},
    'gym': {'en': 'Whose plan ends this week?', 'hi': 'इस हफ़्ते किसका प्लान खत्म?', 'te': 'ఈ వారం ఎవరి ప్లాన్ ముగుస్తోంది?'},
    'cable': {'en': 'Which homes still have to pay?', 'hi': 'किस घर से पैसा आना बाकी है?', 'te': 'ఏ ఇళ్ల నుండి డబ్బు రావాలి?'},
    'dance': {'en': 'Batches, fees and costume money', 'hi': 'बैच, फ़ीस और ड्रेस का पैसा', 'te': 'బ్యాచ్‌లు, ఫీజు, డ్రెస్ డబ్బు'},
    'driving': {'en': 'Lessons left and test days', 'hi': 'बची क्लास और टेस्ट के दिन', 'te': 'మిగిలిన క్లాసులు, టెస్ట్ రోజులు'},
    'pickle': {'en': 'Orders to send, jars in hand', 'hi': 'कौन-सा ऑर्डर भेजना बाकी है?', 'te': 'ఏ ఆర్డర్ పంపాలి?'},
}


@lru_cache(maxsize=4)
def _file(key):
    import india_books
    from india_free import DAY
    book = india_books.book(key, DAY)
    folder = tempfile.TemporaryDirectory(prefix='india-art-')
    kit.build(book, folder.name, key, guide=False, csv_copies=False)
    return book, folder


def opened(key, language):
    book, folder = _file(key)
    return book, kit.open_filled(Path(folder.name) / f'{key}.xlsx', book, language)


def sheet_html(key, language, wide, high, tab=None, rows=None, cols=None, first_row=1):
    """(html, height) of one filled tab, scaled to the given width and cut at the given height."""
    book, workbook = opened(key, language)
    name = tab or kit.example_tab_of(book).name
    rows = rows or 14
    while True:                                          # whole rows only
        body, w, h = india_draw.sheet(workbook, name, rows=rows, first_row=first_row, cols=cols, tabs=False, headings=False)
        scale = wide / w
        if h * scale <= high + 2 or rows < 5:
            break
        rows -= 1
    high = min(high, h * scale)
    return f'<div class="shot" style="width:{wide:.0f}px;height:{high:.0f}px"><div style="zoom:{scale:.4f}">{body}</div></div>', high


CSS = '''.shot{overflow:hidden;background:#fff;border:1px solid #C9D1D8;border-radius:10px;box-shadow:0 10px 30px #0003}.card{position:relative;overflow:hidden;color:#fff}
.small{font-weight:600}.tag{display:inline-block;background:#FFD54A;color:#1F2933;border-radius:99px;font-weight:800;padding:.18em .8em}'''


def wide(key, path):
    """English big, Hindi and Telugu under it, the sheet on the right."""
    import india_books
    e, words, colour = html.escape, TITLES[key], india_books.spec_of(key).get('accent', '#0F766E')
    shot, high = sheet_html(key, 'en', 640, 500, tab='Dashboard', rows=20, cols=6)
    body = (f'<div class="card" style="width:1200px;height:630px;background:{colour}"><div style="position:absolute;left:48px;top:44px;width:440px"><span class="tag" style="font-size:22px">{e(FREE["en"])}</span>'
            f'<div style="font-size:46px;font-weight:800;line-height:1.15;margin:20px 0 22px">{e(words["en"])}</div><div style="font-size:27px;line-height:1.45;font-weight:600">{e(words["hi"])}</div>'
            f'<div style="font-size:27px;line-height:1.45;font-weight:600;margin-top:12px">{e(words["te"])}</div></div>'
            f'<div style="position:absolute;right:36px;top:{(600 - high) / 2:.0f}px">{shot}</div><div style="position:absolute;right:40px;bottom:14px;font-size:17px">{e(EXAMPLE["en"])}</div></div>')
    return india_draw.shoot(india_draw.page(body, india_draw.SHEET_CSS + CSS), path, 1200, 630)


def calendar_wide(path):
    import india_free as free
    page = free.calendar_pages('te').split('</section>')
    shots = ''.join(f'<div class="shot" style="position:absolute;right:{right}px;top:40px;width:330px;height:466px"><div style="zoom:.4156">{page[n]}</section></div></div>' for right, n in ((36, 10), (386, 0)))
    e, says = html.escape, free.SAYS['title']
    body = (f'<div class="card" style="width:1200px;height:630px;background:#0F5C53"><div style="position:absolute;left:44px;top:44px;width:420px"><span class="tag" style="font-size:22px">Free PDF</span>'
            f'<div style="font-size:50px;font-weight:800;line-height:1.15;margin:20px 0">{e(says["en"])}</div><div style="font-size:29px;line-height:1.5;font-weight:600">{e(says["hi"])}<br>{e(says["te"])}</div></div>'
            f'<div style="color:#1F2933">{shots}</div><div style="position:absolute;right:40px;bottom:34px;font-size:21px;font-weight:600">13 pages A4 · English, हिन्दी, తెలుగు</div></div>')
    css = CSS + free.CALENDAR_CSS.replace('@page{size:A4;margin:0}', '').replace('table{', '.p table{')
    return india_draw.shoot(india_draw.page(body, css), path, 1200, 630)


def _pdf_shots(path, numbers, folder, dpi=90):
    """Pages of a PDF as pictures for the browser (pdftoppm)."""
    import subprocess
    out = []
    for number in numbers:
        name = Path(folder) / f'page-{number}'
        subprocess.run(['pdftoppm', '-r', str(dpi), '-png', '-singlefile', '-f', str(number), '-l', str(number), str(path), str(name)], check=True, timeout=60)
        out.append(name.with_suffix('.png').as_uri())
    return out


EXAM_TITLE = {'en': 'One plan until the exam day', 'hi': 'परीक्षा तक का पूरा प्लान', 'te': 'పరీక్ష రోజు వరకు ఒకే ప్లాన్'}


def exam_wide(path):
    import india_free as free
    with tempfile.TemporaryDirectory(prefix='india-exam-') as temp:
        shots = _pdf_shots(free.STORE / free.EXAM, (6, 7), temp)
        pictures = ''.join(f'<div class="shot" style="position:absolute;right:{r}px;top:56px"><img src="{u}" style="width:340px;display:block"></div>' for r, u in zip((396, 36), shots))
        e = html.escape
        body = (f'<div class="card" style="width:1200px;height:630px;background:#005A73"><div style="position:absolute;left:44px;top:44px;width:400px"><span class="tag" style="font-size:22px">Free PDF</span>'
                f'<div style="font-size:46px;font-weight:800;line-height:1.15;margin:20px 0">{e(EXAM_TITLE["en"])}</div><div style="font-size:28px;line-height:1.5;font-weight:600">{e(EXAM_TITLE["hi"])}<br>{e(EXAM_TITLE["te"])}</div></div>{pictures}</div>')
        return india_draw.shoot(india_draw.page(body, CSS), path, 1200, 630)


SQUARES = {   # person: (workbook or 'exam', {language: big words}, {language: small words}, tab of the first and the second picture)
    'shop': ('kirana', {'te': 'ఉద్దర ఎవరు ఎంత ఇవ్వాలి?', 'hi': 'किसका कितना उधार बाकी है?'}, {'te': 'అమ్మకాలు, ఉద్దర, స్టాక్: ఒకే షీట్‌లో', 'hi': 'बिक्री, उधार, स्टॉक: एक ही शीट में'}, 'list', 'top'),
    'teacher': ('tuition', {'te': 'ఈ నెల ఫీజు ఎవరు ఇవ్వలేదు?', 'hi': 'इस महीने किसकी फ़ीस बाकी है?'}, {'te': 'ఫీజు, హాజరు, మార్కులు: ఒకే షీట్‌లో', 'hi': 'फ़ीस, हाज़िरी, नंबर: एक ही शीट में'}, 'list', 'top'),
    'tailor': ('tailor', {'te': 'ఈ వారం ఏ బట్టలు ఇవ్వాలి?', 'hi': 'इस हफ़्ते कौन-से कपड़े देने हैं?'}, {'te': 'కొలతలు, ఆర్డర్లు, డెలివరీ తేదీ: ఒకే చోట', 'hi': 'नाप, ऑर्डर, डिलीवरी: एक ही जगह'}, 'list', 'top'),
    'society': ('society', {'te': 'మెయింటెనెన్స్ ఎవరు ఇవ్వాలి?', 'hi': 'मेंटेनेंस किसका बाकी है?'}, {'te': 'వసూళ్లు, ఖర్చులు: అందరికీ కనిపించేలా', 'hi': 'जमा और खर्च: सबके सामने साफ़'}, 'list', 'top'),
    'student': ('exam', {'te': 'పరీక్షకు ఇంకా ఎన్ని చాప్టర్లు?', 'hi': 'परीक्षा तक कितने अध्याय बाकी?'}, {'te': 'నెల, వారం, మాక్ టెస్టులు, తప్పులు: 8 పేజీలు', 'hi': 'महीना, हफ़्ता, मॉक टेस्ट, गलतियाँ: 8 पेज'}, (6, 8), (5, 9)),
    'parent': ('family', {'te': 'ఈ నెల డబ్బు ఎక్కడికి పోయింది?', 'hi': 'इस महीने पैसा कहाँ गया?'}, {'te': 'జీతం, అద్దె, స్కూల్ ఫీజు, పండుగలు', 'hi': 'सैलरी, किराया, स्कूल फ़ीस, त्योहार'}, 'Spending', 'top'),
    'bills': ('billbook', {'te': 'ఏ బిల్లు డబ్బు ఇంకా రాలేదు?', 'hi': 'किस बिल का पैसा नहीं आया?'}, {'te': 'బిల్లులు, వచ్చిన డబ్బు, బాకీ', 'hi': 'बिल, आया पैसा, बाकी'}, 'list', 'top'),
    'tiffin': ('tiffin', {'te': 'ఈ నెల ఎన్ని భోజనాలు పంపాం?', 'hi': 'इस महीने कितने टिफ़िन गए?'}, {'te': 'వద్దన్న రోజులు కూడా లెక్కలో', 'hi': 'बंद दिनों का भी हिसाब'}, 'list', 'top'),
    'hostel': ('hostel', {'te': 'ఈ నెల అద్దె ఎవరు ఇవ్వాలి?', 'hi': 'इस महीने किराया किसका बाकी?'}, {'te': 'గదులు, అద్దె, డిపాజిట్, కరెంటు', 'hi': 'कमरे, किराया, डिपॉज़िट, बिजली'}, 'list', 'top'),
    'medical': ('medical', {'te': 'ఏ సరుకు తేదీ ముగుస్తోంది?', 'hi': 'किस माल की तारीख खत्म हो रही है?'}, {'te': 'స్టాక్, చివరి తేదీ, ఉద్దర', 'hi': 'स्टॉक, आखिरी तारीख, उधार'}, 'list', 'top'),
    'mobile': ('mobile', {'te': 'ఏ ఫోన్ ఈ రోజు ఇవ్వాలి?', 'hi': 'आज कौन-सा फ़ोन देना है?'}, {'te': 'రిపేర్లు, అడ్వాన్స్, స్పేర్ పార్ట్‌లు', 'hi': 'रिपेयर, एडवांस, स्पेयर पार्ट'}, 'list', 'top'),
    'gym': ('gym', {'te': 'ఎవరి జిమ్ ప్లాన్ ముగిసింది?', 'hi': 'किसका जिम प्लान खत्म हुआ?'}, {'te': 'ఎవరికి ఫోన్ చేయాలో అదే చూపిస్తుంది', 'hi': 'किसे फ़ोन करना है, खुद दिखाता है'}, 'list', 'top'),
    'cable': ('cable', {'te': 'ఏ ఇళ్లు ఇంకా డబ్బు ఇవ్వాలి?', 'hi': 'किस घर से पैसा आना बाकी है?'}, {'te': 'ఇళ్లు, వీధులు, ఫిర్యాదులు', 'hi': 'घर, गलियाँ, शिकायतें'}, 'list', 'top'),
    'dance': ('dance', {'te': 'డాన్స్ ఫీజు ఎవరు ఇవ్వలేదు?', 'hi': 'डांस क्लास की फ़ीस किसकी बाकी?'}, {'te': 'బ్యాచ్‌లు, ఫీజు, డ్రెస్ డబ్బు', 'hi': 'बैच, फ़ीस, ड्रेस का पैसा'}, 'list', 'top'),
    'driving': ('driving', {'te': 'తర్వాతి డ్రైవింగ్ టెస్ట్ ఎవరిది?', 'hi': 'अगला ड्राइविंग टेस्ट किसका?'}, {'te': 'క్లాసులు, ఫీజు, కారు కాగితాలు', 'hi': 'क्लास, फ़ीस, गाड़ी के काग़ज़'}, 'list', 'top'),
    'pickle': ('pickle', {'te': 'ఏ ఆర్డర్ ముందు పంపాలి?', 'hi': 'पहले कौन-सा ऑर्डर भेजना है?'}, {'te': 'పచ్చళ్లు, పొడులు, పార్సిల్ నంబర్లు', 'hi': 'अचार, पाउडर, पार्सल नंबर'}, 'list', 'top'),
}


def square(person, language, path, temp):
    """1080 x 1080: the question in big letters, the real sheet, 'free file'. Telugu shows the list of the Dashboard, Hindi its totals."""
    import india_books
    e, (key, big, small, first, second) = html.escape, SQUARES[person]
    choice = first if language == 'te' else second
    colour = '#005A73' if key == 'exam' else india_books.spec_of(key).get('accent', '#0F766E')
    if key == 'exam':
        import india_free as free
        shots = _pdf_shots(free.STORE / free.EXAM, choice, temp, 110)
        shot = ''.join(f'<div class="shot" style="display:inline-block;margin:0 14px"><img src="{u}" style="width:430px;display:block;height:590px;object-fit:cover;object-position:top"></div>' for u in shots)
        high = 600
    else:
        start = kit.dashboard_layout(opened(key, language)[0])['top']          # the row of the list 'who has to pay'
        view = {'list': dict(tab='Dashboard', first_row=start, rows=12), 'top': dict(tab='Dashboard', rows=start - 4)}.get(choice, dict(tab=choice, rows=13))
        shot, high = sheet_html(key, language, 984, 600, cols=5 if choice == 'list' and key != 'tailor' else 6, **view)
    note = FREE[language] + (' · PDF' if key == 'exam' else ' · Excel, Google Sheets')
    body = (f'<div class="card" style="width:1080px;height:1080px;background:{colour}"><div style="padding:46px 48px 0"><div style="font-size:76px;font-weight:800;line-height:1.28;text-wrap:balance">{e(big[language])}</div>'
            f'<div style="font-size:39px;font-weight:600;line-height:1.4;margin-top:{30 if language == "te" else 14}px">{e(small[language])}</div></div>'
            f'<div style="position:absolute;left:{34 if key == "exam" else 48}px;top:{max(330, 645 - high / 2):.0f}px;color:#1F2933;white-space:nowrap">{shot}</div>'
            f'<div style="position:absolute;left:48px;bottom:32px"><span class="tag" style="font-size:36px">{e(note)}</span></div>'
            + ('' if key == 'exam' else f'<div style="position:absolute;right:48px;bottom:44px;font-size:23px">{e(EXAMPLE[language])}</div>') + '</div>')
    return india_draw.shoot(india_draw.page(body, india_draw.SHEET_CSS + CSS), path, 1080, 1080)


FORWARD = Path(__file__).resolve().parent / 'site_assets' / 'india' / 'forward'


def make_squares(people=()):
    from india_free import save_picture
    FORWARD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='india-square-') as temp:
        for person in people or SQUARES:
            for language in ('te', 'hi'):
                size = save_picture(square(person, language, Path(temp) / 's.png', temp), FORWARD / f'{person}-{language}.jpg', 200_000)
                print(person, language, size // 1024, 'KB', flush=True)


if __name__ == '__main__':
    import sys
    make_squares(tuple(sys.argv[1:]))
