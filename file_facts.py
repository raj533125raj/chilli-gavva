"""CTC-1: one "file facts" reader — what the buyer really downloads — and listing sections built only from it.

read(pack)        facts from <pack>/product.zip (or a .zip path): every buyer file, its format, xlsx sheet names,
                  docx / pdf page counts, PDF paper size, the README / LICENSE, plus the pack's own product name
                  and buyer line (title_truth). Nothing is guessed: an unknown count stays None.
sections(facts)   the description sections (What you get / Who it is for / How it works / Formats / FAQ), each
                  line built from those facts only.
description(...)  the sections joined as plain text, opening with a sentence that names THIS pack's own files
                  (so two packs never open with the same sentence).
"""
import copy
import functools
import hashlib
import re
import zipfile
from pathlib import Path

DELIVERY_ZIP = "product.zip"


def workbook_guides(names):
    """The PDF guides that explain a workbook of the same pack: "<name>-guide-A4.pdf" beside "<name>.xlsx" (T1-B-6).
    An install guide or an import guide of another product is that product's own PDF and is not in this list."""
    names = [str(n) for n in names]
    return [n for n in names if (m := re.fullmatch(r"(.+)-guide-(?:A4|Letter)\.pdf", n)) and m[1] + ".xlsx" in names]


FORMAT_NAMES = {
    "xlsx": "Excel workbook (.xlsx)", "xls": "Excel workbook (.xls)", "csv": "CSV file", "docx": "Word document (.docx)",
    "pdf": "PDF", "png": "PNG image", "jpg": "JPG image", "jpeg": "JPG image", "md": "Markdown text",
    "txt": "plain text", "html": "HTML page", "ics": "calendar file (.ics)", "zip": "ZIP archive", "pptx": "slides (.pptx)",
}
COMPAT = {
    "xlsx": "Excel workbook: opens in Microsoft Excel or LibreOffice; you can import a copy into Google Sheets "
            "(check the formulas after import).",
    "csv": "CSV: import into any spreadsheet app.",
    "docx": "Word document: opens in Microsoft Word or LibreOffice; you can upload a copy to Google Docs.",
    "pdf": "PDF: open in any PDF reader, or print it.",
    "png": "PNG: open with any image viewer.",
    "jpg": "JPG: open with any image viewer.",
    "md": "Markdown: open in any text editor.",
    "html": "HTML: open locally in a web browser.",
    "ics": "ICS: import into a calendar app.",
    "pptx": "Slides: open in PowerPoint, Keynote or LibreOffice.",
}
_HELPER = re.compile(r"(?i)^(?:readme|license|licence|how[-_ ]?to[-_ ]?import|instructions)\b")
_PAPER = {"A4": (595.28, 841.89), "Letter": (612.0, 792.0), "A5": (419.53, 595.28), "Half Letter": (396.0, 612.0)}


def _sheet_names(data):
    with zipfile.ZipFile(_bytes_io(data)) as book:
        xml = book.read("xl/workbook.xml").decode("utf-8", "ignore")
    import html
    return [html.unescape(n) for n in re.findall(r'<sheet\b[^>]*\bname="([^"]+)"', xml)]


def _bytes_io(data):
    import io
    return io.BytesIO(data)


def _docx_pages(data):
    """Page count the editor saved in docProps/app.xml; None when the file does not say."""
    try:
        with zipfile.ZipFile(_bytes_io(data)) as doc:
            app = doc.read("docProps/app.xml").decode("utf-8", "ignore")
    except (KeyError, zipfile.BadZipFile):
        return None
    match = re.search(r"<Pages>(\d+)</Pages>", app)
    return int(match.group(1)) if match else None


def _docx_headings(data, limit=8):
    try:
        with zipfile.ZipFile(_bytes_io(data)) as doc:
            body = doc.read("word/document.xml").decode("utf-8", "ignore")
    except (KeyError, zipfile.BadZipFile):
        return []
    out = []
    for para in re.findall(r"<w:p\b.*?</w:p>", body, re.S):
        if re.search(r'<w:pStyle w:val="(?:Heading\d|Title)"', para):
            text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", para)).strip()
            if text:
                out.append(text)
        if len(out) >= limit:
            break
    return out


def _pdf_facts(data):
    pages = len(re.findall(rb"/Type\s*/Page\b", data))
    sizes = set()
    for w, h in re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", data):
        dims = sorted((float(w), float(h)))
        for label, ref in _PAPER.items():
            if all(abs(a - b) < 2 for a, b in zip(dims, sorted(ref))):
                sizes.add(label)
    return pages or None, sorted(sizes)


def _base_stem(name):
    """File stem without a trailing paper size: habit-tracker-A4.pdf and habit-tracker-Letter.pdf are one thing."""
    stem = Path(name).stem
    # S1-C-1: the Letter-size sheet, the CSV copy of the tabs and a Monday-start file are the same thing in another
    # form, never one more product ("Family Budget, Letter and CSV Tabs"). A cover letter stays a cover letter.
    if Path(name).suffix.lower() in (".pdf", ".xlsx", ".zip"):
        stem = re.sub(r"(?i)(?<!cover)[-_ ](?:a4|a5|half[-_ ]?letter|us[-_ ]?letter|letter|csv[-_ ]tabs)$", "", stem)
        stem = re.sub(r"(?i)[-_ ](?:monday|sunday)[-_ ]start$", "", stem)
        stem = re.sub(r"(?i)[-_ ](?:ink[-_ ]saving|workspace[-_ ]import)$", "", stem)   # deep_planner's plain copy; deep_notion
    return stem


