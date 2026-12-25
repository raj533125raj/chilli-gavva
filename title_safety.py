"""Title and listing-claim safety before listing.

Blocks or rewrites unsafe titles/claims:
- brand/trademark words used as our product name (allowed only as "for X"/"works in X")
- medical/health claims
- "best/#1/guaranteed/income/results" hype claims
"""
from __future__ import annotations

import re

# An AI likes the hyphen that never breaks ("30\u2011page", "ATS\u2011Friendly") and spaces that never break. To our word checks these are no
# hyphen and no space at all: a false page number hid behind one (pack 250) and a name lost its first half (pack 8).
# The joiners of Hindi and Telugu letters (U+200C, U+200D) stay.
_MARKS = {0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2212: "-", 0x00A0: " ", 0x2007: " ", 0x2009: " ", 0x202F: " ",
          0x00AD: None, 0x200B: None, 0x2060: None, 0xFEFF: None}


def plain_marks(value):
    """The same text (or list, or answer of an AI) with ordinary hyphens and spaces."""
    if isinstance(value, str):
        return value.translate(_MARKS)
    if isinstance(value, dict):
        return {plain_marks(key): plain_marks(item) for key, item in value.items()}
    return [plain_marks(item) for item in value] if isinstance(value, list) else value


BRAND_WORDS = {
    "notion": "workspace",
    "canva": "design app",
    "goodnotes": "note app",
    "excel": "spreadsheet",
    "microsoft excel": "spreadsheet",
    "google sheets": "spreadsheet",
    "google docs": "online document",
    "microsoft word": "word processor",
    "word": "word processor",
    "cricut": "cutting machine",
    "disney": "cartoon",
    "etsy": "marketplace",
    "gumroad": "store",
    "payhip": "store",
    "amazon": "marketplace",
    "shopify": "store platform",
    "procreate": "drawing app",
    "photoshop": "image editor",
    "illustrator": "vector editor",
}
# CTB-1: store names are where the buyer already is; they are never a compatibility line.
STORE_BRANDS = {"gumroad", "payhip", "etsy", "amazon", "shopify", "kofi", "ko-fi", "topmate", "instamojo"}
# Apps and platforms a buyer may honestly use the files in (kept in "works in X" lines).
APP_BRANDS = ("microsoft excel", "microsoft word", "google sheets", "google docs", "google slides", "excel", "word",
              "notion", "canva", "goodnotes", "notability", "libreoffice", "numbers", "keynote", "powerpoint",
              "linkedin", "facebook", "instagram", "pinterest", "tiktok", "youtube", "twitter", "procreate",
              "photoshop", "illustrator", "cricut", "google drive", "ipad", "apple", "microsoft", "google",
              "disney", "chatgpt", "openai")

BRAND_PATTERNS = sorted(BRAND_WORDS, key=len, reverse=True)
_ALL_BRANDS = sorted(set(BRAND_PATTERNS) | set(STORE_BRANDS) | set(APP_BRANDS), key=len, reverse=True)
BRAND_RX = re.compile(r"\b(" + "|".join(re.escape(b) for b in BRAND_PATTERNS) + r")\b", re.I)
ANY_BRAND_RX = re.compile(r"\b(" + "|".join(re.escape(b) for b in _ALL_BRANDS) + r")\b", re.I)
ALLOWED_CONTEXT_RX = re.compile(
    r"(?:\b(?:for|works in|works with|compatible with|use in|use with|made for|designed for|import into)|"
    r"\bsupport links, e\.g\.)\s+"
    r"(?P<brand>" + "|".join(re.escape(b) for b in BRAND_PATTERNS) + r")\b",
    re.I,
)
# A compatibility phrase, then a short list ("Works in PDF, Google Docs, Canva, and Excel").
_COMPAT_LEAD = (r"(?:\b(?:works?|opens?|runs?|use|used|edit|edits|editable|import|imports|imported|open|print|"
                r"share|post|upload|save|export|compatible|made|designed|built|for|in|into|on|with|via|using)"
                r"(?:\s+(?:it|them|the\s+\w+|a\s+copy|each\s+file|your\s+\w+|also|easily|directly|well))?"
                r"\s+(?:in|into|with|for|on|to|via|using)?\s*|\bsupport links, e\.g\.\s+|\be\.g\.\s+|\bsuch as\s+|\blike\s+)")
