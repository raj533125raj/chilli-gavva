"""The six 2027 planning seasons enter the ordinary niche research queue four weeks early."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
import niche_topics
import recipe_runner
import season


class BuyingCalendar(unittest.TestCase):
    def test_every_start_has_exact_four_week_lead_and_end(self):
        self.assertEqual(len(season.BUYING_2027), 6)
        self.assertEqual({r[0] for r in season.BUYING_2027},
                         {'new-year', 'valentine', 'spring-cleaning', 'wedding', 'school-prep', 'mid-year-reset'})
        for key, start, end, niche, idea in season.BUYING_2027:
            with self.subTest(season=key):
                first = dt.date(2027, *start)-dt.timedelta(days=28)
                self.assertNotIn(idea, season.buying_ideas(niche, first-dt.timedelta(days=1)))
                for day in (first, dt.date(2027, *start), dt.date(2027, *end)):
                    self.assertIn(idea, season.buying_ideas(niche, day))
                    self.assertIn(idea, season.ideas_for(niche, day))
                self.assertNotIn(idea, season.buying_ideas(niche, dt.date(2027, *end)+dt.timedelta(days=1)))
                self.assertNotIn(idea, season.buying_ideas(niche, dt.date(2028, *start)))

    def test_all_six_queue_normal_research_once_with_no_auto_approval(self):
        root = Path(__file__).resolve().parents[1]
        for key, start, end, niche, idea in season.BUYING_2027:
            with self.subTest(season=key), tempfile.TemporaryDirectory() as tmp:
                recipe = recipe_runner._load_yaml(str(root/'recipes'/(niche+'.yaml')))
                now = dt.datetime.combine(dt.date(2027, *start)-dt.timedelta(days=28),
                                          dt.time(7), dt.timezone.utc)
                db = str(Path(tmp)/'robot.db')
                with niche_topics.connect(db) as conn:
                    conn.execute("INSERT INTO niche_topics(niche,idea,status,source,ts) "
                                 "VALUES(?,?,'new','season2027','2000-01-01')",
                                 (niche, 'Expired seasonal backlog idea'))
                tasks = niche_topics.fresh_tasks(recipe, db, None, now)
                self.assertTrue(tasks)
                self.assertTrue(all(t['kind'] == 'research' for t in tasks))
                with niche_topics.connect(db) as conn:
                    row = conn.execute('SELECT source,status FROM niche_topics WHERE niche=? AND idea=?',
                                       (niche, idea)).fetchone()
                    self.assertEqual(row, ('season2027', 'used'))
                    self.assertEqual(conn.execute('SELECT status FROM niche_topics WHERE idea=?',
                                                  ('Expired seasonal backlog idea',)).fetchone()[0], 'new')
                    tables = {r[0] for r in conn.execute('SELECT name FROM sqlite_master')}
                    if 'approvals' in tables:
                        self.assertEqual(conn.execute("SELECT COUNT(*) FROM approvals WHERE status='approved'").fetchone()[0], 0)
                niche_topics.fresh_tasks(recipe, db, None, now)
                with niche_topics.connect(db) as conn:
                    self.assertEqual(conn.execute('SELECT COUNT(*) FROM niche_topics WHERE niche=? AND idea=?',
                                                  (niche, idea)).fetchone()[0], 1)
