"""S1-A-1: 14 robot days of product supply, counted stage by stage.

    python3 tools/supply_sim.py [--days 14] [--seed 7] [--ai good|weak|down] [--runs 6] [--json]

The REAL code runs on a temporary database and products folder, in the workflow's step order:
scheduler -> workforce -> auto-approve (24 h rule, daily limit) -> niche scout -> product builder -> pack ->
Gumroad autolist. Only three things are fake: the clock, the AI replies and the Gumroad API. The network is
blocked. The owner does nothing in this simulation (the worst honest case: only the 24-hour rule decides).

The fake AI is a model, not a measurement: a fixed share of its Drafts is incomplete or generic, like the reject
reasons seen on 6-7 Dec. Numbers from here compare one version of the code with another; they do not predict sales.
Numbers and stage names only: no titles, no private text.
"""
import argparse
import contextlib
import datetime as real_dt
import io
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile
import time
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
START = real_dt.datetime(2026, 12, 23, tzinfo=real_dt.timezone.utc)
STAGES = ('idea', 'draft', 'council', 'approval', 'build', 'kit', 'sellable', 'listed')


class Clock:
    now = START


def install_clock():
    """Every `datetime.datetime.now()` in the robot reads Clock.now. Call before any robot module is imported."""
    real, real_date = real_dt.datetime, real_dt.date

    class Meta(type):
        def __instancecheck__(cls, value):
            return isinstance(value, real)

    class FakeDateTime(real, metaclass=Meta):
        @classmethod
        def now(cls, tz=None):
            value = Clock.now.astimezone(tz) if tz else Clock.now.replace(tzinfo=None)
            return cls(value.year, value.month, value.day, value.hour, value.minute, value.second,
                       value.microsecond, value.tzinfo)

        @classmethod
        def utcnow(cls):
            return cls.now()

        @classmethod
        def today(cls):
            return cls.now()

    class DateMeta(type):
        def __instancecheck__(cls, value):
            return isinstance(value, real_date)

    class FakeDate(real_date, metaclass=DateMeta):
        @classmethod
        def today(cls):
            return cls(Clock.now.year, Clock.now.month, Clock.now.day)

    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(real_dt, 'datetime', FakeDateTime))
    stack.enter_context(mock.patch.object(real_dt, 'date', FakeDate))
    stack.enter_context(mock.patch.object(time, 'time', lambda: Clock.now.timestamp()))
    return stack


