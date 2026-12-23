"""How deep is a document, PDF or workspace pack? Measured from the real files (T2-A-1).

measure(folder or product.zip) reads what the buyer gets. MINIMUM holds the lowest acceptable numbers per type as
plain data, so the depth gate (job T1, depth_gate.py) and these builders use the same limits. problems() returns
simple words: [] = deep enough. Standard library only.
"""
import csv
import hashlib
import io
import os
from pathlib import Path
import re
import zipfile

MINIMUM = {
    "resume": {"resume_layouts": 4, "resume_examples": 4, "letters": 6, "help_pages": 20},
    "planner": {"different_pages": 24},
    "notion": {"workspace_pages": 8, "tables": 4, "rows_per_table": 12, "linked_tables": 4},
}
WORDS = {"resume_layouts": "different resume layouts", "resume_examples": "filled resume examples",
         "letters": "complete cover letters", "help_pages": "pages of help", "different_pages": "different useful pages",
         "workspace_pages": "workspace pages", "tables": "tables", "rows_per_table": "example rows in every table",
         "linked_tables": "tables that point to each other"}
# A set of dated or numbered pages counts as ONE different page: the words without numbers, months and days.
_CALENDAR = re.compile(r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december|"
                       r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|monday|tuesday|wednesday|thursday|friday|"
                       r"saturday|sunday|mon|tue|wed|thu|fri|sat|sun|cont)\b", re.I)
_SKIP = re.compile(r"^Page \d+ of \d+$|for personal use$")


