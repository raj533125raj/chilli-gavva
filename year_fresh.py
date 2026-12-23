"""P1-E-1: from 1 December no 2027 product shows an older year; dated live packs are queued for rebuild.

product_year.queue_stale reads only the product files (PDF text, sheet names, README). The buyer also sees
the product PAGE (listing.txt / listing.md, the upload kit's listing) and the COVER (drawn from
cover_image_idea.txt and the title). This module reads all of those:

- issues(folder, now): every buyer-visible place that names a year older than the edition year
  (product_year.edition_year: December already prepares next year), for dated products only.
- queue(db_path, products_dir, now): live dated packs with such issues go into the same
  dated_rebuild_queue that live_rebuild.run_daily works through (files only). A stale year on the
  listing page itself is reported separately: live_rebuild never edits listing text.
Read-only for the files; nothing is published.
"""
import datetime as dt
import re
from pathlib import Path

# "Download files total 2002 KB" is a size, not a year.
YEAR = re.compile(r"(?<![\d.-])(20\d{2})(?![\d])(?!\s*(?:KB|MB)\b)")
# A resume kit shows work histories ("2019 - 2022") of invented people. Inside its files a year is a product date only
# beside a word for an edition; its page, cover and README are read like those of every other pack.
_EDITION = re.compile(r"(?i)\b(20\d{2})\s+(?:edition|version|calendar|planner|guide|kit|update)\b|"
                      r"\b(?:edition|version|calendar|updated(?:\s+(?:in|for))?)\s+(20\d{2})\b")
PAGE_FILES = ("listing.txt", "listing.md", "gumroad-upload/listing.txt")
COVER_FILES = ("cover_image_idea.txt", "LAUNCH_PACK.json")
FILE_TEXT = ("README.md", "CHECKLIST.md", "FILE_LIST.txt")
# Sentences about the past that are true in any year ("since 2019") are not product dates.
_HISTORY = re.compile(r"(?i)\b(?:since|founded|established|copyright|©)\s+(?:in\s+)?20\d{2}\b")


def _resume_kit(folder):
    return any(folder.glob("*-resume.docx")) and any(folder.glob("*-cover-letter.docx"))


def _read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _dated(text, kind=""):
    """A dated product: a planner/calendar kind, or a title/page that names a year."""
    return kind in ("dated_planner", "digital_planner") or bool(YEAR.search(text or ""))


def issues(folder, now=None, kind=""):
    """[(place, old_year)] buyer-visible places of one pack folder that name a year before the edition year."""
    import product_year
    folder = Path(folder)
    year = product_year.edition_year(now)
    found = []
    places = [("page", name) for name in PAGE_FILES] + [("cover", name) for name in COVER_FILES] + \
             [("files", name) for name in FILE_TEXT]
    texts = {}
    for where, name in places:
        path = folder / name
        if path.is_file() and not path.is_symlink():
            texts[(where, name)] = _HISTORY.sub("", _read(path))
    try:
        import truth_check
        facts = truth_check.facts(str(folder))
        inside = " ".join(facts.get("texts", []) + facts.get("sheets", []) + facts.get("titles", []))
        if _resume_kit(folder):
            inside = " ".join(a or b for a, b in _EDITION.findall(inside))
        texts[("files", "pages")] = inside
        kind = kind or facts.get("kind", "")
    except Exception:
        pass
    if not _dated(" ".join(texts.values()), kind):
        return []
    for (where, name), text in texts.items():
        for value in sorted({int(y) for y in YEAR.findall(text)}):
            if value < year:
                found.append((f"{where}:{name}", value))
    return found


def queue(db_path=None, products_dir=None, now=None):
    """Queue live dated packs that show an older year anywhere a buyer looks. Returns
    {'queued': [aid], 'page_only': [aid]} -- page_only packs need listing text maintenance (no file rebuild)."""
    import design_review
    import guardrails
    import product_builder as pb
    import product_year
    year = product_year.edition_year(now)
    root = Path(products_dir or pb.PRODUCTS_DIR)
    rows = {r["approval_id"]: r for r in pb.builds(db_path)}
    queued, page_only = [], []
    with guardrails.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS dated_rebuild_queue(aid INTEGER,year INTEGER,state TEXT,"
                     "PRIMARY KEY(aid,year))")
        for aid, _pid, _url in design_review.live_packs(db_path):
            row = rows.get(aid)
            folder = (row or {}).get("folder") or ""
            if not folder or Path(folder).name != folder or pb.is_held(aid, db_path):
                continue
            places = []
            for base in (root / folder, root / "upload" / folder):
                if base.is_dir() and not base.is_symlink():
                    places += issues(base, now)
            if not places:
                continue
            if all(place.startswith("page:") for place, _ in places):
                page_only.append(aid)
                continue
            if conn.execute("INSERT OR IGNORE INTO dated_rebuild_queue VALUES(?,?,'queued')", (aid, year)).rowcount:
                queued.append(aid)
    return {"queued": queued, "page_only": page_only}


def card_line(result):
    """Owner words (Tenglish, one line) for the evening card handoff; '' when nothing changed."""
    parts = []
    if result.get("queued"):
        parts.append(f"{len(result['queued'])} dated Packs 2027 kosam rebuild queue lo pettamu")
    if result.get("page_only"):
        parts.append(f"{len(result['page_only'])} Packs page lo paata year undi; listing text sari cheyali")
    return "; ".join(parts)
