#!/usr/bin/env python3
"""Y3-J-1: what stands on his phone in one ordinary week, on one bad day and on the day of the first sale.

  python tools/phone_week.py [week|bad|sale ...]        # docs/y3-pictures/*.png

The robot's own cards, answers and message budget; the "normal" stand-in robot of tools/phone_answers.py; nothing is sent.
"""
import contextlib
import datetime as dt
import io
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import phone_answers as pa  # noqa: E402

OUT = ROOT / 'docs' / 'y3-pictures'
DAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
# what he writes in that week, after the morning card and before the evening card
WEEK = {0: ['▶️ Start'], 1: ['sales entha'], 2: ['adi run ayinda'], 3: ['drafts enni? orders unda?'], 4: [], 5: ['em chesav ee vaaram'], 6: []}


class Phone(pa.Phone):
    """The stand-in phone with a clock; talk = [(day, 'him' | 'robot' | 'photo', text)] of everything that was shown."""

    def __enter__(self):
        super().__enter__()
        import notify
        import telegram_inbox as inbox
        self.talk, self.day, self.now = [], 0, None
        show = lambda _t, _c, text, *a, **k: self.talk.append((self.day, 'robot', phone_text(text))) or True  # noqa: E731

        def phone_text(text):
            import phone_easy
            return phone_easy.say(inbox._scrub_outgoing(text))
        for patched in (patch.object(notify, '_post', show), patch.object(notify, '_telegram_configured', return_value=(True, 'x', pa.CHAT))):
            self.stack.enter_context(patched)
        import today_card
        self.stack.enter_context(patch.object(today_card, '_sender', lambda db: lambda text, keyboard=None: show('', '', text)))
        import away_mode
        seen = away_mode.seen
        self.stack.enter_context(patch.object(away_mode, 'seen', lambda db=None, now=None: seen(db, now or self.now)))      # his messages carry the played clock too
        self.fresh()
        return self

    def morning(self, now):
        import cowork_channel
        import message_diet
        import notify
        self.now = now
        with contextlib.redirect_stdout(io.StringIO()):
            cowork_channel.robot_day(self.db, now)
            message_diet.scheduled(lambda text: notify.send(text, self.db, now), self.db, now)

    evening = morning

    def says(self, text):
        self.talk.append((self.day, 'him', text))
        for kind, said, _b in self.go_on(text)['messages']:
            self.talk.append((self.day, 'photo' if kind != 'text' else 'robot', said))

    def event(self, text, now):
        import message_diet
        import notify
        if text in (message_diet.INCIDENT_TEXT, message_diet.FIXED_TEXT):          # these two are sent as urgent by the save step
            with contextlib.redirect_stdout(io.StringIO()):
                message_diet.dispatch(text, lambda value: notify._post('', '', value), self.db, now, 'urgent')
            return
        with contextlib.redirect_stdout(io.StringIO()):
            notify.send(text, self.db, now)


def monday():
    today = dt.datetime.now(dt.timezone.utc).date()
    return dt.datetime.combine(today - dt.timedelta(days=today.weekday()), dt.time(), dt.timezone.utc)


def week(home):
    import today_card
    with Phone('normal', home) as phone:
        today_card.set_on(True, phone.db)
        for day in range(7):
            phone.day, start = day, monday() + dt.timedelta(days=day)
            phone.morning(start + dt.timedelta(hours=3, minutes=30))
            for words in WEEK[day]:
                phone.says(words)
            phone.evening(start + dt.timedelta(hours=14, minutes=30))
        return phone.talk


def bad(home):
    """Shop away, save broken for a while, a file that does not pass."""
    import gumroad_autolist as auto
    import message_diet
    with Phone('normal', home) as phone:
        start = monday() + dt.timedelta(days=2)
        auto.put('probe', {'ok': False, 'reason': 'API timeout leda network ledu'}, phone.db)
        phone.morning(start + dt.timedelta(hours=3, minutes=30))
        phone.event(message_diet.INCIDENT_TEXT, start + dt.timedelta(hours=6))
        phone.event('Robot 3 gantalu aagindi; malli start try chestondi.\nNext: /health chudandi.', start + dt.timedelta(hours=7))
        phone.says('emaina problem unda')
        phone.says('enduku kotha product pettaledu')
        phone.event(message_diet.FIXED_TEXT, start + dt.timedelta(hours=9))
        phone.evening(start + dt.timedelta(hours=14, minutes=30))
        return phone.talk


