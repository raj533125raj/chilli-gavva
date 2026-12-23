"""S1-L-1: the golden rules, held against thousands of random robot days (fixed seeds, no network, under 60 s).

A small machine plays random events in random order: a normal run, a crash in the middle of a Gumroad call, a lost
answer, the API down, owner OFF / ON, pause, a pack put on hold (also in the middle of a run), unlist / relist, a save
problem, Telegram down, midnight. The listing, message and switch code is real, on a copy of one database; only the
shop, Telegram's wire, the clock and the slow quality engines are fake. After EVERY event the rules must be true.
"""
import collections
import datetime as dt
import hashlib
import os
from pathlib import Path
import random
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('CHILLI_TEST', '1')

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import message_diet  # noqa: E402
import notification_hours  # noqa: E402
import notify  # noqa: E402
import product_builder  # noqa: E402
import selltest  # noqa: E402
import sell_ready  # noqa: E402
import store_kits  # noqa: E402
from gumroad_api import APIError  # noqa: E402
from listing_builder import Listing, PROFILE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEEDS, DAYS, PACKS = 40, 30, 24
START = dt.datetime(2026, 12, 23, 1, tzinfo=dt.timezone.utc)
PROTECTED = ('agent_data.db', 'agent_data.db.enc', 'products.tar.gz.enc', 'products.version', 'web/data/status.json')


class Crash(BaseException):
    """The runner died here: nothing after this line of the robot ran."""


class Shop:
    """A shop that answers, refuses, times out before or after doing the work, or takes the robot down with it."""

    def __init__(self, world):
        self.world, self.products, self.published = world, {}, []

    def _wire(self, name, work, write=False):
        world, roll = self.world, self.world.rng.random()
        if world.api_down:
            raise APIError('API timeout leda network ledu')
        if write and roll < .05:
            raise APIError('API request fail ayindi', world.rng.choice([422, 500, 401]))
        if write and roll < .08:
            raise Crash(name + ' before')
        result = work()
        if write:
            world.middle_of_run()
        if write and roll > .96:
            raise APIError('API timeout leda network ledu')        # done, but the answer was lost
        if write and roll > .93:
            raise Crash(name + ' after')
        return result

    def list_products(self):
        return self._wire('list', lambda: [dict(p) for p in self.products.values()])

    def get_product(self, pid):
        return self._wire('get', lambda: dict(self.products[pid]))

    def upload_file(self, path):
        return self._wire('upload', lambda: 'https://files.example.com/x', True)

    def create_product(self, **kw):
        def work():     # a second product for the same pack is possible here, so only the robot can prevent it
            pid = f"{kw['permalink']}-{len(self.products)}"
            self.products[pid] = {'id': pid, 'name': kw['name'], 'published': False, 'custom_permalink': kw['permalink'],
                                  'short_url': 'https://gumroad.com/l/' + kw['permalink']}
            return dict(self.products[pid])
        return self._wire('create', work, True)

    def enable(self, pid):
        def work():
            self.world.check_publish(pid)
            if not self.products[pid]['published']:
                self.products[pid]['published'] = True
                self.published.append((self.world.run_day, pid))
        return self._wire('enable', work, True)

    def disable(self, pid):
        return self._wire('disable', lambda: self.products[pid].update(published=False), True)

    def add_cover(self, *a):
        pass

    def list_categories(self):
        return []


