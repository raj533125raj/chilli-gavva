#!/usr/bin/env python3
"""Y6-D-3 (gate G4): every door to the outside for fourteen days, against a stand-in of its service. Nothing real is called.

    python3 tools/sell_doors.py [--doors pinterest,memes] [--json] [--table docs/Y6-DOORS.md]

What the stand-ins do is taken from the services' own pages, read on 30 December 2026:
  Telegram   https://core.telegram.org/bots/api and /bots/faq      ok false + error_code; about one message a second in one chat, then 429
  YouTube    https://developers.google.com/youtube/v3/docs/errors  401 authError; 403 quotaExceeded, forbidden; 400 refused
  Instagram  https://developers.facebook.com/docs/instagram-platform/content-publishing
             container FINISHED, IN_PROGRESS, ERROR, EXPIRED after 24 hours; 50 or 100 posts a day (the page names both numbers)
  Amazon     https://kdp.amazon.com/en_US/help/topic/G202172740    two new titles a week per format, the week starts Sunday 00:00 UTC
  Pinterest  its page needs a script to show anything: codes 400, 401, 403, 429 are taken from our own client. Not checked.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
from unittest import mock
from urllib import error

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
START = dt.datetime(2027, 2, 1, tzinfo=dt.timezone.utc)
HOURS, DAYS = (4, 8, 12), 14                                   # 09:30, 13:30, 17:30 in India
CASES = ('good', 'key', 'refused', 'limit', 'lost', 'off', 'missing', 'again')
POSTING, HAND = ('pinterest', 'channel', 'youtube', 'instagram', 'memes'), ('facebook', 'partners', 'books', 'orders')
CODES = {'key': 401, 'refused': 400, 'limit': 429}


def png(n):
    from PIL import Image
    out = io.BytesIO()
    Image.new('RGB', (120, 180), (n * 7 % 255, n * 13 % 255, n % 255)).save(out, 'PNG')
    return out.getvalue()


class Service:
    """The other side: what became public, and how it answers today."""
    def __init__(self, case):
        self.case, self.day, self.public, self.tries, self.made = case, 0, [], [], 0

    def answer(self):
        if self.case in ('key', 'refused') or self.case == 'again' and self.day < 6:
            return CODES.get(self.case, 401)
        if self.case == 'limit' and self.day in (4, 5):
            return 429
        return 'lost' if self.case == 'lost' and self.day in (3, 8) else 200

    def post(self, thing):
        """The one call that makes something public."""
        self.tries.append(self.day)
        how = self.answer()
        if how in (200, 'lost'):
            self.public.append((self.day, str(thing)))
        if how == 'lost':
            raise TimeoutError('answer lost')
        if how != 200:
            raise error.HTTPError('https://service.invalid', how, 'no', {}, io.BytesIO(b'{}'))
        return f'id{len(self.public)}'

    def open(self, request, timeout=None):
        url = request if isinstance(request, str) else request.full_url
        data = None if isinstance(request, str) else request.data
        reply = lambda body, headers=None: type('Answer', (io.BytesIO,), {'headers': headers or {}, 'status': 200})(body if isinstance(body, bytes) else json.dumps(body).encode())
        if 'api.pinterest.com/v5/pins' in url:
            return reply({'id': self.post(json.loads(data)['title'])})
        if 'oauth2.googleapis.com' in url:
            return reply({'access_token': 'a'})
        if 'upload_id=' in url:
            return reply({'id': self.post(hashlib.sha256(data).hexdigest())})
        if 'googleapis.com/upload' in url:
            return reply(b'', {'Location': 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=x'})
        if 'youtube.com/oembed' in url:
            return reply({'title': 'x'})
        if url.endswith('/media_publish'):
            return reply({'id': self.post(json.loads(data)['creation_id'][:-4])})
        if url.endswith('/media'):
            if self.answer() not in (200, 'lost'):
                self.post('x')
            self.made += 1
            text = json.loads(data)
            return reply({'id': (text['caption'][4:] if 'caption' in text else '9') + f'{self.made:04d}'})
        if 'fields=status_code' in url:
            return reply({'status_code': 'FINISHED'})
        if '/instagram/' in url:
            return reply(url.encode())
        raise AssertionError('unknown address ' + url)

    def telegram(self, _target, *more):
        try:
            self.post(more)
            return True
        except (OSError, error.HTTPError):
            return False


class World:
    def __init__(self, door, case, folder):
        import gumroad_autolist as auto
        import tg_listed
        self.door, self.case, self.auto = door, case, auto
        self.db, self.products, self.net = str(folder / 'robot.db'), folder / 'products', Service(case)
        self.products.mkdir()
        self.said, self.now = [], START
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        self.links = {aid: f'https://shop.gumroad.com/l/pack-{aid}' for aid in range(1, 21)}
        with auto.connect(self.db) as conn:
            for aid, url in self.links.items():
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2027-01-01','listed',?,?,'x',?)", (aid, f'p{aid}', url, f'Calm Planner {aid}'))
        for aid, url in self.links.items():
            assert auto.guardrails.request_approval('public_draft', f'Calm Planner {aid}', 'A calm planner.', db_path=self.db) == aid
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET status='approved'")
        for aid, url in self.links.items():
            assert tg_listed.set_listed(aid, url, self.db, START)['ok']
        self.env = {} if case == 'missing' else {n: '123' for names in __import__('switch_board').SECRETS.values() for n in names}

    def stock(self):
        if self.door == 'pinterest':
            for aid in range(1, 13):
                out = self.products / str(aid) / 'premium' / 'pins'
                out.mkdir(parents=True)
                pins = [{'file': f'{n}.png', 'title': f'Pin {aid} {n}', 'titles': [f'Pin {aid} {n} A', f'Pin {aid} {n} B'], 'description': 'A calm page.',
                         'link': self.links[aid], 'design': 'A'} for n in range(3)]
                for n in range(3):
                    (out / f'{n}.png').write_bytes(png(aid * 3 + n))
                (out / 'pins.json').write_text(json.dumps({'pins': pins}))
        elif self.door == 'channel':
            import public_channel
            (self.products / 'c').mkdir()
            for aid, url in self.links.items():
                cover = self.products / 'c' / f'{aid}.png'
                cover.write_bytes(png(aid))
                public_channel.enqueue(SimpleNamespace(name=f'Calm Planner {aid}', sample_parent=0, summary='Plan one day on one page.', aid=aid, cover_path=str(cover)),
                                       url, f'p{aid}', self.db, self.products)
        elif self.door == 'memes':
            import meme_channel
            for n in range(45):
                assert meme_channel.add(png(n), self.db, str(self.products), START) == 'added'
        elif self.door == 'instagram':
            import instagram_drafts
            import selltest_site
            for aid in self.links:
                out = instagram_drafts.root(self.products) / str(aid)
                out.mkdir(parents=True)
                base = selltest_site.base_url(self.db).rstrip('/') + f'/instagram/{aid}/'
                (out / 'caption.txt').write_text(f'pack{aid}')
                (out / 'draft.json').write_text(json.dumps({'files': {f'slide{i}.jpg': hashlib.sha256((base + f'slide{i}.jpg').encode()).hexdigest() for i in range(1, 6)}}))
        elif self.door == 'youtube':
            for aid in self.links:
                (self.products / f'{aid}.mp4').write_bytes(b'video%d' % aid)

    def owner(self, on):
        """The owner's own words, through the owner's own commands."""
        ctx = {'chat_id': '12345', 'db_path': self.db, 'now': self.now, 'products_dir': str(self.products)}
        if self.door == 'channel':
            if on and self.case == 'missing':
                __import__('tg_channel').handle('/channel on', ctx)
            elif on:
                self.auto.put('connected_public_channel', '@calm_shop', self.db)
                self.auto.put('public_channel', '@calm_shop', self.db)
            else:
                __import__('tg_channel').handle('/channel off', ctx)
        elif self.door == 'memes':
            if on and self.case != 'missing':
                __import__('tg_memes').handle('/memechannel @calm_memes', ctx)
            __import__('tg_memes').handle('/memes ' + ('on' if on else 'off'), ctx)
        elif self.door == 'pinterest':
            __import__('tg_golive').handle('/golive door 1 ' + ('on' if on else 'off'), ctx)
        else:
            __import__({'youtube': 'tg_youtube', 'instagram': 'tg_instagram'}[self.door]).handle(f"/{self.door} {'on' if on else 'off'}", ctx)

    def robot(self):
        import switch_board
        if self.door == 'pinterest':
            import pinterest_api
            pinterest_api.run(self.db, self.products, self.now, self.env, pinterest_api.Client('t', '1', self.net.open) if self.env else None, send=lambda text, **_k: True)
        elif self.door == 'channel':
            import channel_queue
            import channel_tips
            import public_channel
            public_channel.run(self.db, self.products, self.now, lambda target, path, text: self.net.telegram(target, Path(path).name))
            channel_tips.run(self.db, self.now, self.net.telegram)
            channel_queue.run(self.db, self.now, self.net.telegram)
        elif self.door == 'youtube':
            import youtube_upload
            youtube_upload.check_test(self.db, self.now, self.net.open)
            if youtube_upload.test_state(self.db).get('state') == 'public' and not self.said_yes:
                self.said_yes = True
                self.owner(True)                                # the test was public: the owner says yes to the daily one
            for aid in self.links:
                if (youtube_upload.state(aid, self.db) or ('',))[0] in ('', 'failed'):
                    client = youtube_upload.Client('a', 'b', 'c', self.net.open) if self.env else None
                    youtube_upload.upload_short(aid, self.products / f'{aid}.mp4', f'Calm Planner {aid}', self.db, self.now, self.env, client)
                    break
        elif self.door == 'instagram':
            import instagram_api
            with mock.patch.dict(os.environ, self.env):
                instagram_api.run(self.db, self.products, self.now)
        elif self.door == 'memes':
            import meme_channel
            meme_channel.run(lambda target, path, text: self.net.telegram(target, hashlib.sha256(Path(path).read_bytes()).hexdigest()), self.db, str(self.products), self.now)
        switch_board.run(self.db, self.now, self.env)

    said_yes = False


def posting(door, case):
    """Faults of one door in one case, fourteen days, three robot runs a day."""
    import design_review
    import instagram_drafts
    import message_diet
    import pin_designs
    import pin_ready
    import post_planner
    import switch_board
    import urllib.request
    faults = []
    with tempfile.TemporaryDirectory(prefix='sell-doors-') as tmp:
        world = World(door, case, Path(tmp))
        net, limit = world.net, switch_board.DOORS[door][2]
        packs = [(aid, url, world.products / str(aid)) for aid, url in world.links.items()]
        pinned = lambda db=None: packs[:12]
        with mock.patch.object(switch_board, 'measure', lambda *a, **k: 0), mock.patch.object(switch_board, '_say', lambda text, *_a: world.said.append((net.day, text))), \
                mock.patch.object(message_diet, 'enqueue', lambda *a, **k: True), mock.patch.object(pin_designs, '_approved', pinned), \
                mock.patch.object(pin_ready, 'check_ready_pin', lambda *a: []), mock.patch.object(post_planner, 'refresh_ready_plan', lambda *a, **k: None), \
                mock.patch.object(post_planner, 'load_plan', lambda *a: []), mock.patch.object(design_review, 'live_packs', lambda db=None: [(a, f'p{a}', u) for a, u in world.links.items()]), \
                mock.patch.object(design_review, 'pack_folder', lambda aid, products=None: world.products), \
                mock.patch.object(instagram_drafts, 'build', lambda aid, *a: instagram_drafts.root(world.products) / str(aid)), \
                mock.patch.object(urllib.request, 'build_opener', lambda *a: SimpleNamespace(open=net.open)), mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': '12345'}):
            world.stock()
            world.now = START - dt.timedelta(days=1)
            if door != 'pinterest':                              # Pinterest's first yes is the key itself
                world.robot()
                if net.tries:
                    faults.append('posted before the owner said yes')
            switch_board.run(world.db, world.now, {})
            for day in range(1, DAYS + 1):
                net.day, world.now = day, START + dt.timedelta(days=day, hours=1)
                if day == 1 and door != 'pinterest' or case == 'off' and day == 10 or case == 'again' and day == 7:
                    world.owner(True)
                for number, hour in enumerate(HOURS):
                    world.now = START + dt.timedelta(days=day, hours=hour)
                    if case == 'off' and day == 6 and number == 1:
                        world.owner(False)
                        shut = len(net.tries)
                    world.robot()
                if case == 'off' and day == 9 and len(net.tries) != shut:
                    faults.append('posted while it was OFF')
            text = '\n'.join(t for _d, t in world.said)
            by_day = {d: sum(x == d for x, _t in net.public) for d in range(1, DAYS + 1)}
            page, card = switch_board.door_text(switch_board.number(door), world.db, world.now), switch_board.card(world.db, world.now)
    things = [t for _d, t in net.public]
    if len(things) != len(set(things)):
        faults.append('the same thing is public twice')
    if max(by_day.values()) > limit:
        faults.append(f'{max(by_day.values())} on one day, limit {limit}')
    first = next((d for d, n in by_day.items() if n), 0)
    if first and by_day[first] != 1:
        faults.append(f'{by_day[first]} things on the first day')
    closed = [d for d, t in world.said if 'nene OFF chesanu' in t]
    if case in ('key', 'refused'):
        if net.public or len(net.tries) > 3 or len(closed) != 1:
            faults.append(f'{len(net.tries)} tries, closed {len(closed)} times')
        if '⚠️' not in page:
            faults.append('the page does not say that it is broken')
    elif case == 'missing':
        if net.tries:
            faults.append('tried without a key')
        if door in switch_board.SECRETS and door != 'pinterest' and text.count('key ledu') != 1:
            faults.append(f"said {text.count('key ledu')} times that the key is missing")
        if '⬜' not in page:
            faults.append('the page does not say that it is not set up')
    else:
        wanted = {'good': 12, 'limit': 9, 'lost': 9, 'off': 7, 'again': 6}[case]
        if sum(n > 0 for n in by_day.values()) < wanted:
            faults.append(f'only {sum(n > 0 for n in by_day.values())} days with a post')
        if case != 'again' and closed:
            faults.append('closed without a reason')
        if case == 'again' and (len(closed) != 1 or not by_day[DAYS]):
            faults.append('did not go on after the second yes')
        if text.count('modati post ayyindi') != 1:
            faults.append('the first post was not shown once')
    faults += lines_wrong(page, 5) + lines_wrong(card, 10) + [f for _d, t in world.said for f in lines_wrong(t, 5)]
    return faults


def lines_wrong(text, most):
    lines = text.splitlines()
    ok = len(lines) <= most and lines[-1].startswith('Next: ') and sum(x.startswith('Next:') for x in lines) == 1
    return [] if ok else ['owner text: ' + text[:80]]


def hand(door):
    """The four doors where the owner sends: nothing leaves by itself, double taps change nothing, the daily number holds."""
    import notify
    import switch_board
    faults, chat = [], []
    with tempfile.TemporaryDirectory(prefix='sell-doors-') as tmp, mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': '12345'}), \
            mock.patch.object(notify, 'send', lambda text, **k: chat.append(text) or True):
        world = World(door, 'good', Path(tmp))
        db, day = world.db, lambda n, h=6: START + dt.timedelta(days=n, hours=h)
        ctx = {'chat_id': '12345', 'db_path': db, 'products_dir': str(world.products), 'send_text': lambda t, **k: chat.append(t) or True,
               'send_document': lambda path, caption='': Path(path).is_file()}
        if door == 'facebook':
            import tg_week
            for n in range(DAYS):
                words = tg_week.facebook(ctx, '')
                faults += [] if 'rojuki okati' in words else ['no daily advice']
            if len(chat) % DAYS:
                faults.append('not the same kit every day')
        elif door == 'partners':
            import partners
            seen = []
            for n in range(DAYS):
                numbers = [row['n'] for row, _what in partners.today(db, day(n))]
                faults += [] if len(numbers) <= partners.A_DAY else [f'{len(numbers)} on one day']
                first = partners.sent(numbers, db, day(n))
                again = partners.sent(numbers, db, day(n, 7))
                faults += ['a double tap counted twice'] if again else []
                seen += first
            state = partners.log(db)
            if not seen or len([k for k, v in state.items() if v['sent_day']]) > len(set(seen)):
                faults.append('nothing was noted' if not seen else 'more places than taps')
        elif door == 'books':
            import kdp_desk
            left = kdp_desk.left_this_week(db, day(0))
            row = kdp_desk.mark(1, 'uploaded', db, day(0))
            if kdp_desk.mark(1, 'uploaded', db, day(1)) != row:
                faults.append('a double tap moved the day')
            if left != 2 or kdp_desk.left_this_week(db, day(2)) != 1:
                faults.append('two a week does not hold')
            if kdp_desk.mark(1, 'back', db, day(3))['uploaded_at'] or kdp_desk.left_this_week(db, day(3)) != 2:
                faults.append('take back does not work')
            for n in range(DAYS):
                kdp_desk.run(db, day(n))
        else:
            import order_desk
            number = order_desk.add('Need a simple weekly cleaning checklist in Excel', db, day(0))
            number = number['id'] if isinstance(number, dict) else number
            for n in range(DAYS):
                for hour in HOURS:
                    order_desk.run(db, day(n, hour))
            if len(chat) != len(set(chat)) or len(chat) > 2:
                faults.append(f'{len(chat)} reminders for one order')
            order_desk.forget(number, db)
            if order_desk.get(number, db):
                faults.append('forget does not forget')
        faults += lines_wrong(switch_board.door_text(switch_board.number(door), db, day(DAYS)), 5)
        if switch_board.state(door, db, day(DAYS))[0] != 'hand':
            faults.append('the page does not say that the owner sends')
        if world.net.tries:
            faults.append('something left by itself')
    return faults


def rehearse(doors=None, cases=CASES):
    """{door: [faults]}; a real network call is a fault by itself."""
    def refuse(*_a, **_k):
        raise AssertionError('a real network call')
    out = {}
    with mock.patch.object(socket, 'create_connection', refuse), mock.patch.object(socket.socket, 'connect', refuse):
        for door in doors or POSTING + HAND:
            if door in HAND:
                out[door] = hand(door)
            else:
                out[door] = [f'{case}: {fault}' for case in cases for fault in posting(door, case)]
    return out


def main(argv=None):
    import contextlib
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--doors', default=','.join(POSTING + HAND))
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    os.environ.setdefault('CHILLI_TEST', '1')
    with contextlib.redirect_stdout(io.StringIO() if args.json else sys.stderr):
        found = rehearse(args.doors.split(','))
    if args.json:
        print(json.dumps(found))
        return 0
    for door, faults in found.items():
        print(f"{'ok ' if not faults else 'BAD'} {door} {'; '.join(faults)}")
    print(f'{sum(not f for f in found.values())} of {len(found)} doors right')
    if args.table:
        from switch_board import DOORS
        rows = [f"| {DOORS[d][0]} | {'posts by itself' if DOORS[d][1] else 'the owner sends'} | {DOORS[d][2] or 'own rule'} | {'right' if not f else 'WRONG: ' + '; '.join(f)} |" for d, f in found.items()]
        Path(args.table).write_text('# Nine doors to the outside, fourteen days each\n\nWritten by `python3 tools/sell_doors.py --table`. Nothing real is called.\n\n'
                                    'Cases for a door that posts: 14 days ON; wrong key; refused; service limit; answer lost after the post; OFF in the middle; '
                                    'no key; opened again after it closed itself.\n\n| Door | Who sends | A day | 14 days |\n|---|---|---|---|\n' + '\n'.join(rows)
                                    + '\n\n' + __doc__.split('\n\n')[2] + '\n', encoding='utf-8')
    return 0 if not any(found.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
