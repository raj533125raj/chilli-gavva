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
import functools
import html
import re

import file_facts

TITLE_MAX = 70
# Buyer words a title may name only when the pack's own buyer line / product name says so.
BUYER_WORDS = re.compile(r"(?i)\b(families|family|parents|moms|dads|freelancers?|applicants?|students|teachers|"
                         r"couples|creators|homeowners|renters|seniors|kids|nurses|coaches|entrepreneurs|"
                         r"small business(?:es)? owners|pet owners|event planners|job seekers|adults|travelers|managers|musicians)\b")
# Research keywords (.jobs/cowork/keywords-*.md, 9 Dec) used only when the files back every word.
KEYWORD_SWAPS = (
    # (words in the thing name, replacement, sheet-name evidence that must exist)
    ("job tracker", "Job Application Tracker", r"\bjob applications?\b"),
    # S1-C-1: the robot never writes "income" in a title (safety rule); a log of it is a log of payments received.
    ("income log", "Payments Received Log", r"\bincome\b"),
    ("income and", "Payments Received and", r"\bincome\b"),
    ("income budget", "Pay Budget", r"\bincome\b"),      # "Irregular Income Budget" had no title at all and was never listed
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
    "proposal": r"\bproposals?\b|\bpricing tables?\b",
}


def _title_case(text):
    small = {"and", "or", "for", "with", "of", "the", "a", "an", "in", "to", "by", "from"}
    def up(word):       # "52-Week", "Follow-Up", "Room-by-Room"; "e-mail" keeps its one capital
        first, *rest = word.split("-")
        return "-".join([first[:1].upper() + first[1:]] + [p if p in small or len(first) < 2 else p[:1].upper() + p[1:] for p in rest])
    words = str(text).split()
    return " ".join(w.lower() if (i and w.lower() in small) else up(w) for i, w in enumerate(words))


def _plain(value):
    """The words of a description without its page code. Every listing is compared with every other one, so the same
    text comes back hundreds of times in one run: its answer is kept."""
    return _plain_text(value) if value is None or isinstance(value, str) else _plain_text.__wrapped__(value)


@functools.lru_cache(maxsize=2048)
def _plain_text(value):
    import listing_crosssell   # Q2-D-1: the 'Goes well with' line names ANOTHER live product: not this page's claims
    import title_safety
    text = title_safety.plain_marks(html.unescape(re.sub(r"<[^>]+>", " ", listing_crosssell.strip(value))))
    return re.sub(r"\s+", " ", text).strip()


def first_sentence(description):
    return _first_of(_plain(description))


@functools.lru_cache(maxsize=4096)      # Y6-H-1: every page is compared with every other one: 150 pages asked for the same sentence 22,000 times
def _first_of(text):
    match = re.match(r"(.+?[.!?])(?:\s|$)", text)
    return (match.group(1) if match else text[:160]).strip().casefold()


def _tokens(title):
    return _token_set(str(title))


