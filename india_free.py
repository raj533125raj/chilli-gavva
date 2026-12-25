"""V4-E-1: the free files for India, made once on a Mac with a browser (python india_free.py) and kept in site_assets/india/.

BOOKS        the workbooks that have a free edition: the same file with 30 rows in each list, in three languages
CALENDAR     the India 2027 calendar in English, Hindi and Telugu: the year, then twelve months with the public holidays
make()       writes the workbooks, a picture for each, the three calendars and files.json (what each free file really holds)
The robot's computer has no browser: it only copies these files (india_pages.py).
"""
from __future__ import annotations

import calendar
import datetime as dt
import html
import io
import json
import sys
import tempfile
from pathlib import Path

import india_kit as kit

STORE = Path(__file__).resolve().parent / 'site_assets' / 'india'
DAY = dt.date(2026, 12, 24)                               # the sample day of every free file: same day = same bytes
BOOKS = ('kirana', 'billbook', 'tuition', 'society', 'tailor', 'tiffin', 'hostel', 'family', 'medical', 'mobile', 'gym', 'cable', 'dance', 'driving', 'pickle')
ROWS = 30
NOTE = 'Free edition: 30 rows in each list. The full workbook has 300 rows and more.'
YEAR = 2027
CALENDAR = {'en': 'india-calendar-2027-english-A4.pdf', 'hi': 'india-calendar-2027-hindi-A4.pdf', 'te': 'india-calendar-2027-telugu-A4.pdf'}
LANGUAGE_NAMES = {'en': 'English', 'hi': 'हिन्दी', 'te': 'తెలుగు'}
SAYS = {'title': {'en': 'India 2027 Calendar', 'hi': 'भारत कैलेंडर 2027', 'te': 'భారత్ క్యాలెండర్ 2027'},
        'list': {'en': 'Public holidays', 'hi': 'सरकारी छुट्टियाँ', 'te': 'ప్రభుత్వ సెలవులు'},
        'notes': {'en': 'Notes', 'hi': 'नोट', 'te': 'గమనికలు'},
        'mark': {'en': 'Free to print, not for sale', 'hi': 'मुफ़्त छापें, बेचने के लिए नहीं', 'te': 'ఉచితంగా ప్రింట్ చేసుకోండి, అమ్మడానికి కాదు'},
        'rule': {'en': 'Central government list for 2027. Your state may have other days: write them in.', 'hi': 'केंद्र सरकार की 2027 की सूची। आपके राज्य में दूसरे दिन भी हो सकते हैं: उन्हें लिख लें।',
                 'te': 'కేంద్ర ప్రభుత్వ 2027 జాబితా. మీ రాష్ట్రంలో వేరే రోజులు కూడా ఉండవచ్చు: అవి రాసుకోండి.'}}


def book(key):
    """The free edition: 30 rows, and one line on Start Here that says so."""
    import india_books
    spec = dict(india_books.spec_of(key))
    spec['steps'] = list(spec['steps']) + [NOTE]
    return kit.Book(spec, DAY, free=True)


def name_of(key):
    import india_packs
    row = india_packs.all_packs()[key]
    return 'free-' + '-'.join(f'{row[1]} {row[2]}'.lower().replace(' and ', ' ').split()) + '-30-rows.xlsx'


def holidays():
    import holidays_2027
    out = {}
    for day in holidays_2027.holidays('in', YEAR):
        if day.kind == 'day':
            out.setdefault(day.day, []).append(day.name)
    return out


def _word(text, language):
    return kit.translate(text, language) or text


DAYS = ('Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday')
SHORT = {'en': [d[:3] for d in DAYS], 'hi': ['रवि', 'सोम', 'मंगल', 'बुध', 'गुरु', 'शुक्र', 'शनि'], 'te': ['ఆది', 'సోమ', 'మంగళ', 'బుధ', 'గురు', 'శుక్ర', 'శని']}
TINY = {'en': 'SMTWTFS', 'te': ['ఆ', 'సో', 'మం', 'బు', 'గు', 'శు', 'శ']}
CALENDAR_CSS = '''@page{size:A4;margin:0}.p{width:794px;height:1121px;padding:34px 40px;position:relative;overflow:hidden;break-after:page}h1{font-size:34px;margin:0 0 4px;color:#0F5C53;line-height:1.3}
p{font-size:13.5px;margin:0 0 12px;color:#46535E}table{border-collapse:collapse;width:100%;table-layout:fixed}.y{display:grid;grid-template-columns:repeat(3,1fr);gap:14px 20px}.y h2{font-size:16px;margin:0 0 3px;color:#0F5C53}
.y td,.y th{font-size:11.5px;text-align:center;padding:2.2px 0}.y th{color:#66727C;font-weight:600;font-size:10px}.h{color:#B3261E;font-weight:700}.s{color:#B3261E}.l{columns:2;column-gap:26px;margin-top:14px;font-size:13px;line-height:1.75}
.l div{break-inside:avoid;border-bottom:1px solid #E1E6EA}.l b{display:inline-block;width:92px;color:#B3261E}.m td{border:1px solid #C9D1D8;height:122px;vertical-align:top;padding:7px;font-size:21px;font-weight:600}
.m th{background:#0F5C53;color:#fff;font-size:15px;padding:8px 0}.m small{display:block;font-size:12.5px;line-height:1.3;color:#B3261E;font-weight:600;margin-top:4px}.n{margin-top:16px;font-size:15px;color:#46535E}.n i{display:block;border-bottom:1px solid #C9D1D8;height:30px}
.f{position:absolute;bottom:18px;left:40px;right:40px;font-size:11px;color:#66727C}'''


