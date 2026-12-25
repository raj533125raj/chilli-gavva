"""title_tournament.py — COD-1 Best title wins.

Before a pack is listed: 5 title candidates (rules, plus AI ideas when an AI is available) are scored with
the robot's own checks, and the best one becomes Title A (the listed title), the second the Day-7 Title B
(the sell-test swap). Every score is kept in a PRIVATE log (DB table title_tournament), never in public text.

A candidate is OUT (score 0) when:
  * Kilo's title_safety finds a brand, medical or hype word (also checked: keyword_bank brand/money and
    medical words in every form: treats, healing, therapy ...),
  * the BIG-14 rules (draft_titles.title_reasons) fail: no buyer, no concrete job or no format,
  * the buyer check rule fails (buyer_check.short_title: at most 6 words, buyer + product term).
Points for a candidate that is in:
  * search terms from the keyword bank (the pack's own tags/title terms + the product type's tags): +12 per
    multi-word term, +4 per single word, at most 48,
  * length: 25-60 characters +10, else +0,
  * the format word near the start (first 4 words) +6, the buyer as the first word +6.
Ties: shorter title first, then alphabetical (deterministic).
"""
import datetime as dt
import json
import re
import sqlite3
from pathlib import Path

import guardrails

N_CANDIDATES = 5
_HYPE = re.compile(r"(?i)\b(?:ultimate|best|#1|number one|guaranteed?|perfect|amazing|life[- ]changing|"
                   r"instant results?|income|earn|money[- ]making|viral|secret)\b")
# Medical words in every grammar form (title_safety.MEDICAL_RX matches base forms only, e.g. "treat").
_MEDICAL = re.compile(r"(?i)\b(?:cur(?:e|es|ed|ing)|treat(?:s|ed|ing|ment)?|heal(?:s|ed|ing)?|therap\w*|"
                      r"anxiety|depression|diagnos\w*|symptoms?|medical|clinical|disorders?|illness|disease)\b")


def connect(db_path=None):
    conn = sqlite3.connect(str(db_path or guardrails.DB_PATH))
    conn.execute("CREATE TABLE IF NOT EXISTS title_tournament (aid INTEGER PRIMARY KEY, ts TEXT, a TEXT, b TEXT, "
                 "scores TEXT)")
    return conn


def _title_case(text):
    small = {"and", "for", "of", "with", "to", "in", "the", "a"}
    words = str(text).split()
    return " ".join(w if (w.isupper() and len(w) > 1) or (i and w.lower() in small) else w[:1].upper() + w[1:]
                    for i, w in enumerate(words))


def _clean(text):
    import title_safety
    text = re.sub(r"[\"'`*#]+", "", title_safety.plain_marks(str(text or "")))
    text = re.sub(r"\s+", " ", text).strip(" -:.,")
    return text


def bank_terms(pack, kind):
    """The keyword bank for one pack: its own listing terms + the product type's store tags."""
    import keyword_bank
    import store_kits
    terms = set()
    try:
        terms |= set(keyword_bank.extract_pack_terms(Path(pack)))
    except Exception:
        pass
    for tag in store_kits.GUMROAD_TYPES.get(kind, store_kits.GUMROAD_TYPES["digital_pack"])["tags"]:
        clean = keyword_bank.clean_term(tag)
        if clean and not keyword_bank.contains_brand_or_money(clean):
            terms.add(clean)
    return {t for t in terms if 3 <= len(t) <= 40}


FORMAT_WORD = {"sheets": "Spreadsheet", "biz_sheets": "Workbook", "resume": "Template Pack",
               "notion": "Workspace Template", "digital_planner": "Tablet PDF", "debt_payoff": "Spreadsheet",
               "couples_budget": "Spreadsheet", "freelance_budget": "Spreadsheet", "sinking_funds": "Spreadsheet"}


def rule_candidates(pack, kind, base_title=""):
    """At least 5 distinct rule-made titles: buyer + product keyword (+ job word / format) variants."""
    import buyer_check
    import draft_titles
    import selltest_listings
    staged, buyer = buyer_check.title_choice(pack, kind)
    keyword = selltest_listings.PROFILES.get(kind, ("Digital Pack",))[0]
    fmt = FORMAT_WORD.get(kind, "Printable PDF")
    jobs = [m.group(0).title() for m in draft_titles.JOB.finditer(f"{staged} {base_title}")
            if m.group(0).lower() not in keyword.lower() and not draft_titles.BUYER.fullmatch(m.group(0))]
    job = jobs[0] if jobs else ""
    import title_truth   # CSB-1: titles from the pack's real core noun come first
    truthful = title_truth.candidates(pack, fmt, buyer)
    found = [base_title] + truthful + [staged,
             f"{buyer} {keyword} Template",
             f"{buyer} {keyword} {fmt}" if fmt.split()[-1].lower() not in keyword.lower() else "",
             f"{buyer} {keyword}",
             f"{buyer} {job} {keyword}" if job else "",
             f"{keyword} for {buyer}",
             # S1-C-1: "Resume Template Pack for Job Seekers", never "Resume Bundle Template Pack"
             f"{re.sub(r'(?i) (?:bundle|pack|kit|set)$', '', keyword)} {fmt} for {buyer}",
             f"{buyer} {job} {keyword} {fmt}" if job else "",
             f"{buyer} {job} {keyword} Template" if job else "",
             f"{buyer} {keyword} Pack"]
    if kind == "digital_planner":
        found.insert(2, f"{buyer} Hyperlinked {keyword}")
    import listing_truth   # S1-A-2: also in the order a person writes ("... for Writers")
    found = [_title_case(_clean(t)) for t in found]
    return [t for t in dict.fromkeys(found[:1] + [listing_truth.natural_title(t) for t in found] + found[1:]) if t]


