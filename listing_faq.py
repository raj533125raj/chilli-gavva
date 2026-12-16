"""P2-I-1: the Cowork product-FAQ scope answers (cowork-out4 path-h, H-2) as listing FAQ, in our own words.

One answer per product topic, added after the buyer_faq answer, ONLY when the pack's own files show the topic
(file_facts.core_evidence) and the needed file type, and the answer passes the Cowork gate + claim check with nothing
removed. Never added: refund answers (store wording not confirmed by the owner), file lists (already in the FAQ),
interview / payoff / health promises, and any condition words (the planner 'not a treatment' line is left out:
no condition words on a listing at all).

    pick(facts) -> [(question, answer)]   (0 or 1 item)
"""
import logging
import re

LOG = logging.getLogger("listing_faq")


def _has(fmt):
    return lambda facts: fmt in facts.get("formats", [])


# (topic regex on what the files ARE, question, answer, needs(facts), what the facts must show)
TOPICS = [
    (r"\bpets?\b|\bdog\b|\bcat\b", "Does it give vet advice?",
     "No. It is a pet care cost record; it gives no vet advice.", _has("xlsx"), "an xlsx file"),
    (r"\bhome maintenance\b|\bhome upkeep\b", "Does it tell me what to repair?",
     "No. It is an upkeep list and cost record; it gives no repair, inspection or contractor advice.",
     _has("xlsx"), "an xlsx file"),
    (r"\btextbooks?\b|\bcourse books?\b", "Does it tell me which books to buy?",
     "No. It is a record of textbook costs; it gives no buying advice.", _has("xlsx"), "an xlsx file"),
    (r"\bevent budget\b|\bwedding\b|\bevent planner\b", "Does it send invoices to vendors?",
     "No. It is a vendor and cost list for your event; it does not send invoices or forecast cash flow.",
     _has("xlsx"), "an xlsx file"),
    (r"\binventory\b", "Is it accounting or tax software?",
     "No. It is a record sheet for a small shop; it is not accounting or tax advice.", _has("xlsx"), "an xlsx file"),
]


def pick(facts):
    import cowork_gate
    import file_facts
    text = file_facts.core_evidence(facts)
    for rx, question, answer, needs, why in TOPICS:
        if not re.search(rx, text, re.IGNORECASE):
            continue
        if not needs(facts):
            LOG.info("listing FAQ dropped: %s (files do not show %s)", question, why)
            return []
        kept, removed = cowork_gate.clean(answer, facts)
        if removed or kept != answer:
            LOG.info("listing FAQ dropped: %s (gate)", question)
            return []
        return [(question, answer)]
    return []
