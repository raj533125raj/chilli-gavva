"""CUD-1: buyer FAQ answers per niche (question types from the Cowork D-1 note, answers in our own words).

An answer goes into a listing's FAQ ONLY when the pack's real file facts back it (`needs`) and it passes the
Cowork truth gate + claim check with nothing removed. Every other answer is dropped and logged. At most
MAX_EXTRA answers are added after the facts-only FAQ (CC-BIG-9 builder).

    pick(facts) -> (chosen [(question, answer)], dropped [(question, reason)])
"""
import logging
import re

LOG = logging.getLogger("buyer_faq")
MAX_EXTRA = 3


def _has(fmt):
    return lambda facts: fmt in facts.get("formats", [])


def _both_sizes(facts):
    return {"A4", "Letter"} <= set(facts.get("pdf_sizes") or [])


def _docx_without_pdf(facts):
    return "docx" in facts.get("formats", []) and "pdf" not in facts.get("formats", [])


NICHES = {
    "invoice": r"\binvoic",
    "subscription": r"\bsubscription|\brenewal",
    "debt": r"\bdebt|\bloan",
    "budget": r"\bbudget|\bexpense|\bspending|\bcost",
    "resume": r"\bresume|\bcover letter|\bjob",
    "planner": r"\bplanner|\bplanning|\bweekly review|\bschedule",
}

# (niche, question, answer, needs(facts) -> bool, what the facts must show)
ANSWERS = [
    ("budget", "Does it connect to my bank?",
     "No. You type each entry in yourself; there is no bank connection in the file.", _has("xlsx"), "an xlsx file"),
    ("budget", "Does it give financial advice?",
     "No. It is a record-keeping sheet and does not tell you what to save.", _has("xlsx"), "an xlsx file"),
    ("budget", "Does it work in Google Sheets?",
     "The file is an Excel workbook (.xlsx). You can import it into Google Sheets; check the formulas after import.",
     _has("xlsx"), "an xlsx file"),
    ("debt", "Does it need my bank login?",
     "No. You type each balance and payment in yourself.", _has("xlsx"), "an xlsx file"),
    ("debt", "Does it give financial advice?",
     "No. It keeps a record of your debts and payments; it does not tell you which debt to pay first.",
     _has("xlsx"), "an xlsx file"),
    ("invoice", "Does it create and send invoices?",
     "No. It is a log of the invoices you send; it does not send invoices or reminders.", _has("xlsx"), "an xlsx file"),
    ("invoice", "Is it for tax?",
     "It keeps a record of your invoices. It is not tax advice; ask a tax professional about your own case.",
     _has("xlsx"), "an xlsx file"),
    ("subscription", "Will it remind me before a renewal?",
     "No. It does not send reminders; it lists the renewal dates so you can check them.", _has("xlsx"), "an xlsx file"),
    ("subscription", "Does it cancel subscriptions for me?",
     "No. You cancel each one with the provider; the sheet keeps the list.", _has("xlsx"), "an xlsx file"),
    ("resume", "Will this template get me interviews?",
     "A clear layout helps a resume get read. It does not promise an interview.", _has("docx"), "a docx file"),
    ("resume", "What file type is the resume?",
     "The files are Word documents (.docx); export to PDF yourself when you apply.", _docx_without_pdf,
     "docx files and no PDF"),
    ("resume", "How do I tailor it to each job?",
     "Use the words of the job posting where they match your experience. The template does not write this for you.",
     _has("docx"), "a docx file"),
    ("planner", "Do I need a printer?",
     "To print the pages, yes. You can also open the PDF on a screen.", _has("pdf"), "a PDF file"),
    ("planner", "Which size do I print?",
     "Pick the A4 or the US Letter version and print at 100% (actual size).", _both_sizes, "A4 and Letter PDF pages"),
    ("planner", "Will this help with ADHD?",
     "It is a planning page. It does not treat any condition.", lambda facts: False, "never (condition words)"),
]


def niche(facts):
    """The pack's niche from what its files ARE ('' when none fits)."""
    import file_facts
    text = file_facts.core_evidence(facts)
    for name, rx in NICHES.items():
        if re.search(rx, text):
            return name
    return ""


def pick(facts, limit=MAX_EXTRA):
    """(chosen, dropped) Cowork FAQ answers for this pack."""
    import cowork_gate
    which = niche(facts)
    chosen, dropped = [], []
    for name, question, answer, needs, why in ANSWERS:
        if name != which:
            continue
        if not needs(facts):
            dropped.append((question, "files do not show " + why))
            continue
        kept, removed = cowork_gate.clean(answer, facts)
        if removed or kept != answer:
            dropped.append((question, "gate: " + (removed[0][1] if removed else "changed")))
            continue
        if len(chosen) < limit:
            chosen.append((question, answer))
    for question, reason in dropped:
        LOG.info("buyer FAQ dropped: %s (%s)", question, reason)
    return chosen, dropped


def for_listing(facts):
    """The ONE extra Q&A a listing shows, rotated by product name so sibling packs (four resume kits) do not
    carry the same words (listing_truth's near-copy check)."""
    import zlib
    chosen, _ = pick(facts, limit=MAX_EXTRA)
    if not chosen:
        return []
    key = str(facts.get("product_name") or facts.get("topic") or facts.get("delivery") or "")
    return [chosen[zlib.crc32(key.encode("utf-8")) % len(chosen)]]
