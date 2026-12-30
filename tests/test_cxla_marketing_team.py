"""CXLA-1/2: marketing team cubes, owner switches, daily limits and the Captain's daily/weekly plan."""
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import guardrails
import telegram_inbox as inbox
import tg_listed
from marketing import captain, runners, team
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question

ROOT = Path(__file__).resolve().parents[1]
NOW = dt.datetime(2026, 11, 26, 7, tzinfo=dt.timezone.utc)          # Thursday
SUNDAY = dt.datetime(2026, 11, 29, 13, tzinfo=dt.timezone.utc)      # Sunday evening IST
CHAT = str(int('1234' '5678'))


def listed_db(temp, count, now=NOW, sales=None):
    db = str(Path(temp) / 'robot.db')
    for index in range(count):
        aid = 100 + index
        with guardrails.connect(db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,?,'approved')",
                         (aid, f'Planner {aid}', '{}'))
        tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', db, now - dt.timedelta(days=count - index))
    if sales:
        import gumroad_sales
        with guardrails.connect(db) as conn:
            gumroad_sales.schema(conn)
            for number, (aid, day) in enumerate(sales):
                conn.execute('INSERT INTO gumroad_sales VALUES(?,?,?,?,?,?,?)',
                             (f'sale{number}', aid, day + 'T01:00:00+00:00', day, number + 1, 1, 1))
    return db


class Cards(unittest.TestCase):
    def test_every_cube_has_a_real_brief_card_checklist_and_limit(self):
        import sell_ready
        cards = team.cards()
        self.assertEqual([c['id'] for c in cards], list(team.ORDER))
        self.assertEqual(len(cards), 10)
        for card in cards:
            self.assertGreaterEqual(len(card['brief'].split()), 40, card['id'])
            self.assertTrue(card['input_card'] and card['output_card'] and card['checklist'], card['id'])
            self.assertFalse(sell_ready.check_money_text(card['brief']), card['id'])
            for module in card['wraps']:
                self.assertTrue((ROOT / (module + '.py')).is_file(), (card['id'], module))
        self.assertEqual(team.limit('pinterest'), 3)
        self.assertEqual(team.load_card('pinterest')['max_limit'], 5)

    def test_broken_card_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / 'pinterest'
            folder.mkdir()
            (folder / 'card.json').write_text(json.dumps({'id': 'pinterest'}))
            (folder / 'brief.md').write_text('short')
            with patch.object(team, 'CUBES_DIR', Path(temp)), self.assertRaises(ValueError):
                team.load_card('pinterest')
        with self.assertRaises(ValueError):
            team.load_card('ads')

    def test_aliases(self):
        self.assertEqual(team.resolve('pins'), 'pinterest')
        self.assertEqual(team.resolve('Site'), 'site_seo')
        self.assertIsNone(team.resolve('paid-ads'))