def ai_candidates(llm, kind, base_title, buyer, keyword, n=3):
    """Titles suggested by the AI (when one is available); every one is still scored by the rules."""
    if llm is None:
        return []
    prompt = (f"Write {n} different product titles for a digital download. Product: {keyword}. Buyer: {buyer}. "
              f"Current title: {base_title}. Each title: at most 8 words, names the product and its "
              f"format first and ends with 'for {buyer}', the way a person writes it, "
              "no brand names, no health claims, no hype words. One title per line, nothing else.")
    try:
        try:
            reply = llm(prompt, size="small")
        except TypeError:
            reply = llm(prompt)
    except Exception:
        return []
    out = []
    for line in str(reply or "").splitlines():
        line = _clean(re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line))
        if 10 <= len(line) <= 80:
            out.append(_title_case(line))
    return out[:n]


def _names_buyer(title, buyer):
    import listing_truth
    stem = listing_truth.BUYER_STEMS.get(buyer.casefold(), re.escape(buyer.casefold()))
    return bool(re.search(r"\b(?:" + stem + r")", title.casefold()))


def score(title, pack, kind, buyer, terms):
    """(points, reasons). points 0 = out."""
    import buyer_check
    import draft_titles
    import keyword_bank
    import title_safety
    reasons = []
    reasons += title_safety.title_issues(title)
    if keyword_bank.contains_brand_or_money(title):
        reasons.append("brand or amount")
    if _HYPE.search(title):
        reasons.append("hype word")
    if _MEDICAL.search(title):
        reasons.append("medical word")
    reasons += draft_titles.title_reasons(title, f"BUYER: {buyer}")
    import title_truth
    truth = title_truth.truth_reasons(title, pack)
    reasons += truth
    import listing_truth   # S1-A-2: a title the listing gate refuses must not win (finished packs were held for it)
    reasons += listing_truth.title_shape(title)
    if title_truth.core_nouns(pack):
        # CSB-1: the real core noun replaces the store type's keyword (a 'resume' type pack of social media
        # templates must not need the word Resume); still buyer + product in at most 6 words.
        # S1-C-1: the small word "for" of the natural order is not one of the six.
        if len([w for w in re.findall(r"[\w'-]+", title) if w.lower() != "for"]) > 6 or not _names_buyer(title, buyer):
            reasons.append("buyer check: buyer + product in 6 words")
    elif not buyer_check.short_title(title, kind, buyer):
        reasons.append("buyer check: buyer + product in 6 words")
    if reasons:
        return 0, list(dict.fromkeys(reasons))
    low = title.lower()
    words = low.split()
    points = 0
    hits = sorted(t for t in terms if re.search(r"\b" + re.escape(t) + r"\b", low))
    points += min(48, sum(12 if " " in t else 4 for t in hits))
    points += 10 if 25 <= len(title) <= 60 else 0
    import draft_titles as dtl
    if any(dtl.FORMAT.fullmatch(w) for w in re.findall(r"[a-z]+", " ".join(words[:4]))):
        points += 6
    if low.endswith(" for " + buyer.lower()) or words and words[0].rstrip("s") == buyer.lower().rstrip("s"):
        points += 6
    return max(1, points), [f"terms: {', '.join(hits[:5])}" if hits else "no bank terms"]


def cowork_picks(pack, aid, excluded_titles=()):
    """Gated cowork short titles for this pack ([] when none pass or the files cannot be read)."""
    try:
        import file_facts
        import title_options
        return title_options.gated(int(aid), file_facts.read(pack), [t for t in excluded_titles if t])
    except (OSError, ValueError, KeyError, TypeError, ImportError):
        return []