@functools.lru_cache(maxsize=4096)
def _token_set(title):
    return frozenset(re.findall(r"[a-z0-9]+", title.casefold())) - {"for", "and", "with", "the", "a", "an", "of"}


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
    formats = [f for f in formats if f not in (facts.get("extra_formats") or ())] or formats      # a help guide is not the product
    if "docx" in formats and len(set(formats)) > 1:
        return "Templates"
    if "docx" in formats:
        return "Word Template"
    if (facts.get("measured") or {}).get("workspace_pages"):
        return "Workspace Template"
    if set(formats) & {"xlsx", "csv"}:      # a workbook with a printable copy is a workbook
        return "Spreadsheet"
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
        if "spreadsheet" in has and "Spreadsheet" not in fmt or "workbook" in has and fmt == "Spreadsheet" \
                or fmt == "Printable PDF" and has & {"pdf", "print", "prints"} or fmt == "Template" and PRODUCT_NOUNS.search(thing):
            tail = ""     # "... Spreadsheet Printable PDF" names two formats, "Workbook Spreadsheet" says it twice
        noun = re.sub(r"(?i)(?<=\S)\s+sheets?$", "", thing) if tail == "Spreadsheet" else thing   # not "Budget Sheet Spreadsheet"
        base = f"{noun} {tail}".strip()
        if qual:
            parts = [p.strip() for p in re.split(r",\s*|\s+and\s+", thing)]
            rest = [p for p in parts if not set(p.lower().split()) <= set(qual.lower().split())]
            joined = file_facts._join(rest) if rest else thing
            own = _own_name(facts, thing) if len(parts) == 1 else ""
            if own:   # S1-C-1: one product is not a "Kit"; it has its own name
                own_tail = "" if "spreadsheet" in own.lower() else " ".join(
                    w for w in fmt.split() if w.lower() not in own.lower().split())
                qualified += [t for t in (f"{own} {own_tail}".strip(), own) if t]
            else:
                qualified += [f"{qual} {base}", f"{qual} Kit with {joined}", f"{qual} {tail}: {joined}"]
        # S1-C-1: no "for Owners" (which owners?) and no buyer said twice ("Student Planner for Students").
        # A thing that already starts with who it is for ("Freelancer Invoice Log") gets no second buyer.
        if buyer and not _human_shape(f"{base} for {buyer}") and not re.match(rf"(?i)(?:{_BUYER_ONE})\s", base):
            with_buyer.append(f"{base} for {buyer}")
        plain.append(base)
    named = [full_name(facts)]
    if buyer and " for " not in natural_title(named[0]):
        named, plain = [], named + plain     # a name that says who it is for comes before one that does not
    out = [re.sub(r"\s+", " ", t).strip() for t in named + qualified + with_buyer + plain if t]
    return list(dict.fromkeys(natural_title(fix_acronyms(t)) for t in out))   # P2-A-2: "Saas" -> "SaaS"


def _own_name(facts, thing):
    """The pack's own product name without its buyer, when it is about the same thing as its file name."""
    name = re.split(r"\s+(?:for|–|—|-)\s+|[:(|]", facts.get("product_name") or "", maxsplit=1)[0].strip()
    mine, files = set(name.lower().split()), set(thing.lower().split())
    if not PRODUCT_NOUNS.search(name) or len(mine & files) < 2:
        return ""
    return _title_case(name)


def full_name(facts):
    """S1-A-2: the pack's whole own name when its file name is that same name cut short ("homeowners-room-by-room-
    declutter" of "Homeowners Room By Room Declutter Planner"). "" for any other pack: its files name it."""
    name = re.split(r"\s+[–—-]\s+|[:(|]", facts.get("product_name") or "", maxsplit=1)[0].strip()
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    main = [file_facts._base_stem(f).lower() for f in file_facts._main_files(facts) if not f.lower().endswith((".txt", ".md"))]
    if not name or not main or not PRODUCT_NOUNS.search(name):
        return ""
    if len(set(main)) != 1 or not (slug + "-").startswith(main[0] + "-") or len(main[0]) < 12:
        return ""
    name = " ".join(file_facts._BRAND_WORD.sub(" ", name).split())      # the app has its own line on the page, never the title
    words = format_word(facts).split()
    missing = [w for w in words if w.lower() not in name.lower().split()]
    # "Habit Tracker Printable" -> "... Printable PDF"; a planner that says no format word at all stays short.
    if missing and "spreadsheet" not in name.lower() and (words == ["Spreadsheet"] or len(missing) < len(words)) and len(" ".join([name] + missing)) <= 60:
        thing, sep, buyer = name.partition(" for ")
        first, _, last = thing.rpartition(" ")
        if first and last.lower() == words[-1].lower():      # "Client Tracker Template" -> "Client Tracker Workspace Template"
            thing = " ".join([first] + missing + [last])
        else:
            thing = f"{thing} {' '.join(missing)}"
        name = f"{thing}{sep}{buyer}"
    return _title_case(name)


def fix_acronyms(title):
    return re.sub(r"[A-Za-z]+", lambda m: ACRONYMS.get(m.group(0).lower(), m.group(0)), str(title))


@functools.lru_cache(maxsize=4096)
def _strict_words(title):
    return frozenset(re.findall(r"[a-z0-9]+", re.sub(r"(?i)organizing daily records|organizing job applications", "", title).casefold()))


def strict_overlap(left, right):
    """The store-write uniqueness test (gumroad_retitle.require_unique): small words count too."""
    a, b = _strict_words(str(left)), _strict_words(str(right))
    return len(a & b) / max(len(a), len(b)) if a and b else 0


