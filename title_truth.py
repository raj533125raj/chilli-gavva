"""CSB-1: a listing title must name what is really inside the pack.

Live 6-7 Dec: pack #57 "Social Media Optimizer Toolkit - Platform-Specific Templates, 30-Day Calendar" was
listed as "Applicants Resume Bundle Pack" (its DOCX files made the store type 'resume'), and pack #32 "Sheets
Subscription Tracker for Busy Parents" as "Families Budget Spreadsheet Template" (the generic 'sheets' title).

evidence(pack)      the pack's real words: the product name written by the builder (README / listing.md title)
                    and the buyer file names inside product.zip.
core_nouns(pack)    the pack's core noun phrase from that product name, e.g. "Social Media",
                    "Subscription Tracker".
truth_reasons(t, p) why a title does not tell the truth: the core noun is missing, or the title names another
                    product type (Resume, Budget, Wedding ...) that the real files never mention.
candidates(...)     truthful rule titles: buyer + core noun + format.
"""
import re
import zipfile
from pathlib import Path

# The word that names the kind of thing (head noun); a generic head is dropped from the core phrase.
_SPECIFIC_HEADS = ("tracker", "planner", "calendar", "log", "checklist", "journal", "calculator", "budget",
                   "workbook", "organizer", "flashcards", "dashboard", "crm", "resume", "ledger")
_GENERIC_HEADS = ("toolkit", "kit", "pack", "bundle", "templates", "template", "system", "set", "collection",
                  "sheets", "sheet", "spreadsheet", "printables", "printable", "worksheets", "pages")
_DROP = {"google", "sheets", "sheet", "excel", "notion", "pdf", "printable", "digital", "editable", "simple",
         "ultimate", "complete", "easy", "the", "a", "an", "my", "your", "best", "new", "2026", "2027", "and",
         "with", "optimizer", "pro", "plus", "master", "mega", "starter", "essential", "essentials"}
# Product types a title can name. A title naming one the pack's real words never mention is a wrong title.
PRODUCT_TYPES = {
    "resume": r"\bresumes?\b|\bcv\b|\bcover letters?\b|\bjob applications?\b|\bapplicants?\b",
    "budget": r"\bbudgets?\b|\bbudgeting\b",
    "debt": r"\bdebts?\b|\bpayoff\b",
    "invoice": r"\binvoices?\b",
    "social media": r"\bsocial media\b|\binstagram\b|\btiktok\b",
    "subscription": r"\bsubscriptions?\b",
    "wedding": r"\bweddings?\b|\bbrides?\b",
    "lesson": r"\blessons?\b|\bclassroom\b",
    "meal": r"\bmeals?\b|\brecipes?\b",
    "habit": r"\bhabits?\b",
    "fitness": r"\bfitness\b|\bworkouts?\b",
    "baby": r"\bbaby\b|\bnewborn\b",
    "chore": r"\bchores?\b",
    "flashcards": r"\bflashcards?\b",
    "wall art": r"\bwall art\b|\bposters?\b",
    "email signature": r"\bemail signatures?\b",
    "sinking funds": r"\bsinking funds?\b",
    "inventory": r"\binventory\b|\bstock\b",
    "adhd": r"\badhd\b",
    "study": r"\bstudy\b|\bexams?\b|\bsemester\b",
}
# Our Word-file builder makes one thing only: a resume, letters and a job tracker. A name without one of these words sells
# something else (live 31 Dec: pack 170 "Project Proposal Template for Consultants" with four resumes inside).
JOB_KIT = re.compile(r"(?i)\b(?:resumes?|r[eé]sum[eé]s?|cvs?|cover letters?|jobs?|applicants?|applications?|careers?|interviews?|internships?|hiring)\b")
JOB_FILES = re.compile(r"(?i)(?:^|[-_ /])(?:resume|cover[-_ ]letter)[^/]*\.docx$")
_BUYER_PREFERRED = re.compile(r"(?i)\b(parents|families|freelancers|creators|teachers|students|couples|"
                              r"job seekers|adults|owners|sellers|writers|designers|coaches|nurses|travelers|"
                              r"entrepreneurs|managers|artists|tutors|caregivers|beginners|homeowners|renters|seniors|remote workers|"
                              r"photographers|consultants|accountants|developers|musicians|graduates|bakers|pet sitters|"
                              r"virtual assistants|gardeners|readers|runners|translators|bloggers|illustrators|video editors)\b")


