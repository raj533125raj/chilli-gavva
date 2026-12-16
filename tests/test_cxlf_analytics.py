"""CXLF-1/2: per-channel visits and sales (private), weekly Captain decisions, Sunday best-channel line,
public status counts without money, and every shared link carrying a known utm_source."""
import datetime as dt
import json
from pathlib import Path
import re
import tempfile
import unittest

import gumroad_autolist as auto
import gumroad_sales
import selltest_site
from marketing import analytics, captain, decisions, runners, team
from tests.test_cxla_marketing_team import listed_db

ROOT = Path(__file__).resolve().parents[1]
SUNDAY = dt.datetime(2026, 11, 29, 13, tzinfo=dt.timezone.utc)


class FakeSales:
    def __init__(self, sales):
        self.sales = sales

    def list_sales(self, after=None, page_key=None, product_id=None):
        return {'sales': self.sales}


class FakePinterest:
    def __init__(self, clicks):
        self.clicks, self.paths = clicks, []

    def _request(self, method, path, payload=None):
        self.paths.append(path)
        return {'all': {'daily_metrics': [{'date': d, 'data_status': 'READY', 'metrics': {'OUTBOUND_CLICK': n}}
                                          for d, n in self.clicks]}}


def sale(sid, pid, day, referrer=None, refunded=False):
    row = {'id': sid, 'product_id': pid, 'created_at': day + 'T03:00:00Z', 'refunded': refunded}
    if referrer is not None:
        row['referrer'] = referrer
    return row


class Mapping(unittest.TestCase):
    def test_referrer_to_channel(self):
        base = 'https://raj533125raj.github.io/chilli-gavva'
        cases = {'https://gumroad.com/l/x?utm_source=telegram&utm_campaign=selltest': 'telegram',
                 'https://www.pinterest.com/pin/123/': 'pinterest', 'https://pin.it/abc': 'pinterest',
                 'https://t.me/chilli_buyers/5': 'telegram', 'https://youtube.com/shorts/x': 'youtube',
                 'https://youtu.be/x': 'youtube', base + '/listed-51/': 'site',
                 'https://raj533125raj.github.io/other-project/': 'other', 'https://www.reddit.com/r/x': 'community',
                 'https://www.quora.com/q': 'community', 'https://mail.google.com/': 'email', 'direct': 'direct',
                 '': 'direct', 'https://example.com/': 'other'}
        for referrer, channel in cases.items():
            self.assertEqual(analytics.channel_of(referrer, base), channel, referrer)

    def test_every_shared_link_uses_a_known_utm_source(self):
        sources = set()
        for path in list(ROOT.glob('marketing/*.py')) + [ROOT / n for n in ('site_seo.py', 'listed_site.py', 'youtube_upload.py',
                                                                          'pinterest_api.py', 'public_catalog.py')]:
            text = path.read_text()
            sources |= set(re.findall(r"tracked_link\([^()]*(?:\([^()]*\)[^()]*)*,\s*'(\w+)'\)", text))
            sources |= set(re.findall(r"utm_source=(\w+)", text))
        # B12-B: utm.py names (pins / channel / video) are read as the analytics channels
        names = {'pins': 'pinterest', 'channel': 'telegram', 'video': 'youtube'}
        self.assertTrue({names.get(s, s) for s in sources - {'x'}} <= set(analytics.CHANNELS))