_SECOND_HALF = re.compile(r"(?i)\b([a-z0-9]+)-(friendly|free|specific|ready|based|proof|sized|style|inspired|focused|oriented|driven|safe|saving)\b")


def half_words(title, facts):
    """"ATS-Friendly Resume" became "Friendly Resume" on a live page (pack 8, 25 December); "Sugar-Free" would become "Free"."""
    return [f"title lost half of a word: {head}-{tail}" for head, tail in _SECOND_HALF.findall(facts.get("product_name") or "")
            if re.search(rf"(?i)\b{tail}\b", title) and not re.search(rf"(?i)\b{re.escape(head)}[- ]{tail}\b", title)]


def wrong_words(title, facts):
    """Reasons the title names a buyer or product type the files do not back."""
    import title_truth
    if title and title == (facts.get("written") or {}).get("title"):      # a person wrote it for exactly these files
        return [f"title longer than {TITLE_MAX} characters"] if len(title) > TITLE_MAX else []
    reasons = half_words(title, facts)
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
    if any(title_truth.JOB_FILES.search(str(name)) for name in facts.get("files") or ()) and not title_truth.JOB_KIT.search(title):
        reasons.append("title names something else, the files are a resume kit")
    if len(title) > TITLE_MAX:
        reasons.append(f"title longer than {TITLE_MAX} characters")
    return reasons


# B11-D-1: live titles a buyer cannot read ("Managers Daily Revenue Tracker Spreadsheet", "Students Daily College
# Student Spreadsheet", "Freelancers Small Online Spreadsheet for Freelancers") and the shared template opening.
FRONT_BUYERS = re.compile(r"(?i)^(families|parents|moms|dads|freelancers|applicants|students|teachers|creators|"
                          r"homeowners|renters|seniors|nurses|coaches|entrepreneurs|adults|travelers|managers|"
                          r"musicians|owners|sellers|makers|artists|designers|writers|planners|seekers)\b\s+(\w+)")
FRONT_ADJECTIVES = {"daily", "weekly", "monthly", "small", "online", "simple", "easy", "quick", "busy", "new",
                    "smart", "personal", "organizing", "organized"}
PRODUCT_NOUNS = re.compile(r"(?i)\b(trackers?|planners?|budgets?|logs?|lists?|workbooks?|kits?|bundles?|packs?|"
                           r"calendars?|journals?|checklists?|organi[sz]ers?|schedules?|dashboards?|ledgers?|"
                           r"registers?|inventor(?:y|ies)|worksheets?|flashcards|cards|resumes?|cvs?|letters?|"
                           r"invoices?|receipts?|binders?|notebooks?|diar(?:y|ies)|guides?|toolkits?|routines?|"
                           r"charts?|monitors?|records?|signatures?|plans?|reports?|books?|workspaces?|"
                           r"forms?|maps?|boards?|calculators?|savers?|printables?|rewards?|chores?|pages|templates?|sets?|prints?|"
                           r"challenges?|bookkeeping|time ?sheets?|apps?|itinerar(?:y|ies)|estimates?|quotes?|timelines?|scorecards?)\b")
# "Kirana Shop Stock and Udhaar Spreadsheet": a spreadsheet that names what is written into it says enough.
SHEET_THINGS = re.compile(r"(?i)\b(?:stock|udhaar|fees?|orders?|expenses?|rents?|deposits?|appointments?|trips?|fuel|attendance|wages|"
                          r"collections?|payments?|bookings?|lending|donations?|guests?|vendors?|parts|members?|renewals?|deliver(?:y|ies)|"
                          r"refunds?|tasks?|measurements?|maintenance|batch(?:es)?|milk)\b.*\bspreadsheet\b")
SHARED_OPENINGS = {
    "scattered records make your next financial check harder than it needs to be.",
    "starting each job application from scattered documents takes extra effort.",
}


def shared_line(text):
    """S1-D: True when a page line or summary is a per-format template sentence that many products carried."""
    import selltest_listings
    known = SHARED_OPENINGS | {str(row[3]).strip().casefold() for row in selltest_listings.PROFILES.values()}
    return first_sentence(text) in known