def _source(pack):
    import sell_ready
    return sell_ready.truth_source(Path(pack))


def product_name(pack):
    """The name the builder gave the product (README.md / listing.md first heading), or ''."""
    import title_safety
    return title_safety.plain_marks(_written_name(Path(pack)))


def _written_name(pack):
    for folder in dict.fromkeys((_source(pack), pack)):
        for name in ("README.md", "listing.md"):
            path = folder / name
            if path.is_file() and not path.is_symlink():
                for line in path.read_text(errors="replace").splitlines()[:5]:
                    if line.startswith("# "):
                        return line[2:].strip()
    zpath = pack / "product.zip"
    if zpath.is_file() and not zpath.is_symlink():
        try:
            with zipfile.ZipFile(zpath) as archive:
                for member in archive.namelist():
                    if Path(member).name.lower() == "readme.md":
                        for line in archive.read(member).decode("utf-8", "ignore").splitlines()[:5]:
                            if line.startswith("# "):
                                return line[2:].strip()
        except (OSError, zipfile.BadZipFile, KeyError):
            pass
    return ""


def buyer_line(pack):
    source = _source(pack)
    path = source / "listing.md"
    if path.is_file() and not path.is_symlink():
        match = re.search(r"\*\*Buyer:\*\*\s*([^\n]+)", path.read_text(errors="replace"), re.I)
        if match:
            import title_safety
            return title_safety.plain_marks(match.group(1))
    return ""


def evidence(pack):
    """The pack's real words: product name, buyer line and the buyer file names."""
    import planner_2027_shop
    name = product_name(pack)
    edition = planner_2027_shop.edition_for(name) if "planner" in name.lower() else None
    # "with Lesson Plans and Parent Talks": a year planner's own pages are no other kind of product
    words = [name, buyer_line(pack), planner_2027_shop.shop_title(edition) if edition else ""]
    zpath = Path(pack) / "product.zip"
    if zpath.is_file() and not zpath.is_symlink():
        try:
            with zipfile.ZipFile(zpath) as archive:
                words += [re.sub(r"[-_.]+", " ", Path(n).stem) for n in archive.namelist() if not n.endswith("/")]
        except (OSError, zipfile.BadZipFile):
            pass
    return " ".join(w for w in words if w).lower()


