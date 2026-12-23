"""P2-B-1: short titles that sell (cowork-out5 path-f: 5 options per live product, best first) — gated.

options(aid)                   the option list for a pack (title_options.json; HOLD / CHECK options are left out).
reasons(title, facts, taken)   why an option may NOT be used ([] = usable): longer than 60 characters, padding
                               ("Daily", "Small Online", "Organizing ..."), condition / hype / brand / medical words,
                               a buyer or product type the files do not back, a format the files do not have
                               ("(Sheets)" on an .xlsx pack), wrong acronym case, too close to another live title.
gated(aid, facts, taken)       the usable options, in the notes' order (best first).
best(aid, facts, taken)        the first usable option ('' = none: the caller keeps its own true title).
The winner is only a candidate: live writes still go through the guarded paths (switch, 3 a day, read-back).
"""
import json
import re
from pathlib import Path

OPTIONS_FILE = Path(__file__).resolve().parent / "title_options.json"
MAX_CHARS = 60
PADDING = re.compile(r"(?i)\b(?:daily|small online(?!\s+(?:shops?|sellers?|stores?))|organizing|records|bundle pack|"
                     r"in one download)\b")
_FORMAT_CLAIMS = (
    ("xlsx", re.compile(r"(?i)\bexcel\b")),
    ("gsheet", re.compile(r"(?i)\b(?:google\s+)?sheets\b")),
    ("pdf", re.compile(r"(?i)\bpdf\b|\bprintable\b")),
    ("docx", re.compile(r"(?i)\bword\b")),
)


def _load():
    try:
        data = json.loads(OPTIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    options = data.get("options") if isinstance(data, dict) else None
    return options if isinstance(options, dict) else {}


def options(aid):
    return [str(t).strip() for t in _load().get(str(int(aid)), []) if str(t).strip()]


def _format_reasons(title, facts):
    formats = set(facts.get("formats") or [])
    for names in (facts.get("nested") or {}).values():
        formats |= {Path(n).suffix.lower().lstrip(".") for n in names}
    out = []
    for fmt, rx in _FORMAT_CLAIMS:
        if not rx.search(title):
            continue
        if fmt == "gsheet":
            # an .xlsx is not a Google Sheets file: "(Sheets)" needs a real Sheets copy or a Sheets link file
            if "gsheet" not in formats:
                out.append("format not in files: Sheets")
        elif fmt not in formats:
            out.append(f"format not in files: {fmt}")
    return out


# Words a title may use without the files naming them: format / product-form words and small words.
PLAIN_WORDS = {"for", "and", "with", "the", "a", "an", "of", "to", "in", "or", "one", "your", "set",
               "spreadsheet", "spreadsheets", "template", "templates", "tracker", "trackers", "log", "sheet", "list",
               "workbook", "printable", "pdf", "word", "excel", "kit", "bundle", "pack", "packs", "file", "files",
               "planner", "letter", "4", "3", "2", "four", "three", "two", "in", "single", "column"}


def unbacked_words(title, facts):
    """P2-B-1: content words of the title the real files do not back (the notes wrote titles from the public page
    without opening the files: "for Dog or Cat Owners", "for Loans and Cards" must not reach the store)."""
    import file_facts
    if title == (facts.get("written") or {}).get("title"):      # a person wrote it for exactly these files (live_doc_packs)
        return []
    evidence = " ".join([file_facts.evidence_text(facts), file_facts.core_evidence(facts),
                         str(facts.get("buyer") or ""), str(facts.get("product_name") or "")]).lower()
    have = {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", evidence)}
    if "income" in have:   # S1-C-1: an income log is a log of payments received; "income" itself is never written
        have |= {"payment", "received"}
    return [w for w in dict.fromkeys(re.findall(r"[A-Za-z0-9]+", title))
            if w.lower() not in PLAIN_WORDS and w.lower().rstrip("s") not in have]


def reasons(title, facts, taken=()):
    import listing_truth
    import title_safety
    title = str(title or "").strip()
    out = []
    if not title:
        return ["empty"]
    if len(title) > MAX_CHARS:
        out.append(f"longer than {MAX_CHARS} characters")
    if re.search(r"(?i)\bhold\b|\bcheck\b", title):
        out.append("owner HOLD / CHECK marker")
    out += [f"padding word: {m.group(0)}" for m in PADDING.finditer(title)]
    out += title_safety.title_issues(title)
    out += listing_truth.wrong_words(title, facts)
    out += listing_truth.title_shape(title)
    out += listing_truth.live_text_problems(title, "", facts)
    out += _format_reasons(title, facts)
    out += [f"word not in the files: {w}" for w in unbacked_words(title, facts)]
    for other in taken:
        if other and (listing_truth.title_overlap(title, other) >= 0.8 or listing_truth.strict_overlap(title, other) >= 0.8):
            out.append("too close to another live title")
            break
    return list(dict.fromkeys(out))


def gated(aid, facts, taken=()):
    own = (facts.get("written") or {}).get("title")
    return [t for t in ([own] if own else []) + options(aid) if not reasons(t, facts, taken)]


def best(aid, facts, taken=()):
    found = gated(aid, facts, taken)
    return found[0] if found else ""


def report(aids_facts, taken_of=lambda aid: ()):
    """{aid: {'winner': title, 'out': {title: reasons}}} for a set of packs (private check, never public)."""
    rows = {}
    for aid, facts in aids_facts.items():
        taken = taken_of(aid)
        out = {t: reasons(t, facts, taken) for t in options(aid)}
        rows[aid] = {"winner": next((t for t, r in out.items() if not r), ""),
                     "out": {t: r for t, r in out.items() if r}}
    return rows
