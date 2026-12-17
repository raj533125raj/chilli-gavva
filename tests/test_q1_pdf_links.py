"""Q1-0B: a web link printed in a PDF (even when wrap_text splits it over lines) is ONE clickable link that holds
the whole address. The free sample's "Full version" page needs this: its paid link with utm tags is ~95 characters
and the sample check looks for the whole link in the file. All files are written in a temporary folder."""
import tempfile
import unittest
from pathlib import Path

import pdf_design

URL = "https://example.gumroad.com/l/pack-31?utm_source=sample&utm_medium=referral&utm_campaign=sample"


def build(lines_after=("Personal use only.",), url=URL, width=300):
    pdf = pdf_design.Pdf("A4")
    pdf.new_page()
    y = 500
    for line in pdf_design.wrap_text(url, 12, width):
        pdf.text(42, y, line, 12)
        y -= 20
    for text in lines_after:
        pdf.text(42, y, text, 12)
        y -= 20
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "t.pdf"
        pdf.save(str(path), title="t")
        return path.read_bytes().decode("latin-1")


class PrintedLinks(unittest.TestCase):
    def test_wrapped_link_is_one_full_clickable_link(self):
        self.assertGreater(len(pdf_design.wrap_text(URL, 12, 300)), 1)      # really wrapped
        data = build()
        self.assertIn("/S /URI /URI (" + URL + ")", data)
        self.assertEqual(data.count("/S /URI"), 1)

    def test_next_sentence_is_not_glued_to_the_link(self):
        data = build(lines_after=("Thanks",))                               # one word, no spaces
        self.assertIn("/URI (" + URL + ")", data)
        self.assertNotIn(URL + "Thanks", data)

    def test_short_link_on_one_line(self):
        data = build(url="https://example.com/a")
        self.assertIn("/URI (https://example.com/a)", data)

    def test_page_without_link_has_no_uri(self):
        pdf = pdf_design.Pdf("A4")
        pdf.new_page()
        pdf.text(42, 500, "Plain words only", 12)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.pdf"
            pdf.save(str(path), title="t")
            self.assertNotIn(b"/URI", path.read_bytes())

    def test_printed_urls_reads_split_lines(self):
        ops = ["BT /F1 12 Tf 42.0 500.0 Td (https://example.com/a-very-long-path-that-was-wrap) Tj ET",
               "BT /F1 12 Tf 42.0 480.0 Td (ped-here) Tj ET",
               "BT /F1 12 Tf 42.0 460.0 Td (Personal use only.) Tj ET"]
        found = pdf_design._printed_urls(ops)
        self.assertEqual([u for _i, u, _r in found], ["https://example.com/a-very-long-path-that-was-wrapped-here"])


if __name__ == "__main__":
    unittest.main()
