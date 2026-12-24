"""T5-F: the words a buyer reads right after paying: the receipt note, the button, and START-HERE.txt for the ZIP.

run() writes the note and button to listed paid products through store_write (3 products a day, read-back). An owner's own
receipt words are never replaced. Default OFF (/receipt on). undo() puts the earlier words back.
"""
import re

import gumroad_autolist as auto
import store_write

TEXT, BUTTON = 'custom_receipt_text', 'custom_view_content_button_text'
TEXT_MAX, BUTTON_MAX = 500, 26
SWITCH = 'receipts_on'
BUTTON_WORDS = 'Open your files'
OPEN = (('spreadsheet', r'\.(xlsx|xlsm|ods)$', 'Spreadsheet (.xlsx): open it in a spreadsheet app and keep one clean copy.'),
        ('csv', r'\.csv$', 'CSV: import it into your spreadsheet app.'),
        ('document', r'\.docx$', 'Document (.docx): open it in a word processor and type over the sample words.'),
        ('pdf', r'\.pdf$', 'PDF: open it in a PDF reader. To print, choose "Actual size" or 100%.'),
        ('notion', r'\.md$', ''))
HELP = 'Need help? Write to us from the store profile and name the file.'
RATE = 'After you try it, please leave an honest rating. It helps the next buyer.'


def kinds(names):
    """The kinds of files really in the download, in the order of OPEN."""
    return [k for k, rx, words in OPEN if words and any(re.search(rx, str(n), re.I) for n in names)]


def _checked(text, limit):
    import claim_check
    import secret_guard
    import sell_ready
    if len(text) > limit or sell_ready.check_money_text(text) or secret_guard.scan_text(text) or re.search(r'https?://|@\w|<', text):
        raise ValueError('receipt words refused')
    return text


def receipt(title, names):
    """(receipt note, button words) for the real files of one product."""
    title = ' '.join(str(title or '').split())
    found = kinds(names)
    how = {'spreadsheet': 'open the .xlsx in a spreadsheet app', 'csv': 'import the .csv', 'document': 'open the .docx in a word processor',
           'pdf': 'print PDFs at 100%'}
    lines = [f'Thank you for buying {title}!' if len(title) <= 90 else 'Thank you for your order!',
             f'1. Press "{BUTTON_WORDS}" and download.', '2. If it is a ZIP file, unzip it first.',
             '3. Then ' + ', '.join(how[k] for k in found[:3]) + '.' if found else '3. Then read the guide file first.', HELP, RATE]
    return _checked('\n'.join(lines), TEXT_MAX), _checked(BUTTON_WORDS, BUTTON_MAX)


CODE_RX = re.compile(r'\nThank-you code for a second pack: [^\n]*')


def with_code(text, line=''):
    """U6-D-2: the receipt note with today's second-pack line, or without it. Too long: the note stays as it is."""
    base = CODE_RX.sub('', str(text or ''))
    longer = base + ('\n' + line if line else '')
    return _checked(longer, TEXT_MAX) if len(longer) <= TEXT_MAX else base


def start_here(title, names, more=''):
    """START-HERE.txt for a product ZIP: open, copy, print, help, rating. Only the kinds of files really inside.
    more: next_step.start_lines(...), the one line about the next pack (its link is made and checked there)."""
    names = [str(n) for n in names]
    found = kinds(names)
    lines = ['START HERE', ' '.join(str(title or 'Your files').split())[:120], '', 'OPEN']
    lines += ['- Unzip the download first. Do not work inside the ZIP window.'] + ['- ' + w for k, _rx, w in OPEN if k in found]
    if any(re.search(r'read ?me|guide|how[- ]to', n, re.I) for n in names):
        lines.append('- The README or guide file explains the pages in order.')
    lines += ['', 'COPY', '- Keep the original untouched. Save a second copy and work in that one.']
    if 'pdf' in found:
        lines += ['', 'PRINT', '- Print one test page first, at "Actual size" or 100%.']
        if any(re.search(r'\ba4\b|[-_]a4', n, re.I) for n in names) and any(re.search('letter', n, re.I) for n in names):
            lines.append('- Two paper sizes are included: choose the A4 or the US Letter file.')
    lines += ['', 'HELP', '- ' + HELP, '', 'RATING', '- ' + RATE, '']
    return _checked('\n'.join(lines), 2000) + more


def names_of(aid, products_dir=None):
    """File names in the buyer download of a pack ([] when it is not on this robot)."""
    import zipfile
    import design_review
    pack = design_review.pack_folder(aid, products_dir)
    if pack is None or not (pack / 'product.zip').is_file():
        return []
    try:
        with zipfile.ZipFile(pack / 'product.zip') as archive:
            return [n for n in archive.namelist() if not n.endswith('/')]
    except (OSError, zipfile.BadZipFile):
        return []


