"""CTC-2: every claim in a buyer description must match a file fact (file_facts) or the store policy file.

check(text, facts)  -> (kept_text, removed)  removed = [(sentence, reason), ...]
A sentence (or bullet line) holding an unmatched claim is removed whole, so nothing is left half-broken, and
the removal is logged (record() writes it to the private DB when a db_path is given).

Claim types:
  count     "seven templates", "5 tabs", "12 pages", "3 files"     -> real file / tab / page counts
  format    "includes a PDF", "Slides copy", "PNG presets", ".gsheet"  -> the formats really inside
  tab       "Grooming and Vet tabs"                              -> real sheet names
  bonus     "flashcards", "PDF guide", "content calendar" ...     -> words in the real file / tab names
  service   refund, "no questions asked", support, community, updates -> store_policy.json only
"""
import functools
import json
import logging
import re
from pathlib import Path

POLICY_FILE = Path(__file__).resolve().parent / "store_policy.json"
LOG = logging.getLogger("claim_check")

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
           "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
           "twenty": 20, "thirty": 30, "fifty": 50, "hundred": 100, "a dozen": 12, "single": 1}
_NUM = r"((?<!\d)\d{1,3}|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")"
COUNT_RX = re.compile(_NUM + r"\s+(?:(?!(?:on|in|onto|into|per|from)\s)[\w-]+\s+){0,3}?(templates?|files?|documents?|tabs?|sheets?|worksheets?|"
                      r"(?<!pack )(?<!product )(?<!store )(?<!sales )(?<!listing )(?<!profile )(?<!landing )pages?|"
                      r"designs?|layouts?|spreadsheets?|workbooks?)\b", re.I)
# "This 30-page PDF" (a pack of 4 pages said so on its live page); "a one-page overview" is a normal word.
JOINED_COUNT_RX = re.compile(r"\b(\d{1,3})-(page|tab|sheet)\b", re.I)
# Format claims: the format is said to be IN the pack (not "export to PDF", "open in a PDF reader").
FORMAT_WORDS = {
    "pdf": r"\bpdfs?\b", "pptx": r"\b(?:slides?|powerpoint|pptx|keynote)\b(?!\s+(?:app|software))",
    "png": r"\bpngs?\b", "jpg": r"\bjpe?gs?\b", "gsheet": r"\.gsheet\b|\bsheets (?:file|version|link|copy)s?\b",
    "docx": r"\b(?:docx|word documents?|word files?)\b", "xlsx": r"\b(?:xlsx|excel (?:file|workbook)s?)\b",
    "csv": r"\bcsvs?\b", "notion": r"\bnotion (?:template|page|workspace|import)s?\b", "image": r"\bimage files?\b",
    "video": r"\bvideos?\b",
}
NOT_A_CLAIM = re.compile(r"(?i)\b(?:export|exports|exporting|save as|save it as|print to|convert|converted|"
                         r"open in|opens in|import|imported|works in|compatible|reader|viewer|if you need|"
                         r"not included|no\s+\w+\s+(?:file|copy)|without)\b")
TAB_RX = re.compile(r"\b((?:[A-Z][\w&'-]*,?\s+(?:and\s+|&\s+|or\s+)?){1,6})(tabs?|sheets?)\b")
_TAB_SKIP = {"the", "a", "an", "each", "every", "all", "this", "your", "both", "two", "three", "four", "five", "use",
             "open", "see", "check", "in", "on", "and", "or", "&", "excel", "google", "instructions", "from", "with"}
BONUS = ("flashcards?", "pdf guide", "step[- ]by[- ]step guide", "e-?book", "video(?: course| lessons?)?", "course",
         "cheat ?sheets?", "stickers?", "swipe files?", "content calendar", "analytics tracker", "payment log",
         "cash[- ]flow forecast", "intro pdf", "bonus", "workbook", "checklists?", "mind ?map", "audio",
         "coaching", "qr[- ]codes?", "templates? for (?:twitter|linkedin|instagram|facebook)",
         "follow[- ]up emails?", "customi[sz]ation guide", "email templates?")
