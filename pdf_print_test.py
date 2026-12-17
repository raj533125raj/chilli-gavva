"""Q1-C-1: a one-page print test for printable packs (buyer complaint: "printed the wrong size").

The buyer prints this page first at Actual Size / 100% and measures two lines: 10 cm and 4 inches. If they measure
right, the printer keeps the planner's real size. Everything sits inside the area both A4 and US Letter paper
share (centred, 0.5 in margins), so the same page works on either paper. Plain text only: no claims, no amounts.
"""
from pathlib import Path

import pdf_design

PT_PER_CM = 72 / 2.54
PT_PER_IN = 72.0
COMMON_W, COMMON_H = 595, 792          # A4 width x US Letter height = the area both papers have


def make(path, title="Print test page"):
    pdf = pdf_design.Pdf("A4", footer=f"{title} · print at Actual Size / 100%")
    pdf.auto_notes = False
    pdf.new_page()
    left = (pdf.w - COMMON_W) / 2 + 54
    top = (pdf.h + COMMON_H) / 2 - 72
    pdf.text(left, top, "Print test page", 20, bold=True)
    y = top - 34
    for line in ("Print this page first, before the planner pages.",
                 "In the print window choose Actual Size (or Scale 100%). Do not choose Fit to page.",
                 "Then measure the two lines below with a ruler."):
        for part in pdf_design.wrap_text(line, 11, COMMON_W - 108):
            pdf.text(left, y, part, 11)
            y -= 17
    y -= 30
    for label, length in (("This line is 10 cm long", 10 * PT_PER_CM), ("This line is 4 inches long", 4 * PT_PER_IN)):
        pdf.text(left, y + 10, label, 10)
        pdf.line(left, y, left + length, y, gray=0.0, width=1.2)
        for tick in (0, length):
            pdf.line(left + tick, y - 6, left + tick, y + 6, gray=0.0, width=1.2)
        y -= 60
    pdf.rect(left, y - 2 * PT_PER_CM, 2 * PT_PER_CM, 2 * PT_PER_CM, gray=0.0, width=1.0)
    pdf.text(left + 2 * PT_PER_CM + 12, y - PT_PER_CM, "This square is 2 cm on each side", 10)
    y -= 2 * PT_PER_CM + 40
    for line in ("Lines the right length: print the planner pages the same way.",
                 "Lines too short: the printer shrank the page. Turn off Fit to page and print again.",
                 "A4 paper: use the A4 PDF. US Letter paper: use the Letter PDF."):
        for part in pdf_design.wrap_text(line, 11, COMMON_W - 108):
            pdf.text(left, y, part, 11)
            y -= 17
    pdf.save(str(Path(path)), title=title)
    return Path(path)
