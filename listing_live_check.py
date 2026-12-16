"""P2-A-1: run the truth gate on every live listing's CURRENT public text and say what still fails.

failures(details, folder_of, visible=None)  -> [{id, name, visible, reasons}] for live listings that fail,
                                               store-page products first (the buyer sees those today).
summary(details, rows)                      -> one owner line: 'Truth gate: 4/25 pass; 21 fail (7 on store page)'.
kinds(rows)                                 -> {reason kind: count}, to see which rule finds the most.
Read-only: it never writes to the store; the guarded repair (listing_repairs.run) fixes what this finds.
"""
import zipfile

import file_facts
import listing_truth


def _live(product):
    return product.get("published") in (True, "true") and not product.get("deleted")


def failures(details, folder_of, visible=None):
    """folder_of(product) -> the pack folder (or None when its files are not on this robot: 'not judged')."""
    live = [p for p in details if _live(p)]
    shown = {str(v) for v in (visible or ())}
    rows = []
    for product in live:
        folder = folder_of(product)
        reasons = []
        if folder is None:
            reasons = ["pack files not on this robot (not judged)"]
        else:
            try:
                facts = file_facts.read(folder)
            except (OSError, ValueError, KeyError, zipfile.BadZipFile):
                facts = None
                reasons = ["pack files could not be read (not judged)"]
            if facts is not None:
                facts["delivered"] = file_facts.delivered(product)
                peers = [p for p in live if str(p.get("id")) != str(product.get("id"))]
                reasons = listing_truth.check(str(product.get("name") or ""), str(product.get("description") or ""),
                                              facts, peers, facts["delivered"])
        if reasons:
            rows.append({"id": str(product.get("id")), "name": str(product.get("name") or "")[:80],
                         "visible": str(product.get("id")) in shown, "reasons": reasons})
    rows.sort(key=lambda r: not r["visible"])   # stable: store-page products first, then API order
    return rows


def summary(details, rows):
    total = sum(1 for p in details if _live(p))
    on_page = sum(1 for r in rows if r["visible"])
    if not rows:
        return f"Truth gate: {total}/{total} pass"
    return f"Truth gate: {total - len(rows)}/{total} pass; {len(rows)} fail ({on_page} on store page)"


def kinds(rows):
    out = {}
    for row in rows:
        for reason in row["reasons"]:
            kind = reason.split(":", 1)[0]
            out[kind] = out.get(kind, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))