_LIST_ITEM = r"(?:[\w.()+-]+(?:\s+[\w.()+-]+){0,3})"
COMPAT_BEFORE_RX = re.compile(_COMPAT_LEAD + r"(?:" + _LIST_ITEM + r"\s*(?:,|/|,?\s+(?:and|or))\s*){0,6}$", re.I)
# Words that make a brand OUR product name ("Excel Budget Template", "the GoodNotes planner").
PRODUCT_NOUNS = (r"templates?|planners?|trackers?|spreadsheets?|sheets?|workbooks?|dashboards?|kits?|bundles?|"
                 r"packs?|resumes?|journals?|calendars?|organi[sz]ers?|systems?|toolkits?|budgets?|logs?|"
                 r"checklists?|stickers?|printables?|worksheets?|notebooks?|covers?|designs?")
_FILE_FORMAT_AFTER = {"excel": r"workbooks?|files?|format", "microsoft excel": r"workbooks?|files?|format",
                      "word": r"documents?|files?|format", "microsoft word": r"documents?|files?|format"}
_PRODUCT_AFTER_RX = re.compile(r"^\s+(?:[A-Za-z-]+\s+){0,2}(?:" + PRODUCT_NOUNS + r")\b", re.I)
_STORE_ALT = "|".join(re.escape(b) for b in sorted(STORE_BRANDS, key=len, reverse=True))
_STORE_PHRASE_RX = re.compile(
    r"\s*\b(?:on|from|via|through|at|in)\s+(?:the\s+)?(?:" + _STORE_ALT + r")"
    r"(?:\s*(?:,|,?\s+and|,?\s+or|/)\s*(?:" + _STORE_ALT + r"))*"
    r"\b(?!\s+(?:receipt|library|account|page|profile|store|shop|product|email|download)s?\b)", re.I)


def _is_brand_match(m):
    """'Word' is a brand only with a capital W (never 'a 500-word bio')."""
    if m.group(1).lower() != "word":
        return True
    # S1-A-2: "Word Count Log" is a writer's own tab, not the app; removing "Word" parked a finished pack.
    return m.group(1) == "Word" and not re.match(r"(?i)[ -](?:counts?|goals?)\b",
                                                 m.string[m.end():m.end() + 12])


def brand_role(text, m):
    """'compat' (honest 'works in X' line), 'store' (store name), 'product' (OUR product name) or 'other'."""
    brand = m.group(1).lower()
    if brand in STORE_BRANDS:
        return "store"
    before = text[max(0, m.start() - 120):m.start()]
    before = re.split(r"[.!?:;\n]\s", before)[-1]
    if _FILE_FORMAT_AFTER.get(brand) and re.match(r"\s+(?:" + _FILE_FORMAT_AFTER[brand] + r")\b",
                                                  text[m.end():m.end() + 20], re.I):
        return "compat"      # "the Excel workbook" / "Word document" names the file format, not our product
    if _PRODUCT_AFTER_RX.match(text[m.end():m.end() + 40]):
        # "for Notion users" / "Templates for LinkedIn profiles" describe the buyer's app, not our name.
        if re.search(r"\b(?:for|in|with|into|on)\s+$", before, re.I) and not re.search(r"^\s+(?:" + PRODUCT_NOUNS + r")\b", text[m.end():m.end() + 30], re.I):
            return "compat"
        if re.search(r"\b(?:for|works in|works with|compatible with|import into|open in|opens in|use in|use with)\s+$", before, re.I):
            return "compat"
        return "product"
    if COMPAT_BEFORE_RX.search(before):
        return "compat"
    return "other"