class CaptainPlan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = temp.name

    def test_order_new_first_then_best_selling(self):
        db = listed_db(self.temp, 4, sales=[(100, '2026-11-20'), (100, '2026-11-21'), (101, '2026-11-21')])
        # Products 100..103 listed 4,3,2,1 days ago: all "new" (<= 7 days) -> newest first.
        self.assertEqual([p['id'] for p in captain.products(db, NOW)], [103, 102, 101, 100])
        later = NOW + dt.timedelta(days=30)   # nothing new any more -> best-selling first, then newest
        self.assertEqual([p['id'] for p in captain.products(db, later)], [100, 101, 103, 102])

    def test_limits_one_job_per_product_and_idempotent(self):
        db = listed_db(self.temp, 8)
        jobs = captain.plan_day(db, self.temp, NOW)
        per_cube = {}
        for job in jobs:
            per_cube.setdefault(job['cube'], []).append(job)
        self.assertEqual(len(per_cube['pinterest']), 3)
        self.assertEqual(len(per_cube['site_seo']), 3)
        self.assertEqual(len(per_cube['telegram_channel']), 2)
        self.assertEqual(len(per_cube['short_video']), 2)
        self.assertEqual(len(per_cube['analytics']), 1)
        for cube, rows in per_cube.items():
            self.assertEqual(len({r['aid'] for r in rows}), len(rows), cube)
        self.assertEqual({r['aid'] for r in per_cube['site_seo']}, {107, 106, 105})   # newest first
        self.assertEqual(captain.plan_day(db, self.temp, NOW), jobs)                  # same day: no new plan

    def test_switched_off_cube_and_captain_off_and_kill(self):
        db = listed_db(self.temp, 2)
        team.set_on('pinterest', False, db)
        cubes = {j['cube'] for j in captain.plan_day(db, self.temp, NOW)}
        self.assertNotIn('pinterest', cubes)
        self.assertIn('site_seo', cubes)
        team.set_on('captain', False, db)
        self.assertEqual(captain.plan_day(db, self.temp, NOW + dt.timedelta(days=1)), [])
        team.set_on('captain', True, db)
        guardrails.set_paused(True, db)
        self.assertEqual(captain.plan_day(db, self.temp, NOW + dt.timedelta(days=1)), [])
        self.assertEqual(captain.run_day(db, self.temp, NOW + dt.timedelta(days=1)), {})

    def test_no_listed_products_plans_only_global_jobs(self):
        db = str(Path(self.temp) / 'robot.db')
        jobs = captain.plan_day(db, self.temp, NOW)
        self.assertEqual({j['cube'] for j in jobs}, {'analytics', 'captain'})
        self.assertEqual(captain.evening_line(db, NOW), 'Marketing: 0 done (1 planned)')

    def test_broken_runner_fails_one_job_only(self):
        db = listed_db(self.temp, 1)
        boom = dict(runners.RUNNERS['short_video'], run=lambda job, ctx: 1 / 0)
        fake_done = dict(runners.RUNNERS['site_seo'], run=lambda job, ctx: ('done', 'page'))
        with patch.dict(runners.RUNNERS, short_video=boom, site_seo=fake_done):
            result = captain.run_day(db, self.temp, NOW)
        self.assertEqual(result.get('failed'), 1)
        rows = {r['cube']: r for r in team.jobs(captain.today(NOW), db)}
        self.assertIn('ZeroDivisionError', rows['short_video']['detail'])
        self.assertEqual(rows['site_seo']['state'], 'done')
        self.assertTrue(captain.evening_line(db, NOW).startswith('Marketing: 1 site page'))

    def test_sunday_week_plan_and_evening_card(self):
        db = listed_db(self.temp, 2, now=SUNDAY)
        fake = dict(runners.RUNNERS['pinterest'], run=lambda job, ctx: ('done', 'ready file'))
        with patch.dict(runners.RUNNERS, pinterest=fake):
            for days in range(6, -1, -1):
                captain.run_day(db, self.temp, SUNDAY - dt.timedelta(days=days))
        plan = json.loads(team.connect(db).execute('SELECT plan FROM marketing_weekly').fetchone()[0])
        self.assertEqual(plan['done']['pinterest'], 6)    # 2 products x 3 variants, one per product per day
        self.assertNotIn('pinterest', plan['targets'])    # nothing left for next week
        line = captain.week_line(db, SUNDAY)
        self.assertTrue(line.startswith('Marketing week: 6 pins'), line)
        import message_diet
        card = message_diet.card('evening', db, SUNDAY)
        self.assertIn('Marketing week: 6 pins', card)
        self.assertIn('Next 3:', card)
        self.assertIn('/next', card)
        self.assertLessEqual(len(card.splitlines()), 5)
        self.assertTrue(card.splitlines()[-1].startswith('Next:'))

    def test_new_pins_never_push_the_week_off_the_sunday_card(self):
        """Nightly tests, 26-30 December: the daily pins line came first and the week went to /more."""
        import message_diet, pin_factory
        db = listed_db(self.temp, 2, now=SUNDAY)
        with patch.object(captain, 'card_line', return_value='Marketing week: 6 pins'), \
             patch.object(pin_factory, 'evening_line', return_value='Pinterest feeds: 10 kotha pins ready; inka 210 line lo unnayi.'):
            card = message_diet.card('evening', db, SUNDAY)
            told = card + '\n'.join(message_diet.overflow_lines(db, SUNDAY))
        self.assertIn('Marketing week: 6 pins', card)
        self.assertIn('Pinterest feeds: 10 kotha pins ready', told)

    def test_autolist_hook_never_raises(self):
        import gumroad_autolist
        import message_diet
        db = str(Path(self.temp) / 'robot.db')
        with patch.object(captain, 'run_day', side_effect=RuntimeError('broken')):
            self.assertIsNone(gumroad_autolist.marketing_team(db, self.temp, NOW))
        texts = [r[0] for r in message_diet.connect(db).execute('SELECT text FROM message_events')]
        self.assertTrue(any('Marketing team run aagindi' in t for t in texts), texts)


