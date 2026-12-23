"""CVE-1: each live pack gets ONE honest upgrade page — inside its own PDFs, in the same zip.

What is added (the first that is missing):
  how_to       "How to use" page: the pack's own steps (README "How to use") + printing tips
  quick_start  "Quick start checklist": a first-week checklist built from the pack's REAL page titles
Spreadsheet / document packs have no planner PDF: their workbook already starts with an Instructions
sheet (product_builder), so they are reported as "already has a how-to"; a pack without one is left as it
is and reported (adding a PDF would change what kind of pack it is).

How (our builder's PDFs only, read and rewritten with the standard library):
  * the new page is drawn with pdf_design (same paper size, same style colours, same footer text);
  * it is APPENDED as the last page, so no page number or link inside moves; every "Page X of N" footer
    becomes "of N+1";
  * README.md / listing.md / listing.txt page counts ("4 printable pages") are updated to the new count,
    and "What's inside" gains the new page;
  * the Truth Checker runs after the change; when it finds a new problem, the old files are put back.
Both paper-size variants (A4 + Letter) are upgraded together and stay inside the same product.zip.
A PDF made by another tool (not our writer) is left alone and reported, never guessed at.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pdf_design

_OBJ = re.compile(rb"(\d+) 0 obj\n(.*?)\nendobj\n", re.S)
_FOOTER = re.compile(rb"BT /F1 ([\d.]+) Tf ([\d.]+) ([\d.]+) Td \(Page (\d+) of (\d+)\) Tj ET")
UPGRADE_TITLES = {"how_to": "How to use", "quick_start": "Quick start checklist"}


class NotOurPdf(ValueError):
    """The PDF was not written by our pdf_design writer: it is not changed."""


# ------------------------------------------------------------------ reading / writing our PDFs

def read_pdf(data):
    """{"header", "objs": {id: bytes}, "pages_id", "kids": [ids], "root", "info"} for a PDF of our writer."""
    if not data.startswith(b"%PDF-"):
        raise NotOurPdf("not a PDF")
    header = data[:data.index(b"\n1 0 obj\n") + 1] if b"\n1 0 obj\n" in data else None
    objs = {int(n): body for n, body in _OBJ.findall(data)}
    if not header or not objs:
        raise NotOurPdf("unknown layout")
    pages = [n for n, b in objs.items() if b.lstrip().startswith(b"<< /Type /Pages")]
    if len(pages) != 1:
        raise NotOurPdf("page tree is not one list")
    m = re.search(rb"/Kids \[([\d 0R]*)\] /Count (\d+)", objs[pages[0]])
    if not m:
        raise NotOurPdf("no page list")
    kids = [int(k) for k in re.findall(rb"(\d+) 0 R", m.group(1))]
    if len(kids) != int(m.group(2)) or any(b"/Type /Page " not in objs.get(k, b"") for k in kids):
        raise NotOurPdf("page list does not match")
    # X23 fonts are embedded, compressed data; page operations remain plain.
    # Permit only streams referenced by actual font descriptors, never a page's
    # Contents stream. The existing page parser/compression guard is unchanged.
    font_streams = {int(ref) for body in objs.values() if b'/Type /FontDescriptor' in body
                    for ref in re.findall(rb'/FontFile(?:2|3)? (\d+) 0 R', body)}
    page_streams = {int(ref) for kid in kids for ref in re.findall(rb'/Contents (\d+) 0 R', objs[kid])}
    if any(b"/Filter" in body and n not in font_streams - page_streams for n, body in objs.items()):
        raise NotOurPdf("compressed streams")
    trailer = data[data.rindex(b"trailer"):]
    root = re.search(rb"/Root (\d+) 0 R", trailer)
    info = re.search(rb"/Info (\d+) 0 R", trailer)
    if not root:
        raise NotOurPdf("no catalog")
    return {"header": header, "objs": objs, "pages_id": pages[0], "kids": kids, "root": int(root.group(1)),
            "info": int(info.group(1)) if info else None}


def write_pdf(doc):
    out, offsets = bytearray(doc["header"]), {}
    top = max(doc["objs"])
    for n in range(1, top + 1):
        body = doc["objs"].get(n, b"null")
        offsets[n] = len(out)
        out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (top + 1)
    out += b"".join(b"%010d 00000 n \n" % offsets[n] for n in range(1, top + 1))
    info = b" /Info %d 0 R" % doc["info"] if doc["info"] else b""
    out += b"trailer\n<< /Size %d /Root %d 0 R%s >>\nstartxref\n%d\n%%%%EOF\n" % (top + 1, doc["root"], info, xref)
    return bytes(out)


def _stream(body):
    m = re.match(rb"<< /Length (\d+) >>\nstream\n(.*)\nendstream$", body, re.S)
    if not m:
        raise NotOurPdf("unknown stream")
    return m.group(2)


def _make_stream(content):
    return b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"


def _contents_id(page_body):
    m = re.search(rb"/Contents (\d+) 0 R", page_body)
    if not m:
        raise NotOurPdf("page without contents")
    return int(m.group(1))


def page_texts(doc):
    """[[text]] per page (our writer's text operators)."""
    out = []
    for kid in doc["kids"]:
        content = _stream(doc["objs"][_contents_id(doc["objs"][kid])]).decode("latin-1")
        out.append([m.group(1).replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
                    for m in re.finditer(r"Td \((.*)\) Tj ET$", content, re.M)])
    return out


def footer_text(doc):
    """The left footer text the pages share (title · paper · personal use), or ''."""
    content = _stream(doc["objs"][_contents_id(doc["objs"][doc["kids"][-1]])]).decode("latin-1")
    lines = [(float(m.group(2)), m.group(3)) for m in
             re.finditer(r"BT /F1 [\d.]+ Tf ([\d.]+) ([\d.]+) Td \((.*)\) Tj ET$", content, re.M)
             if float(m.group(2)) < 44 and not m.group(3).startswith("Page ")]
    return " ".join(t for _, t in sorted(lines, key=lambda x: -x[0])).replace("\\(", "(").replace("\\)", ")")


def renumber(doc, total):
    """Every 'Page X of N' footer becomes 'Page X of total', right edge kept."""
    for kid in doc["kids"]:
        cid = _contents_id(doc["objs"][kid])
        content = _stream(doc["objs"][cid])

        def fix(m):
            size, x, y, num = float(m.group(1)), float(m.group(2)), m.group(3), int(m.group(4))
            old = f"Page {num} of {int(m.group(5))}"
            new = f"Page {num} of {total}"
            nx = x + pdf_design.text_width(old, size) - pdf_design.text_width(new, size)
            return b"BT /F1 %s Tf %.1f %s Td (%s) Tj ET" % (m.group(1), nx, y, new.encode())
        doc["objs"][cid] = _make_stream(_FOOTER.sub(fix, content))


def append_page(doc, content):
    """Append one page (content stream bytes) with the same paper size and fonts as the last page."""
    last = doc["objs"][doc["kids"][-1]]
    box = re.search(rb"/MediaBox \[[^\]]*\]", last)
    res = re.search(rb"/Resources << /Font << [^>]* >> >>", last)
    if not box or not res:
        raise NotOurPdf("page without size or fonts")
    cid = max(doc["objs"]) + 1
    pid = cid + 1
    doc["objs"][cid] = _make_stream(content)
    doc["objs"][pid] = (b"<< /Type /Page /Parent %d 0 R " % doc["pages_id"] + box.group(0) + b" " + res.group(0)
                        + b" /Contents %d 0 R >>" % cid)
    doc["kids"].append(pid)
    kids = b" ".join(b"%d 0 R" % k for k in doc["kids"])
    doc["objs"][doc["pages_id"]] = re.sub(rb"/Kids \[[\d 0R]*\] /Count \d+",
                                          b"/Kids [" + kids + b"] /Count %d" % len(doc["kids"]),
                                          doc["objs"][doc["pages_id"]])
    # the new page sits on top of the trailing objects: Info / outlines keep their numbers
    return pid


# ------------------------------------------------------------------ the upgrade page

def choose(titles):
    """Which page the pack is missing: 'how_to', else 'quick_start', else None (already upgraded)."""
    flat = {t.strip().lower() for page in titles for t in page}
    if "how to use" not in flat:
        return "how_to"
    if "quick start checklist" not in flat:
        return "quick_start"
    return None


def readme_steps(folder):
    """The pack's own 'How to use' steps from README.md ([] when none)."""
    path = Path(folder) / "README.md"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^## How to use\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return []
    return [re.sub(r"^\s*(?:\d+\.|[-*])\s*", "", line).strip() for line in m.group(1).splitlines()
            if re.match(r"^\s*(?:\d+\.|[-*])\s+\S", line)][:6]


def real_titles(titles):
    """The pack's own page titles (biggest text of each page), without the cover / How-to / 'cont.'."""
    out = []
    for page in titles[1:]:
        for t in page[:2]:
            t = t.strip()
            if t and t.lower() not in ("how to use", "quick start checklist", "contents", "more pages", "start here") and not t.endswith("(cont.)") \
                    and not t.startswith("Page ") and len(t) <= 40 and t not in out and not t.isupper():
                out.append(t)
                break
    return out[:6]


def draw_page(kind, size, style, footer, number, total, steps=(), titles=()):
    """The content stream of the upgrade page, drawn with the shared writer (pdf_design)."""
    pdf = pdf_design.Pdf(size, footer=footer or None, style=style)
    pdf.new_page()
    st = pdf.style or pdf_design.STYLES["A"]
    x, w = pdf_design.MARGIN, pdf.w - 2 * pdf_design.MARGIN
    y = pdf.h - 70
    if kind == "how_to":
        pdf.text(x, y, "How to use", 26, bold=True, color=st["ink"])
        pdf.text(x, y - 22, "A few minutes to set up, then use one page at a time", 10.5, color=st["muted"])
        y -= 70
        pdf.text(x, y, "STEPS", 11, bold=True, color=st["accent"], spacing=0.9)
        y -= 24
        own = list(steps) or ["Pick the paper size you use (A4 or US Letter).", "Print the pages you need at 100%.",
                              "Start with the first page and keep the pack in one place."]
        for i, step in enumerate(own, 1):
            for j, line in enumerate(pdf_design.wrap_text(step, 10.5, w - 30)):
                if j == 0:
                    pdf.text(x, y, f"{i}.", 10.5, bold=True, color=st["accent"])
                pdf.text(x + 18, y, line, 10.5, color=st["ink"])
                y -= 16
            y -= 6
        y -= 16
        pdf.text(x, y, "PRINTING TIPS", 11, bold=True, color=st["accent"], spacing=0.9)
        y -= 24
        for tip in ("Print at 100% (actual size); do not choose 'fit to page'.",
                    "Print one test page first to check your printer.",
                    "Print as many copies as you need for your own personal use."):
            pdf.circle(x + 3, y + 3.5, 1.8, fill=st["accent"])
            pdf.text(x + 14, y, tip, 10, color=st["ink"])
            y -= 18
    else:
        pdf.text(x, y, "Quick start checklist", 26, bold=True, color=st["ink"])
        pdf.text(x, y - 22, "Tick these off in your first week", 10.5, color=st["muted"])
        y -= 70
        items = ["Print one test page at 100% (A4 or US Letter)", "Write your name on the first page"]
        items += [f"Try the '{t}' page once" for t in titles[:4]]
        items += ["Pick one fixed time each week to look back", "Keep the pages together in one folder"]
        for item in items:
            pdf.box(x, y - 1, 11, color=st["accent"])
            for j, line in enumerate(pdf_design.wrap_text(item, 11, w - 30)):
                pdf.text(x + 22, y, line, 11, color=st["ink"])
                y -= 16
            pdf.line(x + 22, y + 9, x + w, y + 9, color=st["line"], width=0.4)
            y -= 12
    gap_top = y - 10
    if gap_top - 64 > 120:
        pdf.text(x, gap_top - 20, "Notes", 9, bold=True, color=st["muted"])
        ly = gap_top - 42
        while ly >= 64:
            pdf.line(x, ly, x + w, ly, color=st["line"], width=0.5)
            ly -= 22
    if footer:
        pdf._draw_footer(number, total)
    return "\n".join(pdf.pages[0]).encode("latin-1")


# ------------------------------------------------------------------ one pack

def _pdf_pairs(folder):
    names = sorted(n for n in os.listdir(folder) if n.endswith(".pdf"))
    import file_facts
    guides = file_facts.workbook_guides(os.listdir(folder))              # a workbook's guide is not a planner
    return [n for n in names if re.search(r"-(A4|Letter)\.pdf$", n) and n not in guides]


def recorded_style(data):
    """The style the PDF was drawn in (/ChilliStyle): 'A' / 'B', a premium theme's colours, or None."""
    m = re.search(rb"/ChilliStyle \((\w+)\)", data)
    name = m.group(1).decode() if m else ""
    if name in pdf_design.STYLES:
        return name
    try:
        import pdf_themes
        pdf_themes.register_themes_in_pdf_design()     # the premium themes become named pdf_design styles
    except Exception:
        return None
    return name if name in pdf_design.STYLES else None


def upgrade_pdf(path, kind, steps=(), titles=None):
    """Append the upgrade page to one PDF file. Returns the new page count."""
    data = Path(path).read_bytes()
    doc = read_pdf(data)
    texts = page_texts(doc)
    total = len(doc["kids"]) + 1
    size = "Letter" if path.endswith("-Letter.pdf") else "A4"
    style = recorded_style(data)
    renumber(doc, total)
    content = draw_page(kind, size, style, footer_text(doc), total, total, steps,
                        titles if titles is not None else real_titles(texts))
    append_page(doc, content)
    Path(path).write_bytes(write_pdf(doc))
    return total


def _update_texts(folder, old_n, new_n, title):
    """Page counts and the contents list in README.md / listing.md / listing.txt."""
    for name in ("README.md", "listing.md", "listing.txt"):
        path = Path(folder) / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        new = re.sub(rf"\b{old_n}(\s+(?:printable\s+)?pages?\b)", rf"{new_n}\1", text)
        new = re.sub(rf"(page count:\s*){old_n}\b", rf"\g<1>{new_n}", new)
        if "## What you get" in new and f"- {title} page" not in new:
            new = re.sub(r"(## What you get\s*\n\n(?:- .*\n)+)", rf"\1- {title} page (new, the last page of each PDF)\n", new, 1)
        if new != text:
            path.write_text(new, encoding="utf-8")


def upgrade_folder(folder):
    """Upgrade one unpacked product folder in place. Returns {"kind", "pages", "files"} or raises."""
    import truth_check
    folder = str(folder)
    pdfs = _pdf_pairs(folder)
    before = truth_check.check(folder, with_images=False)
    backup = tempfile.mkdtemp(prefix="chilli-upgrade-")
    try:
        for name in os.listdir(folder):
            src = os.path.join(folder, name)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(backup, name))
        main = next((n for n in pdfs if n.endswith("-A4.pdf")), pdfs[0] if pdfs else None)
        if main is None:
            facts = truth_check.facts(folder)
            if any(re.search(r"instruction|how to|start here", sheet, re.I) for sheet in facts.get("sheets") or []):
                return {"kind": None, "pages": 0, "files": [], "note": "Instructions sheet already inside"}
            raise NotOurPdf("no planner PDF and no Instructions sheet: left as it is")
        doc = read_pdf(Path(folder, main).read_bytes())
        texts = page_texts(doc)
        kind = choose(texts)
        if kind is None:
            return {"kind": None, "pages": len(doc["kids"]), "files": []}
        steps, titles = readme_steps(folder), real_titles(texts)
        old_n = len(doc["kids"])
        done = []
        for name in pdfs:           # A4 + Letter variants together, same page
            read_pdf(Path(folder, name).read_bytes())          # every variant must be ours before any change
        for name in pdfs:
            upgrade_pdf(os.path.join(folder, name), kind, steps, titles)
            done.append(name)
        _update_texts(folder, old_n, old_n + 1, UPGRADE_TITLES[kind])
        after = truth_check.check(folder, with_images=False)
        new_problems = set(after.get("problems") or []) - set(before.get("problems") or [])
        if new_problems or (after.get("verdict") != before.get("verdict") and after.get("verdict") != "PASS"):
            raise ValueError("truth check: " + "; ".join(sorted(new_problems))[:200])
        return {"kind": kind, "pages": old_n + 1, "files": done}
    except Exception:
        for name in os.listdir(backup):                    # put the old files back
            shutil.copy2(os.path.join(backup, name), os.path.join(folder, name))
        raise
    finally:
        shutil.rmtree(backup, ignore_errors=True)