class Numbers(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = temp.name
        self.db = listed_db(temp.name, 2, now=SUNDAY - dt.timedelta(days=10))
        with auto.connect(self.db) as conn:
            for aid in (100, 101):
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-19','listed',?,?,'pack',?)",
                             (aid, f'prod{aid}', f'https://example.gumroad.com/l/p{aid}', f'Planner {aid}'))

    def watch(self, sales):
        gumroad_sales.watch(self.db, client=FakeSales(sales), send=lambda text: True)

    def test_sales_are_credited_to_channels_privately(self):
        base = selltest_site.base_url(self.db)
        self.watch([sale('s1', 'prod100', '2026-11-27', 'https://www.pinterest.com/pin/9/'),
                    sale('s2', 'prod101', '2026-11-27', base + '/listed-101/'),
                    sale('s3', 'prod100', '2026-11-28'),                                   # no referrer given
                    sale('s4', 'prod100', '2026-11-28', 'https://t.me/x', refunded=True)])
        week = analytics.table(self.db, '2026-11-23', '2026-11-29')
        self.assertEqual(week['pinterest']['sales'], 1)
        self.assertEqual(week['site']['sales'], 1)
        self.assertEqual(week['direct']['sales'], 1)
        self.assertEqual(week['telegram']['sales'], 0)                 # refunded sale is not credited
        self.assertIsNone(week['site']['visits'])                      # no free counter: unknown, never 0
        rows = analytics.daily_rows(self.db)
        self.assertIn({'day': '2026-11-27', 'channel': 'pinterest', 'visits': None, 'sales': 1}, rows)

    def test_pinterest_clicks_and_weekly_decision_more(self):
        with auto.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS pinterest_posts (asset_key TEXT PRIMARY KEY, day TEXT, state TEXT, pin_id TEXT)')
            conn.execute("INSERT INTO pinterest_posts VALUES('k1','2026-11-20','posted','111')")
        fake = FakePinterest([('2026-11-25', 7), ('2026-11-26', 5)])
        self.assertEqual(analytics.pinterest_clicks(self.db, SUNDAY, client=fake), 2)
        self.assertIn('pins/111/analytics?start_date=2026-11-16&end_date=2026-11-29&metric_types=OUTBOUND_CLICK', fake.paths[0])
        self.watch([sale('s1', 'prod100', '2026-11-27', 'https://www.pinterest.com/pin/9/')])
        pins = dict(runners.RUNNERS['pinterest'], run=lambda job, ctx: ('done', 'posted p'))
        from unittest.mock import patch
        with patch.dict(runners.RUNNERS, pinterest=pins):
            captain.run_day(self.db, self.temp, SUNDAY)
        data = decisions.current(self.db, SUNDAY + dt.timedelta(days=1))
        self.assertEqual(data['best'], 'pinterest')
        self.assertEqual(data['choice']['pinterest'], 'more')
        monday = SUNDAY + dt.timedelta(days=1)
        self.assertEqual(captain.daily_limit('pinterest', self.db, monday), 4)        # 3 + more, never above 5
        self.assertEqual(captain.daily_limit('pinterest', self.db, SUNDAY), 3)        # applies from next week
        line = decisions.best_line(self.db, monday)
        self.assertEqual(line, 'Best channel: Pinterest (12 visits, 1 sale)')
        import message_diet
        card = message_diet.card('evening', self.db, SUNDAY)
        # B11-E-1: a part that does not fit the short card line is kept for /more, never dropped
        self.assertIn('Best channel: Pinterest (12 visits, 1 sale)', card + message_diet.details(self.db, SUNDAY))
        self.assertLessEqual(len(card.splitlines()), 5)

    def test_zero_visits_for_14_days_means_fewer_jobs(self):
        with auto.connect(self.db) as conn:
            analytics.schema(conn)
            conn.execute("INSERT INTO channel_visits VALUES('2026-11-20','pinterest','pinterest_api',0)")
        for days in range(13, -1, -1):
            day = SUNDAY - dt.timedelta(days=days)
            team.add_job(captain.today(day), 'pinterest', 100, 'pin-1', self.db, day)
            team.finish(captain.today(day), 'pinterest', 100, 'pin-1', 'done', 'posted x', self.db, day)
            team.add_job(captain.today(day), 'telegram_channel', 100, 'launch-post', self.db, day)
            team.finish(captain.today(day), 'telegram_channel', 100, 'launch-post', 'done', 'posted', self.db, day)
        data = decisions.decide(self.db, SUNDAY)
        self.assertEqual(data['choice'], {'pinterest': 'fewer'})      # telegram visits unknown -> unchanged
        self.assertIsNone(data['best'])
        monday = SUNDAY + dt.timedelta(days=1)
        self.assertEqual(decisions.adjusted_limit('pinterest', 3, self.db, monday), 2)
        self.assertEqual(decisions.adjusted_limit('telegram_channel', 2, self.db, monday), 2)
        self.assertEqual(decisions.best_line(self.db, monday), 'Best channel: inka teliyadu (visits/sales levu)')

    def test_public_status_has_counts_only(self):
        import export_status
        today = auto.local_day()      # the public export uses the real clock (clock-shifted in CI parity)
        self.watch([sale('s1', 'prod100', today, 'https://www.pinterest.com/pin/9/')])
        team.add_job(today, 'site_seo', 100, 'page', self.db)
        team.finish(today, 'site_seo', 100, 'page', 'done', 'listed-site/listed-100/index.html', self.db)
        status = export_status.build_status(self.db)
        marketing = status['marketing']
        self.assertEqual(marketing['jobs_done'], {'site_seo': 1})
        self.assertEqual(marketing['channels'], {'pinterest': {'visits': None, 'sales': 1}})
        text = json.dumps(marketing)
        self.assertNotRegex(text, r'amount|currency|price|\$|listed-site|gumroad\.com')


if __name__ == '__main__':
    unittest.main()
