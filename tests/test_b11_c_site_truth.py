"""CC-BIG-11 C-1: the website line tells the REAL missing step.

Evidence: '/site auto on' said ON ✅, the publish run was green, but its Pages preflight skipped the deploy
('Pages aapanu: Settings -> Pages -> Source lo GitHub Actions ...') and the site stayed 404. Now:
  preflight says missing -> ONE evening line + /site status; then Sundays only
  404                    -> the same line (once, then Sundays)
  200                    -> 'Website live ✅ <url>' once
"""
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import listed_site  # noqa: E402
import site_health  # noqa: E402
import site_seo  # noqa: E402

MON = dt.datetime(2026, 12, 14, 14, 0, tzinfo=dt.timezone.utc)   # Monday evening (IST)
LINE = "Website ON cheyyaledu: GitHub → chilli-gavva → Settings → Pages → Source = GitHub Actions (okkasari)"
ENV = {"GITHUB_REPOSITORY": "owner/robot", "GITHUB_TOKEN": "fixture-token"}


class FakeActions:
    """publish.yml runs + one run's jobs (check-setup ok, build-and-deploy skipped by the preflight)."""

    def __init__(self, deploy="skipped"):
        self.deploy = deploy
        self.urls = []

    def __call__(self, request, timeout=None):
        url = request.full_url
        self.urls.append(url)
        assert request.get_method() == "GET", url
        if url.endswith("/actions/workflows/publish.yml/runs?per_page=10"):
            body = {"workflow_runs": [{"id": 7, "head_sha": "x", "status": "completed", "conclusion": "success",
                                       "created_at": "2099-01-01T00:00:00Z"}]}
        elif url.endswith("/actions/runs/7/jobs?per_page=20"):
            body = {"jobs": [{"name": "check-setup", "conclusion": "success"},
                             {"name": "build-and-deploy", "conclusion": self.deploy}]}
        else:
            raise OSError("unexpected URL " + url)
        out = io.BytesIO(json.dumps(body).encode())
        out.status = 200
        return out


class SiteTruth(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        auto.put("pages_catalog", {"x": 1}, self.db)
        site_seo.set_auto(True, self.db)
        site_seo.request(self.db, MON - dt.timedelta(days=2))
        site_seo.record_result("started", db_path=self.db, now=MON - dt.timedelta(days=2))

    def week(self):
        return [site_health.evening_line(self.db, MON + dt.timedelta(days=n)) for n in range(7)]

    def test_preflight_missing_is_told_once_then_sundays_only(self):
        github = FakeActions("skipped")
        listed_site.dispatch(self.db, ENV, github, lambda text: None)
        self.assertTrue(any(u.endswith("/runs/7/jobs?per_page=20") for u in github.urls))
        self.assertEqual(auto.get(site_seo.RESULT_KEY, {}, self.db)["state"], "setup_missing")
        lines = self.week()
        self.assertEqual(lines[0], LINE)
        self.assertEqual(lines[1:6], [""] * 5)
        self.assertEqual(lines[6], LINE)                 # Sunday 20 Dec
        self.assertEqual(site_health.evening_line(self.db, MON), LINE)   # same evening again (card preview)
        status = site_seo.status_text(self.db)
        self.assertIn("Pages preflight: setup ledu", status)
        self.assertIn("Settings → Pages → Source = GitHub Actions", status)
        self.assertNotIn("LIVE ✅", status)

    def test_green_run_with_real_deploy_stays_live_result(self):
        listed_site.dispatch(self.db, ENV, FakeActions("success"), lambda text: None)
        self.assertEqual(auto.get(site_seo.RESULT_KEY, {}, self.db)["state"], "live")

    def test_404_is_told_once(self):
        site_health.run(self.db, MON, fetch=lambda url: (404, "There isn't a GitHub Pages site here."))
        lines = self.week()
        self.assertEqual(lines[0], LINE)
        self.assertEqual(lines[1:6], [""] * 5)
        self.assertIn("Missing step:", "\n".join(site_health.status_lines(self.db)))

    def test_200_says_live_once_and_never_the_setup_line(self):
        site_health.run(self.db, MON, fetch=lambda url: (404, "Site not found"))
        self.assertEqual(site_health.evening_line(self.db, MON), LINE)
        later = MON + dt.timedelta(days=1)
        auto.put(site_seo.RESULT_KEY, {"state": "live", "ts": "2099-01-02T00:00:00Z", "day": "x"}, self.db)
        site_health.run(self.db, later, fetch=lambda url: (200, "<html>Chilli</html>"))
        line = site_health.evening_line(self.db, later)
        self.assertTrue(line.startswith("Website live ✅ https://"), line)
        self.assertEqual(site_health.evening_line(self.db, later + dt.timedelta(days=1)), "")
        self.assertEqual(site_health.evening_line(self.db, MON + dt.timedelta(days=6)), "")   # Sunday: live, quiet
        self.assertEqual(site_health.missing_step(self.db), "")


if __name__ == "__main__":
    unittest.main()