def upgrade_upload_pack(pack_dir):
    """An upload pack (product.zip + listing.txt): unpack, upgrade, zip again with the same layout."""
    pack_dir = Path(pack_dir)
    archive = pack_dir / "product.zip"
    tmp = Path(tempfile.mkdtemp(prefix="chilli-upgrade-zip-"))
    try:
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            for member in z.infolist():
                target = (tmp / member.filename).resolve()
                if tmp.resolve() not in target.parents and target != tmp.resolve():
                    raise ValueError("unsafe zip path")
                z.extract(member, tmp)
        roots = {n.split("/", 1)[0] for n in names if "/" in n}
        inner = tmp / roots.pop() if len(roots) == 1 and not any("/" not in n for n in names) else tmp
        if (pack_dir / "listing.txt").is_file():
            shutil.copy2(pack_dir / "listing.txt", inner / "listing.txt")
        result = upgrade_folder(inner)
        if result["kind"] is None:
            return result
        if (inner / "listing.txt").is_file():
            shutil.copy2(inner / "listing.txt", pack_dir / "listing.txt")
            (inner / "listing.txt").unlink()
        import product_builder
        new_zip = pack_dir / "product.zip.new"
        with zipfile.ZipFile(new_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for name in names:
                if name.endswith("/"):
                    continue
                product_builder.zip_file(z, tmp / name, name)
        os.replace(new_zip, archive)
        return result
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ live packs, 3 a day

MAX_PER_DAY = 3


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS pack_upgrades (aid INTEGER PRIMARY KEY, day TEXT NOT NULL, "
                 "state TEXT NOT NULL, kind TEXT, pages INTEGER, note TEXT, reported INTEGER NOT NULL DEFAULT 0)")
    return conn


def upgrade_live(db_path=None, products_dir=None, now=None, limit=MAX_PER_DAY):
    """One upgrade page for each live pack not done yet, at most `limit` a day. Returns [(aid, state, note)]."""
    import datetime as dt
    import design_review
    day = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    with connect(db_path) as conn:
        done = {r[0] for r in conn.execute("SELECT aid FROM pack_upgrades")}
        used = conn.execute("SELECT COUNT(*) FROM pack_upgrades WHERE day=? AND state='upgraded'", (day,)).fetchone()[0]
    out = []
    for aid, _pid, _url in design_review.live_packs(db_path):
        if used >= limit:
            break
        if aid in done:
            continue
        folder = design_review.pack_folder(aid, products_dir)
        if folder is None:
            continue
        try:
            result = (upgrade_upload_pack(folder) if (Path(folder) / "product.zip").is_file()
                      else upgrade_folder(folder))
            state = "upgraded" if result["kind"] else "kept"
            note = UPGRADE_TITLES.get(result["kind"]) or result.get("note") or "already has How to use + Quick start"
        except (NotOurPdf, ValueError, OSError, zipfile.BadZipFile) as exc:
            state, note, result = "skipped", str(exc)[:120], {"kind": None, "pages": None}
        with connect(db_path) as conn:
            conn.execute("INSERT OR REPLACE INTO pack_upgrades VALUES (?,?,?,?,?,?,0)",
                         (aid, day, state, result.get("kind"), result.get("pages"), note))
        used += state == "upgraded"
        out.append((aid, state, note))
    return out


def evening_line(db_path=None, now=None):
    """'Kotha page: #12 Quick start checklist (5 pages) — /files 12 ...' for upgrades not reported yet."""
    try:
        with connect(db_path) as conn:
            rows = conn.execute("SELECT aid, kind, pages FROM pack_upgrades WHERE state='upgraded' AND reported=0 "
                                "ORDER BY aid").fetchall()
    except Exception:
        return ""
    if not rows:
        return ""
    parts = [f"#{a} {UPGRADE_TITLES.get(k, k)} ({p} pages)" for a, k, p in rows[:3]]
    return "Kotha page: " + ", ".join(parts) + f" — /files {rows[0][0]} tho kotha zip teesukoni Gumroad lo file marchandi"


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE pack_upgrades SET reported=1 WHERE state='upgraded'")


def main(argv=None):
    parser = argparse.ArgumentParser(description="One honest upgrade page per pack (CVE-1)")
    parser.add_argument("folders", nargs="+", help="product folders or upload pack folders")
    args = parser.parse_args(argv)
    for folder in args.folders:
        try:
            result = (upgrade_upload_pack(folder) if (Path(folder) / "product.zip").is_file()
                      else upgrade_folder(folder))
            print(f"{folder}: {result['kind'] or 'already upgraded'} -> {result['pages']} pages")
        except (NotOurPdf, ValueError) as exc:
            print(f"{folder}: left as it is ({exc})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
