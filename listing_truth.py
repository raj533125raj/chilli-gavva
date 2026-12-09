"""CTD-1 / CTD-2 / CTF-1: true, unique titles and page text that matches the real files.

true_title(facts, taken)     buyer + job + format, <= 70 chars, built from file_facts only; never a title that
                             overlaps a taken one; "" when no truthful unique title fits.
wrong_words(title, facts)    buyer / product-type words the files do not back ("Families" on a pet tracker,
                             "Freelancers" on an event budget, "Resume" on a planner).
uniqueness_problems(rows)    pairs of live/ready listings with the same title or the same first sentence.
topic_mismatch(text, facts)  topics the page talks about that the files are not (pack-57: social media page,
                             resume files).
check(title, description, facts, others)   every TB/TC/TD/TF problem of one listing, as short reasons.
"""
import html
import re

import file_facts

TITLE_MAX = 70
# Buyer words a title may name only when the pack's own buyer line / product name says so.
BUYER_WORDS = re.compile(r"(?i)\b(families|family|parents|moms|dads|freelancers?|applicants?|students|teachers|"
                         r"couples|creators|homeowners|renters|seniors|kids|nurses|coaches|entrepreneurs|"
                         r"small business(?:es)? owners|pet owners|event planners|job seekers|adults|travelers)\b")
# Research keywords (.jobs/cowork/keywords-*.md, 9 Dec) used only when the files back every word.
KEYWORD_SWAPS = (
    # (words in the thing name, replacement, sheet-name evidence that must exist)
    ("job tracker", "Job Application Tracker", r"\bjob applications?\b"),
)
FORMAT_WORD = {"xlsx": "Spreadsheet", "csv": "Spreadsheet", "pdf": "Printable PDF", "docx": "Word Template"}
FOREIGN_TOPICS = {
    "social media": r"\bsocial media\b|\bhashtags?\b|\bcontent calendar\b|\bpost ideas\b|\banalytics\b|"
                    r"\bfollowers\b|\btwitter\b|\binstagram\b|\btiktok\b|\bprofile optimi[sz]",
    "pets": r"\bpets?\b|\bgrooming\b|\bvet\b",
    "wedding": r"\bweddings?\b|\bbrides?\b",
    "meal planning": r"\bmeal plans?\b|\brecipes?\b|\bgrocer(?:y|ies)\b",
    "fitness": r"\bworkouts?\b|\bfitness\b|\bgym routine\b",
    "resume": r"\bresumes?\b|\bcover letters?\b|\bjob applications?\b",
    "budget": r"\bbudgets?\b|\bbudgeting\b",
    "subscription": r"\bsubscriptions?\b|\brenewals?\b",
    "study": r"\bstudy\b|\bexams?\b|\bsemester\b|\btextbooks?\b",
    "invoice": r"\binvoices?\b",
    "habit": r"\bhabits?\b",
    "event": r"\bevents?\b|\bvendors?\b",
    "home maintenance": r"\bmaintenance\b|\brepairs?\b",
    "debt": r"\bdebts?\b|\bpayoff\b",
}


def _title_case(text):
    small = {"and", "or", "for", "with", "of", "the", "a", "an", "in", "to"}
    words = str(text).split()
    return " ".join(w if (i and w.lower() in small) else (w[:1].upper() + w[1:]) for i, w in enumerate(words))


def _plain(value):
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(value or "")))
    return re.sub(r"\s+", " ", text).strip()


def first_sentence(description):
    text = _plain(description)
    match = re.match(r"(.+?[.!?])(?:\s|$)", text)
    return (match.group(1) if match else text[:160]).strip().casefold()


def _tokens(title):
    return set(re.findall(r"[a-z0-9]+", str(title).casefold())) - {"for", "and", "with", "the", "a", "an", "of"}


def title_overlap(left, right):
    a, b = _tokens(left), _tokens(right)
    return len(a & b) / max(len(a), len(b)) if a and b else 0


def _sheet_names(facts):
    sheets = facts.get("sheets") or {}
    return [n for names in (sheets.values() if isinstance(sheets, dict) else [sheets]) for n in names]


