"""CXLC-1/2: Pinterest Pins over 3 days (official API, keyword boards, UTM, 5/day), ready files without a
token, Telegram channel launch + "Free sample → Full version" posts from the Captain's plan."""
import datetime as dt
import io
import json
import os
import shutil
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import gumroad_autolist as auto
import mockups
import pinterest_api
import test_cache
import tg_listed
from marketing import captain, channels, team
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 11, 26, 7, tzinfo=dt.timezone.utc)


class FakePinterest:
    """The real pinterest_api.Client talks to this fake network (boards list/create, pin create)."""

    def __init__(self):
        self.boards, self.pins = {}, []

    def __call__(self, request, timeout=None):
        url, method = request.full_url, request.get_method()
        body = json.loads(request.data) if request.data else None
        if url.startswith('https://api.pinterest.com/v5/boards?') and method == 'GET':
            result = {'items': [{'id': i, 'name': n} for n, i in self.boards.items()]}
        elif url == 'https://api.pinterest.com/v5/boards' and method == 'POST':
            self.boards[body['name']] = 'b' + str(len(self.boards) + 1)
            result = {'id': self.boards[body['name']]}
        elif url == 'https://api.pinterest.com/v5/pins' and method == 'POST':
            self.pins.append(body)
            result = {'id': 'pin' + str(len(self.pins))}
        else:
            raise AssertionError(url)
        return io.BytesIO(json.dumps(result).encode())


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Marketing(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)
        # The Pin test makes its marketing files itself, from nothing; the others find the same finished files.
        if self._testMethodName != 'test_three_pin_variants_over_three_days_with_keyword_boards_and_utm':
            marks = [test_cache.code_mark(test_cache.ROOT / 'marketing'), self.PACKS_MADE]
            files, _ = test_cache.keep(['cxlc marketing', marks], self.marketing_files)
            shutil.copytree(files, self.products / 'marketing', dirs_exist_ok=True)

    PACKS_MADE = 1            # raise it when setUp changes the packs

    def marketing_files(self, folder):
        import marketing_auto
        for pack in sorted((self.products / 'upload').iterdir()):
            result = marketing_auto.build_for_pack(pack, self.db, products_dir=self.products, now=NOW)
            self.assertEqual(result['status'], 'ready', result)
        shutil.move(str(self.products / 'marketing'), str(folder / 'marketing'))
        for path in (folder / 'marketing').iterdir():
            path.rename(folder / path.name)
        (folder / 'marketing').rmdir()

    def context(self, now, **extra):
        ctx = captain.context(self.db, str(self.products), now)
        ctx.update(extra)
        return ctx

    def add_sample(self, aid=51):
        import gumroad_samples as samples
        import json as js
        import listing_builder
        import selltest
        folder = next(p['folder'] for p in selltest.candidates(self.db, self.products, include={aid}) if p['id'] == aid)
        (self.products / 'upload' / folder / listing_builder.PROFILE).write_text(js.dumps({'price_cents': int('2' + '00')}))
        sample = next(s for s in samples.choices(self.db, self.products) if s.sample_parent == aid)
        samples.save_link(sample, f'https://example.gumroad.com/l/free{aid}', self.db)
        return sample

    def test_three_pin_variants_over_three_days_with_keyword_boards_and_utm(self):
        self.add_sample(51)
        network = FakePinterest()
        client = pinterest_api.Client('token-' + 'fake', '', opener=network)
        for day in range(4):
            now = NOW + dt.timedelta(days=day)
            captain.run_day(self.db, str(self.products), now, self.context(now, pinterest_client=client))
            self.assertEqual(pinterest_api.run(self.db, self.products, now, env={'PINTEREST_ACCESS_TOKEN': 'x',
                                                                                   'PINTEREST_BOARD_ID': 'y'}), [])
        self.assertEqual(len(network.pins), 6)                   # 2 products x 3 variants, then nothing more
        posted = team.jobs(None, self.db, cube='pinterest', state='done')
        self.assertEqual(sorted((r['aid'], r['job'], r['day']) for r in posted)[:3],
                         [(51, 'pin-1', '2026-11-26'), (51, 'pin-2', '2026-11-27'), (51, 'pin-3', '2026-11-28')])
        images = {pin['media_source']['data'] for pin in network.pins}
        self.assertEqual(len(images), 6)                         # every Pin is a different picture
        for pin in network.pins:
            query = parse_qs(urlsplit(pin['link']).query)
            self.assertEqual(query['utm_source'], ['pins'])
            self.assertIn(pin['board_id'], network.boards.values())
        sample_pins = [p for p in network.pins if 'free51' in p['link']]
        self.assertEqual(len(sample_pins), 3)                    # pack 51 has a free sample -> sample link
        self.assertTrue(all(p['description'].startswith(channels.FUNNEL) for p in sample_pins))
        self.assertTrue(all('/l/p52' in p['link'] for p in network.pins if p not in sample_pins))
        self.assertTrue(all(name.startswith('Chilli Gavva - ') for name in network.boards))
        import message_diet
        texts = [r[0] for r in message_diet.connect(self.db).execute('SELECT text FROM message_events')]
        self.assertEqual(sum('Pinterest Pin pettanu' in t for t in texts), 6)

    def test_daily_cap_of_five_is_shared(self):
        network = FakePinterest()
        client = pinterest_api.Client('token-' + 'fake', 'board1', opener=network)
        with auto.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))')
            for n in range(4):
                conn.execute('INSERT INTO pinterest_daily VALUES(?,?)', (auto.local_day(NOW), f'old{n}'))
        captain.run_day(self.db, str(self.products), NOW, self.context(NOW, pinterest_client=client))
        self.assertEqual(len(network.pins), 1)
        details = [r['detail'] for r in team.jobs(None, self.db, cube='pinterest')]
        self.assertIn('ee roju 5 Pins ayyayi', details)

    def test_no_token_ready_files_and_sunday_optional_line(self):
        import optional_steps
        with patch.dict(os.environ, {'PINTEREST_ACCESS_TOKEN': ''}):
            captain.run_day(self.db, str(self.products), NOW)
            rows = team.jobs(None, self.db, cube='pinterest', state='done')
            self.assertEqual([r['detail'] for r in rows], ['ready file pin-1.png'] * 2)
            sunday = dt.datetime(2026, 11, 29, 7, tzinfo=dt.timezone.utc)
            self.assertIn('Optional: Pinterest setup (2 Pins ready files)', optional_steps.summary(self.db, sunday, env={}))
            # Once the owner adds a token, ready files are posted for real (not counted as done).
            self.assertEqual(channels.pinterest_ready({'pinterest_client': object()}), True)
            from marketing import runners
            self.assertEqual(runners._pin_wants({'id': 51}, {'db_path': self.db, 'pinterest_client': object()}), ['pin-1'])

    def test_autolist_off_never_posts(self):
        auto.put('owner_off', True, self.db)
        network = FakePinterest()
        client = pinterest_api.Client('token-' + 'fake', 'board1', opener=network)
        captain.run_day(self.db, str(self.products), NOW, self.context(NOW, pinterest_client=client))
        self.assertEqual(network.pins, [])
        self.assertTrue(all('Autolist OFF' in r['detail'] for r in team.jobs(None, self.db, cube='pinterest')))

    def test_channel_launch_then_sample_post(self):
        self.add_sample(51)
        sent = []
        send = lambda channel, path, caption: sent.append((channel, path, caption)) or True
        captain.run_day(self.db, str(self.products), NOW, self.context(NOW, send_channel_photo=send))
        self.assertEqual(sent, [])                                     # channel OFF
        self.assertIn('Channel OFF', team.jobs(None, self.db, cube='telegram_channel')[0]['detail'])
        auto.put('public_channel', '@chilli_buyers', self.db)
        for day in (1, 2):
            now = NOW + dt.timedelta(days=day)
            captain.run_day(self.db, str(self.products), now, self.context(now, send_channel_photo=send))
        captions = [c for _, _, c in sent]
        self.assertEqual(len(sent), 3)                                 # 2 launch posts + 1 sample post
        self.assertTrue(all(ch == '@chilli_buyers' for ch, _, _ in sent))
        for caption in captions:
            lines = caption.splitlines()
            self.assertEqual(len(lines), 4)
            self.assertIn('utm_source=channel', lines[-1])
            self.assertNotRegex(caption, r'[$₹€£]|\bprice\b')
        launch51 = next(c for c in captions if 'New digital pack' in c and 'free51' in c)
        self.assertIn(channels.FUNNEL, launch51)
        self.assertTrue(any(c.startswith('Free sample: ') and channels.FUNNEL in c for c in captions))
        self.assertTrue(any('Full version on Gumroad' in c and '/l/p52' in c for c in captions))
        self.assertTrue(all(os.path.basename(p) == 'cover.png' for _, p, _ in sent))


if __name__ == '__main__':
    unittest.main()
