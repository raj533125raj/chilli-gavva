"""CC-BIG-6 CSA-1: every Draft names a buyer, an exact contents list, its job and a buildable format.

Live 6-7 Dec shapes: 40 rejects ("Buyer ki use clear ga ledu" 21, "Format the builder cannot make" 6, "Buyer
details inka ready kaaledu" 4) and generic titles (#155 "Families Budget Spreadsheet Organizing Daily Records",
#153/#154 "Applicants Resume Bundle Organizing Job Applications")."""
import random
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import checker
import draft_quality
import draft_titles
import draft_writer as dw
import guardrails
import product_builder as pb
import product_council
import workforce

ROOT = Path(__file__).resolve().parent.parent
TOPICS = [t for f in sorted((ROOT / 'recipes').glob('niche_*.yaml'))
          for t in re.findall(r'topic: "([^"]+)"', f.read_text())]
GENERIC_155 = ("PRODUCT NAME: Families Budget Spreadsheet Organizing Daily Records\nBUYER: families\nPRICE: [amount]\n"
               "PLATFORM: Gumroad\nWHAT'S INSIDE: tabs\nHOW TO USE: Open it.\n"
               "LISTING TITLE: Families Budget Spreadsheet Organizing Daily Records\nLISTING DESCRIPTION: A sheet.\n"
               "SEARCH TAGS: a, b, c, d, e\nFILE FORMAT: XLSX\nPAGES: 3 sheets\nORIENTATION: Landscape\n"
               "LICENSE: Personal use only\nDELIVERY: Instant download\n")
APP_DRAFT = GENERIC_155.replace("Families Budget Spreadsheet Organizing Daily Records", "Families Budget Mobile App")


def offline(prompt, size=None):
    return None


