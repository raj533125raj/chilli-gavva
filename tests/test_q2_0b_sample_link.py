"""Q2-0B: the free sample's paid link (utm_source=sample) must be found in sample.pdf even when the PDF writer
wraps it over two lines; a cut or changed link is still refused."""
import unittest

import gumroad_samples
import pdf_design

PAID = "https://example.gumroad.com/l/pack-31"


def pdf_with(lines):
    ops = [f"BT /F1 12 Tf 42.0 {700 - 20 * i:.1f} Td ({pdf_design._pdf_text(t)}) Tj ET" for i, t in enumerate(lines)]
    return ("%PDF-1.4\n" + "\n".join(ops)).encode("latin-1")


class SampleLink(unittest.TestCase):
    def test_short_tag_fits_one_pdf_line(self):
        link = gumroad_samples.paid_link(PAID)
        self.assertEqual(link, PAID + "?utm_source=sample")
        self.assertEqual(len(pdf_design.wrap_text(link, 12, 595 - 84)), 1)

    def test_whole_and_wrapped_link_found(self):
        link = gumroad_samples.paid_link(PAID)
        self.assertTrue(gumroad_samples.pdf_has_link(pdf_with(["Full version", link]), link))
        cut = pdf_design.wrap_text(link, 12, 200)
        self.assertGreater(len(cut), 1)
        self.assertTrue(gumroad_samples.pdf_has_link(pdf_with(["Open the link below."] + cut + ["Personal use only."]), link))

    def test_cut_or_other_link_refused(self):
        link = gumroad_samples.paid_link(PAID)
        cut = pdf_design.wrap_text(link, 12, 200)
        self.assertFalse(gumroad_samples.pdf_has_link(pdf_with(cut[:-1]), link))
        self.assertFalse(gumroad_samples.pdf_has_link(pdf_with([PAID.replace("31", "32") + "?utm_source=sample"]), link))
        self.assertFalse(gumroad_samples.pdf_has_link(pdf_with([cut[0], "x", *cut[1:]]), link))


if __name__ == "__main__":
    unittest.main()
