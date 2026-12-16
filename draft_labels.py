"""P1-B-1: put the Draft's field labels back in the robot's fixed format before any check reads them.

AI writers often style the fixed labels as markdown: '**WHAT'S INSIDE:**', '## What's Inside', '**BUYER**:'.
The copy rules (draft_quality.validate) and the council read 'WHAT'S INSIDE: ...', so a complete Draft
with a bold label was stopped as "missing named contents" (20 real-like Drafts: 10/10 AI-shaped ones, the
whole 50% council pass rate). This only rewrites the label itself; the Draft's words, lists and order stay
exactly the same, and every rule stays as it is.
"""
import re

LABELS = ("PRODUCT NAME", "BUYER", "PRICE", "PLATFORM", "WHAT'S INSIDE", "HOW TO USE", "LISTING TITLE",
          "LISTING DESCRIPTION", "SEARCH TAGS", "FILE FORMAT", "PAGES", "ORIENTATION", "LICENSE", "DELIVERY",
          "FORMAT")
_NAMES = "|".join(re.escape(label).replace("'", "['’]?") for label in LABELS)
# optional '#'/'-' markers, optional bold/italic, the label, optional colon inside or outside the bold
_LINE = re.compile(rf"^(\s*)(?:#{{1,6}}\s*|[-*]\s+(?=\*\*))?(?:\*\*|__|\*)?\s*({_NAMES})\s*(:)?\s*(?:\*\*|__|\*)?\s*(:)?\s*(.*)$",
                   re.IGNORECASE)


def _canonical(name):
    plain = re.sub(r"['’]", "", name).upper()
    for label in LABELS:
        if label.replace("'", "") == plain:
            return label
    return name.upper()


def normalize(text):
    """The same Draft with every styled field label written as 'LABEL: rest'. Other lines are untouched.

    A line counts as a label only when it is styled (bold / heading) or already ends the label with a colon,
    so a sentence that starts with 'Buyer' or 'Pages' is never changed."""
    out = []
    for line in str(text or "").splitlines():
        found = _LINE.match(line)
        if found:
            indent, name, colon1, colon2, rest = found.groups()
            styled = line.strip() != f"{name}{colon1 or ''} {rest}".strip() or bool(colon1 or colon2)
            if styled and (colon1 or colon2 or not rest or re.match(r"^\s*(?:#|\*\*|__)", line)):
                rest = rest.strip()
                out.append(f"{indent}{_canonical(name)}:" + (f" {rest}" if rest else ""))
                continue
        out.append(line)
    trailing = "\n" if str(text or "").endswith("\n") else ""
    return "\n".join(out) + trailing


_INSIDE_FIRST = re.compile(r"(?ims)^WHAT'S INSIDE:\s*(?:-\s*)?(.+?)$")
_DESCRIPTION = re.compile(r"(?m)^LISTING DESCRIPTION:.*$")


def add_guide_line(text):
    """The Draft with the Start here guide sentence when its description does not mention it.

    Every pack product_builder makes has a Start here guide with one filled example (buyer_use.guide), so the
    sentence is true for any buildable Draft; it uses buyer_use.draft_value's own words. A Draft without a
    FORMAT line (no builder chosen yet), without a description, or that already names the guide is unchanged."""
    import buyer_use
    value = normalize(text)
    if (not re.search(r"(?im)^FORMAT:\s*[a-z_]+\s*$", value) or re.search(r"(?i)start[- ]here", value)
            or not _DESCRIPTION.search(value)):
        return value
    first = _INSIDE_FIRST.search(value)
    part = (first.group(1) if first else "the first part").strip()
    part = re.sub(r"^(?:Tab|Page) \d+ ", "", part).split(" (")[0].split(",")[0].split(":")[0].strip(" .") or "the first part"
    sentence = buyer_use.draft_value({"inside": [part]})
    line = _DESCRIPTION.search(value)
    return value[:line.end()].rstrip() + sentence + value[line.end():]
