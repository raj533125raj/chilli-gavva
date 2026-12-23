"""example_pages.py — the pages of a finished pack that show a buyer the most (T2-H), for the preview pictures of chat T3.

example_pages(folder) -> up to 3 dicts, best first:
  {"file": "x-A4.pdf", "page": 12 (counted from 1), "title": "...", "example": True, "filled": 0.81}
The first one is a filled example with the EXAMPLE stamp when the pack has one, and never an empty page: a page without
writing help (cover, contents, plain lines) is not offered at all as long as better pages exist.
"""
from pathlib import Path
import re

import pdf_proof

_SKIP = re.compile(r"(?i)^(?:contents|more pages|how to use|start here|import in seven steps|what is inside|table of contents)\b")
_MONTHS = re.compile(r"(?i)^(?:january|february|march|april|may|june|july|august|september|october|november|december)\b")
_STAMP = re.compile(r"\bEXAMPLE\b")


def _main_pdf(folder):
    files = sorted(p for p in Path(folder).glob("*.pdf") if "cover" not in p.name.lower())
    plain = [p for p in files if "ink-saving" not in p.name] or files
    return next((p for p in plain if p.name.endswith("-A4.pdf")), plain[0] if plain else None)


def _rows(page):
    """What one page offers: its title, its words, its boxes and how much of the paper is used."""
    width, height, texts, lines, boxes = page
    body = [t for t in texts if 50 < t[2] < height - 40 and t[4].strip()]
    if not body:
        return None
    heads = [t for t in texts if t[2] > 50 and t[4].strip()]
    big = max(t[0] for t in heads)
    title = " ".join(t[4].strip() for t in heads if t[0] >= big - .1)[:80]
    words = sum(len(t[4].split()) for t in body)
    bands = {int(t[2] // 24) for t in body} | {int(y // 24) for _x1, _x2, y, _y2 in lines if y > 50}
    return {"title": title, "words": words, "different": len({t[4] for t in body}), "used": len(bands) / max(1, int((height - 90) // 24)),
            "shapes": len(lines) + len(boxes), "stamp": any(_STAMP.search(t[4]) for t in texts)}


def example_pages(folder, count=3):
    """The pages that sell best. [] when the pack has no PDF of ours (a workbook has its own pictures)."""
    path = _main_pdf(folder)
    if path is None:
        return []
    found = []
    pages = pdf_proof.pages(path)
    for number, page in enumerate(pages, 1):
        row = _rows(page)
        if row is None or (number == 1 and len(pages) > 3) or _SKIP.match(row["title"]):
            continue
        # words show what the page is for, shapes show room to write; both have a ceiling, so neither wins alone
        score = min(row["different"], 40) / 40 * .55 + min(row["shapes"], 60) / 60 * .25 + min(row["used"], 1) * .2
        found.append(dict(row, page=number, score=score + (.6 if row["stamp"] else 0)))
    found.sort(key=lambda row: (-round(row["score"], 4), row["page"]))
    best, families = [], set()
    for row in found:                                        # three different kinds of page, not one page three times
        family = "month" if _MONTHS.match(row["title"]) else re.sub(r"\d+|[-\u2014:(].*$", "", row["title"]).strip().lower()
        if family in families or (row["stamp"] and sum(b["example"] for b in best) == 1 and len(found) > 6):
            continue
        families.add(family)
        best.append({"file": path.name, "page": row["page"], "title": row["title"], "example": row["stamp"], "filled": round(min(1.0, row["score"]), 2)})
        if len(best) == count:
            break
    if len(best) < count:                                    # a pack of twelve month pages has only one kind
        taken = {b["page"] for b in best}
        best += [{"file": path.name, "page": row["page"], "title": row["title"], "example": row["stamp"], "filled": round(min(1.0, row["score"]), 2)}
                 for row in found if row["page"] not in taken][:count - len(best)]
    return best
