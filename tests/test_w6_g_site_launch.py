"""W6-G-1: website launch text. A Cowork section is published only when the import let it through: no owner
[CHECK] pending, the Cowork gate and the money check passed. Store links use the real profile URL at build time.
Without a kept section the site keeps its own text (nothing is invented)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import import_cowork_content as importer  # noqa: E402
import site_launch  # noqa: E402
import site_trust  # noqa: E402

SITE = """# Q-1 — Website launch content

## 1. Home page text (150 words or less)

**Simple records and planning files.**

Our shop has Excel files for record keeping. Browse the shop here: [Our store](https://rajster3184.gumroad.com)

**Word count:** about 20 words.

## 2. About text

We make simple spreadsheet files for people who keep their own records.

## 3. Privacy note (short)

We do not ask you to create an account on this site. We count page visits in total.
[CHECK before publishing: confirm the hosting setup and what the host logs.]

## 4. Contact line (no personal data)

Questions about a file? Use the store profile link on the product page. We reply when we can.

## 5. FAQ (5 questions)

**Are the files for personal use?**
Yes. Each file's license says so.

## 6. Launch-day check list (10 points)

- Check the links.
"""


class SiteImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.src = self.dir / "site-launch.md"
        self.src.write_text(SITE, encoding="utf-8")
        self.out = self.dir / "site_launch.json"

    def test_section_with_an_owner_check_is_never_kept(self):
        kept, dropped = importer.import_site(self.src, self.out)
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertNotIn("privacy", data)
        self.assertTrue(any(line.startswith("privacy: held back, owner check first") for line in dropped), dropped)

    def test_a_clean_section_is_kept_and_store_link_becomes_a_placeholder(self):
        text = SITE.replace("[CHECK before publishing: confirm the hosting setup and what the host logs.]", "")
        self.src.write_text(text, encoding="utf-8")
        importer.import_site(self.src, self.out)
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertIn("contact", data)
        self.assertIn("Questions about a file", data["contact"]["paragraphs"][0])
        self.assertNotIn("[CHECK", json.dumps(data))
        home_text = json.dumps(data.get("home", {}))
        self.assertNotIn("gumroad.com", home_text)

    def test_medical_word_sentence_holds_the_section(self):
        text = SITE.replace("We reply when we can.", "We give no medical advice.")
        self.src.write_text(text, encoding="utf-8")
        _kept, dropped = importer.import_site(self.src, self.out)
        self.assertTrue(any(line.startswith("contact: section held back") for line in dropped), dropped)


class SiteUse(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "site_launch.json"

    def test_privacy_page_uses_the_cleared_text_and_falls_back_without_it(self):
        with mock.patch.object(site_launch, "SITE_FILE", self.path.with_name("missing.json")):   # Q3-B-1: a real site_launch.json now exists; the fallback needs none
            generic = site_trust.page_html("privacy", "https://ex.github.io/chilli", None)
        self.assertIn("does not collect personal information", generic)
        self.path.write_text(json.dumps({"privacy": {"paragraphs": ["We count page visits in total only."]}}),
                             encoding="utf-8")
        with mock.patch.object(site_launch, "SITE_FILE", self.path):
            page = site_trust.page_html("privacy", "https://ex.github.io/chilli", None)
        self.assertIn("We count page visits in total only.", page)
        self.assertNotIn("does not collect personal information", page)

    def test_store_placeholder_becomes_the_profile_link(self):
        self.path.write_text(json.dumps({"contact": {"paragraphs": ["Ask on the [store page]({profile})."]}}),
                             encoding="utf-8")
        html_text = site_launch.section_html("contact", "https://seller.gumroad.com/", self.path)
        self.assertIn('href="https://seller.gumroad.com/"', html_text)
        self.assertIn(">store page</a>", html_text)
        self.assertNotIn("{profile}", html_text)

    def test_no_file_means_no_home_intro_and_no_faq(self):
        self.assertEqual(site_launch.home_html("", self.path), "")
        self.assertEqual(site_launch.faq_html("", self.path), "")


if __name__ == "__main__":
    unittest.main()
