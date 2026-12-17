"""P2-F-1: free sample -> paid funnel. The sample page ends with the paid link (utm sample), README / PDF get the
same link, the paid page links its sample, and a follower update DRAFT waits in /todo (never posted)."""
import datetime as dt
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_samples  # noqa: E402
import owner_todo  # noqa: E402
from test_b11_f_todo import call  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
PAID = "https://example.gumroad.com/l/pack-31"
SAMPLE = "https://example.gumroad.com/l/pack-31-sample"


class SampleFunnel(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def test_paid_link_is_tagged_sample(self):
        link = gumroad_samples.paid_link(PAID)
        self.assertEqual(link, PAID + "?utm_source=sample")   # Q2-0B: short form so the link fits one sample PDF line
        self.assertEqual(gumroad_samples.paid_link(link), link)                      # idempotent
        self.assertEqual(gumroad_samples.paid_link("https://example.com/x"), "https://example.com/x")

    def test_build_passes_the_tagged_link_to_files_and_page(self):
        parent = types.SimpleNamespace(aid=31, price=100, name="Pet Expense Tracker Template for Excel",
                                       pack=Path("/x/31-pet"), kind="sheets", currency="usd")
        seen = {}

        def fake_build(aid, products_dir, db_path, member_spec=None, paid_url=None, compact=False):
            seen["files"] = paid_url
            folder = Path(self.db).parent / "sample"
            folder.mkdir(exist_ok=True)
            (folder / "listing.txt").write_text("Title: Sample\nDescription: Three pages.\n")
            return folder
        with mock.patch("tg_listed.get_listed", return_value={"url": PAID}), \
                mock.patch("free_sample.build", side_effect=fake_build), \
                mock.patch("gumroad_samples.check", side_effect=lambda f, link: seen.__setitem__("check", link)), \
                mock.patch("listing_description.make", return_value="Three real pages."), \
                mock.patch("cowork_samples.fit_for", return_value=None), \
                mock.patch("sample_pdf.pdf_pages", return_value=[1, 2, 3]), \
                mock.patch("listing_fields.parse_fields", return_value={"title": "Sample", "description": "x"}), \
                mock.patch("listing_builder.Listing", side_effect=lambda *a, **k: a):
            listing = gumroad_samples.build(parent, 500, self.db, None)
        tagged = gumroad_samples.paid_link(PAID)
        self.assertEqual(seen["files"], tagged)        # README + PDF are written with this link
        self.assertEqual(seen["check"], tagged)        # and checked for it
        self.assertTrue(gumroad_samples.ends_with_paid_link(listing[3], tagged))

    def test_paid_page_links_its_sample(self):
        import listing_repairs
        pack = types.SimpleNamespace(pack=Path("/x"), aid=31, name="Pet", description="", tags=(), summary="")
        product = {"id": "p31", "name": "Pet", "description": "<p>Pet tracker.</p>", "tags": ["pet"]}
        checks = {k: True for k in ("title", "tags", "cover", "previews", "thumbnail", "sample")}
        checks.update({k: True for k in listing_repairs.audit.SECTIONS})
        checks["sample"] = False
        with mock.patch("listing_repairs.audit.audit_product", return_value={"checks": checks}), \
                mock.patch("listing_repairs.sample_url", return_value=SAMPLE):
            fields, _images, _thumb = listing_repairs.repair_plan(product, pack, self.db)
        self.assertIn(f'<a href="{SAMPLE}">Free sample</a>', fields["description"])

    def test_follower_draft_once_in_todo_until_done(self):
        self.assertTrue(gumroad_samples.save_follower_draft(31, "Pet Expense Tracker", SAMPLE, PAID, self.db, NOW))
        self.assertFalse(gumroad_samples.save_follower_draft(31, "Pet Expense Tracker", SAMPLE, PAID, self.db, NOW))
        text = gumroad_samples.follower_drafts(self.db)[0]["text"]
        self.assertIn(SAMPLE, text)
        self.assertIn("utm_source=sample", text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertNotRegex(text.lower(), r"free download|\$|\d+\.\d\d|guarantee")
        rows = [r for r in owner_todo.items(self.db, NOW) if r["kind"] == "follower"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["yes"], "Todo done follower 31")
        call("Todo done follower 31", self.db, NOW)
        self.assertEqual([r for r in owner_todo.items(self.db, NOW) if r["kind"] == "follower"], [])

    def test_save_link_makes_the_draft(self):
        pack = types.SimpleNamespace(sample_parent=31, name="Free sample: Pet Expense Tracker")
        with mock.patch("tg_listed.get_listed", return_value={"url": PAID}):
            gumroad_samples.save_link(pack, SAMPLE, self.db)
        self.assertEqual(gumroad_samples.follower_drafts(self.db)[0]["name"], "Pet Expense Tracker")


if __name__ == "__main__":
    unittest.main()