def connect(db_path=None):
    conn = auto.guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS receipt_words (aid INTEGER PRIMARY KEY, day TEXT, old_text TEXT, old_button TEXT, '
                 'text TEXT, button TEXT, state TEXT, reported INTEGER NOT NULL DEFAULT 0)')
    return conn


def rows(db_path=None):
    with connect(db_path) as conn:
        return {r[0]: dict(day=r[1], old=(r[2], r[3]), new=(r[4], r[5]), state=r[6]) for r in conn.execute(
            'SELECT aid,day,old_text,old_button,text,button,state FROM receipt_words')}


def is_on(db_path=None):
    return auto.get(SWITCH, False, db_path) is True


def _write(client, aid, product, text, button, db_path, now):
    want = {TEXT: text, BUTTON: button}
    return store_write.change(client, product, want, lambda p: all((p.get(k) or '') == v for k, v in want.items()),
                              {k: v for k, v in want.items() if v}, db_path, now)


def run(db_path=None, now=None, client=None, products_dir=None):
    """At most 3 products a day. Returns the pack numbers changed now."""
    saved = rows(db_path)
    undo = [aid for aid, r in saved.items() if r['state'] == 'undo']
    if not (is_on(db_path) or undo) or not store_write.repairs.allowed(db_path) or store_write.waiting(db_path):
        return []
    client = client or store_write.client_for(db_path)
    if client is None:
        return []
    done = []
    import second_pack
    line = second_pack.receipt_line(db_path, now)
    for aid, pid, title in store_write.targets(db_path, now):
        row, result = saved.get(aid), 'same'
        renew = bool(row and row['state'] == 'live' and is_on(db_path) and with_code(row['new'][0], line) != row['new'][0])
        if row and row['state'] not in ('undo', 'sent') and not renew or not row and not is_on(db_path):
            continue
        try:
            product = client.get_product(pid)
            if row and row['state'] == 'sent':         # an earlier unclear write: only look, never send again
                if (product.get(TEXT), product.get(BUTTON)) == row['new']:
                    with connect(db_path) as conn:
                        conn.execute("UPDATE receipt_words SET state='live' WHERE aid=?", (aid,))
                continue
            if TEXT not in product or BUTTON not in product:
                auto.put('receipts_blocked', 'store ee words chupinchatledu', db_path)   # no read-back possible: write nothing
                return done
            if renew:                                  # the second-pack code came or ended: only our own note is changed
                if (product.get(TEXT), product.get(BUTTON)) != row['new']:
                    continue                           # the owner wrote other words there by hand: they stay
                text = with_code(row['new'][0], line)
                with connect(db_path) as conn:
                    conn.execute("UPDATE receipt_words SET text=?,state='sent' WHERE aid=?", (text, aid))
                result = _write(client, aid, product, text, row['new'][1], db_path, now)
                with connect(db_path) as conn:
                    if result in ('done', 'same'):
                        conn.execute("UPDATE receipt_words SET state='live' WHERE aid=?", (aid,))
                    elif result in ('full', 'off'):    # nothing was sent: the earlier note is still the live one
                        conn.execute("UPDATE receipt_words SET text=?,state='live' WHERE aid=?", (row['new'][0], aid))
            elif row:
                result = _write(client, aid, product, row['old'][0] or '', row['old'][1] or '', db_path, now)
                if result in ('done', 'same'):
                    with connect(db_path) as conn:
                        conn.execute("UPDATE receipt_words SET state='undone',day=?,reported=0 WHERE aid=?", (auto.local_day(now), aid))
            else:
                old = (product.get(TEXT) or '', product.get(BUTTON) or '')
                names = names_of(aid, products_dir)
                if any(old) or not names:
                    continue                       # the owner's own words stay; unknown files get no words
                text, button = receipt(product.get('name') or title, names)
                text = with_code(text, line)
                with connect(db_path) as conn:
                    conn.execute("INSERT OR REPLACE INTO receipt_words VALUES(?,?,?,?,?,?,'sent',0)", (aid, auto.local_day(now), *old, text, button))
                result = _write(client, aid, product, text, button, db_path, now)
                with connect(db_path) as conn:
                    if result in ('done', 'same'):
                        conn.execute("UPDATE receipt_words SET state='live' WHERE aid=?", (aid,))
                    elif result in ('full', 'off'):
                        conn.execute('DELETE FROM receipt_words WHERE aid=?', (aid,))
        except store_write.ERRORS:
            break
        if result == 'done':
            done.append(aid)
        elif result != 'same':
            break
    return done


def undo(aid, db_path=None):
    with connect(db_path) as conn:
        return bool(conn.execute("UPDATE receipt_words SET state='undo' WHERE aid=? AND state IN ('live','sent')", (int(aid),)).rowcount)


def evening_line(db_path=None, now=None):
    with connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM receipt_words WHERE state='live' AND reported=0").fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM receipt_words WHERE state='live'").fetchone()[0]
    return f'Thank-you words {count} products ki pettanu (total {total})' if count else ''


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE receipt_words SET reported=1 WHERE state='live'")