class TeamCommand(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = listed_db(temp.name, 2)
        self.ctx = {'chat_id': CHAT, 'db_path': self.db, 'now': NOW, 'send_text': lambda *a, **k: True}
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.enterContext(patch.object(inbox, 'build_plugin_ctx', return_value=self.ctx))
        self.enterContext(patch.object(inbox, 'record_plugin_crash', side_effect=AssertionError('plugin crashed')))

    def call(self, text):
        handled, reply = inbox.call_plugins(text, 'unused', CHAT, db_path=self.db, now=NOW)
        self.assertTrue(handled, text)
        lines = reply['text'].splitlines()
        self.assertLessEqual(len(lines), 5, reply['text'])
        self.assertTrue(lines[-1].startswith('Next:'), reply['text'])
        self.assertEqual(sum(line.count('Next:') for line in lines), 1)
        return reply['text']

    def test_switch_through_the_real_inbox(self):
        self.assertIn('pinterest', self.call('/team').split('\n')[0])
        self.assertIn('Pinterest cube OFF', self.call('/team off pins'))
        self.assertFalse(team.is_on('pinterest', self.db))
        self.assertIn('OFF: pinterest', self.call('/team status'))
        self.assertIn('ON ✅', self.call('/team on pinterest'))
        self.assertIn('ane cube ledu', self.call('/team off ads'))
        self.assertIn('Marketing team motham', self.call('/team off captain'))

    def test_plan_and_cube_brief(self):
        captain.plan_day(self.db, None, NOW)
        text = self.call('/team plan')
        self.assertIn('Ee roju plan:', text)
        self.assertIn('2 site pages', text)
        self.assertIn('max 3/day (best channel aithe 5)', self.call('/team pinterest'))

    def test_teams_report_still_owned_by_tg_teams_and_stranger_ignored(self):
        import tg_team
        self.assertIsNone(tg_team.handle('/teams', self.ctx))
        self.assertIsNone(tg_team.handle('/team', dict(self.ctx, chat_id='999')))


@unittest.skipUnless(__import__('mockups').available(), 'Pillow and Poppler required')
class RealPacks(unittest.TestCase):
    """Two real built packs listed on the store: the team really makes pages, pins and reel frames."""

    def test_two_listed_packs_get_real_files(self):
        from tests.test_cxcd_listing import ReadyPacksFixture

        class Fixture(ReadyPacksFixture):
            def runTest(self):
                pass
        fixture = Fixture()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        db, products = fixture.db, fixture.products
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/real{aid}', db, NOW)
        result = captain.run_day(db, str(products), NOW)
        rows = {(r['cube'], r['aid']): r for r in team.jobs(captain.today(NOW), db)}
        for aid in (51, 52):
            self.assertEqual(rows[('site_seo', aid)]['state'], 'done', rows[('site_seo', aid)])
            self.assertTrue((products / 'listed-site' / f'listed-{aid}' / 'index.html').is_file())
            self.assertEqual(rows[('pinterest', aid)]['state'], 'done', rows[('pinterest', aid)])
            self.assertEqual(rows[('telegram_channel', aid)]['detail'], 'Channel OFF (/channel @name)')
            self.assertNotIn(('free_sample_funnel', aid), rows)      # no free sample yet -> nothing to check
        for aid in (51, 52):
            self.assertEqual(rows[('short_video', aid)]['state'], 'done', rows[('short_video', aid)])
            self.assertTrue((products / 'marketing').rglob('short/frame-1.png'))
        self.assertNotIn('failed', result)
        line = captain.evening_line(db, NOW)
        self.assertEqual(line, 'Marketing: 2 site pages, 2 pins, 2 video drafts')
        tomorrow = captain.plan_day(db, str(products), NOW + dt.timedelta(days=1))
        self.assertEqual(sorted(j['job'] for j in tomorrow if j['cube'] == 'pinterest'), ['pin-2', 'pin-2'])
        # Day 2: pages exist, so the site cube writes the how-to guides (max 2 per niche per week).
        self.assertEqual(sorted(j['job'] for j in tomorrow if j['cube'] == 'site_seo'), ['blog', 'blog'])
        self.assertEqual([j for j in tomorrow if j['cube'] == 'short_video'], [])   # YouTube OFF: nothing more


if __name__ == '__main__':
    unittest.main()