def tidy(text, before=""):
    """Close the gaps a removal can leave: ', ,', 'for ,', '( )', double spaces, a dangling 'and'. before = the text as it was: a comma
    that stood there from the start stays ("a simple page to fill in, not another app")."""
    out = str(text or "")
    out = re.sub(r"\(\s*\)|\[\s*\]", "", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"(?:\s*,){2,}", ",", out)
    out = re.sub(r"\b(for|in|on|with|from|into|via|and|or)\s*,\s*(?=(\S*))", lambda m: m.group(0) if before and m.group(0) + m.group(2) in before
                 else m.group(1) + " ", out, flags=re.I)
    out = re.sub(r",\s*(and|or)\s*([.;:!?]|$)", r"\2", out, flags=re.I | re.M)
    out = re.sub(r"[ \t]+([,.;:!?])(?=\s|$)", r"\1", out)     # never ".xlsx" / ".pdf" extensions
    out = re.sub(r",(?=[.;:!?])", "", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out.strip()


# "an" stays right before a silent h and before letters that are said as words (an XLSX, an MP3).
_AN_OK = r"(?:hour|honest|honou?r|heir|html|xlsx|xml|svg|rsvp|sms|mp3|nda)"


def fix_known_swaps(text):
    """S1-D: repair the broken wording an earlier word cleaner left in listing files ("an job tracker",
    "Opens in Microsoft spreadsheet", "document editor processor", "import a copy into a spreadsheet file")."""
    out = str(text or "")
    out = re.sub(r"\b(a)n(\s+)(?!" + _AN_OK + r"\w*)(?=[bcdfghjklmnpqrstvwxyz][a-z]{2,})", r"\1\2", out, flags=0)
    out = re.sub(r"\bdocument editor processor(s?)\b", r"word processor\1", out, flags=re.I)
    out = re.sub(r",? or import a copy into (?:a )?spreadsheet(?: \(\.xlsx\))?(?: file)?"
                 r"(?: and check the layout(?: and formulas)?(?: after import)?)?", "", out, flags=re.I)
    return re.sub(r"\bMicrosoft spreadsheet\b", "Microsoft Excel", out, flags=re.I)


def clean_brand_text(text):
    """CTB-1: buyer text keeps honest compatibility lines ("Works in Microsoft Word", "Open in Google Sheets");
    a brand is removed only where it is OUR product name, a store name becomes nothing (the buyer is already
    in the store), and a removal never leaves an empty slot."""
    out = _STORE_PHRASE_RX.sub(lambda m: "", str(text or ""))
    pieces, last = [], 0
    for m in ANY_BRAND_RX.finditer(out):
        if not _is_brand_match(m):
            continue
        role = brand_role(out, m)
        if role in ("compat", "other"):
            continue
        brand = m.group(1).lower()
        if role == "store":
            nxt = out[m.end():m.end() + 12]
            repl = "" if re.match(r"\s+(?:receipt|library|account|page|profile|store|shop|product|email|download)", nxt, re.I) else "the store"
        else:
            repl = ""
        before = out[last:m.start()]
        if not repl:   # S1-D: "an Excel job tracker" -> "a job tracker", never "an job tracker"
            before = re.sub(r"\b([Aa])n(\s+)$", r"\1\2", before) if re.match(
                r"\s*(?!" + _AN_OK + r")[bcdfghjklmnpqrstvwxyz]", out[m.end():], re.I) else before
        pieces.append(before)
        pieces.append(repl)
        last = m.end()
    pieces.append(out[last:])
    out = "".join(pieces)
    out = re.sub(r"\b(the|your|a)n?\s+the store\b", r"\1 store", out, flags=re.I)
    return tidy(out, str(text or ""))


def _negated(text, start):
    """'does not guarantee', 'is not medical advice', 'no cure': an honest negation, never cut."""
    # "is not a treatment or medical advice": the "or" carries the "not" on to the second thing.
    return bool(re.search(r"\b(?:not|no|never|nor|without|cannot|can't|won't|doesn't|isn't|don't|n't)\s+(?:(?:[\w-]+\s+){1,3}or\s+)?(?:[\w-]+\s+){0,2}$",
                          text[max(0, start - 40):start], re.I))


MEDICAL_RX = re.compile(
    r"\b(?:cure|treat|treatment|therapy|therapist|diagnos\w*|medical advice|heal\w*|disease|illness|symptom\w*|"
    r"depression|anxiety disorder|adhd diagnosis|clinical|prescri\w*)\b",
    re.I,
)
HYPE_RX = re.compile(r"\b(?:best|#1|number one|guaranteed|guarantee|surefire|instant results|income|earn money|make money|get rich)\b", re.I)
# In a page text "income" is a tab to write into ("Income Log") or the thing to plan ("an irregular income budget"); only the promise goes.
HYPE_TEXT_RX = re.compile(HYPE_RX.pattern.replace("income|", r"(?:passive|extra|easy|fast|quick|more|steady|side|guaranteed|unlimited) income|"), re.I)

# Claims that are often not provable by the files; remove when not evidenced.
UNPROVEN_RX = re.compile(
    r"\b(?:charts?|graphs?|mrr tracker|currencyrates? tab|stickers?|hyperlinked tabs?|automatic sync|ai[- ]powered)\b",
    re.I,
)


def _allowed_brand_spans(text):
    spans = []
    for m in ALLOWED_CONTEXT_RX.finditer(text or ""):
        start = m.start("brand")
        end = m.end("brand")
        spans.append((start, end))
    return spans


def _is_allowed_brand(match, text):
    for start, end in _allowed_brand_spans(text):
        if match.start() >= start and match.end() <= end:
            return True
    return False


# R1-F-1: "Budget spreadsheet Spreadsheet", "Planner Planners": the same word twice in a row (any case, plural too).
DOUBLED_RX = re.compile(r"\b(?!bye\b|knock\b)([A-Za-z]{3,})(s?)((?:[ \t\-/|:,&]+)\1s?\b)+", re.I)


def doubled_words(text):
    """['spreadsheet Spreadsheet'] for a word repeated back to back; [] when the title reads clean."""
    return [m.group(0) for m in DOUBLED_RX.finditer(str(text or ""))]


def drop_doubled(text):
    """Keep one of the doubled words, in the later spelling when only that one starts with a capital."""
    def one(m):
        words = re.findall(r"[A-Za-z]+", m.group(0))
        return next((w for w in words if w[:1].isupper()), words[0])
    return DOUBLED_RX.sub(one, str(text or ""))


def title_issues(title):
    issues = []
    text = str(title or "")
    for m in BRAND_RX.finditer(text):
        if _is_brand_match(m) and not _is_allowed_brand(m, text):
            issues.append(f"brand name used as product name: {m.group(1)}")
    if MEDICAL_RX.search(text):
        issues.append("medical/health claim")
    if HYPE_RX.search(text):
        issues.append("hype/guaranteed claim")
    if condition_words(text):
        issues.append("condition word as a promise (neutral wording only)")
    if doubled_words(text):
        issues.append("doubled word: " + doubled_words(text)[0])
    return issues


def rewrite_title(title):
    text = str(title or "")
    # Remove disallowed brand uses outside "for X" contexts. A brand naming our product is dropped
    # ("Notion Budget Planner" -> "Budget Planner"); any other use gets a plain word.
    spans = _allowed_brand_spans(text)
    def repl(m):
        if not _is_brand_match(m):
            return m.group(0)
        for start, end in spans:
            if m.start() >= start and m.end() <= end:
                return m.group(0)
        if _PRODUCT_AFTER_RX.match(text[m.end():m.end() + 40]):
            return ""
        return BRAND_WORDS.get(m.group(1).lower(), "")
    text = BRAND_RX.sub(repl, text)
    text = neutral_condition(text)
    text = MEDICAL_RX.sub("", text)
    text = HYPE_RX.sub("", text)
    text = tidy(re.sub(r"\s{2,}", " ", text)).strip(" -:|,")
    return drop_doubled(text)


def sanitize_title(title):
    issues = title_issues(title)
    if not issues:
        return str(title or "").strip(), []
    rewritten = rewrite_title(title)
    remaining = title_issues(rewritten)
    if remaining or len(rewritten) < 8:
        return "", issues + remaining
    return rewritten, issues


# Lead ADD-ON (9 Dec): a condition word used as a promise or target ("designed specifically for ADHD learners",
# "ADHD Planner", file "adhd-student-planner.pdf") reads as a medical claim. Neutral wording only; an honest
# negation ("not a treatment for ADHD") stays.
CONDITION = (r"adhd|add/adhd|autism|autistic|asperger'?s?|dyslexi[ac]|dyspraxi[ac]|ocd|ptsd|bipolar|"
             r"neurodivergent|neurodiverse|executive dysfunction")
_COND = r"(?:" + CONDITION + r")(?:\s*(?:and|or|/|,|&)\s*(?:" + CONDITION + r"))*"
CONDITION_RX = re.compile(r"\b" + _COND + r"\b", re.I)
_COND_FRIENDLY = re.compile(r"\b" + _COND + r"[- ](?:friendly|focused|brains?|minds?)\b", re.I)
_COND_BEFORE_FOCUS = re.compile(r"\b" + _COND + r"[- ]+(?=focus\b)", re.I)
_COND_BEFORE_NOUN = re.compile(r"\b" + _COND + r"[- ]+(?=(?:" + PRODUCT_NOUNS + r"|printables?|daily|weekly|routine)\b)", re.I)
_COND_TRAILING = re.compile(r"[ \t]+(?:for|with)[ \t]+(?:people[ \t]+with[ \t]+)?" + _COND + r"\b(?=[ \t]*(?:[.,;:!?)\n|-]|$))", re.I)
_COND_PEOPLE = re.compile(r"\b(?:people|adults|students|learners|kids|children|teens)[ \t]+with[ \t]+" + _COND + r"\b", re.I)
_COND_BEFORE_WORD = re.compile(r"\b" + _COND + r"[- ]+(?=[A-Za-z])", re.I)


def _cond_negated(text, start):
    """'not a treatment for ADHD', 'no ADHD claims': a negation earlier in the same sentence keeps the words."""
    return bool(re.search(r"\b(?:not|no|never|without|nor|cannot|isn't|doesn't|don't|n't)\b[^.!?\n]{0,40}$",
                          text[max(0, start - 60):start], re.I))


def neutral_condition(text):
    """'ADHD Planner' -> 'Focus Planner', 'for ADHD adults' -> 'for adults', 'ADHD-friendly' -> 'simple',
    'daily planner for ADHD' -> 'daily planner'. Negated uses stay; tidy() closes the gaps."""
    src = str(text or "")
    out = src

    def at_start(pos):
        return not out[:pos].strip() or bool(re.search(r"[.!?\n]\s*$", out[:pos]))

    def sub(rx, make):
        nonlocal out
        out = rx.sub(lambda m: m.group(0) if _cond_negated(out, m.start() + CONDITION_RX.search(m.group(0)).start())
                     else make(m), out)

    def word(w, m):
        title_case = at_start(m.start()) or (m.group(0)[:1].isupper() and m.group(0)[1:2].isupper()
                                             and bool(re.search(r"\b[A-Z][a-z]+\b", out[m.end():m.end() + 20])))
        return w.capitalize() if title_case else w

    sub(_COND_FRIENDLY, lambda m: word("simple", m))
    sub(_COND_PEOPLE, lambda m: m.group(0).split()[0])
    sub(_COND_TRAILING, lambda m: "")
    sub(_COND_BEFORE_FOCUS, lambda m: "")
    # R1-F-1: "ADHD Daily Focus System" -> "Daily Focus System", not "Focus Daily Focus System".
    sub(_COND_BEFORE_NOUN, lambda m: "" if re.match(r"[^.!?\n]{0,40}\bfocus\b", out[m.end():], re.I)
        else word("focus", m) + " ")
    sub(_COND_BEFORE_WORD, lambda m: "")
    if out == src:
        return out
    out = re.sub(r"\b([Aa])n ((?:simple|focus|Simple|Focus)\b)", r"\1 \2", out)
    if src[:1].isupper():
        out = re.sub(r"^(\s*)([a-z])", lambda m: m.group(1) + m.group(2).upper(), out)
    return tidy(out, src)


_FILE_NAME = re.compile(r"(?i)(?<![\w.])\w[\w-]*(?:\.[\w-]+)*\.(?:pdf|xlsx|xls|docx|csv|md|txt|zip|png|jpe?g|html|ics|epub)\b")
_FILE_NAME_TAIL = re.compile(r"[\w-]*\.(?:pdf|xlsx|xls|docx|csv|md|txt|zip|png|jpe?g)\b", re.I)


def condition_words(text, files=False):
    """Condition words still used as a promise / target (not negated). A file name ('adhd-planner.pdf') is
    reported only with files=True (the new-listing gate asks for a rename)."""
    text = str(text or "")
    found = []
    for m in CONDITION_RX.finditer(text):
        in_file = bool(_FILE_NAME_TAIL.match(text, m.end())) or bool(re.match(r"[\w-]*\.\w{2,4}\b", text[m.end():]))
        if _cond_negated(text, m.start()) or (in_file and not files):
            continue
        found.append(m.group(0))
    return found


def _drop_unless_negated(rx, text):
    return rx.sub(lambda m: m.group(0) if _negated(text, m.start()) else "", text)


def _sentences(text):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text)