def companion(name, names):
    """T1-B-6: a file that explains or repeats the product and is not the product itself: the PDF guide and the CSV copies
    of a workbook, the help guide and the layouts ZIP of a resume kit, the import guide of a workspace, a cover page."""
    name, names = str(name).lower(), {str(n).lower() for n in names}
    for end, mains in ((r"-csv-tabs\.zip|-letter\.xlsx", (".xlsx",)), (r"-guide-(?:a4|letter)\.pdf", (".xlsx", "-resume.docx")),
                       (r"-layouts\.zip", ("-resume.docx",)), (r"-import-guide-(?:a4|letter)\.pdf", ("-workspace-import.zip",)),
                       (r"-cover-(?:a4|letter)\.pdf", ("-a4.pdf",))):
        match = re.fullmatch(f"(.+?)(?:{end})", name)
        if match and any(match[1] + main in names for main in mains):
            return True
    return "install-guide" in name and any(n.endswith(".html") for n in names)      # the signatures are the product


def _main_files(facts):
    names = facts.get("buyer_files", [])
    return [n for n in names if not companion(n, names)]


def _main_tabs(facts):
    """Tab names of the product's own workbooks, without the same workbook in the other paper size."""
    sheets, names = facts.get("sheets") or {}, facts.get("buyer_files") or list(facts.get("sheets") or {})
    return [tab for name, tabs in sheets.items() if not companion(name, names) for tab in tabs]


def _topic_words(name):
    import title_safety   # lead ADD-ON: a condition word in a file name is never a topic word
    stem = re.sub(r"[-_.]+", " ", _base_stem(name)).lower()
    stem = title_safety.CONDITION_RX.sub(" ", stem)
    return re.sub(r"\b(?:v\d+|final|copy)\b", " ", stem).split()


def _a(word):
    """"an" or "a" by the sound: "a used car log", "a unit list", "an hourly log", "an 8-week plan"."""
    word = str(word).lower()
    if re.match(r"hour|honest|honou?r|heir|8|11(?!\d)|18(?!\d)", word):
        return "an"
    if re.match(r"us(?:e|age|er|ual)|uni(?![nm])|euro|one\b|once\b|u[ks]\b", word):
        return "a"
    return "an" if word[:1] in "aeiou" else "a"


_ZIPS = {}
_ZIPS_MAX = 64


def read(pack):
    """Facts about the buyer download. pack = a pack folder holding product.zip, or the .zip itself."""
    pack = Path(pack)
    zpath = pack if pack.suffix.lower() == ".zip" else pack / DELIVERY_ZIP
    if zpath.is_symlink() or not zpath.is_file():
        raise ValueError("product.zip ledu")
    # One robot run asks for the facts of the same ZIP many times. The answer is kept by the bytes themselves, so a
    # changed ZIP is always read again; a damaged one is never kept.
    key = (zpath.name, hashlib.blake2b(zpath.read_bytes(), digest_size=20).digest())
    if key not in _ZIPS:
        found = _zip_facts(zpath)
        if len(_ZIPS) >= _ZIPS_MAX:
            _ZIPS.pop(next(iter(_ZIPS)))
        _ZIPS[key] = found
    return _pack_facts(pack, copy.deepcopy(_ZIPS[key]))


def _zip_facts(zpath):
    """The part that depends on the ZIP alone."""
    facts = {"delivery": zpath.name, "files": [], "buyer_files": [], "formats": [], "sheets": {}, "sheet_count": 0,
             "pages": {}, "pdf_sizes": [], "paper": {}, "headings": {}, "nested": {}, "has_readme": False, "has_license": False,
             "license_personal": False, "topic": "", "product_name": "", "buyer": ""}
    folders = set()
    with zipfile.ZipFile(zpath) as archive:
        if archive.testzip() is not None:
            raise ValueError("product.zip damaged")
        for info in archive.infolist():
            name = info.filename
            base = Path(name).name
            if info.is_dir() or not base or base.startswith(".") or "__MACOSX" in name:
                continue
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("unsafe path in product.zip")
            ext = Path(base).suffix.lower().lstrip(".")
            facts["files"].append(base)
            facts["zip_kb"] = max(1, round(zpath.stat().st_size / 1024))
            if len(Path(name).parts) > 1:   # W6-D-1: a pack folder inside the ZIP (bundle claims check this)
                folders.add(Path(name).parts[0])
            low = base.lower()
            if low.startswith("readme"):
                facts["has_readme"] = True
            if low.startswith(("license", "licence")):
                facts["has_license"] = True
                text = archive.read(info).decode("utf-8", "ignore")
                facts["license_personal"] = bool(re.search(r"(?i)personal[- ]use", text))
            if _HELPER.match(base) and ext in ("md", "txt"):
                continue
            facts["buyer_files"].append(base)
            if ext and ext not in facts["formats"]:
                facts["formats"].append(ext)
            data = archive.read(info) if ext in ("xlsx", "docx", "pdf", "zip") else b""
            try:
                if ext == "xlsx":
                    facts["sheets"][base] = _sheet_names(data)
                    facts["depth"] = max(facts.get("depth") or {}, _depth(data), key=lambda d: d.get("rows", 0))
                elif ext == "docx":
                    facts["pages"][base] = _docx_pages(data)
                    facts["headings"][base] = _docx_headings(data)
                elif ext == "pdf":
                    count, sizes = _pdf_facts(data)
                    facts["pages"][base] = count
                    facts["paper"][base] = sizes
                    facts["pdf_sizes"] = sorted(set(facts["pdf_sizes"]) | set(sizes))
                elif ext == "zip":
                    with zipfile.ZipFile(_bytes_io(data)) as inner:
                        facts["nested"][base] = sorted(Path(n).name for n in inner.namelist() if not n.endswith("/"))
            except (KeyError, zipfile.BadZipFile, ValueError):
                pass
    # What the product IS: a workbook with a PDF guide and CSV copies stays a spreadsheet ("printable" is not its word).
    facts["extra_formats"] = sorted({Path(n).suffix.lower().lstrip(".") for n in facts["buyer_files"]
                                     if companion(n, facts["buyer_files"])} - {Path(n).suffix.lower().lstrip(".") for n in _main_files(facts)})
    # Every real format stays a fact; the product's own formats come first, so the title is named after them.
    facts["extra_formats"] = sorted(set(facts["extra_formats"]) | {
        "csv" for n, inner in facts["nested"].items() if companion(n, facts["buyer_files"]) and "csv" not in facts["formats"]
        and any(i.lower().endswith(".csv") for i in inner)})
    facts["formats"] = sorted(set(facts["formats"]) - set(facts["extra_formats"])) + facts["extra_formats"]
    if any(n.lower().endswith(("-layouts.zip", "-workspace-import.zip")) for n in facts["buyer_files"]):
        facts["measured"] = _measured(zpath)
    facts["folders"] = sorted(folders)
    facts["sheet_count"] = len(_main_tabs(facts))      # the Letter-size workbook has the same tabs; they count once
    words = []
    for name in _main_files(facts):
        words += [w for w in _topic_words(name) if w not in words]
    facts["topic"] = " ".join(words)
    return facts


