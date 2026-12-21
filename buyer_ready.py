"""Q1-E-1: one buyer-ready score per pack, shown as ONE line the lead can read, e.g.
    "#31 buyer-ready 6/6"   or   "#31 buyer-ready 4/6 (bar 6): how-to page, size cap"
Six parts, each read from the built pack only (nothing is changed or sent):
  files_open  - product.zip is whole and every buyer file opens as its type (PDF header+end, XLSX/DOCX parts, text)
  pages       - every buyer PDF has pages; three content units, or two tabs for workbook-only packs
  how_to      - README has How to use (3+ steps) and the Start here guide (buyer_complaints.how_to)
  year_fresh  - no buyer-visible year older than the edition year (year_fresh.issues, P1-E)
  size_cap    - product.zip at most SIZE_CAP_MB, each PDF at most the planner's 20 MB cap
  visual_qa   - the existing deep QA found no visual problem (sell_ready deep_qa: no hard fail, no
                 text-outside-margin / blank page flag); a saved visual_qa report with flags also fails it
BAR = 6: allowed() is the autolist gate. gumroad_autolist.choices (not a Q1 file) skips every pack under the bar:
docs/Q1-HANDOFF-autolist-buyer-ready.patch. sell_ready is left as it was, so sell cards, bundles and samples keep
their own checks; the score only stops a pack from being LISTED.
"""
import json
import re
import zipfile
from pathlib import Path

PARTS = ("files_open", "pages", "how_to", "year_fresh", "size_cap", "visual_qa")
BAR = 6
MIN_PAGES = 3
SIZE_CAP_MB = 20
PDF_CAP_BYTES = 20 * 1024 * 1024
LABELS = {"files_open": "files open", "pages": "pages count", "how_to": "how-to page", "year_fresh": "year fresh",
          "size_cap": "size cap", "visual_qa": "visual QA"}
FIX_TE = {"files_open": "Pack lo oka file open kaavadam ledu: Pack malli build cheyandi.",
          "pages": f"Pack lo kanisam {MIN_PAGES} pages/tabs undali.",
          "how_to": "README lo 'How to use' 3 steps + Start here guide pettandi.",
          "year_fresh": "Paata year undi: /fresh tho Pack rebuild cheyandi.",
          "size_cap": f"Pack {SIZE_CAP_MB} MB kanna peddadi: images chinnavi cheyandi.",
          "visual_qa": "Visual QA lo problem undi: page layout sari cheyandi."}
_PAGE = re.compile(rb"/Type\s*/Page(?![s\w])")
_VISUAL_KINDS = ("safe margin", "has no text and no images")   # deep QA detail words: margin, blank page