def natural_title(title):
    """The same words in the order a person writes them: "Writers Chapter Draft Planner" -> "Chapter Draft Planner for
    Writers"; a buyer that is named again later is dropped from the front. No word is added except "for"."""
    title = re.sub(r"\s+", " ", str(title or "")).strip()
    buyer, rest = front_group(title)
    if not buyer:
        return title
    said = {w.rstrip("s") for w in rest.lower().split()}
    if len(buyer.split()) > 2 and all(w.lower().rstrip("s") in said for w in buyer.split()[:-1]):
        buyer = buyer.split()[-1]           # "Raised Bed Gardeners Raised Bed Garden Planner": the words are said once
    stems = BUYER_STEMS.get(buyer.split()[-1].lower(), buyer.split()[-1].lower().rstrip("s"))
    if re.search(r"(?i)\b(?:" + stems + r")s?\b", rest):
        return rest
    if re.search(r"(?i)\bfor\b", rest) or not PRODUCT_NOUNS.search(rest) and len(rest.split()) < 2:
        return title
    head, sep, tail = rest.partition(" - ")
    return f"{head} for {buyer}{sep}{tail}"


BUYER_STEMS = {"families": "family|families", "freelancers": "freelance|freelancer"}
_GROUPS = (r"families|parents|moms|dads|freelancers|applicants|students|teachers|creators|couples|homeowners|renters|seniors|"
           r"nurses|coaches|entrepreneurs|adults|travelers|managers|musicians|owners|sellers|makers|artists|designers|"
           r"writers|seekers|workers|consultants|photographers|developers|graduates|changers|accountants|beginners|"
           r"bakers|tutors|sitters|assistants|gardeners|readers|runners|translators|bloggers|illustrators|editors|"
           r"drivers|caregivers|hosts|landlords|cleaners|crafters|watchers|hobbyists")
FRONT_ORDER = re.compile(r"(?i)^((?:(?:job|etsy|online|craft|pet|small business|remote|engaged|busy|new|college|career|shop|"
                         r"store|home|event|virtual|video|delivery|bird|dog|cat|small shop)\s+)?(?:" + _GROUPS + r"))\s+(.+)$")


@functools.lru_cache(maxsize=1)
def _recipe_groups():
    """Who the robot's own recipes are for ("Used Car Buyers", "Flat Sharers"): a pack made from one starts with these words."""
    try:
        import draft_writer
        import proven_specs_p1
        specs = list(draft_writer.PROVEN) + proven_specs_p1._all_specs(draft_writer)
    except (ImportError, AttributeError):
        return ()
    # Only the plural is a label. "Student Exam Planner", "Family Budget", "Undated Planner" are normal names and stay as they are.
    return tuple(sorted({angle[0] for spec in specs for angle in spec["angles"] if re.search(r"(?i)[a-rt-z]s$", angle[0])}, key=lambda g: (-len(g), g)))


def front_group(name):
    """("Used Car Buyers", "Vehicle Binder Planner") when a name starts with who it is for, else ("", name)."""
    return _front_group(" ".join(str(name or "").split()))


@functools.lru_cache(maxsize=4096)
def _front_group(name):
    for group in _recipe_groups():
        if name.lower().startswith(group.lower() + " "):
            return name[:len(group)], name[len(group):].strip()
    front = FRONT_ORDER.match(name)
    return (front.group(1).strip(), front.group(2).strip()) if front else ("", name)


GENERIC_BUYERS = r"owners|applicants|sellers|seekers|makers|workers"
_BUYER_ONE = (r"parent|freelancer|student|teacher|creator|couple|homeowner|renter|senior|nurse|coach|entrepreneur|adult|"
              r"traveler|manager|musician|owner|seller|maker|artist|designer|writer|seeker|worker|consultant|photographer|"
              r"developer|graduate|accountant|beginner|applicant|planner")