# What a fair AI writer knows: buyer, job, and the tabs or pages that fit it. Not used by the robot itself.
IDEAS = {
    'niche_budget_sheets': [
        ('Renters', 'Moving Cost Budget', 'renters planning a move to a new flat', ['Quotes (Columns: Company, Service, Amount, Notes)', 'Moving Costs (Columns: Item, Planned Amount, Actual Amount, Status)', 'Deposit Log (Columns: Date, Paid To, Amount, Notes)']),
        ('Parents', 'School Activity Cost Tracker', 'parents paying for clubs and school trips', ['Activities (Columns: Child, Activity, Term, Amount)', 'Payments (Columns: Date, Activity, Amount, Status)', 'Kit List (Columns: Item, Child, Amount, Bought)']),
        ('Homeowners', 'Repair And Renovation Budget', 'homeowners planning repairs room by room', ['Rooms (Columns: Room, Work Needed, Planned Amount, Actual Amount)', 'Quotes (Columns: Contractor, Work, Amount, Notes)', 'Materials (Columns: Item, Room, Quantity, Amount)']),
        ('Pet Owners', 'Vet And Supplies Cost Tracker', 'pet owners who want pet costs in one list', ['Vet Visits (Columns: Date, Pet, Reason, Amount)', 'Supplies (Columns: Item, Pet, Amount, Reorder Date)', 'Yearly Totals (Columns: Month, Vet Amount, Supplies Amount, Notes)']),
        ('Travelers', 'Trip Spending Log', 'travelers who share costs on group trips', ['Trip Budget (Columns: Category, Planned Amount, Actual Amount, Difference)', 'Daily Spending (Columns: Date, Place, Item, Amount)', 'Shared Costs (Columns: Item, Paid By, Amount, Settled)']),
        ('Students', 'Semester Money Planner Spreadsheet', 'students living away from home', ['Semester Income (Columns: Date, Source, Amount, Notes)', 'Weekly Spending (Columns: Week, Food, Travel, Fun)', 'Textbook Costs (Columns: Course, Book, Amount, Sold For)']),
        ('Families', 'Birthday And Gift Spending Tracker', 'families with many birthdays to plan', ['Gift List (Columns: Person, Occasion, Idea, Amount)', 'Dates (Columns: Person, Date, Card Sent, Notes)', 'Yearly Spending (Columns: Month, Planned Amount, Actual Amount, Difference)']),
        ('Seniors', 'Household Bills Calendar Sheet', 'seniors who like all bills on one page', ['Bills Calendar (Columns: Bill, Due Day, Amount, Paid)', 'Account List (Columns: Company, Service, Contact, Notes)', 'Yearly Renewals (Columns: Service, Renewal Date, Amount, Status)']),
        ('Couples', 'First Home Deposit Tracker', 'couples saving for a first home', ['Deposit Goal (Columns: Milestone, Target Amount, Saved Amount, Notes)', 'Savings Log (Columns: Date, Saved By, Amount, Notes)', 'Buying Costs (Columns: Cost, Planned Amount, Actual Amount, Status)']),
        ('Families', 'Car Running Cost Log', 'families running one or two cars', ['Fuel Log (Columns: Date, Car, Litres, Amount)', 'Service Log (Columns: Date, Car, Work Done, Amount)', 'Car Papers (Columns: Document, Car, Expiry Date, Status)']),
    ],
    'niche_freelancer_trackers': [
        ('Photographers', 'Shoot And Booking Tracker', 'photographers who book several shoots a month', ['Bookings (Columns: Date, Client, Shoot Type, Status)', 'Shot List (Columns: Shoot, Shot, Priority, Done)', 'Deliveries (Columns: Client, Gallery Due, Sent, Notes)']),
        ('Writers', 'Pitch And Assignment Tracker', 'freelance writers who pitch every week', ['Pitches (Columns: Date, Publication, Idea, Status)', 'Assignments (Columns: Title, Editor, Due Date, Status)', 'Word Count Log (Columns: Date, Assignment, Words, Notes)']),
        ('Designers', 'Project Revision Log', 'designers who handle many client revisions', ['Projects (Columns: Client, Project, Start Date, Status)', 'Revisions (Columns: Project, Round, Request, Done)', 'File Handoff (Columns: Project, File, Sent Date, Notes)']),
        ('Coaches', 'Client Session Log', 'coaches who meet clients every week', ['Clients (Columns: Client, Start Date, Goal, Status)', 'Sessions (Columns: Date, Client, Topic, Next Step)', 'Packages (Columns: Client, Sessions Bought, Sessions Used, Notes)']),
        ('Consultants', 'Travel And Mileage Log', 'consultants who visit client offices', ['Trips (Columns: Date, Client, From, To)', 'Mileage (Columns: Date, Start, End, Distance)', 'Travel Costs (Columns: Date, Item, Amount, Receipt Kept)']),
        ('Developers', 'Bug And Release Checklist Tracker', 'freelance developers who ship small client sites', ['Issues (Columns: Site, Issue, Priority, Status)', 'Releases (Columns: Date, Site, Change, Checked)', 'Site Access List (Columns: Site, Host, Contact, Notes)']),
        ('Freelancers', 'Time Log And Weekly Hours Sheet', 'freelancers who bill by the hour', ['Time Log (Columns: Date, Client, Task, Hours)', 'Weekly Hours (Columns: Week, Client, Planned Hours, Actual Hours)', 'Task Types (Columns: Task, Rate Name, Notes)']),
        ('Etsy Sellers', 'Craft Fair Stock Checklist Tracker', 'craft sellers who prepare for weekend fairs', ['Fairs (Columns: Date, Fair, Stall Fee Amount, Status)', 'Stock To Bring (Columns: Item, Quantity, Packed, Notes)', 'Fair Sales (Columns: Date, Item, Quantity, Amount)']),
    ],
    'niche_adhd_planners': [
        ('Students', 'Homework Focus Planner', 'students who want short homework sessions', ['Homework List (Sections: Subject, First Small Step, Done Checklist)', 'Focus Session (Sections: What I Will Do, Break Plan, Notes)', 'Week View (Sections: Tests This Week, Bring To School, Notes)']),
        ('Parents', 'Morning Routine Checklist Planner', 'parents who get children ready for school', ['Morning Steps (Sections: Wake Up Steps, Breakfast And Bag, Out The Door)', 'Evening Prep (Sections: Clothes For Tomorrow, Bag Check, Notes)', 'Week Plan (Sections: Who Drives, After School, Notes)']),
        ('Homeowners', 'Room By Room Declutter Planner', 'homeowners clearing one room at a time', ['Room Plan (Sections: Room And Goal, Keep, Give Away)', 'Ten Minute Tasks (Sections: Quick Wins, Bigger Jobs, Notes)', 'Donation Log (Sections: Where It Goes, Drop Off Date, Notes)']),
        ('Writers', 'Chapter Draft Planner', 'writers finishing a first draft', ['Chapter Map (Sections: Chapter Goal, Scenes, Open Questions)', 'Writing Session (Sections: Start Point, Words Written, Next Start Point)', 'Revision List (Sections: Fix First, Fix Later, Notes)']),
        ('Teachers', 'Class Prep Checklist Planner', 'teachers who prepare several classes', ['Class Prep (Sections: Lesson Aim, Materials, Checklist)', 'Marking Plan (Sections: To Mark, Returned, Notes)', 'Parent Contact Log (Sections: Who, Topic, Follow Up)']),
        ('Remote Workers', 'Work From Home Day Planner', 'remote workers who mix home and work tasks', ['Day Start (Sections: Must Do, Meetings, Notes)', 'Home Tasks (Sections: Quick Chores, Errands, Notes)', 'Shut Down (Sections: Finished Today, Tomorrow First, Notes)']),
    ],
    'niche_planners_2027': [
        ('Couples', '2027 Wedding Countdown Monthly Planner', 'couples planning a 2027 wedding month by month', ['Month Tasks (Sections: Book This Month, Pay This Month, Notes)', 'Guest Notes (Sections: Invitations, Seating, Food Needs)', 'Vendor Page (Sections: Vendor, Contact, Next Step)']),
        ('Homeowners', '2027 Garden Monthly Planner', 'homeowners who plant through the year', ['Month In The Garden (Sections: Plant, Prune, Buy)', 'Bed Plan (Sections: Bed Name, Plants, Notes)', 'Season Review (Sections: Grew Well, Try Again, Notes)']),
        ('Creators', '2027 Content Launch Monthly Planner', 'creators planning videos and posts for 2027', ['Month Theme (Sections: Main Topic, Video Ideas, Post Ideas)', 'Launch Steps (Sections: Before, Launch Day, After)', 'Month Review (Sections: Finished, Moved, Notes)']),
        ('Parents', '2027 Family Calendar Planner', 'parents who keep one calendar for the family', ['Family Month (Sections: Appointments, School Dates, Birthdays)', 'Weekly Menu Of Jobs (Sections: Who Does What, Shopping Days, Notes)', 'Holiday Plan (Sections: Dates, Packing List, Notes)']),
        ('Students', '2027 Final Year Project Planner', 'students writing a final year project in 2027', ['Project Month (Sections: Reading, Writing, Supervisor Meeting)', 'Chapter Tracker (Sections: Chapter, Draft Date, Feedback)', 'Submission Checklist (Sections: Format, References, Final Print)']),
        ('Travelers', '2027 Trip Monthly Planner', 'travelers planning several trips in 2027', ['Trip Month (Sections: Where, Dates, Booking To Do)', 'Packing Page (Sections: Clothes, Papers, Tech)', 'Trip Memories (Sections: Best Day, Places To Return, Notes)']),
    ],
    'niche_resume_bundle': [
        ('Nurses', 'Resume And Job Application', 'nurses applying to a new ward or clinic', None),
        ('Teachers', 'Resume And Job Application', 'teachers applying to a new school', None),
        ('Remote Workers', 'Resume And Remote Job Application', 'remote workers applying to online roles', None),
        ('Designers', 'Resume And Portfolio Job Application', 'designers applying with a portfolio link', None),
        ('Accountants', 'Resume And Job Application', 'accountants applying to a new firm', None),
    ],
}
# Later ideas in short form: (tab or page name, its columns or sections).
MORE_IDEAS = {
    'niche_budget_sheets': [
        ('Gardeners', 'Garden Spending Log', 'gardeners who buy seeds and tools each season',
         [('Seeds And Plants', 'Plant, Supplier, Quantity, Amount'), ('Tools', 'Tool, Bought On, Amount, Condition'), ('Season Totals', 'Season, Planned Amount, Actual Amount, Notes')]),
        ('Musicians', 'Band Gig Money Tracker', 'musicians who split gig money with a band',
         [('Gigs', 'Date, Venue, Fee Amount, Paid'), ('Band Shares', 'Player, Gig, Share Amount, Settled'), ('Gear Repairs', 'Item, Repair, Amount, Date')]),
        ('Seniors', 'Prescription And Clinic Receipt Log', 'seniors who keep receipts for family records',
         [('Receipts', 'Date, Clinic, Item, Amount'), ('Yearly Folder', 'Month, Receipts Kept, Total Amount, Notes'), ('Phone List', 'Office, Phone, Opening Hours, Notes')]),
        ('Renters', 'Shared Flat Bills Tracker', 'renters who share a flat with roommates',
         [('Shared Bills', 'Bill, Due Day, Total Amount, Status'), ('Roommate Shares', 'Name, Bill, Share Amount, Paid'), ('House Items', 'Item, Bought By, Amount, Replace On')]),
        ('Travelers', 'Road Trip Fuel And Stops Budget', 'travelers who drive long distances on holiday',
         [('Route Stops', 'Day, Town, Distance, Overnight'), ('Fuel Fills', 'Date, Litres, Amount, Odometer'), ('Toll And Parking', 'Place, Type, Amount, Receipt')]),
        ('Students', 'Textbook Resale Tracker', 'students who resell course books after exams',
         [('Books Owned', 'Title, Course, Condition, Paid Amount'), ('Listings', 'Title, Asked Amount, Buyer, Sold On'), ('Term Summary', 'Term, Bought, Sold, Balance')]),
        ('Parents', 'Baby Gear Savings Planner Spreadsheet', 'parents preparing for a first baby',
         [('Gear List', 'Item, Priority, New Or Used, Amount'), ('Hand Me Downs', 'Item, From, Size, Return By'), ('Monthly Savings', 'Month, Set Aside, Spent, Left')]),
    ],
    'niche_freelancer_trackers': [
        ('Tutors', 'Lesson Hours And Homework Log', 'tutors who teach several pupils',
         [('Pupils', 'Name, Subject, Level, Parent Contact'), ('Lessons', 'Date, Pupil, Topic Covered, Hours'), ('Homework Given', 'Pupil, Task, Due, Returned')]),
        ('Translators', 'Translation Project Tracker', 'translators who deliver files to agencies',
         [('Agencies', 'Agency, Contact, Language Pair, Terms'), ('Files', 'File, Source Words, Deadline, Delivered'), ('Glossary', 'Term, Translation, Client, Note')]),
        ('Video Creators', 'Video Edit Project Schedule', 'video editors with several clients',
         [('Edits', 'Client, Video, Rough Cut, Final Cut'), ('Footage Index', 'Clip, Location, Shot On, Used'), ('Feedback Rounds', 'Video, Round, Change, Done')]),
        ('Virtual Assistants', 'Client Task Handover Tracker', 'virtual assistants who serve three or more clients',
         [('Client Desk', 'Client, Time Zone, Main Contact, Channel'), ('Recurring Jobs', 'Job, Every, Next Date, Owner'), ('Handover Notes', 'Area, Where It Is, Steps, Updated')]),
        ('Bakers', 'Cake Order And Pickup Schedule', 'home bakers who take weekend orders',
         [('Orders', 'Customer, Cake, Pickup Time, Balance Amount'), ('Decor List', 'Order, Colour, Topper, Ready'), ('Oven Plan', 'Hour, Bake, Tin, Cooling')]),
        ('Pet Sitters', 'Pet Sitting Visit Schedule', 'pet sitters who visit several homes a day',
         [('Homes', 'Owner, Address Hint, Key Place, Alarm Note'), ('Animals', 'Animal, Feeding, Walks, Vet Phone'), ('Visit Diary', 'Date, Home, Arrived, What Happened')]),
        ('Illustrators', 'Commission Queue Tracker', 'illustrators who take art commissions',
         [('Queue', 'Patron, Piece, Slot, Stage'), ('Sketch Approval', 'Piece, Sketch Sent, Reply, Revisions'), ('Print Runs', 'Piece, Paper, Copies, Left')]),
    ],
    'niche_adhd_planners': [
        ('Bloggers', 'Weekly Writing Focus Planner', 'bloggers who publish once a week',
         [('Post Seed', 'Angle, Reader Question, Working Headline'), ('Draft Sprint', 'Timer Goal, Paragraphs Done, Stuck On'), ('Publish List', 'Pictures, Links, Share Plan')]),
        ('Musicians', 'Practice Session Focus Planner', 'musicians who practise at home',
         [('Warm Up', 'Scales, Tempo, Minutes'), ('Piece Work', 'Bars, Problem Spot, Slow Tempo'), ('Recital Prep', 'Memory Check, Stage Order, Clothes')]),
        ('Freelancers', 'Client Follow Up Day Planner', 'freelancers who forget to answer clients',
         [('Inbox Sweep', 'Who Waits, Oldest First, Reply Sent'), ('Promises Made', 'To Whom, What, By When'), ('Call Sheet', 'Question, Answer, Agreed Next')]),
        ('Artists', 'Studio Clean And Project Planner', 'artists with many half finished projects',
         [('Unfinished Shelf', 'Project, Missing Piece, Keep Or Let Go'), ('Studio Reset', 'Table, Brushes, Floor'), ('One Project Week', 'Chosen Project, Daily Bit, Show Someone')]),
        ('Couples', 'Shared Household Task Planner', 'couples who split chores at home',
         [('Chore Map', 'Chore, Who, How Often'), ('Weekend Hour', 'Big Job, Tools, Reward'), ('Kitchen Board', 'Shopping, Leftovers, Guests')]),
        ('Travelers', 'Packing And Departure Checklist Planner', 'travelers who pack at the last minute',
         [('Bag Layout', 'Carry On, Suitcase, Pockets'), ('Night Before', 'Chargers, Documents, Windows'), ('Airport Hour', 'Gate, Water Bottle, Seat')]),
    ],
    'niche_planners_2027': [
        ('Teachers', '2027 School Term Calendar Planner', 'teachers planning school terms in 2027',
         [('Term Outline', 'Units, Tests, Excursions'), ('Report Season', 'Classes, Comments Written, Checked'), ('Staff Room', 'Meetings, Duties, Substitutes')]),
        ('Readers', '2027 Reading Goal Monthly Planner', 'readers who want to finish books in 2027',
         [('Shelf Plan', 'Fiction, Nonfiction, Borrowed'), ('Book Page', 'Author, Favourite Line, Stars'), ('Club Night', 'Date, Host, Questions')]),
        ('Runners', '2027 Race Calendar Planner', 'runners who enter a few races in 2027',
         [('Race Card', 'Event, Distance, Bib Pickup'), ('Long Run Diary', 'Route, Weather, Shoes'), ('Recovery Days', 'Stretch, Sleep, Easy Walk')]),
        ('Small Business Owners', '2027 Holiday Sale Launch Planner', 'small business owners preparing seasonal sales in 2027',
         [('Season Board', 'Occasion, Offer Idea, Start Date'), ('Stock Call', 'Supplier, Reorder, Arrives'), ('After Sale', 'Sold Out, Slow Items, Thank You Notes')]),
        ('Bird Watchers', '2027 Bird Watching Monthly Planner', 'beginner bird watchers keeping a yearly list',
         [('Spotting Page', 'Bird, Place, Behaviour'), ('Migration Watch', 'Arrivals, Departures, First Seen'), ('Feeder Diary', 'Seed, Visitors, Cleaned')]),
        ('Seniors', '2027 Large Box Appointment Calendar Planner', 'seniors who write appointments by hand',
         [('Big Month', 'Visits, Phone Calls, Birthdays'), ('Family Page', 'Who, Where They Live, Next Visit'), ('House Page', 'Bins, Bills Posted, Repair Man')]),
    ],
    'niche_resume_bundle': [
        ('Graduates', 'Resume And First Job Application', 'graduates applying for a first job in science', None),
        ('Drivers', 'Resume And Delivery Job Application', 'delivery drivers applying to local companies', None),
    ],
}
for _niche, _rows in MORE_IDEAS.items():
    _word = 'Sections' if 'planner' in _niche else 'Columns'
    IDEAS[_niche] += [(b, j, w, p and [f'{n} ({_word}: {c})' for n, c in p]) for b, j, w, p in _rows]
