"""U2-K: 12 invented clients from the first message to the end, through the real /order route. Writes docs/u2-drill.md with every
message the owner would send. Run: python -m tests.u2_drill (no test: it builds about 15 orders)."""
import concurrent.futures as cf
import datetime as dt
import re
import sys
from pathlib import Path

import order_desk
import order_words
from tests.u2_fake_chat import Chat

DOC = Path(__file__).resolve().parent.parent / 'docs' / 'u2-drill.md'
RESUME = ('My name is Nora Fields. I live in Leeds. Phone 555-0150, name@example.com\nI worked as a receptionist at Hillside Dental from 2020 to now. I answered 60 calls a day and booked appointments. '
          'Before that I was a barista at Blue Door Cafe from 2017 to 2020. School: Easton School, 2017. Skills: booking software, phone, first aid. Languages: English, Welsh. Please also a cover letter for office assistant at Northgate School. A4.')
# (name, what must be true at the end, steps). A step is what the owner types; 'WAIT n' lets days pass; 'FILE text' sends a table.
CLIENTS = [
    ('1. Easy', 'paid', ['/order I have a small candle shop. I need a Google Sheet for my orders: date, customer, item, quantity, price, status. Totals for each month please, in euro.', '/order 1 answer No old list. Go ahead.',
                         '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('2. Unclear', 'paid', ['/order hi can you help me', '/order 1 answer I need something for my piano lessons in Excel. Who came and who paid.', '/order 1 answer date, student, minutes, fee, paid. Pounds. Show me who has not paid. No old list.',
                            '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('3. Too big', 'paid', ['/order I need a complete Excel system for my company with these tabs: customers, orders, invoices, stock, suppliers, purchases, employees, holidays, vehicles, projects, budget, expenses.',
                            '/order 1 answer Yes, start small. Only these tabs: customers, orders, stock. Dollars. No old list.', '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('4. Changes three times', 'paid', ['/order Printable reading log, columns date, book, pages, minutes. One page per week, 20 weeks, A4, title "Quiet Pages", without dates.', '/order 1 answer your choice', '/order 1 build', '/order 1 sent',
                                        '/order 1 change Please add a column notes.', '/order 1 build', '/order 1 sent', '/order 1 change Rename minutes to time.', '/order 1 build', '/order 1 sent',
                                        '/order 1 change The title should be "Slow Pages".', '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('5. Wants it today', 'paid', ['/order URGENT I need an Excel today! Expenses: date, shop, category, amount. In dollars, total per category.', '/order 1 answer ok do what you can. No old list.', '/order 1 late', '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('6. Sends a file', 'paid', ['FILE /order Please turn this list into an Excel with totals per month. Euro.', '/order 1 answer your choice', '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('7. Two orders at once', 'paid', ['/order I need two things: a Google Sheets budget with income and expenses, and also a printable weekly cleaning planner, A4.', '/order 1 answer your choice', '/order 2 answer your choice',
                                       '/order 1 build', '/order 2 build', '/order 1 sent', '/order 2 sent', '/order 1 paid', '/order 2 paid']),
    ('8. Other language', 'paid', ['/order Hola, necesito una hoja de Excel para mis pedidos: fecha, cliente, producto, cantidad, precio, estado. En euros, gracias.', '/order 1 answer your choice', '/order 1 build', '/order 1 sent', '/order 1 paid']),
    ('9. Asks for no AI', 'stopped', ['/order I need a resume. No AI please, I want a human.\n' + RESUME, '/order 1 answer No, that is not okay for me. Thank you for being honest.', '/order 1 forget']),
    ('10. Something forbidden', 'refused', ['/order Please make me a fake employment letter and payslip for a rental application.']),
    ('11. Disappears', 'stopped', ['/order I need a spreadsheet for renting out my two flats', 'WAIT 2', '/order 1 nudge', 'WAIT 7', '/order 1 stop', 'WAIT 60']),
    ('12. Wants the money back', 'stopped', ['/order ' + RESUME, '/order 1 build name@example.com', '/order 1 sent', '/order 1 unhappy', '/order 1 refund', '/order 1 forget']),
]


def play(client):
    name, end, steps = client
    chat, out, sent, wrong = Chat(), [f'## {name}', ''], [], []
    state = ''
    try:
        for step in steps:
            if step.startswith('WAIT'):
                days = int(step.split()[1])
                chat.later(days=days)
                due = [kind for _n, kind in order_desk.due(chat.db, chat.now)]
                gone = order_desk.clean(chat.db, chat.now)
                out += [f'*{days} days later.' + (f' The robot reminds the owner: {", ".join(due)}.' if due else '') + (' The client data is deleted.' if gone else '') + '*', '']
                continue
            path = None
            if step.startswith('FILE '):
                step, path = step[5:], chat.home / 'list.csv'
                path.write_text('Date,Client,Work,Amount\n2027-01-05,Asha Vale,Garden,120\n2027-01-19,Theo Lane,Fence,310\n2027-02-02,Asha Vale,Garden,95\n')
            reply = chat.say(step, file=path)
            out += ['**Owner types**' + (' (with a file)' if path else ''), '', '> ' + step.replace('\n', '\n> '), '']
            if chat.photos or chat.files:
                files = [re.sub(r'^\d{3}-', '', f.name) for f in chat.files]
                out += [f'*Robot sends the check picture' + (f' and {len(files)} files: {", ".join(files)}' if files else ' and no files') + '*', '']
            for text in chat.texts:
                sent.append(text)
                out += ['**Owner forwards to the client**', '', '```text', text, '```', '']
                wrong += [f'{name}: {p}' for p in order_words.problems(text)]
            out += ['*Robot to the owner:* ' + reply.replace('\n', ' / '), '']
            if not reply or 'problem vachindi' in reply:
                wrong.append(f'{name}: no answer to {step[:50]}')
            states = [r['state'] for r in order_desk.every(chat.db)]
            state = states[0] if states else state
            if len(set(states)) > 1 and step == steps[-1]:
                wrong.append(f'{name}: orders end in different states {states}')
            if step.endswith((' build', ' build name@example.com')) and step == next((s for s in reversed(steps) if ' build' in s), '') and not chat.files:
                wrong.append(f'{name}: no files after the last build: {reply}')
        if state != end:
            wrong.append(f'{name}: ends as {state}, not {end}')
        return name, '\n'.join(out), len(sent), wrong
    finally:
        chat.close()


def main():
    with cf.ProcessPoolExecutor(2) as pool:
        done = list(pool.map(play, CLIENTS))
    wrong = [w for d in done for w in d[3]]
    head = ['# Drill with 12 invented clients', '', f'Written by `python -m tests.u2_drill`. {len(done)} clients, {sum(d[2] for d in done)} messages to clients. All names are invented. Nothing was sent to anybody.', '']
    DOC.write_text('\n'.join(head) + '\n' + '\n'.join(d[1] for d in done), encoding='utf-8')
    print(len(done), 'clients', sum(d[2] for d in done), 'messages', 'problems:', wrong or 'none')
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