def _human_shape(title):
    """S1-C-1: a name a person would write: who it is for once and in the right number, what it is once, normal order."""
    reasons = []
    front = front_group(title)[0]
    if front:
        reasons.append(f"title starts with a group as a label: {front}")
    vague = re.search(r"(?i)\bfor (" + GENERIC_BUYERS + r")\b", title) or re.match(r"(?i)(" + GENERIC_BUYERS + r")\b", title)
    if vague:
        reasons.append(f"title does not say which {vague.group(1).lower()}")
    twice = re.search(r"(?i)\b(?:(?:bundle|kit|pack|set) (?:bundle|kit|pack|set)|sheets? spreadsheets?|spreadsheets? sheets?)\b", title)
    if twice:
        reasons.append(f"title says what it is twice: {twice.group(0)}")
    one = re.search(r"(?i)\bfor (?:(?!a |an |the |one |your |every |each )[\w'-]+ ){0,2}?(" + _BUYER_ONE + r")$", title)
    if one:
        reasons.append(f"title needs the plural: for {one.group(1)}s")
    head, sep, tail = re.sub(r"\s*[(,:-].*$", "", title).rpartition(" for ")
    if sep and not front:
        last = tail.split()[-1].lower() if tail.split() else ""
        stem = BUYER_STEMS.get(last, re.escape(last.rstrip("s")) + "s?")
        if last.rstrip("s") in _BUYER_ONE.split("|") + ["families", "familie"] and last not in ("planners", "planner") \
                and re.search(r"(?i)\b(?:" + stem + r")\b", head):
            reasons.append(f"title says the buyer twice: {tail}")
        elif len(tail.split()) == 2 and re.search(r"(?i)\b" + re.escape(tail[:-1] if last.endswith("s") else tail) + r"\b", head):
            reasons.append(f"title says the buyer twice: {tail}")      # "Event Planner Budget ... for Event Planners"
        elif len(tail.split()) > 2 and all(re.search(r"(?i)\b" + re.escape(w.rstrip("s")) + r"s*\b", head) for w in tail.split()[:-1]):
            reasons.append(f"title says the buyer twice: {tail}")      # "Small Business Bookkeeping ... for Small Business Owners"
    return reasons


def title_shape(title):
    """Reasons a title reads wrong to a buyer, from the words alone ([] = fine)."""
    title = str(title or "").strip()
    reasons = []
    front = FRONT_BUYERS.match(title)
    if front:
        stem = front.group(1).lower().rstrip("s")
        rest = title[front.end(1):].lower()
        if re.search(r"\b" + re.escape(stem) + r"s?\b", rest):
            reasons.append(f"title says the buyer twice: {front.group(1)}")
        elif front.group(2).lower() in FRONT_ADJECTIVES:
            reasons.append(f"title starts with the buyer word: {front.group(1)} {front.group(2)}")
    if re.match(r"(?i)(?:and|or|of|with|by|to(?![\s-]*do\b)|the and)\b", title):      # live on 30 Dec: "and Small Online Shop Owners Pack ..."
        reasons.append("title starts in the middle of a sentence")
    if title and not PRODUCT_NOUNS.search(title) and not SHEET_THINGS.search(title):
        reasons.append("title does not say what the product is (tracker, planner, budget ...)")
    return list(dict.fromkeys(reasons + _human_shape(title)))


def shared_opening(description):
    """The listing opens with a shop-wide template sentence (same words on every pack)."""
    return ["shared template first sentence"] if shared_line(description) else []


def fit_title(title, facts, low=40):
    """Lengthen a short true title to `low`+ characters with a fact the files prove (paper sizes, tab count,
    page count); never past TITLE_MAX, never a word wrong_words rejects. Unchanged when nothing fits."""
    if not title or len(title) >= low:
        return title
    guide_only = "pdf" in (facts.get("extra_formats") or ())      # the sizes and pages of a help guide say nothing about a workbook
    sizes = [] if guide_only else facts.get("pdf_sizes") or []
    pages = [] if guide_only else sorted({p for p in (facts.get("pages") or {}).values() if isinstance(p, int)})
    extras = [" for Your Web Browser"] if file_facts.is_app(facts) else []
    if len(sizes) >= 2:
        extras.append(" in " + " and ".join(sizes[:2]) + " Sizes")
    if (facts.get("sheet_count") or 0) >= 2:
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
    own = (facts.get("written") or {}).get("title")       # a person wrote it for exactly these files (live_doc_packs)
    for title in ([own] if own else []) + candidates(facts):
        if len(title) > TITLE_MAX or wrong_words(title, facts) or title_safety.title_issues(title) \
                or title_shape(title):
            continue
        if any(title_overlap(title, other) >= 0.8 or strict_overlap(title, other) >= 0.8
               for other in taken if other):   # P2-A-2: never pick a title the guarded write would refuse
            continue
        return title
    return ""