def _month(month, days, language, small):
    rows = ''
    for week in calendar.Calendar(6).monthdayscalendar(YEAR, month):
        rows += '<tr>'
        for at, number in enumerate(week):
            names = days.get(dt.date(YEAR, month, number), []) if number else []
            kind = ' class="h"' if names else ' class="s"' if at == 0 else ''
            under = '' if small or not names else '<small>' + '<br>'.join(html.escape(_word(n, language)) for n in names) + '</small>'
            rows += f'<td{kind}>{number or ""}{under}</td>'
        rows += '</tr>'
    heads = ''.join(f'<th>{d}</th>' for d in (TINY.get(language, SHORT[language]) if small else SHORT[language]))
    return f'<table{"" if small else " class=m"}><tr>{heads}</tr>{rows}</table>'


def calendar_pages(language):
    """The 13 pages as one web page for the browser."""
    days, e = holidays(), html.escape
    months = [_word(calendar.month_name[m], language) for m in range(1, 13)]
    foot = f'<div class="f">{e(SAYS["mark"][language])}</div>'
    listed = ''.join(f'<div><b>{day:%d-%m-%Y}</b>{e(", ".join(_word(n, language) for n in names))}</div>' for day, names in sorted(days.items()))
    out = (f'<section class="p"><h1>{e(SAYS["title"][language])}</h1><p>{e(SAYS["rule"][language])}</p><div class="y">'
           + ''.join(f'<div><h2>{e(name)}</h2>{_month(m, days, language, True)}</div>' for m, name in enumerate(months, 1))
           + f'</div><div class="l">{listed}</div>{foot}</section>')
    for m, name in enumerate(months, 1):
        out += (f'<section class="p"><h1>{e(name)} {YEAR}</h1><p>{e(SAYS["title"][language])}</p>{_month(m, days, language, False)}'
                f'<div class="n">{e(SAYS["notes"][language])}{"<i></i>" * (3 if len(calendar.Calendar(6).monthdayscalendar(YEAR, m)) == 6 else 6)}</div>{foot}</section>')
    return out


EXAM = 'free-exam-study-planner-A4.pdf'
EXAM_PAGES = ('My exam on one page', 'From today to the exam', 'Month plan', 'Study week', 'Chapter list', 'Repeat rounds', 'Mock test log', 'Error book')


def exam(path):
    """Eight pages of the exam planners (india_study) as a free PDF, English."""
    import india_study
    from pdf_book import Book
    found = {title: (group, title, node, sub) for group, title, node, sub in india_study.pages('entrance')}
    out = Book('A4', 'Free Exam Study Planner', 'ocean')
    for title in EXAM_PAGES:
        group, _t, node, sub = found[title]
        out.layout(title, node, sub, group, group=group)
    return out.save(str(path), 'Free planner', 'You write the name and the date of your exam.', [f'{len(EXAM_PAGES)} pages to print', 'Print the week page once for every week'], subject='Free study planner')


def save_picture(png, path, limit=150_000, width=None):
    """A light JPEG of a drawn picture."""
    from PIL import Image
    picture = Image.open(png).convert('RGB')
    if width and picture.width != width:
        picture = picture.resize((width, round(picture.height * width / picture.width)), Image.LANCZOS)
    for quality in (88, 82, 76, 70, 62, 54):
        data = io.BytesIO()
        picture.save(data, 'JPEG', quality=quality, optimize=True, progressive=True)
        if data.tell() <= limit:
            break
    Path(path).write_bytes(data.getvalue())
    return data.tell()


def make(keys=()):
    import india_art
    import india_draw
    STORE.mkdir(parents=True, exist_ok=True)
    marks = STORE / 'files.json'
    known = json.loads(marks.read_text(encoding='utf-8')) if marks.is_file() else {}
    with tempfile.TemporaryDirectory(prefix='india-free-') as temp:
        for key in keys or BOOKS + ('calendar', 'exam'):
            if key == 'calendar':
                for language, name in CALENDAR.items():
                    path = india_draw.pdf(india_draw.page(calendar_pages(language), CALENDAR_CSS), STORE / name)
                    print(name, path.stat().st_size // 1024, 'KB', flush=True)
                png = india_art.calendar_wide(Path(temp) / 'calendar.png')
                save_picture(png, STORE / 'india-calendar-2027.jpg')
                known['calendar'] = {'files': list(CALENDAR.values()), 'pages': 13, 'holidays': sum(map(len, holidays().values()))}
                continue
            if key == 'exam':
                known['exam'] = {'files': [EXAM], 'pages': list(EXAM_PAGES)}
                exam(STORE / EXAM)
                save_picture(india_art.exam_wide(Path(temp) / 'exam.png'), STORE / 'exam.jpg')
                print(EXAM, (STORE / EXAM).stat().st_size // 1024, 'KB', flush=True)
                continue
            made, name = book(key), name_of(key)
            kit.build(made, STORE, name[:-5], guide=False, csv_copies=False)
            png = india_art.wide(key, Path(temp) / f'{key}.png')
            size = save_picture(png, STORE / f'{key}.jpg')
            known[key] = {'files': [name], 'tabs': [t.name for t in made.tabs], 'rows': ROWS}
            print(name, (STORE / name).stat().st_size // 1024, 'KB, picture', size // 1024, 'KB', flush=True)
    marks.write_text(json.dumps(dict(sorted(known.items())), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    make(tuple(sys.argv[1:]))
