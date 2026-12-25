"""V5-H: sixty days with five owners, on the real card engine with a temporary database. Nothing is sent, no network, no clock.

    python3 tools/sixty_days.py [days]          # the table; five owners side by side

good       does every step                    lazy      answers about every fourth card and mostly presses "later"
mixed      presses old and wrong buttons      away      like good, but gone for two weeks (days 20 to 33)
repeats    asks the same questions all day
What the robot would see on the real sites after a step (website live, channel connected) is set by hand the next morning."""
import datetime as dt
import io
import os
import random
import re
import sqlite3
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OWNERS = ('good', 'lazy', 'mixed', 'away', 'repeats')
FIRST = dt.datetime(2026, 12, 28, 4, tzinfo=dt.timezone.utc)
CHAT = '4242'


class Owner:
    def __init__(self, kind, home):
        import gumroad_autolist as auto
        import guardrails
        self.kind, self.home, self.db = kind, str(home), str(Path(home) / 'robot.db')
        guardrails.connect(self.db).close()
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(1,'2026-12-19','public_draft','Budget Pack','{}','approved')")
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-12-20','listed','p1','https://gumroad.com/l/p1','sheets','Budget Pack')")
        import tg_listed
        tg_listed.set_listed(1, 'https://gumroad.com/l/p1', self.db)
        self.random, self.now = random.Random(kind), FIRST
        self.sent, self.old_buttons, self.problems, self.offered = [], [], [], []
        self.cards = self.replies = self.dead = 0
        self.world = []

    # ---- the chat ----
    def ctx(self):
        keep = lambda *a, **k: True  # noqa: E731
        return {'chat_id': CHAT, 'db_path': self.db, 'now': self.now, 'products_dir': self.home, 'send_photo': keep, 'send_document': keep,
                'send_media_group': keep, 'send_text': lambda text, keyboard=None, **k: self.sent.append((str(text), keyboard)) or True}

    def say(self, text):
        import tg_today
        self.sent = []
        found = tg_today.handle(text, self.ctx())
        if found and found.get('text'):
            self.sent.append((found['text'], found.get('keyboard')))
        self.replies += 1
        if not self.sent:
            self.dead += 1
            self.problems.append(f'no answer to: {text}')
            return ''
        last = self.sent[-1][0]
        lines = last.split('\n')
        if len(lines) > 5 or not lines[-1].startswith('Next:') or last.count('Next:') != 1:
            self.problems.append('form: ' + last[:160])
        if self.buttons():
            self.old_buttons = (self.old_buttons + self.buttons())[-40:]
        return last

    def buttons(self):
        rows = self.sent[-1][1] if self.sent else None
        return [b for row in rows for b in row] if isinstance(rows, list) else []

    @staticmethod
    def address(row):
        """The address the open step really asks for."""
        return {'reviews': 'https://gumroad.com/l/p1/free10', 'affiliate': 'https://shop.gumroad.com/affiliates'}.get(row['key'], 'https://contra.com/someone')

    # ---- what the sites show after his step ----
    def settle(self):
        import gumroad_autolist as auto
        import site_health
        for key in self.world:
            if key == 'setup:site':
                auto.put(site_health.STATE_KEY, {'state': 'live'}, self.db)
            elif key == 'tag':
                import site_launch_check
                auto.put(site_launch_check.STATE_KEY, dict(site_launch_check.saved(self.db), verify={'pinterest': 'live'}), self.db)
            elif key == 'setup:channel':
                auto.put('public_channel', '@testchannel', self.db)
        self.world = []

    # ---- one day ----
    def work(self, most=14):
        """Press through the card as somebody who really does it."""
        import gumroad_autolist as auto
        import today_card as card
        last = self.say(card.START)
        for _ in range(most):
            row, n = card.current(self.db, self.now, self.home)
            if row is None:
                return
            step = row['steps'][n]
            choices = [label for label, _c in step['choices'] if not label.startswith('👀')]
            if row['key'] == 'pinterest' and '2/4' in row['words']:          # the tag goes to the inbox, which saves it
                import google_verification
                auto.put(google_verification.PINTEREST_KEY, 'a' * 32, self.db)
                self.world.append('tag')
                return
            if step['paste']:
                last = self.say('/link ' + self.address(row))
            elif choices:
                last = self.say(choices[0])
            else:
                last = self.say(next((b for b in self.buttons() if b.startswith(card.DONE)), card.LATER))
            self.world.append(row['key'])
            after, m = card.current(self.db, self.now, self.home)
            if after and (after['key'], after['words'], m) == (row['key'], row['words'], n):
                self.problems.append(f"stuck at {row['key']} step {n + 1}: {last[:120]}")
                self.say(card.LATER)

    def day(self, number):
        import today_answers
        import today_card as card
        self.settle()
        kept = []
        kind = card.run(self.db, self.now, send=lambda text, keyboard: kept.append((text, keyboard)) or True, products_dir=self.home)
        if kind == 'ask':
            self.cards += 1
            card.set_on(True, self.db)
            kept.clear()
            return
        if kind:
            self.cards += 1
            self.sent = kept[-1:]
            self.offered.append((number, tuple((card.state(self.db).get('plan') or {}).get('keys') or ())))
            self.old_buttons = (self.old_buttons + self.buttons())[-40:]
        if self.kind == 'good' or self.kind == 'away' and not 20 <= number < 34:
            if kind:
                self.work()
        elif self.kind == 'lazy' and kind and self.random.random() < .25:
            self.say(card.START)
            self.say(card.LATER if self.random.random() < .6 else next((b for b in self.buttons() if b.startswith(card.DONE)), card.LATER))
        elif self.kind == 'mixed':
            for _ in range(self.random.randint(1, 5)):
                pool = self.old_buttons + [card.BACK, card.ALL, card.HELP, '✅ Ayyindi (3/9)', '/link https://example.com/x', '/today back', '/today list', 'tarvata?', card.MORE]
                pressed = self.random.choice(pool)
                if pressed.startswith('🔁') or pressed not in ('📋 Naa panulu',) and self.known(pressed):
                    self.say(pressed)
        elif self.kind == 'repeats':
            asked = [q for _f, qs in today_answers.QUESTIONS for q in qs]
            for text in ['ivala emi cheyali?'] * 2 + self.random.sample(asked, 2):
                self.say(text)
            if number % 3 == 0:
                self.work(4)

    def known(self, text):
        """Buttons of a step that is closed belong to nobody: the inbox answers them, not the card."""
        import today_card as card
        fixed = (card.START, card.LATER, card.NEVER, card.HELP, card.BACK, card.ALL, card.MORE)
        return text in fixed or text.startswith(('✅ Ayyindi', '/', 'tarvata'))