def _buyer_files(folder):
    """{name: bytes} of the buyer files: product.zip members when the zip exists, else the folder's own files."""
    folder = Path(folder)
    zpath = folder / "product.zip"
    if zpath.is_file():
        with zipfile.ZipFile(zpath) as archive:
            if archive.testzip() is not None:
                raise zipfile.BadZipFile("damaged member")
            return {Path(n).name: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
    return {p.name: p.read_bytes() for p in folder.iterdir()
            if p.is_file() and p.suffix.lower() in (".pdf", ".xlsx", ".docx", ".csv", ".md", ".txt")}


def _opens(name, data):
    low = name.lower()
    if low.endswith(".pdf"):
        return data.startswith(b"%PDF") and b"%%EOF" in data[-2048:]
    if low.endswith((".xlsx", ".docx")):
        import io
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as part:
                need = "xl/workbook.xml" if low.endswith(".xlsx") else "word/document.xml"
                return need in part.namelist() and part.testzip() is None
        except zipfile.BadZipFile:
            return False
    if low.endswith((".md", ".txt", ".csv")):
        try:
            data.decode("utf-8")
            return True
        except UnicodeDecodeError:
            return False
    return True


def _count(name, data):
    low = name.lower()
    if low.endswith(".pdf"):
        return len(_PAGE.findall(data))
    if low.endswith('.docx'):
        import io
        import xml.etree.ElementTree as ET
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as part:
                document = ET.fromstring(part.read('word/document.xml'))
            ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            # Editable DOCX pages are not fixed until rendered; count a nonempty document
            # as one content unit, never invent a rendered page count.
            return int(any((t.text or '').strip() for t in document.findall('.//w:t', ns)))
        except (KeyError, zipfile.BadZipFile, ET.ParseError):
            return 0
    if low.endswith(".xlsx"):
        import io
        with zipfile.ZipFile(io.BytesIO(data)) as part:
            return sum(1 for n in part.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    if low.endswith(".csv") or (low.endswith(".md") and not low.startswith(("readme", "license"))):
        return 1
    return 0


def _visual(folder, sell_report=None, sample=False):
    folder = Path(folder)
    for name in ("visual_qa.json", "visual-qa.json"):
        path = folder / name
        if path.is_file():
            try:
                if json.loads(path.read_text(encoding="utf-8")).get("flags"):
                    return False
            except (OSError, ValueError, AttributeError):
                return False
    deep = (sell_report or {}).get("checks", {}).get("deep_qa")
    if deep is None:
        import sell_ready
        deep = sell_ready.inspect_deep_qa(folder)
    if deep.get("hard_fail"):
        # Preview copies preserve original page numbers and one paper size. Those
        # full-pack packaging expectations are not visual faults in a sample.
        expected = ('Contents link points to a missing page',
                    'Page number is missing or has the wrong position/total',
                    'Planner/printable PDF must have both A4 and US Letter sizes; missing:')
        issues = deep.get('issues') or []
        if not sample or not issues or not all(any(message in str(i) for message in expected) for i in issues):
            return False
        try:
            import free_sample
            free_sample.validate(folder)
        except Exception:
            return False
    return not any(any(k in str(issue) for k in _VISUAL_KINDS) for issue in deep.get("issues", []))


def score(folder, now=None, kind="", sell_report=None, sample=False):
    """{'parts': {part: bool}, 'score': n, 'bar': BAR, 'passed': bool, 'fixes': [Tenglish]} for one pack folder."""
    folder = Path(folder)
    parts = dict.fromkeys(PARTS, False)
    try:
        files = _buyer_files(folder)
    except (OSError, zipfile.BadZipFile):
        files = {}
    buyer = {n: d for n, d in files.items() if not n.lower().startswith(("readme", "license"))}
    parts["files_open"] = bool(buyer) and all(_opens(n, d) for n, d in files.items())
    pdfs_ok = all(_count(n, d) > 0 for n, d in buyer.items() if n.lower().endswith(".pdf"))
    try:
        total = sum(_count(n, d) for n, d in buyer.items())
    except zipfile.BadZipFile:
        total = 0
    # A usable workbook with Instructions + its working tab is not a three-page
    # printable. DOCX templates count as content units alongside their tracker.
    workbook_only = any(n.lower().endswith('.xlsx') for n in buyer) and not any(
        n.lower().endswith(('.pdf', '.docx', '.md', '.csv')) for n in buyer)
    minimum = 2 if workbook_only else MIN_PAGES
    parts["pages"] = pdfs_ok and total >= minimum
    import buyer_complaints
    parts["how_to"] = buyer_complaints.check(folder, kind)["checks"]["how_to"]
    try:
        import year_fresh
        parts["year_fresh"] = not year_fresh.issues(folder, now=now, kind=kind)
    except Exception:
        parts["year_fresh"] = False
    zpath = folder / "product.zip"
    zip_ok = (not zpath.is_file()) or zpath.stat().st_size <= SIZE_CAP_MB * 1024 * 1024
    parts["size_cap"] = zip_ok and all(len(d) <= PDF_CAP_BYTES for n, d in buyer.items() if n.lower().endswith(".pdf"))
    parts["visual_qa"] = _visual(folder, sell_report, sample=sample)
    n = sum(parts.values())
    return {"parts": parts, "score": n, "bar": BAR, "passed": n >= BAR,
            "fixes": [FIX_TE[p] for p in PARTS if not parts[p]]}


def allowed(folder, now=None, kind="", sample=False):
    """The autolist gate: True only for a pack at or over the bar. Any error in the check = not allowed."""
    try:
        return bool(score(folder, now=now, kind=kind, sample=sample)["passed"])
    except Exception:
        return False


def line(result, aid=None):
    """One line for the lead."""
    head = (f"#{aid} " if aid is not None else "") + f"buyer-ready {result['score']}/{len(PARTS)}"
    missing = [LABELS[p] for p in PARTS if not result["parts"][p]]
    if not missing:
        return head
    return head + f" (bar {result['bar']}): " + ", ".join(missing)


def lines(products_dir=None, now=None):
    """One line per ready pack (the lead's /ready-style overview)."""
    import sell_ready
    out = []
    for aid, _title, path in sell_ready.find_all_ready_packs(products_dir):
        out.append(line(score(path, now=now), aid))
    return out
