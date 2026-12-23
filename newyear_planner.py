"""New Year preset using the existing linked, embedded-font dated planner."""
import datetime as dt
import json


def spec(year):
    name = f'{year} New Year Planner'
    return {'kind': 'dated_planner', 'name': name, 'title': name, 'short_name': f'new-year-planner-{year}',
            'year': year, 'calendar': 'jan-dec', 'calendar_variants': False,
            'dated_pages': {'weekly': True, 'year_overview': True,
                            'start': f'{year}-01-01', 'end': f'{year}-12-31'},
            'listing': {'title': name + ' for Busy Adults',
                        'description': 'A printable planning tool for busy adults who want their yearly goals, monthly calendars, '
                                       'dated weekly pages, habit records and written budget notes together in one place. '
                                       'Use the contents page to reach a section. The Start here page gives a step-by-step '
                                       'workflow and a filled example. Print the A4 or Letter file at actual size. Personal use only.',
                        'buyer': 'busy adults planning their own year', 'platform': 'Gumroad',
                        'tags': ['new year planner', 'yearly goals', 'weekly planner', 'habit tracker', 'budget page']},
            'instructions': ['Open the contents page and choose the paper size you use.',
                             'Write your yearly goals, then add your monthly and weekly plans.',
                             'Record habits and your own budget notes; review them each week.'],
            'cover_image_idea': 'Calm New Year planner with yearly goals and weekly pages',
            'pages': [
                {'title': 'Yearly Goals', 'sections': [
                    {'heading': 'Yearly priorities', 'type': 'lines', 'count': 5},
                    {'heading': 'Milestones and next steps', 'type': 'lines', 'count': 6},
                    {'heading': 'Year-end reflection', 'type': 'notes', 'count': 5}]},
                {'title': 'Habit Tracker', 'subtitle': 'Days 1 to 31; write your own month', 'sections': [
                    {'heading': 'My habits', 'type': 'grid', 'columns': ['Habit'] + [str(i) for i in range(1, 32)],
                     'days': 31, 'count': 8}]},
                {'title': 'Budget Notes', 'sections': [
                    {'heading': 'My planned and actual records', 'type': 'table',
                     'columns': ['Category', 'Planned', 'Actual', 'Notes'], 'count': 10},
                    {'heading': 'Review and next update', 'type': 'notes', 'count': 5}]}]}


def draft(year):
    data = spec(year)
    # 2 front pages, overview, months, calendar weeks, goals/budget and two habit pages.
    import calendar
    weeks = len({(dt.date(year, 1, 1) + dt.timedelta(days=n) - dt.timedelta(
        days=(dt.date(year, 1, 1).weekday() + n + 1) % 7)) for n in range(366 if calendar.isleap(year) else 365)})
    pages = 2 + 1 + 12 + weeks + 4
    return (f"PRODUCT NAME: {data['name']}\nBUYER: busy adults who need to keep yearly and weekly plans in one place.\n"
            'PRICE: [amount] (owner decides)\nPLATFORM: Gumroad\n'
            "WHAT'S INSIDE:\n- Yearly Goals page\n- Year at a glance and 12 monthly calendars\n"
            '- Dated weekly pages\n- Habit Tracker for days 1 to 31\n- Budget Notes page\n'
            '- Start here guide with three steps and one filled example\n'
            'HOW TO USE:\n' + '\n'.join(f'{i}. {step}' for i, step in enumerate(data['instructions'], 1)) +
            f"\nLISTING TITLE: {data['listing']['title']}\nLISTING DESCRIPTION: {data['listing']['description']}\n"
            f"SEARCH TAGS: {', '.join(data['listing']['tags'])}\nFILE FORMAT: PDF, A4 and US Letter\n"
            f'PAGES: {pages} pages per PDF\nORIENTATION: Portrait\nLICENSE: Personal use only\n'
            'DELIVERY: Instant download\nFORMAT: dated_planner\nPRESET: new_year_planner\n')


def queue(db_path=None, now=None):
    import guardrails
    import product_pipeline as pipeline
    import seasonal_queue
    import workforce
    year = seasonal_queue.season_year(now)
    import supply
    if year is None or not pipeline._allowed(db_path) or not supply.room_today(db_path, now, spare=0):
        return None   # S1-A-2: today's decision day is full; the planner comes on another day
    workforce.connect(db_path).close()
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    with guardrails.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS seasonal_drafts(year INTEGER,kind TEXT,approval_id INTEGER,PRIMARY KEY(year,kind))')
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute("SELECT 1 FROM seasonal_drafts WHERE year=? AND kind='new_year_planner'", (year,)).fetchone():
            return None
        cur = conn.execute("INSERT INTO approvals(ts,kind,title,payload,status) VALUES(?,'public_draft',?,?,'pending')",
                           (stamp, f'Draft: [2027 Planners Agent] {year} New Year Planner', draft(year)))
        aid = cur.lastrowid
        conn.execute("INSERT INTO seasonal_drafts VALUES(?,'new_year_planner',?)", (year, aid))
        conn.execute("INSERT INTO tasks(ts,kind,payload,priority) VALUES(?,'review',?,1)",
                     (stamp, json.dumps({'approval_id': aid, 'topic': f'{year} New Year Planner', 'version_id': None})))
    return aid