def true_titles(facts, taken=()):
    """Every truthful, unique candidate (true_title is the first one)."""
    out = []
    while True:   # each pick must differ from the earlier picks, so this ends within len(candidates)
        title = true_title(facts, list(taken) + out)
        if not title:
            return out
        out.append(title)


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
        hits = sum(not _before_is_negation(page, m.start()) for m in re.finditer(rx, page))   # "no subscription" is not about one
        if hits and (hits >= 2 and hits >= own_hits or own_hits == 0):
            out.append(kind)
    return out


FOLDER_CLAIM = re.compile(r"(?i)in its own folder inside the zip")
BUNDLE_ITEM = re.compile(r"\d+\.\s+(.+?)\s+-\s+single pack page:")


def bundle_problems(text, facts, others=()):
    """W6-D-1: a bundle listing must match its ZIP and the live single-pack titles it names.
    'in its own folder inside the ZIP' needs a folder per pack in the ZIP; every numbered item must be a live
    title (live bundles 165/167 named packs by titles that were no longer on the store)."""
    out = []
    if FOLDER_CLAIM.search(text) and len(facts.get("folders") or []) < 2:
        out.append("bundle text says own folder in the ZIP, the ZIP has none")
    items = [item.strip() for item in BUNDLE_ITEM.findall(text)]
    if items:
        live = {str(o.get("name") or "").strip().casefold() for o in others if o.get("name")}
        out += [f"bundle item is not a live title: {item[:60]}" for item in items if item.casefold() not in live]
    return out


# P2-A-1: what the 16 Dec public pages still said that the gate let pass (cowork-out5 path-c fixlist):
# "with a account", "a easy access" (broken English), "debt-free living", "in minutes", "Lifetime access",
# "All formulas are pre-tested" (promises), "Saas" in a title, file names the ZIP does not hold.
A_BEFORE_VOWEL = re.compile(r"(?:\ba|(?:^|(?<=[.!?:]\s))A)\s+(?!one\b|once\b|eu|ewe)([aeio][a-z]{2,})\b")
PROMISE_RX = re.compile(r"(?i)\bdebt[- ]free\b|\bin (?:just |only )?(?:a few )?minutes\b|\blifetime access\b|"
                        r"\b(?:pre-?tested|fully tested|tested formulas)\b|\bany language setting\b|"
                        r"\bavoid (?:any )?surprise\b")
ACRONYMS = {"saas": "SaaS", "pdf": "PDF", "csv": "CSV", "diy": "DIY", "rsvp": "RSVP", "seo": "SEO", "crm": "CRM", "ats": "ATS", "html": "HTML"}
NAMED_FILE = re.compile(r"(?i)(?<![\w.])([a-z0-9][\w-]*\.(?:xlsx|docx|pdf|csv|pptx|gsheet))\b")


def _before_is_negation(text, start):
    before = re.split(r"[.!?\n]", text[max(0, start - 40):start])[-1]   # never across a sentence end
    return bool(re.search(r"(?i)\b(?:not|never|no|without)\b(?:\W+\w+){0,3}\W*$", before))


# Lead 1 January 2027: what a buyer sees at once on the live pages 110 ("and Small Online Shop ..."), 177 ("receipt t spreadsheet") and
# 312 (another reader than the title). These pages are repaired before the others (listing_repairs.promise_first).
UNREADABLE = ('title starts in the middle of a sentence', 'page is for another reader', 'word cut to one letter')
CUT_WORD = re.compile(r"\b[A-Za-z]{4,} ([b-hj-z]) (?:spreadsheet|workbook|tracker|planner|template|pdf)\b")