BONUS_RX = re.compile(r"\b(" + "|".join(BONUS) + r")\b", re.I)
# S1-D: "File -> Make a copy" and "into your Drive" need a Google file; the ZIP holds an .xlsx.
GOOGLE_STEP_RX = re.compile(r"\bfile\s*(?:\u2192|->|>|&gt;)\s*make a copy\b|\b(?:in|into|to) your (?:google )?drive\b|\bmake a copy in google\b", re.I)
SIZE_RX = re.compile(r"\b(?:download )?files?\s+total\s+(\d[\d,]*(?:\.\d+)?)\s*(KB|MB)\b", re.I)
SERVICE = (
    ("refund_promise", r"\brefunds?\b|\bmoney[- ]back\b|\bno questions asked\b|\bsatisfaction guarantee"),
    ("email_support", r"\b(?:email|e-mail|priority|lifetime|\d+[- ]day)\s+support\b|\bsupport for \d+ days\b|\bwe(?:'ll| will) help you\b"),
    ("community", r"\b(?:community|forum|discord|facebook group|private group|members(?:hip)? area)\b"),
    ("updates", r"\b(?:lifetime|free) updates?\b|\bfuture updates?\b"),
)

# V6: promises no file can prove. Until now only the AI checker's prompt spoke of them; with the AI down nothing did.
_WHO = r"(?:experts?|lawyers?|accountants?|doctors?|nurses?|psychologists?|therapists?|teachers?|recruiters?|(?:tax[- ])?offices?|authorit(?:y|ies))"
_ILL = r"(?:stress|anxiety|depression|panic(?: attacks?)?|burnout|insomnia|nerves)"
_CROWD = r"(?:thousands|hundreds|millions|\d[\d,]*)"
_FOLK = r"(?:customers|buyers|users|people|students|families|teachers|parents|readers)"
NO_PROOF = (
    ("job", r"\bget(?:s|ting)? you hired\b|\b(?:be|get(?:ting)?) hired (?:in|faster|sooner|now|today|quick\w*)\b|\byou(?:'ll| will) (?:be|get) hired\b|"
            r"\bguarantee\w* (?:\w+ ){0,2}(?:interviews?|jobs?)\b|\bland (?:your|a|the) (?:\w+ )?(?:jobs?|interviews?)\b|\bget the (?:\w+ )?job you\b|"
            r"\byou(?:'ll| will) get (?:the|a|your) (?:\w+ )?(?:job|interview)\b|\b(?:beats?|past|pass(?:es|ing)?)(?: through)? (?:(?:every|any|all|the|most) )?(?:applicant|ats)\b(?! (?:tips?|checklists?|guides?|rules)\b)|\brecruiters (?:will|love|notice)\b"),
    ("tax or law", r"\blegally binding\b|\bvalid in court\b|\bless tax\b|\b(?:lowers?|cuts?|reduces?|saves?(?: on| you)?) (?:your )?tax(?:es)?\b|"
                   r"\bcomplian(?:t|ce) with (?:the |all |any )?(?:tax )?(?:laws?|rules|regulations)\b|\bmeets? (?:all|every|the) (?:legal|tax)\b"),
    ("approval", r"\b(?:approved|certified|recommended|accepted|endorsed|designed|tested|checked|reviewed|written) by (?:\w+ ){0,3}" + _WHO + r"\b|(?<!your )\b"
                 + _WHO + r"[- ](?:approved|tested|recommended|recommend|checked|designed)\b(?! your| the date| it on)"),
    ("health", r"\b(?:cures?|heals?|treats?|relieves?|reduces?|eases?|calms?|beats?) (?:your |the |all )?" + _ILL + r"\b|\b(?:help(?:s|ed)?|works?|good) (?:with|against) (?:\w+ )?" + _ILL + r"\b|"
               r"\bless (?:anxious|stressed|depressed)\b|\bclinically\b|\bhelps you sleep\b"),
    ("income", r"\b(?:doubles?|triples?|boosts?|increases?|grows?) your (?:sales|income|revenue|profits?|earnings)\b|(?<!you )\bearn more\b|\bpays for itself\b|"
               r"\byou(?:'ll| will) (?:earn|save|make) (?:more|thousands|hundreds|money|extra)\b|\bsave (?:hundreds|thousands)\b|\bsteady (?:paycheck|income)\b|"
               r"\byour (?:sales|income|revenue|profits?|earnings) will (?:grow|rise|double|go up)\b"),
    ("buyers", r"\b(?:loved|trusted|used|bought|chosen) by (?:over |more than )?" + _CROWD + r"\b|\bhappy (?:customers|buyers|users)\b|\b(?:thousands|hundreds|millions) of (?:\w+ )?" + _FOLK + r"\b|"
               r"\brated (?:\w+ )?(?:\d|five)|\b(?:5|five)-star (?:rat\w+|reviews?|product|planner|template)\b|\bbest-?sell(?:er|ing)\b|\b\d[\d,]* (?:copies )?(?:already )?sold\b|"
               r"\bjoin (?:over |more than )?" + _CROWD + r"\b|\b(?:our )?(?:customers|buyers|people|users|everyone) (?:say it|loves? (?:it|this|the|our))\b|\bchanged (?:their|my|his|her) li(?:fe|ves)\b"),
    ("hurry", r"\bonly (?:\d+|a few) (?:\w+ )?(?:left|remaining)\b|\b(?:offer|sale|deal) ends (?:to\w+|soon|in \d|at midnight|this|(?:sun|mon|tues|wednes|thurs|fri|satur)day)\b|"
              r"\blast chance(?: to (?:get|buy|order|save)\b|\s*[.!]|$)|\bbefore it(?:'s| is) gone\b|\bprice (?:goes up|will (?:go up|rise)|rises)\b|\bhurry\b|\b(?:stock is limited|limited stock)\b|"
              r"\b(?:order|buy|act) (?:now|today)\b|^\s*today only\b"),
    ("service", r"\bwe (?:answer|reply)\b|\bfree (?:forever|for life)\b|\blive chat\b"),
    ("leftover text", r"\blorem ipsum\b|\bas an ai (?:language )?model\b|\b(?:hello|hi|dear) \[|\b(?:use )?undefined (?:to|is|and)\b|\btodo:|\{\w+\}|\binsert your (?:\w+ )?here\b|"
                      r"\binsert your \w+ here\b|\bhere is the (?:description|text|listing) you\b|"
                      # words of our own Scout and repair notes that stood on a live page (25 December, pack 250)
                      r"\bprohibited claims?\b|\btargeted buyers?\b|\bconcrete (?:\w+ )?components?\b|\bmodular section structure\b|\bverified contents\b"),
)
NO_PROOF = tuple((kind, re.compile(rx, re.I)) for kind, rx in NO_PROOF)