def _pack_facts(pack, facts):
    """The part that depends on the files beside the ZIP: read every time."""
    if pack.is_dir():
        try:
            import title_truth
            import title_safety
            facts["product_name"] = title_safety.neutral_condition(title_truth.product_name(pack))
            facts["buyer"] = title_safety.neutral_condition(
                buyer_words(facts["product_name"], title_truth.buyer_line(pack)) or title_truth.buyer_for(pack))
        except (OSError, ValueError, ImportError):
            pass
        import live_doc_packs
        written = live_doc_packs.written(pack, facts) or __import__("planner_2027_shop").written(facts)
        if written:
            facts["written"] = written
    return facts


_COUNTED = {}


def _measured(path):
    """doc_depth's numbers of one ZIP; the same file is counted once per run (a page set takes a moment to read)."""
    import doc_depth
    stat = Path(path).stat()
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if key not in _COUNTED:
        try:
            _COUNTED[key] = doc_depth.measure(path)
        except (OSError, KeyError, ValueError, IndexError, zipfile.BadZipFile):
            _COUNTED[key] = {}
    return dict(_COUNTED[key])


def _depth(data):
    """T1-J-1: {'rows': ready rows of the shortest log tab, 'charts': charts on the Dashboard, 'example': bool}."""
    import posixpath
    with zipfile.ZipFile(_bytes_io(data)) as book:
        names = set(book.namelist())
        targets = {m[1]: posixpath.normpath(m[2].lstrip("/") if m[2].startswith("/") else "xl/" + m[2])
                   for tag in re.findall(r"<Relationship\b[^>]*>", book.read("xl/_rels/workbook.xml.rels").decode("utf-8", "ignore"))
                   for m in [{1: (re.search(r'\bId="([^"]+)"', tag) or [0, ""])[1], 2: (re.search(r'\bTarget="([^"]+)"', tag) or [0, ""])[1]}]}
        rows, charts, example = [], 0, False
        for tag in re.findall(r"<(?:\w+:)?sheet\s[^>]*>", book.read("xl/workbook.xml").decode("utf-8", "ignore")):
            title = re.search(r'\bname="([^"]*)"', tag)
            target = targets.get((re.search(r'\br?\w*:?id="([^"]+)"', tag) or [0, ""])[1], "")
            if not title or target not in names:
                continue
            low = title[1].lower()
            example = example or low == "example"
            if low in GENERIC_TABS and low != "dashboard":
                continue
            if low == "dashboard":
                rels = posixpath.join(posixpath.dirname(target), "_rels", posixpath.basename(target) + ".rels")
                drawing = re.search(r"drawings/(drawing\d+\.xml)", book.read(rels).decode("utf-8", "ignore")) if rels in names else None
                rel = f"xl/drawings/_rels/{drawing[1]}.rels" if drawing else ""
                charts = book.read(rel).count(b"charts/chart") if rel in names else 0
                continue
            count = len(re.findall(rb"<(?:\w+:)?row\b", book.read(target))) - 1
            if count >= 100:
                rows.append(count)
    return {"rows": min(rows, default=0), "charts": charts, "example": example}


def depth_words(facts, more=""):
    """"300 ready rows in every log, a dashboard with 2 charts and a filled example"; '' for a simple workbook."""
    depth = facts.get("depth") or {}
    kit = facts.get("measured") or {}            # a resume kit: counted in its own Word files and guide (doc_depth)
    layouts = min(kit.get("resume_layouts", 0), kit.get("resume_examples", 0))
    if layouts > 1:
        parts = [f"{layouts} resume layouts, each with a filled example"]
        parts += [f"{kit['letters']} complete cover letters"] if kit.get("letters", 0) > 1 else []
        parts += [more] if more else []
        parts += [f"a {kit['help_pages']}-page help guide"] if kit.get("help_pages") else []
        return _join(parts)
    parts = [f"{depth['rows'] // 10 * 10} ready rows in every log"] if depth.get("rows") else []
    parts += [f"a dashboard with {depth['charts']} chart{'s' * (depth['charts'] != 1)}"] if depth.get("charts") else []
    parts += ["a filled example"] if depth.get("example") else []
    return _join(parts)


def buyer_words(product_name, buyer_line=""):
    """The pack's own buyer words: "... for Pet Owners" or a group in front of the product name, else a short **Buyer:** line."""
    match = re.search(r"\bfor\s+([A-Za-z][A-Za-z '&-]{2,40})$", str(product_name or "").strip())
    if match and len(match.group(1).split()) <= 4:
        return match.group(1).strip()
    import listing_truth
    front = listing_truth.front_group(product_name)[0]      # "Used Car Buyers Vehicle Binder Planner"
    if front:
        return front
    line = re.split(r"[.;(]", str(buyer_line or ""))[0].strip()
    return line if line and len(line.split()) <= 4 else ""