def live_text_problems(title, text, facts):
    """P2-A-1 reasons: broken articles, promises, wrong acronym case in the title, file names not in the ZIP."""
    out = [f"garbled: 'a' before a vowel: {m.group(0)}" for m in A_BEFORE_VOWEL.finditer(text)]
    out += [f"promise: {m.group(0)}" for m in PROMISE_RX.finditer(title + "\n" + text)
            if not _before_is_negation(title + "\n" + text, m.start())]
    for word in re.findall(r"[A-Za-z]+", title):
        right = ACRONYMS.get(word.lower())
        if right and word != right:
            out.append(f"title writes {right} as {word}")
    own = {str(f).casefold() for f in facts.get("files") or []}
    for names in (facts.get("nested") or {}).values():
        own |= {str(n).casefold() for n in names}
    if own:
        out += [f"file name not in the ZIP: {name}" for name in dict.fromkeys(NAMED_FILE.findall(text))
                if name.casefold() not in own]
    out += [f"word cut to one letter: {m.group(0)}" for m in CUT_WORD.finditer(NAMED_FILE.sub(" ", title + "\n" + text))]
    reader = file_facts.old_reader(facts)        # lead 1 January 2027, live pack 312: the files keep their names, the sentences do not
    if reader and f"for {reader}" in NAMED_FILE.sub(" ", text).lower():
        out.append(f"page is for another reader than the title: {reader}")
    return list(dict.fromkeys(out))


def check(title, description, facts, others=(), delivery=None, title_facts=None):
    """All TB / TC / TD / TF (+ TI download wording) problems of one listing (reasons, [] = clean)."""
    import claim_check
    import listing_lint
    text = _plain(description)
    reasons = [f"garbled: {g}" for g in listing_lint.garble_issues(title + "\n" + text)]
    reasons += [f"claim: {r}" for _s, r in claim_check.check(text, facts)[1]]
    reasons += wrong_words(title, title_facts or facts)   # a free sample's title names its paid pack
    reasons += title_shape(title) + shared_opening(description)   # B11-D-1
    reasons += [f"page talks about {t}, files are not" for t in topic_mismatch(text, facts)]
    reasons += file_facts.delivery_problems(text, delivery)
    reasons += bundle_problems(text, facts, others)   # W6-D-1
    reasons += live_text_problems(title, text, facts)   # P2-A-1
    import title_safety   # lead ADD-ON: condition words as a promise; near-copy products
    reasons += [f"condition word as a promise: {w}" for w in dict.fromkeys(
        title_safety.condition_words(title + "\n" + text))]
    peer_texts = [_plain(o.get("description")) for o in others]
    common = template_words([text] + peer_texts)
    for peer in peer_texts:
        if near_copy(text, peer, common):
            reasons.append("near-copy of another listing")
            break
    for other in others:
        if other.get("name") and (str(other["name"]).casefold() == title.casefold() or title_overlap(title, other["name"]) >= 0.8):
            reasons.append("same title as another listing")
        if first_sentence(other.get("description")) and first_sentence(other.get("description")) == first_sentence(description):
            reasons.append("same first sentence as another listing")
    return list(dict.fromkeys(reasons))


def near_copy(left, right, common=frozenset(), limit=0.93):
    """Near-copy products: their DISTINCTIVE words (template words shared by most listings removed) overlap
    >= 93% (four different resume kits of one shape reach 0.89), at least 8 distinctive words each."""
    a, b = _own_words(str(left), common), _own_words(str(right), common)
    return min(len(a), len(b)) >= 8 and len(a & b) / max(len(a), len(b)) >= limit


@functools.lru_cache(maxsize=2048)
def _own_words(text, common):
    return _tokens(text) - common


def template_words(texts):
    """Words found in at least half of the shop's listings (shared section headings, FAQ, license lines)."""
    return _template_words(tuple(sorted(str(t) for t in texts if t)))      # the same shop gives the same words, whoever asks


@functools.lru_cache(maxsize=16)
def _template_words(texts):
    sets = [_tokens(t) for t in texts if t]
    if len(sets) < 3:
        return frozenset()
    from collections import Counter
    counts = Counter(w for s in sets for w in s)
    return frozenset(w for w, n in counts.items() if n * 2 >= len(sets))


def file_name_problems(facts):
    """Buyer file names with a condition word ('adhd-student-planner.pdf'): rename before listing."""
    import title_safety
    return [f"file name uses a condition word: {n}" for n in facts.get("buyer_files", [])
            if title_safety.condition_words(re.sub(r"[-_]+", " ", n), files=True)]