class DraftWriter(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = str(self.root / 'robot.db')
        self.products = self.root / 'products'
        guardrails.connect(self.db).close()

    def test_format_is_chosen_before_writing_and_never_app_physical_course(self):
        self.assertGreaterEqual(len(TOPICS), 15)
        for topic in TOPICS:
            self.assertTrue(dw.plan_format(topic), topic)
        for topic in ('[Budget Sheets Agent] budget mobile app for couples', 'video course on budgeting',
                      'physical planner printed and shipped', 'SaaS dashboard for freelancers'):
            self.assertIsNone(dw.plan_format(topic), topic)
        calls = []
        result = workforce.step_draft({'payload': {'topic': '[Budget Sheets Agent] budget mobile app for couples'}},
                                      {'db_path': self.db, 'llm': lambda p, size=None: calls.append(p),
                                       'rng': random.Random(1), 'products_dir': self.products})
        self.assertEqual(calls, [])   # no AI spent on a format the builder cannot make
        self.assertIn('Format the builder cannot make', result['summary'])

    def test_every_niche_topic_gets_a_complete_passing_rules_draft(self):
        jobs = set()
        for topic in TOPICS:
            with self.subTest(topic=topic[:50]):
                spec = dw.candidates(topic, dw.plan_format(topic))[0]
                text, why = dw.write_rules_draft(topic, self.db, self.products)
                if spec['job'] in jobs:   # the same proven spec again: no near-copy Draft (24h 'similar' reject)
                    self.assertIsNone(text)
                    self.assertIn('already used', why)
                    continue
                jobs.add(spec['job'])
                self.assertTrue(text, why)
                self.assertEqual(draft_quality.validate(text), [])
                self.assertEqual(draft_titles.validate(text), [])
                self.assertEqual(dw.completeness_reasons(text, topic, dw.taken_titles(self.db, self.products)), [])
                self.assertEqual(product_council.precheck(text, topic, None, self.db), [])
                check = checker.check_draft(text, topic, ctx={'llm': offline, 'db_path': self.db}, db_path=self.db)
                self.assertGreaterEqual(check['score'], 75)
                self.assertEqual(check['verdict'], 'pass')
                fid = re.search(r'(?m)^FORMAT: (\w+)$', text).group(1)
                self.assertEqual(dw.plan_format(topic, text), fid)
                self.assertFalse(dw.GENERIC_TITLE.search(re.search(r'PRODUCT NAME: (.+)', text).group(1)))
                guardrails.request_approval('public_draft', f'Draft: {topic[:60]}', text, db_path=self.db)

    def test_contents_list_is_exactly_what_the_builder_makes_without_ai(self):
        cases = {'[Budget Sheets Agent] Google Sheets shared budget for couples who split bills': 'sheets',
                 '[ADHD Planners Agent] printable energy-based daily planner for ADHD adults': 'planner',
                 '[Notion Templates Agent] Notion client CRM for freelancers with leads and projects': 'notion',
                 '[2027 Planners Agent] printable 2027 monthly planner for classroom teachers': 'dated_planner',
                 '[Resume Bundle Agent] ATS-friendly one-page resume template for job seekers': 'resume'}
        for topic, kind in cases.items():
            with self.subTest(kind=kind):
                text, _ = dw.write_rules_draft(topic, self.db, self.products)
                niche = pb.niche_for_draft('Draft: ' + topic, text)
                self.assertEqual(pb.NICHES[niche]['kind'], kind)
                spec, reason = pb.fallback_spec(niche, text)   # the AI-down build path
                self.assertIsNone(reason)
                inside = text.split("WHAT'S INSIDE:")[1].split('HOW TO USE:')[0]
                if kind == 'sheets':
                    names = [s['name'] for s in spec['sheets']]
                    self.assertEqual(names, re.findall(r'Tab \d+ ([^(]+?) \(', inside))
                elif kind in ('planner', 'dated_planner'):
                    self.assertEqual([p['title'] for p in spec['pages']], re.findall(r'Page \d+ ([^(]+?) \(', inside))
                    self.assertFalse(spec.get('daily_page'))
                elif kind == 'notion':
                    named = [p['title'] for p in spec['pages']] + [d['name'] for d in spec['databases']]
                    for name in named:
                        self.assertIn(name, inside)
                else:
                    self.assertEqual(spec['tracker']['name'], 'Job Applications')
                    self.assertIn('Job application tracker (XLSX)', inside)

    def test_title_used_by_draft_pack_or_live_listing_is_never_reused(self):
        topic = '[Budget Sheets Agent] Google Sheets shared budget for couples who split bills'
        first, _ = dw.write_rules_draft(topic, self.db, self.products)
        self.assertIn('PRODUCT NAME: Couples Shared Bills Budget Spreadsheet', first)
        import gumroad_autolist as auto
        with auto.connect(self.db) as conn:   # a live listing already has that title
            conn.execute("INSERT INTO gumroad_attempts(aid,tries,day,state,product_id,url,kind,title) "
                         "VALUES (32,1,'2026-12-06','listed','p32','https://example.com/l/p32','sheets',"
                         "'Couples Shared Bills Budget Spreadsheet')")
        second, _ = dw.write_rules_draft(topic, self.db, self.products)
        self.assertIn('PRODUCT NAME: Roommates Shared Bills Budget Spreadsheet', second)
        pack = self.products / 'upload' / '40-roommates'
        pack.mkdir(parents=True)
        (pack / 'listing.txt').write_text('TITLE: Roommates Shared Bills Budget Spreadsheet\n')
        third, why = dw.write_rules_draft(topic, self.db, self.products)
        self.assertNotIn('Roommates Shared Bills', third or '')
        self.assertNotIn('Couples Shared Bills', third or '')
        # A Draft too similar to one still waiting is not written either (it would be rejected at 24h).
        guardrails.request_approval('public_draft', 'Draft: couples', first, db_path=self.db)
        self.assertTrue(dw.too_similar(first, self.db))

    def test_live_generic_and_app_ai_drafts_are_replaced_by_rules_draft(self):
        topic = '[Budget Sheets Agent] Google Sheets monthly household budget for families'
        for bad in (GENERIC_155, APP_DRAFT):
            with self.subTest(bad=bad[:50]):
                asks = []

                def llm(prompt, size=None):
                    asks.append(prompt)
                    return bad
                result = workforce.step_draft({'payload': {'topic': topic, 'research': 'notes'}},
                                              {'db_path': self.db, 'llm': llm, 'rng': random.Random(1),
                                               'products_dir': self.products})
                self.assertEqual(result['mode'], 'rules')
                self.assertEqual(len(asks), 2)   # the draft + its one real rewrite
                self.assertIn('DRAFT RULES', asks[0])
                self.assertIn('FORMAT: sheets', asks[0])
                payload = guardrails.get_approval(result['approval_id'], self.db)['payload']
                self.assertNotIn('Organizing Daily Records', payload)
                self.assertNotIn('Mobile App', payload)
                self.assertEqual(dw.completeness_reasons(payload, topic), [])
                with guardrails.connect(self.db) as conn:   # next case starts from an empty queue
                    conn.execute("DELETE FROM approvals")

    def test_resume_template_title_shape_is_flagged(self):
        for title in ('Applicants Resume Bundle Organizing Job Applications', 'Families Budget Spreadsheet Organizing Daily Records',
                      'Applicants Resume Bundle Pack'):
            self.assertTrue(dw.GENERIC_TITLE.search(title), title)
        for title in ('Job Seekers Resume And Job Application Template Bundle', 'Couples Shared Bills Budget Spreadsheet'):
            self.assertFalse(dw.GENERIC_TITLE.search(title), title)

    def test_ai_down_run_once_still_makes_a_rules_draft_without_invented_research(self):
        topic = '[Freelancer Trackers Agent] Google Sheets invoice tracker with an overdue follow-up list for freelancers'
        workforce.enqueue('research', {'topic': topic}, db_path=self.db)
        with patch('rest_window.in_rest_window', return_value=False), \
                patch.object(workforce, '_alert_ai_down', return_value=False):
            first = workforce.run_once(max_tasks=4, db_path=self.db, llm=offline, rng=random.Random(3))
        self.assertNotIn('ai_down', first)
        drafts = [a for a in guardrails.pending(self.db) if a['kind'] == 'public_draft']
        self.assertEqual(len(drafts), 1)
        payload = guardrails.get_approval(drafts[0]['id'], self.db)['payload']
        self.assertIn('Invoice Follow-Up Tracker Spreadsheet', payload)
        self.assertTrue(payload.rstrip().endswith('FORMAT: sheets'))
        with guardrails.connect(self.db) as conn:
            research = conn.execute("SELECT result FROM tasks WHERE kind='research'").fetchone()[0]
        self.assertIn('"text": ""', research)


if __name__ == '__main__':
    unittest.main()