def delivered(product):
    """CTI-1: what the buyer REALLY downloads, from the store's own file list (official API product['files']):
    {'mode': 'zip', 'names': ['product.zip']} | {'mode': 'files', 'names': [...]} | None when unknown."""
    names = [str(f.get("name") or "") for f in (product or {}).get("files") or [] if isinstance(f, dict)]
    names = [n for n in names if n]
    if not names:
        return None
    if len(names) == 1 and names[0].lower().endswith(".zip"):
        return {"mode": "zip", "names": names}
    return {"mode": "files", "names": names}


def delivery_problems(text, delivery):
    """Download wording that does not match what the buyer gets ([] = it matches)."""
    if not delivery:
        return []
    low = str(text or "").lower()
    out = []
    said = re.sub(r"\b(?:nothing|no need|not need|don't need|do not need)\s+to\s+unzip\b", "", low)
    if delivery["mode"] == "files" and re.search(r"\bunzip\b|\bproduct\.zip\b|\bextract the archive\b", said):
        out.append("download text says zip, buyer gets separate files")
    if delivery["mode"] == "zip":
        name = delivery["names"][0].lower()
        for other in re.findall(r"\b([\w-]+\.zip)\b", low):
            if other != name:
                out.append(f"download text names {other}, buyer gets {delivery['names'][0]}")
                break
    if re.search(r"\bsheets link\b|\blink provided after purchase\b", low):
        out.append("download text promises a link, buyer gets files")
    return out


def evidence_text(facts):
    """Every real word the files offer: file names, sheet names, docx headings, product name."""
    parts = list(facts.get("files", [])) + [facts.get("topic", ""), facts.get("product_name", "")]
    sheets = facts.get("sheets") or {}
    for names in (sheets.values() if isinstance(sheets, dict) else [sheets]):
        parts += list(names)
    for heads in (facts.get("headings") or {}).values():
        parts += heads
    for names in (facts.get("nested") or {}).values():
        parts += names
    return re.sub(r"[-_.]+", " ", " ".join(str(p) for p in parts if p)).lower()