def _things(facts):
    """The thing name, with research keywords swapped in only where the files back them."""
    base = _title_case(file_facts.thing_name(facts))
    sheets = " ".join(_sheet_names(facts)).lower()
    out = [base]
    for words, repl, need in KEYWORD_SWAPS:
        if words in base.lower() and re.search(need, sheets):
            out.insert(0, re.sub(re.escape(words), repl, base, flags=re.I))
    return list(dict.fromkeys(out))


def format_word(facts):
    formats = [f for f in facts.get("formats", []) if f not in ("md", "txt")]
    if "docx" in formats and len(set(formats)) > 1:
        return "Templates"
    if "docx" in formats:
        return "Word Template"
    for f in formats:
        if f in FORMAT_WORD:
            return FORMAT_WORD[f]
    return "Template"


def candidates(facts):
    """Truthful titles, most specific first: style-qualified kit titles, then buyer + job + format, then plain."""
    buyer = _title_case(facts.get("buyer") or "")
    qual = file_facts.qualifier(facts)
    fmt = format_word(facts)
    qualified, with_buyer, plain = [], [], []
    for thing in _things(facts):
        has = set(thing.lower().split())
        tail = " ".join(w for w in fmt.split() if w.lower() not in has)
        base = f"{thing} {tail}".strip()
        if qual:
            parts = [p.strip() for p in re.split(r",\s*|\s+and\s+", thing)]
            rest = [p for p in parts if not set(p.lower().split()) <= set(qual.lower().split())]
            joined = file_facts._join(rest) if rest else thing
            qualified += [f"{qual} Kit with {joined}", f"{qual} {tail}: {joined}", f"{qual} {base}"]
        if buyer:
            with_buyer.append(f"{base} for {buyer}")
        plain.append(base)
    return [re.sub(r"\s+", " ", t).strip() for t in dict.fromkeys(qualified + with_buyer + plain)]


def wrong_words(title, facts):
    """Reasons the title names a buyer or product type the files do not back."""
    import title_truth
    reasons = []
    own = " ".join([facts.get("buyer") or "", facts.get("product_name") or ""]).lower()
    # No buyer / product name in the real files = nothing to compare with; never block on empty evidence.
    for m in (BUYER_WORDS.finditer(title) if own.strip() else ()):
        word = m.group(1).lower()
        stem = word[:-1] if word.endswith("s") else word
        if stem not in own:
            reasons.append(f"buyer word not in the pack: {m.group(1)}")
    core = file_facts.core_evidence(facts) + " " + file_facts.evidence_text(facts)
    for kind, rx in title_truth.PRODUCT_TYPES.items():
        if kind == "resume" and re.search(r"(?i)\bapplicants?\b", title) and not re.search(r"(?i)\bresumes?\b|\bcv\b|\bcover letters?\b|\bjob applications?\b", title):
            continue
        if re.search(rx, title.lower()) and not re.search(rx, core):
            reasons.append(f"title names another product type: {kind}")
    if len(title) > TITLE_MAX:
        reasons.append(f"title longer than {TITLE_MAX} characters")
    return reasons


def fit_title(title, facts, low=40):
    """Lengthen a short true title to `low`+ characters with a fact the files prove (paper sizes, tab count,
    page count); never past TITLE_MAX, never a word wrong_words rejects. Unchanged when nothing fits."""
    if not title or len(title) >= low:
        return title
    sizes = facts.get("pdf_sizes") or []
    pages = sorted(set((facts.get("pages") or {}).values()))
    extras = []
    if len(sizes) >= 2:
        extras.append(" in " + " and ".join(sizes[:2]) + " Sizes")
    if facts.get("sheet_count", 0) >= 2:
        extras.append(f" with {facts['sheet_count']} Tabs")
    if len(pages) == 1 and pages[0] >= 2:
        extras.append(f", {pages[0]} Pages")
    for extra in extras:
        longer = title + extra
        if low <= len(longer) <= TITLE_MAX and not wrong_words(longer, facts):
            return longer
    return title