def _quick(real):
    def connect(*args, **more):
        conn = real(*args, **more)
        conn.execute('PRAGMA synchronous=OFF')                    # a throw-away database need not wait for the disk
        return conn
    return connect


def live(kind, days=60):
    """One owner; returns the row of the table."""
    import today_card as card
    import today_tasks
    with tempfile.TemporaryDirectory(prefix='sixty-') as home, mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT), \
            mock.patch('sqlite3.connect', _quick(sqlite3.connect)):
        owner = Owner(kind, home)
        log = io.StringIO()
        real, memo = today_tasks.collect, {}

        def collect(db_path=None, now=None, products_dir=None, problems=None):
            stamp = tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in sorted(Path(home).glob('robot.db*')))      # same database, same list
            if memo.get('stamp') != (stamp, now):
                memo.update(rows=real(db_path, now, products_dir, problems), stamp=None)
                memo['stamp'] = (tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in sorted(Path(home).glob('robot.db*'))), now)
            return [dict(r, steps=[dict(s) for s in r['steps']]) for r in memo['rows']]
        with redirect_stdout(log), mock.patch.object(today_tasks, 'collect', side_effect=collect):
            for number in range(days):
                owner.now = FIRST + dt.timedelta(days=number)
                owner.day(number)
        rows = card.state(owner.db).get('log') or []
        run = most = 0
        before = ()
        for _n, keys in owner.offered:                         # nagging: the same card again and again
            run = run + 1 if keys == before else 1
            before, most = keys, max(most, run)
        return {'owner': kind, 'cards': owner.cards, 'offered': sum(len(k) for _n, k in owner.offered), 'done': sum(r['how'] == 'done' for r in rows),
                'minutes': sum(r['minutes'] for r in rows), 'busiest': max((sum(r['minutes'] for r in rows if r['day'] == d) for d in {r['day'] for r in rows}), default=0),
                'replies': owner.replies, 'same_card': most, 'dead': owner.dead, 'problems': owner.problems + re.findall(r'today \w+ [^\n]*skipped: \w+', log.getvalue())}


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(live, OWNERS, [days] * 5))
    print('| Owner | Cards | Tasks offered | Tasks done | Minutes | Busiest day | Answers | Same card in a row | No answer |\n|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        print(f"| {r['owner']} | {r['cards']} | {r['offered']} | {r['done']} | {r['minutes']} | {r['busiest']} min | {r['replies']} | {r['same_card']} | {r['dead']} |")
    for r in rows:
        for text in sorted(set(r['problems']))[:12]:
            print(r['owner'], '!', text)
    return 1 if any(r['problems'] for r in rows) else 0


if __name__ == '__main__':
    sys.exit(main())