def _join(items):
    items = [str(i) for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def file_line(name, facts):
    ext = Path(name).suffix.lower().lstrip(".")
    kind = FORMAT_NAMES.get(ext, ext.upper() + " file")
    sheets = facts.get("sheets", {}).get(name)
    if sheets:
        return f"{name}: {kind} with {len(sheets)} tab{'s' if len(sheets) != 1 else ''} ({_join(sheets)})"
    pages = facts.get("pages", {}).get(name)
    if pages:
        paper = facts.get("paper", {}).get(name, facts.get("pdf_sizes")) if ext == "pdf" else ()   # this file's own size
        size = f", {_join(paper)}" if paper else ""
        return f"{name}: {kind}, {pages} page{'s' if pages != 1 else ''}{size}"
    nested = facts.get("nested", {}).get(name)
    if nested:
        return f"{name}: {kind} with {len(nested)} files inside"
    return f"{name}: {kind}"


_BRAND_WORD = re.compile(r"(?i)\b(?:notion|canva|good ?notes|excel|google sheets|google|cricut|procreate|etsy|gumroad|"
                         r"instagram|pinterest|linkedin|tiktok|youtube)\b")
_FORMAT_END = re.compile(r"(?i)[\s,]+(?:printable|pdf|spreadsheet|template|google sheets|excel)s?$")
_FORMAT_START = re.compile(r"(?i)^(?:(?:google\s+)?sheets|excel|spreadsheet|printable|digital|editable)\s+")


def own_words(facts, stems):
    """Lead push139: the pack's own name in plain words when its files are named after it. File
    "subscription-cost-monitor-for-busy" (cut short) of "Subscription Cost Monitor for Busy Parents" is a "subscription cost
    monitor", "couples_budget" of "Couples Shared Budget Spreadsheet" is a "couples shared budget". "" when a single file
    says a word that the name does not have: then only the files themselves name the product."""
    name = re.split(r"\s+[–—-]\s+|[:(|]", facts.get("product_name") or "", maxsplit=1)[0].strip()
    said, mine = (re.findall(r"[a-z0-9]+", text.lower()) for text in (name, " ".join(stems)))
    name = " ".join(_BRAND_WORD.sub(" ", name).split())      # "Notion Job Board" is a job board; the app has its own line
    cut = "-".join(mine)
    short = [w for w in mine if w not in ("biz", "sheet", "sheets", "printable", "pack")]      # "biz_sheets.xlsx"
    tabs = " ".join(n for names in (facts.get("sheets") or {}).values() for n in names).lower()
    if len(stems) > 1:                          # many parts of one product: planner, planner dark, planner portrait
        fits = any(w in said for w in mine if len(w) > 3)
    elif short:                                 # the name cut short, the name and its sub-title, or only words of the name
        fits = (len(cut) >= 12 and ("-".join(said) + "-").startswith(cut + "-")
                or len(said) > 1 and (cut + "-").startswith("-".join(said) + "-") or set(short) <= set(said)
                or other_reader(mine, said))
    else:
        fits = any(w.rstrip("s") in tabs for w in said if len(w) > 4)
    if not fits:
        return ""
    buyer = str(facts.get("buyer") or "").strip()
    tries = (lambda t: re.split(r"(?i)\s+for\s+", t, maxsplit=1)[0], lambda t: _FORMAT_END.sub("", t),
             lambda t: _FORMAT_END.sub("", t), lambda t: _FORMAT_START.sub("", t),
             lambda t: re.sub(r"(?i)^" + re.escape(buyer) + r"\s+", "", t) if buyer else t)
    for shorter in tries:                       # who it is for and the format have their own places in every sentence
        if len(shorter(name).split()) >= 2:
            name = shorter(name)
    return _lower_words(name)


def other_reader(mine, said):
    """Lead 1 January 2027, live pack 312: the file is still called "2027-planner-for-project-managers-remote", the product is the
    "2027 Busy Adults Daily and Weekly Planner". What stands before "for" is in the name, the reader behind it is not."""
    if "for" not in mine:
        return False
    at = mine.index("for")
    thing, reader = mine[:at], [w for w in mine[at + 1:] if len(w) > 3]
    return len(thing) > 1 and set(thing) <= set(said) and bool(reader) and not set(reader) & set(said)


def old_reader(facts):
    """The words behind "for" in the file name when the product's own name says something else ("project managers remote"), or ""."""
    name = re.split(r"\s+[–—-]\s+|[:(|]", facts.get("product_name") or "", maxsplit=1)[0]
    stems = list(dict.fromkeys(" ".join(_topic_words(n)) for n in _main_files(facts)
                               if Path(n).suffix.lower() in (".xlsx", ".pdf", ".docx", ".csv", ".zip")))
    if len(stems) != 1 or (facts.get("written") or {}).get("thing"):
        return ""
    mine = re.findall(r"[a-z0-9]+", stems[0].lower())
    return " ".join(mine[mine.index("for") + 1:]) if other_reader(mine, re.findall(r"[a-z0-9]+", name.lower())) else ""


def spoken_name(facts):
    """thing_name for a sentence: without the reader, when the next line names him ("2027 daily and weekly planner" ... "for adults")."""
    name, buyer = thing_name(facts), str(facts.get("buyer") or "").strip()
    if not buyer or not old_reader(facts):
        return name
    inner = re.sub(rf"(?i)\b(?:busy\s+)?{re.escape(buyer)}\s+", "", name)
    return inner if len(inner.split()) >= 2 else name


def thing_name(facts):
    """Plain words for what the pack is, from its own file names ("subscription cost monitor")."""
    written = facts.get("written") or {}        # the seven live document packs: a person wrote it (live_doc_packs)
    if written.get("thing"):
        return written["thing"]
    main = [n for n in _main_files(facts) if Path(n).suffix.lower() in (".xlsx", ".pdf", ".docx", ".csv", ".zip")]
    main = main or [n for n in _main_files(facts) if Path(n).suffix.lower() == ".html"]
    if not main:
        return facts.get("topic", "") or "files"
    stems = list(dict.fromkeys(" ".join(_topic_words(n)) for n in main))
    if len(stems) == 1:
        return own_words(facts, stems) or " ".join(_BRAND_WORD.sub(" ", stems[0]).split()) or stems[0]
    # A kit: common prefix of the file names + each part ("resume", "cover letter", "job tracker").
    first = stems[0].split()
    prefix = []
    for i, word in enumerate(first):
        if all(len(s.split()) > i and s.split()[i] == word for s in stems):
            prefix.append(word)
        else:
            break
    parts = list(dict.fromkeys(" ".join(s.split()[len(prefix):]) or s for s in stems))
    order = ("resume", "cover letter", "job tracker")
    if set(parts) == set(order):                # the way a person says it, not the order in the ZIP
        return _join(order)
    return (not {"resume", "cover letter"} & set(parts) and own_words(facts, stems)) or _join(parts) or stems[0]


def core_evidence(facts):
    """What the files ARE, without a shared file-name prefix ("social-media-optimizer-resume.docx" -> "resume"):
    the parts after the prefix, sheet names and nested file names."""
    words = [thing_name(facts)]
    sheets = facts.get("sheets") or {}
    for names in (sheets.values() if isinstance(sheets, dict) else [sheets]):
        words += list(names)
    for names in (facts.get("nested") or {}).values():
        words += names
    return re.sub(r"[-_.]+", " ", " ".join(words)).lower()


_QUALIFIER_DROP = {"for", "and", "with", "the", "a", "an", "pack", "kit", "bundle", "toolkit", "template", "templates",
                   "set", "pro", "plus", "ultimate", "complete", "optimizer", "printable", "digital", "editable",
                   "simple", "best", "new", "sheets", "sheet", "google", "excel", "notion", "pdf", "spreadsheet"}


def qualifier(facts):
    """Style words from the pack's own product name that tell two same-layout kits apart ("Remote",
    "Skill Showcase Visual"). Topic words the files do not support ("Social Media") are never used."""
    import title_truth
    name = re.split(r"\s+(?:for|–|—|-)\s+|[,:(|]", facts.get("product_name") or "", maxsplit=1)[0]
    have = set(re.findall(r"[a-z]+", (thing_name(facts) + " " + str(facts.get("buyer") or "")).lower()))   # who it is for: no style
    core = core_evidence(facts)
    bad = set()
    for kind, rx in title_truth.PRODUCT_TYPES.items():
        if re.search(rx, name.lower()) and not re.search(rx, core):
            bad.update(re.findall(r"[a-z]+", kind))
            bad.update(re.findall(r"[a-z]+", " ".join(re.findall(rx, name.lower()))))
    import title_safety   # a product noun ("Tracker", "Kit") is never a style word
    nouns = re.compile(r"^(?:" + title_safety.PRODUCT_NOUNS + r")$", re.I)
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", name)
             if w.lower() not in _QUALIFIER_DROP and w.lower() not in bad and not nouns.match(w)]
    if not [w for w in words if w.lower() not in have]:
        return ""
    return " ".join(w[:1].upper() + w[1:] for w in words[:4])


def is_app(facts):
    """One of our offline apps (builder_offline_app): the HTML file is the product, the PDF only explains it."""
    return "html" in facts.get("formats", []) and "pdf" in (facts.get("extra_formats") or ()) and any(
        "offline-app" in str(n) and str(n).endswith(".html") for n in facts.get("buyer_files", []))


