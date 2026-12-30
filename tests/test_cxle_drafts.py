"""CXLE-1/2: weekly community answer drafts, follower update drafts, affiliate owner step (all owner-posted)."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import gumroad_autolist as auto
import guardrails
import optional_steps
import telegram_inbox as inbox
import test_cache
import tg_listed
from marketing import captain, community, team
from tests.test_cxla_marketing_team import listed_db

CHAT = str(int('1234' '5678'))
SUNDAY = dt.datetime(2026, 11, 29, 5, tzinfo=dt.timezone.utc)
THURSDAY = dt.datetime(2026, 11, 26, 7, tzinfo=dt.timezone.utc)


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


class Drafts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = temp.name
        self.db = listed_db(temp.name, 2, now=SUNDAY)
        self.sent = []
        self.ctx = {'chat_id': CHAT, 'db_path': self.db, 'now': SUNDAY,
                    'send_text': lambda text, *a, **k: self.sent.append(text) or True}
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.enterContext(patch.object(inbox, 'build_plugin_ctx', return_value=self.ctx))
        self.enterContext(patch.object(inbox, 'record_plugin_crash', side_effect=AssertionError('plugin crashed')))

    def call(self, text):
        handled, reply = inbox.call_plugins(text, 't', CHAT, db_path=self.db, now=SUNDAY)
        self.assertTrue(handled, text)
        lines = reply['text'].splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(lines[-1].startswith('Next:'))
        return reply['text']

    def test_three_weekly_community_drafts_only_on_sunday(self):
        captain.run_day(self.db, self.temp, THURSDAY)
        self.assertEqual(community.community_rows(self.db), [])
        captain.run_day(self.db, self.temp, SUNDAY)
        rows = community.community_rows(self.db)
        self.assertEqual([r['place'] for r in rows], ['reddit', 'quora', 'facebook'])
        for row in rows:
            if row['place'] == 'quora':
                link = row['answer'].split()[-1]
                self.assertEqual(parse_qs(urlsplit(link).query)['utm_source'], ['community'])
                self.assertIn('Disclosure: I made', row['answer'])
            else:
                self.assertNotIn('http', row['answer'])          # no link where the place does not allow one
                self.assertNotIn('I made', row['answer'])         # helpful only, no pitch
        done = team.jobs(None, self.db, cube='community_drafts', state='done')
        self.assertEqual(len(done), 3)
        self.assertIn('3 community drafts', captain.evening_line(self.db, SUNDAY))
        # Next Sunday: a new week, new drafts; the old ones stay readable by week.
        captain.run_day(self.db, self.temp, SUNDAY + dt.timedelta(days=7))
        self.assertEqual(len(community.community_rows(self.db)), 3)
        self.assertEqual(community.community_rows(self.db)[0]['week'], '2026-12-06')

    def test_owner_reads_drafts_and_robot_never_posts(self):
        # U5-J-1: one answer a day; the text to copy stands alone, the owner line says where and the rule.
        captain.run_day(self.db, self.temp, SUNDAY)
        reply = self.call('/drafts community')
        self.assertIn('Ee roju answer 1/30', reply)
        self.assertIn('meeru post cheyandi', reply)
        self.assertEqual(self.sent, [community.daily(self.db, SUNDAY)['answer']])
        self.assertIn(community.daily(self.db, SUNDAY)['question'], [r['question'] for r in community.community_rows(self.db)])

    def test_off_limits_topics_are_never_drafted(self):
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET title='Family Recipe Book'")
        tg_listed.set_listed(100, 'https://example.gumroad.com/l/p100', self.db, SUNDAY)
        tg_listed.set_listed(101, 'https://example.gumroad.com/l/p101', self.db, SUNDAY)
        self.assertIsNone(community.make_community(1, captain.products(self.db, SUNDAY), self.db, SUNDAY))

    def test_families(self):
        self.assertEqual(community.family('debt_payoff')[0], 'money')
        self.assertEqual(community.family('adhd_planner')[0], 'planner')
        self.assertEqual(community.family('resume')[0], 'resume')
        self.assertEqual(community.family('wall_art')[0], 'organizing')

    def test_email_drafts_need_followers_and_a_new_listing(self):
        captain.run_day(self.db, self.temp, SUNDAY)
        self.assertEqual(team.jobs(None, self.db, cube='email_followers'), [])    # no free sample -> no followers
        with auto.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS gumroad_samples (niche TEXT PRIMARY KEY, aid INTEGER UNIQUE NOT NULL, parent INTEGER NOT NULL)')
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',900,100)")
        monday = SUNDAY + dt.timedelta(days=1)
        captain.run_day(self.db, self.temp, monday)
        self.assertEqual([r['aid'] for r in community.email_rows(self.db)], [101])   # 1 draft a day, newest first
        captain.run_day(self.db, self.temp, monday + dt.timedelta(days=1))
        rows = community.email_rows(self.db)
        self.assertEqual(sorted(r['aid'] for r in rows), [100, 101])
        for row in rows:
            self.assertTrue(row['subject'].startswith('New: '))
            self.assertIn('utm_source=email', row['body'])
        self.assertIn('2 email update drafts pampanu', self.call('/drafts email'))
        self.assertTrue(self.sent[-1].startswith('EMAIL UPDATE DRAFT'))
        # Three weeks later these packs are not "new" any more: no more drafts are planned for them.
        later = SUNDAY + dt.timedelta(days=21)
        tg_listed.remove_listed(100, self.db)
        self.assertEqual([j for j in captain.plan_day(self.db, self.temp, later) if j['cube'] == 'email_followers'], [])

    def test_affiliate_owner_step(self):
        captain.run_day(self.db, self.temp, SUNDAY)
        row = team.jobs(None, self.db, cube='affiliate')[0]
        self.assertEqual(row['detail'], 'owner step pending: docs/AFFILIATE-TENGLISH.md')
        auto.put('enabled', True, self.db)
        self.assertIn('Optional: Gumroad affiliates', optional_steps.summary(self.db, SUNDAY, env={}))
        self.assertIn('inka OFF', self.call('/affiliate'))
        self.assertIn('Affiliates ON', self.call('/affiliate done'))
        self.assertNotIn('affiliates', optional_steps.summary(self.db, SUNDAY, env={}))
        self.assertTrue((Path(__file__).resolve().parents[1] / 'docs' / 'AFFILIATE-TENGLISH.md').is_file())


if __name__ == '__main__':
    unittest.main()