class World:
    def __init__(self, seed, db, products):
        self.rng, self.db, self.products = random.Random(seed), db, products
        self.now, self.api_down, self.telegram, self.held, self.log = START, False, 'up', set(), []
        self.phone, self.save_broken, self.incidents = [], False, 0
        self.shop, self.run_day = Shop(self), auto.local_day(START)

    # --- the owner and the world, also in the middle of a run
    def middle_of_run(self):
        roll = self.rng.random()
        if roll < .03:
            self.off()
        elif roll < .06:
            self.hold()
        elif roll < .08:
            self.pause()

    def off(self):
        auto.put('owner_off', True, self.db)
        auto.put('enabled', False, self.db)

    def on(self):
        auto.put('owner_off', False, self.db)
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)

    def pause(self):
        guardrails.set_paused(not guardrails.is_paused(self.db), self.db)

    def hold(self):
        aid = self.rng.randint(1, PACKS)
        self.held.symmetric_difference_update({aid})

    # --- Telegram's wire
    def post(self, _token, _chat, text):
        if self.telegram == 'down':
            return False
        self.phone.append((self.now, text))
        return self.telegram == 'up'            # 'lost': the owner has it, the robot got no answer

    def send(self, text):
        return notify.send(text, self.db, self.now)

    # --- robot steps
    def robot_run(self):
        self.run_day = auto.local_day(self.now)
        if auto.maybe_start(self.db, self.products, self.now, self.shop, self.send):
            auto.process_requests(self.db, self.products, self.now, self.shop, self.send)
            auto.run(self.db, self.products, self.now, self.shop, self.send)

    def request(self):
        rows = [a for a, r in auto.records(self.db).items() if r['state'] in ('listed', 'disabled')]
        if rows:
            auto.queue_request(self.rng.choice(['unlist', 'relist']), self.rng.choice(sorted(rows)), self.db)

    def save_step(self):
        if self.save_broken:
            self.send(self.rng.choice(['Save aagindi - robot paatha code tho nadustundi', 'Error: push rejected, save failed']))
        else:
            self.send('Save malli OK')

    def save_flip(self):
        self.save_broken = not self.save_broken
        self.incidents += self.save_broken
        self.save_step()

    def flip(self, name, *values):
        setattr(self, name, self.rng.choice(values))

    def event(self):
        steps = ((self.robot_run, 40), (self.request, 6), (self.hold, 5), (self.off, 2), (self.on, 8), (self.pause, 3),
                 (lambda: self.flip('api_down', True, False, False), 6), (self.save_flip, 2), (self.save_step, 6),
                 (lambda: self.flip('telegram', 'up', 'up', 'up', 'down', 'lost'), 5))
        step = self.rng.choices([s for s, _w in steps], [w for _s, w in steps])[0]
        self.log.append(getattr(step, '__name__', 'flip'))
        try:
            step()
        except Crash as crash:
            self.log.append('CRASH ' + str(crash))
        self.now += dt.timedelta(minutes=self.rng.choice([5, 60, 180, 300, 420]))

    # --- the rules
    def check_publish(self, pid):
        aid = int(self.shop.products[pid]['custom_permalink'].split('-')[1])
        self.rule(auto.enabled(self.db) and not auto.get('owner_off', False, self.db), 'published while the switch is OFF')
        self.rule(guardrails.automation_allowed(self.db), 'published while paused')
        self.rule(aid not in self.held, f'held pack {aid} published')

    def rule(self, ok, text):
        if not ok:
            raise AssertionError(f'{text} | {self.now} | last events: {self.log[-8:]}')

    def check(self):
        per_day = collections.defaultdict(set)
        for day, pid in self.shop.published:
            per_day[day].add(pid)
        self.rule(all(len(v) <= 2 for v in per_day.values()), 'more than 2 new listings on one day')
        live = collections.Counter(p['custom_permalink'] for p in self.shop.products.values() if p['published'])
        self.rule(all(n == 1 for n in live.values()), 'two live products for one pack')

    def check_messages(self):
        seen = collections.Counter(text for _now, text in self.phone if 'Save' not in text)
        self.rule(all(n == 1 for text, n in seen.items() if text.startswith('Gumroad lo pettanu')), f'listing told twice: {seen}')
        days = collections.Counter((message_diet.day(now), text) for now, text in self.phone if 'Save' not in text)
        self.rule(all(n == 1 for n in days.values()), 'one problem told twice on one day')
        opened = sum('Save aagindi' in text for _now, text in self.phone)
        self.rule(opened <= self.incidents, f'{opened} save alarms for {self.incidents} problems')
        for now, text in self.phone:
            self.rule(not notification_hours.quiet(now) or notification_hours.urgent(text) or 'Save' in text,
                      f'quiet hours broken at {now}: {text[:60]}')
        per_day = collections.Counter(message_diet.day(now) for now, _text in self.phone)
        self.rule(all(n <= 6 for n in per_day.values()), 'more than 6 messages on one day')
        with message_diet.connect(self.db) as conn:
            queued = collections.Counter(r[0] for r in conn.execute('SELECT text FROM message_events'))
        self.rule(queued['Gumroad probe OK — robot ippudu list chestundi (stop: /autolist off)'] <= 1, 'one notice queued for the card every day')


def digest(root):
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() if (root / n).is_file() else None for n in PROTECTED}