def opening(facts):
    """A first sentence only THIS pack can have: it names its own files and tabs."""
    if (facts.get("written") or {}).get("opening"):
        return facts["written"]["opening"]
    name = spoken_name(facts)
    if is_app(facts):
        pages = max([p for p in facts.get("pages", {}).values() if p] or [0])
        sizes = f", in {_join(facts['pdf_sizes'])} size" if facts.get("pdf_sizes") else ""
        return (f"{_a(name).capitalize()} {name}: one HTML file that opens in your web browser"
                + (f", with an install guide as PDF ({pages} pages{sizes})." if pages else "."))
    main = [n for n in _main_files(facts) if Path(n).suffix.lower() not in (".md", ".txt")]
    distinct = list(dict.fromkeys(_base_stem(n).lower() for n in main))
    sheets = [s for s in _main_tabs(facts) if s.lower() not in ("instructions", "read me")]
    if len(distinct) > 1:
        kinds = {}
        for n in main:
            ext = Path(n).suffix.lower().lstrip(".")
            kinds[ext] = kinds.get(ext, 0) + 1
        label = {"docx": ("Word document", "Word documents"), "xlsx": ("Excel workbook", "Excel workbooks"),
                 "pdf": ("PDF", "PDFs"), "csv": ("CSV file", "CSV files"), "png": ("PNG image", "PNG images")}
        parts = [f"{k} {label.get(e, (e.upper() + ' file', e.upper() + ' files'))[k != 1]}" for e, k in kinds.items()]
        tail = f", with tabs for {_join(sheets[:3])}" if sheets else ""
        style = qualifier(facts)
        depth = depth_words(facts)
        depth = f" It has {depth}." if depth else ""
        if style and (facts.get("measured") or {}).get("resume_layouts", 0) > 1:      # what a job seeker gets, not how many files
            return f"The {style} set: {depth_words(facts, 'a job tracker' if 'job tracker' in name else '')}."
        if style:
            return f"The {style} set: {_a(name)} {name} in {_join(parts)}{tail}.{depth}"
        one = "" if re.search(r"(?i)\b(?:set|pack|kit|bundle)$| with ", name) else " set"
        return f"{_a(name).capitalize()} {name}{one}: {_join(parts)}{tail}.{depth}"
    kit = facts.get("measured") or {}
    if kit.get("workspace_pages"):
        return (f"{_a(name).capitalize()} {name} workspace template with {kit['workspace_pages']} pages and {kit['tables']} linked "
                f"tables, each with example rows, and an import guide as PDF.")
    if sheets:
        # B12-U1: "Budget Spreadsheet spreadsheet" is a repeated word the store gate rejects.
        noun = "" if name.split() and name.split()[-1].lower() in ("spreadsheet", "spreadsheets", "workbook") else " spreadsheet"
        depth = depth_words(facts)
        own = [s for s in sheets if s.lower() not in GENERIC_TABS] if depth else sheets
        return (f"{_a(name).capitalize()} {name}{noun} with {facts['sheet_count']} tabs, "
                f"including {_join((own or sheets)[:3])}." + (f" It has {depth}." if depth else ""))
    pages = [p for p in facts.get("pages", {}).values() if p]
    if pages:
        sizes = f", in {_join(facts['pdf_sizes'])} size" if facts.get("pdf_sizes") else ""
        fmt = " PDF" if "pdf" in facts.get("formats", []) and not re.search(r"(?i)\bpdf\b", name) else ""
        thin = [count for n, count in facts.get("pages", {}).items() if "-ink-saving-" in n.lower() and count]
        copies = ("" if not thin else " The ink-saving copy has the same pages without coloured areas." if max(thin) == max(pages) else
                  f" {'A shorter ink-saving copy has' if len(thin) == 1 else 'Shorter ink-saving copies have'} {max(thin)} pages.")
        return f"{_a(name).capitalize()} {name}{fmt} with {max(pages)} pages{sizes}.{copies}"
    formats = _join(FORMAT_NAMES.get(f, f) for f in facts.get("formats", []) if f not in ("md", "txt"))
    return f"{_a(name).capitalize()} {name} ({formats})."


_PROPER = set("indian english spanish french german american british christmas easter halloween thanksgiving diwali ramadan eid "
              "hanukkah january february march april june july august september october november december monday tuesday "
              "wednesday thursday friday saturday sunday".split())


def _lower_words(text):
    """'Small Business Owners' -> 'small business owners' inside a sentence; SaaS, ATS and PDF keep their shape."""
    plain = lambda w: w if sum(c.isupper() for c in w) > 1 or w.lower() in _PROPER and w[:1].isupper() else w.lower()
    return " ".join("-".join(plain(part) for part in w.split("-")) for w in str(text).split())      # "Set-Aside" too


def who_line(facts, buyer=""):
    buyer = buyer or facts.get("buyer") or ""
    thing = _ready(_lower_words(spoken_name(facts)))
    who = (facts.get("written") or {}).get("who")
    if who:
        return f"For {who}."
    return f"For {_lower_words(buyer)} who want {thing}." if buyer else f"For anyone who wants {thing}."


def _ready(thing):
    """"a ready pet budget", but "ready alphabet flashcards"."""
    return ("ready " if re.search(r"[^s]s$", thing.split(" with ")[0]) else "a ready ") + thing


def use_line(facts):
    """How it is used, in one line, only from the formats that are really in the download."""
    formats, steps = facts.get("formats", []), []
    if (facts.get("measured") or {}).get("workspace_pages"):
        return "Follow the import guide to bring the workspace into your own account, then keep the original download as a backup."
    guide = "pdf" in (facts.get("extra_formats") or ())          # the PDF only explains the files; nothing in it to print
    if is_app(facts):
        return "Open the HTML file with a double-click and always use the same file; the install guide shows the first steps."
    if "html" in formats and guide:
        return "Follow the install guide with the file you like, then keep the original download as a backup."
    if guide and not (facts.get("written") or {}):
        steps.append("read the short PDF guide")
    if "docx" in formats:
        steps.append("replace the sample text in the Word documents with your own")
    if "xlsx" in formats:
        steps.append("type your own entries in the workbook")
    elif "csv" in formats:
        steps.append("import the CSV into your spreadsheet")
    if "pdf" in formats and not guide:
        steps.append("open the PDF in your note app or print the pages you need" if re.search(r"(?i)\btablet\b", thing_name(facts))
                     else "print the PDF pages you need")
    if not steps:
        steps.append("open the files listed below")
    line = _join(steps[:2])
    return f"{line[:1].upper()}{line[1:]}, then keep the original download as a backup."