AGENT_NICHE = {'Budget Sheets Agent': 'niche_budget_sheets', 'Freelancer Trackers Agent': 'niche_freelancer_trackers',
               'ADHD Planners Agent': 'niche_adhd_planners', '2027 Planners Agent': 'niche_planners_2027',
               'Resume Bundle Agent': 'niche_resume_bundle'}


def idea_line(row, niche):
    word = {'niche_resume_bundle': 'resume, cover letter and job tracker bundle', 'niche_adhd_planners': 'printable planner',
            'niche_planners_2027': 'printable dated planner'}.get(niche, 'spreadsheet')
    return f'{row[1]} {word} for {row[2]}'


class FakeAI:
    """good: most Drafts pass. weak: half the Drafts are incomplete. down: no answer on the given days."""

    def __init__(self, seed, mode, down_days=()):
        self.rng, self.mode, self.down_days, self.calls = random.Random(seed), mode, set(down_days), 0
        self.day = 0

    def __call__(self, prompt, size=None):
        if self.mode == 'down' or self.day in self.down_days:
            return None
        self.calls += 1
        if "You help the '" in prompt:
            agent = re.search(r"You help the '([^']+)'", prompt).group(1)
            niche = AGENT_NICHE.get(agent, '')
            rows = list(IDEAS.get(niche, ()))
            self.rng.shuffle(rows)
            return '\n'.join('- ' + idea_line(r, niche) for r in rows[:8])
        if 'Product Council Critic' in prompt:
            return json.dumps({'weaknesses': [], 'verdict': 'OK'})
        if "Buyer's Voice agent" in prompt:
            return json.dumps({'answer': 'Named tabs for this buyer', 'conviction': self.rng.choice([7, 8, 8, 9])})
        if 'Judge agent on the Product Council' in prompt:
            ok = self.rng.random() < (.85 if self.mode == 'good' else .6)
            return json.dumps({'verdict': 'PASS' if ok else 'RETRY', 'reasons': ['Clear buyer' if ok else 'Example is thin'],
                               'top_fix': 'Named example'})
        if 'QA Checker' in prompt or 'Checker' in prompt[:200]:
            score = self.rng.choice([78, 82, 86, 90, 93] if self.mode == 'good' else [62, 68, 74, 80, 88])
            return json.dumps({'score': score, 'verdict': 'pass' if score >= 70 else 'revise', 'issues': []})
        if 'WHAT' in prompt and ('Research notes' in prompt or 'Rewrite the product draft' in prompt or 'Fixer agent' in prompt):
            return self.draft(prompt)
        if 'JSON' in prompt:
            return None          # the spec comes from the Draft's own named tabs / pages (fallback_spec)
        return 'Buyers want named tabs, a filled example and short steps.'

    def draft(self, prompt):
        import draft_writer
        found = None
        for niche, rows in IDEAS.items():
            for row in rows:
                if row[2] in prompt:
                    found = (niche, row)
        for marker in ('\nDraft:\n', '\nDraft to rewrite:\n'):
            if not found and marker in prompt:      # an honest small edit: same facts
                return prompt.split(marker, 1)[1].split('\nProduct copy requirements:')[0].strip()
        if not found:
            return self.other_topic(prompt)
        niche, (buyer, job, who, inside) = found
        base = {'niche_adhd_planners': 'planner', 'niche_planners_2027': 'dated_planner', 'niche_resume_bundle': 'resume'}.get(niche, 'sheets')
        spec = dict(next(s for s in draft_writer.PROVEN if s['kind'] == base))
        spec.update(job=job, problem=f'It is hard to keep {job.lower()} details together when they sit in separate notes.')
        if base == 'sheets':
            spec['word'] = '' if re.search(r'Sheet$', job) else 'Spreadsheet'
            spec['inside'] = [f'Tab {i} {t}' for i, t in enumerate(inside, 1)] + ['Instructions tab with the how-to steps']
            spec['tags'] = [job.lower()[:20], 'spreadsheet', 'google sheets', buyer.lower(), 'tracker']
        elif inside:
            spec['word'] = '' if job.endswith('Planner') else 'Planner'
            spec['inside'] = (['12 monthly calendar pages, January to December 2027'] if base == 'dated_planner' else []) + \
                [f'Page {i} {p}' for i, p in enumerate(inside, 1)]
        if inside:
            self.own_words(spec, who, inside)
        text = re.sub(r'  +', ' ', draft_writer.compose(spec, (buyer, who)))
        if inside:      # an AI does not repeat the rules writer's fixed sentences
            names = [i.split(' (')[0].lower() for i in inside]
            text = text.replace(', so everything stays together in one place instead of a blank free template',
                                f': {names[0]} first, then {names[1]}, and {names[-1]} at the end')
            text = text.replace('Every part is editable, so you can rename anything to match your own words. ',
                                f'Rename a heading in {names[1]} when {who.split()[0]} use another word for it. ')
            text = text.replace(f'Use it to track {spec["job"].lower()} details in one place.', f'They want {names[0]} and {names[-1]} side by side.')
        if self.rng.random() < (.25 if self.mode == 'good' else .5):
            text = re.sub(r'(?m)^(ORIENTATION|LICENSE):.*\n', '', text)     # incomplete: one real rewrite is asked
        return text


    @staticmethod
    def own_words(spec, who, inside):
        cells = [re.findall(r'[^,:]+', i.split(': ', 1)[1].rstrip(')')) for i in inside]
        names = [i.split(' (')[0] for i in inside]
        low = [[c.strip().lower() for c in row] for row in cells]
        spec['problem'] = f'For {who}, {low[0][0]} and {low[0][1]} sit in one app while {low[1][0]} and {low[-1][-1]} are on paper.'
        spec['how'] = [f'Begin with {names[0]}: write one {low[0][0]} and its {low[0][1]}.',
                       f'Go to {names[1]} when the {low[1][0]} is known and add the {low[1][1]}.',
                       f'Keep {names[-1]} for the {low[-1][0]} and the {low[-1][1]}.',
                       f'Look at {low[0][-1]} again before the next {low[1][0]}.']

    def other_topic(self, prompt):
        """A topic outside IDEAS (season and starter ideas): a fair writer uses the buyer and parts the topic names."""
        import draft_writer
        import draft_titles
        import workforce
        with workforce.connect(self.db) as conn:
            row = conn.execute("SELECT payload FROM tasks WHERE kind='draft' AND status='running' ORDER BY started_ts DESC LIMIT 1").fetchone()
        full = json.loads(row[0])['topic'] if row else ''
        fid, topic = draft_writer.plan_format(full), re.split(r',\s*sold on', workforce.clean_topic(full))[0]
        near = {'digital_planner': 'dated_planner', 'habit_tracker': 'dated_planner'}.get(fid, 'planner' if 'planner' in str(fid) else 'sheets')
        specs = [s for s in draft_writer.PROVEN if s['kind'] == fid and not s.get('one_line')] or \
            [dict(s, kind=fid) for s in draft_writer.PROVEN if fid and s['kind'] == near]
        who = re.search(r'\bfor ((?:[\w-]+ ){0,3}?(?:adults|families|students|couples|freelancers|parents|teachers|creators|sellers|seekers|owners)\b[^,:;]*)', topic, re.I)
        if not specs:
            return None
        spec = dict(max(specs, key=lambda s: len(draft_writer._words(topic) & s['keys'])))
        named = (draft_titles.BUYER.search(who.group(1)) if who else None)
        buyer, whom = (named.group(0).title(), who.group(1).strip()) if named else ('Adults', 'adults who plan at home')
        head = re.split(r'\bfor\b|[:,;(]', topic)[0]
        words = [w for w in re.findall(r"[A-Za-z0-9'-]+", head) if w.lower() not in ('google', 'sheets', 'spreadsheet', 'printable', 'template', 'planner', 'true', 'new-year', 'with', 'a')]
        parts = [p.strip() for p in re.split(r',| and ', re.split(r'\bwith\b|:', topic, maxsplit=1)[-1]) if 4 < len(p.strip()) < 40][:4]
        spec['job'] = ' '.join(words[:5]).title()
        spec['problem'] = f'{topic[:1].upper() + topic[1:90]} is hard to keep up when the notes are spread over several places.'.replace('  ', ' ')
        kind = 'Tab {} {} (Columns: Date, Item, Amount, Notes)' if spec['kind'] in ('sheets',) else 'Page {} {} (Sections: Plan, Done, Notes)'
        if len(parts) >= 3:
            spec['inside'] = [kind.format(i, p.title()) for i, p in enumerate(parts, 1)]
        return re.sub(r'  +', ' ', draft_writer.compose(spec, (buyer, whom)))