class RandomDays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        cls.products, cls.packs = root / 'products', {}
        cls.base = root / 'base.db'
        guardrails.connect(str(cls.base)).close()
        for aid in range(1, PACKS + 1):
            folder = cls.products / 'upload' / f'{aid}-pack'
            folder.mkdir(parents=True)
            for name in ('product.zip', 'listing.txt', 'cover.png', PROFILE):
                (folder / name).write_text('x')
            cls.packs[aid] = Listing(aid, folder, f'Checked Workbook Number {aid}', '<p>Checked files</p>', 100, 'usd', ('budget',),
                                     folder / 'product.zip', folder / 'cover.png', 'sheets', 'Real files')
            with guardrails.connect(str(cls.base)) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft','Pack','{}','approved')", (aid,))
        auto.put('probe', {'ok': True}, str(cls.base))
        auto.put('enabled', True, str(cls.base))
        with message_diet.connect(str(cls.base)) as conn:
            conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')

    def play(self, seed):
        db = Path(self.temp.name) / f'day{seed}.db'
        shutil.copy2(self.base, db)
        world = World(seed, str(db), self.products)

        def candidates(_db=None, _products=None, _now=None, include=None):
            return [{'id': a, 'folder': f'{a}-pack'} for a in sorted(include or self.packs) if a in self.packs and a not in world.held]
        with mock.patch.object(selltest, 'candidates', candidates), \
                mock.patch.object(product_builder, 'is_held', lambda aid, db_path=None: aid in world.held), \
                mock.patch.object(notify, '_post', world.post):
            while world.now < START + dt.timedelta(days=DAYS):
                world.event()
                world.check()
            world.check_messages()
        for name in (db, Path(str(db) + '-wal'), Path(str(db) + '-shm')):
            name.unlink(missing_ok=True)
        return world

    def test_rules_hold_in_every_random_order(self):
        before = digest(ROOT)
        listing = lambda path, *a: self.packs[int(Path(path).name.split('-')[0])]  # noqa: E731
        quiet = mock.Mock(return_value=[])
        for target, name, value in (
                (store_kits, 'gumroad_product_type', lambda *a: 'sheets'), (store_kits, 'parse_listing_file', lambda *a: {}),
                (sell_ready, 'find_all_ready_packs', lambda *a, **k: [(a_, p.name, p.pack) for a_, p in self.packs.items()]),
                (selltest, 'start_listed', quiet), (auto.listing_builder, 'build', listing), (auto, 'final_buyer_check', quiet),
                (auto, 'truth_hold', quiet), (auto, '_ensure_profiles', quiet), (auto, 'refresh_pages', quiet),
                (auto, 'configured_token', lambda: 'test'), (auto, 'probe', self.probe), (notify, '_cfg', lambda: {}),
                (notify, '_telegram_configured', lambda cfg=None: (True, 'test', '7'))):
            self.enterContext(mock.patch.object(target, name, value))
        for name in ('gumroad_samples.choices', 'gumroad_bundles.choices', 'gumroad_retitle.run', 'listing_repairs.run',
                     'public_store.run', 'hidden_repair.run', 'selltest_auto.run', 'design_review.apply_approved',
                     'gumroad_offers.sync', 'public_channel.run', 'public_channel.enqueue', 'channel_tips.run', 'channel_queue.run',
                     'listing_discovery.weekly_check', 'listing_discovery.creation_fields'):
            self.enterContext(mock.patch(name, return_value={} if name.endswith('fields') else []))
        total = collections.Counter()
        for seed in range(int(os.environ.get('S1_RULE_SEEDS', SEEDS))):
            with self.subTest(seed=seed):
                world = self.play(seed)
                total.update(listed=len(world.shop.published), crashes=sum(x.startswith('CRASH') for x in world.log),
                             events=len(world.log), messages=len(world.phone))
        self.assertEqual(digest(ROOT), before, 'a protected file changed')
        if SEEDS <= int(os.environ.get('S1_RULE_SEEDS', SEEDS)):     # the machine really did something
            self.assertGreater(total['listed'], SEEDS * 5, total)
            self.assertGreater(total['crashes'], SEEDS, total)
            self.assertGreater(total['messages'], SEEDS * 5, total)
        if os.environ.get('S1_RULE_PRINT'):
            print(dict(total))

    @staticmethod
    def probe(db_path=None, products_dir=None, now=None, client=None, send=None):
        try:
            client.list_products()
        except APIError as exc:
            auto.put('probe', {'ok': False, 'reason': exc.reason, 'at': now.isoformat()}, db_path)
            return False
        auto.put('probe', {'ok': True, 'at': now.isoformat()}, db_path)
        return True


if __name__ == '__main__':
    unittest.main()
