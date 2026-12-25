"""V4-B-3: docs/V4-WORDS-CHECK.md and its picture: the 60 most important words, for a native reader to correct.

Run on a Mac with a browser: python india_words.py. The words come from specs/india/words/, so a correction there is all it needs.
"""
from __future__ import annotations

import html
from pathlib import Path

import india_draw
import india_kit

HERE = Path(__file__).resolve().parent
CHECK = ['Settings', 'Dashboard', 'Month', 'Date', 'Name', 'Phone', 'Customer', 'Amount', 'Balance', 'Paid', 'Paid By', 'Paid Now', 'Cash', 'Sales', 'Purchases', 'Expenses',
         'Left', 'Share', 'Notes', 'Status', 'Total', 'Quantity', 'Rate', 'Item', 'Unit', 'Supplier', 'Limit', 'Over The Limit', 'BUY', 'Udhaar still to come', 'Items to buy now',
         'Student', 'Class', 'Fee', 'Fees', 'Joined', 'Present', 'Absent', 'Flat', 'Owner', 'Maintenance', 'Room', 'Rent', 'Deposit', 'Order No', 'Delivery Date', 'Ready', 'Given', 'Booked',
         'Cancelled', 'Trip', 'Litres', 'Milk Money', 'Advances', 'Season', 'Seeds', 'Wage', 'Days Off', 'Guests', 'Receipt No', 'Gift', 'Village', 'Morning', 'Evening', 'Late', 'Bill No', 'Salary',
         'Electricity', 'Transport', 'Pending', 'Done', 'Due', 'Staff', 'Farmer', 'Family', 'Donation', 'Collected', 'Chest', 'Waist', 'Length', 'Sleeve', 'Shoulder']


def chosen(count=60):
    """The first words of the list above that the workbooks really use."""
    hindi, telugu = india_kit.words('hi'), india_kit.words('te')
    return [(w, hindi[w], telugu[w]) for w in CHECK if w in hindi and w in telugu][:count]


def markdown(rows):
    lines = ['# 60 words to check (Telugu and Hindi)', '',
             'Ee list lo thappu unna padham number matrame pampandi, ila: `12 telugu = kotha padham`. Correct ga unte emi rayakkarledu.',
             'Time: about five minutes. Nobody who grew up with the language has checked these words yet.', '',
             '![60 words](v4-pictures/words-check.png)', '', '| No | English | తెలుగు | हिन्दी |', '| --- | --- | --- | --- |']
    lines += [f'| {n} | {en} | {te} | {hi} |' for n, (en, hi, te) in enumerate(rows, 1)]
    return '\n'.join(lines + ['', 'All words: specs/india/words/te.txt and specs/india/words/hi.txt (one line each: `English => word`).', ''])


def picture(rows, path):
    half, e = (len(rows) + 1) // 2, html.escape
    tables = ''
    for start in (0, half):
        tables += '<table><tr><th></th><th>English</th><th>తెలుగు</th><th>हिन्दी</th></tr>' + ''.join(
            f'<tr><td class="n">{n}</td><td>{e(en)}</td><td class="b">{e(te)}</td><td class="b">{e(hi)}</td></tr>'
            for n, (en, hi, te) in enumerate(rows[start:start + half], start + 1)) + '</table>'
    css = ('body{padding:24px}h1{font-size:30px;margin:0 0 14px}.g{display:flex;gap:22px}table{border-collapse:collapse;flex:1}td,th{border-bottom:1px solid #D3DAE0;padding:7px 8px;font-size:19px;text-align:left}'
           'th{background:#0F766E;color:#fff}.b{font-size:22px;font-weight:600}.n{color:#66727C;width:34px}')
    return india_draw.shoot(india_draw.page(f'<h1>60 words: please mark the wrong ones</h1><div class="g">{tables}</div>', css), path, 1400, 130 + half * 48 + 48)


if __name__ == '__main__':
    words = chosen()
    (HERE / 'docs/V4-WORDS-CHECK.md').write_text(markdown(words), encoding='utf-8')
    picture(words, HERE / 'docs/v4-pictures/words-check.png')
    print(len(words), 'words')