class FakeGumroad:
    def __init__(self, titles=(), texts=()):
        self.products = {f'old{i}': {'id': f'old{i}', 'name': t, 'published': True, 'custom_permalink': f'old-{i}',
                                     'short_url': f'https://gumroad.com/l/old{i}', 'description': texts[i] if texts else f'<p>{t} page {i}.</p>'}
                         for i, t in enumerate(titles)}

    def check_token(self):
        return True

    def upload_file(self, path):
        return 'https://files.example.com/' + Path(path).parent.name

    def create_product(self, **kw):
        code = kw['permalink']
        self.products[code] = {'id': code, 'name': kw['name'], 'published': False, 'custom_permalink': code,
                               'short_url': 'https://gumroad.com/l/' + code, 'description': kw.get('description', ''),
                               'price': kw.get('price'), 'currency': kw.get('currency'), 'tags': list(kw.get('tags') or [])[:5],
                               'custom_summary': kw.get('summary', ''), 'covers': [], 'thumbnail_url': None,
                               'files': [{'id': code, 'name': 'product.zip', 'size': 1, 'filetype': 'zip'}]}
        return dict(self.products[code])

    def get_product(self, pid):
        return dict(self.products[pid])

    def list_products(self):
        return [dict(p) for p in self.products.values()]

    def enable(self, pid):
        self.products[pid]['published'] = True

    def disable(self, pid):
        self.products[pid]['published'] = False

    def delete(self, pid):
        self.products.pop(pid, None)

    def add_cover(self, *a):
        pass

    def upload_image(self, pid, path, thumbnail=False):
        product = self.products[pid]
        if thumbnail:
            product['thumbnail_url'] = f'https://files.example.com/{pid}/thumbnail.jpg'
        else:
            covers = product.get('covers') or []
            product['covers'] = covers + [{'type': 'image', 'url': f'https://files.example.com/{pid}/{len(covers)}-{Path(path).name}'}]

    def update_listing(self, pid, **fields):
        self.products[pid].update(fields)
        return dict(self.products[pid])

    def update_product(self, pid, **fields):
        return self.update_listing(pid, **fields)

    def list_sales(self, *a, **k):
        return []

    def list_categories(self):
        return []

    def list_offer_codes(self, *a):
        return []

    def __getattr__(self, name):
        from gumroad_api import APIError

        def refused(*a, **k):
            raise APIError('not in this simulation: ' + name, 422)
        return refused