def intro(facts, buyer=""):
    """S1-D-1: the first 3 lines of every product page: what you get, who it helps, how it is used."""
    return [opening(facts), who_line(facts, buyer), use_line(facts)]


def sections(facts, buyer="", job=""):
    """Every section line comes from the facts (buyer / job only when the pack's own words give them)."""
    buyer = buyer or facts.get("buyer") or ""
    what = [file_line(n, facts) for n in facts.get("buyer_files", [])]
    if facts.get("has_readme"):
        what.append("README with the how-to steps")
    if facts.get("has_license"):
        what.append("LICENSE file (personal use)" if facts.get("license_personal") else "LICENSE file")
    thing = spoken_name(facts)
    who = [f"{buyer} who want {_ready(thing)}." if buyer else f"Anyone who wants {_ready(thing)}."]
    if (facts.get("written") or {}).get("who"):
        who = [who_line(facts)]
    if job:
        who.append(f"For {job}.")
    delivery = facts.get("delivered") or {"mode": "zip", "names": [facts.get("delivery", DELIVERY_ZIP)]}
    if delivery["mode"] == "files":
        steps = ["Download the files from your receipt; they are separate files, there is nothing to unzip."]
        got = "as separate files: " + _join(delivery["names"][:8])
    else:
        steps = [f"Download {delivery['names'][0]} from your receipt and unzip it."]
        got = "in one download: " + delivery["names"][0]
    formats = facts.get("formats", [])
    if "xlsx" in formats or "csv" in formats:
        steps.append("Open the spreadsheet, read the Instructions tab if there is one, and replace the sample rows.")
    if "docx" in formats:
        steps.append("Open the Word documents and replace the placeholder text with your own.")
    if "pdf" in facts.get("extra_formats", ()):
        steps.insert(1, "Open the help guide first: it shows the way from the job notice to the finished application."
                     if (facts.get("measured") or {}).get("resume_layouts") else
                     "Open the HTML file with a double-click; the PDF guide shows the first steps." if is_app(facts) else
                     "Follow the PDF guide: it shows how to put the files into your own account."
                     if (facts.get("measured") or {}).get("workspace_pages") or "html" in formats else
                     "Look at the PDF guide: it shows each tab with made-up sample rows.")
    elif "pdf" in formats:
        steps.append("Open the PDF on screen or print the pages you need"
                     + (f" ({_join(facts['pdf_sizes'])})." if facts.get("pdf_sizes") else "."))
    steps.append("Save your own copy and keep the original download as a backup.")
    compat = [COMPAT[f] for f in formats if f in COMPAT]
    faq = [("What exactly do I get?", "The files listed under What you get, " + got + ".")]
    if compat:
        faq.append(("Which apps open the files?", " ".join(compat)))
    if facts.get("has_license"):
        faq.append(("Can I resell or share it?", "No. Personal use only; see the LICENSE file."
                    if facts.get("license_personal") else "See the LICENSE file in the download."))
    import buyer_faq   # CUD-1: Cowork buyer questions, only the answers these files back
    faq += buyer_faq.for_listing(facts)
    import listing_faq   # P2-I-1: the Cowork product-FAQ scope answer for this topic, only when the files back it
    faq += [qa for qa in listing_faq.pick(facts) if qa[0] not in {q for q, _ in faq}]
    return {"opening": opening(facts), "what_you_get": what, "who_for": who, "how_it_works": steps,
            "formats": compat, "faq": faq}


def description(facts, buyer="", job=""):
    parts = sections(facts, buyer, job)
    written = facts.get("written") or {}
    inside = ["WHAT IS INSIDE\n" + "\n".join("- " + line for line in written["points"])] if written.get("points") else []
    if written.get("note"):
        inside.append("GOOD TO KNOW\n" + written["note"])
    blocks = ["\n".join(intro(facts, buyer)), *inside,
              "WHAT YOU GET\n" + "\n".join("- " + line for line in parts["what_you_get"]),
              "WHO IT IS FOR\n" + "\n".join("- " + line for line in parts["who_for"]),
              "HOW IT WORKS\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(parts["how_it_works"], 1))]
    if parts["formats"]:
        blocks.append("FORMATS\n" + "\n".join("- " + line for line in parts["formats"]))
    import claim_check   # the license line comes from the store policy (personal use), plus the file if present
    if claim_check.load_policy().get("personal_use_license"):
        blocks.append("LICENSE\nPersonal use only. Do not resell or share the files."
                      + (" See the LICENSE file in the download." if facts.get("has_license") else ""))
    blocks.append("FAQ\n" + "\n\n".join(f"Q: {q}\nA: {a}" for q, a in parts["faq"]))
    return "\n\n".join(blocks)


GENERIC_TABS = {'instructions', 'dashboard', 'summary', 'notes', 'categories', 'template', 'how-to-use', 'how to use',
                'start here', 'readme', 'example', 'settings', 'lists', 'setup', 'contents'}
FORMAT_TAGS = (('xlsx', 'spreadsheet'), ('pdf', 'printable pdf'), ('docx', 'document template'),
               ('gsheet', 'google sheets template'))


TAG_LONGEST = 19     # Gumroad's own tag picker takes 2-20 letters; a longer one makes it refuse the whole update
_TAG_SMALL = {"and", "of", "the", "a", "with", "for", "in", "to", "from", "small", "busy", "new", "simple", "big"}
_TAG_HOLDERS = {"tracker", "log", "monitor", "kit", "set", "pack", "list", "schedule", "checklist", "organizer", "workbook"}
_TAG_NO_HEADING = re.compile(r"\b(?:you|your|it|its|this|that|the|a|an|before|after|how|what|when|why|who|page|part|step)\b")


def _tag_phrases(thing, form=""):
    """The two or three words a buyer types, cut from the product's own name: "college textbook expense tracker" ->
    "expense spreadsheet", "expense tracker", "college textbook", "textbook tracker"."""
    words = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(thing).lower())
    real = [i for i, w in enumerate(words) if w not in _TAG_SMALL]
    if not real:
        return []
    last = words[real[-1]]
    pieces = [(real[0], real[-1])] + [(real[-n], real[-1]) for n in (3, 2) if len(real) >= n]
    pieces += [(real[0], real[n - 1]) for n in (3, 2) if len(real) >= n]
    out = [" ".join(words[i:j + 1]) for i, j in pieces]          # "work from home" keeps its small word
    if form and form.split()[-1] not in words:
        topic = words[real[-2]] if len(real) > 1 and last in _TAG_HOLDERS else last       # "expense spreadsheet", not "tracker ..."
        out.insert(2, f"printable {last}" if form == "printable pdf" else f"{topic} {form.split()[-1]}")
    out += [f"{words[i]} {last}" for i in real[:-2][::-1]]
    return [t for t in dict.fromkeys(out) if 2 <= len(t) <= TAG_LONGEST and len(set(t.split())) == len(t.split())]