def sanitize_claim_text(text, *, evidence=None):
    """Remove markdown noise and unsupported claims from listing text.

    CTB-1: honest compatibility lines stay, a brand goes only where it is our product name, an honest
    negation ("does not guarantee interviews") is never cut, and an unproven claim takes its whole sentence
    with it instead of leaving a broken one ("line chart summaries" -> "line summaries")."""
    out = str(text or "")
    names = []

    def keep(match):          # "freelancers-irregular-income-budget.xlsx" is the name of a real file: no word of it may go
        names.append(match.group(0))
        return f"\x02{len(names) - 1}\x03"
    out = _FILE_NAME.sub(keep, out)
    out = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", out)
    out = re.sub(r"\*([^*\n]+)\*", r"\1", out)
    out = re.sub(r"`([^`]+)`", r"\1", out)
    out = clean_brand_text(out) if "\n" not in out else "\n".join(clean_brand_text(line) for line in out.split("\n"))
    out = "\n".join(neutral_condition(line) for line in out.split("\n"))
    out = _drop_unless_negated(MEDICAL_RX, out)
    out = _drop_unless_negated(HYPE_TEXT_RX, out)
    evidence_text = re.sub(r"[^a-z0-9]+", "", " ".join(str(x).lower() for x in (evidence or [])))
    if evidence:
        def proven(claim):
            token = re.sub(r"[^a-z0-9]+", "", claim.lower())
            return bool(token) and token in evidence_text
        kept_lines = []
        for line in out.split("\n"):
            kept = [sentence for sentence in _sentences(line)
                    if all(proven(m.group(0)) for m in UNPROVEN_RX.finditer(sentence))]
            kept_lines.append(" ".join(kept))
        out = "\n".join(kept_lines)
    out = "\n".join(tidy(line, str(text or "")) for line in out.split("\n"))
    out = re.sub(r"\n{3,}", "\n\n", out)
    return re.sub(r"\x02(\d+)\x03", lambda match: names[int(match.group(1))], out).strip()