def _own_title(pack, kind, buyer, terms, excluded_titles=()):
    """The pack's own full name in natural order (<= 60 characters), else the title made from its real files, when every
    other title rule passes it. Without the second one a cut name won ("Daily Busy Adults Planner" for the 2027 daily and
    weekly planner, "Stock Kirana Shop Spreadsheet") and the daily repair had to change the live page the next day."""
    import file_facts
    import listing_truth
    taken = [str(t) for t in excluded_titles if t]
    try:
        facts = file_facts.read(pack)
        made = listing_truth.true_titles(facts, taken)
    except (OSError, ValueError, KeyError):
        return None
    rows = [((facts.get("written") or {}).get("title"), listing_truth.TITLE_MAX, "own name, written by hand")]
    rows += [(listing_truth.natural_title(listing_truth.full_name(facts)), 60, "own full name, truth-gated")]
    rows += [(title, longest, "own files, truth-gated") for longest in (60, listing_truth.TITLE_MAX) for title in made]
    for title, longest, why in rows:
        if not title or len(title) > longest or listing_truth.wrong_words(title, facts) \
                or title.casefold() in {t.casefold() for t in taken}:
            continue
        reasons = [r for r in score(title, pack, kind, buyer, terms)[1] if r != "buyer check: buyer + product in 6 words"
                   and not r.startswith(("terms:", "no bank terms"))]
        if not reasons:
            return {"title": title, "points": 99, "reasons": [why]}
    return None


def run(pack, kind, aid, base_title="", db_path=None, llm=None, now=None, excluded_titles=()):
    """Score 5 candidates; return {'A', 'B', 'scores': [{title, points, reasons}]} and log it privately.
    A is None when no candidate passes (the caller keeps its own checked title)."""
    import buyer_check
    import selltest_listings
    import title_truth
    from listing_truth import natural_title
    pack = Path(pack)
    staged, buyer = buyer_check.title_choice(pack, kind)
    keyword = selltest_listings.PROFILES.get(kind, ("Digital Pack",))[0]
    cores = title_truth.core_nouns(pack)
    if cores:   # CSB-1: the buyer and the product come from the pack's real files, not the store type
        buyer, keyword = title_truth.buyer_for(pack, buyer), cores[0]
    rules = rule_candidates(pack, kind, base_title or staged)
    ideas = [t for t in dict.fromkeys(ai_candidates(llm, kind, base_title or staged, buyer, keyword)) if t not in rules]
    terms = bank_terms(pack, kind)

    def scored(title):
        points, reasons = score(title, pack, kind, buyer, terms)
        if title.casefold() in {str(t).casefold() for t in excluded_titles}:
            points, reasons = 0, reasons + ['already live title']
        return {"title": title, "points": points, "reasons": reasons}
    # The 5 candidates: every AI idea (up to 3) + the strongest rule titles (the current title always stays in).
    rule_rows = [scored(t) for t in rules]
    passed = [r for r in rule_rows if r["points"]]
    natural = [r for r in passed if r["title"] == natural_title(r["title"])]
    if len(natural) >= 2:   # "Adults Budget Template" only stands in when fewer than two natural titles pass
        rule_rows = rule_rows[:1] + [r for r in rule_rows[1:] if r in natural or not r["points"]]
    keep = [rule_rows[0]] + sorted(rule_rows[1:], key=lambda r: -r["points"])
    rows = ([scored(t) for t in ideas] + keep)[:N_CANDIDATES]
    if rule_rows[0] not in rows:
        rows[-1] = rule_rows[0]
    # P2-B-1: the cowork short titles that sell (title_options.json, best first) join as the top candidates
    # when the truth gate passes them (<= 60 chars, every word backed by the files, no padding / condition word).
    picks = cowork_picks(pack, aid, excluded_titles)
    if picks:
        top = [{"title": t, "points": 100 - i, "reasons": ["cowork short title, truth-gated"]}
               for i, t in enumerate(picks[:2])]
        rows = top + [r for r in rows if r["title"] not in picks][:N_CANDIDATES - len(top)]
    full = _own_title(pack, kind, buyer, terms, excluded_titles)
    if full and not picks:   # S1-A-2: the pack's own whole name beats a cut one ("Home Day Planner")
        rows = [full] + [r for r in rows if r["title"] != full["title"]][:N_CANDIDATES - 1]
        if rule_rows[0]["title"] not in [r["title"] for r in rows]:
            rows[-1] = rule_rows[0]          # the current title always stays in the log
    ranked = sorted((r for r in rows if r["points"] > 0), key=lambda r: (-r["points"], r["title"] != natural_title(r["title"]),
                                                                      len(r["title"]), r["title"]))
    result = {"A": ranked[0]["title"] if ranked else None, "B": ranked[1]["title"] if len(ranked) > 1 else None,
              "scores": rows}
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    with connect(db_path) as conn:
        conn.execute("INSERT OR REPLACE INTO title_tournament VALUES(?,?,?,?,?)",
                     (int(aid), stamp, result["A"], result["B"], json.dumps(rows)))
    return result


def get(aid, db_path=None):
    """The logged result for a pack, read-only (never creates a table or a database file)."""
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return None
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='title_tournament'").fetchone():
            return None
        row = conn.execute("SELECT a,b,scores,ts FROM title_tournament WHERE aid=?", (int(aid),)).fetchone()
    finally:
        conn.close()
    return {"A": row[0], "B": row[1], "scores": json.loads(row[2]), "ts": row[3]} if row else None
