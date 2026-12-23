"""Requested January drafts, reviewed normally and never auto-approved."""
import datetime as dt
import json

PRODUCTS = (('family_budget',
  'Family Monthly Budget Spreadsheet',
  'families keeping household income, bills and savings in one place',
  'Budget Sheets Agent'),
 ('debt_payoff',
  'Debt Payoff Tracker Spreadsheet',
  'adults keeping their own debt and payment records in one place',
  'Budget Sheets Agent'),
 ('freelance_set_aside',
  'Freelance Income And Set Aside Tracker',
  'freelancers keeping quarterly income and expense records in one place',
  'Freelancer Trackers Agent'),
 ('job_application',
  'Job Application Tracker Spreadsheet',
  'job seekers keeping application stages, follow-up dates and interview notes in one place',
  'Job Application Agent'))


def season_year(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.year + 1 if now.month == 12 else now.year if now.month == 1 else None


def draft(row, year):
    kind, title, buyer, agent = row
    import importlib
    design = importlib.import_module('builder_' + kind).design({})
    names = [tab['name'] for tab in design['tabs']]
    names += [n for n in ('Dashboard', 'Example') if n not in names]
    parts = tuple(name + ' tab' for name in names)
    return (f'PRODUCT NAME: {title}\nBUYER: {buyer}. Use the records to review your next update.\n'
            'PRICE: [amount] (owner decides)\nPLATFORM: Gumroad\n'
            "WHAT'S INSIDE:\n" + '\n'.join('- ' + p for p in parts) +
            '\n- Start here guide with a who-it-is-for line and one filled setup example\n'
            'HOW TO USE:\n1. Save a copy and read the Start here guide.\n'
            '2. Try the filled example, then replace it with your own records.\n'
            '3. Review your entries and the summary before the next update.\n'
            f'LISTING TITLE: {title} for {buyer.split(" keeping")[0]}\n'
            f'LISTING DESCRIPTION: Keep {title.lower()} records together instead of scattered notes. '
            f'This workbook is designed specifically for {buyer}. Use its step-by-step workflow and filled example '
            f'to prepare your own records for {year}. It is a record-keeping tool; choose your own inputs '
            'and review the calculations. Personal use only; no outcome is promised.\n'
            'SEARCH TAGS: record tracker, workbook, personal records, planning, spreadsheet\n'
            f'FILE FORMAT: XLSX with PDF record companions\nPAGES: {len(names)} sheets per workbook\nORIENTATION: Landscape\n'
            'LICENSE: Personal use only\nDELIVERY: Instant download\n'
            f'FORMAT: {kind}\n')


def run(db_path=None, now=None):
    import guardrails
    import product_pipeline as pipeline
    import workforce
    year = season_year(now)
    if year is None or not pipeline._allowed(db_path):
        return []
    workforce.connect(db_path).close()
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    import supply
    ids, room = [], supply.room_today(db_path, now, spare=0)   # S1-A-2: only as many as one decision day can approve
    with guardrails.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS seasonal_drafts(year INTEGER,kind TEXT,approval_id INTEGER, PRIMARY KEY(year,kind))')
        conn.execute('BEGIN IMMEDIATE')
        for row in PRODUCTS:
            kind, title, buyer, agent = row
            if conn.execute('SELECT 1 FROM seasonal_drafts WHERE year=? AND kind=?', (year, kind)).fetchone():
                continue
            # Deduplicate an existing unfinished request for this actual builder.
            existing = conn.execute("SELECT id FROM approvals WHERE kind='public_draft' AND status IN ('pending','approved') "
                                    "AND payload LIKE ? ORDER BY id DESC LIMIT 1", ('%FORMAT: ' + kind + '\n%',)).fetchone()
            if existing:
                aid = existing[0]
            else:
                if len(ids) >= room:
                    continue   # another day; the row is not marked, so it comes back
                cur = conn.execute("INSERT INTO approvals(ts,kind,title,payload,status) VALUES(?,'public_draft',?,?,'pending')",
                                   (stamp, f'Draft: [{agent}] {title}', draft(row, year)))
                aid = cur.lastrowid
                conn.execute("INSERT INTO tasks(ts,kind,payload,priority) VALUES(?,'review',?,1)",
                             (stamp, json.dumps({'approval_id': aid, 'version_id': None,
                                                'topic': f'[{agent}] {title}', 'research': 'Owner-requested January queue'})))
            conn.execute('INSERT INTO seasonal_drafts VALUES(?,?,?)', (year, kind, aid))
            ids.append(aid)
    return ids
