"""CUE-1: one REAL tab from the paid workbook inside the free sample (Cowork J-1 specs, untrusted).

For the five parents the Cowork note chose, the existing free-sample kit gets sample.xlsx: the named tab's own
rows up to and including its header row (copied from the paid file), then 5 rows marked "Example" with the other
cells blank, a "FREE SAMPLE" note at the top and a link-back line to the paid product at the bottom.
The tab must really exist in the paid file (else no sample.xlsx; the PDF-only sample stays). Specs name the paid
product by its store link code, so no store account name is committed; titles/prices from Cowork are NOT used
(the sample keeps the robot's own checked title and the $0 / pay-what-you-want minimum 0 rule).
"""
import logging
import re
from pathlib import Path

LOG = logging.getLogger("sample_tab")
EXAMPLE_ROWS = 5
FILE = "sample.xlsx"
# store link code of the paid product -> the paid tab the Cowork J-1 spec chose
SPECS = {
    "pack-17": "Seasonal Maintenance",
    "pack-31": "Supplies Tracker",
    "pack-32": "Subscriptions",
    "pack-35": "Vendor List",
    "pack-58": "Job Applications",
}


def code(url):
    match = re.search(r"/l/([A-Za-z0-9_-]+)", str(url or ""))
    return match.group(1) if match else ""


def tab_for(paid_url):
    return SPECS.get(code(paid_url), "")


def _norm(name):
    return " ".join(str(name).lower().split())


def find_tab(source, tab):
    """(workbook path, rows) of the named tab in the paid pack's xlsx files, or (None, None)."""
    import mockups
    for path in sorted(Path(source).glob("*.xlsx")):
        if path.is_symlink():
            continue
        for name, rows in mockups._xlsx_sheets(path):
            if _norm(name) == _norm(tab):
                return path, rows
    return None, None


def build(source, tab, out_path, paid_title, paid_url):
    """Write sample.xlsx from the real tab. Returns the path, or None when the tab is not in the paid file."""
    import product_builder as pb
    workbook, rows = find_tab(source, tab)
    if workbook is None:
        LOG.info("free sample tab not in the paid file: %s", tab)
        return None
    head = []
    for row in rows:
        head.append(row)
        if sum(1 for cell in row if str(cell).strip()) >= 2:
            break   # the header row: everything after it is the paid file's own data
    header = head[-1] if head else []
    if sum(1 for cell in header if str(cell).strip()) < 2:
        LOG.info("free sample tab has no header row: %s", tab)
        return None
    wb = pb.Workbook()
    sheet = wb.add_sheet(tab, widths=[max(12, min(40, len(str(c)) + 4)) for c in header], freeze=False)
    wb.put(sheet, 1, 0, "FREE SAMPLE: the real " + tab + " tab from " + paid_title + ". Rows marked Example are blank to fill in.")
    r = 3
    for row in head:
        for c, value in enumerate(row):
            if value != "(formula)":
                wb.put(sheet, r, c, value)
        r += 1
    for _ in range(EXAMPLE_ROWS):
        wb.put(sheet, r, 0, "Example")
        r += 1
    wb.put(sheet, r + 1, 0, "Full version: " + paid_title + (" " + paid_url if paid_url else ""))
    out_path = Path(out_path)
    wb.save(out_path)
    return out_path