def _core_from_name(name):
    import listing_truth
    name = listing_truth.front_group(name)[1] or name      # "Makers Inventory And Order Tracker": the group is not the product
    # The part before a dash / comma / "for" holds the product; "Sheets Subscription Tracker for Busy Parents".
    head = re.split(r"\s+[–—-]\s+|[,:(|]|\bfor\b", str(name or ""), maxsplit=1, flags=re.I)[0]
    # "Sinking Funds and Savings Goals Tracker": the first product named is the core ("Sinking Funds").
    first = re.split(r"\s+(?:and|&)\s+", head, maxsplit=1, flags=re.I)[0]
    if first != head and len([w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", first) if w.lower() not in _DROP]) >= 2:
        head = first
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", head)]
    import draft_titles
    out = []
    for word in words:
        low = word.lower()
        if low in _DROP or (draft_titles.BUYER.fullmatch(low) and not out):
            continue
        if low in _GENERIC_HEADS:
            break
        out.append(word[:1].upper() + word[1:])
        if low in _SPECIFIC_HEADS:
            break
    # Keep the subject: at most two words before a specific head ("Subscription Tracker"), else two words.
    if out and out[-1].lower() in _SPECIFIC_HEADS:
        return " ".join(out[-2:])
    return " ".join(out[:2])


def core_nouns(pack):
    """The core noun phrase(s) every title must contain; [] when the pack holds no product name."""
    import title_safety
    core = _core_from_name(product_name(pack))
    # "Income Budget": the shop never writes "income" in a title, so asking for that word kept three good packs out for ever.
    core = " ".join(word for word in core.split() if not title_safety.HYPE_RX.search(word))
    return [core] if core else []


def other_types(title, pack, text=None):
    """Product types the title names that the pack's real words never mention."""
    text = evidence(pack) if text is None else text
    low = str(title or "").lower()
    return [kind for kind, rx in PRODUCT_TYPES.items() if re.search(rx, low) and not re.search(rx, text)]


def _stems(text):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", str(text).lower())}


def names_core(title, core):
    """Every core word is in the title (any order, singular or plural)."""
    return _stems(core) <= _stems(title)


def truth_reasons(title, pack):
    reasons = []
    cores = core_nouns(pack)
    for core in cores:
        if not names_core(title, core):
            reasons.append(f"title must name what is inside: {core}")
    # No product name in the real files = nothing to compare with; never block on empty evidence.
    others = other_types(title, pack) if product_name(pack) else []
    if others:
        reasons.append("title names another product type: " + ", ".join(others))
    return reasons


# S1-C-1: "for Owners" / "for Sellers" says nobody: the word before it in the pack's own text is part of the name.
_BUYER_QUALIFIED = re.compile(r"(?i)\b((?:small business|small shop|online|pet|shop|store|craft|cat|dog|home|business|etsy|job|remote|"
                              r"office|house|candle|soap|jewelry)\s+(?:owners|sellers|makers|applicants|seekers|workers))\b")


def buyer_for(pack, fallback=""):
    import listing_truth
    group = listing_truth.front_group(product_name(pack))[0]       # "Evening Learners Semester Assignment Planner" is not "for Adults"
    if group:
        return group
    for text in (product_name(pack), buyer_line(pack)):
        match = _BUYER_QUALIFIED.search(text or "")
        first = _BUYER_PREFERRED.search(text or "")
        if match and (not first or first.start() >= match.start()):
            words = re.sub(r"(?i)^etsy ", "online ", " ".join(match.group(1).split()))
            return " ".join(w[:1].upper() + w[1:] for w in words.split())
    for text in (product_name(pack), buyer_line(pack)):
        match = _BUYER_PREFERRED.search(text or "")
        if match:
            return " ".join(w[:1].upper() + w[1:] for w in match.group(1).split())
    return fallback


def candidates(pack, fmt, fallback_buyer=""):
    """Truthful rule titles: buyer + core noun + format (core nouns from the real files)."""
    cores = core_nouns(pack)
    if not cores:
        return []
    core = cores[0]
    buyer = buyer_for(pack, fallback_buyer)
    if not buyer:
        return []
    import draft_titles
    if not draft_titles.JOB.search(core):
        # The core names the thing but no job ("Tablet Planner"): add the first job word the files use.
        hit = draft_titles.JOB.search(evidence(pack) or "")
        core = f"{(hit.group(0) if hit else 'Daily').title()} {core}"
    import listing_truth   # S1-C-1: "Debt Snowball" + the pack's own noun: "Debt Snowball Tracker"
    noun = listing_truth.PRODUCT_NOUNS.search(product_name(pack) or "")
    if noun and not listing_truth.PRODUCT_NOUNS.search(core) and not re.search(r"(?i)kit|bundle|pack|template", noun.group(0)):
        core = f"{core} {noun.group(0).title()}"
    have = {w.lower() for w in core.split()}
    fmt_tail = "".join(f" {w}" for w in fmt.split() if w.lower() not in have)
    found = [f"{buyer} {core}{fmt_tail}", f"{buyer} {core} Template", f"{core}{fmt_tail} for {buyer}", f"{buyer} {core}"]
    return [t for t in dict.fromkeys(re.sub(r"\s+", " ", t).strip() for t in found) if t]