def load_policy(path=None):
    try:
        data = json.loads(Path(path or POLICY_FILE).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _stem(word):
    word = word.lower()
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


FORMAT_EVIDENCE = {"xlsx": "excel workbook spreadsheet sheet", "xls": "excel workbook spreadsheet",
                   "csv": "spreadsheet csv", "docx": "word document doc", "pdf": "pdf printable page",
                   "png": "image png", "jpg": "image jpg", "jpeg": "image jpg", "pptx": "slides"}


def _evidence(facts):
    import file_facts
    extra = " ".join(FORMAT_EVIDENCE.get(f, "") for f in facts.get("formats", []))
    return file_facts.evidence_text(facts) + " " + extra


# Y4: words of one trade. A sentence with two of them in a pack that has none of them tells about another product.
OTHER_TOPICS = tuple((name, frozenset(words.split())) for name, words in (
    ("wedding", "wedding bride groom bridal bridesmaid honeymoon vendor venue"),
    ("pets", "pet dog cat puppy kitten vet grooming kennel"),
    ("food", "meal recipe grocery cooking dinner lunch breakfast ingredient"),
    ("sport", "workout gym exercise fitness rep cardio lifting"),
    ("social media", "instagram tiktok hashtag follower reel influencer pinterest"),
    ("garden", "garden seed harvest plant watering sow greenhouse"),
    ("baby", "baby newborn feeding nappy diaper nursery pregnancy"),
    ("rental", "tenant landlord lease eviction letting"),
    ("school", "classroom pupil homework semester lesson exam"),
    ("car", "car mileage tyre odometer garage vehicle"),
))


def other_topic(sentence, facts):
    """Name of the trade this sentence is about when the whole pack never speaks of it, else ''. One word alone never counts."""
    said = {_stem(w) for w in re.findall(r"[a-z]+", sentence.lower())}
    ours = None
    for name, words in OTHER_TOPICS:
        words = {_stem(w) for w in words}
        if len(said & words) < 2:
            continue
        if ours is None:
            ours = {_stem(w) for w in re.findall(r"[a-z]+", f"{_evidence(facts)} {facts.get('buyer') or ''}".lower())}
        if not ours & (words | {_stem(w) for w in name.split()}):
            return name
    return ""


def _without_tab_names(low, facts):
    """"... tabs, including Bookings, Refunds and Group Tours": a tab of the buyer's workbook is no promise of our shop. Only the exact name
    in a list goes (same length stays, so positions fit)."""
    sheets = facts.get("sheets")
    names = {str(n).lower() for tabs in sheets.values() for n in tabs} if isinstance(sheets, dict) else {str(n).lower() for n in sheets or ()}
    for name in names:
        if any(re.search(rx, name) for _key, rx in SERVICE):
            low = re.sub(r"(?:(?<=[,:;] )|(?<= and ))" + re.escape(name) + r"(?=[,.;)]| and |$)", " " * len(name), low)
    return low


def _hand_written(facts):
    """Sentences of our own year planners. A person wrote them for exactly these files and tests/test_v1_planner_shop.py compares their
    numbers with the pages ("every day of 2027 has its own page ... and 29 extra pages"); the ZIP facts only know the page total."""
    name = facts.get("product_name") or ""
    if "planner" not in name.lower():
        return frozenset()
    import planner_2027_shop
    edition = planner_2027_shop.edition_for(name)
    if not edition:
        return frozenset()
    pages, sentences = _edition_words(edition)
    return sentences if pages in (facts.get("pages") or {}).values() else frozenset()


@functools.lru_cache(maxsize=64)
def _edition_words(edition):
    import planner_2027_shop
    return (planner_2027_shop.pages_of(edition),
            frozenset(re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", planner_2027_shop.description(edition))))


def _count_ok(n, unit, facts, phrase=""):
    unit = _stem(unit)
    buyer = facts.get("buyer_files", facts.get("files", []))
    real_files = [f for f in buyer if not re.match(r"(?i)readme|license|licence", f)]
    for word, exts in (("word", (".docx", ".doc")), ("excel", (".xlsx", ".xls")), ("pdf", (".pdf",)),
                       ("csv", (".csv",)), ("png", (".png",)), ("zip", (".zip",)), ("html", (".html", ".htm"))):
        if re.search(r"\b" + word + r"\b", phrase.lower()) and unit not in ("tab", "sheet", "worksheet", "page"):
            return n == len([f for f in real_files if f.lower().endswith(exts)])
    sheets = facts.get("sheet_count") or sum(len(v) for v in (facts.get("sheets") or {}).values()) \
        if isinstance(facts.get("sheets"), dict) else len(facts.get("sheets") or [])
    pages = facts.get("pages") if isinstance(facts.get("pages"), dict) else {}
    if unit in ("tab", "sheet", "worksheet"):
        counts = {sheets} | {len(v) for v in (facts.get("sheets") or {}).values()} if isinstance(facts.get("sheets"), dict) else {sheets}
        return n in counts
    if unit == "page":
        values = {p for p in pages.values() if p} | {(facts.get("measured") or {}).get("workspace_pages")} - {None, 0}
        return n in values or (values and n == sum(values)) or n in {sum(v for k, v in pages.items() if v and size in k)
                                                                    for size in ("A4", "Letter")}
    kit = facts.get("measured") or {}
    if unit == "layout" and kit.get("resume_layouts"):      # counted in the Word files inside the layouts ZIP (doc_depth)
        return n == min(kit["resume_layouts"], kit.get("resume_examples", 0))
    # templates / files / documents / designs / layouts / spreadsheets / workbooks
    if unit in ("spreadsheet", "workbook"):
        return n == len([f for f in real_files if f.lower().endswith((".xlsx", ".xls", ".csv"))])
    return n in (len(real_files), len(set(re.sub(r"-(?:a4|letter)$", "", Path(f).stem.lower()) for f in real_files)))


def claims(sentence, facts, policy):
    """Reasons this sentence makes a claim the files / policy do not back ([] = fine)."""
    reasons = []
    low = sentence.lower()
    negated = lambda pos: bool(re.search(r"\b(?:no|not|without|never|isn't|aren't|doesn't)\b(?:\s+[\w-]+){0,3}\s*$",
                                         low[max(0, pos - 40):pos]))
    for m in COUNT_RX.finditer(sentence):
        raw = m.group(1).lower()
        n = NUMBERS.get(raw, int(raw) if raw.isdigit() else None)
        if n is None or negated(m.start()):
            continue
        if re.search(r"(?i)\b\d+[- ]day\b", m.group(0)):
            continue
        if n == 1 and re.match(r"\s+(?:a|per|each|every) (?:day|week|month)\b|\s+at a time\b", low[m.end():]):
            continue      # "print one page a day" is a way to use the pages, not their number
        # A nested archive inventory is scoped to its exact filename. It must
        # never make an unqualified top-level file count pass.
        nested = next((scope for scope in re.finditer(
            r'([^\s:]+\.zip):\s*ZIP archive with (\d+) files inside\b', sentence, re.I)
            if m.start() == scope.start(2)), None)
        if nested:
            entries = (facts.get('nested') or {}).get(nested.group(1))
            count_ok = entries is not None and n == len(entries)
        else:
            count_ok = _count_ok(n, m.group(2), facts, m.group(0))
        if not count_ok:
            reasons.append(f"count not in files: {m.group(0)}")
    for m in JOINED_COUNT_RX.finditer(sentence):
        if int(m.group(1)) > 3 and not negated(m.start()) and not _count_ok(int(m.group(1)), m.group(2), facts, m.group(0)):
            reasons.append(f"count not in files: {m.group(0)}")
    formats = set(facts.get("formats", []))
    # S1-A-2: files inside the pack's own ZIP file (family_budget-csv-tabs.zip) are really in the download.
    formats |= {name.rsplit(".", 1)[-1].lower() for names in (facts.get("nested") or {}).values() for name in names if "." in name}
    for fmt, rx in FORMAT_WORDS.items():
        for m in re.finditer(rx, low):
            # "export to PDF", "open in a PDF reader": the buyer's own app, not a file we promise.
            if negated(m.start()) or NOT_A_CLAIM.search(low[max(0, m.start() - 30):m.start()]) \
                    or re.match(r"\s*(?:reader|viewer|app|apps|software|program)\b", low[m.end():m.end() + 12]):
                continue
            have = fmt in formats or (fmt == "image" and formats & {"png", "jpg", "jpeg"}) \
                or (fmt == "jpg" and "jpeg" in formats)
            if not have:
                reasons.append(f"format not in files: {m.group(0)}")
            break
    sheet_names = [n.lower() for names in (facts.get("sheets") or {}).values() for n in names] \
        if isinstance(facts.get("sheets"), dict) else [str(n).lower() for n in facts.get("sheets") or []]
    for m in TAB_RX.finditer(sentence):
        words = re.split(r",?\s+(?:and|&|or)\s+|,\s*", m.group(1).strip().rstrip(","))
        for name in words:
            name = " ".join(w for w in name.split() if w.lower() not in _TAB_SKIP)
            if not name:
                continue
            stems = {_stem(w) for w in name.split()}
            if not any(stems <= {_stem(w) for w in s.split()} for s in sheet_names):
                reasons.append(f"tab not in files: {name}")
    step = GOOGLE_STEP_RX.search(sentence)
    if step and "gsheet" not in formats and not negated(step.start()):
        reasons.append(f"Google step for a file that is not a Google file: {step.group(0)}")
    size = SIZE_RX.search(sentence)
    if size and facts.get("zip_kb"):   # the buyer sees the ZIP size on Gumroad, not the size of the unpacked files
        said = float(size.group(1).replace(",", "")) * (1024 if size.group(2).lower() == "mb" else 1)
        if abs(said - facts["zip_kb"]) > max(2, facts["zip_kb"] * 0.25):
            reasons.append(f"size is not the download size: {size.group(0)}")
    evidence = _evidence(facts)
    for m in BONUS_RX.finditer(sentence):
        if negated(m.start()):
            continue
        words = [_stem(w) for w in re.findall(r"[a-z]+", m.group(1).lower())]
        if not all(any(_stem(e) == w for e in evidence.split()) for w in words):
            reasons.append(f"bonus not in files: {m.group(1)}")
    listed = _without_tab_names(low, facts)
    for key, rx in SERVICE:
        m = re.search(rx, listed)
        if m and not negated(m.start()) and policy.get(key) is not True:
            reasons.append(f"promise not in store policy: {m.group(0)}")
    for kind, rx in NO_PROOF:
        m = next((m for m in rx.finditer(sentence) if not negated(m.start())), None)
        if m:
            reasons.append(f"promise without proof ({kind}): {m.group(0)}")
    topic = other_topic(sentence, facts)
    if topic and not re.search(r"\b(?:no|not|without|never|nor|isn't|aren't|doesn't|don't)\b", low):
        reasons.append(f"another topic than the files: {topic}")
    if not reasons:      # Y4: said in an unusual way ("Interview calls will follow."): the build of the sentence tells it
        import brain_reader
        if brain_reader.promise(sentence, facts):
            reasons.append("promise without proof (no file can show it)")
    return reasons


def _units(text):
    """Lines, then sentences inside a line (bullets stay whole)."""
    for line in str(text or "").split("\n"):
        if re.match(r"\s*(?:[-*•]|\d+[.)])\s", line) or len(line) < 3:
            yield line, [line]
        else:
            yield line, re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", line)


def check(text, facts, policy=None):
    import title_safety
    policy = load_policy() if policy is None else policy
    removed, lines, ours = [], [], None
    for line, sentences in _units(title_safety.plain_marks(str(text or ""))):
        kept = []
        for sentence in sentences:
            reasons = claims(sentence, facts, policy)
            if reasons and all(reason.startswith("count not in files") for reason in reasons):
                ours = _hand_written(facts) if ours is None else ours
                reasons = [] if sentence.strip() in ours else reasons
            if reasons:
                removed.append((sentence.strip(), "; ".join(dict.fromkeys(reasons))))
                LOG.info("claim removed: %s (%s)", sentence.strip()[:80], reasons[0])
            else:
                kept.append(sentence)
        if kept or not line.strip():
            lines.append(" ".join(kept) if len(sentences) > 1 else (kept[0] if kept else line))
    out = "\n".join(lines)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return out, removed


def record(db_path, key, removed, now=None):
    """Log removed claims privately (DB table claim_removals)."""
    if not removed:
        return 0
    import guardrails
    from datetime import datetime, timezone
    stamp = (now or datetime.now(timezone.utc)).isoformat()
    with guardrails.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS claim_removals(id INTEGER PRIMARY KEY, key TEXT, sentence TEXT, "
                     "reason TEXT, at TEXT)")
        conn.executemany("INSERT INTO claim_removals(key,sentence,reason,at) VALUES(?,?,?,?)",
                         [(str(key), s[:500], r[:300], stamp) for s, r in removed])
    return len(removed)