@functools.lru_cache(maxsize=1)
def _recipe_tags():
    """{product name: search words} of our own recipes. A person wrote them for exactly these files ("udhaar khata", "stock register"
    for the kirana workbook): words people type, which no file name can give."""
    try:
        import draft_writer
        import proven_specs_p1
        specs = list(draft_writer.PROVEN) + proven_specs_p1._all_specs(draft_writer)
        return {" ".join(draft_writer.compose(spec, angle).splitlines()[0].split(": ", 1)[1].lower().split()): tuple(spec["tags"])
                for spec in specs for angle in spec["angles"]}
    except (ImportError, AttributeError, KeyError, IndexError):
        return {}


def written_tags(facts):
    own = (facts.get('written') or {}).get('tags')
    return list(own or _recipe_tags().get(" ".join(str(facts.get("product_name") or "").lower().split()), ()))


def honest_tags(facts, existing=(), limit=10):
    """Q2-B-1 / Q2-E-1: up to 10 search tags, every one taken from the real files: the product's own topic (file
    names), the format(s) it really has, the buyer line, and the real tab names (generic tabs like Instructions /
    Dashboard left out). A bundle adds each member's topic and 'bundle'. Brand / money words are dropped by
    listing_audit.clean_tags. Old tags stay first only when they are still backed by the files.
    Lead push139: never longer than the shop allows; a long name gives its short search words instead."""
    import listing_audit
    formats = set(facts.get('formats') or []) - set(facts.get('extra_formats') or [])
    found = written_tags(facts)
    forms = [tag for fmt, tag in FORMAT_TAGS if fmt in formats and not (fmt == 'xlsx' and 'docx' in formats)]
    members = [_topic_words(name) for name in _main_files(facts)
               if not name.upper().startswith('CONTENTS') and not name.lower().endswith(('.txt', '.md'))]
    thing = ' '.join(thing_name(facts).lower().split())
    if facts.get('folders'):
        found += [phrase for m in members for phrase in _tag_phrases(' '.join(m))[:2]]
        found.append('bundle')
    elif ',' in thing or ' and ' in thing and len(members) > 1:   # a kit of several files: each file's own topic, no list-as-tag
        parts = [p.strip() for p in re.split(r',| and ', thing) if p.strip()]
        found += [f'{parts[0]} template'] if 'docx' in formats and parts[0] == 'resume' else []
        found += parts + [phrase for m in members for phrase in _tag_phrases(' '.join(m))[:1]]
    elif not found:                                # hand-written tags need no cut-up name beside them
        found += _tag_phrases(thing, forms[0] if forms else '')[:5]
    found += forms
    buyer = ' '.join(str(facts.get('buyer') or '').lower().split())
    if buyer:
        found.append(buyer)
    found += [w for w in re.findall(r"[a-z]+", thing) if len(w) > 5 and w not in _TAG_HOLDERS][-3:]      # "budget", "invoice"
    for tabs in (facts.get('sheets') or {}).values():
        for tab in tabs:
            name = ' '.join(re.sub(r'\s+\d+$', '', str(tab)).lower().split())
            if name and name not in GENERIC_TABS:
                found.append(name)
    for headings in (facts.get('headings') or {}).values():
        for h in headings:
            words = str(h).lower().split()
            if 2 <= len(words) <= 4 and len(set(words)) == len(words) and re.fullmatch(r'[a-z][a-z -]+', ' '.join(words)) \
                    and not _TAG_NO_HEADING.search(' '.join(words)):
                found.append(' '.join(words))
    kept = [t for t in existing or () if isinstance(t, str) and t.strip() and tag_backed(t, facts, found)]
    return [t for t in listing_audit.clean_tags(kept + found, 50) if len(t) <= TAG_LONGEST][:limit]


def tag_backed(tag, facts, found=()):
    """Q2-E-1: every word of a tag is in the files (names, tabs, headings), a format word the files really have,
    or one of the honest tags built from them."""
    if tag in written_tags(facts):       # a person wrote it for exactly these files
        return True
    evidence = (evidence_text(facts) + ' ' + str(facts.get('buyer') or '')).lower()
    extra = ' '.join(found).lower()
    formats = set(facts.get('formats') or []) - set(facts.get('extra_formats') or [])   # T1-J-1: a PDF guide is no printable
    allowed = {'template', 'bundle'} | ({'document'} if 'docx' in formats else set())
    allowed |= {'spreadsheet'} if formats & {'xlsx', 'gsheet'} else set()
    allowed |= {'printable', 'pdf'} if 'pdf' in formats else set()
    allowed |= {'google', 'sheets'} if 'gsheet' in formats else set()
    return all(w in evidence or w in extra or w in allowed for w in re.findall(r"[a-z0-9']+", str(tag).lower()))