def sale(home):
    with Phone('sale', home) as phone:
        start = dt.datetime.combine(dt.datetime.now(dt.timezone.utc).date(), dt.time(), dt.timezone.utc)
        phone.event('Sale vachindi 🎉 Couples Shared Budget Spreadsheet\nMee modati sale! Buyer ki files Gumroad pampindi.\nNext: /sales', start + dt.timedelta(hours=8))
        for words in ('nijama?', 'sales entha', 'ippudu nenu em cheyali'):
            phone.says(words)
        phone.evening(start + dt.timedelta(hours=14, minutes=30))
        return phone.talk


FESTIVAL = {0: ['▶️ Start'], 1: ['naku jwaram ga undi', 'ee roju nenu pani cheyalenu'], 2: ['shop open avvatledu', 'em problem undi'], 3: ['ee roju pandaga', 'happy sankranti'],
            4: ['ninna em ayindi', 'nenu em cheyali'], 5: ['repu messages vaddu'], 6: []}


def festival(home):
    """Endless list 7: the week of Sankranti 2027 (Monday 11 January) with a sick Tuesday and the shop away on Wednesday and Thursday."""
    import gumroad_autolist as auto
    import message_diet
    import today_card
    with Phone('normal', home) as phone:
        today_card.set_on(True, phone.db)
        for day in range(7):
            phone.day, start = day, dt.datetime(2027, 1, 11, tzinfo=dt.timezone.utc) + dt.timedelta(days=day)
            if day == 2:
                auto.put('probe', {'ok': False, 'reason': 'API timeout leda network ledu'}, phone.db)
            phone.morning(start + dt.timedelta(hours=3, minutes=30))
            if day == 2:
                phone.event(message_diet.INCIDENT_TEXT, start + dt.timedelta(hours=6))
            for words in FESTIVAL[day]:
                phone.says(words)
            if day == 3:
                auto.put('probe', {'ok': True}, phone.db)
                phone.event(message_diet.FIXED_TEXT, start + dt.timedelta(hours=9))
            phone.evening(start + dt.timedelta(hours=14, minutes=30))
        return phone.talk


def sheet(name, title, talk, columns):
    """Every day is one narrow phone; several stand beside each other."""
    from PIL import Image

    import phone_pictures as pictures
    pictures.OUT, screens = Path(tempfile.mkdtemp()), []
    for day in sorted({d for d, _w, _t in talk}):
        rows = [('robot' if who == 'photo' else who, text if who != 'photo' else '[photo] ' + text) for d, who, text in talk if d == day and text]
        screens.append(Image.open(pictures.screen(f'{day}.png', DAYS[day] if columns > 1 else title, rows)).convert('RGB'))
    lines = [screens[i:i + columns] for i in range(0, len(screens), columns)]
    scale = .62 if columns > 1 else 1
    lines = [[s.resize((int(s.width * scale), int(s.height * scale))) for s in line] for line in lines]
    gap, wide = 18, max(sum(s.width + 18 for s in line) for line in lines)
    image = Image.new('RGB', (wide + gap, sum(max(s.height for s in line) + gap for line in lines) + gap), '#8fa3ad')
    y = gap
    for line in lines:
        x = gap
        for shown in line:
            image.paste(shown, (x, y))
            x += shown.width + gap
        y += max(s.height for s in line) + gap
    OUT.mkdir(parents=True, exist_ok=True)
    image.quantize(48).save(OUT / name, optimize=True)
    return OUT / name


def show(name, talk):
    robot = [t for _d, who, t in talk if who == 'robot']
    own = [sum(1 for d, who, _t in talk if d == day and who == 'robot') - sum(1 for d, who, _t in talk if d == day and who == 'him') for day in range(7)]
    print(f'{name}: {len(robot)} messages of the robot, without being asked per day {own}')
    for d, who, text in talk:
        print(f'  {d} {who}: ' + text.replace('\n', ' / ')[:330])


def main(argv):
    home = Path(os.environ['HOME']) / 'phone-worlds'
    if not (home / 'ready.txt').is_file():
        pa.build(home)
    for what, call, name, title, columns in (('festival', festival, '', '', 4), ('week', week, 'week.png', '', 4), ('bad', bad, 'bad-day.png', 'A bad day', 1), ('sale', sale, 'first-sale.png', 'The day of the first sale', 1)):
        if argv and what not in argv:
            continue
        talk = call(home)
        if not name:                                      # only words, no picture
            show(what, talk)
            continue
        path = sheet(name, title, talk, columns)
        robot = [t for _d, who, t in talk if who == 'robot']
        print(f'{path.name}: {path.stat().st_size // 1024} KB, {len(robot)} messages of the robot, {sum(len(t.split()) for t in robot)} words')
        for d, who, text in talk:
            print(f'  {d} {who}: ' + text.replace('\n', ' / ')[:330])


if __name__ == '__main__':
    main(sys.argv[1:])
