"""Title and listing-claim safety before listing.

Blocks or rewrites unsafe titles/claims:
- brand/trademark words used as our product name (allowed only as "for X"/"works in X")
- medical/health claims
- "best/#1/guaranteed/income/results" hype claims
"""
from __future__ import annotations

import re

BRAND_WORDS = {
    "notion": "workspace",
    "canva": "design app",
    "goodnotes": "note app",
    "excel": "spreadsheet",
    "google sheets": "spreadsheet",
    "microsoft word": "document editor",
    "word": "document editor",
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

BRAND_PATTERNS = sorted(BRAND_WORDS, key=len, reverse=True)
BRAND_RX = re.compile(r"\b(" + "|".join(re.escape(b) for b in BRAND_PATTERNS) + r")\b", re.I)
ALLOWED_CONTEXT_RX = re.compile(
    r"(?:\b(?:for|works in|works with|compatible with|use in|use with|made for|designed for|import into)|"
    r"\bsupport links, e\.g\.)\s+"
    r"(?P<brand>" + "|".join(re.escape(b) for b in BRAND_PATTERNS) + r")\b",
    re.I,
)

MEDICAL_RX = re.compile(
    r"\b(?:cure|treat|treatment|therapy|therapist|diagnos\w*|medical advice|heal\w*|disease|illness|symptom\w*|"
    r"depression|anxiety disorder|adhd diagnosis|clinical|prescri\w*)\b",
    re.I,
)
HYPE_RX = re.compile(r"\b(?:best|#1|number one|guaranteed|guarantee|surefire|instant results|income|earn money|make money|get rich)\b", re.I)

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


def title_issues(title):
    issues = []
    text = str(title or "")
    for m in BRAND_RX.finditer(text):
        if not _is_allowed_brand(m, text):
            issues.append(f"brand name used as product name: {m.group(1)}")
    if MEDICAL_RX.search(text):
        issues.append("medical/health claim")
    if HYPE_RX.search(text):
        issues.append("hype/guaranteed claim")
    return issues


def rewrite_title(title):
    text = str(title or "")
    # Remove disallowed brand uses outside "for X" contexts.
    spans = _allowed_brand_spans(text)
    def repl(m):
        for start, end in spans:
            if m.start() >= start and m.end() <= end:
                return m.group(0)
        return BRAND_WORDS.get(m.group(1).lower(), "")
    text = BRAND_RX.sub(repl, text)
    text = MEDICAL_RX.sub("", text)
    text = HYPE_RX.sub("", text)
    text = re.sub(r"\s{2,}", " ", text).strip(" -:|,")
    return text


def sanitize_title(title):
    issues = title_issues(title)
    if not issues:
        return str(title or "").strip(), []
    rewritten = rewrite_title(title)
    remaining = title_issues(rewritten)
    if remaining or len(rewritten) < 8:
        return "", issues + remaining
    return rewritten, issues


def sanitize_claim_text(text, *, evidence=None):
    """Remove markdown noise and unsupported claims from listing text."""
    out = str(text or "")
    out = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", out)
    out = re.sub(r"\*([^*\n]+)\*", r"\1", out)
    out = re.sub(r"`([^`]+)`", r"\1", out)
    # Strip brand-as-product-name mentions except allowed context.
    spans = _allowed_brand_spans(out)
    def repl(m):
        for start, end in spans:
            if m.start() >= start and m.end() <= end:
                return m.group(0)
        return BRAND_WORDS.get(m.group(1).lower(), "")
    out = BRAND_RX.sub(repl, out)
    out = MEDICAL_RX.sub("", out)
    out = HYPE_RX.sub("", out)
    evidence_text = " ".join(str(x).lower() for x in (evidence or []))
    if evidence:
        def claim_repl(m):
            claim = m.group(0).lower()
            # keep claim only if an evidence token appears
            token = re.sub(r"[^a-z0-9]+", "", claim)
            if token and token in re.sub(r"[^a-z0-9]+", "", evidence_text):
                return m.group(0)
            return ""
        out = UNPROVEN_RX.sub(claim_repl, out)
    out = re.sub(r"\s{2,}", " ", out)
    out = re.sub(r"\s+([,.;:])", r"\1", out)
    return out.strip()