def _files(source):
    """{name: bytes} of a product folder or a product ZIP (robot reports and listing pictures left out)."""
    source = Path(source)
    if source.is_file():
        with zipfile.ZipFile(source) as archive:
            return {Path(n).name: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
    skip = {"listing.md", "TRUTH_CHECK.md", "cover_image_idea.txt", "build-format.json", "manifest.json"}
    return {p.name: p.read_bytes() for p in sorted(source.iterdir())
            if p.is_file() and p.name not in skip and p.suffix.lower() != ".png"}


def page_key(page):
    """The page without its dates and numbers: two weeks of the same design are the same page."""
    words = [_CALENDAR.sub("", re.sub(r"\d+", "", text)).strip() for *_rest, text in page["items"]
             if not _SKIP.search(text.strip())]
    words = sorted({word.lower() for word in words if len(word) > 1})
    return hashlib.sha256("\n".join(words).encode()).hexdigest() if words else ""


def pdf_numbers(data):
    import truth_check
    pages = truth_check._parse_pdf_pages(data.decode("latin-1"))
    keys = {page_key(page) for page in pages} - {""}
    words = sum(len(text.split()) for page in pages for *_rest, text in page["items"] if not _SKIP.search(text.strip()))
    return {"pages": len(pages), "different": len(keys), "words": words}


def docx_paragraphs(data):
    """[(style id, text)] of a Word file."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        body = archive.read("word/document.xml").decode("utf-8")
    out = []
    for para in re.findall(r"<w:p[ >].*?</w:p>", body, re.S):
        style = re.search(r'<w:pStyle w:val="([^"]+)"', para)
        text = re.sub(r"<w:tab/>", " ", para)
        text = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>| (?=<w:t)", text)).strip()
        out.append((style.group(1) if style else "Normal", text))
    return out


def _is_resume(paragraphs):
    """A name on top, at least four sections, one of them about education."""
    heads = [text.lower() for style, text in paragraphs if style == "Heading1"]
    return any(style == "Title" for style, _text in paragraphs) and len(heads) >= 4 and any("education" in h for h in heads)


def _layout_key(data, paragraphs):
    """Two resumes have the same layout when their styles AND their section order are the same."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        styles = archive.read("word/styles.xml")
    order = "|".join(text.lower() for style, text in paragraphs if style.startswith("Heading1"))
    return hashlib.sha256(styles + order.encode()).hexdigest()


def _letters(paragraphs):
    """Complete letters: a greeting, at least 90 words without a bracket, and a closing."""
    count = body = 0
    inside = filled = False
    for _style, text in paragraphs:
        if re.match(r"(?:Dear|Hello|Hi)\b.*,$", text):
            inside, filled, body = True, "[" not in text, 0
        elif inside and re.match(r"(?:Sincerely|Kind regards|Best regards|Yours sincerely|With thanks),$", text):
            count += int(filled and body >= 90)
            inside = False
        elif inside:
            filled, body = filled and "[" not in text, body + len(text.split())
    return count


def _linked(tables):
    """Tables with a column whose values are the first-column names of another table."""
    names = {name: {row[0] for row in rows[1:] if row} for name, rows in tables.items()}
    linked = set()
    for name, rows in tables.items():
        for column in range(1, len(rows[0]) if rows else 0):
            values = {row[column] for row in rows[1:] if len(row) > column and row[column]}
            for other, keys in names.items():
                if other != name and values and values <= keys:
                    linked |= {name, other}
    return len(linked)


def measure(source):
    """Every number from the files themselves; nothing from the listing text."""
    out = {"files": 0, "pages": 0, "different_pages": 0, "words": 0, "resume_layouts": 0, "resume_examples": 0,
           "letters": 0, "help_pages": 0, "workspace_pages": 0, "tables": 0, "rows_per_table": 0, "linked_tables": 0}
    files = _files(source)
    out["files"] = len(files)
    pdfs, layouts, seen = [], set(), set()

    def word_file(data):
        paragraphs = docx_paragraphs(data)
        if tuple(paragraphs) in seen:                    # the same text in the other paper size counts once
            return
        seen.add(tuple(paragraphs))
        out["words"] += sum(len(text.split()) for _style, text in paragraphs)
        out["letters"] += _letters(paragraphs)
        if _is_resume(paragraphs):
            layouts.add(_layout_key(data, paragraphs))
            out["resume_examples"] += int(sum("[" in text for _style, text in paragraphs) == 0)

    for name, data in files.items():
        ext = os.path.splitext(name)[1].lower()
        if ext == ".pdf":
            numbers = pdf_numbers(data)
            pdfs.append((name, numbers))
        elif ext == ".docx":
            word_file(data)
        elif ext == ".zip":
            tables = {}
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for member in archive.namelist():
                    if member.endswith(".md"):
                        out["workspace_pages"] += 1
                        out["words"] += len(archive.read(member).decode("utf-8").split())
                    elif member.endswith(".docx"):
                        word_file(archive.read(member))
                    elif member.endswith(".csv"):
                        tables[member] = list(csv.reader(io.StringIO(archive.read(member).decode("utf-8-sig"))))
            if tables and name.endswith("-workspace-import.zip"):
                out["tables"] = len(tables)
                out["rows_per_table"] = min(len(rows) - 1 for rows in tables.values())
                out["linked_tables"] = _linked(tables)
    out["resume_layouts"] = len(layouts)
    # A4 and Letter hold the same pages, so one size counts (the deepest PDF is the main one).
    if pdfs:
        one_size = [row for row in pdfs if not re.search(r"-Letter\.pdf$", row[0])] or pdfs
        _name, best = max(one_size, key=lambda row: row[1]["pages"])
        out.update(pages=best["pages"], different_pages=best["different"])
        out["words"] += best["words"]
        out["help_pages"] = max([n["pages"] for name, n in one_size if re.search(r"-guide(-|\.)", name)] or [0])
    return out


def kind_of(numbers):
    if numbers["tables"]:
        return "notion"
    if numbers["resume_layouts"] or numbers["letters"]:
        return "resume"
    return "planner" if numbers["pages"] else ""


def problems(source, kind=None, numbers=None):
    """[] when the pack reaches its minimum, else one simple sentence per missing part."""
    numbers = numbers or measure(source)
    minimum = MINIMUM.get(kind or kind_of(numbers), {})
    return [f"needs {least} {WORDS[key]}, has {numbers[key]}" for key, least in minimum.items() if numbers[key] < least]


def table(rows):
    """Markdown table: rows = [(type, numbers, problems)]."""
    out = ["| Type | Files | Pages | Different pages | Words | Resume layouts | Letters | Tables | Under the minimum |",
           "|---|---|---|---|---|---|---|---|---|"]
    for name, n, missing in rows:
        out.append(f"| {name} | {n['files']} | {n['pages']} | {n['different_pages']} | {n['words']} | "
                   f"{n['resume_layouts']} | {n['letters']} | {n['tables']} | {'; '.join(missing) or 'no'} |")
    return "\n".join(out)
