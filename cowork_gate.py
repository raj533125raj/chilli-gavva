"""CC-BIG-10: the truth gate for UNTRUSTED Cowork draft text (articles, FAQ answers, sample notes, pins, shorts).

Every Cowork sentence is a draft. A sentence is dropped (whole) when it has:
  - garbled text (CC-BIG-9 garble lint),
  - a condition word used as a promise (ADHD etc.), medical words, or a risky promise (income, jobs, cure, ...),
  - a money amount or currency sign, or anything that looks like a secret,
  - an off-limits topic for this project (food/recipes, fisheries),
  - a claim the pack's real files do not back (CC-BIG-9 claim check: counts, formats, tabs, bonuses, service
    promises), when the text talks about a product (facts given).
Titles must also pass title safety (brand as product name, medical words, condition words).

    sentences(text)              -> list of sentences / bullet lines
    sentence_problems(sentence)  -> reasons ([] = fine), without file facts
    clean(text, facts=None)      -> (kept text, [(sentence, reason)]) ; whole sentences are removed
    title_problems(title)        -> reasons ([] = fine)
"""
import re

RISKY = re.compile(
    r"\b(?:guarantee[sd]?|get hired|land (?:a|your) (?:dream )?job|job offers?|passive income|get rich|"
    r"make money fast|earn (?:money|more|extra|\$)|risk[- ]free|100% results|cures?|heals?|treats? adhd|"
    r"diagnos[ie]s|weight loss|lose weight|debt[- ]free in|financial advice from us)\b", re.I)
OFF_LIMITS = re.compile(r"\b(?:recipes?|cooking|meal prep|fish(?:es|ery|eries|ing)?|shrimp|prawns?|aquaculture)\b", re.I)
MONEY = re.compile(r"[$€£₹¥]|\b(?:usd|inr|eur|gbp|rs\.?)\s*\d|\d\s*(?:usd|inr|eur|gbp|dollars?|rupees?)\b", re.I)


def sentences(text):
    """Sentences of the text; bullet / numbered lines stay whole."""
    out = []
    for line in str(text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.match(r"(?:[-*•]|\d+[.)])\s", line):
            out.append(line)
        else:
            out += [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[*])", line) if s.strip()]
    return out


def _plain(text):
    """Markdown link text and emphasis only (the URL is checked elsewhere)."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", str(text or ""))
    return re.sub(r"[*_`]+", "", text)


def sentence_problems(sentence):
    """Reasons one sentence must not be used ([] = fine). No file facts needed."""
    import listing_lint
    import secret_guard
    import title_safety
    text = _plain(sentence)
    reasons = []
    if listing_lint.garble_issues(text):
        reasons.append("garbled")
    words = title_safety.condition_words(text)
    if words:
        reasons.append("condition word as a promise: " + words[0])
    if title_safety.MEDICAL_RX.search(text):
        reasons.append("medical words")
    match = RISKY.search(text)
    if match and not re.search(r"\b(?:not|no|never|does not|doesn't|cannot|can't|without)\b[^.]{0,60}" +
                                re.escape(match.group(0)), text, re.I):
        reasons.append("promise: " + match.group(0))
    if MONEY.search(text):
        reasons.append("money amount")
    if OFF_LIMITS.search(text):
        reasons.append("off-limits topic")
    if secret_guard.scan_text(text):
        reasons.append("private data")
    return reasons


def clean(text, facts=None, policy=None):
    """(kept text, removed [(sentence, reason)]). Line structure (headings, bullets, blank lines) is kept;
    a sentence is removed whole. With file facts, the CC-BIG-9 claim check runs on what is left."""
    removed, lines = [], []
    for raw in str(text or "").split("\n"):
        if not raw.strip() or raw.lstrip().startswith("#"):
            if raw.lstrip().startswith("#"):
                bad = sentence_problems(raw.lstrip("# "))
                if bad:
                    removed.append((raw.strip(), bad[0]))
                    continue
            lines.append(raw)
            continue
        kept = []
        for sentence in sentences(raw):
            bad = sentence_problems(sentence)
            if bad:
                removed.append((sentence, bad[0]))
            else:
                kept.append(sentence)
        if kept:
            lines.append(" ".join(kept))
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    if facts is not None:
        import claim_check
        out, gone = claim_check.check(out, facts, policy)
        removed += gone
    return out, removed


def title_problems(title):
    import title_safety
    reasons = list(title_safety.title_issues(title)) + sentence_problems(title)
    return list(dict.fromkeys(reasons))
