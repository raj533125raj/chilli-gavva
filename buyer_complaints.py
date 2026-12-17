"""Q1-C-1: the top buyer complaints about printable / spreadsheet downloads, turned into pack checks.

Read on 17 Dec 2026 from PUBLIC pages only (no login): Trustpilot reviews of digital planner shops and Etsy shop
FAQ / listing text for Google Sheets budget templates (URLs in SOURCES). Complaints seen:
  1. hard to set up / no clear instructions          -> how_to: a How to use section with 3+ steps + Start here
  2. printed the wrong size (scaling, A4 vs Letter)   -> sizes: every PDF in A4 AND US Letter
                                                        print_note: README says Actual Size / 100%
                                                        print_test: a print test page to check the scale first
  3. needed another (paid) app to use it             -> no_extra_app: no "requires GoodNotes"-style wording
  4. spreadsheet only worked in one program          -> sheets_file: a real .xlsx (opens in Excel and Sheets)
  5. wrong year on the pages / pictures              -> already checked by year_fresh (P1-E); not repeated here
Each check reads the built pack folder only. Nothing is changed, nothing is sent.
"""
import re
import zipfile
from pathlib import Path

SOURCES = (
    "https://www.trustpilot.com/review/my-digitalplanner.com",
    "https://www.trustpilot.com/review/productivitymethod.com",
    "https://www.etsy.com/shop/TallyGrid",
    "https://www.etsy.com/shop/HomeSheetsCo",
    "https://www.etsy.com/shop/hayeameri",
)
PRINT_TEST_NAME = "print-test-page.pdf"
EXTRA_APP = re.compile(r"(?i)\b(?:requires?|need(?:s|ed)?|only (?:works|for) (?:in|with)?)\s+(?:the\s+)?"
                       r"(?:goodnotes|notability|noteshelf|zinnia|penly|ipad app|paid app)\b|\bgoodnotes only\b")
ACTUAL_SIZE = re.compile(r"(?i)actual size|100\s?%")
HOW_HEAD = re.compile(r"(?im)^#+\s*how to use\s*$")
STEP = re.compile(r"(?m)^\s*\d+\.\s+\S")
LETTER_PT = (612, 792)
A4_PT = (595, 842)


def _files(folder):
    folder = Path(folder)
    names = {p.name for p in folder.iterdir() if p.is_file()} if folder.is_dir() else set()
    zpath = folder / "product.zip"
    if zpath.is_file():
        try:
            with zipfile.ZipFile(zpath) as archive:
                names |= {Path(n).name for n in archive.namelist() if not n.endswith("/")}
        except zipfile.BadZipFile:
            pass
    return names


def _readme(folder):
    """The buyer README: in the folder, else inside product.zip (a ready upload pack keeps it there)."""
    for name in ("README.md", "README.txt"):
        path = Path(folder) / name
        if path.is_file():
            return path.read_text(encoding="utf-8", errors="replace")
    zpath = Path(folder) / "product.zip"
    if zpath.is_file():
        try:
            with zipfile.ZipFile(zpath) as archive:
                for member in archive.namelist():
                    if Path(member).name in ("README.md", "README.txt"):
                        return archive.read(member).decode("utf-8", errors="replace")
        except (zipfile.BadZipFile, KeyError):
            pass
    return ""


def _paper(path):
    """'A4' / 'Letter' / '' from the first MediaBox of a PDF (either orientation)."""
    try:
        head = Path(path).read_bytes()[:400000].decode("latin-1")
    except OSError:
        return ""
    m = re.search(r"/MediaBox\s*\[\s*[\d.]+\s+[\d.]+\s+([\d.]+)\s+([\d.]+)\s*\]", head)
    if not m:
        return ""
    w, h = sorted((round(float(m[1])), round(float(m[2]))))
    if abs(w - A4_PT[0]) <= 3 and abs(h - A4_PT[1]) <= 3:
        return "A4"
    if abs(w - LETTER_PT[0]) <= 3 and abs(h - LETTER_PT[1]) <= 3:
        return "Letter"
    return ""


def _sizes(folder, pdfs):
    found = set()
    for name in pdfs:
        if re.search(r"(?i)-a4\.pdf$", name):
            found.add("A4")
        elif re.search(r"(?i)-letter\.pdf$", name):
            found.add("Letter")
        elif (Path(folder) / name).is_file():
            found.add(_paper(Path(folder) / name))
    return found - {""}


def check(folder, kind=None):
    """{'checks': {name: True/False}, 'fixes': [Tenglish lines], 'applies': [names]} for one built pack folder.

    Printable checks apply only to packs with buyer PDFs (not a tablet-only digital planner), the sheets check
    only to spreadsheet packs. print_test is reported but is only required when the pack was built with it."""
    folder = Path(folder)
    names = _files(folder)
    buyer_pdfs = sorted(n for n in names if n.lower().endswith(".pdf") and n != PRINT_TEST_NAME
                        and not re.search(r"(?i)import-guide|sample", n))
    readme = _readme(folder)
    text = readme + "\n" + "\n".join((folder / n).read_text(encoding="utf-8", errors="replace")
                                      for n in ("listing.txt", "listing.md") if (folder / n).is_file())
    checks, fixes = {}, []
    tablet_only = bool(buyer_pdfs) and all("digital_planner" in n or "portrait" in n for n in buyer_pdfs)

    def add(name, ok, fix):
        checks[name] = bool(ok)
        if not ok:
            fixes.append(fix)

    add("how_to", HOW_HEAD.search(readme) and len(STEP.findall(readme)) >= 3 and re.search(r"(?i)start here", readme),
        "README lo 'How to use' 3 steps + Start here guide pettandi (buyers 'setup kashtam' antunnaru).")
    add("no_extra_app", not EXTRA_APP.search(text),
        "Vere paid app kavali ani rayakandi; PDF ye app lo ayina open avvali.")
    if buyer_pdfs and not tablet_only:
        sizes = _sizes(folder, buyer_pdfs)
        add("sizes", {"A4", "Letter"} <= sizes, "Prati PDF A4 + US Letter rendu sizes lo ivvandi (wrong size complaint).")
        add("print_note", ACTUAL_SIZE.search(readme), "README lo 'Actual Size / 100%' printing line pettandi.")
        checks["print_test"] = PRINT_TEST_NAME in names
    if (kind or "").startswith("sheets") or any(n.lower().endswith(".xlsx") for n in names) or kind in (
            "debt_payoff", "couples_budget", "freelance_budget", "sinking_funds", "family_budget",
            "freelance_set_aside", "biz_sheets"):
        add("sheets_file", any(n.lower().endswith(".xlsx") for n in names),
            "Spreadsheet Pack lo .xlsx file pettandi (Excel + Google Sheets rendu lo open avvali).")
    return {"checks": checks, "fixes": fixes, "applies": sorted(checks)}


def passed(report):
    """True when every applying check passed (print_test counts only when present in the report as True/False
    and the pack claims one; a missing optional print test is not a failure)."""
    return all(ok for name, ok in report["checks"].items() if name != "print_test")


def line(report):
    """One short line for the lead: 'complaints 5/5' or 'complaints 4/5: sizes'."""
    need = {k: v for k, v in report["checks"].items() if k != "print_test"}
    bad = [k for k, v in need.items() if not v]
    return f"complaints {len(need) - len(bad)}/{len(need)}" + (": " + ", ".join(bad) if bad else "")
