"""Q1-D-1: one variant of each of the top 3 packs, through the normal approval path.

Top 3 = the ready packs with the most KNOWN views (selltest.stats: Gumroad API rows + the owner's /selltest
numbers; unknown views are never counted as zero). When no pack has a known view, the niche score of the pack's
niche agent decides (the best /35 among niche_scores, niche_scores_jan and niche_scores_feb) — written as the
basis in every row, so nobody mistakes a score for traffic.

Each variant is a NEW Draft (kind public_draft) that waits for the owner's approval like any other Draft; nothing
is built, listed or posted here. The builder makes the edition for real (product_builder.apply_edition):
  PDF planners: dark <-> light colour edition (Midnight Focus / Calm Sage theme)
  spreadsheets: India edition (dates DD/MM/YYYY, amounts without a dollar sign)
A4 + US Letter is already in every printable pack, so it is never "a variant" here.
"""
import re

import guardrails

MAX_TOTAL = 3
EDITION_NAME = {"dark": "Dark Edition", "light": "Light Edition", "india": "India Edition"}
PDF_KINDS = ("planner", "dated_planner", "adhd_planner")
SHEET_KINDS = ("sheets", "debt_payoff", "couples_budget", "sinking_funds", "family_budget", "freelance_budget",
               "freelance_set_aside")
_NAME = re.compile(r"(?m)^(PRODUCT NAME|LISTING TITLE):\s*(.+?)\s*$")
_FORMAT = re.compile(r"(?im)^FORMAT:\s*([a-z_]+)\s*$")
_AGENT = re.compile(r"\[([^\]]+ Agent)\]")


def _niche_scores():
    best = {}
    for name in ("niche_scores", "niche_scores_jan", "niche_scores_feb"):
        try:
            module = __import__(name)
            rows = module.results()
        except Exception:
            continue
        for row in rows:
            best[row["niche"]] = max(best.get(row["niche"], 0), int(row["score_35"]))
    return best


def _views(db_path):
    try:
        import selltest
        rows = selltest.stats(db_path, refresh=False)
    except Exception:
        return {}
    out = {}
    for row in rows:
        if "views" in row and row.get("views") is not None and not row.get("views_unknown"):
            out[int(row["id"])] = out.get(int(row["id"]), 0) + int(row["views"])
    return out


def _niche_of(aid, db_path):
    try:
        import niche_weights
        return niche_weights.niche_of_aid(aid, db_path)
    except Exception:
        return None


def ranked(db_path=None, products_dir=None, n=3):
    """[{'aid','title','path','basis','value'}] best first: real views when any pack has them, else niche score."""
    import sell_ready
    packs = [(aid, title, path) for aid, title, path in sell_ready.find_all_ready_packs(products_dir) if aid]
    views = _views(db_path)
    if any(views.get(int(aid), 0) > 0 for aid, _t, _p in packs):
        rows = [{"aid": int(aid), "title": t, "path": p, "basis": "views", "value": views.get(int(aid), 0)}
                for aid, t, p in packs]
    else:
        scores = _niche_scores()
        rows = [{"aid": int(aid), "title": t, "path": p, "basis": "niche score",
                 "value": scores.get(_niche_of(int(aid), db_path) or "", 0)} for aid, t, p in packs]
    rows.sort(key=lambda r: (-r["value"], r["aid"]))
    return rows[:n]


def _kind(payload):
    m = _FORMAT.search(payload or "")
    return m.group(1) if m else ""


def edition_for(payload):
    """The edition this Draft can really be built as, or None (e.g. a Notion or resume pack)."""
    kind = _kind(payload)
    if kind in PDF_KINDS:
        return "light" if re.search(r"(?i)midnight|dark", payload) else "dark"
    if kind in SHEET_KINDS:
        return "india"
    return None


def variant_text(payload, edition):
    """The parent Draft with the edition in its name/title and one EDITION line. Everything else stays."""
    label = EDITION_NAME[edition]
    text = _NAME.sub(lambda m: f"{m.group(1)}: {m.group(2)} - {label}", payload)
    if edition == "india":
        text = text.replace("LISTING DESCRIPTION:", "LISTING DESCRIPTION: India edition: dates show as "
                                                    "DD/MM/YYYY and amounts have no dollar sign.", 1)
    else:
        text = text.replace("LISTING DESCRIPTION:", f"LISTING DESCRIPTION: {label}: the same pages in "
                                                    f"{'darker' if edition == 'dark' else 'lighter'} colours.", 1)
    return text.rstrip("\n") + f"\nEDITION: {edition}\n"


def propose(db_path=None, products_dir=None, n=3):
    """Ask the owner once per parent: a variant Draft for each top pack that can have one.
    Returns [{'parent','edition','approval_id','basis','value'}]. Already-proposed parents are skipped and
    there are never more than MAX_TOTAL variant Drafts in all (the owner can still ask for more by hand)."""
    out = []
    with guardrails.connect(db_path) as conn:
        done = {int(m.group(1)) for (title,) in conn.execute(
            "SELECT title FROM approvals WHERE kind='public_draft' AND title LIKE '%(variant of #%'")
            for m in [re.search(r"\(variant of #(\d+)\)", title)] if m}
    n = min(n, MAX_TOTAL - len(done))
    if n <= 0:
        return []
    for row in ranked(db_path, products_dir, n=max(n, 10)):
        if len(out) >= n:
            break
        parent = guardrails.get_approval(row["aid"], db_path)
        if not parent or row["aid"] in done:
            continue
        payload = parent.get("payload") or ""
        edition = edition_for(payload)
        if not edition:
            continue
        agent = _AGENT.search(parent.get("title") or "")
        name = (_NAME.search(payload).group(2) if _NAME.search(payload) else row["title"])[:50]
        title = f"Draft: [{agent.group(1)}] " if agent else "Draft: "
        title += f"{name} - {EDITION_NAME[edition]} (variant of #{row['aid']})"
        aid = guardrails.request_approval("public_draft", title, variant_text(payload, edition), db_path=db_path)
        out.append({"parent": row["aid"], "edition": edition, "approval_id": aid, "basis": row["basis"],
                    "value": row["value"]})
    return out


def card_text(rows):
    """Short Tenglish lines for the owner card (wired by the lead via docs/Q1-HANDOFF-card.patch)."""
    if not rows:
        return "Variants: kotha variant Draft ledu."
    lines = [f"Variants: {len(rows)} Draft(s) mee approval kosam:"]
    for r in rows[:3]:
        lines.append(f"- #{r['approval_id']}: Pack #{r['parent']} {EDITION_NAME[r['edition']]} ({r['basis']})")
    return "\n".join(lines[:5])