def by_file(read):
    """Remember what a read-only file check said until that file changes (same path, size and write time)."""
    import copy
    seen = {}

    def cached(path):
        target = Path(path)
        real = target / 'product.zip' if target.is_dir() else target
        try:
            stat = real.stat()
        except OSError:
            return read(path)
        key = (str(real), stat.st_mtime_ns, stat.st_size, stat.st_ino)
        if key not in seen:
            seen[key] = read(path)
        return copy.deepcopy(seen[key])
    return cached


def by_tree(check):
    """Remember a read-only folder check until any file below that folder changes."""
    import copy
    seen = {}

    def cached(folder, *args, **kwargs):
        root = Path(folder)
        if args or kwargs or not root.is_dir():
            return check(folder, *args, **kwargs)
        key = (str(root), tuple(sorted((str(p.relative_to(root)), p.lstat().st_mtime_ns, p.lstat().st_size) for p in root.rglob('*'))))
        if key not in seen:
            seen[key] = check(folder)
        return copy.deepcopy(seen[key])
    return cached


def seed_history(db, count=25):
    """25 live products, like the shop on 23 Dec: their Drafts were approved and listed 20-60 days ago."""
    import draft_writer
    import guardrails
    import product_pipeline
    import tg_listed
    angles = [(spec, angle) for spec in draft_writer.PROVEN for angle in spec['angles']]
    random.Random(1).shuffle(angles)
    titles, texts = [], []
    for i, (spec, angle) in enumerate(angles[:count]):
        text = draft_writer.compose(spec, angle)
        titles.append(draft_writer.draft_uniqueness.field(text, ('PRODUCT NAME',)))
        texts.append(live_page(text, titles[-1]))
        stamp = (START - real_dt.timedelta(days=20 + i * 40 // count)).isoformat()
        aid = guardrails.request_approval('public_draft', f'Draft: {titles[-1]}', text,
                                          'score 85/100 | Checker: 85/100 | CHECKER: PASS', db)
        with product_pipeline.connect(db) as conn:
            conn.execute("UPDATE approvals SET status='approved',ts=?,decided_ts=? WHERE id=?", (stamp, stamp, aid))
            conn.execute("INSERT INTO product_deliveries(approval_id,status,notified) VALUES(?,'ready',1)", (aid,))
        tg_listed.set_listed(aid, f'https://gumroad.com/l/old{i}', db, START)
    import niche_topics
    import recipe_runner
    for path in Path(recipe_runner.RECIPES_DIR).glob('niche_*.yaml'):     # the starter topics ran long ago
        recipe = recipe_runner._load_yaml(str(path))
        with niche_topics.connect(db) as conn:
            for task in recipe['tasks']:
                parts = niche_topics.split_topic(task['payload']['topic'])
                conn.execute("INSERT OR IGNORE INTO niche_topics VALUES(?,?,'used','recipe',?,?)",
                             (recipe['name'], parts[1], START.isoformat(), START.isoformat()))
    return titles, texts


def live_page(text, title):
    """The page text of an older live product: its own words plus the blocks every page of the shop has."""
    import draft_uniqueness
    own = re.search(r'(?ms)^LISTING DESCRIPTION: (.*?)^SEARCH TAGS', text).group(1)
    name = draft_uniqueness.field(text, ('FILE FORMAT',))
    blocks = [f'{title}.', own,
              'Files included: plain text; Markdown; spreadsheet; PDF, page count, A4, US Letter. Download files total KB. How to use: Make a copy '
              'of the files. Read the instructions page first. Edit only the blank areas; keep calculations or template cells '
              'unchanged. Personal use only; do not resell or share the files.',
              'What you get: LICENSE.txt license terms (personal use) README.md how-to steps',
              f'WHO IT IS FOR Anyone who likes to plan the day or week on paper. People who want a simple page to fill in not another app. {name}',
              'HOW IT WORKS 1. Download product.zip from your receipt and unzip it. 2. Open the README first: it lists every file. Open '
              'the PDF in any free PDF reader and print at 100% (Actual size), or use it on a tablet with a PDF notes app. 3. Save your '
              'working copy; keep the original download as a backup.',
              'FORMAT + COMPATIBILITY PDF: open in a PDF reader. Print at Actual size on A4, US Letter. Markdown: open in a text or Markdown editor. LICENSE '
              'Personal use only. Read LICENSE.txt for the included terms. DELIVERY Instant download. Digital files; nothing is shipped.',
              'FAQ What will I receive? The exact files in What you get above. How do I open the files? May I resell or share the files? '
              'Personal use only; see the included license.']
    import html
    return ''.join(f'<p>{html.escape(b)}</p>' for b in blocks)


def counts(db):
    """Totals so far for each stage (a pack is counted once in every stage it passed)."""
    import guardrails
    conn = guardrails.connect(db)
    has = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def one(sql, table=None):
        return conn.execute(sql).fetchone()[0] if table is None or table in has else 0
    new = "kind='public_draft' AND id>25"
    out = {
        'idea': one("SELECT COUNT(*) FROM tasks WHERE kind='research' OR kind='draft' AND payload LIKE '%\"buffer\": true%'", 'tasks'),
        'draft': one(f'SELECT COUNT(*) FROM approvals WHERE {new}'),
        'council': one(f"SELECT COUNT(DISTINCT approval_id) FROM council_debates WHERE stage='council_summary' AND verdict='PASS' "
                       f"AND approval_id IN (SELECT id FROM approvals WHERE {new})", 'council_debates'),
        'approval': one(f"SELECT COUNT(*) FROM approvals WHERE {new} AND decided_ts IS NOT NULL AND "
                        "(status='approved' OR reason LIKE '%council%' OR reason='auto-approved')"),
        'build': one("SELECT COUNT(DISTINCT approval_id) FROM product_builds WHERE status IN ('built','awaiting_encryption','needs_fix') AND approval_id>25", 'product_builds'),
        'kit': one("SELECT COUNT(*) FROM product_deliveries WHERE status IN ('ready','prepared') AND approval_id>25", 'product_deliveries'),
    }
    conn.close()
    return out


def rejects(db):
    import collections
    import guardrails
    with guardrails.connect(db) as conn:
        rows = [r[0] for r in conn.execute("SELECT reason FROM approvals WHERE status='rejected' AND kind='public_draft' AND id>25")]
        failed = [r[0] for r in conn.execute("SELECT error FROM tasks WHERE status='failed'")]
        skipped = [r[0] for r in conn.execute("SELECT result FROM tasks WHERE status='done' AND kind='draft' AND result LIKE '%skipped%' OR result LIKE '%Waiting%'")]
    tally = collections.Counter('rejected: ' + re.split(r'[:;(]', str(r))[0].strip()[:60] for r in rows)
    tally.update('draft task failed: ' + re.sub(r'\s+', ' ', str(r))[:70] for r in failed)
    tally.update('draft task skipped' for _ in skipped)
    return dict(tally.most_common())


def simulate(days=14, seed=7, mode='good', runs=3, down_days=(5, 6), log=None, keep=None):
    """Returns {'days': [row per day], 'why': reasons, 'calls': AI calls a day}."""
    os.environ.setdefault('CHILLI_TEST', '1')
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    out = {'days': [], 'calls': []}
    with contextlib.ExitStack() as stack:
        stack.enter_context(install_clock())
        root = Path(keep or stack.enter_context(tempfile.TemporaryDirectory(prefix='supply-sim-')))
        db, products = str(root / 'robot.db'), root / 'products'
        products.mkdir(exist_ok=True)
        quiet = io.StringIO()
        Clock.now = START
        import guardrails
        import scheduler
        import product_builder
        import product_pipeline
        import workforce
        import auto_approve
        import niche_scout
        import gumroad_autolist as auto
        import recipe_runner
        import ready_buffer
        import launch_pack
        import socket

        def blocked(*a, **k):
            raise OSError('network blocked in the simulation')
        ai = FakeAI(seed, mode, down_days)
        ai.db = db
        messages = []
        for target, name, value in (
                (socket.socket, 'connect', blocked), (scheduler, 'LOCK_DIR', str(root / 'locks')),
                (guardrails, 'DB_PATH', db), (product_builder, 'PRODUCTS_DIR', str(products)),
                (launch_pack, 'PRODUCTS_DIR', str(products)), (guardrails, 'is_killed', lambda *a: False),
                (workforce, 'default_llm', lambda db_path=None: ai)):
            stack.enter_context(mock.patch.object(target, name, value))
        stack.enter_context(mock.patch.dict(os.environ, {'DB_KEY': '', 'GUMROAD_ACCESS_TOKEN': 'sim'}))
        # Speed only: marketing pictures never decide whether a pack is listed, and classify() is a pure text function.
        import format_registry
        import functools
        stack.enter_context(mock.patch.object(product_pipeline, '_marketing_lines', lambda db_path: {}))
        stack.enter_context(mock.patch.object(format_registry, 'classify', functools.lru_cache(20000)(format_registry.classify)))
        import file_facts
        import product_qa_deep
        import truth_check
        for module, name in ((product_qa_deep, '_read_png_dimensions_and_pixels'), (file_facts, 'read')):
            stack.enter_context(mock.patch.object(module, name, by_file(getattr(module, name))))
        stack.enter_context(mock.patch.object(truth_check, 'pdf_link_facts', functools.lru_cache(64)(truth_check.pdf_link_facts)))
        import cubes
        import live_rebuild
        stack.enter_context(mock.patch.object(time, 'sleep', lambda s: None))
        packs, known = cubes.load_cube_packs, {}

        def packs_once(packs_dir=None, existing_ids=None):      # the pack folder of the repo does not change here
            import copy
            key = (packs_dir, frozenset(existing_ids or ()))
            if key not in known:
                known[key] = packs(packs_dir, set(existing_ids) if existing_ids else existing_ids)
            return copy.deepcopy(known[key])
        stack.enter_context(mock.patch.object(cubes, 'load_cube_packs', packs_once))
        import selltest_doctor
        from PIL import Image
        stack.enter_context(mock.patch.object(live_rebuild, 'run_daily', lambda *a, **k: []))   # refreshes OLD live packs only
        for module, name in ((selltest_doctor, 'kit_ok'), (truth_check, 'check')):
            stack.enter_context(mock.patch.object(module, name, by_tree(getattr(module, name))))
        saver = Image.Image.save
        stack.enter_context(mock.patch.object(Image.Image, 'save', lambda self, fp, format=None, **k: saver(
            self, fp, format, **({**k, 'compress_level': 1, 'optimize': False} if str(format or fp).lower().endswith('png') else k))))
        import notify
        stack.enter_context(mock.patch.object(notify, 'send', lambda text, *a, **k: messages.append(text) or True))
        import llm_router
        stack.enter_context(mock.patch.object(llm_router, 'chat', lambda prompt, *a, **k: ai(prompt)))
        with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            guardrails.connect(db).close()
            workforce.connect(db).close()
            shop = FakeGumroad(*seed_history(db))
            auto.put('probe', {'ok': True, 'at': START.isoformat()}, db)
            auto.put('enabled', True, db)
        for day in range(days):
            before = counts(db)
            ai.day, ai.calls = day, 0
            listed = []
            for step in range(runs):   # one owner (IST) day: 21:17 UTC of the evening before = the night idea slot, then on
                Clock.now = START + real_dt.timedelta(days=day, hours=-3 + step * 24 // runs, minutes=17)
                with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                    scheduler.run_now(db_path=db)
                    workforce.run_once(max_tasks=15, db_path=db, llm=ai)
                    auto_approve.auto_decide_drafts(db, Clock.now)
                    niche_scout.run(db, products, Clock.now, brainstorm=lambda prompt: '[]')
                    if hasattr(product_builder, '_build_all'):
                        product_builder._build_all(argparse.Namespace(db=db, max=2, budget_seconds=600))
                    pack_step(product_pipeline, product_builder, db, products)
                    listed += auto.run(db, products, Clock.now, shop, messages.append)
            after = counts(db)
            ready = ready_now(db, products)
            row = {'day': day + 1, **{k: after[k] - before[k] for k in after}, 'listed': len(listed),
                   'ready_waiting': ready, 'ai_calls': ai.calls, 'ai': 'down' if ai.mode == 'down' or day in ai.down_days else 'up',
                   'paid': len([a for a in listed if a and is_paid(a, db)])}
            out['days'].append(row)
            if log:
                log(row)
        if keep:
            (root / 'shop.json').write_text(json.dumps(shop.products))
        out['why'] = rejects(db)
        out['stuck'] = stuck(db)
        out['holds'] = holds(db)
        out['messages'] = len(messages)
        out['stdout_tail'] = quiet.getvalue()[-1500:]
    return out


def is_paid(aid, db):
    import guardrails
    return bool(guardrails.get_approval(aid, db)) and not __import__('gumroad_samples').rows(db) or \
        aid not in {s['aid'] for s in __import__('gumroad_samples').rows(db)} | \
        {b['aid'] for b in __import__('gumroad_bundles').rows(db)}


def pack_step(pipeline, builder, db, products):
    """The workflow's 'Pack private products' step: encryption itself is not simulated, its receipt is."""
    archive = Path(products).parent / 'products.enc'
    archive.write_bytes(b'Salted__simulation')
    pipeline.mark_encrypted(db, str(products), str(archive))


def ready_now(db, products):
    """Packs that would pass every listing gate right now and are not listed (no limit of 4)."""
    import selltest
    import tg_listed
    done = set(tg_listed.listed_ids(db))
    held = held_ids(db)
    return len([p for p in selltest.candidates(db, products) if p['id'] not in done and p['id'] not in held])


def held_ids(db):
    """Packs the listing gate refused (a held pack is not 'ready')."""
    import gumroad_autolist as auto
    with auto.connect(db) as conn:
        return {int(k.rsplit('_', 1)[-1]) for k, v in conn.execute("SELECT key,value FROM gumroad_settings WHERE key LIKE 'truth_hold_%'")
                if json.loads(v) and k.rsplit('_', 1)[-1].isdigit()}


def stuck(db):
    import collections
    import product_pipeline
    with product_pipeline.connect(db) as conn:
        rows = conn.execute("SELECT status,reason FROM product_deliveries WHERE approval_id>25 AND status NOT IN ('ready','prepared')").fetchall()
    return dict(collections.Counter(f'{s}: ' + re.sub(r'#\d+', '#N', str(r or ''))[:110] for s, r in rows).most_common(12))


def holds(db):
    import collections
    import gumroad_autolist as auto
    with auto.connect(db) as conn:
        kinds = {r[0]: r[1] for r in conn.execute("SELECT 'truth_hold_'||id, kind FROM approvals")}
        rows = [dict(r, reasons=[kinds.get(k, 'bundle') + ': ' + r['reasons'][0]]) for k, r in
                ((k, json.loads(v)) for k, v in conn.execute("SELECT key,value FROM gumroad_settings WHERE key LIKE 'truth_hold_%'")) if r]
        failed = conn.execute("SELECT COUNT(*) FROM gumroad_attempts WHERE state!='listed'").fetchone()[0]
    out = dict(collections.Counter(str(r['reasons'][0])[:90] for r in rows if r))
    if failed:
        out['Gumroad attempts not listed'] = failed
    last = auto.get('last_fail', None, db)
    if last:
        out['last_fail: ' + last['reason'][:90]] = 1
    return out


def table(result):
    head = ('day', 'ai') + STAGES + ('ready_waiting',)
    lines = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for row in result['days']:
        shown = dict(row, sellable=row['kit'])
        lines.append('| ' + ' | '.join(str(shown.get(k, '')) for k in head) + ' |')
    return '\n'.join(lines)


MATRIX = (('good', 7), ('good', 11), ('weak', 7), ('down', 7))


def matrix(args):
    """Independent scenarios in separate processes, so one command answers in about the time of one scenario."""
    import subprocess
    jobs = [subprocess.Popen([sys.executable, __file__, '--days', str(args.days), '--runs', str(args.runs), '--ai', mode,
                              '--seed', str(seed)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            for mode, seed in MATRIX]
    code = 0
    for (mode, seed), job in zip(MATRIX, jobs):
        text = job.communicate()[0]
        code = code or job.returncode
        print(f'## AI {mode}, seed {seed}\n\n{text}')
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--days', type=int, default=14)
    parser.add_argument('--seed', type=int, default=7)
    parser.add_argument('--ai', choices=('good', 'weak', 'down'), default='good')
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--matrix', action='store_true', help='good, weak and down AI plus a second seed, side by side (4 processes)')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--keep', help='folder outside the repo for the database and packs')
    args = parser.parse_args(argv)
    err = sys.stderr
    if args.matrix:
        return matrix(args)
    result = simulate(args.days, args.seed, args.ai, args.runs, keep=args.keep, log=lambda row: print(row, file=err, flush=True))
    good = sum(r['listed'] >= 2 for r in result['days'])
    print(json.dumps(result, indent=1) if args.json else table(result))
    print(f"2 listed on {good} of {args.days} days; fewest ready packs waiting after day 3: "
          f"{min([r['ready_waiting'] for r in result['days'][3:]] or [0])}")
    for name in ('why', 'stuck', 'holds'):
        for key, value in result[name].items():
            print(f'  {name}: {value} x {key}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