def true_title(facts, taken=()):
    """The first truthful candidate that is short enough and unlike every taken title ("" = none fits)."""
    import title_safety
    for title in candidates(facts):
        if len(title) > TITLE_MAX or wrong_words(title, facts) or title_safety.title_issues(title):
            continue
        if any(title_overlap(title, other) >= 0.8 for other in taken if other):
            continue
        return title
    return ""


def uniqueness_problems(rows):
    """[(id_a, id_b, reason)] for live/ready listings sharing a title or a first sentence."""
    problems = []
    rows = [r for r in rows if r]
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if str(a.get("name", "")).strip().casefold() == str(b.get("name", "")).strip().casefold() \
                    or title_overlap(a.get("name", ""), b.get("name", "")) >= 0.8:
                problems.append((str(a.get("id")), str(b.get("id")), "same title"))
            fa, fb = first_sentence(a.get("description")), first_sentence(b.get("description"))
            if fa and fa == fb:
                problems.append((str(a.get("id")), str(b.get("id")), "same first sentence"))
    return problems


def topic_mismatch(text, facts):
    """Topics the page text is about that the files are not ([] = page matches the files).

    A topic counts when the page names it more often than it names what the files really are (or the page never
    names the files' own topic at all)."""
    page = _plain(text).lower()
    core = file_facts.core_evidence(facts)
    own = [k for k, rx in FOREIGN_TOPICS.items() if re.search(rx, core)]
    own_hits = sum(len(re.findall(FOREIGN_TOPICS[k], page)) for k in own)
    for word in re.findall(r"[a-z]{4,}", file_facts.thing_name(facts).lower()):
        own_hits += len(re.findall(r"\b" + word + r"s?\b", page))
    out = []
    for kind, rx in FOREIGN_TOPICS.items():
        if kind in own:
            continue
        hits = len(re.findall(rx, page))
        if hits and (hits >= 2 and hits >= own_hits or own_hits == 0):
            out.append(kind)
    return out


def check(title, description, facts, others=(), delivery=None):
    """All TB / TC / TD / TF (+ TI download wording) problems of one listing (reasons, [] = clean)."""
    import claim_check
    import listing_lint
    text = _plain(description)
    reasons = [f"garbled: {g}" for g in listing_lint.garble_issues(title + "\n" + text)]
    reasons += [f"claim: {r}" for _s, r in claim_check.check(text, facts)[1]]
    reasons += wrong_words(title, facts)
    reasons += [f"page talks about {t}, files are not" for t in topic_mismatch(text, facts)]
    reasons += file_facts.delivery_problems(text, delivery)
    for other in others:
        if other.get("name") and (str(other["name"]).casefold() == title.casefold() or title_overlap(title, other["name"]) >= 0.8):
            reasons.append("same title as another listing")
        if first_sentence(other.get("description")) and first_sentence(other.get("description")) == first_sentence(description):
            reasons.append("same first sentence as another listing")
    return list(dict.fromkeys(reasons))


def gate(name, description, pack_or_zip, live=(), exclude_id=None, sample=False):
    """CTH-1: TB + TC + TD (+ TF) before a NEW autolist or free sample. Returns the hold reasons ([] = go).

    A free sample's "Full version: <paid pack>" line names the paid pack, not the sample files, so it is not
    checked against the sample's facts."""
    from pathlib import Path
    target = Path(pack_or_zip)
    if target.is_dir() and not (target / file_facts.DELIVERY_ZIP).is_file():
        zips = sorted(target.glob("*.zip"))
        target = zips[0] if len(zips) == 1 else target
    try:
        facts = file_facts.read(target)
    except (OSError, ValueError, KeyError) as error:
        return [f"buyer files chadavaledu: {error}"]
    text = str(description or "")
    if sample:
        text = re.sub(r"(?is)<p>\s*Full version:.*?</p>", "", text)
    others = [r for r in live if str(r.get("id")) != str(exclude_id or "")]
    return check(str(name or ""), text, facts, others)