def gate(name, description, pack_or_zip, live=(), exclude_id=None, sample=False):
    """CTH-1: TB + TC + TD (+ TF) before a NEW autolist or free sample. Returns the hold reasons ([] = go).

    A free sample's "Full version: <paid pack>" line names the paid pack, not the sample files, so it is not
    checked against the sample's facts."""
    from pathlib import Path
    target = Path(pack_or_zip)
    if target.is_dir() and not (target / file_facts.DELIVERY_ZIP).is_file():
        zips = sorted(target.glob("*.zip"))
        target = zips[0] if len(zips) == 1 else target
    import zipfile
    try:
        facts = file_facts.read(target)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        return [f"buyer files chadavaledu: {error}"]   # cannot prove the text: hold
    text = str(description or "")
    if sample:
        paid = re.search(r"(?is)<p>\s*Full version:.*?<a\b[^>]*>(.*?)</a>", text)
        text = re.sub(r"(?is)<p>\s*Full version:.*?</p>", "", text)
        # S1-A-2: "a preview of <paid pack's exact name>" names the paid pack, it does not say the sample holds it.
        if paid and len(paid.group(1).strip()) >= 8:
            text = text.replace(paid.group(1).strip(), "the full pack")
    others = [r for r in live if str(r.get("id")) != str(exclude_id or "")]
    title_facts = _paid_pack_facts(target) if sample else None
    return check(str(name or ""), text, facts, others, title_facts=title_facts) + file_name_problems(facts)


def _paid_pack_facts(sample_dir):
    """The paid pack's facts for a free sample (sample.json full_pack_id -> products/upload/<id>-*)."""
    import json
    from pathlib import Path
    folder = Path(sample_dir) if Path(sample_dir).is_dir() else Path(sample_dir).parent
    try:
        aid = int(json.loads((folder / "sample.json").read_text()).get("full_pack_id"))
    except (OSError, ValueError, TypeError):
        return None
    for root in (folder.parent.parent / "upload", folder.parent):
        for pack in sorted(root.glob(f"{aid}-*")) if root.is_dir() else ():
            if pack != folder and (pack / file_facts.DELIVERY_ZIP).is_file():
                try:
                    return file_facts.read(pack)
                except (OSError, ValueError, KeyError):
                    return None
    return None



# B11-I-1: the owner sees these reasons in /why and /fixes; say them in spoken Tenglish (the codes stay English).
SAY = (
    (r"^buyer word not in the pack: (.+)$", r"Title lo '\1' undi, files lo ledu"),
    (r"^title says the buyer twice: (.+)$", r"Title lo buyer word rendu sarlu: \1"),
    (r"^title starts with the buyer word: (.+)$", r"Title buyer word tho start avtundi: \1"),
    (r"^title starts with a group as a label: (.+)$", r"Title order sahajam ga ledu, mundu buyer peru undi: \1"),
    (r"^title does not say which (.+)$", r"Title lo ye \1 anedi ledu"),
    (r"^title says what it is twice: (.+)$", r"Title lo product type rendu sarlu: \1"),
    (r"^title needs the plural: (.+)$", r"Title lo buyer word plural kavali: \1"),
    (r"^title does not say what the product is.*$", r"Title lo product enti (tracker, planner ...) ledu"),
    (r"^shared template first sentence$", r"Modati line anni Packs lo okate (template)"),
    (r"^same title as another listing$", r"Inko listing ki ide title undi"),
    (r"^same first sentence as another listing$", r"Inko listing ki ide modati line undi"),
    (r"^near-copy of another listing$", r"Inko listing ki daadapu copy"),
    (r"^page talks about (.+), files are not$", r"Page \1 gurinchi cheptondi, files kaadu"),
    (r"^claim: (.+)$", r"Files lo leni maata: \1"),
    (r"^garbled: (.+)$", r"Text virigindi: \1"),
    (r"^title names something else, the files are a resume kit$", r"Title vere vastuvu cheptondi, lopala resume kit undi"),
    (r"^title names another product type: (.+)$", r"Title lo vere product type: \1"),
    (r"^condition word as a promise: (.+)$", r"Promise laaga condition word: \1"),
    (r"^title longer than (\d+) characters$", r"Title \1 characters kanna podugu"),
    (r"^buyer files chadavaledu: (.+)$", r"Buyer files chadavaledu: \1"),
)


def say(reason):
    """One truth reason in owner words (unknown reasons are shown with 'Tappu:' in front)."""
    text = str(reason or '').strip()
    for rx, repl in SAY:
        if re.match(rx, text):
            return re.sub(rx, repl, text)
    return 'Tappu: ' + text
